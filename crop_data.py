"""Traceable crop parameters used by Plant + Frost.

Only values with a primary published reference are populated here. A missing
value means the project has not verified a suitable crop- and context-specific
parameter; do not replace it with a guess.

FAO-56 coefficients are reference values for standard, well-managed crops.
They require adjustment for local climate, crop duration, canopy/ground cover
and growth stage before use in irrigation scheduling.
"""

SOURCE_CATALOG = {
    "ecocrop": {
        "title": "FAO ECOCROP crop ecological requirements database",
        "url": "https://ecocrop.apps.fao.org/ecocrop/srv/en/home",
        "scope": "Crop environmental descriptors including temperature, rainfall, soil and other ecological requirements."
    },
    "fao56": {
        "title": "FAO Irrigation and Drainage Paper 56 — Crop evapotranspiration",
        "url": "https://www.fao.org/4/x0490e/x0490e00.htm",
        "scope": "Standard crop coefficients (Kc) and the ETc = Kc × ETo method; Table 12 in Chapter 6."
    },
    "fao_salinity_herbaceous": {
        "title": "FAO — Annex 1: Crop salt tolerance data (herbaceous crops)",
        "url": "https://www.fao.org/4/y4263e/y4263e0e.htm",
        "scope": "Published ECe salinity thresholds and yield-loss slopes for selected herbaceous crops."
    },
    "fao_salinity_woody": {
        "title": "FAO — Annex 1: Crop salt tolerance data (woody crops)",
        "url": "https://www.fao.org/4/y4263e/y4263e0e.htm",
        "scope": "Published salinity parameters for selected woody crops; apricot threshold is based on shoot growth."
    },
    "ecocrop_limits": {
        "title": "FAO — ECOCROP database overview and limitations",
        "url": "https://www.fao.org/geospatial/data-and-tools/data-portals/ecocrop/en",
        "scope": "Explains ECOCROP coverage and cautions that some species records rely on limited literature."
    },
    "fao_crop_calendar": {
        "title": "FAO Crop Calendar",
        "url": "https://cropcalendar.apps.fao.org/?language=en",
        "scope": "Country and agroecological-zone planting/harvest periods; crop-specific Uzbekistan records must be checked before replacing dates."
    },
    "uzbekistan_register": {
        "title": "Uzbekistan State Register of Agricultural Crops Recommended for Planting",
        "url": "https://hukumat.uz/en/agrosanoat/pages/vazirlik-me-yoriy-hujjatlari",
        "scope": "Official state register landing page with recommended crop species and varieties for Uzbekistan."
    }
}

# Threshold is ECe (electrical conductivity of saturated soil-paste extract), dS/m.
# Slope is approximate yield reduction per dS/m above threshold, where published.
# Apricot's published threshold is based on shoot growth, not fruit yield.
CROP_EVIDENCE = {
    "wheat": {
        "salinity": {"threshold_ec": 6.0, "slope": 7.1, "basis": "grain yield",
                     "source": "fao_salinity_herbaceous"},
        "kc": None,
    },
    "tomato": {
        "salinity": {"threshold_ec": 2.5, "slope": 9.9, "basis": "fruit yield",
                     "source": "fao_salinity_herbaceous"},
        "kc": {"initial": 0.60, "mid": 1.15, "end": "0.70–0.90",
               "source": "fao56", "crop_context": "standard tomato; end value is a published range"},
    },
    "onion": {
        "salinity": {"threshold_ec": 1.2, "slope": 16.0, "basis": "bulb yield",
                     "source": "fao_salinity_herbaceous"},
        "kc": {"initial": 0.70, "mid": 1.05, "end": 0.75,
               "source": "fao56", "crop_context": "dry onion"},
    },
    "melon": {
        "salinity": {"threshold_ec": 1.0, "slope": 8.4, "basis": "fruit yield (muskmelon)",
                     "source": "fao_salinity_herbaceous"},
        "kc": {"initial": 0.50, "mid": 1.05, "end": 0.75,
               "source": "fao56", "crop_context": "sweet melon; not watermelon"},
    },
    "grapes": {
        "salinity": {"threshold_ec": 1.5, "slope": 9.6, "basis": "shoot growth",
                     "source": "fao_salinity_woody"},
        "kc": {"initial": 0.30, "mid": 0.85, "end": 0.45,
               "source": "fao56", "crop_context": "table/raisin grapes; wine grapes differ"},
    },
    "apricot": {
        "salinity": {"threshold_ec": 1.6, "slope": 24.0, "basis": "shoot growth",
                     "source": "fao_salinity_woody"},
        "kc": {"initial": 0.45, "mid": 0.90, "end": 0.65,
               "source": "fao56", "crop_context": "stone fruit, no ground cover; FAO-56 category, not cultivar-specific"},
    },
    "pomegranate": {
        "salinity": None,
        "kc": None,
    },
}

UNVERIFIED_DIMENSIONS = {
    "frost_thresholds": "Needs crop, cultivar and phenological-stage-specific evidence.",
    "heat_limits": "Needs crop- and growth-stage-specific evidence for Uzbekistan conditions.",
    "planting_windows": "Needs Uzbekistan regional/agroecological crop-calendar evidence.",
    "soil_salinity_by_region": "Requires measured field soil ECe; regional labels are not measurements.",
    "seasonal_water_mm": "A single seasonal total is not transferable; calculate ETc from daily ETo and stage-specific Kc, then effective rainfall and soil-water balance."
}
