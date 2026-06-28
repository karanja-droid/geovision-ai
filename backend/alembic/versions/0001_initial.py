"""Initial migration: PostGIS extension + core tables (Project, MineralOccurrence, ProspectivityRun)

Revision ID: 0001
Revises: 
Create Date: 2026-06-28
"""
from alembic import op
import sqlalchemy as sa
from geoalchemy2 import Geometry

# revision identifiers, used by Alembic.
revision = '0001'
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Enable PostGIS
    op.execute("CREATE EXTENSION IF NOT EXISTS postgis;")

    # Projects
    op.create_table(
        'projects',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('name', sa.String(), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('country', sa.String(), nullable=False, server_default='Zambia'),
        sa.Column('commodity', sa.String(), nullable=False, server_default='Cu'),
        sa.Column('created_at', sa.DateTime(), server_default=sa.func.now()),
        sa.Column('aoi_wkt', sa.Text(), nullable=True),
        sa.Column('aoi_geom', Geometry('POLYGON', srid=4326), nullable=True),
        sa.Column('analyses_count', sa.Integer(), server_default='0'),
    )

    # Known mineral occurrences (for overlay + validation)
    op.create_table(
        'mineral_occurrences',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('name', sa.String(), nullable=False),
        sa.Column('commodity', sa.String(), nullable=False),
        sa.Column('latitude', sa.Float(), nullable=False),
        sa.Column('longitude', sa.Float(), nullable=False),
        sa.Column('region', sa.String(), server_default='Copperbelt'),
        sa.Column('deposit_type', sa.String(), nullable=True),
        sa.Column('geom', Geometry('POINT', srid=4326), nullable=True),
    )

    # Prospectivity runs (results stored as JSON for Phase 0 speed)
    op.create_table(
        'prospectivity_runs',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('project_id', sa.Integer(), sa.ForeignKey('projects.id'), nullable=False),
        sa.Column('aoi_geojson', sa.Text(), nullable=False),
        sa.Column('model_name', sa.String(), server_default='demo_xgb_v0'),
        sa.Column('status', sa.String(), server_default='completed'),
        sa.Column('created_at', sa.DateTime(), server_default=sa.func.now()),
        sa.Column('results_json', sa.Text(), nullable=True),
    )

    # Helpful indexes
    op.create_index('idx_projects_aoi_geom', 'projects', ['aoi_geom'], postgresql_using='gist')
    op.create_index('idx_occurrences_geom', 'mineral_occurrences', ['geom'], postgresql_using='gist')


def downgrade() -> None:
    op.drop_index('idx_occurrences_geom', table_name='mineral_occurrences')
    op.drop_index('idx_projects_aoi_geom', table_name='projects')
    op.drop_table('prospectivity_runs')
    op.drop_table('mineral_occurrences')
    op.drop_table('projects')
    # Note: we usually leave the extension
