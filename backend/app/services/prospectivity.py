"""
Simple prospectivity service for Phase 0 MVP demo.
Uses distance to known Copperbelt deposits as a strong, geologically-plausible signal.
Easy to replace with real XGBoost / feature store in Phase 2.

Heavily inspired by (but reimplemented cleanly from) high-value patterns in local reference projects.
"""

from typing import List, Dict, Any
import math
from data.seed.copperbelt_deposits import COPPERBELT_DEPOSITS, get_deposits_geojson
from backend.app.models.prospectivity import ProspectivityTarget, PredictResponse

def _haversine(lat1, lon1, lat2, lon2):
    R = 6371.0  # km
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = (math.sin(dlat/2)**2 +
         math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlon/2)**2)
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1-a))
    return R * c


def run_demo_prospectivity(aoi_geojson: Dict[str, Any], commodity: str = "Cu", n_targets: int = 12) -> PredictResponse:
    """
    Return ranked targets + simple "heatmap" points.
    For demo we score every known deposit + a grid of candidates around the AOI centroid.
    """
    # Naive centroid from first polygon ring (good enough for demo)
    coords = aoi_geojson["features"][0]["geometry"]["coordinates"][0] if "features" in aoi_geojson else [[27.8, -12.4]]
    center_lon = sum(p[0] for p in coords) / len(coords)
    center_lat = sum(p[1] for p in coords) / len(coords)

    candidates = []
    # Add known deposits (strong prior)
    for d in COPPERBELT_DEPOSITS:
        if commodity != "multi" and d.commodity != commodity and not (commodity == "Cu" and d.commodity in ("Cu", "Co")):
            continue
        dist = _haversine(center_lat, center_lon, d.lat, d.lon)
        # Higher score = closer to known + slight commodity bonus
        base = max(0.1, 1.0 - (dist / 120.0))  # decay over ~120km
        score = min(0.98, base * (1.15 if d.commodity == commodity or (commodity == "Cu" and d.commodity == "Co") else 0.9))
        candidates.append({
            "name": d.name,
            "lat": d.lat,
            "lon": d.lon,
            "commodity": d.commodity,
            "score": round(score, 3),
            "confidence": round(0.75 + (score * 0.2), 2)
        })

    # Add some synthetic grid candidates around center for "surface"
    for i in range(25):
        dlat = (i % 5 - 2) * 0.12
        dlon = (i // 5 - 2) * 0.15
        clat = center_lat + dlat
        clon = center_lon + dlon
        # score based on distance to nearest known
        min_dist = min(_haversine(clat, clon, d.lat, d.lon) for d in COPPERBELT_DEPOSITS)
        score = max(0.05, 0.92 - (min_dist / 95))
        candidates.append({
            "name": f"Target-{i}",
            "lat": round(clat, 4),
            "lon": round(clon, 4),
            "commodity": commodity if commodity != "multi" else "Cu",
            "score": round(score, 3),
            "confidence": round(0.6 + score * 0.3, 2)
        })

    # Rank + take top
    candidates.sort(key=lambda x: -x["score"])
    top = candidates[:n_targets]

    targets = [
        ProspectivityTarget(
            id=i,
            name=t["name"],
            lat=t["lat"],
            lon=t["lon"],
            score=t["score"],
            commodity=t["commodity"],
            confidence=t["confidence"],
            key_features={"dist_to_known_km": round(min(_haversine(t["lat"], t["lon"], d.lat, d.lon) for d in COPPERBELT_DEPOSITS), 1)}
        )
        for i, t in enumerate(top)
    ]

    # Very simple "heatmap" as list of points (Streamlit will render nicely)
    map_points = [{"lat": t.lat, "lon": t.lon, "score": t.score} for t in targets[:8]]

    return PredictResponse(
        run_id=hash(str(aoi_geojson)) % 100000,
        targets=targets,
        summary=f"Demo model on {len(top)} targets. Strong signals near known {commodity} occurrences in Copperbelt.",
        map_geojson={"type": "FeatureCollection", "features": [
            {"type": "Feature", "properties": {"score": p["score"]},
             "geometry": {"type": "Point", "coordinates": [p["lon"], p["lat"]]}} for p in map_points
        ]},
        confidence_overall=round(sum(t.score for t in targets) / len(targets), 2)
    )
