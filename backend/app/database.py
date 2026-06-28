"""
Database setup (SQLModel + PostGIS via GeoAlchemy2) for GeoVision AI.
Phase 0/1 foundation.
"""

from sqlmodel import SQLModel, create_engine, Session
from geoalchemy2 import Geometry  # PostGIS types
from backend.app.core.config import settings

# Engine (sync for Alembic simplicity in Phase 0; async possible later)
engine = create_engine(settings.database_url, echo=settings.environment == "development")

def get_session():
    with Session(engine) as session:
        yield session

# Base for Alembic (SQLModel works with declarative)
# All models inherit from SQLModel and are registered via import
