"""Sentinel-2 L2A scenes without any API key.

Source: the public AWS bucket "sentinel-cogs" (Element84 / ESA Sentinel-2 Cloud-Optimised GeoTIFFs).
- Scene discovery: S3 listing by MGRS tile and month, e.g. sentinel-s2-l2a-cogs/42/T/YK/2026/9/
- Cloud cover and processing baseline: the scene's STAC item JSON (properties eo:cloud_cover, s2:processing_baseline)
- Pixels: windowed reads, so only the field's own area is downloaded.

Band use (Sentinel-2):  B04 red (10 m), B08 near-infrared (10 m), B05 red edge (20 m, for NDRE),
SCL scene classification (20 m, cloud and shadow mask), TCI true-colour image (10 m).
"""
import json
import re
import urllib.request
from datetime import date
from urllib.parse import quote

import mgrs
import rasterio
from rasterio.enums import Resampling
from rasterio.warp import transform_bounds
from rasterio.windows import Window, from_bounds

BUCKET = "https://sentinel-cogs.s3.us-west-2.amazonaws.com"
PREFIX = "sentinel-s2-l2a-cogs"
ENV = dict(AWS_NO_SIGN_REQUEST="YES", GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", GDAL_HTTP_MAX_RETRY="2")
# Scene classes that count as clear land or water: vegetation, bare soil, water, unclassified.
# Excluded: 0 no data, 1 saturated, 2 dark area, 3 cloud shadow, 8 and 9 clouds, 10 thin cirrus, 11 snow.
SCL_CLEAR = (4, 5, 6, 7)
TIMEOUT = 60


class SentinelError(RuntimeError):
    """Raised when the satellite service cannot be reached or a scene cannot be read."""


def tile_for(lat, lon):
    """MGRS tile code of a point, e.g. '42TYK' for Fergana."""
    return mgrs.MGRS().toMGRS(lat, lon, MGRSPrecision=0)[:5]


def _get(url):
    try:
        with urllib.request.urlopen(url, timeout=TIMEOUT) as r:
            return r.read()
    except Exception as exc:  # network, DNS, HTTP errors
        raise SentinelError(str(exc)) from exc


def _list(prefix):
    """All folders (common prefixes) and files under an S3 prefix, following pagination."""
    out, token = [], None
    while True:
        q = f"?list-type=2&prefix={quote(prefix)}&delimiter=/"
        if token:
            q += "&continuation-token=" + quote(token)
        xml = _get(BUCKET + "/" + q).decode()
        out += [p for p in re.findall(r"<Prefix>([^<]+)</Prefix>", xml) if p != prefix]
        out += re.findall(r"<Key>([^<]+)</Key>", xml)
        m = re.search(r"<NextContinuationToken>([^<]+)</NextContinuationToken>", xml)
        if not m:
            return out
        token = m.group(1)


def list_scenes(tile, start, end):
    """Scenes of a tile between two dates: [{'folder', 'date'}], sorted by date."""
    zone, band, square = tile[:2], tile[2], tile[3:5]
    found = []
    for y in range(start.year, end.year + 1):
        for mo in range(1, 13):
            if (y, mo) < (start.year, start.month) or (y, mo) > (end.year, end.month):
                continue
            for folder in _list(f"{PREFIX}/{zone}/{band}/{square}/{y}/{mo}/"):
                m = re.search(r"_(\d{8})_\d+_L2A/$", folder)
                if not m:
                    continue
                d = date(int(m.group(1)[:4]), int(m.group(1)[4:6]), int(m.group(1)[6:]))
                if start <= d <= end:
                    found.append({"folder": folder, "date": d})
    return sorted(found, key=lambda s: s["date"])


def scene_info(folder):
    """Cloud cover of the whole tile and processing baseline, from the scene's STAC item."""
    name = folder.rstrip("/").split("/")[-1]
    item = json.loads(_get(f"{BUCKET}/{folder}{name}.json"))
    p = item.get("properties", {})
    baseline = float(str(p.get("s2:processing_baseline", "05.00")))
    return {"cloud": float(p.get("eo:cloud_cover", 100.0)), "baseline": baseline,
            "satellite": p.get("platform", "Sentinel-2")}


def _offset(baseline):
    """Processing baseline 04.00 and later shifts reflectance by -0.1 (DN 1000 = 0). Earlier ones do not."""
    return -0.1 if baseline >= 4.0 else 0.0


def read_scene(folder, bounds_wgs84, baseline, want_rgb=True):
    """Read the scene's pixels for a bounding box (west, south, east, north) in WGS84.

    Returns a dict with arrays on the 10 m grid of the field window:
    red, nir (reflectance), red_edge (B05, resampled), scl (class codes), nodata (bool, raw zero),
    rgb (uint8 3xHxW or None),
    transform, crs, window_bounds_wgs84 (west, south, east, north).
    Returns None if the box does not overlap the tile.
    """
    base = f"{BUCKET}/{folder}"
    off = _offset(baseline)
    try:
        with rasterio.Env(**ENV):
            with rasterio.open(base + "B04.tif") as src:
                crs = src.crs
                box = transform_bounds("EPSG:4326", crs, *bounds_wgs84)
                win = from_bounds(*box, transform=src.transform).round_offsets().round_lengths()
                win = win.intersection(Window(0, 0, src.width, src.height))
                if win.width < 2 or win.height < 2:
                    return None
                red_dn = src.read(1, window=win)
                red = red_dn.astype("float32") / 10000.0 + off
                transform = src.window_transform(win)
                shape = (int(win.height), int(win.width))
                h_px, w_px = shape  # window size in pixels
                west = transform.c
                north = transform.f
                east = west + w_px * transform.a
                south = north + h_px * transform.e
            with rasterio.open(base + "B08.tif") as src:
                nir_dn = src.read(1, window=win, out_shape=shape)
                nir = nir_dn.astype("float32") / 10000.0 + off
                nodata = (red_dn == 0) | (nir_dn == 0)   # raw zero means no data, not dark land
            with rasterio.open(base + "B05.tif") as src:
                w5 = from_bounds(*box, transform=src.transform).round_offsets().round_lengths()
                re_band = src.read(1, window=w5, out_shape=shape,
                                   resampling=Resampling.bilinear).astype("float32") / 10000.0 + off
            with rasterio.open(base + "SCL.tif") as src:
                w20 = from_bounds(*box, transform=src.transform).round_offsets().round_lengths()
                scl = src.read(1, window=w20, out_shape=shape, resampling=Resampling.nearest)
            rgb = None
            if want_rgb:
                with rasterio.open(base + "TCI.tif") as src:
                    rgb = src.read([1, 2, 3], window=win, out_shape=(3,) + shape)
    except SentinelError:
        raise
    except Exception as exc:
        raise SentinelError(f"{folder}: {exc}") from exc
    wgs = transform_bounds(crs, "EPSG:4326", west, south, east, north)
    return {"red": red, "nir": nir, "red_edge": re_band, "scl": scl, "rgb": rgb, "nodata": nodata,
            "transform": transform, "crs": crs, "shape": shape, "window_bounds_wgs84": wgs}
