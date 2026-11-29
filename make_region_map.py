"""One-off helper: build assets/uz_regions.geojson, the region outlines for the map on the Explore page.

Source: Natural Earth 1:10m admin-1 states and provinces (public domain, naturalearthdata.com).
Steps: keep Uzbekistan's 14 first-level regions, merge Tashkent city into Tashkent region (the app treats them
as one region), fill holes too small to see, simplify the outlines by about 1 km, round the coordinates and
store one label point per region.

Run with: python make_region_map.py
Needs internet once (about 40 MB download) and shapely + requests from requirements.txt.
"""
import json
from pathlib import Path

import requests
from shapely.geometry import MultiPolygon, Polygon, mapping, shape
from shapely.ops import polylabel, unary_union

URL = ("https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/"
       "ne_10m_admin_1_states_provinces.geojson")
OUT = Path(__file__).resolve().parent / "assets" / "uz_regions.geojson"

# ISO 3166-2 code -> region name used in core.REGIONS. Tashkent city (UZ-TK) goes into Tashkent region.
ISO = {
    "UZ-TO": "Tashkent", "UZ-TK": "Tashkent", "UZ-FA": "Fergana", "UZ-AN": "Andijan", "UZ-NG": "Namangan",
    "UZ-SA": "Samarkand", "UZ-JI": "Jizzakh", "UZ-SI": "Syrdarya", "UZ-NW": "Navoi", "UZ-BU": "Bukhara",
    "UZ-QA": "Kashkadarya", "UZ-SU": "Surkhandarya", "UZ-XO": "Khorezm", "UZ-QR": "Karakalpakstan",
}

# Label points (longitude, latitude) set by hand where the automatic point is crowded or off-centre.
# Every other region uses the point farthest from its border (polylabel).
LABEL_AT = {
    "Tashkent": (69.75, 41.55),
    "Jizzakh": (67.60, 40.62),
    "Syrdarya": (68.85, 40.33),
    "Namangan": (71.05, 41.12),
    "Andijan": (72.35, 40.72),
    "Fergana": (71.20, 40.42),
    "Khorezm": (60.75, 41.42),
    "Karakalpakstan": (58.60, 43.10),
    "Navoi": (64.10, 41.95),
    "Kashkadarya": (66.10, 38.75),
    "Surkhandarya": (67.55, 37.95),
}

TOLERANCE = 0.01   # degrees, about 1 km: smaller than one pixel at the size the map is drawn
MIN_HOLE = 0.02    # square degrees; smaller holes (an enclave a few pixels wide) are filled
DIGITS = 3         # about 100 m


def _fill_small_holes(geom):
    polys = list(geom.geoms) if isinstance(geom, MultiPolygon) else [geom]
    kept = [Polygon(p.exterior, [h for h in p.interiors if Polygon(h).area >= MIN_HOLE]) for p in polys]
    return kept[0] if len(kept) == 1 else MultiPolygon(kept)


def _round(coords):
    if isinstance(coords[0], (int, float)):
        return [round(coords[0], DIGITS), round(coords[1], DIGITS)]
    return [_round(c) for c in coords]


def main():
    print("Downloading Natural Earth admin-1 ...")
    data = requests.get(URL, timeout=300).json()
    parts = {}
    for f in data["features"]:
        code = f["properties"].get("iso_3166_2")
        if f["properties"].get("adm0_a3") == "UZB" and code in ISO:
            parts.setdefault(ISO[code], []).append(shape(f["geometry"]))
    missing = sorted(set(ISO.values()) - set(parts))
    if missing:
        raise SystemExit(f"Regions not found in the source: {missing}")

    features = []
    for name in sorted(parts):
        geom = _fill_small_holes(unary_union(parts[name]))
        geom = geom.simplify(TOLERANCE, preserve_topology=True)
        main_part = max(geom.geoms, key=lambda p: p.area) if isinstance(geom, MultiPolygon) else geom
        label = LABEL_AT.get(name) or tuple(polylabel(main_part, tolerance=0.01).coords[0])
        gj = mapping(geom)
        features.append({
            "type": "Feature",
            "properties": {"name": name, "label_lon": round(label[0], 2), "label_lat": round(label[1], 2)},
            "geometry": {"type": gj["type"], "coordinates": _round(gj["coordinates"])},
        })
        print(f"{name}: {geom.geom_type}, {len(geom.geoms) if isinstance(geom, MultiPolygon) else 1} part(s)")

    out = {"type": "FeatureCollection",
           "source": "Natural Earth 1:10m admin-1 (public domain), simplified by make_region_map.py",
           "features": features}
    OUT.write_text(json.dumps(out, separators=(",", ":")), encoding="utf-8")
    print(f"Saved {OUT} ({OUT.stat().st_size / 1024:.0f} KB)")


if __name__ == "__main__":
    main()
