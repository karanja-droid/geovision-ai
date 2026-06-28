"""
Prospectivity related models (stubs for Phase 0/2).
"""

from sqlmodel import SQLModel, Field
from typing import Optional, List, Dict, Any
from pydantic import BaseModel

class ProspectivityTarget(BaseModel):
    """Ranked target returned by inference."""
    id: int
    name: str
    lat: float
    lon: float
    score: float  # 0-1 prospectivity
    commodity: str
    confidence: float
    key_features: Dict[str, float] = {}  # e.g. distance_to_fault, etc.

class PredictRequest(BaseModel):
    project_id: Optional[int] = None
    aoi_geojson: Dict[str, Any]  # GeoJSON Polygon
    commodity: str = "Cu"
    model: str = "demo"
    params: Dict[str, Any] = {}

class PredictResponse(BaseModel):
    run_id: int
    targets: List[ProspectivityTarget]
    summary: str
    map_geojson: Optional[Dict[str, Any]] = None  # simple grid or points for viz
    confidence_overall: float
