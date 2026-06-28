"""
Core domain models (SQLModel + PostGIS) — Phase 0 foundation.
Adapted patterns from high-value local reference work for Southern Africa focus.
"""

from sqlmodel import SQLModel, Field, Column, Relationship
from geoalchemy2 import Geometry
from typing import Optional, List
from datetime import datetime
from geoalchemy2.shape import from_shape, to_shape
from shapely.geometry import Polygon, Point
import json

class Project(SQLModel, table=True):
    __tablename__ = "projects"

    id: Optional[int] = Field(default=None, primary_key=True)
    name: str
    description: Optional[str] = None
    country: str = "Zambia"  # or DRC, Zimbabwe, etc.
    commodity: str = "Cu"    # Cu | Co | Li | multi
    created_at: datetime = Field(default_factory=datetime.utcnow)

    # AOI can be stored as WKT (text) + PostGIS geom for queries
    aoi_wkt: Optional[str] = None
    aoi_geom: Optional[str] = Field(
        default=None,
        sa_column=Column(Geometry("POLYGON", srid=4326))
    )

    # Simple history stub
    analyses_count: int = 0


class MineralOccurrence(SQLModel, table=True):
    """Known deposits / occurrences (seeded for demo + validation)."""
    __tablename__ = "mineral_occurrences"

    id: Optional[int] = Field(default=None, primary_key=True)
    name: str
    commodity: str
    latitude: float
    longitude: float
    region: str = "Copperbelt"
    deposit_type: Optional[str] = None
    geom: Optional[str] = Field(
        default=None,
        sa_column=Column(Geometry("POINT", srid=4326))
    )


class ProspectivityRun(SQLModel, table=True):
    """One analysis run (Phase 2 will flesh this out)."""
    __tablename__ = "prospectivity_runs"

    id: Optional[int] = Field(default=None, primary_key=True)
    project_id: int = Field(foreign_key="projects.id")
    aoi_geojson: str  # store input as GeoJSON text for now
    model_name: str = "demo_xgb_v0"
    status: str = "completed"
    created_at: datetime = Field(default_factory=datetime.utcnow)

    # Results stub (JSON for speed in Phase 0)
    results_json: Optional[str] = None   # targets + metadata
