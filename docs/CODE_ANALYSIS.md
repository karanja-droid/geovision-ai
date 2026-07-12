# GeoVision AI — Comprehensive Code and Logic Analysis Report

**Prepared by**: Jules, Principal AI Software Engineer
**Date**: July 2026
**Status**: Completed
**Reference Document**: `docs/DEVELOPMENT_LOOP.md`

---

## 1. Directory Structure and Architectural Overview

The GeoVision AI codebase is structured as a modern decoupled web application comprising a **FastAPI backend** and a **Streamlit frontend**. The architecture separates API endpoints, data models, business logic (services), and UI visualization.

```
.
├── backend
│   ├── alembic                       # DB migration folders
│   │   └── versions
│   │       └── 0001_initial.py       # Initial schema creation script
│   ├── app
│   │   ├── api
│   │   │   └── v1
│   │   │       ├── predict.py        # Prospectivity prediction and seed routes
│   │   │       ├── projects.py       # Project creation, listing, and AOI uploads
│   │   │       └── weather.py        # Real-time weather proxy routes
│   │   ├── core
│   │   │   ├── config.py             # Settings using Pydantic BaseSettings
│   │   │   └── security.py           # Basic authentication check dependencies
│   │   ├── models
│   │   │   ├── core.py               # SQLModel schemas with PostGIS extensions
│   │   │   └── prospectivity.py      # Request/Response validation schemas
│   │   ├── services
│   │   │   ├── prospectivity.py      # Core ranking algorithm & math helper
│   │   │   └── weather.py            # Open-Meteo REST API wrapper & caching
│   │   ├── database.py               # Engine creation & session generation
│   │   └── main.py                   # App entrypoint and startup/shutdown lifecycle
│   └── Dockerfile                    # Multi-stage production container definition
├── streamlit_app
│   ├── app.py                        # Streamlit visual application and logic
│   └── Dockerfile                    # Frontend container definition
├── data
│   └── seed
│       └── copperbelt_deposits.py    # Calibration data for Copperbelt deposits
├── tests
│   └── test_api.py                   # Automated REST API contracts verification
├── docs
│   ├── CODE_ANALYSIS.md              # [This Document] Full architectural audit
│   └── DEVELOPMENT_LOOP.md           # Product roadmap and feature requirements
├── docker-compose.yml                # Multi-service local execution orchestration
├── render.yaml                       # Cloud infrastructure deployment blueprints
└── pyproject.toml                    # Poetry/PEP 518 dependencies and metadata configuration
```

---

## 2. Database Schema and Georelational Models

The database tier runs on **PostgreSQL 16** with **PostGIS 3.4**. The schemas are defined using **SQLModel** (which merges SQLAlchemy and Pydantic) and **GeoAlchemy2** for spatial types.

### 2.1 Table: `projects`
- **Class**: `Project`
- **Columns**:
  - `id` (Integer, Primary Key): Autoincremented identifier.
  - `name` (String, Non-Nullable): Project title.
  - `description` (String, Nullable): Optional summary.
  - `country` (String, default `"Zambia"`): Location context.
  - `commodity` (String, default `"Cu"`): Primary exploration target (e.g. Cu, Co, Li).
  - `created_at` (DateTime, default `utcnow`): Ingestion timestamp.
  - `aoi_wkt` (String, Nullable): WKT (Well-Known Text) representation of the Area of Interest.
  - `aoi_geom` (Geometry('POLYGON', srid=4326), Nullable): Binary representation of the AOI polygon.
  - `analyses_count` (Integer, default `0`): Running count of prospectivity models executed.

### 2.2 Table: `mineral_occurrences`
- **Class**: `MineralOccurrence`
- **Columns**:
  - `id` (Integer, Primary Key): Identifier.
  - `name` (String, Non-Nullable): Known mine or deposit name.
  - `commodity` (String, Non-Nullable): Mineral abbreviation (Cu/Co/Li).
  - `latitude` (Float, Non-Nullable)
  - `longitude` (Float, Non-Nullable)
  - `region` (String, default `"Copperbelt"`): Region context.
  - `deposit_type` (String, Nullable): Geological classification.
  - `geom` (Geometry('POINT', srid=4326), Nullable): Spatial Point location.

### 2.3 Table: `prospectivity_runs`
- **Class**: `ProspectivityRun`
- **Columns**:
  - `id` (Integer, Primary Key): Unique run identifier.
  - `project_id` (Integer, Foreign Key pointing to `projects.id`)
  - `aoi_geojson` (String, Non-Nullable): Stored GeoJSON query payload.
  - `model_name` (String, default `"demo_xgb_v0"`)
  - `status` (String, default `"completed"`)
  - `created_at` (DateTime, default `utcnow`)
  - `results_json` (String, Nullable): Serialized dictionary of targets and statistics.

---

## 3. Backend API Architecture & Routing

FastAPI exposes three dedicated routers to partition responsibilities cleanly:

### 3.1 Project Resource (`/api/v1/projects`)
- `POST ""` - Creates a new project instance.
- `GET ""` - Lists all projects (automatically seeds a default *Copperbelt Demo Project* if none exist).
- `GET "/{project_id}"` - Returns a specific project.
- `POST "/{project_id}/aoi"` - Sets an AOI manually from raw WKT or GeoJSON strings.
- `POST "/{project_id}/aoi/upload"` - Supports uploading spatial files (`.geojson`, `.json`, or `.zip` containing a Shapefile).

### 3.2 Prospectivity Inference Engine (`/api/v1`)
- `POST "/predict"` - Runs the resource assessment heuristic model on an AOI.
- `GET "/deposits"` - Exposes all pre-loaded mineral occurrences as a GeoJSON FeatureCollection.
- `POST "/seed-deposits"` - Triggers seeding of reference Copperbelt occurrences into PostgreSQL.
- `GET "/deposits-in-aoi/{project_id}"` - Runs a boundary containment query, filtering known deposits that are inside the selected project's AOI.

### 3.3 Weather Context Engine (`/api/v1`)
- `GET "/weather"` - Standard point query returning real-time and forecast parameters from Open-Meteo.
- `GET "/weather/aoi-summary"` - Shorthand endpoint query optimized for the center of the current project.

---

## 4. Deep-Dive Business Logic Analysis

### 4.1 Boundary Geometry Processing (Shapefile / GeoJSON Uploads)
Within `projects.py`, the `upload_aoi_file` handler implements professional GIS data pipeline requirements:
1. **Dynamic File Type Parsing**: Checks filenames. For JSON files, reads using standard file stream. For ZIP archives, copies files into a temporary directory so `geopandas` can safely unpack and index `.shp`, `.shx`, and `.dbf` side-cars using the virtual file syntax: `zip://<tmp_path>`.
2. **Coordinate Reference System (CRS) Normalization**: Inspects the CRS of the uploaded dataset. If the file is not in standard geographic coordinates (EPSG:4326), it uses high-precision reprojection via `.to_crs(epsg=4326)`.
3. **Geometry Cleaning and Simplification**: Resolves degenerate self-intersections or overlaps using zero-distance buffers: `geom = geom.buffer(0)`.
4. **Boundary Aggregation**: Resolves multi-feature geometries (such as multiple lease parcels) into a single cohesive boundary polygon using `unary_union`.
5. **Double Datastore Ingestion**: Simultaneously persists a human-readable representation in `aoi_wkt` and a spatially indexed binary representation using GeoAlchemy2’s `from_shape(geom, srid=4326)`.

### 4.2 Proximity-Based Target Ranking (Geological Heuristics)
Inside `services/prospectivity.py`, the `run_demo_prospectivity` algorithm represents a geologically calibrated proximity scoring engine:
1. **Geometric Centroid Calculation**: Resolves the exact mathematical center coordinate of the boundary polygon loop:
   $$\text{Lat}_{c} = \frac{\sum_{i=1}^{k} \text{Lat}_i}{k}, \quad \text{Lon}_{c} = \frac{\sum_{i=1}^{k} \text{Lon}_i}{k}$$
2. **Haversine Geodetic Displacements**: Calculates the great-circle distance between the centroid and pre-loaded deposits across the earth's curved ellipsoid:
   $$d = 2 R \arcsin\left(\sqrt{\sin^2\left(\frac{\Delta \phi}{2}\right) + \cos(\phi_1)\cos(\phi_2)\sin^2\left(\frac{\Delta \lambda}{2}\right)}\right)$$
3. **Calibrated Decay Multiplier**: Models exploration potential decay. Scores decrease linearly as a function of the distance to known deposits, with a maximum search radius of 120km:
   $$\text{Base Score} = \max\left(0.1, 1.0 - \frac{\text{Distance}}{120.0}\right)$$
4. **Commodity Affinity Bias**: Upweights targets matching the project's primary commodity by a factor of `1.15`, while penalizing mismatches by `0.9`. Output scores are capped at a high-validity limit of `0.98`.
5. **Confidence Modeling**: Formulates target confidence based on geological proximity:
   $$\text{Confidence} = 0.75 + (0.2 \times \text{Score})$$

### 4.3 Real-Time Weather Integration & Smart Thread Caching
Inside `services/weather.py`, weather fetches utilize Open-Meteo REST APIs:
1. **Operational Variable Queries**: Fetches variables critical to geoscientists (apparent temperature for heat index planning, cloud cover for drone operations, precipitation totals for flood risks, wind velocity for safety).
2. **Precision Rounding Cache Keys**: Creates cache keys using lat/lon inputs rounded to 4 decimal places. This ensures adjacent queries are collapsed to a single coordinate cache bucket.
3. **Temporal In-Memory Decay**: Stores cached values in a global module dictionary alongside execution timestamps. A **10-minute cache validation window (600 seconds)** is enforced. If a query falls within the window, it retrieves values instantaneously from memory.

---

## 5. Streamlit Frontend Design

The frontend user interface is built as a single-page interactive dashboard using `streamlit`, `folium`, and `streamlit-folium`:
1. **Dynamic Workspace Selection**: Feeds available projects from the FastAPI `/api/v1/projects` endpoint. Falls back to a local mock project if the service is unreachable.
2. **Double-Ended Ingestion Control**: Supports typing/pasting raw coordinates/WKT or drag-and-dropping file formats (.geojson/.zip) with real-time UI uploads.
3. **Interactive Cartographic Map**:
   - Renders map backgrounds centered on the Copperbelt region.
   - Plots known deposits dynamically using interactive, clickable CircleMarkers colored by commodity (Blue: Copper, Green: Cobalt, Purple: Lithium).
   - Draws target prediction nodes in red circles, sized proportionally to their calculated scores.
   - Adds interactive, layered popup details.
4. **On-The-Fly PDF Ingestion Report**: Uses `reportlab` to compile a professional, multi-page, structured exploration report containing summary descriptions, timestamps, metadata sources, and coordinates of ranked targets.

---

## 6. Identified Technical Debt, Bugs, & Security Review

During our comprehensive audit, the following engineering gaps were identified:

1. **`set_aoi` GeoJSON Serialization Bug**
   * **Location**: `backend/app/api/v1/projects.py`, line 96
   * **Issue**: If a client provides a GeoJSON dict instead of WKT to `set_aoi`, the handler serializes the entire GeoJSON string directly into the `aoi_wkt` field: `p.aoi_wkt = str(aoi["geojson"])`. This makes `aoi_wkt` store a stringified python dictionary (e.g. `"{'type': 'Feature', ...}"`), which is invalid WKT!
   * **Consequence**: Spatial parsing fallbacks in endpoints like `deposits-in-aoi` may throw unhandled parsing exceptions when attempting to load this field with `shapely.wkt.loads()`. Furthermore, `aoi_geom` is completely omitted in this flow.
   * **Mitigation**: Parse the GeoJSON input with `shapely.geometry.shape()`, extract its WKT via `.wkt`, and set both `aoi_wkt` and `aoi_geom` using `from_shape(shape, srid=4326)`.

2. **Isolated In-Memory Caching in Clustered Environments**
   * **Location**: `backend/app/services/weather.py`, line 15
   * **Issue**: The `_cache` dictionary is stored as a global module-level dictionary in python memory. In production, FastAPI is served using multiple independent worker processes (e.g. `uvicorn --workers` or multiple containers behind load-balancers on Render).
   * **Consequence**: Workers cannot share their caches. An endpoint hitting Worker A won't cache hits on Worker B, leading to duplicate upstream API requests.
   * **Mitigation**: Replace the Python dictionary cache with a shared Redis cache layer, or configure short-term cache headers in FastAPI middleware.

3. **In-Memory SQLModel Automatic Tables Fallback**
   * **Location**: `backend/app/main.py`, line 28
   * **Issue**: The application relies on `SQLModel.metadata.create_all(bind=engine)` during the FastAPI lifespan startup hook. While useful for rapid prototyping, this ignores schema evolution and conflicts with professional Alembic workflows.
   * **Consequence**: Direct table creation on startup can conflict with migration locks, hide schema discrepancies, or fail if database permissions do not allow table creation.
   * **Mitigation**: Remove `create_all` from main app lifespan and force all schema configurations to be driven exclusively via Alembic migrations.

4. **Self-Closing Geometry Arithmetic Averaging Bias**
   * **Location**: `backend/app/services/prospectivity.py`, line 15
   * **Issue**: The centroid coordinates calculation in `run_demo_prospectivity` computes a simple average of the polygon's coordinates list. Because WKT polygons are self-closing (meaning coordinate 1 matches coordinate N), coordinate 1 is weighted twice.
   * **Consequence**: Centroids of small or complex shapes are slightly skewed, impacting Haversine geodetic distance calculations.
   * **Mitigation**: Convert the coordinate list to a Shapely `Polygon` object and retrieve the exact mathematical center of mass using the `.centroid` attribute.

5. **Permissive Authentication Bypass**
   * **Location**: `backend/app/core/security.py`, line 8
   * **Issue**: The security dependency `get_current_user` has `auto_error=False` on `HTTPBearer`. If credentials are omitted, it returns a default `"demo-user"`.
   * **Consequence**: This allows complete bypass of backend authorization, which is ideal for MVP demos but constitutes a major vector in deployment environments.
   * **Mitigation**: Set `auto_error=True` on `HTTPBearer` and integrate standard token authorization (e.g. JWT) for production environments.
