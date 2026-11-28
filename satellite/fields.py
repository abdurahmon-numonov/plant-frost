"""Saved fields: storage, GeoJSON parsing and area. Stored as data/fields.json on the server."""
import json
import uuid
from datetime import datetime
from pathlib import Path

from pyproj import Geod
from shapely.geometry import shape as to_shape

STORE = Path(__file__).resolve().parents[1] / "data" / "fields.json"
UZ_BOUNDS = (55.9, 37.1, 73.2, 45.6)     # rough box around Uzbekistan, used only as a warning
MIN_HA, MAX_HA = 0.5, 2000.0             # limits for a single field


class FieldError(ValueError):
    """A field boundary that cannot be used; the message is shown to the user."""


def load_fields():
    try:
        return json.loads(STORE.read_text())
    except FileNotFoundError:
        return []
    except (ValueError, OSError):
        return []


def save_fields(fields):
    STORE.parent.mkdir(parents=True, exist_ok=True)
    STORE.write_text(json.dumps(fields, ensure_ascii=False, indent=1))


def area_ha(geometry):
    area, _ = Geod(ellps="WGS84").geometry_area_perimeter(to_shape(geometry))
    return abs(area) / 10000.0


def centroid(geometry):
    c = to_shape(geometry).centroid
    return c.x, c.y           # lon, lat


def parse_geojson(text):
    """Return (polygon geometry dict, warnings list). Accepts Feature, FeatureCollection, Polygon, MultiPolygon."""
    try:
        data = json.loads(text)
    except ValueError as exc:
        raise FieldError("not_json") from exc
    geom = None
    if data.get("type") == "FeatureCollection":
        for f in data.get("features", []):
            g = f.get("geometry") or {}
            if g.get("type") in ("Polygon", "MultiPolygon"):
                geom = g
                break
    elif data.get("type") == "Feature":
        geom = data.get("geometry")
    elif data.get("type") in ("Polygon", "MultiPolygon"):
        geom = data
    if not geom or geom.get("type") not in ("Polygon", "MultiPolygon"):
        raise FieldError("no_polygon")
    if geom["type"] == "MultiPolygon":
        geom = {"type": "Polygon", "coordinates": geom["coordinates"][0]}
    ring = geom["coordinates"][0]
    if len(ring) < 4:
        raise FieldError("too_few_points")
    for lon, lat in ring:
        if not (-180 <= lon <= 180 and -90 <= lat <= 90):
            raise FieldError("bad_coordinates")
    warnings = []
    lon, lat = centroid(geom)
    if not (UZ_BOUNDS[0] <= lon <= UZ_BOUNDS[2] and UZ_BOUNDS[1] <= lat <= UZ_BOUNDS[3]):
        warnings.append("outside_uz")
    ha = area_ha(geom)
    if ha < MIN_HA:
        raise FieldError("too_small")
    if ha > MAX_HA:
        raise FieldError("too_large")
    return geom, warnings


def new_field(name, region, crop, geometry, source):
    return {"id": uuid.uuid4().hex[:10], "name": name.strip() or "Field", "region": region, "crop": crop,
            "geometry": geometry, "area_ha": round(area_ha(geometry), 2), "source": source,
            "example": source == "example", "created": datetime.now().strftime("%Y-%m-%d %H:%M")}


def geocode(query):
    """(lon, lat) of a place name using OpenStreetMap Nominatim, or None. Needs internet."""
    import requests
    try:
        r = requests.get("https://nominatim.openstreetmap.org/search",
                         params={"q": query, "format": "json", "limit": 1},
                         headers={"User-Agent": "plant-frost-dashboard/1.0"}, timeout=20)
        r.raise_for_status()
        hits = r.json()
    except Exception:
        return None
    if not hits:
        return None
    return float(hits[0]["lon"]), float(hits[0]["lat"])
