# GeoVision AI 🌍⚒️

**AI-powered geospatial mineral prospectivity platform for Southern Africa (starting with Copper, Cobalt, and Lithium).**

Clean, structured implementation of the [DEVELOPMENT_LOOP.md](./docs/DEVELOPMENT_LOOP.md) — a disciplined iterative framework for solo technical founders to go from zero to deployed MVP with low technical debt and visible progress every cycle.

> **Current Status**: Phase 0 + Phase 1 advanced (latest). Full AOI (upload + interactive drawing), real-time weather (Open-Meteo integration with widget, map clicks, PDF snapshots), metadata basics, professional context. See updated DEVELOPMENT_LOOP.md and feature branches for weather + drawing details. MVP flow now includes operational weather data per the enhanced doc.

---

## Vision & MVP (from DEVELOPMENT_LOOP.md)

A logged-in user can:
1. Create/select a project and define an Area of Interest (AOI) in Zambia, DRC, Zimbabwe, Tanzania, or Mozambique.
2. Run an AI prospectivity model (initially Copper or multi-commodity).
3. See an interactive map with:
   - Prospectivity heatmap / probability surface
   - Known mineral occurrences overlaid (color-coded by commodity)
   - Top 10–20 ranked exploration targets
4. Adjust parameters and re-run.
5. Export results (GeoJSON + PDF report).
6. Save the analysis to their project history.

**Longer-term**: SaaS with team workspaces, advanced models (deep learning, ensembles, Earth Engine), API, continuous improvement from new exploration results.

**Core tech (optimized for speed + power per the Loop)**:
- Backend: FastAPI + Uvicorn
- DB: PostgreSQL + PostGIS + SQLModel + Alembic
- Geospatial: GeoPandas, Shapely, Rasterio...
- ML: scikit-learn / XGBoost (baseline) → PyTorch later
- Frontend (MVP): **Streamlit** (folium / pydeck for maps) — "extremely fast iteration for data/AI apps"
- Deploy: Docker + (future) Render/Fly.io/Railway
- Tooling: uv, ruff, mypy, pytest, GitHub Actions
- Process: Nested macro (4-8wk releases) + inner feature loops (backend/AI first → viz → domain validate on real SA geology → PR)

Full details, phased roadmap, labels, branching, and inner loop definition: [docs/DEVELOPMENT_LOOP.md](./docs/DEVELOPMENT_LOOP.md)

---

## Quick Start (Docker — recommended)

```bash
git clone https://github.com/karanja-droid/geovision-ai.git
cd geovision-ai
cp .env.example .env   # edit if desired (defaults work for local)

docker compose up --build
```

- **Streamlit UI** (MVP frontend): http://localhost:8501
- **FastAPI docs**: http://localhost:8000/docs
- **Postgres** (PostGIS): localhost:5432 (user: geovision / pass: geovision123 / db: geovision)

In the Streamlit app:
- Select or create a Project + define AOI (paste WKT or simple coords for Copperbelt demo).
- Click **Run Prospectivity**.
- Explore the interactive map (deposits + probability surface + top targets).
- Adjust, re-run, export GeoJSON or PDF report.

Pre-seeded "Copperbelt Demo Project" for instant demo (realistic deposits around Konkola, Nchanga, Mufulira etc.).

## Local Development (without full Docker)

Requires uv (or pip) + Docker for the DB.

```bash
# uv (fast, recommended)
curl -LsSf https://astral.sh/uv/install.sh | sh
uv sync --extra dev   # or uv pip install -e ".[dev]"

# Start only Postgres (or use the compose service)
docker compose up -d postgres

# Run migrations
cd backend
alembic upgrade head

# Backend
uvicorn app.main:app --reload --port 8000

# In another terminal: Streamlit
cd ..
streamlit run streamlit_app/app.py --server.port 8501
```

Run tests:
```bash
pytest
ruff check .
mypy backend streamlit_app
```

---

## Architecture (Mermaid)

```mermaid
flowchart TD
    subgraph User["User (Geologist / Explorer)"]
        UI[Streamlit UI]
    end
    UI -->|Create Project + AOI (WKT/GeoJSON)| API[FastAPI Backend]
    API --> DB[(PostGIS<br/>Projects, AOIs,<br/>Occurrences, Runs)]
    API --> FS[Feature Store<br/>(GeoPandas + spatial joins + zonal stats)]
    FS --> ML[Prospectivity Model<br/>(XGBoost baseline)]
    ML -->|Probability surface + ranked targets| API
    API --> UI
    UI -->|Interactive map (folium/pydeck)<br/>+ table + exports| User
    UI --> PDF[GeoJSON + PDF Report]
```

Backend-first + AI core, then visualization (per inner loop).

---

## Repository Layout (Phase 0)

```
.
├── .github/
│   └── workflows/ci.yml
├── backend/
│   ├── app/
│   │   ├── main.py
│   │   ├── core/
│   │   ├── api/v1/ (projects, aois, predict)
│   │   ├── models/ (SQLModel + geometry)
│   │   └── services/ (feature_store, prospectivity)
│   └── alembic/
├── streamlit_app/
│   └── app.py                 # Full MVP UI + map + exports
├── data/seed/                 # Copperbelt demo deposits
├── notebooks/
│   └── 01_copperbelt_prospectivity.ipynb
├── docs/DEVELOPMENT_LOOP.md   # The guiding process doc (read this!)
├── docker-compose.yml
├── pyproject.toml             # uv + ruff/mypy/pytest
├── README.md
└── ...
```

See DEVELOPMENT_LOOP.md for the full phased roadmap (Phase 0 done → Phase 1 data/projects → Phase 2 AI core → Phase 3 viz → ...).

---

## GitHub Process (how we work)

- Labels, milestones, and issues created as part of Phase 0.
- Lightweight Git Flow on `feature/*` / `fix/*` branches.
- PRs even as solo dev (link issues, evidence of geological validation on Copperbelt data, checklist).
- See labels: `type:*`, `component:*` (backend/ai-ml/geospatial/data/frontend), `priority:P0/P1/P2`, `size:*`, `region:southern-africa`, `mineral:cu|co|li`, `status:*`.
- Current milestone: `mvp-foundation`.

All issues for this work are tagged and linked in the PR.

---

## Contributing / Next Steps

This is the canonical clean implementation of the Loop.

- Read [docs/DEVELOPMENT_LOOP.md](./docs/DEVELOPMENT_LOOP.md) for the exact process.
- Pick an open issue (start with Phase 1 data layer).
- Follow the inner loop: design (issue + quick wireframe/API contract) → backend/AI → Streamlit viz → validate on real Southern Africa geology (Copperbelt first) → polish + PR.

High-value prior work (data processors, Copperbelt samples, prospectivity patterns) lives in sibling local projects and will be surgically adapted in later phases.

Ready when you are, Peter. Let's build something impressive systematically.

---

*Updated as part of Phase 0/1 completion including weather integration per the enhanced DEVELOPMENT_LOOP.md — June 2026.*

## Deployment (beta.geo-miner.com)

The app (Streamlit UI + FastAPI backend + PostGIS) is ready for deployment.

**Recommended: Render (per doc and existing configs in project history)**

1. Push this branch (or merge to main) to GitHub.
2. In [Render](https://render.com) dashboard:
   - New > Blueprint > Connect this GitHub repo.
   - It will parse `render.yaml` and create:
     - geovision-streamlit-beta (UI at beta.geo-miner.com)
     - geovision-backend-beta (API)
     - geovision-db-beta (Postgres)
3. After DB is live:
   - Use Render Shell (for DB service) or external tool:
     `psql $DATABASE_URL -c "CREATE EXTENSION IF NOT EXISTS postgis;"`
   - For backend service: Run `alembic upgrade head` (use Shell in the service, or set preDeployCommand).
4. In Streamlit service > Settings > Custom Domains:
   - Add `beta.geo-miner.com`
   - In your DNS provider (for geo-miner.com):
     - Add CNAME: `beta` -> `geovision-streamlit-beta.onrender.com`
   - Render handles HTTPS.
5. Set env if needed (BACKEND_URL should auto-resolve to the backend service URL; update in dashboard if the hostname changes).
6. Optional: Add custom domain for backend like `api.beta.geo-miner.com` and update BACKEND_URL / CORS.

**Test after deploy:**
- Visit https://beta.geo-miner.com
- Create project + AOI (upload/draw)
- Check weather widget (real-time from Open-Meteo)
- Run prospectivity
- Export PDF (includes weather snapshot)
- Verify /health, /docs on backend if exposed.

**Notes:**
- Free tier: Services sleep; upgrade for prod-like beta.
- PostGIS on free DB: May require paid plan; test.
- Update ALLOWED_ORIGINS/CORS in dashboard for your domains.
- For full prod later: Add staging, custom api domain, monitoring, scale plans.
- See `render.yaml` comments for details.
- Alternative platforms: Fly.io (great Docker support + volumes), Railway.

See DEVELOPMENT_LOOP.md Phase 5 for production notes.

If DNS not resolving or 502s, check Render logs, DB connection, and that PostGIS is enabled.

