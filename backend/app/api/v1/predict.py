from fastapi import APIRouter, Depends, HTTPException, Request
from typing import Dict, Any
from sqlmodel import Session, select
from slowapi import Limiter
from slowapi.util import get_remote_address
import json

from backend.app.models.prospectivity import PredictRequest, PredictResponse
from backend.app.services.prospectivity import run_demo_prospectivity
from backend.app.core.security import get_current_user
from backend.app.database import get_session
from backend.app.models.core import Project as DBProject, MineralOccurrence
from data.seed.copperbelt_deposits import COPPERBELT_DEPOSITS
from geoalchemy2.shape import to_shape
from shapely import wkt as shapely_wkt
from shapely.geometry import shape as shapely_shape

router = APIRouter()
limiter = Limiter(key_func=get_remote_address)


@router.post("/predict", response_model=PredictResponse)
@limiter.limit("20/minute")
async def predict(
    request: Request,
    req: PredictRequest,
    user: str = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    """Demo prospectivity inference. Resolves AOI from project if project_id given."""
    aoi_geojson = req.aoi_geojson

    if req.project_id:
        proj = session.get(DBProject, req.project_id)
        if proj and (proj.aoi_geom or proj.aoi_wkt):
            try:
                if proj.aoi_geom:
                    geom = to_shape(proj.aoi_geom)
                else:
                    geom = shapely_wkt.loads(proj.aoi_wkt)
                aoi_geojson = {
                    "type": "FeatureCollection",
                    "features": [{
                        "type": "Feature",
                        "properties": {},
                        "geometry": geom.__geo_interface__
                    }]
                }
            except Exception:
                pass

    if not aoi_geojson or aoi_geojson == {}:
        aoi_geojson = {
            "type": "FeatureCollection",
            "features": [{
                "type": "Feature",
                "properties": {},
                "geometry": {
                    "type": "Polygon",
                    "coordinates": [[[27.6, -12.3], [28.1, -12.3], [28.1, -12.7], [27.6, -12.7], [27.6, -12.3]]]
                }
            }]
        }

    result = run_demo_prospectivity(aoi_geojson, req.commodity, n_targets=12)
    return result


@router.get("/deposits", response_model=Dict[str, Any])
@limiter.limit("60/minute")
async def get_demo_deposits(
    request: Request,
    user: str = Depends(get_current_user),
):
    """Known occurrences for overlay (Copperbelt demo)."""
    from data.seed.copperbelt_deposits import get_deposits_geojson
    return get_deposits_geojson()


@router.post("/seed-deposits")
@limiter.limit("5/minute")
async def seed_demo_deposits(
    request: Request,
    user: str = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    """Load Copperbelt known deposits into DB."""
    existing = session.exec(select(MineralOccurrence)).all()
    if len(existing) > 5:
        return {"status": "already_seeded", "count": len(existing)}
    
    for d in COPPERBELT_DEPOSITS:
        occ = MineralOccurrence(
            name=d.name, commodity=d.commodity,
            latitude=d.lat, longitude=d.lon, region=d.region
        )
        occ.geom = f"SRID=4326;POINT({d.lon} {d.lat})"
        session.add(occ)
    session.commit()
    return {"status": "seeded", "count": len(COPPERBELT_DEPOSITS)}


@router.get("/deposits-in-aoi/{project_id}")
@limiter.limit("30/minute")
async def deposits_in_aoi(
    request: Request,
    project_id: int,
    user: str = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    """Deposits inside project's AOI."""
    proj = session.get(DBProject, project_id)
    if not proj or not proj.aoi_wkt:
        raise HTTPException(status_code=404, detail="Project or AOI not found")
    
    try:
        aoi_poly = shapely_wkt.loads(proj.aoi_wkt)
    except Exception:
        try:
            gj = json.loads(proj.aoi_wkt)
            aoi_poly = shapely_shape(gj["features"][0]["geometry"] if "features" in gj else gj)
        except Exception:
            raise HTTPException(status_code=400, detail="Invalid AOI geometry")
    
    deposits = session.exec(select(MineralOccurrence)).all()
    inside = []
    for d in deposits:
        if d.geom:
            try:
                pt = shapely_wkt.loads(d.geom.replace("SRID=4326;", ""))
                if pt.within(aoi_poly):
                    inside.append({"id": d.id, "name": d.name, "commodity": d.commodity, "lat": d.latitude, "lon": d.longitude})
            except Exception:
                pass
    
    return {"project_id": project_id, "deposits_inside": inside, "count": len(inside)}
