from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from sqlmodel import Session, select
from typing import List, Optional
from pydantic import BaseModel

from backend.app.core.security import get_current_user
from backend.app.database import get_session
from backend.app.models.core import Project as DBProject
from backend.app.data.seed.copperbelt_deposits import COPPERBELT_DEPOSITS

import geopandas as gpd
from io import BytesIO
import tempfile
import os
from geoalchemy2.shape import from_shape
from shapely import wkt as shapely_wkt
from shapely.geometry import shape as shapely_shape
import json

router = APIRouter()

class ProjectIn(BaseModel):
    name: str
    country: str = "Zambia"
    commodity: str = "Cu"
    description: Optional[str] = None
    aoi_wkt: Optional[str] = None

class ProjectOut(ProjectIn):
    id: int
    analyses_count: int = 0

@router.post("", response_model=ProjectOut)
async def create_project(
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
async def list_projects(
    user: str = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    projects = session.exec(select(DBProject)).all()
    if not projects:
        # Seed a demo project for Phase 1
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
            id=p.id,
            name=p.name,
            country=p.country,
            commodity=p.commodity,
            description=p.description,
            aoi_wkt=p.aoi_wkt,
            analyses_count=p.analyses_count or 0
        ) for p in projects
    ]

@router.get("/{project_id}", response_model=ProjectOut)
async def get_project(
    project_id: int, 
    user: str = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    p = session.get(DBProject, project_id)
    if not p:
        raise HTTPException(status_code=404, detail="Project not found")
    return ProjectOut(
        id=p.id,
        name=p.name,
        country=p.country,
        commodity=p.commodity,
        description=p.description,
        aoi_wkt=p.aoi_wkt,
        analyses_count=p.analyses_count or 0
    )

@router.post("/{project_id}/aoi", response_model=ProjectOut)
async def set_aoi(
    project_id: int,
    aoi: dict,  # expects {"wkt": "..."} or {"geojson": {...}}
    user: str = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    """Phase 1 ingestion: set AOI via WKT or GeoJSON for a project.
    Always normalizes geojson input to proper WKT + PostGIS geometry.
    """
    p = session.get(DBProject, project_id)
    if not p:
        raise HTTPException(status_code=404, detail="Project not found")
    
    if "wkt" in aoi:
        wkt_str = aoi["wkt"]
        try:
            geom = shapely_wkt.loads(wkt_str)
        except Exception:
            raise HTTPException(400, "Invalid WKT")
    elif "geojson" in aoi:
        try:
            gj = aoi["geojson"]
            if isinstance(gj, str):
                gj = json.loads(gj)
            # Handle FeatureCollection or single Feature
            if gj.get("type") == "FeatureCollection" and gj.get("features"):
                geom = shapely_shape(gj["features"][0]["geometry"])
            elif gj.get("type") == "Feature":
                geom = shapely_shape(gj["geometry"])
            else:
                geom = shapely_shape(gj)
        except Exception as e:
            raise HTTPException(400, f"Invalid GeoJSON: {e}")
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
async def upload_aoi_file(
    project_id: int,
    file: UploadFile = File(...),
    user: str = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    """Full AOI upload + Shapefile support.

    Accepts:
    - .geojson or .json (GeoJSON FeatureCollection or Feature)
    - .zip containing a Shapefile (.shp + companions)

    Parses with geopandas, normalizes to EPSG:4326 Polygon/MultiPolygon,
    stores WKT in aoi_wkt and proper PostGIS geometry in aoi_geom.
    """
    contents = await file.read()
    fname = (file.filename or "").lower()

    try:
        if fname.endswith((".geojson", ".json")):
            gdf = gpd.read_file(BytesIO(contents))
        elif fname.endswith(".zip"):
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
                detail="Unsupported file. Upload .geojson, .json or a .zip with Shapefile contents."
            )

        if gdf is None or gdf.empty or gdf.geometry is None:
            raise HTTPException(400, "No valid geometries found in file.")

        # Use unary_union or first valid polygon
        geom = gdf.geometry.unary_union if len(gdf) > 1 else gdf.geometry.iloc[0]

        # Reproject if needed
        if gdf.crs is not None:
            try:
                epsg = gdf.crs.to_epsg()
            except:
                epsg = None
            if epsg != 4326:
                gdf = gdf.to_crs(epsg=4326)
                geom = gdf.geometry.unary_union if len(gdf) > 1 else gdf.geometry.iloc[0]

        if not geom.is_valid:
            geom = geom.buffer(0)

        # Prefer single Polygon or MultiPolygon
        if geom.geom_type not in ("Polygon", "MultiPolygon"):
            # Extract polygons if possible (e.g. from GeometryCollection)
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
            id=proj.id,
            name=proj.name,
            country=proj.country,
            commodity=proj.commodity,
            description=proj.description,
            aoi_wkt=proj.aoi_wkt,
            analyses_count=proj.analyses_count or 0,
        )

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to parse AOI file: {str(e)}")
