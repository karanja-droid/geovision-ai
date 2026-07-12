"""
Database setup (SQLModel + PostGIS via GeoAlchemy2) for GeoVision AI.
"""

from sqlmodel import SQLModel, create_engine, Session
from geoalchemy2 import Geometry  # noqa: F401 — registers PostGIS types
from backend.app.core.config import settings

engine = create_engine(
    settings.database_url,
    echo=False,
    pool_size=5,
    max_overflow=10,
    pool_pre_ping=True,
)

def get_session():
    with Session(engine) as session:
        yield session
