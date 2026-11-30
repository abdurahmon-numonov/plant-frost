"""Data and science for Plant + Frost. No page layout here.

Connected data: Open-Meteo only (forecast and daily history). Other sources are not connected.
The crop table and every threshold below are rough teaching numbers. Check them locally.
"""
import json
import math
from datetime import date, timedelta
from pathlib import Path

import pandas as pd
import requests
import streamlit as st

CACHE = Path(__file__).resolve().parent / "cache"
CACHE.mkdir(exist_ok=True)
HIST_START, HIST_END = "2015-01-01", "2025-12-31"

# Contact details are filled in by the team before publishing. Empty = not shown.
CONTACT = {"email": "", "telegram": "Plant_frost_for_hackathon_bot", "phone": ""}

# name: (latitude, longitude, salt risk 0 low, 1 medium, 2 high). Rough regional labels, not a soil test.
REGIONS = {
    "Tashkent": (41.30, 69.24, 0),
    "Fergana": (40.38, 71.78, 1),
    "Andijan": (40.78, 72.34, 0),
    "Namangan": (41.00, 71.67, 0),
    "Samarkand": (39.65, 66.96, 0),
    "Jizzakh": (40.12, 67.84, 1),
    "Syrdarya": (40.49, 68.78, 2),
    "Navoi": (40.10, 65.37, 1),
    "Bukhara": (39.77, 64.42, 2),
    "Kashkadarya": (38.86, 65.79, 1),
    "Surkhandarya": (37.22, 67.28, 1),
    "Khorezm": (41.55, 60.63, 2),
    "Karakalpakstan": (42.46, 59.61, 2),
}

# Names shown in the UI: (O'zbekcha, Русский). REGIONS keys stay English for cache files and logic.
REGION_NAMES = {
    "Tashkent": ("Toshkent", "Ташкент"),
    "Fergana": ("Farg'ona", "Фергана"),
    "Andijan": ("Andijon", "Андижан"),
    "Namangan": ("Namangan", "Наманган"),
    "Samarkand": ("Samarqand", "Самарканд"),
    "Jizzakh": ("Jizzax", "Джизак"),
    "Syrdarya": ("Sirdaryo", "Сырдарья"),
    "Navoi": ("Navoiy", "Навои"),
    "Bukhara": ("Buxoro", "Бухара"),
    "Kashkadarya": ("Qashqadaryo", "Кашкадарья"),
    "Surkhandarya": ("Surxondaryo", "Сурхандарья"),
    "Khorezm": ("Xorazm", "Хорезм"),
    "Karakalpakstan": ("Qoraqalpog'iston", "Каракалпакстан"),
}

# names = (English, Uzbek, Russian)
# frost_temp = night temperature (C) where the crop is damaged
# check      = (month, day) when the crop becomes sensitive to frost
# sensitive  = (first month, last month) of the frost-sensitive season
# heat_limit = July daytime temperature (C) above which the crop suffers
# water_mm   = water the crop needs in a season (mm). 1 mm = 10 m3 per hectare
# salt_tol   = 0 sensitive, 1 medium, 2 tolerant
# income     = 1 (low) to 5 (high), a ROUGH guess
# cat        = grain / veg / fruit
# sow        = planting seasons the crop is usually planted in
# period     = rough planting window per season ((month, day), (month, day))
CROPS = {
    "wheat": dict(names=("Winter wheat", "Kuzgi bug'doy", "Озимая пшеница"), frost_temp=-2, check=(4, 10),
                  sensitive=(4, 5), heat_limit=40, water_mm=450, salt_tol=1, income=2,
                  cat="grain", sow=["autumn"], period={"autumn": ((9, 25), (11, 10))}),
    "tomato": dict(names=("Tomato", "Pomidor", "Помидор"), frost_temp=0, check=(4, 25),
                   sensitive=(4, 6), heat_limit=35, water_mm=600, salt_tol=1, income=4,
                   cat="veg", sow=["spring"], period={"spring": ((4, 15), (5, 20))}),
    "onion": dict(names=("Onion", "Piyoz", "Лук"), frost_temp=-3, check=(3, 25),
                  sensitive=(3, 5), heat_limit=36, water_mm=450, salt_tol=0, income=3,
                  cat="veg", sow=["spring", "autumn"],
                  period={"spring": ((2, 20), (3, 25)), "autumn": ((9, 20), (10, 20))}),
    "melon": dict(names=("Melon", "Qovun", "Дыня"), frost_temp=0, check=(5, 1),
                  sensitive=(4, 6), heat_limit=38, water_mm=400, salt_tol=1, income=3,
                  cat="veg", sow=["spring"], period={"spring": ((4, 20), (5, 20))}),
    "grapes": dict(names=("Grapes", "Uzum", "Виноград"), frost_temp=-1.5, check=(4, 20),
                   sensitive=(4, 5), heat_limit=38, water_mm=600, salt_tol=1, income=4,
                   cat="fruit", sow=["spring"], period={"spring": ((3, 20), (4, 30))}),
    "apricot": dict(names=("Apricot", "O'rik", "Абрикос"), frost_temp=-1.5, check=(3, 20),
                    sensitive=(3, 4), heat_limit=38, water_mm=650, salt_tol=0, income=4,
                    cat="fruit", sow=["spring"], period={"spring": ((2, 20), (3, 31))}),
    "pomegranate": dict(names=("Pomegranate", "Anor", "Гранат"), frost_temp=-2, check=(4, 15),
                        sensitive=(3, 5), heat_limit=42, water_mm=550, salt_tol=2, income=4,
                        cat="fruit", sow=["spring"], period={"spring": ((3, 20), (4, 30))}),
}

LEVELS = ["low", "moderate", "high", "critical"]

# Water a "typical" crop needs in a season (mm): the average of the crop table. Used for the region water share.
TYPICAL_NEED = sum(c["water_mm"] for c in CROPS.values()) / len(CROPS)


# ---------------------------------------------------------------- weather download
def fetch_json(url, params, key):
    """Download JSON. If the internet fails, use the copy saved last time."""
    f = CACHE / f"{key}.json"
    try:
        r = requests.get(url, params=params, timeout=25)
        r.raise_for_status()
        data = r.json()
        f.write_text(json.dumps(data))
        return data, False
    except Exception:
        if f.exists():
            return json.loads(f.read_text()), True
        raise


def _frame(d, with_et0=False):
    n = len(d["time"])
    df = pd.DataFrame({"date": pd.to_datetime(d["time"]), "tmin": d["temperature_2m_min"],
                       "tmax": d["temperature_2m_max"], "rain": d["precipitation_sum"]})
    if with_et0:
        et0 = d.get("et0_fao_evapotranspiration") or [0.0] * n
        df["et0"] = [0.0 if v is None else v for v in et0]
    return df


@st.cache_data(ttl=3600, show_spinner=False)
def get_forecast(lat, lon):
    data, offline = fetch_json(
        "https://api.open-meteo.com/v1/forecast",
        {"latitude": lat, "longitude": lon, "timezone": "Asia/Tashkent", "forecast_days": 7,
         "daily": "temperature_2m_min,temperature_2m_max,precipitation_sum,et0_fao_evapotranspiration"},
        f"fc_{lat:.2f}_{lon:.2f}",
    )
    return _frame(data["daily"], with_et0=True), offline


@st.cache_data(ttl=86400, show_spinner=False)
def get_history(lat, lon):
    data, offline = fetch_json(
        "https://archive-api.open-meteo.com/v1/archive",
        {"latitude": lat, "longitude": lon, "timezone": "Asia/Tashkent",
         "start_date": HIST_START, "end_date": HIST_END,
         "daily": "temperature_2m_min,temperature_2m_max,precipitation_sum"},
        f"hist_{lat:.2f}_{lon:.2f}",
    )
    df = _frame(data["daily"]).dropna(subset=["tmin", "tmax"])
    return df, offline


# ---------------------------------------------------------------- day-of-year helpers
def doy_of(d):
    return d.timetuple().tm_yday


def doy_to_date(doy):
    return date(2023, 1, 1) + timedelta(days=int(doy) - 1)


def check_doy(md):
    return date(2023, md[0], md[1]).timetuple().tm_yday


def clamp(x, lo=0.0, hi=100.0):
    return max(lo, min(hi, x))


# ---------------------------------------------------------------- frost logic (same rules as before)
def frost_stats(hist, temp, check_md):
    """For each year: the last spring night (Jan-Jun) with tmin <= temp. 0 = no frost that year."""
    spring = hist[hist.date.dt.month <= 6]
    doys = {}
    for year, g in spring.groupby(spring.date.dt.year):
        cold = g[g.tmin <= temp]
        doys[year] = cold.date.max().dayofyear if len(cold) else 0
    doys = pd.Series(doys, dtype=float)
    chk = check_doy(check_md)
    safe_doy = int(round(doys.quantile(0.9)))   # 9 years out of 10 the last frost came before this day
    median_doy = int(round(doys.median()))
    risk = float((doys > chk).mean())           # share of years with frost AFTER the sensitive date
    return doys, safe_doy, median_doy, risk


def season_rain(hist):
    """Average rain from April to September, mm per year."""
    grow = hist[hist.date.dt.month.between(4, 9)]
    return grow.groupby(grow.date.dt.year)["rain"].sum().mean()


def rain_share(rain, need):
    """Per cent (0-100) of a water need that the rain covers."""
    return clamp(100 * rain / need) if need else 0.0


@st.cache_data(show_spinner=False)
def saved_season_rain():
    """Aprel-September rain for every region from the saved history in cache/, without downloading anything.
    The history covers a fixed period (HIST_START to HIST_END), so the saved copy matches the live data.
    Used to colour the map; a region without a saved copy is left out."""
    out = {}
    for name, (la, lo, _) in REGIONS.items():
        f = CACHE / f"hist_{la:.2f}_{lo:.2f}.json"
        try:
            hist = _frame(json.loads(f.read_text())["daily"]).dropna(subset=["tmin", "tmax"])
            out[name] = float(season_rain(hist))
        except Exception:
            continue
    return out


def score_crops(hist, salt_risk, extra_water=0.0, cats=None, season=None):
    """Score every crop for one place. extra_water = mm the farmer can add this season."""
    july_max = hist[hist.date.dt.month == 7]["tmax"].mean()
    rain = season_rain(hist)
    rows = []
    for key, c in CROPS.items():
        if season and season not in c["sow"]:
            continue
        if cats and c["cat"] not in cats:
            continue
        _, safe_doy, _, risk = frost_stats(hist, c["frost_temp"], c["check"])
        frost_s = 100 * (1 - risk)
        heat_s = clamp(100 - 12 * max(0.0, july_max - c["heat_limit"]))
        gap = max(0.0, c["water_mm"] - (rain + extra_water))
        water_s = clamp(100 - gap / 12)
        salt_s = 100 if c["salt_tol"] >= salt_risk else 100 - 40 * (salt_risk - c["salt_tol"])
        fit = 0.35 * frost_s + 0.20 * heat_s + 0.25 * water_s + 0.20 * salt_s
        final = 0.8 * fit + 0.2 * c["income"] * 20
        rows.append(dict(key=key, cat=c["cat"], frost=frost_s, heat=heat_s, water=water_s, salt=salt_s,
                         fit=fit, final=final, safe_doy=safe_doy, risk=risk, need=c["water_mm"],
                         gap=gap, irrigation=gap * 10, income=c["income"], ft=c["frost_temp"],
                         heat_limit=c["heat_limit"], salt_tol=c["salt_tol"]))
    df = pd.DataFrame(rows)
    if len(df):
        df = df.sort_values("final", ascending=False).reset_index(drop=True)
    return df, july_max, rain


def alert_level(fc, crop, force=False):
    """green / yellow / red / off for the frost threat, plus the coldest night and its date."""
    i = fc.tmin.idxmin()
    low = float(fc.tmin.min())
    day = fc.loc[i, "date"]
    s, e = crop["sensitive"]
    in_season = force or any(s <= m <= e for m in fc.date.dt.month)
    ft = crop["frost_temp"]
    if not in_season:
        level = "off"
    elif low <= ft:
        level = "red"
    elif low <= ft + 2:
        level = "yellow"
    else:
        level = "green"
    return level, low, day


def band(value, cuts):
    """Turn a number into low / moderate / high / critical using three cut-off values."""
    n = sum(1 for c in cuts if value >= c)
    return LEVELS[n]


def threats(fc, crop):
    """Risk for the next 7 days: frost, heat, heavy rain and water shortage.
    Cut-offs are rough rules of thumb, shown to the user as such."""
    ft = crop["frost_temp"]
    lvl, low, day_f = alert_level(fc, crop)
    frost_level = "low"
    if lvl == "red":
        frost_level = "critical" if low <= ft - 3 else "high"
    elif lvl == "yellow":
        frost_level = "moderate"
    i_h = fc.tmax.idxmax()
    hmax = float(fc.tmax.max())
    i_r = fc.rain.idxmax()
    rmax = float(fc.rain.max())
    deficit = float(fc.et0.sum() - fc.rain.sum())
    return [
        dict(key="frost", level=frost_level, value=low, day=day_f, unit="°C", off=(lvl == "off")),
        dict(key="heat", level=band(hmax, (34, 37, 40)), value=hmax, day=fc.loc[i_h, "date"], unit="°C", off=False),
        dict(key="rain", level=band(rmax, (15, 30, 50)), value=rmax, day=fc.loc[i_r, "date"], unit="mm", off=False),
        dict(key="water", level=band(deficit, (20, 35, 50)), value=deficit, day=None, unit="mm", off=False),
    ]


def timeline(fc, crop):
    """One row per forecast day with the threats that day reaches the rough thresholds."""
    ft = crop["frost_temp"]
    s, e = crop["sensitive"]
    rows = []
    for _, r in fc.iterrows():
        flags = []
        if s <= r.date.month <= e and r.tmin <= ft + 2:
            flags.append("frost")
        if r.tmax >= 34:
            flags.append("heat")
        if r.rain >= 15:
            flags.append("rain")
        rows.append(dict(date=r.date, tmin=float(r.tmin), tmax=float(r.tmax), rain=float(r.rain), flags=flags))
    return rows


def nearest_region(lat, lon):
    def dist(r):
        la, lo, _ = REGIONS[r]
        p = math.pi / 180
        a = (math.sin((la - lat) * p / 2) ** 2
             + math.cos(lat * p) * math.cos(la * p) * math.sin((lo - lon) * p / 2) ** 2)
        return 2 * 6371 * math.asin(math.sqrt(a))
    return min(REGIONS, key=dist)


def load_region(region):
    """(forecast, history, offline) for a region, or None if the data cannot be loaded."""
    la, lo, _ = REGIONS[region]
    try:
        fc, off1 = get_forecast(la, lo)
        hist, off2 = get_history(la, lo)
    except Exception:
        return None
    return fc, hist, (off1 or off2)
