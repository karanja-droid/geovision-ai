"""
Copperbelt + Southern Africa demo deposits (adapted from high-value local reference data).
Realistic names + approximate coords for Phase 0/1 validation.
"""

from dataclasses import dataclass
from typing import List

@dataclass
class DemoDeposit:
    name: str
    lat: float
    lon: float
    commodity: str
    region: str = "Copperbelt"


COPPERBELT_DEPOSITS: List[DemoDeposit] = [
    DemoDeposit("Konkola", -12.39, 27.80, "Cu"),
    DemoDeposit("Nchanga", -12.52, 27.85, "Cu"),
    DemoDeposit("Mufulira", -12.55, 28.25, "Cu"),
    DemoDeposit("Nkana", -12.82, 28.20, "Cu"),
    DemoDeposit("Chambishi", -12.65, 27.90, "Cu"),
    DemoDeposit("Lumwana", -12.25, 25.85, "Cu"),
    DemoDeposit("Sentinel", -12.60, 25.80, "Cu"),
    DemoDeposit("Konkola North", -12.35, 27.70, "Cu"),
    DemoDeposit("Tenke Fungurume (DRC)", -10.65, 26.15, "Cu"),
    DemoDeposit("Kolwezi (DRC)", -10.72, 25.45, "Cu"),
    DemoDeposit("Bikita (Zim Li)", -19.95, 31.45, "Li"),
    DemoDeposit("Kamativi (Zim)", -18.30, 27.05, "Li"),
    DemoDeposit("Manono (DRC Li)", -7.30, 27.40, "Li"),
    DemoDeposit("Copperbelt Co example", -12.70, 27.95, "Co"),
]

def get_deposits_geojson() -> dict:
    features = []
    for i, d in enumerate(COPPERBELT_DEPOSITS):
        features.append({
            "type": "Feature",
            "properties": {
                "id": i,
                "name": d.name,
                "commodity": d.commodity,
                "region": d.region
            },
            "geometry": {
                "type": "Point",
                "coordinates": [d.lon, d.lat]
            }
        })
    return {"type": "FeatureCollection", "features": features}
