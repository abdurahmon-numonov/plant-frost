"""
Plant + Frost: a beginner-friendly crop and frost-risk helper for Uzbekistan.

Run it:   streamlit run app.py
Data:     Open-Meteo (free, no API key). Crop numbers are rough, edit CROPS below.
"""
import json
import math
from datetime import date, timedelta
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import requests
import streamlit as st

try:
    import folium
    from streamlit_folium import st_folium

    HAS_MAP = True
except ImportError:  # the app still works with the dropdown only
    HAS_MAP = False

st.set_page_config(page_title="Plant + Frost", page_icon="🌱", layout="wide")

# ----------------------------------------------------------------------------
# 1. DATA YOU CAN EDIT
# ----------------------------------------------------------------------------
# salt risk: 0 = low, 1 = medium, 2 = high  (rough regional labels, NOT a soil test)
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

# names = (English, Uzbek, Russian)
# frost_temp  = night temperature (C) where the crop gets damaged
# check       = (month, day) when the crop becomes sensitive to frost
# sensitive   = (first month, last month) of the frost-sensitive season
# heat_limit  = July daytime temperature (C) above which the crop suffers
# water_mm    = water the crop needs in a season (mm)   1 mm = 10 m3 per hectare
# salt_tol    = 0 sensitive, 1 medium, 2 tolerant
# income      = 1 (low) to 5 (high), a ROUGH guess: replace with stat.uz / market data
CROPS = {
    "wheat": dict(names=("Winter wheat", "Kuzgi bug'doy", "Озимая пшеница"), frost_temp=-2, check=(4, 10),
                  sensitive=(4, 5), heat_limit=40, water_mm=450, salt_tol=1, income=2),
    "tomato": dict(names=("Tomato", "Pomidor", "Помидор"), frost_temp=0, check=(4, 25),
                   sensitive=(4, 6), heat_limit=35, water_mm=600, salt_tol=1, income=4),
    "onion": dict(names=("Onion", "Piyoz", "Лук"), frost_temp=-3, check=(3, 25),
                  sensitive=(3, 5), heat_limit=36, water_mm=450, salt_tol=0, income=3),
    "melon": dict(names=("Melon", "Qovun", "Дыня"), frost_temp=0, check=(5, 1),
                  sensitive=(4, 6), heat_limit=38, water_mm=400, salt_tol=1, income=3),
    "grapes": dict(names=("Grapes", "Uzum", "Виноград"), frost_temp=-1.5, check=(4, 20),
                   sensitive=(4, 5), heat_limit=38, water_mm=600, salt_tol=1, income=4),
    "apricot": dict(names=("Apricot", "O'rik", "Абрикос"), frost_temp=-1.5, check=(3, 20),
                    sensitive=(3, 4), heat_limit=38, water_mm=650, salt_tol=0, income=4),
    "pomegranate": dict(names=("Pomegranate", "Anor", "Гранат"), frost_temp=-2, check=(4, 15),
                        sensitive=(3, 5), heat_limit=42, water_mm=550, salt_tol=2, income=4),
}

LANGS = {"English": 0, "O'zbekcha": 1, "Русский": 2}

# ----------------------------------------------------------------------------
# 2. TEXT IN THREE LANGUAGES  (index 0 = English, 1 = Uzbek, 2 = Russian)
# ----------------------------------------------------------------------------
TXT = {
    "subtitle": (
        "Find out what to plant on your land, and when a cold night could destroy it.",
        "Yeringizga nima ekish kerakligini va qaysi tunda sovuq hosilni yo'q qilishi mumkinligini bilib oling.",
        "Узнайте, что посадить на вашем участке и в какую ночь мороз может уничтожить урожай.",
    ),
    "lang": ("Language", "Til", "Язык"),
    "step1": ("Step 1: Where is your land?", "1-qadam: Yeringiz qayerda?", "Шаг 1: Где ваш участок?"),
    "step2": ("Step 2: Which crop should we watch for frost?",
              "2-qadam: Qaysi ekin uchun sovuqni kuzatamiz?",
              "Шаг 2: Для какой культуры следим за заморозками?"),
    "pick_region": ("Choose a region", "Viloyatni tanlang", "Выберите область"),
    "map_hint": ("Or click anywhere on the map", "Yoki xaritada istalgan joyni bosing",
                 "Или нажмите на любое место на карте"),
    "tab1": ("What to plant", "Nima ekish kerak", "Что сажать"),
    "tab2": ("Frost risk", "Sovuq xavfi", "Риск заморозков"),
    "tab3": ("Replay a real frost", "Oldingi sovuqni qayta ko'rish", "Повтор настоящих заморозков"),
    "tab4": ("How it works", "Qanday ishlaydi", "Как это работает"),
    "top3": ("Best 3 crops for this place", "Bu joy uchun eng yaxshi 3 ta ekin",
             "3 лучшие культуры для этого места"),
    "score": ("Fit score", "Mosligi (ball)", "Оценка пригодности"),
    "plant_after": ("Frost unlikely after", "Bu sanadan keyin sovuq kam", "После этой даты мороз маловероятен"),
    "irrigation": ("Extra water needed", "Qo'shimcha suv kerak", "Нужно воды на полив"),
    "income": ("Income level (rough)", "Daromad darajasi (taxminiy)", "Уровень дохода (примерно)"),
    "s_frost": ("Frost safety", "Sovuqdan xavfsizlik", "Защита от мороза"),
    "s_heat": ("Heat", "Issiqlik", "Жара"),
    "s_water": ("Water", "Suv", "Вода"),
    "s_salt": ("Salt in soil", "Tuproq sho'rligi", "Засоление почвы"),
    "radar": ("Compare the top 3", "Top 3 ni solishtirish", "Сравнение топ-3"),
    "all_crops": ("All crops ranked", "Barcha ekinlar reytingi", "Рейтинг всех культур"),
    "m1": ("Coldest night (next 7 days)", "Eng sovuq tun (7 kun)", "Самая холодная ночь (7 дней)"),
    "m2": ("Typical last spring frost", "Odatdagi oxirgi bahorgi sovuq", "Обычный последний весенний мороз"),
    "m3": ("Years with a late frost", "Kech sovuq bo'lgan yillar", "Годы с поздним морозом"),
    "forecast_title": ("Next 7 days: night and day temperature", "Keyingi 7 kun: tun va kun harorati",
                       "Ближайшие 7 дней: ночная и дневная температура"),
    "damage_line": ("Damage level", "Zarar darajasi", "Уровень повреждения"),
    "warn_line": ("Warning level", "Ogohlantirish darajasi", "Уровень предупреждения"),
    "hist_title": ("Last spring frost in each year", "Har yilgi oxirgi bahorgi sovuq sanasi",
                   "Дата последнего весеннего мороза по годам"),
    "hist_hint": (
        "Each dot is one year. A dot above the green line means frost came after the safe date.",
        "Har bir nuqta - bitta yil. Yashil chiziqdan yuqoridagi nuqta: sovuq xavfsiz sanadan keyin kelgan.",
        "Каждая точка - один год. Точка выше зелёной линии: мороз пришёл после безопасной даты.",
    ),
    "replay_intro": (
        "Pick a real cold night from the past. We show what the warning would have looked like 3 days before.",
        "O'tmishdagi haqiqiy sovuq tunni tanlang. Ilova 3 kun oldin qanday ogohlantirishini ko'rsatamiz.",
        "Выберите реальную холодную ночь из прошлого. Покажем, какое предупреждение вы получили бы за 3 дня.",
    ),
    "replay_pick": ("Choose a frost night", "Sovuq tunni tanlang", "Выберите ночь с морозом"),
    "replay_none": (
        "No damaging frost found for this crop at this place in recent years.",
        "Oxirgi yillarda bu joyda bu ekin uchun xavfli sovuq topilmadi.",
        "За последние годы здесь не найдено опасных заморозков для этой культуры.",
    ),
    "replay_warning": ("3 days before, the app would have said:", "3 kun oldin ilova shunday deyardi:",
                       "За 3 дня до этого приложение сказало бы:"),
    "replay_note": (
        "This replay uses measured temperatures. A real forecast can be off by 1 to 3 degrees.",
        "Bu qayta ko'rish o'lchangan haroratdan foydalanadi. Haqiqiy prognoz 1-3 darajaga xato bo'lishi mumkin.",
        "Повтор использует измеренные температуры. Настоящий прогноз может ошибаться на 1-3 градуса.",
    ),
    "loading": ("Loading weather data...", "Ob-havo ma'lumotlari yuklanmoqda...", "Загружаем данные о погоде..."),
    "api_error": (
        "Could not load weather data. Check your internet and try again.",
        "Ob-havo ma'lumotini yuklab bo'lmadi. Internetni tekshirib, qayta urinib ko'ring.",
        "Не удалось загрузить данные о погоде. Проверьте интернет и попробуйте снова.",
    ),
    "offline": (
        "The internet source did not answer, so saved data is shown.",
        "Internet manbasi javob bermadi, saqlangan ma'lumot ko'rsatilmoqda.",
        "Источник не ответил, показаны сохранённые данные.",
    ),
    "region_note": (
        "Nearest region used for the soil-salt estimate: {r} (approximate)",
        "Tuproq sho'rligi bahosi uchun eng yaqin viloyat: {r} (taxminiy)",
        "Для оценки засоления взята ближайшая область: {r} (примерно)",
    ),
    "outside": (
        "This point looks outside Uzbekistan, so results may be less accurate.",
        "Bu nuqta O'zbekistondan tashqarida ko'rinadi, natija aniqligi past bo'lishi mumkin.",
        "Эта точка вне Узбекистана, результат может быть менее точным.",
    ),
    "green_t": ("Safe: no frost expected in the next 7 days", "Xavfsiz: 7 kun ichida sovuq kutilmaydi",
                "Безопасно: мороза в ближайшие 7 дней не ожидается"),
    "green": ("Nights stay above the damage level for {c} ({t}°C).",
              "Tunlar {c} uchun zarar darajasi ({t}°C) dan issiq bo'ladi.",
              "Ночи теплее уровня повреждения для культуры {c} ({t}°C)."),
    "yellow_t": ("Watch out: a cold night is coming", "Diqqat: sovuq tun yaqinlashmoqda",
                 "Внимание: приближается холодная ночь"),
    "yellow": ("Lowest forecast is {m}°C ({d}). {c} is damaged at {t}°C, so be ready to cover or irrigate.",
               "Eng past prognoz {m}°C ({d}). {c} uchun zarar darajasi {t}°C, shuning uchun yopish yoki sug'orishga tayyor bo'ling.",
               "Минимум по прогнозу {m}°C ({d}). Культура {c} повреждается при {t}°C, будьте готовы укрыть или полить."),
    "red_t": ("Danger: frost expected", "Xavf: sovuq kutilmoqda", "Опасность: ожидается мороз"),
    "red": ("Forecast {m}°C ({d}), at or below the damage level ({t}°C) for {c}. Irrigate in the evening or cover the plants tonight.",
            "Prognoz {m}°C ({d}) - {c} uchun zarar darajasi ({t}°C) dan past yoki teng. Kechqurun sug'oring yoki o'simliklarni yoping.",
            "Прогноз {m}°C ({d}) - ниже или равно уровню повреждения ({t}°C) для культуры {c}. Вечером полейте или укройте растения."),
    "off_t": ("Not the frost season for this crop", "Bu ekin uchun hozir sovuq mavsumi emas",
              "Для этой культуры сейчас не сезон заморозков"),
    "off": ("In this period {c} is not frost-sensitive. Coldest forecast night: {m}°C ({d}).",
            "Bu davrda {c} sovuqqa sezgir emas. Eng sovuq prognoz: {m}°C ({d}).",
            "В этот период {c} не чувствительна к морозу. Самая холодная ночь по прогнозу: {m}°C ({d})."),
    "how": (
        """
**1. Weather history.** We download about 11 years of daily temperatures for your exact point from Open-Meteo (free, no key).

**2. Frost dates.** For each year we find the last cold night of spring, then count how often frost came after the date when a crop is sensitive.

**3. Crop table.** Each crop has a damage temperature, heat limit, water need, salt tolerance and a rough income level. These numbers are approximate. Replace them with local agronomy data.

**4. Score.** Fit = 35% frost safety + 20% heat + 25% water + 20% soil salt. Final rank = 80% fit + 20% income level.

**5. Frost alert.** We compare the next 7 days of forecast lows with the crop's damage temperature: green, yellow or red.

**Limits.** These are risk estimates, not predictions. Soil salt is a rough regional label, not a soil test. Ask a local agronomist before you decide.
""",
        """
**1. Ob-havo tarixi.** Open-Meteo (bepul) dan aniq nuqtangiz uchun taxminan 11 yillik kunlik haroratni yuklaymiz.

**2. Sovuq sanalari.** Har yil uchun bahorgi oxirgi sovuq tunni topamiz va ekin sezgir bo'lgan sanadan keyin sovuq qanchalik tez-tez kelganini sanaymiz.

**3. Ekinlar jadvali.** Har bir ekinning zarar harorati, issiqlik chegarasi, suv talabi, sho'rga chidamliligi va taxminiy daromad darajasi bor. Raqamlar taxminiy, ularni mahalliy agronom ma'lumotlari bilan almashtiring.

**4. Ball.** Moslik = 35% sovuqdan xavfsizlik + 20% issiqlik + 25% suv + 20% sho'rlik. Yakuniy o'rin = 80% moslik + 20% daromad darajasi.

**5. Sovuq ogohlantirishi.** Keyingi 7 kunlik eng past haroratni ekinning zarar harorati bilan solishtiramiz: yashil, sariq yoki qizil.

**Cheklovlar.** Bu xavf bahosi, bashorat emas. Tuproq sho'rligi - taxminiy hududiy belgi. Qaror qilishdan oldin mahalliy agronomdan so'rang.
""",
        """
**1. История погоды.** Мы загружаем около 11 лет суточных температур для вашей точки из Open-Meteo (бесплатно).

**2. Даты заморозков.** Для каждого года находим последнюю холодную ночь весны и считаем, как часто мороз приходил после даты, когда культура уязвима.

**3. Таблица культур.** У каждой культуры есть температура повреждения, предел жары, потребность в воде, солевыносливость и примерный уровень дохода. Цифры приблизительные, замените их данными местных агрономов.

**4. Оценка.** Пригодность = 35% защита от мороза + 20% жара + 25% вода + 20% засоление. Итог = 80% пригодность + 20% доход.

**5. Предупреждение о морозе.** Сравниваем минимумы прогноза на 7 дней с температурой повреждения культуры: зелёный, жёлтый или красный.

**Ограничения.** Это оценка риска, а не предсказание. Засоление - грубая региональная метка, не анализ почвы. Посоветуйтесь с местным агрономом.
""",
    ),
}

L = LANGS[st.sidebar.radio("🌐 Language / Til / Язык", list(LANGS.keys()))]


def t(key, **kw):
    """Get a text in the chosen language."""
    s = TXT[key][L]
    return s.format(**kw) if kw else s


def cname(key):
    return CROPS[key]["names"][L]


# ----------------------------------------------------------------------------
# 3. GETTING WEATHER DATA (with a saved-file backup in case the internet fails)
# ----------------------------------------------------------------------------
CACHE = Path("cache")
CACHE.mkdir(exist_ok=True)
HIST_START, HIST_END = "2015-01-01", "2025-12-31"


def fetch_json(url, params, key):
    """Download JSON; if the internet fails, use the file saved last time."""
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


@st.cache_data(ttl=3600, show_spinner=False)
def get_forecast(lat, lon):
    data, offline = fetch_json(
        "https://api.open-meteo.com/v1/forecast",
        {"latitude": lat, "longitude": lon, "timezone": "Asia/Tashkent", "forecast_days": 7,
         "daily": "temperature_2m_min,temperature_2m_max,precipitation_sum,et0_fao_evapotranspiration"},
        f"fc_{lat:.2f}_{lon:.2f}",
    )
    d = data["daily"]
    df = pd.DataFrame({"date": pd.to_datetime(d["time"]), "tmin": d["temperature_2m_min"],
                       "tmax": d["temperature_2m_max"], "rain": d["precipitation_sum"]})
    return df, offline


@st.cache_data(ttl=86400, show_spinner=False)
def get_history(lat, lon):
    data, offline = fetch_json(
        "https://archive-api.open-meteo.com/v1/archive",
        {"latitude": lat, "longitude": lon, "timezone": "Asia/Tashkent",
         "start_date": HIST_START, "end_date": HIST_END,
         "daily": "temperature_2m_min,temperature_2m_max,precipitation_sum"},
        f"hist_{lat:.2f}_{lon:.2f}",
    )
    d = data["daily"]
    df = pd.DataFrame({"date": pd.to_datetime(d["time"]), "tmin": d["temperature_2m_min"],
                       "tmax": d["temperature_2m_max"], "rain": d["precipitation_sum"]})
    return df.dropna(subset=["tmin", "tmax"]), offline


# ----------------------------------------------------------------------------
# 4. THE "BRAIN": frost statistics, crop scores, alerts
# ----------------------------------------------------------------------------
def clamp(x, lo=0.0, hi=100.0):
    return max(lo, min(hi, x))


def doy_to_date(doy):
    return date(2023, 1, 1) + timedelta(days=int(doy) - 1)


def doy_text(doy):
    return doy_to_date(doy).strftime("%d %b") if doy > 0 else "-"


def frost_stats(hist, temp, check_md):
    """For each year find the last spring night with tmin <= temp (Jan-Jun)."""
    spring = hist[hist.date.dt.month <= 6]
    doys = {}
    for year, g in spring.groupby(spring.date.dt.year):
        cold = g[g.tmin <= temp]
        doys[year] = cold.date.max().dayofyear if len(cold) else 0  # 0 = no frost that year
    doys = pd.Series(doys)
    check_doy = date(2023, check_md[0], check_md[1]).timetuple().tm_yday
    safe_doy = int(round(doys.quantile(0.9)))     # 9 years out of 10 the last frost was before this day
    median_doy = int(round(doys.median()))
    risk = float((doys > check_doy).mean())       # share of years with frost AFTER the sensitive date
    return doys, safe_doy, median_doy, risk


def score_crops(hist, salt_risk):
    july_max = hist[hist.date.dt.month == 7]["tmax"].mean()
    grow = hist[hist.date.dt.month.between(4, 9)]
    rain = grow.groupby(grow.date.dt.year)["rain"].sum().mean()
    rows = []
    for key, c in CROPS.items():
        _, safe_doy, _, risk = frost_stats(hist, c["frost_temp"], c["check"])
        frost_s = 100 * (1 - risk)
        heat_s = clamp(100 - 12 * max(0.0, july_max - c["heat_limit"]))
        gap = max(0.0, c["water_mm"] - rain)
        water_s = clamp(100 - gap / 12)
        salt_s = 100 if c["salt_tol"] >= salt_risk else 100 - 40 * (salt_risk - c["salt_tol"])
        fit = 0.35 * frost_s + 0.20 * heat_s + 0.25 * water_s + 0.20 * salt_s
        final = 0.8 * fit + 0.2 * c["income"] * 20
        rows.append(dict(key=key, frost=frost_s, heat=heat_s, water=water_s, salt=salt_s, fit=fit,
                         final=final, safe_doy=safe_doy, irrigation=gap * 10, income=c["income"]))
    df = pd.DataFrame(rows).sort_values("final", ascending=False).reset_index(drop=True)
    return df, july_max, rain


def alert_level(fc, crop, force=False):
    """green / yellow / red / off, plus the coldest night in the forecast."""
    low = float(fc.tmin.min())
    day = fc.loc[fc.tmin.idxmin(), "date"].strftime("%d %b")
    s, e = crop["sensitive"]
    in_season = force or any(s <= m <= e for m in fc.date.dt.month)
    ft = crop["frost_temp"]
    if not in_season:
        return "off", low, day
    if low <= ft:
        return "red", low, day
    if low <= ft + 2:
        return "yellow", low, day
    return "green", low, day


def show_banner(level, low, day, key):
    c = CROPS[key]
    msg = f"**{t(level + '_t')}**\n\n" + t(level, m=f"{low:.1f}", d=day, c=cname(key), t=c["frost_temp"])
    {"green": st.success, "yellow": st.warning, "red": st.error, "off": st.info}[level](msg)


def nearest_region(lat, lon):
    def dist(r):
        la, lo, _ = REGIONS[r]
        p = math.pi / 180
        a = (math.sin((la - lat) * p / 2) ** 2
             + math.cos(lat * p) * math.cos(la * p) * math.sin((lo - lon) * p / 2) ** 2)
        return 2 * 6371 * math.asin(math.sqrt(a))
    return min(REGIONS, key=dist)


# ----------------------------------------------------------------------------
# 5. CHARTS
# ----------------------------------------------------------------------------
def forecast_chart(fc, ft):
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=fc.date, y=fc.tmax, name="Max", mode="lines+markers", line=dict(color="#e8a33d")))
    fig.add_trace(go.Scatter(x=fc.date, y=fc.tmin, name="Min", mode="lines+markers", line=dict(color="#3b82c4")))
    x = [fc.date.min(), fc.date.max()]
    fig.add_trace(go.Scatter(x=x, y=[ft, ft], name=t("damage_line"), mode="lines",
                             line=dict(color="#d64545", dash="dash")))
    fig.add_trace(go.Scatter(x=x, y=[ft + 2, ft + 2], name=t("warn_line"), mode="lines",
                             line=dict(color="#e8a33d", dash="dot")))
    fig.update_layout(height=360, margin=dict(l=10, r=10, t=30, b=10), yaxis_title="°C",
                      legend=dict(orientation="h", y=-0.2), title=t("forecast_title"))
    return fig


def history_chart(doys, safe_doy, median_doy):
    d = doys[doys > 0]
    ys = [pd.Timestamp(doy_to_date(v)) for v in d.values]
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=list(d.index), y=ys, mode="markers", name="Last frost",
                             marker=dict(size=13, color="#3b82c4"),
                             hovertemplate="%{x}: %{y|%d %b}<extra></extra>"))
    if len(d):
        xs = [int(d.index.min()), int(d.index.max())]
        for doy, name, color in [(safe_doy, "90%", "#2e9d5b"), (median_doy, "50%", "#8a8a8a")]:
            y = pd.Timestamp(doy_to_date(doy))
            fig.add_trace(go.Scatter(x=xs, y=[y, y], mode="lines", name=name, line=dict(color=color, dash="dash")))
    fig.update_layout(height=340, margin=dict(l=10, r=10, t=30, b=10), title=t("hist_title"),
                      yaxis=dict(tickformat="%d %b"), xaxis=dict(dtick=1))
    return fig


def radar_chart(top):
    cats = [t("s_frost"), t("s_heat"), t("s_water"), t("s_salt")]
    fig = go.Figure()
    for _, r in top.iterrows():
        vals = [r["frost"], r["heat"], r["water"], r["salt"]]
        fig.add_trace(go.Scatterpolar(r=vals + vals[:1], theta=cats + cats[:1], fill="toself",
                                      name=cname(r["key"]), opacity=0.55))
    fig.update_layout(polar=dict(radialaxis=dict(range=[0, 100])), height=380,
                      margin=dict(l=40, r=40, t=20, b=20), legend=dict(orientation="h", y=-0.1))
    return fig


# ----------------------------------------------------------------------------
# 6. THE PAGE
# ----------------------------------------------------------------------------
st.title("🌱 Plant + Frost")
st.caption(t("subtitle"))

if "lat" not in st.session_state:
    st.session_state.lat, st.session_state.lon = REGIONS["Fergana"][0], REGIONS["Fergana"][1]


def on_region_change():
    r = REGIONS[st.session_state.region]
    st.session_state.lat, st.session_state.lon = r[0], r[1]


st.sidebar.header(t("step1"))
st.sidebar.selectbox(t("pick_region"), list(REGIONS.keys()), index=list(REGIONS.keys()).index("Fergana"),
                     key="region", on_change=on_region_change)
st.sidebar.header(t("step2"))
crop_key = st.sidebar.selectbox("", list(CROPS.keys()), index=list(CROPS.keys()).index("apricot"),
                                format_func=cname, label_visibility="collapsed")
crop = CROPS[crop_key]

lat, lon = round(st.session_state.lat, 3), round(st.session_state.lon, 3)
region = nearest_region(lat, lon)
salt_risk = REGIONS[region][2]

left, right = st.columns([1, 1.4])

with left:
    st.markdown(f"**📍 {lat:.3f}, {lon:.3f}**")
    if HAS_MAP:
        st.caption(t("map_hint"))
        m = folium.Map(location=[lat, lon], zoom_start=6, tiles="OpenStreetMap")
        folium.Marker([lat, lon]).add_to(m)
        try:
            out = st_folium(m, height=300, use_container_width=True, returned_objects=["last_clicked"])
        except TypeError:
            out = st_folium(m, height=300, width=420, returned_objects=["last_clicked"])
        click = (out or {}).get("last_clicked")
        if click and (click["lat"], click["lng"]) != st.session_state.get("last_click"):
            st.session_state.last_click = (click["lat"], click["lng"])
            st.session_state.lat, st.session_state.lon = click["lat"], click["lng"]
            st.rerun()
    else:
        st.map(pd.DataFrame({"lat": [lat], "lon": [lon]}), height=300)
    st.caption(t("region_note", r=region))
    if not (37 <= lat <= 46 and 55 <= lon <= 74):
        st.warning(t("outside"))

try:
    with st.spinner(t("loading")):
        fc, off1 = get_forecast(lat, lon)
        hist, off2 = get_history(lat, lon)
except Exception:
    st.error(t("api_error"))
    st.stop()

if off1 or off2:
    st.warning(t("offline"))

level, low, day = alert_level(fc, crop)
doys, safe_doy, median_doy, risk = frost_stats(hist, crop["frost_temp"], crop["check"])

with right:
    show_banner(level, low, day, crop_key)
    c1, c2, c3 = st.columns(3)
    c1.metric(t("m1"), f"{low:.1f}°C", day)
    c2.metric(t("m2"), doy_text(median_doy))
    n_years = len(doys)
    c3.metric(t("m3"), f"{int(round(risk * n_years))} / {n_years}")

tab1, tab2, tab3, tab4 = st.tabs([t("tab1"), t("tab2"), t("tab3"), t("tab4")])

# ---- Tab 1: what to plant
with tab1:
    ranked, july_max, rain = score_crops(hist, salt_risk)
    st.subheader(t("top3"))
    cols = st.columns(3)
    for col, (_, r) in zip(cols, ranked.head(3).iterrows()):
        with col.container(border=True):
            st.markdown(f"### {cname(r['key'])}")
            st.metric(t("score"), f"{r['final']:.0f} / 100")
            st.markdown(f"**{t('plant_after')}:** {doy_text(r['safe_doy'])}")
            st.markdown(f"**{t('irrigation')}:** {r['irrigation']:,.0f} m³/ha")
            st.markdown(f"**{t('income')}:** {'★' * int(r['income'])}{'☆' * (5 - int(r['income']))}")
            for label, val in [("s_frost", r["frost"]), ("s_heat", r["heat"]),
                               ("s_water", r["water"]), ("s_salt", r["salt"])]:
                st.progress(int(val), text=f"{t(label)}: {val:.0f}")
    a, b = st.columns(2)
    with a:
        st.subheader(t("radar"))
        st.plotly_chart(radar_chart(ranked.head(3)), width="stretch")
    with b:
        st.subheader(t("all_crops"))
        bar = ranked.assign(name=[cname(k) for k in ranked["key"]])
        fig = px.bar(bar.iloc[::-1], x="final", y="name", orientation="h", range_x=[0, 100],
                     color="final", color_continuous_scale="RdYlGn", labels={"final": t("score"), "name": ""})
        fig.update_layout(height=380, coloraxis_showscale=False, margin=dict(l=10, r=10, t=20, b=10))
        st.plotly_chart(fig, width="stretch")

# ---- Tab 2: frost risk
with tab2:
    st.plotly_chart(forecast_chart(fc, crop["frost_temp"]), width="stretch")
    st.plotly_chart(history_chart(doys, safe_doy, median_doy), width="stretch")
    st.caption(t("hist_hint"))

# ---- Tab 3: replay a real frost (your demo moment)
with tab3:
    st.write(t("replay_intro"))
    cm, cd = crop["check"]
    events = []
    for y, g in hist.groupby(hist.date.dt.year):
        g2 = g[(g.date >= pd.Timestamp(y, cm, cd)) & (g.date <= pd.Timestamp(y, 6, 30)) & (g.tmin <= crop["frost_temp"])]
        if len(g2):
            row = g2.loc[g2.tmin.idxmin()]
            events.append((row.date, float(row.tmin)))
    if not events:
        st.info(t("replay_none"))
    else:
        labels = {f"{d:%d %b %Y}: {v:.1f}°C": d for d, v in events}
        pick = st.selectbox(t("replay_pick"), list(labels.keys()))
        night = labels[pick]
        window = hist[(hist.date >= night - timedelta(days=2)) & (hist.date <= night + timedelta(days=4))]
        lvl, lo, dy = alert_level(window, crop, force=True)
        st.markdown(f"**{t('replay_warning')}**")
        show_banner(lvl, lo, dy, crop_key)
        st.plotly_chart(forecast_chart(window, crop["frost_temp"]), width="stretch")
        st.caption(t("replay_note"))

# ---- Tab 4: how it works
with tab4:
    st.markdown(t("how"))
    st.caption(f"July daytime max (avg): {july_max:.1f}°C  |  Apr-Sep rain (avg): {rain:.0f} mm")



