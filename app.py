"""
Plant + Frost: a beginner-friendly crop and frost-risk helper for Uzbekistan.

Run it:   streamlit run app.py
Data:     Open-Meteo (free, no API key). Crop numbers are rough, edit CROPS below.
"""
import json
import math
from datetime import date, timedelta
from html import escape
from pathlib import Path

import pandas as pd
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
        "Each dot is one year. Red dot: frost came after the crop became sensitive, so it was damaged. "
        "Green dot: frost came early, so the crop was safe.",
        "Har bir nuqta - bitta yil. Qizil nuqta: sovuq ekin sezgir bo'lgandan keyin kelgan, hosil zarar ko'rgan. "
        "Yashil nuqta: sovuq erta kelgan, ekin xavfsiz bo'lgan.",
        "Каждая точка - один год. Красная точка: мороз пришёл, когда культура уже была уязвима, урожай пострадал. "
        "Зелёная точка: мороз пришёл рано, культура была в безопасности.",
    ),
    "strip_title": ("Next 7 nights for {c}", "{c} uchun keyingi 7 tun", "Следующие 7 ночей: {c}"),
    "lg_safe": ("Safe", "Xavfsiz", "Безопасно"),
    "lg_watch": ("Watch", "Diqqat", "Внимание"),
    "lg_danger": ("Frost danger", "Sovuq xavfi", "Опасность мороза"),
    "dmg_label": ("{c} is damaged below {t}°C", "{c} {t}°C dan pastda zararlanadi",
                  "{c}: повреждение ниже {t}°C"),
    "sens_label": ("{c} becomes sensitive: {d}", "{c} sezgir bo'ladi: {d}", "{c} становится уязвимой: {d}"),
    "zone_bad": ("Frost came late: damage", "Sovuq kech keldi: zarar", "Мороз пришёл поздно: ущерб"),
    "zone_ok": ("Frost came early: safe", "Sovuq erta keldi: xavfsiz", "Мороз пришёл рано: безопасно"),
    "fc_hint": (
        "Bar: from night low to day high. Dot: night temperature. The coloured zones show where the crop is in danger.",
        "Ustun: tungi eng past haroratdan kunduzgi eng yuqorigacha. Nuqta: tungi harorat. Rangli zonalar ekin xavf ostida bo'lgan haroratni ko'rsatadi.",
        "Столбик: от ночного минимума до дневного максимума. Точка: ночная температура. Цветные зоны показывают, где культуре опасно.",
    ),
    "why": ("Strengths and weak points", "Kuchli va zaif tomonlar", "Сильные и слабые стороны"),
    "why_hint": ("Green is good, red is a problem. 100 = perfect.",
                 "Yashil - yaxshi, qizil - muammo. 100 = a'lo.",
                 "Зелёный - хорошо, красный - проблема. 100 = отлично."),
    "no_frost_year": ("no frost", "sovuq yo'q", "без мороза"),
    "weekdays": (("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"),
                 ("Du", "Se", "Ch", "Pa", "Ju", "Sh", "Ya"),
                 ("Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс")),
    "months": (("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"),
               ("yan", "fev", "mar", "apr", "may", "iyun", "iyul", "avg", "sen", "okt", "noy", "dek"),
               ("янв", "фев", "мар", "апр", "мая", "июн", "июл", "авг", "сен", "окт", "ноя", "дек")),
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


def fmt_date(d):
    """'28 Nov' in the chosen language."""
    return f"{d.day:02d} {TXT['months'][L][d.month - 1]}"


def weekday(d):
    return TXT["weekdays"][L][d.weekday()]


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
    return fmt_date(doy_to_date(doy)) if doy > 0 else "-"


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
    day = fmt_date(fc.loc[fc.tmin.idxmin(), "date"])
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


LEVEL_ICON = {"green": "✅", "yellow": "⚠️", "red": "❄️", "off": "🌙"}


def show_banner(level, low, day, key):
    """A big coloured status card: the one thing a farmer must see first."""
    c = CROPS[key]
    msg = t(level, m=f"{low:.1f}", d=day, c=cname(key), t=c["frost_temp"])
    st.markdown(
        f"""<div class="pf-status pf-{level}">
              <div class="pf-status-icon">{LEVEL_ICON[level]}</div>
              <div><div class="pf-status-title">{escape(t(level + '_t'))}</div>
                   <div class="pf-status-msg">{escape(msg)}</div></div>
            </div>""",
        unsafe_allow_html=True,
    )


def nearest_region(lat, lon):
    def dist(r):
        la, lo, _ = REGIONS[r]
        p = math.pi / 180
        a = (math.sin((la - lat) * p / 2) ** 2
             + math.cos(lat * p) * math.cos(la * p) * math.sin((lo - lon) * p / 2) ** 2)
        return 2 * 6371 * math.asin(math.sqrt(a))
    return min(REGIONS, key=dist)




# ----------------------------------------------------------------------------
# 5. LOOK AND FEEL: colours, page style, charts
# ----------------------------------------------------------------------------
# One small palette used everywhere, so the same colour always means the same thing:
# red = frost damage, amber = watch out, green = safe.
RED, AMBER, GREEN = "#D64545", "#E39B1B", "#2E9D5B"
INK, MUTED, GRID, BAR = "#1E2A22", "#66736B", "#E3E8E0", "#C9D6E3"

CSS = """
<style>
.stApp {
  background:
    radial-gradient(1100px 480px at 0% -8%, #D9ECD6 0%, rgba(217,236,214,0) 60%),
    radial-gradient(900px 420px at 100% 0%, #DCE9F3 0%, rgba(220,233,243,0) 55%),
    #F3F6F1;
}
.block-container { padding-top: 3.6rem; max-width: 1240px; }

.pf-hero {
  position: relative; overflow: hidden; color: #fff; border-radius: 22px;
  padding: 26px 30px 22px; margin-bottom: 18px;
  background: linear-gradient(120deg, #1D5A39 0%, #2E7D4F 55%, #4F9F6B 100%);
  box-shadow: 0 12px 30px rgba(29, 90, 57, .20);
}
.pf-hero::after {
  content: "❄"; position: absolute; right: 26px; top: -28px;
  font-size: 160px; opacity: .10; line-height: 1;
}
.pf-hero-title { font-size: 2.15rem; font-weight: 800; letter-spacing: -.01em; }
.pf-hero-sub { opacity: .92; font-size: 1.05rem; margin-top: 4px; max-width: 760px; }
.pf-chips { margin-top: 14px; display: flex; gap: 8px; flex-wrap: wrap; }
.pf-chip {
  background: rgba(255,255,255,.16); border: 1px solid rgba(255,255,255,.28);
  padding: 4px 12px; border-radius: 999px; font-size: .9rem;
}

.pf-status {
  display: flex; gap: 16px; align-items: center; padding: 18px 20px;
  border-radius: 16px; border: 1px solid; margin-bottom: 12px;
}
.pf-status-icon { font-size: 2.3rem; line-height: 1; }
.pf-status-title { font-weight: 800; font-size: 1.25rem; }
.pf-status-msg { font-size: 1rem; margin-top: 3px; }
.pf-green  { background: #E6F4EA; border-color: #B7DEC3; color: #17532F; }
.pf-yellow { background: #FFF4DC; border-color: #F2D38C; color: #6B4A00; }
.pf-red    { background: #FDE8E8; border-color: #F3B4B4; color: #8A1F1F; }
.pf-off    { background: #EAF0F7; border-color: #C8D6E8; color: #2A4566; }

.pf-tiles { display: grid; grid-template-columns: repeat(3, 1fr); gap: 12px; }
.pf-tile, .pf-night, .pf-crop, [class*="st-key-card"] {
  background: #fff; border: 1px solid #E3E9E1; border-radius: 16px;
  box-shadow: 0 1px 3px rgba(20, 40, 30, .07);
}
.pf-tile { padding: 14px 16px; }
.pf-tile-label { color: #66736B; font-size: .85rem; }
.pf-tile-value { font-size: 1.75rem; font-weight: 800; color: #1E2A22; margin-top: 2px; }
.pf-tile-sub { color: #66736B; font-size: .85rem; }

.pf-section { font-size: 1.3rem; font-weight: 800; color: #1E2A22; margin: 22px 0 10px; }
.pf-strip { display: grid; grid-template-columns: repeat(7, 1fr); gap: 10px; }
.pf-night { padding: 12px 6px 10px; text-align: center; border-top: 6px solid var(--c); }
.pf-night .wd { font-weight: 700; color: #1E2A22; }
.pf-night .dt { color: #66736B; font-size: .8rem; }
.pf-night .lo { font-size: 1.65rem; font-weight: 800; color: var(--c); margin-top: 6px; }
.pf-night .hi { color: #66736B; font-size: .85rem; }
.pf-legend { display: flex; gap: 18px; flex-wrap: wrap; font-size: .88rem; color: #66736B; margin: 10px 0 4px; }
.pf-legend i { display: inline-block; width: 11px; height: 11px; border-radius: 50%; margin-right: 6px; vertical-align: -1px; }

[class*="st-key-card"] { padding: 16px 18px 10px; }
.pf-crop { padding: 18px 18px 14px; height: 100%; }
.pf-crop-head { display: flex; align-items: center; gap: 10px; }
.pf-medal { font-size: 1.7rem; }
.pf-crop-name { font-size: 1.35rem; font-weight: 800; color: #1E2A22; }
.pf-score { margin: 8px 0 12px; }
.pf-score b { font-size: 2.4rem; font-weight: 800; color: #2E7D4F; }
.pf-score span { color: #66736B; margin-left: 4px; }
.pf-facts div { display: flex; justify-content: space-between; gap: 8px; padding: 6px 0;
                border-top: 1px dashed #E3E9E1; color: #66736B; font-size: .93rem; }
.pf-facts b { color: #1E2A22; white-space: nowrap; }
.pf-f { margin-top: 10px; }
.pf-f-top { display: flex; justify-content: space-between; font-size: .88rem; color: #66736B; }
.pf-f-top b { color: #1E2A22; }
.pf-track { height: 8px; background: #EDF1EB; border-radius: 99px; margin-top: 4px; overflow: hidden; }
.pf-fill { height: 100%; border-radius: 99px; }
.pf-note { color: #66736B; font-size: .88rem; }

.stTabs [role="tablist"] {
  gap: 6px; background: #fff; padding: 6px; border-radius: 14px; border: 1px solid #E3E9E1;
  box-shadow: 0 1px 3px rgba(20, 40, 30, .07);
}
.stTabs [role="tab"] { padding: 8px 18px; border-radius: 10px; height: auto; }
.stTabs [role="tab"] p { font-size: 1rem; font-weight: 600; }
.stTabs [role="tab"][aria-selected="true"] { background: #2E7D4F; }
.stTabs [role="tab"][aria-selected="true"] p { color: #fff; }
.stTabs [data-baseweb="tab-highlight"], .stTabs [data-baseweb="tab-border"],
.stTabs .react-aria-SelectionIndicator { display: none; }

@media (max-width: 800px) {
  .pf-strip { grid-template-columns: repeat(4, 1fr); }
  .pf-tiles { grid-template-columns: 1fr; }
  .pf-hero-title { font-size: 1.7rem; }
}
</style>
"""


def risk_color(temp, ft):
    """Colour of one night: red = damage, amber = close to damage, green = safe."""
    if temp <= ft:
        return RED
    if temp <= ft + 2:
        return AMBER
    return GREEN


def score_color(v):
    return GREEN if v >= 75 else AMBER if v >= 50 else RED


def style(fig, height):
    fig.update_layout(
        height=height, margin=dict(l=8, r=8, t=16, b=8), showlegend=False,
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Source Sans Pro, sans-serif", size=14, color=INK),
        hoverlabel=dict(bgcolor="white", font_size=14),
    )
    fig.update_xaxes(gridcolor=GRID, zeroline=False, showline=False)
    fig.update_yaxes(gridcolor=GRID, zeroline=False, showline=False)
    return fig


def legend_html():
    return (f'<div class="pf-legend"><span><i style="background:{GREEN}"></i>{t("lg_safe")}</span>'
            f'<span><i style="background:{AMBER}"></i>{t("lg_watch")}</span>'
            f'<span><i style="background:{RED}"></i>{t("lg_danger")}</span></div>')


def night_strip(fc, ft):
    """Seven small cards, one per night: the 'glance' view of the forecast."""
    cards = []
    for _, r in fc.iterrows():
        c = risk_color(r.tmin, ft)
        cards.append(f'<div class="pf-night" style="--c:{c}"><div class="wd">{weekday(r.date)}</div>'
                     f'<div class="dt">{fmt_date(r.date)}</div><div class="lo">{r.tmin:.0f}°</div>'
                     f'<div class="hi">☀️ {r.tmax:.0f}°</div></div>')
    return f'<div class="pf-strip">{"".join(cards)}</div>'


def forecast_chart(fc, ft, key):
    """Each day is one bar from the night low to the day high. The night dot is coloured by risk
    and the red / amber zones show where the crop gets hurt, so no legend is needed."""
    labels = [f"<b>{weekday(d)}</b><br>{fmt_date(d)}" for d in fc.date]
    lo = min(float(fc.tmin.min()), ft) - 4
    hi = float(fc.tmax.max()) + 4
    colors = [risk_color(v, ft) for v in fc.tmin]
    fig = go.Figure()
    fig.add_hrect(y0=lo, y1=ft, fillcolor=RED, opacity=0.10, line_width=0, layer="below")
    fig.add_hrect(y0=ft, y1=ft + 2, fillcolor=AMBER, opacity=0.14, line_width=0, layer="below")
    fig.add_trace(go.Bar(x=labels, y=fc.tmax - fc.tmin, base=fc.tmin, width=0.36,
                         marker=dict(color=BAR, cornerradius=10), hoverinfo="skip"))
    fig.add_trace(go.Scatter(x=labels, y=fc.tmax, mode="text", text=[f"☀️ {v:.0f}°" for v in fc.tmax],
                             textposition="top center", textfont=dict(color=MUTED, size=13), hoverinfo="skip"))
    fig.add_trace(go.Scatter(
        x=labels, y=fc.tmin, mode="markers+text", customdata=fc.tmax,
        marker=dict(size=20, color=colors, line=dict(color="white", width=3)),
        text=[f"<b>{v:.1f}°</b>" for v in fc.tmin], textposition="bottom center",
        textfont=dict(size=15, color=colors),
        hovertemplate="🌙 %{y:.1f}°C   ☀️ %{customdata:.1f}°C<extra></extra>"))
    fig.add_hline(y=ft, line=dict(color=RED, width=2),
                  annotation=dict(text=f"<b>❄ {escape(t('dmg_label', c=cname(key), t=ft))}</b>",
                                  font=dict(color=RED, size=13), bgcolor="rgba(255,255,255,.85)"),
                  annotation_position="bottom right")
    fig.update_yaxes(range=[lo, hi], ticksuffix="°")
    return style(fig, 400)


def doy_ticks(lo, hi):
    """Month ticks (1st and 15th) between two days of the year, in the chosen language."""
    vals = []
    for m in range(1, 13):
        for d in (1, 15):
            v = date(2023, m, d).timetuple().tm_yday
            if lo <= v <= hi:
                vals.append(v)
    return vals, [doy_text(v) for v in vals]


def history_chart(doys, check_doy, key):
    """One dot per year. Above the line = frost came when the crop was already sensitive."""
    had = doys[doys > 0]
    pts = list(had.values) + [check_doy]
    lo, hi = min(pts) - 14, max(pts) + 14
    fig = go.Figure()
    fig.add_hrect(y0=check_doy, y1=hi, fillcolor=RED, opacity=0.08, line_width=0, layer="below",
                  annotation=dict(text=f"<b>{t('zone_bad')}</b>", font=dict(color=RED, size=13)),
                  annotation_position="top left")
    fig.add_hrect(y0=lo, y1=check_doy, fillcolor=GREEN, opacity=0.08, line_width=0, layer="below",
                  annotation=dict(text=f"<b>{t('zone_ok')}</b>", font=dict(color=GREEN, size=13)),
                  annotation_position="bottom left")
    fig.add_hline(y=check_doy, line=dict(color=INK, width=1.5, dash="dash"),
                  annotation=dict(text=escape(t("sens_label", c=cname(key), d=doy_text(check_doy))),
                                  font=dict(color=INK, size=13), bgcolor="rgba(255,255,255,.85)"),
                  annotation_position="top right")
    colors = [RED if v > check_doy else GREEN for v in had.values]
    fig.add_trace(go.Scatter(
        x=list(had.index), y=list(had.values), mode="markers",
        marker=dict(size=18, color=colors, line=dict(color="white", width=3)),
        text=[doy_text(v) for v in had.values], hovertemplate="%{x}: %{text}<extra></extra>"))
    none = [y for y, v in doys.items() if v == 0]
    if none:
        fig.add_trace(go.Scatter(
            x=none, y=[lo + 4] * len(none), mode="markers",
            marker=dict(size=14, color="white", line=dict(color=GREEN, width=2)),
            hovertemplate="%{x}: " + t("no_frost_year") + "<extra></extra>"))
    vals, txt = doy_ticks(lo, hi)
    fig.update_yaxes(range=[lo, hi], tickvals=vals, ticktext=txt)
    fig.update_xaxes(dtick=1, showgrid=False)
    return style(fig, 380)


def ranking_chart(ranked):
    names = [cname(k) for k in ranked["key"]]
    colors = [GREEN if i < 3 else "#B9C6BE" for i in range(len(ranked))]
    fig = go.Figure(go.Bar(
        x=ranked["final"], y=names, orientation="h", marker=dict(color=colors, cornerradius=8),
        text=[f"<b>{v:.0f}</b>" for v in ranked["final"]], textposition="outside",
        textfont=dict(size=14), hovertemplate="%{y}: %{x:.0f}/100<extra></extra>"))
    fig.update_xaxes(range=[0, 108], showgrid=False, showticklabels=False)
    fig.update_yaxes(autorange="reversed", showgrid=False)
    return style(fig, 330)


def factors_chart(ranked):
    """A colour table: every crop against every factor. Red cells show the weak points at a glance."""
    names = [cname(k) for k in ranked["key"]]
    cols = ["frost", "heat", "water", "salt"]
    z = ranked[cols].values
    fig = go.Figure(go.Heatmap(
        z=z, x=[t("s_frost"), t("s_heat"), t("s_water"), t("s_salt")], y=names,
        zmin=0, zmax=100, xgap=4, ygap=4, showscale=False,
        colorscale=[[0, RED], [0.5, AMBER], [0.75, "#9CCB6E"], [1, GREEN]],
        text=z.round(0).astype(int), texttemplate="<b>%{text}</b>", textfont=dict(color="white", size=14),
        hovertemplate="%{y} · %{x}: %{z:.0f}/100<extra></extra>"))
    fig.update_xaxes(side="top", showgrid=False)
    fig.update_yaxes(autorange="reversed", showgrid=False)
    return style(fig, 330)


def crop_card(rank, r):
    medal = ["🥇", "🥈", "🥉"][rank]
    n = int(r["income"])
    stars = f'<span style="color:{AMBER}">{"★" * n}</span><span style="color:#D5DCD3">{"★" * (5 - n)}</span>'
    bars = "".join(
        f'<div class="pf-f"><div class="pf-f-top"><span>{t(lbl)}</span><b>{r[col]:.0f}</b></div>'
        f'<div class="pf-track"><div class="pf-fill" style="width:{r[col]:.0f}%;background:{score_color(r[col])}">'
        f'</div></div></div>'
        for lbl, col in [("s_frost", "frost"), ("s_heat", "heat"), ("s_water", "water"), ("s_salt", "salt")])
    return f"""<div class="pf-crop">
      <div class="pf-crop-head"><span class="pf-medal">{medal}</span>
        <span class="pf-crop-name">{escape(cname(r['key']))}</span></div>
      <div class="pf-score"><b>{r['final']:.0f}</b><span>/ 100 · {t('score')}</span></div>
      <div class="pf-facts">
        <div><span>🗓️ {t('plant_after')}</span><b>{doy_text(r['safe_doy'])}</b></div>
        <div><span>💧 {t('irrigation')}</span><b>{r['irrigation']:,.0f} m³/ha</b></div>
        <div><span>💰 {t('income')}</span><b>{stars}</b></div>
      </div>{bars}</div>"""


def tile(label, value, sub=""):
    return (f'<div class="pf-tile"><div class="pf-tile-label">{label}</div>'
            f'<div class="pf-tile-value">{value}</div><div class="pf-tile-sub">{sub}&nbsp;</div></div>')


# ----------------------------------------------------------------------------
# 6. THE PAGE
# ----------------------------------------------------------------------------
st.markdown(CSS, unsafe_allow_html=True)

if "lat" not in st.session_state:
    st.session_state.lat, st.session_state.lon = REGIONS["Fergana"][0], REGIONS["Fergana"][1]


def on_region_change():
    r = REGIONS[st.session_state.region]
    st.session_state.lat, st.session_state.lon = r[0], r[1]


st.sidebar.header(t("step1"))
st.sidebar.selectbox(t("pick_region"), list(REGIONS.keys()), index=list(REGIONS.keys()).index("Fergana"),
                     key="region", on_change=on_region_change)
st.sidebar.header(t("step2"))
crop_key = st.sidebar.selectbox(t("step2"), list(CROPS.keys()), index=list(CROPS.keys()).index("apricot"),
                                format_func=cname, label_visibility="collapsed")
crop = CROPS[crop_key]

lat, lon = round(st.session_state.lat, 3), round(st.session_state.lon, 3)
region = nearest_region(lat, lon)
salt_risk = REGIONS[region][2]

st.markdown(
    f"""<div class="pf-hero"><div class="pf-hero-title">🌱 Plant + Frost</div>
        <div class="pf-hero-sub">{escape(t('subtitle'))}</div>
        <div class="pf-chips"><span class="pf-chip">📍 {region} · {lat:.2f}, {lon:.2f}</span>
        <span class="pf-chip">🌿 {escape(cname(crop_key))}</span></div></div>""",
    unsafe_allow_html=True,
)

left, right = st.columns([1, 1.4], gap="medium")

with left:
    with st.container(key="card_map"):
        if HAS_MAP:
            st.caption("🗺️ " + t("map_hint"))
            m = folium.Map(location=[lat, lon], zoom_start=6, tiles="OpenStreetMap")
            folium.Marker([lat, lon], icon=folium.Icon(color="green", icon="leaf")).add_to(m)
            try:
                out = st_folium(m, height=270, use_container_width=True, returned_objects=["last_clicked"])
            except TypeError:
                out = st_folium(m, height=270, width=420, returned_objects=["last_clicked"])
            click = (out or {}).get("last_clicked")
            if click and (click["lat"], click["lng"]) != st.session_state.get("last_click"):
                st.session_state.last_click = (click["lat"], click["lng"])
                st.session_state.lat, st.session_state.lon = click["lat"], click["lng"]
                st.rerun()
        else:
            st.map(pd.DataFrame({"lat": [lat], "lon": [lon]}), height=270)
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

level, low, day = alert_level(fc, crop)
doys, safe_doy, median_doy, risk = frost_stats(hist, crop["frost_temp"], crop["check"])
check_doy = date(2023, *crop["check"]).timetuple().tm_yday

with right:
    show_banner(level, low, day, crop_key)
    n_years = len(doys)
    st.markdown(
        '<div class="pf-tiles">'
        + tile(t("m1"), f"{low:.1f}°C", f"🌙 {day}")
        + tile(t("m2"), doy_text(median_doy))
        + tile(t("m3"), f"{int(round(risk * n_years))} / {n_years}")
        + "</div>",
        unsafe_allow_html=True,
    )
    if off1 or off2:
        st.caption("⚠️ " + t("offline"))

st.markdown(f'<div class="pf-section">{escape(t("strip_title", c=cname(crop_key)))}</div>',
            unsafe_allow_html=True)
st.markdown(night_strip(fc, crop["frost_temp"]) + legend_html(), unsafe_allow_html=True)
st.write("")

tab1, tab2, tab3, tab4 = st.tabs([t("tab1"), t("tab2"), t("tab3"), t("tab4")])

# ---- Tab 1: what to plant
with tab1:
    ranked, july_max, rain = score_crops(hist, salt_risk)
    st.markdown(f'<div class="pf-section">{t("top3")}</div>', unsafe_allow_html=True)
    cols = st.columns(3)
    for i, (col, (_, r)) in enumerate(zip(cols, ranked.head(3).iterrows())):
        col.markdown(crop_card(i, r), unsafe_allow_html=True)
    st.write("")
    a, b = st.columns(2, gap="medium")
    with a, st.container(key="card_rank"):
        st.markdown(f"**{t('all_crops')}**")
        st.plotly_chart(ranking_chart(ranked), width="stretch", config={"displayModeBar": False})
    with b, st.container(key="card_why"):
        st.markdown(f"**{t('why')}**")
        st.plotly_chart(factors_chart(ranked), width="stretch", config={"displayModeBar": False})
        st.caption(t("why_hint"))

# ---- Tab 2: frost risk
with tab2:
    with st.container(key="card_fc"):
        st.markdown(f"**{t('forecast_title')}**")
        st.plotly_chart(forecast_chart(fc, crop["frost_temp"], crop_key), width="stretch",
                        config={"displayModeBar": False})
        st.caption(t("fc_hint"))
    st.write("")
    with st.container(key="card_hist"):
        st.markdown(f"**{t('hist_title')}**")
        st.plotly_chart(history_chart(doys, check_doy, crop_key), width="stretch",
                        config={"displayModeBar": False})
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
        labels = {f"{fmt_date(d)} {d.year}: {v:.1f}°C": d for d, v in events}
        pick = st.selectbox(t("replay_pick"), list(labels.keys()))
        night = labels[pick]
        window = hist[(hist.date >= night - timedelta(days=2)) & (hist.date <= night + timedelta(days=4))]
        lvl, lo, dy = alert_level(window, crop, force=True)
        st.markdown(f"**{t('replay_warning')}**")
        show_banner(lvl, lo, dy, crop_key)
        st.markdown(night_strip(window, crop["frost_temp"]), unsafe_allow_html=True)
        st.write("")
        with st.container(key="card_replay"):
            st.plotly_chart(forecast_chart(window, crop["frost_temp"], crop_key), width="stretch",
                            config={"displayModeBar": False})
            st.caption(t("replay_note"))

# ---- Tab 4: how it works
with tab4:
    with st.container(key="card_how"):
        st.markdown(t("how"))
        st.caption(f"July daytime max (avg): {july_max:.1f}°C  |  Apr-Sep rain (avg): {rain:.0f} mm")
