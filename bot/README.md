Plant + Frost: Telegram bot

The bot sends farmers the same warnings as the website's Alerts page, in chat. It tells them the 7-day frost, heat, rain and water-shortage risk for their region and crop, suggests the best crops, and messages them once a day only when something is wrong.

It reuses the website's code (core.py for the science, i18n.py for the texts), so the bot and the site cannot disagree. Languages: English, Uzbek, Russian.

Commands
Command	What it does
/start	Choose language, region and crop with buttons. Saves the choice and subscribes you
/now	Frost, heat, rain and water risk for the next 7 days, each with a level and one action tip, plus the coldest night
/plant	Top 3 crops for your region with score and "frost unlikely after" date
/region, /crop, /lang	Change one setting
/stop	Unsubscribe and delete your saved data
/testalert	Send a demo alert right now (use this when presenting)
Daily alert

At 18:00 Asia/Tashkent the bot checks every subscriber. It sends a message only if the frost level is yellow or red, or heat or rain is high or critical. At most one message per person per day. If sending to one person fails (for example they blocked the bot), the others still get theirs.

In late autumn and winter most crops are out of frost season, so no daily messages is normal. Use /testalert to demonstrate.

Set it up (about 10 minutes)
Create the bot. In Telegram open @BotFather, send /newbot, choose a name and a username ending in bot, and copy the token it gives you.
Optional command menu. Send /setcommands to BotFather, pick your bot and paste:
text
start - Set up language, region and crop
now - Risks for the next 7 days
plant - Top 3 crops for your region
region - Change region
crop - Change crop
lang - Change language
stop - Unsubscribe and delete my data
testalert - Send a demo alert now
Install (from the project root, the folder with app.py):
bash
pip install -r requirements.txt
pip install -r bot/requirements.txt

The bot imports the website's core.py, so the root requirements are needed too. 4. Save the token. Copy .env.example to a new file named .env (a file, not a folder) and write one line:

text
BOT_TOKEN=paste_your_token_here

No spaces around = and no quotes. 5. Run it from the project root:

bash
python -m bot.bot
Open your bot in Telegram, send /start, then /testalert.

Try the messages without Telegram: python -m bot.bot --dry-run prints /now and /plant for Fergana and apricot in all three languages.

To stop the bot, click its terminal and press Ctrl+C.

Keep the token secret
Never paste the token into a chat or commit it. .env must be listed in .gitignore. Check with git check-ignore .env (it should print .env).
If the token leaks, send /revoke to BotFather, pick your bot and put the new token in .env.
Files
bot/bot.py: commands, message builders, daily job, --dry-run.
bot/store.py: saves subscribers to data/subscribers.json (not in git).
bot/texts.py: bot-only texts in the three languages and helpers.
bot/requirements.txt: python-telegram-bot[job-queue], python-dotenv.
.env.example: template for .env.
Where it runs

The bot uses long polling: it answers only while python -m bot.bot is open on one computer. It does not run on Streamlit Cloud. Keep that computer awake and online during a demo, and run only one copy per token (two copies cause a "Conflict" error from Telegram).

Data and privacy

The bot saves only your Telegram chat, language, region and crop in data/subscribers.json. /stop deletes it. No phone numbers or emails are collected.

How reliable are the warnings

They are risk estimates, not predictions. They use the same data and rules as the website:

Forecast values are model data for the centre point of your region, not a station at your field.
Crop damage temperatures, thresholds and score weights are rough and unverified. Ask a local agronomist before acting on them.
If the live weather download fails, the bot uses the saved copy and says so in the message.

See the "How reliable are the estimates" section of the main README.

Troubleshooting
What you see	What to do
Conflict: terminated by other getUpdates request	Another copy is running. Close the other terminal and try again
Unauthorized or invalid token	The token in .env is wrong or revoked. Copy it again from BotFather
ModuleNotFoundError	Run both pip install commands from the project root
The bot does not answer	The terminal was closed, the computer is asleep or offline, or you are in the wrong folder
"The internet source did not answer, so saved data is shown"	Expected when offline. The numbers come from cache/
No daily messages	Normal when nothing is wrong or crops are out of season. Use /testalert
Not built yet
A /field command with satellite reports for saved fields.
Alerts for satellite changes.