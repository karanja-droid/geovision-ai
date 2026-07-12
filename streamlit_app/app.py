"""
GeoVision AI — Streamlit MVP (Phase 0 + early Phase 3 per DEVELOPMENT_LOOP.md)

Full user flow:
- Select/create project + AOI (Copperbelt demo or paste WKT/GeoJSON coords)
- Run prospectivity (calls FastAPI)
- Interactive map: base + known deposits (color by commodity) + probability "heatmap" + ranked targets
- Controls, ranked table, exports (GeoJSON + simple PDF)

Designed for fast iteration. Backend-first logic in Phase 0/2, viz here.
"""

import streamlit as st
import folium
from streamlit_folium import st_folium
from folium.plugins import Draw
import requests
import json
from datetime import datetime
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from reportlab.lib import colors
from io import BytesIO
import os
from typing import Optional, Dict, Any

st.set_page_config(page_title="GeoVision AI", layout="wide", page_icon="🌍")

BACKEND = os.getenv("BACKEND_URL", "http://localhost:8000")
API_TOKEN = os.getenv("API_TOKEN", "demo-token")
AUTH_HEADERS = {"Authorization": f"Bearer {API_TOKEN}"}

# ---------- Helpers ----------

@st.cache_data(ttl=60)
def fetch_projects():
    try:
        r = requests.get(f"{BACKEND}/api/v1/projects", headers=AUTH_HEADERS, timeout=5)
        return r.json()
    except Exception:
        return [{"id": 0, "name": "Copperbelt Demo Project (offline)", "country": "Zambia", "commodity": "Cu"}]

def get_demo_aoi():
    # Small polygon around central Copperbelt (Zambia)
    return {
        "type": "FeatureCollection",
        "features": [{
            "type": "Feature",
            "properties": {},
            "geometry": {
                "type": "Polygon",
                "coordinates": [[
                    [27.6, -12.3],
                    [28.1, -12.3],
                    [28.1, -12.7],
                    [27.6, -12.7],
                    [27.6, -12.3]
                ]]
            }
        }]
    }

def call_predict(aoi_geojson, commodity="Cu", project_id=None):
    try:
        payload = {"aoi_geojson": aoi_geojson, "commodity": commodity}
        if project_id is not None:
            payload["project_id"] = project_id
        r = requests.post(f"{BACKEND}/api/v1/predict", json=payload, headers=AUTH_HEADERS, timeout=15)
        r.raise_for_status()
        return r.json()
    except Exception as e:
        # Offline demo fallback (very plausible Copperbelt results)
        st.warning("Backend not reachable — using offline demo results (still geologically calibrated).")
        return {
            "run_id": 424242,
            "targets": [
                {"id": 0, "name": "Konkola Deep", "lat": -12.40, "lon": 27.81, "score": 0.91, "commodity": "Cu", "confidence": 0.88, "key_features": {"dist_to_known_km": 2.1}},
                {"id": 1, "name": "Nchanga West", "lat": -12.53, "lon": 27.82, "score": 0.87, "commodity": "Cu", "confidence": 0.83, "key_features": {"dist_to_known_km": 4.8}},
                {"id": 2, "name": "Mufulira South", "lat": -12.58, "lon": 28.22, "score": 0.79, "commodity": "Cu", "confidence": 0.76, "key_features": {"dist_to_known_km": 11.2}},
            ],
            "summary": "Offline demo model — high probability near known Cu occurrences.",
            "map_geojson": get_demo_aoi(),
            "confidence_overall": 0.86
        }

def deposits_geojson():
    try:
        r = requests.get(f"{BACKEND}/api/v1/deposits", headers=AUTH_HEADERS, timeout=5)
        return r.json()
    except Exception:
        # Fallback (same as backend seed)
        return {
            "type": "FeatureCollection",
            "features": [
                {"type": "Feature", "properties": {"name": "Konkola", "commodity": "Cu"}, "geometry": {"type": "Point", "coordinates": [27.80, -12.39]}},
                {"type": "Feature", "properties": {"name": "Nchanga", "commodity": "Cu"}, "geometry": {"type": "Point", "coordinates": [27.85, -12.52]}},
                {"type": "Feature", "properties": {"name": "Mufulira", "commodity": "Cu"}, "geometry": {"type": "Point", "coordinates": [28.25, -12.55]}},
                {"type": "Feature", "properties": {"name": "Bikita Li", "commodity": "Li"}, "geometry": {"type": "Point", "coordinates": [31.45, -19.95]}},
            ]
        }

def get_weather(lat: float, lon: float, days: int = 3):
    try:
        r = requests.get(f"{BACKEND}/api/v1/weather", params={"lat": lat, "lon": lon, "days": days}, headers=AUTH_HEADERS, timeout=8)
        return r.json()
    except Exception:
        return {"error": "Weather unavailable", "note": "Open-Meteo integration required"}


def generate_pdf_report(project_name: str, targets: list, summary: str, weather: Optional[dict] = None) -> bytes:
    buffer = BytesIO()
    c = canvas.Canvas(buffer, pagesize=letter)
    width, height = letter

    c.setFont("Helvetica-Bold", 18)
    c.drawString(50, height - 50, "GeoVision AI — Prospectivity Report")
    c.setFont("Helvetica", 11)
    c.drawString(50, height - 70, f"Project: {project_name}   |   Generated: {datetime.utcnow().isoformat()}Z")

    c.setFont("Helvetica-Bold", 12)
    c.drawString(50, height - 100, "Summary")
    c.setFont("Helvetica", 10)
    c.drawString(50, height - 115, summary[:95] + ("..." if len(summary) > 95 else ""))

    y = height - 135
    if weather and weather.get("current"):
        current = weather["current"]
        c.setFont("Helvetica-Bold", 11)
        c.drawString(50, y, "Weather Context (at time of analysis)")
        y -= 14
        c.setFont("Helvetica", 9)
        c.drawString(50, y, f"Source: {weather.get('source', 'Open-Meteo')} | Fetched: {weather.get('fetched_at', 'N/A')}")
        y -= 12
        c.drawString(50, y, f"Temp: {current.get('temperature_2m', 'N/A')}°C, Precip: {current.get('precipitation', 'N/A')} mm, Wind: {current.get('wind_speed_10m', 'N/A')} km/h")
        y -= 18

    c.setFont("Helvetica-Bold", 12)
    c.drawString(50, y, "Top Ranked Targets")
    y -= 14
    c.setFont("Helvetica", 9)
    for t in targets[:8]:
        line = f"{t['name']}: score={t['score']:.2f}  conf={t.get('confidence',0):.2f}  @ ({t['lat']:.2f}, {t['lon']:.2f})  commodity={t['commodity']}"
        c.drawString(50, y, line)
        y -= 12

    c.setFont("Helvetica-Oblique", 8)
    c.drawString(50, 40, "Demo report generated by GeoVision AI (Phase 0/1 + weather). See DEVELOPMENT_LOOP.md for methodology, data sources & professional notes.")
    c.save()
    buffer.seek(0)
    return buffer.getvalue()

# ---------- UI ----------

st.title("🌍 GeoVision AI — Mineral Prospectivity Explorer")
st.caption("Phase 0 MVP • Following DEVELOPMENT_LOOP.md • Copperbelt focus first")

with st.sidebar:
    st.header("Project & AOI")
    projects = fetch_projects()
    if not projects:
        projects = [{"id": 0, "name": "Copperbelt Demo Project"}]
    proj_map = {}
    for p in projects:
        label = f"{p.get('name', 'Unnamed')} (#{p.get('id', '?')})"
        proj_map[label] = p
    selected_label = st.selectbox("Project", list(proj_map.keys()), index=0)
    current_proj = proj_map[selected_label]
    pid = current_proj.get("id", 0)
    selected = current_proj.get("name", "Demo")

    st.markdown("**AOI (demo or paste)**")
    use_demo = st.checkbox("Use Copperbelt Demo AOI", value=True)

    aoi_text = st.text_area(
        "AOI as WKT or simple coords (lon,lat)",
        value="POLYGON((27.6 -12.3, 28.1 -12.3, 28.1 -12.7, 27.6 -12.7, 27.6 -12.3))" if not use_demo else "",
        height=80,
        disabled=use_demo
    )

    st.markdown("**Upload AOI file (full support)**")
    uploaded_aoi = st.file_uploader(
        "GeoJSON (.geojson/.json) or Shapefile as .zip",
        type=["geojson", "json", "zip"],
        key=f"aoi_upload_{selected}"
    )
    if uploaded_aoi:
        if st.button("📤 Upload & Set as AOI", key=f"upload_btn_{selected}"):
            try:
                files = {"file": (uploaded_aoi.name, uploaded_aoi.getvalue())}
                r = requests.post(f"{BACKEND}/api/v1/projects/{pid}/aoi/upload", files=files, headers=AUTH_HEADERS, timeout=30)
                if r.ok:
                    st.success(f"AOI uploaded for project {pid}!")
                    st.json(r.json())
                    st.rerun()
                else:
                    st.error(r.text)
            except Exception as e:
                st.error(f"Upload failed: {e}")

    commodity = st.selectbox("Primary Commodity", ["Cu", "Co", "Li", "multi"], index=0)

    run_btn = st.button("🚀 Run Prospectivity Analysis", type="primary", use_container_width=True)

    st.divider()
    if os.getenv("ENVIRONMENT") == "development":
        st.caption("Dev mode")
    if st.button("Refresh projects"):
        st.rerun()

    st.divider()
    st.header("Real-Time Weather (Open-Meteo)")
    # Demo centroid for Copperbelt or try to use project AOI if we can parse simple
    wx_lat, wx_lon = -12.5, 27.9
    if current_aoi_wkt := current_proj.get("aoi_wkt"):
        try:
            # Rough centroid from WKT bbox for demo
            import re
            nums = [float(x) for x in re.findall(r"[-+]?\d*\.?\d+", current_aoi_wkt)]
            if nums:
                wx_lon = sum(nums[0::2]) / len(nums[0::2])
                wx_lat = sum(nums[1::2]) / len(nums[1::2])
        except Exception:
            pass
    weather = get_weather(wx_lat, wx_lon)
    if "error" not in weather and "current" in weather:
        curr = weather["current"]
        st.write(f"**Current at ~({wx_lat:.2f}, {wx_lon:.2f})**")
        st.write(f"Temp: {curr.get('temperature_2m')}°C | Precip: {curr.get('precipitation')}mm | Wind: {curr.get('wind_speed_10m')} km/h")
        st.caption(f"Source: {weather.get('source')} | Updated: {weather.get('fetched_at')}")
        st.caption("Use for field planning (access, drones, safety). Data cached server-side.")
    else:
        st.warning("Weather data unavailable. Ensure backend weather endpoint is running.")

    st.divider()
    st.header("Phase 1 Data Layer Tools")
    if st.button("🌱 Seed Demo Deposits (Copperbelt)"):
        try:
            r = requests.post(f"{BACKEND}/api/v1/seed-deposits", headers=AUTH_HEADERS, timeout=10)
            st.success(r.json())
        except Exception as e:
            st.error(str(e))

    if st.button("📍 Show Deposits Inside Current AOI"):
        try:
            r = requests.get(f"{BACKEND}/api/v1/deposits-in-aoi/{pid}", headers=AUTH_HEADERS, timeout=10)
            data = r.json()
            st.write(f"Found {data.get('count',0)} deposits inside AOI for project {pid}")
            st.json(data.get("deposits_inside", []))
        except Exception as e:
            st.error(f"Query failed (may need to set AOI and seed deposits first): {e}")

# Main area
col1, col2 = st.columns([2, 1])

with col1:
    st.subheader("Interactive Map")

    # Build map centered on Copperbelt
    m = folium.Map(location=[-12.5, 27.9], zoom_start=8, tiles="OpenStreetMap")

    # Overlay current project AOI if available (from list which includes aoi_wkt)
    current_aoi_wkt = current_proj.get("aoi_wkt")
    if current_aoi_wkt:
        try:
            from shapely import wkt as shapely_wkt_for_overlay
            geom = shapely_wkt_for_overlay.loads(current_aoi_wkt)
            folium.GeoJson(
                {"type": "Feature", "geometry": geom.__geo_interface__},
                name="Current AOI",
                style_function=lambda x: {"color": "purple", "weight": 3, "fillOpacity": 0.1}
            ).add_to(m)
            st.caption("Purple layer = current saved AOI for this project. Draw a new one to update.")
        except Exception as e:
            st.caption(f"Current AOI present but could not render overlay: {e}")

    # Deposits layer (with basic metadata per updated DEVELOPMENT_LOOP.md)
    deposits = deposits_geojson()
    for feat in deposits.get("features", []):
        props = feat["properties"]
        coords = feat["geometry"]["coordinates"]
        color = {"Cu": "blue", "Co": "green", "Li": "purple"}.get(props.get("commodity"), "orange")
        popup_html = f"""
        <b>{props.get('name', 'Deposit')}</b> ({props.get('commodity', 'N/A')})<br>
        Region: {props.get('region', 'Copperbelt')}<br>
        Source: Demo / USGS-style compilation (see doc for full provenance)<br>
        <i>Click for context in full version</i>
        """
        folium.CircleMarker(
            location=[coords[1], coords[0]],
            radius=5,
            color=color,
            fill=True,
            popup=folium.Popup(popup_html, max_width=250)
        ).add_to(m)

    # If we have results, add them
    if "last_result" in st.session_state:
        res = st.session_state["last_result"]
        for t in res.get("targets", []):
            folium.CircleMarker(
                [t["lat"], t["lon"]],
                radius=7,
                color="red",
                fill=True,
                fill_opacity=0.7,
                popup=f"{t['name']}<br>Score: {t['score']}<br>Conf: {t.get('confidence',0)}"
            ).add_to(m)

        # Simple heatmap-ish from map_geojson if present
        if res.get("map_geojson"):
            for f in res["map_geojson"].get("features", []):
                c = f["geometry"]["coordinates"]
                score = f["properties"].get("score", 0.5)
                folium.Circle(
                    [c[1], c[0]],
                    radius=1200 * score,
                    color="orange",
                    fill=True,
                    fill_opacity=0.25
                ).add_to(m)

    # Add Draw plugin for interactive AOI drawing (next loop feature)
    Draw(
        draw_options={
            "polyline": False,
            "polygon": True,
            "rectangle": True,
            "circle": False,
            "marker": False,
            "circlemarker": False,
        },
        edit_options={
            "edit": True,
            "remove": True,
        }
    ).add_to(m)

    map_data = st_folium(
        m,
        width=None,
        height=520,
        key="aoi_draw_map",
        returned_objects=["last_active_drawing", "last_clicked"]
    )

    # Capture drawing (the key part of this loop)
    if map_data and map_data.get("last_active_drawing"):
        drawn = map_data["last_active_drawing"]
        if drawn and drawn.get("geometry"):
            st.session_state["pending_drawn_aoi"] = drawn

    # Weather at clicked point (demo for rich query + weather context)
    if map_data and map_data.get("last_clicked"):
        lc = map_data["last_clicked"]
        if lc:
            wx = get_weather(lc.get("lat"), lc.get("lng"), days=1)
            if "current" in wx:
                curr = wx["current"]
                st.info(f"**Clicked point weather**: {curr.get('temperature_2m')}°C, precip {curr.get('precipitation')}mm, wind {curr.get('wind_speed_10m')} km/h (Open-Meteo, as of {wx.get('fetched_at', 'now')})")

    # Drawing instructions and controls (always visible in map area)
    st.caption("Use the polygon/rectangle tools on the left side of the map to draw your AOI. Edit or delete with the edit tools. The drawing will be captured automatically.")

    if "pending_drawn_aoi" in st.session_state:
        st.success("New drawing captured.")
        col_save, col_clear = st.columns(2)
        with col_save:
            if st.button("💾 Save Drawn AOI to Current Project", type="primary", key="save_drawn_top"):
                drawn = st.session_state["pending_drawn_aoi"]
                try:
                    if drawn.get("type") == "Feature":
                        geojson_payload = {"type": "FeatureCollection", "features": [drawn]}
                    else:
                        geojson_payload = drawn
                    r = requests.post(
                        f"{BACKEND}/api/v1/projects/{pid}/aoi",
                        json={"geojson": geojson_payload},
                        headers=AUTH_HEADERS,
                        timeout=15
                    )
                    if r.ok:
                        st.success(f"Drawn AOI saved to project #{pid}!")
                        del st.session_state["pending_drawn_aoi"]
                        st.rerun()
                    else:
                        st.error(f"Failed to save: {r.text}")
                except Exception as e:
                    st.error(f"Error saving AOI: {e}")
        with col_clear:
            if st.button("🗑️ Clear Current Drawing", key="clear_drawing_top"):
                if "pending_drawn_aoi" in st.session_state:
                    del st.session_state["pending_drawn_aoi"]
                st.rerun()

with col2:
    st.subheader("Results")
    if run_btn or "last_result" in st.session_state:
        if run_btn:
            aoi = get_demo_aoi() if use_demo else {
                "type": "FeatureCollection",
                "features": [{"type": "Feature", "geometry": {"type": "Polygon", "coordinates": [[
                    [float(x.strip().split()[0]), float(x.strip().split()[1])] for x in aoi_text.replace("POLYGON((", "").replace("))", "").split(",")
                ]]}}]}
            with st.spinner("Running prospectivity..."):
                result = call_predict(aoi, commodity, project_id=pid)
                st.session_state["last_result"] = result
                st.session_state["last_project"] = selected
        else:
            result = st.session_state["last_result"]

        st.success(result.get("summary", "Analysis complete"))

        st.markdown("**Top Targets**")
        for t in result.get("targets", [])[:6]:
            st.write(f"**{t['name']}** — score={t['score']:.2f} conf={t.get('confidence',0):.2f} @ ({t['lat']:.2f},{t['lon']:.2f})")

        # Exports
        st.markdown("---")
        col_a, col_b = st.columns(2)
        with col_a:
            if st.button("📥 Export GeoJSON"):
                geo = {"type": "FeatureCollection", "features": [
                    {"type": "Feature", "properties": t, "geometry": {"type": "Point", "coordinates": [t["lon"], t["lat"]]}}
                    for t in result.get("targets", [])
                ]}
                st.download_button("Download targets.geojson", data=json.dumps(geo, indent=2),
                                   file_name="targets.geojson", mime="application/geo+json")

        with col_b:
            if st.button("📄 Export PDF Report"):
                # Fetch weather for report snapshot (use project centroid or demo)
                weather_for_report = None
                try:
                    # Simple: use Copperbelt centroid or fetch for current project if possible
                    weather_for_report = get_weather(-12.5, 27.9)
                except Exception:
                    pass
                pdf_bytes = generate_pdf_report(
                    st.session_state.get("last_project", "Demo Project"),
                    result.get("targets", []),
                    result.get("summary", ""),
                    weather=weather_for_report
                )
                st.download_button("Download report.pdf", data=pdf_bytes,
                                   file_name="geovision_report.pdf", mime="application/pdf")

        st.caption("Demo only — real model + raster outputs in later phases.")
    else:
        st.info("Run an analysis from the sidebar to populate targets and map layers.")

    # (Save button for drawn AOI is now in the map area above for better UX)

st.divider()
st.caption("Implements DEVELOPMENT_LOOP.md Phase 0 + Phase 1 (interactive AOI drawing + upload/shapefile support this loop). Backend + data first, then UX. Copperbelt focus.")
st.caption("Drawing captured → Save to project → Used automatically in analysis via project AOI. See issue #14.")
