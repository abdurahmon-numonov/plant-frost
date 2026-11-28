"""Vegetation indices, field statistics and image rendering.

NDVI = (NIR - RED) / (NIR + RED)          Sentinel-2: B08 for NIR, B04 for RED
NDRE = (NIR - RedEdge) / (NIR + RedEdge)  Sentinel-2: B08 for NIR, B05 for red edge (20 m, resampled)
SAVI = (1 + L) * (NIR - RED) / (NIR + RED + L), L = 0.5
"""
import base64
from io import BytesIO

import numpy as np
from PIL import Image
from rasterio.features import geometry_mask

from .sentinel import SCL_CLEAR

# Vegetation categories used for the legend and the distribution (upper limit exclusive except the last)
CATEGORIES = [("very_low", -1.0, 0.2), ("low", 0.2, 0.4), ("medium", 0.4, 0.6), ("high", 0.6, 2.0)]
SAVI_L = 0.5
MIN_DENOM = 0.02          # below this the ratio is unstable (dark or no-data pixels)

NDVI_STOPS = [(-0.2, (46, 92, 150)), (0.0, (165, 0, 38)), (0.2, (232, 92, 60)), (0.4, (247, 214, 120)),
              (0.6, (166, 205, 96)), (0.9, (26, 120, 60))]
DIFF_STOPS = [(-0.3, (165, 0, 38)), (-0.1, (232, 92, 60)), (0.0, (247, 247, 240)), (0.1, (166, 205, 96)),
              (0.3, (26, 120, 60))]


def _ratio(a, b):
    """(a - b) / (a + b) for physical reflectances only (both > 0); result clipped to [-1, 1]."""
    ok = (a > 0) & (b > 0) & ((a + b) > MIN_DENOM)
    out = np.where(ok, (a - b) / np.where(ok, a + b, 1), np.nan)
    return np.clip(out, -1, 1)


def ndvi(red, nir):
    return _ratio(nir, red)


def ndre(nir, red_edge):
    return _ratio(nir, red_edge)


def savi(red, nir, L=SAVI_L):
    ok = (red > 0) & (nir > 0)
    den = nir + red + L
    out = np.where(ok, (1 + L) * (nir - red) / np.where(ok, den, 1), np.nan)
    return np.clip(out, -1.5, 1.5)


def field_mask(geometry_crs, transform, shape):
    """True for pixels whose centre is inside the field polygon (geometry already in the raster CRS)."""
    return geometry_mask([geometry_crs], out_shape=shape, transform=transform, invert=True)


def usable_mask(scl, nodata, nir, red, field):
    """Pixels that are clear land/water, have data and are inside the field."""
    clear = np.isin(scl, SCL_CLEAR) & ~nodata
    physical = (red > 0) & (nir > 0) & ((nir + red) > MIN_DENOM)
    return clear & physical & field


def category_of(values):
    out = np.full(values.shape, "", dtype=object)
    for name, lo, hi in CATEGORIES:
        out[(values >= lo) & (values < hi)] = name
    return out


def stats(index, valid):
    """Mean, min, max, standard deviation and the share of pixels per category (only valid pixels)."""
    v = index[valid & np.isfinite(index)]
    if v.size == 0:
        return None
    cats = category_of(v)
    dist = {name: float((cats == name).mean() * 100) for name, _, _ in CATEGORIES}
    return {"mean": float(v.mean()), "min": float(v.min()), "max": float(v.max()),
            "std": float(v.std()), "pixels": int(v.size), "dist": dist}


def _lut(stops, n=256):
    xs = np.array([s[0] for s in stops], dtype="float32")
    cols = np.array([s[1] for s in stops], dtype="float32")
    grid = np.linspace(xs[0], xs[-1], n)
    rgb = np.stack([np.interp(grid, xs, cols[:, c]) for c in range(3)], axis=1)
    return grid, rgb.astype("uint8")


def colorize(index, valid, stops, vmin, vmax):
    """RGBA image array for an index: colour ramp, transparent outside the valid pixels."""
    grid, rgb = _lut(stops)
    t = np.clip((np.nan_to_num(index, nan=vmin) - vmin) / (vmax - vmin), 0, 1)
    idx = np.clip((t * 255).round().astype(int), 0, 255)
    out = np.zeros(index.shape + (4,), dtype="uint8")
    out[..., :3] = rgb[idx]
    out[..., 3] = np.where(valid & np.isfinite(index), 235, 0)
    return out


def png_data_uri(rgba):
    buf = BytesIO()
    Image.fromarray(rgba, mode="RGBA").save(buf, format="PNG", optimize=True)
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()


def ndvi_image(index, valid):
    return png_data_uri(colorize(index, valid, NDVI_STOPS, -0.2, 0.9))


def diff_image(delta, valid):
    return png_data_uri(colorize(delta, valid, DIFF_STOPS, -0.3, 0.3))


def rgb_image(rgb):
    """True colour from Sentinel-2 TCI (3 x H x W uint8). Black (0) is treated as no data."""
    arr = np.transpose(rgb, (1, 2, 0)).astype("uint8")
    alpha = np.where(arr.max(axis=2) > 0, 255, 0).astype("uint8")
    return png_data_uri(np.dstack([arr, alpha]))


def bounds_for_leaflet(wgs_west_south_east_north):
    w, s, e, n = wgs_west_south_east_north
    return [[s, w], [n, e]]
