"""One Sentinel-2 observation of a field: indices, usable-pixel share and statistics."""
import numpy as np
from rasterio.warp import transform_geom

from . import indices as ix
from .sentinel import read_scene

MIN_USABLE = 0.5      # below this share of usable field pixels the observation is treated as missing
MARGIN_DEG = 0.002    # extra margin around the field so edge pixels are complete


def geometry_bounds(geometry):
    xs, ys = zip(*geometry["coordinates"][0])
    return (min(xs) - MARGIN_DEG, min(ys) - MARGIN_DEG, max(xs) + MARGIN_DEG, max(ys) + MARGIN_DEG)


def compute(folder, baseline, geometry, want_rgb=False, tile_cloud=None, date_str=None):
    """Full bundle for one scene: arrays (for maps) and summary numbers. None if not on the tile."""
    r = read_scene(folder, geometry_bounds(geometry), baseline, want_rgb=want_rgb)
    if r is None:
        return None
    geom_crs = transform_geom("EPSG:4326", r["crs"], geometry)
    field = ix.field_mask(geom_crs, r["transform"], r["shape"])
    red, nir = r["red"], r["nir"]
    valid = ix.usable_mask(r["scl"], r["nodata"], nir, red, field)
    field_px = int(field.sum())
    usable_share = float(valid.sum() / field_px) if field_px else 0.0
    nd = ix.ndvi(red, nir)
    nr = ix.ndre(nir, r["red_edge"])
    sv = ix.savi(red, nir)
    summary = {"folder": folder, "date": date_str, "tile_cloud": tile_cloud, "usable": usable_share,
               "ndvi": ix.stats(nd, valid), "ndre": ix.stats(nr, valid), "savi": ix.stats(sv, valid),
               "usable_ok": usable_share >= MIN_USABLE and ix.stats(nd, valid) is not None}
    bundle = dict(summary, ndvi_arr=nd, ndre_arr=nr, savi_arr=sv, valid=valid, field=field,
                  rgb=r["rgb"], bounds=r["window_bounds_wgs84"], shape=r["shape"])
    return bundle


def strip(bundle):
    """Only the numbers, for caching lists of observations."""
    return {k: bundle[k] for k in ("folder", "date", "tile_cloud", "usable", "ndvi", "ndre", "savi", "usable_ok")}


def change_stats(cur, prev):
    """Per-pixel change of NDVI between two bundles on the same grid. None if grids differ."""
    if prev is None or cur["shape"] != prev["shape"]:
        return None
    both = cur["valid"] & prev["valid"]
    if not both.any():
        return None
    delta = np.where(both, cur["ndvi_arr"] - prev["ndvi_arr"], np.nan)
    v = delta[both]
    return {"delta": delta, "both": both, "mean": float(v.mean()),
            "share_drop": float((v <= -0.10).mean() * 100), "share_gain": float((v >= 0.10).mean() * 100)}


def quadrant_low_share(valid, nd):
    """Share of low-NDVI (< 0.4) pixels per quadrant of the field, most affected first."""
    low = valid & (nd < 0.4)
    h, w = nd.shape
    parts = {"NW": (slice(0, h // 2), slice(0, w // 2)), "NE": (slice(0, h // 2), slice(w // 2, w)),
             "SW": (slice(h // 2, h), slice(0, w // 2)), "SE": (slice(h // 2, h), slice(w // 2, w))}
    out = {}
    for name, (rs, cs) in parts.items():
        n = valid[rs, cs].sum()
        out[name] = float(low[rs, cs].sum() / n * 100) if n else 0.0
    return sorted(out.items(), key=lambda kv: kv[1], reverse=True)
