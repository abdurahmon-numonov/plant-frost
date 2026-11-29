"""Cached access to Sentinel-2 for the dashboard. Errors are raised, not cached."""
import json
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta

import streamlit as st

from . import observations as O
from . import sentinel as S
from .fields import centroid

CLOUD_SKIP = 90.0      # whole-tile cloud cover above this: the scene is skipped without reading pixels


def tile_of(geometry):
    lon, lat = centroid(geometry)
    return S.tile_for(lat, lon)


def _one_scene(sc, geometry):
    """Summary of one scene; None if the field is not on this scene's tile."""
    info = S.scene_info(sc["folder"])
    if info["cloud"] > CLOUD_SKIP:
        return {"folder": sc["folder"], "date": str(sc["date"]), "tile_cloud": info["cloud"],
                "baseline": info["baseline"], "usable": 0.0, "ndvi": None, "ndre": None,
                "savi": None, "usable_ok": False, "skipped": "cloud"}
    b = O.compute(sc["folder"], info["baseline"], geometry, want_rgb=False,
                  tile_cloud=info["cloud"], date_str=str(sc["date"]))
    if b is None:
        return None
    rec = O.strip(b)
    rec["baseline"] = info["baseline"]
    rec["skipped"] = None if rec["usable_ok"] else "clouds"
    return rec


@st.cache_data(ttl=6 * 3600, show_spinner=False, max_entries=40)
def observation_list(geom_json, days_back, today_iso):
    """Summaries of every Sentinel-2 scene of the field's tile in the time window (read in parallel)."""
    geometry = json.loads(geom_json)
    today = date.fromisoformat(today_iso)
    start = today - timedelta(days=days_back)
    tile = tile_of(geometry)
    scenes = S.list_scenes(tile, start, today)
    with ThreadPoolExecutor(max_workers=6) as pool:
        results = list(pool.map(lambda sc: _one_scene(sc, geometry), scenes))
    return {"tile": tile, "rows": [r for r in results if r]}


@st.cache_data(ttl=6 * 3600, show_spinner=False, max_entries=60)
def bundle_for(folder, baseline, geom_json, want_rgb):
    """Full arrays for one observation (maps and comparisons)."""
    return O.compute(folder, baseline, json.loads(geom_json), want_rgb=want_rgb)


@st.cache_data(ttl=600, show_spinner=False)
def service_reachable():
    try:
        S._list(f"{S.PREFIX}/42/T/YK/")
        return True
    except S.SentinelError:
        return False
