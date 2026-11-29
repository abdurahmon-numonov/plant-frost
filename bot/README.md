# Plant + Frost Telegram bot

A small Telegram bot that sends the **same warnings as the website's Alerts page** (frost, heat, heavy rain, water shortage) and recommends what to plant. It uses `core.py` and `i18n.py` as they are; nothing in the website code was changed.

## 1. Create the bot with BotFather (one time)

1. In Telegram, open **@BotFather**.
2. Send `/newbot`.
3. Type a display name, for example `Plant Frost Warnings`.
4. Type a unique username ending in `bot`, for example `plant_frost_demo_bot`.
5. BotFather replies with a token like `123456:ABC...`. **Copy it — nobody else should see it.**
6. Optional: send `/setcommands` to BotFather, choose your bot, and paste:

   ```text
   start - Set up language, region and crop
   now - Risks for the next 7 days
   plant - Top 3 crops for your region
   region - Change region
   crop - Change crop
   lang - Change language
   stop - Unsubscribe and delete my data
   testalert - Send a demo alert now
   ```

## 2. Install and run

Use Python 3.11 (or newer) from the project folder:

```bash
pip install -r bot/requirements.txt
copy .env.example .env
```

Open `.env` and replace `replace-with-your-telegram-bot-token` with the token from BotFather. Never commit `.env` or paste the token into a chat or screenshot.

Start long polling (no web server or public IP needed):

```bash
python -m bot.bot
```

Now open your bot in Telegram and send `/start`.

## 3. Commands

| Command | What it does |
| --- | --- |
| `/start` | Buttons for language → region → crop, then saves the choice |
| `/now` | Four risks for the next 7 days, one action tip each, plus the coldest night |
| `/plant` | Top 3 crops for the saved region with a score and "frost unlikely after" date |
| `/region`, `/crop`, `/lang` | Change one setting with buttons |
| `/stop` | Unsubscribe and delete your saved data |
| `/testalert` | Send yourself the alert message immediately, for a demo |

At **18:00 Asia/Tashkent** the bot checks every subscriber. It sends a message only when frost is yellow/red or heat/rain is high/critical, and at most one message per person per day. `/testalert` also counts for that day. Each send is wrapped in `try/except`, so one blocked user cannot stop the others.

## 4. Check without Telegram

```bash
python -c "import core, bot.bot"
python -m bot.bot --dry-run
```

The dry run prints `/now` and `/plant` for **Fergana + apricot** in English, Uzbek and Russian. It never contacts Telegram and does not need `.env`. If the internet is unavailable, `core.load_region` uses the saved `cache/` files and the messages say so politely; if no data exists at all, the bot shows a friendly error instead of crashing.

## 5. Files

| File | Purpose |
| --- | --- |
| `bot/bot.py` | Commands, message builders, daily job, `--dry-run` |
| `bot/store.py` | Reads/writes `data/subscribers.json` (gitignored, no database) |
| `bot/texts.py` | Bot-only EN/UZ/RU strings and formatting helpers |
| `bot/requirements.txt` | `python-telegram-bot[job-queue]`, `python-dotenv` |
| `.env.example` | Token template — copy to `.env`, which stays private |

Subscriber record example (inside `data/subscribers.json`):

```json
{"123456789": {"lang": 1, "region": "Fergana", "crop": "apricot", "last_sent": "2026-11-29"}}
```

The forecasts and thresholds are rough teaching rules, not official government warnings. The bot says this in every warning message.
