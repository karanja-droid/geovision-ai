import pytest
from fastapi.testclient import TestClient
from backend.app.main import app

client = TestClient(app)
AUTH_HEADER = {"Authorization": "Bearer demo-token"}


# --- Health / System ---

def test_health():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "healthy"


def test_root():
    r = client.get("/")
    assert r.status_code == 200
    assert "docs" in r.json()


# --- Auth ---

def test_unauthenticated_returns_401():
    r = client.get("/api/v1/projects")
    assert r.status_code == 401


def test_bad_token_returns_401():
    r = client.get("/api/v1/projects", headers={"Authorization": "Bearer wrong-token"})
    assert r.status_code == 401


def test_valid_token_works():
    r = client.get("/api/v1/projects", headers=AUTH_HEADER)
    assert r.status_code == 200


# --- Projects CRUD ---

def test_create_project():
    r = client.post("/api/v1/projects", json={
        "name": "Test Project",
        "country": "Zambia",
        "commodity": "Cu",
    }, headers=AUTH_HEADER)
    assert r.status_code == 200
    data = r.json()
    assert data["name"] == "Test Project"
    assert "id" in data


def test_list_projects():
    r = client.get("/api/v1/projects", headers=AUTH_HEADER)
    assert r.status_code == 200
    assert isinstance(r.json(), list)


def test_get_project_by_id():
    # Create first
    create = client.post("/api/v1/projects", json={
        "name": "Get Test", "country": "Zambia", "commodity": "Cu"
    }, headers=AUTH_HEADER)
    pid = create.json()["id"]

    r = client.get(f"/api/v1/projects/{pid}", headers=AUTH_HEADER)
    assert r.status_code == 200
    assert r.json()["name"] == "Get Test"


def test_get_missing_project_returns_404():
    r = client.get("/api/v1/projects/99999", headers=AUTH_HEADER)
    assert r.status_code == 404


# --- AOI ---

def test_set_aoi_wkt():
    create = client.post("/api/v1/projects", json={
        "name": "AOI Test", "country": "Zambia", "commodity": "Cu"
    }, headers=AUTH_HEADER)
    pid = create.json()["id"]

    wkt = "POLYGON((27.6 -12.3, 28.1 -12.3, 28.1 -12.7, 27.6 -12.7, 27.6 -12.3))"
    r = client.post(f"/api/v1/projects/{pid}/aoi", json={"wkt": wkt}, headers=AUTH_HEADER)
    assert r.status_code == 200
    assert r.json()["aoi_wkt"] is not None


def test_set_aoi_geojson():
    create = client.post("/api/v1/projects", json={
        "name": "AOI GeoJSON Test", "country": "Zambia", "commodity": "Cu"
    }, headers=AUTH_HEADER)
    pid = create.json()["id"]

    geojson = {
        "type": "Polygon",
        "coordinates": [[[27.6, -12.3], [28.1, -12.3], [28.1, -12.7], [27.6, -12.7], [27.6, -12.3]]]
    }
    r = client.post(f"/api/v1/projects/{pid}/aoi", json={"geojson": geojson}, headers=AUTH_HEADER)
    assert r.status_code == 200
    assert r.json()["aoi_wkt"] is not None


def test_set_aoi_invalid_wkt():
    create = client.post("/api/v1/projects", json={
        "name": "Bad AOI", "country": "Zambia", "commodity": "Cu"
    }, headers=AUTH_HEADER)
    pid = create.json()["id"]

    r = client.post(f"/api/v1/projects/{pid}/aoi", json={"wkt": "NOT VALID WKT"}, headers=AUTH_HEADER)
    assert r.status_code == 400


def test_set_aoi_missing_project():
    r = client.post("/api/v1/projects/99999/aoi",
        json={"wkt": "POINT(0 0)"}, headers=AUTH_HEADER)
    assert r.status_code == 404


# --- Predict ---

def test_predict_contract():
    aoi = {
        "type": "FeatureCollection",
        "features": [{"type": "Feature", "geometry": {"type": "Polygon", "coordinates": [[[27.6,-12.3],[28.1,-12.3],[28.1,-12.7],[27.6,-12.7],[27.6,-12.3]]]}}]
    }
    r = client.post("/api/v1/predict", json={"aoi_geojson": aoi, "commodity": "Cu"}, headers=AUTH_HEADER)
    assert r.status_code == 200
    data = r.json()
    assert "targets" in data
    assert len(data["targets"]) > 0
    assert 0 <= data["targets"][0]["score"] <= 1
    assert "run_id" in data
    assert "summary" in data


def test_predict_with_project_id():
    create = client.post("/api/v1/projects", json={
        "name": "Predict Test", "country": "Zambia", "commodity": "Cu"
    }, headers=AUTH_HEADER)
    pid = create.json()["id"]

    wkt = "POLYGON((27.6 -12.3, 28.1 -12.3, 28.1 -12.7, 27.6 -12.7, 27.6 -12.3))"
    client.post(f"/api/v1/projects/{pid}/aoi", json={"wkt": wkt}, headers=AUTH_HEADER)

    r = client.post("/api/v1/predict", json={
        "aoi_geojson": {}, "commodity": "Cu", "project_id": pid
    }, headers=AUTH_HEADER)
    assert r.status_code == 200
    assert len(r.json()["targets"]) > 0


# --- Deposits ---

def test_get_deposits():
    r = client.get("/api/v1/deposits", headers=AUTH_HEADER)
    assert r.status_code == 200
    data = r.json()
    assert data["type"] == "FeatureCollection"
    assert len(data["features"]) > 0


def test_seed_deposits():
    r = client.post("/api/v1/seed-deposits", headers=AUTH_HEADER)
    assert r.status_code == 200
    assert r.json()["status"] in ("seeded", "already_seeded")


# --- Weather ---

def test_weather_endpoint():
    r = client.get("/api/v1/weather", params={"lat": -12.5, "lon": 27.9, "days": 1}, headers=AUTH_HEADER)
    assert r.status_code == 200
    data = r.json()
    assert "current" in data
    assert "source" in data


def test_weather_aoi_summary():
    r = client.get("/api/v1/weather/aoi-summary", params={"lat": -12.5, "lon": 27.9}, headers=AUTH_HEADER)
    assert r.status_code == 200
    assert "current" in r.json()


# --- Config ---

def test_cors_origins_parsed():
    from backend.app.core.config import Settings
    s = Settings(backend_cors_origins="https://a.com,https://b.com")
    assert s.backend_cors_origins == ["https://a.com", "https://b.com"]


def test_cors_origins_list():
    from backend.app.core.config import Settings
    s = Settings(backend_cors_origins=["https://a.com"])
    assert s.backend_cors_origins == ["https://a.com"]
