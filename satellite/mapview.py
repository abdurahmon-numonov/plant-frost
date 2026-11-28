"""Folium maps: satellite basemap, Sentinel-2 layers, field boundary, and the drawing map."""
import folium
from folium.plugins import Draw

from . import indices as ix

ESRI_IMAGERY = "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}"
ESRI_ATTR = "Tiles © Esri — Source: Esri, Maxar, Earthstar Geographics, and the GIS community"


def _base(m):
    folium.TileLayer(tiles=ESRI_IMAGERY, attr=ESRI_ATTR, name="Satellite", max_zoom=19).add_to(m)
    return m


def dashboard_map(center, zoom, geometry, bundle, layers):
    """Map for the dashboard. layers: dict of booleans for true, ndvi, ndre, savi, bound."""
    m = _base(folium.Map(location=[center[1], center[0]], zoom_start=zoom, tiles=None, control_scale=True,
                         zoom_control=True, scrollWheelZoom=True))
    if bundle is not None:
        b = bundle["bounds"]
        bounds = ix.bounds_for_leaflet(b)
        if layers.get("true") and bundle.get("rgb") is not None:
            folium.raster_layers.ImageOverlay(image=ix.rgb_image(bundle["rgb"]), bounds=bounds, opacity=0.95,
                                              name="True colour").add_to(m)
        field = bundle["field"]
        valid = bundle["valid"]
        if layers.get("ndre"):
            folium.raster_layers.ImageOverlay(image=ix.ndvi_image(bundle["ndre_arr"], valid), bounds=bounds,
                                              opacity=0.85, name="NDRE").add_to(m)
        if layers.get("savi"):
            folium.raster_layers.ImageOverlay(image=ix.ndvi_image(bundle["savi_arr"], valid), bounds=bounds,
                                              opacity=0.85, name="SAVI").add_to(m)
        if layers.get("ndvi"):
            folium.raster_layers.ImageOverlay(image=ix.ndvi_image(bundle["ndvi_arr"], valid & field), bounds=bounds,
                                              opacity=0.85, name="NDVI").add_to(m)
    if layers.get("bound"):
        folium.GeoJson(geometry, name="Field boundary",
                       style_function=lambda _f: {"color": "#CFE37A", "weight": 3, "fillOpacity": 0.0}).add_to(m)
    lat_min = min(p[1] for p in geometry["coordinates"][0])
    lat_max = max(p[1] for p in geometry["coordinates"][0])
    lon_min = min(p[0] for p in geometry["coordinates"][0])
    lon_max = max(p[0] for p in geometry["coordinates"][0])
    m.fit_bounds([[lat_min, lon_min], [lat_max, lon_max]], padding=(30, 30))
    return m


def drawing_map(center, zoom):
    m = _base(folium.Map(location=[center[1], center[0]], zoom_start=zoom, tiles=None, control_scale=True))
    Draw(export=False, position="topleft",
         draw_options={"polyline": False, "rectangle": False, "circle": False, "marker": False,
                       "circlemarker": False, "polygon": {"allowIntersection": False, "showArea": True}},
         edit_options={"edit": False, "remove": True}).add_to(m)
    return m
