# plant-frost
Internal hackathon at Al beruni international boarding school

## Run it

```bash
pip install -r requirements.txt
streamlit run app.py
```

The app needs internet to download weather data from Open-Meteo. If that fails, it uses the copy saved in `cache/`.

## Structure

- `app.py`: entry point. Language switch and page navigation.
- `views/`: one file per page: home, explore, advisor, alerts, method.
- `core.py`: regions, crop table, weather download, frost, score and warning rules.
- `i18n.py`: all text in Uzbek (default), English and Russian.
- `ui.py`: colours, fonts, animations, cards and charts.
- `regionmap.py`: the clickable region map on the Explore page (inline SVG, needs Streamlit 1.51+).
- `assets/`: photos for the home page and the region outlines. See `assets/README.md`.

## Before publishing

- Add the photos listed in `assets/README.md`.
- Fill in the contact details in `CONTACT` (in `core.py`). They stay hidden until then.
- Crop evidence and source links are maintained in `crop_data.py`.
- Guessed crop-income values no longer influence the crop ranking.
- Frost thresholds, heat limits and planting dates remain provisional until verified against crop-stage and Uzbekistan-specific agronomic references.
- Regional salinity classes are geographic placeholders, not soil measurements. Field-specific salinity assessment requires measured ECe.
- The advisor displays these limitations and links primary FAO references. Treat its ranking as experimental climate screening, not a validated prescription.

## Satellite dashboard (Sentinel-2)

Page: **Satellite dashboard** (`views/satellite.py`). It reads real Sentinel-2 Level-2A scenes from the public
AWS bucket `sentinel-cogs`. No API key or Google account is needed.

- NDVI = (B08 − B04) / (B08 + B04). NDRE uses B05 (red edge). SAVI uses L = 0.5.
- Clouds and shadows are removed with the scene classification (SCL). Scenes with more than 90% tile cloud are skipped
  without reading. An observation with fewer than 50% usable field pixels counts as missing.
- Fields: draw on the map, upload GeoJSON, or search a place (OpenStreetMap Nominatim, needs internet).
  Saved fields are stored in `data/fields.json` on the server (not in git).
- Limits: one MGRS tile per field (a field across two tiles uses the tile at its centre). Soil moisture and
  elevation layers are not connected. Crop Health indicators are patterns in the numbers, not diagnoses.

Module layout: `satellite/sentinel.py` (access), `satellite/indices.py` (indices, statistics, images),
`satellite/observations.py` (one observation), `satellite/analysis.py` (indicators), `satellite/fields.py`
(saved fields), `satellite/service.py` (cached access), `satellite/mapview.py` (maps).
New dependencies: rasterio, shapely, pyproj, mgrs.
