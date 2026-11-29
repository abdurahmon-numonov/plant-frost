"""Bot texts and small formatting helpers.

We read i18n.TXT directly. i18n.t() calls i18n.lang(), which reads st.session_state,
and Streamlit's session state does not exist inside a Telegram bot.

Tuple order is always: 0 English, 1 O'zbekcha, 2 Русский.
"""
import core
import i18n

# New strings that are not on the website. Old strings stay in i18n.py.
BOT_TXT = {
    "intro": (
        "Hello! I send early warnings about frost, heat, heavy rain and water shortage "
        "for your region, and suggest what to plant.",
        "Assalomu alaykum! Hududingiz uchun sovuq, issiqlik, kuchli yomg'ir va suv "
        "tanqisligi haqida erta ogohlantirishlar yuboraman va nima ekishni maslahat beraman.",
        "Здравствуйте! Я присылаю ранние предупреждения о заморозках, жаре, сильном "
        "дожде и нехватке воды для вашего региона и подсказываю, что посадить.",
    ),
    "ask_lang": ("Choose a language:", "Tilni tanlang:", "Выберите язык:"),
    "ask_region": ("Choose your region:", "Viloyatingizni tanlang:", "Выберите область:"),
    "ask_crop": ("Choose the crop to protect:", "Himoya qilinadigan ekni tanlang:",
                 "Выберите культуру для защиты:"),
    "saved": ("Saved. Region: {region} · Crop: {crop} · Language: {language}.",
              "Saqlash tugallandi. Hudud: {region} · Ekin: {crop} · Til: {language}.",
              "Сохранено. Регион: {region} · Культура: {crop} · Язык: {language}."),
    "commands": (
        "Commands: /now (risks for 7 days), /plant (what to plant), "
        "/region, /crop, /lang (change settings), /stop (unsubscribe), /testalert (demo alert).",
        "Buyruqlar: /now (7 kunlik xavflar), /plant (nima ekish kerak), "
        "/region, /crop, /lang (sozlamalarni o'zgartirish), /stop (obunani bekor qilish), "
        "/testalert (sinov xabari).",
        "Команды: /now (риски на 7 дней), /plant (что посадить), "
        "/region, /crop, /lang (изменить настройки), /stop (отписаться), /testalert (тестовое сообщение).",
    ),
    "need_start": ("Please send /start first to choose your region and crop.",
                   "Avval /start yuborib, hudud va ekni tanlang.",
                   "Сначала отправьте /start и выберите регион и культуру."),
    "stopped": ("Unsubscribed and your data was deleted. Send /start to come back.",
                "Obuna bekor qilindi, ma'lumotlaringiz o'chirildi. Qaytish uchun /start yuboring.",
                "Подписка отменена, ваши данные удалены. Чтобы вернуться, отправьте /start."),
    "now_title": ("🌱 Next 7 days · {region} · {crop}",
                  "🌱 Keyingi 7 kun · {region} · {crop}",
                  "🌱 Ближайшие 7 дней · {region} · {crop}"),
    "plant_title": ("🌾 Top 3 crops for {region}",
                    "🌾 {region} uchun eng yaxshi 3 ekin",
                    "🌾 Три лучшие культуры для региона {region}"),
    "alert_title": ("⚠️ Warning for {region} · {crop}",
                    "⚠️ Ogohlantirish: {region} · {crop}",
                    "⚠️ Предупреждение: {region} · {crop}"),
    "test_prefix": ("🧪 TEST ALERT (demo)", "🧪 SINOV OGOHLANTIRISH (demo)",
                    "🧪 ТЕСТОВОЕ ПРЕДУПРЕЖДЕНИЕ (демо)"),
    "no_warning": ("No frost, heat or heavy-rain warning right now. Your field is calm for now.",
                   "Hozir sovuq, issiqlik yoki kuchli yomg'ir ogohlantirishi yo'q.",
                   "Сейчас нет предупреждений по заморозкам, жаре или сильному дождю."),
    "note": ("Rough forecast rules, not an official government warning.",
             "Taxminiy prognoz qoidalari, rasmiy davlat ogohlantirishi emas.",
             "Приблизительные правила по прогнозу, не официальное предупреждение властей."),
    "no_crops": ("Not enough weather history to rank crops for this region.",
                 "Bu hudud uchun ekinlarni tartiblashga yetarli ob-havo tarixi yo'q.",
                 "Недостаточно истории погоды, чтобы оценить культуры для этого региона."),
}


def text(key, lang, **kw):
    """Get a translation by key. Add {placeholders} as keyword arguments."""
    value = i18n.TXT[key][lang] if key in i18n.TXT else BOT_TXT[key][lang]
    return value.format(**kw) if kw else value


def region_name(key, lang):
    """Region name in the chosen language. The logic key stays English."""
    if lang == 0:
        return key
    return core.REGION_NAMES.get(key, (key, key))[lang - 1]


def crop_name(key, lang):
    """Crop name in the chosen language (core.CROPS stores all three names)."""
    return core.CROPS.get(key, {}).get("names", (key, key, key))[lang]


def fmt_date(day, lang):
    """Short date like '02 Apr' / '02 apr' / '02 апрель'."""
    if day is None:
        return ""
    return f"{day.day:02d} {i18n.MONTHS[lang][day.month - 1]}"


def value_text(th):
    """Turn one threat value into '−2.5°C' or '18 mm', as on the Alerts page."""
    if th["unit"] == "mm":
        return f"{max(0.0, th['value']):.0f} mm"
    return f"{th['value']:.1f}°C"
