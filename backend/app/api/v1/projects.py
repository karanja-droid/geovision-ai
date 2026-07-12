from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Request
from sqlmodel import Session, select
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field
from slowapi import Limiter
from slowapi.util import get_remote_address
import logging

from backend.app.core.security import get_current_user
from backend.app.database import get_session
from backend.app.models.core import Project as DBProject
from data.seed.copperbelt_deposits import COPPERBELT_DEPOSITS

import geopandas as gpd
from io import BytesIO
import tempfile
import os
from geoalchemy2.shape import from_shape
from shapely import wkt as shapely_wkt
from shapely.geometry import shape as shapely_shape
import json

logger = logging.getLogger("geovision.projects")

router = APIRouter()
limiter = Limiter(key_func=get_remote_address)

MAX_UPLOAD_BYTES = 50 * 1024 * 1024  # 50 MB
MAX_UNCOMPRESSED_ZIP_BYTES = 200 * 1024 * 1024  # 200 MB zip bomb guard
MAX_WKT_LENGTH = 100_000  # 100 KB max WKT string

class ProjectIn(BaseModel):
    name: str
    country: str = "Zambia"
    commodity: str = "Cu"
    description: Optional[str] = None
    aoi_wkt: Optional[str] = None

class ProjectOut(ProjectIn):
    id: int
    analyses_count: int = 0

class AOIRequest(BaseModel):
    wkt: Optional[str] = Field(None, max_length=MAX_WKT_LENGTH)
    geojson: Optional[Dict[str, Any]] = None

@router.post("", response_model=ProjectOut)
@limiter.limit("30/minute")
async def create_project(
    request: Request,
    p: ProjectIn, 
    user: str = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    db_proj = DBProject(**p.model_dump())
    session.add(db_proj)
    session.commit()
    session.refresh(db_proj)
    return ProjectOut(
        id=db_proj.id,
        name=db_proj.name,
        country=db_proj.country,
        commodity=db_proj.commodity,
        description=db_proj.description,
        aoi_wkt=db_proj.aoi_wkt,
        analyses_count=db_proj.analyses_count or 0
    )

@router.get("", response_model=List[ProjectOut])
@limiter.limit("60/minute")
async def list_projects(
    request: Request,
    user: str = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    projects = session.exec(select(DBProject)).all()
    if not projects:
        demo = DBProject(
            name="Copperbelt Demo Project",
            country="Zambia",
            commodity="Cu",
            description="Pre-loaded for quick start (Phase 1 data layer demo)",
            aoi_wkt="POLYGON((27.6 -12.3, 28.1 -12.3, 28.1 -12.7, 27.6 -12.7, 27.6 -12.3))",
            analyses_count=1
        )
        session.add(demo)
        session.commit()
        session.refresh(demo)
        projects = [demo]
    return [
        ProjectOut(
            id=p.id, name=p.name, country=p.country, commodity=p.commodity,
            description=p.description, aoi_wkt=p.aoi_wkt, analyses_count=p.analyses_count or 0
        ) for p in projects
    ]

@router.get("/{project_id}", response_model=ProjectOut)
@limiter.limit("60/minute")
async def get_project(
    request: Request,
    project_id: int, 
    user: str = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    p = session.get(DBProject, project_id)
    if not p:
        raise HTTPException(status_code=404, detail="Project not found")
    return ProjectOut(
        id=p.id, name=p.name, country=p.country, commodity=p.commodity,
        description=p.description, aoi_wkt=p.aoi_wkt, analyses_count=p.analyses_count or 0
    )

@router.post("/{project_id}/aoi", response_model=ProjectOut)
@limiter.limit("30/minute")
async def set_aoi(
    request: Request,
    project_id: int,
    aoi: AOIRequest,
    user: str = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    """Set AOI via WKT or GeoJSON for a project.
    Normalizes geojson input to proper WKT + PostGIS geometry.
    """
    p = session.get(DBProject, project_id)
    if not p:
        raise HTTPException(status_code=404, detail="Project not found")
    
    if aoi.wkt:
        try:
            geom = shapely_wkt.loads(aoi.wkt)
        except Exception:
            raise HTTPException(400, "Invalid WKT geometry")
    elif aoi.geojson:
        try:
            gj = aoi.geojson
            if isinstance(gj, str):
                gj = json.loads(gj)
            if gj.get("type") == "FeatureCollection" and gj.get("features"):
                geom = shapely_shape(gj["features"][0]["geometry"])
            elif gj.get("type") == "Feature":
                geom = shapely_shape(gj["geometry"])
            else:
                geom = shapely_shape(gj)
        except Exception:
            logger.exception("GeoJSON parse failed")
            raise HTTPException(400, "Invalid GeoJSON geometry")
    else:
        raise HTTPException(status_code=400, detail="Provide 'wkt' or 'geojson'")

    if not geom.is_valid:
        geom = geom.buffer(0)

    wkt_str = geom.wkt
    p.aoi_wkt = wkt_str
    p.aoi_geom = from_shape(geom, srid=4326)

    session.add(p)
    session.commit()
    session.refresh(p)
    return ProjectOut(
        id=p.id, name=p.name, country=p.country, commodity=p.commodity,
        description=p.description, aoi_wkt=p.aoi_wkt, analyses_count=p.analyses_count or 0
    )


@router.post("/{project_id}/aoi/upload", response_model=ProjectOut)
@limiter.limit("10/minute")
async def upload_aoi_file(
    request: Request,
    project_id: int,
    file: UploadFile = File(...),
    user: str = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    """Upload AOI file (.geojson, .json, or .zip shapefile).
    Max 50 MB. Zip files checked for decompression bomb protection.
    """
    contents = await file.read()
    if len(contents) > MAX_UPLOAD_BYTES:
        raise HTTPException(413, detail=f"File too large. Maximum size is {MAX_UPLOAD_BYTES // (1024*1024)} MB.")
    if len(contents) == 0:
        raise HTTPException(400, detail="Empty file.")

    fname = (file.filename or "").lower()

    try:
        if fname.endswith((".geojson", ".json")):
            gdf = gpd.read_file(BytesIO(contents))
        elif fname.endswith(".zip"):
            # Zip bomb protection: check uncompressed size via zipfile
            import zipfile
            import io
            try:
                with zipfile.ZipFile(io.BytesIO(contents)) as zf:
                    total_size = sum(info.file_size for info in zf.infolist())
                    if total_size > MAX_UNCOMPRESSED_ZIP_BYTES:
                        raise HTTPException(413, detail="Zip file decompresses to too large. Maximum 200 MB.")
            except zipfile.BadZipFile:
                raise HTTPException(400, detail="Invalid zip file.")
            except HTTPException:
                raise

            with tempfile.NamedTemporaryFile(delete=False, suffix=".zip") as tmp:
                tmp.write(contents)
                tmp_path = tmp.name
            try:
                gdf = gpd.read_file(f"zip://{tmp_path}")
            finally:
                try:
                    os.unlink(tmp_path)
                except OSError:
                    pass
        else:
            raise HTTPException(
                status_code=400,
                detail="Unsupported file type. Upload .geojson, .json, or .zip with Shapefile contents."
            )

        if gdf is None or gdf.empty or gdf.geometry is None:
            raise HTTPException(400, "No valid geometries found in file.")

        geom = gdf.geometry.unary_union if len(gdf) > 1 else gdf.geometry.iloc[0]

        if gdf.crs is not None:
            try:
                epsg = gdf.crs.to_epsg()
            except Exception:
                epsg = None
            if epsg != 4326:
                gdf = gdf.to_crs(epsg=4326)
                geom = gdf.geometry.unary_union if len(gdf) > 1 else gdf.geometry.iloc[0]

        if not geom.is_valid:
            geom = geom.buffer(0)

        if geom.geom_type not in ("Polygon", "MultiPolygon"):
            if hasattr(geom, "geoms"):
                polys = [g for g in geom.geoms if g.geom_type in ("Polygon", "MultiPolygon")]
                if polys:
                    from shapely.geometry import MultiPolygon
                    geom = MultiPolygon(polys) if len(polys) > 1 else polys[0]

        wkt_str = geom.wkt

        proj = session.get(DBProject, project_id)
        if not proj:
            raise HTTPException(404, detail="Project not found")

        proj.aoi_wkt = wkt_str
        proj.aoi_geom = from_shape(geom, srid=4326)

        session.add(proj)
        session.commit()
        session.refresh(proj)

        return ProjectOut(
            id=proj.id, name=proj.name, country=proj.country, commodity=proj.commodity,
            description=proj.description, aoi_wkt=proj.aoi_wkt, analyses_count=proj.analyses_count or 0,
        )

    except HTTPException:
        raise
    except Exception:
        logger.exception("AOI file upload failed")
        raise HTTPException(status_code=400, detail="Failed to parse AOI file.")
