"""One-off helper: fill the offline weather cache and check the demo's frost nights.

Run with: python check_demo.py
Only needs requests + pandas (both already installed).
"""

import json
import time
from pathlib import Path

import pandas as pd
import requests

# copied from app.py, keep in sync (we must not import app.py: it starts Streamlit)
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

# copied from app.py, keep in sync (only these two crops matter for tab 3)
CROPS = {
    "tomato": dict(names=("Tomato", "Pomidor", "Помидор"), frost_temp=0, check=(4, 25),
                   sensitive=(4, 6), heat_limit=35, water_mm=600, salt_tol=1, income=4),
    "apricot": dict(names=("Apricot", "O'rik", "Абрикос"), frost_temp=-1.5, check=(3, 20),
                    sensitive=(3, 4), heat_limit=38, water_mm=650, salt_tol=0, income=4),
}

CACHE = Path("cache")
CACHE.mkdir(exist_ok=True)
HIST_START, HIST_END = "2015-01-01", "2025-12-31"

# Same two Open-Meteo URLs, params and file names as get_forecast() / get_history().
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
HISTORY_URL = "https://archive-api.open-meteo.com/v1/archive"


def save_json(url, params, key):
    """Download one JSON answer and save it in cache/ exactly like app.py does."""
    for attempt in range(5):
        response = requests.get(url, params=params, timeout=25)
        if response.status_code != 429:
            response.raise_for_status()
            (CACHE / f"{key}.json").write_text(json.dumps(response.json()), encoding="utf-8")
            return
        # The free API sometimes answers 429; wait at most 60s, then retry.
        wait = min(int(response.headers.get("Retry-After", 10)), 60)
        print(f"  rate limited, waiting {wait}s (retry {attempt + 1}/5)")
        time.sleep(wait)
    print("  still rate limited after 5 retries; giving up on this request")
    response.raise_for_status()  # still failing: let the caller print the error


def read_history(lat, lon):
    """Rebuild the history DataFrame from the cached file (same columns as app.py)."""
    data = json.loads((CACHE / f"hist_{lat:.2f}_{lon:.2f}.json").read_text(encoding="utf-8"))
    daily = data["daily"]
    return pd.DataFrame({
        "date": pd.to_datetime(daily["time"]),
        "tmin": daily["temperature_2m_min"],
        "tmax": daily["temperature_2m_max"],
        "rain": daily["precipitation_sum"],
    })


def replay_nights(hist, crop):
    """Tab 3 rule: for each year, keep the coldest night from check date to 30 June."""
    month, day = crop["check"]
    events = []
    for year, group in hist.groupby(hist.date.dt.year):
        cold = group[(group.date >= pd.Timestamp(year, month, day))
                     & (group.date <= pd.Timestamp(year, 6, 30))
                     & (group.tmin <= crop["frost_temp"])]
        if len(cold):
            row = cold.loc[cold.tmin.idxmin()]
            events.append((row.date, float(row.tmin)))
    return events


# 1. Download both files for every region; a failed region must not stop the others.
downloaded = []
for name, (lat, lon, _salt) in REGIONS.items():
    try:
        save_json(FORECAST_URL, {
            "latitude": lat, "longitude": lon, "timezone": "Asia/Tashkent", "forecast_days": 7,
            "daily": "temperature_2m_min,temperature_2m_max,precipitation_sum,et0_fao_evapotranspiration",
        }, f"fc_{lat:.2f}_{lon:.2f}")
        save_json(HISTORY_URL, {
            "latitude": lat, "longitude": lon, "timezone": "Asia/Tashkent",
            "start_date": HIST_START, "end_date": HIST_END,
            "daily": "temperature_2m_min,temperature_2m_max,precipitation_sum",
        }, f"hist_{lat:.2f}_{lon:.2f}")
        downloaded.append((name, lat, lon))
        print(f"{name}: saved forecast + history")
    except Exception as err:
        print(f"{name}: ERROR {err}")  # print the problem and carry on
    time.sleep(1)  # wait 1 second between regions

# 2. Check the frost nights and collect the two report parts.
table_rows = []
summary_rows = []
for name, lat, lon in downloaded:
    raw = read_history(lat, lon)
    missing = int(raw["tmin"].isna().sum())  # count before app.py's dropna()
    hist = raw.dropna(subset=["tmin", "tmax"])
    for crop_name, crop in CROPS.items():
        events = replay_nights(hist, crop)
        if events:
            date, tmin = min(events, key=lambda event: event[1])  # coldest of the year winners
            date_text, tmin_text = date.strftime("%Y-%m-%d"), f"{tmin:.1f}"
        else:
            date_text, tmin_text = "-", "-"
        table_rows.append({"region": name, "crop": crop_name, "frost_years": len(events),
                           "coldest_night": date_text, "tmin": tmin_text})
    summary_rows.append((name, raw.date.min().strftime("%Y-%m-%d"),
                         raw.date.max().strftime("%Y-%m-%d"), len(raw), missing))

# 3. Print one table, then one short summary line per region.
print()
print(pd.DataFrame(table_rows).to_string(index=False))
print()
for name, first, last, rows, missing in summary_rows:
    print(f"{name}: first {first}, last {last}, rows {rows}, missing tmin {missing}")
