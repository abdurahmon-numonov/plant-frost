"""Telegram bot for Plant + Frost warnings.

Run the bot:          python -m bot.bot
Check the messages:   python -m bot.bot --dry-run

Telegram is imported only when the bot actually runs, so --dry-run (and the import
check) works even before `pip install -r bot/requirements.txt`.
"""
import argparse
import os
from datetime import datetime, time
from pathlib import Path
from zoneinfo import ZoneInfo

import core
import i18n

from bot import store
from bot.texts import crop_name, fmt_date, region_name, text, value_text

# Choices made so far while a user is walking through /start.
PENDING = {}

LEVEL_KEY = {"low": "r_low", "moderate": "r_mod", "high": "r_high", "critical": "r_crit"}
ICON = {"frost": "❄️", "heat": "🌡️", "rain": "🌧️", "water": "💧"}
BAD_FROST = ("yellow", "red")          # frost level from core.alert_level()
BAD_LEVEL = ("high", "critical")       # heat/rain level from core.threats()
TASHKENT = ZoneInfo("Asia/Tashkent")


# ------------------------------------------------------------------ small helpers
def _buttons(rows):
    """Turn [ [(label, callback_data), ...], ... ] into a Telegram keyboard."""
    from telegram import InlineKeyboardButton, InlineKeyboardMarkup

    keyboard = [[InlineKeyboardButton(label, callback_data=data) for label, data in row] for row in rows]
    return InlineKeyboardMarkup(keyboard)


def _rows(items, size=2):
    """Two buttons per row, so the 13 regions stay readable on a phone."""
    return [items[i:i + size] for i in range(0, len(items), size)]


def language_rows():
    return [[(name, f"lang:{i}") for i, name in enumerate(i18n.LANGS)]]


def region_rows(lang):
    return _rows([(region_name(key, lang), f"region:{key}") for key in core.REGIONS])


def crop_rows(lang):
    return _rows([(crop_name(key, lang), f"crop:{key}") for key in core.CROPS])


def _subscriber(update):
    uid = str(update.effective_user.id)
    return uid, store.load().get(uid)


def _saved_message(sub):
    lang = sub["lang"]
    return (text("saved", lang, region=region_name(sub["region"], lang),
                 crop=crop_name(sub["crop"], lang), language=list(i18n.LANGS)[lang])
            + "\n\n" + text("commands", lang))


def _today():
    """Date used for the 'one warning per day' rule, in Tashkent time."""
    return datetime.now(TASHKENT).date().isoformat()


def _mark_sent(uid):
    subs = store.load()
    if uid in subs:
        subs[uid]["last_sent"] = _today()
        store.save(subs)


# ------------------------------------------------------------------ message builders
def _threat_line(th, lang):
    """One threat: title, value, level and the same action tip as the Alerts page."""
    level = text("al_not_season", lang) if th["off"] else text(LEVEL_KEY[th["level"]], lang)
    day = fmt_date(th["day"], lang)
    when = f" ({day})" if day else ""
    head = f"{ICON[th['key']]} {text('th_' + th['key'], lang)} — {value_text(th)}{when} · {level}"
    return f"{head}\n{text('al_do', lang)}: {text('tk_' + th['key'], lang)}"


def build_now(sub, fc, offline=False):
    """The /now message: four risks, one tip each, and the coldest night."""
    lang = sub["lang"]
    region, crop_key = sub["region"], sub["crop"]
    crop = core.CROPS.get(crop_key)
    if crop is None:
        return text("need_start", lang)

    _, low, cold_day = core.alert_level(fc, crop)
    lines = [
        text("now_title", lang, region=region_name(region, lang), crop=crop_name(crop_key, lang)),
        f"{i18n.TXT['m1'][lang]}: {low:.1f}°C ({fmt_date(cold_day, lang)})",
    ]
    lines.extend(_threat_line(th, lang) for th in core.threats(fc, crop))
    lines.append(text("note", lang))
    if offline:
        lines.append(i18n.TXT["offline"][lang])  # saved data was used, say so politely
    return "\n\n".join(lines)


def build_plant(sub, hist, offline=False):
    """The /plant message: top three crops with score and safe planting date."""
    lang = sub["lang"]
    region = sub["region"]
    df, _, _ = core.score_crops(hist, core.REGIONS[region][2])
    lines = [text("plant_title", lang, region=region_name(region, lang))]
    if df.empty:
        lines.append(text("no_crops", lang))
    else:
        for number, (_, row) in enumerate(df.head(3).iterrows(), 1):
            day = fmt_date(core.doy_to_date(row["safe_doy"]), lang)
            lines.append(
                f"{number}. {crop_name(row['key'], lang)} — {text('score', lang)}: {row['final']:.0f}\n"
                f"   {text('plant_after', lang)}: {day}"
            )
    lines.append(text("note", lang))
    if offline:
        lines.append(i18n.TXT["offline"][lang])
    return "\n\n".join(lines)


def _is_warning(th, frost_level):
    """Only frost yellow/red and heat/rain high/critical trigger an alert."""
    if th["off"]:
        return False
    if th["key"] == "frost":
        return frost_level in BAD_FROST
    return th["key"] in ("heat", "rain") and th["level"] in BAD_LEVEL


def build_alert(sub, fc, only_triggered=True, test=False):
    """Alert text for the daily job or for /testalert."""
    lang = sub["lang"]
    crop = core.CROPS.get(sub["crop"])
    if crop is None:
        return text("need_start", lang)

    frost_level, low, cold_day = core.alert_level(fc, crop)
    ths = core.threats(fc, crop)
    if only_triggered:
        ths = [th for th in ths if _is_warning(th, frost_level)]
        if not ths:
            return text("no_warning", lang)

    lines = [text("alert_title", lang, region=region_name(sub["region"], lang),
                  crop=crop_name(sub["crop"], lang))]
    if test:
        lines.append(text("test_prefix", lang))
    lines.append(f"{i18n.TXT['m1'][lang]}: {low:.1f}°C ({fmt_date(cold_day, lang)})")
    lines.extend(_threat_line(th, lang) for th in ths)
    lines.append(text("note", lang))
    return "\n\n".join(lines)


# ------------------------------------------------------------------ commands
async def start(update, context):
    """Step 1 of the setup: ask for the language."""
    PENDING[str(update.effective_user.id)] = {}
    await update.message.reply_text(
        text("intro", 0) + "\n\n" + text("ask_lang", 0),
        reply_markup=_buttons(language_rows()),
    )


async def callback(update, context):
    """Handle language/region/crop button presses (setup and settings)."""
    query = update.callback_query
    await query.answer()
    uid = str(query.from_user.id)
    if ":" not in query.data:  # ignore old or unknown buttons safely
        return
    action, value = query.data.split(":", 1)
    chosen = int(value) if action == "lang" else value

    if uid in PENDING:  # still walking through /start
        PENDING[uid][action] = chosen
        if action == "lang":
            lang = chosen
            await query.edit_message_text(text("ask_region", lang),
                                          reply_markup=_buttons(region_rows(lang)))
        elif action == "region":
            await query.edit_message_text(text("ask_crop", PENDING[uid]["lang"]),
                                          reply_markup=_buttons(crop_rows(PENDING[uid]["lang"])))
        else:
            sub = {"lang": PENDING[uid]["lang"], "region": PENDING[uid]["region"], "crop": chosen}
            subs = store.load()
            subs[uid] = sub
            store.save(subs)
            PENDING.pop(uid, None)
            await query.edit_message_text(_saved_message(sub))
        return

    subs = store.load()
    sub = subs.get(uid)
    if not sub:
        await query.edit_message_text(text("need_start", 0))
        return
    sub[action] = chosen
    store.save(subs)
    await query.edit_message_text(_saved_message(sub))


async def now_command(update, context):
    """Current seven-day risks for the saved region and crop."""
    _, sub = _subscriber(update)
    if not sub:
        await update.message.reply_text(text("need_start", 0))
        return
    loaded = core.load_region(sub["region"])
    if loaded is None:
        await update.message.reply_text(text("api_error", sub["lang"]))
        return
    fc, _, offline = loaded
    await update.message.reply_text(build_now(sub, fc, offline))


async def plant_command(update, context):
    """Top three crops for the saved region."""
    _, sub = _subscriber(update)
    if not sub:
        await update.message.reply_text(text("need_start", 0))
        return
    loaded = core.load_region(sub["region"])
    if loaded is None:
        await update.message.reply_text(text("api_error", sub["lang"]))
        return
    _, hist, offline = loaded
    await update.message.reply_text(build_plant(sub, hist, offline))


async def region_command(update, context):
    """Change only the region."""
    uid, sub = _subscriber(update)
    PENDING.pop(uid, None)
    lang = sub["lang"] if sub else 0
    await update.message.reply_text(text("ask_region", lang), reply_markup=_buttons(region_rows(lang)))


async def crop_command(update, context):
    """Change only the crop."""
    uid, sub = _subscriber(update)
    PENDING.pop(uid, None)
    lang = sub["lang"] if sub else 0
    await update.message.reply_text(text("ask_crop", lang), reply_markup=_buttons(crop_rows(lang)))


async def lang_command(update, context):
    """Change only the language."""
    uid, sub = _subscriber(update)
    PENDING.pop(uid, None)
    await update.message.reply_text(text("ask_lang", 0), reply_markup=_buttons(language_rows()))


async def stop_command(update, context):
    """Unsubscribe and delete this user's data."""
    uid, sub = _subscriber(update)
    lang = sub["lang"] if sub else 0
    subs = store.load()
    subs.pop(uid, None)
    store.save(subs)
    PENDING.pop(uid, None)
    await update.message.reply_text(text("stopped", lang))


async def testalert_command(update, context):
    """Send this user an alert now, even if no threshold is reached."""
    uid, sub = _subscriber(update)
    if not sub:
        await update.message.reply_text(text("need_start", 0))
        return
    loaded = core.load_region(sub["region"])
    if loaded is None:
        await update.message.reply_text(text("api_error", sub["lang"]))
        return
    fc, _, _ = loaded
    await update.message.reply_text(build_alert(sub, fc, only_triggered=False, test=True))
    _mark_sent(uid)  # a test also counts, so the daily job does not repeat it today


# ------------------------------------------------------------------ daily job
async def daily_alerts(context):
    """18:00 Tashkent: one message per subscriber per day, only for real warnings."""
    today = _today()
    subs = store.load()
    forecasts = {}  # load each region once per run
    changed = False

    for uid, sub in subs.items():
        if sub.get("last_sent") == today:
            continue
        try:
            region = sub["region"]
            if region not in forecasts:
                forecasts[region] = core.load_region(region)
            loaded = forecasts[region]
            if loaded is None:  # offline with no saved copy: skip quietly
                continue
            fc = loaded[0]
            frost_level, _, _ = core.alert_level(fc, core.CROPS[sub["crop"]])
            if not any(_is_warning(th, frost_level) for th in core.threats(fc, core.CROPS[sub["crop"]])):
                continue
            await context.bot.send_message(chat_id=int(uid), text=build_alert(sub, fc))
        except Exception as exc:
            # One blocked or deleted chat must not stop the other subscribers.
            print(f"Skipped subscriber {uid}: {type(exc).__name__}: {exc}")
            continue
        sub["last_sent"] = today
        changed = True

    if changed:
        store.save(subs)


# ------------------------------------------------------------------ entry point
def dry_run():
    """Print /now and /plant for Fergana + apricot in all three languages."""
    loaded = core.load_region("Fergana")
    if loaded is None:
        print("Could not load Fergana weather (no internet and no saved cache).")
        return
    fc, hist, offline = loaded
    sub = {"lang": 0, "region": "Fergana", "crop": "apricot"}
    for lang in (0, 1, 2):
        sub["lang"] = lang
        name = list(i18n.LANGS)[lang]
        print(f"\n===== /now · Fergana + apricot · {name} =====")
        print(build_now(sub, fc, offline))
        print(f"\n===== /plant · Fergana + apricot · {name} =====")
        print(build_plant(sub, hist, offline))


def _token():
    """Read BOT_TOKEN from .env. The token is never printed or logged."""
    try:
        from dotenv import load_dotenv
        load_dotenv()
    except ImportError:
        # Small fallback if python-dotenv is not installed yet.
        env_file = Path(__file__).resolve().parent.parent / ".env"
        try:
            for line in env_file.read_text(encoding="utf-8").splitlines():
                if "=" in line and not line.strip().startswith("#"):
                    key, value = line.split("=", 1)
                    os.environ.setdefault(key.strip(), value.strip())
        except OSError:
            pass
    return os.getenv("BOT_TOKEN", "").strip()


def main():
    args = argparse.ArgumentParser(description="Plant + Frost Telegram bot")
    args.add_argument("--dry-run", action="store_true", help="print messages without Telegram")
    options = args.parse_args()
    if options.dry_run:
        dry_run()
        return

    try:
        from telegram.ext import Application, CallbackQueryHandler, CommandHandler
    except ImportError:
        print("Telegram package missing. Run: pip install -r bot/requirements.txt")
        raise SystemExit(1)

    token = _token()
    if not token:
        print("BOT_TOKEN is missing. Copy .env.example to .env and paste your BotFather token there.")
        raise SystemExit(1)

    app = Application.builder().token(token).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("now", now_command))
    app.add_handler(CommandHandler("plant", plant_command))
    app.add_handler(CommandHandler("region", region_command))
    app.add_handler(CommandHandler("crop", crop_command))
    app.add_handler(CommandHandler("lang", lang_command))
    app.add_handler(CommandHandler("stop", stop_command))
    app.add_handler(CommandHandler("testalert", testalert_command))
    app.add_handler(CallbackQueryHandler(callback))

    app.job_queue.run_daily(daily_alerts, time=time(hour=18, minute=0, tzinfo=TASHKENT))
    app.run_polling()  # long polling: no public web server needed


if __name__ == "__main__":
    main()
