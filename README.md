Plant + Frost: website

A Streamlit website that tells farmers in Uzbekistan what to plant in their region and whether frost, heat, heavy rain or water shortage is coming in the next 7 days. It also shows how healthy a field looks from space (Sentinel-2).

Made at an internal hackathon at Al Beruni International Boarding School. Languages: English (default), Uzbek, Russian.

The Telegram version of the warnings is documented separately in bot/README.md.

Run it
bash
pip install -r requirements.txt
streamlit run app.py

Python 3.10 or newer. The app needs internet to download weather data from Open-Meteo. If that fails it uses the saved copy in cache/ and shows a "saved data" notice.

Pages
Page	File	What it shows
Home	views/home.py	Introduction and photos
Explore	views/explore.py	Clickable region map, crops and water for each region
Advisor	views/advisor.py	Top crops for a region, soil, extra water and season
Alerts	views/alerts.py	7-day frost, heat, rain and water-shortage risk, day-by-day timeline, button to the Telegram bot
Method	views/method.py	Sources, method and limits, in plain words
Satellite	views/satellite.py	NDVI, NDRE and SAVI for saved fields from Sentinel-2
Where the data comes from
Source	Used for	How it updates
Open-Meteo forecast API	7-day temperature, rain, evapotranspiration at each region's centre point	Live, cached for 1 hour
Open-Meteo archive API	Daily history 2015-01-01 to 2025-12-31 (frost dates, July heat, April to September rain)	Fixed period, saved in cache/
Sentinel-2 L2A (public AWS bucket sentinel-cogs)	Satellite page. No key needed	On demand, cached for 6 hours
OpenStreetMap Nominatim	Place search on the Satellite page	Live
Natural Earth 1:10m admin-1	Region outlines (assets/uz_regions.geojson)	Static
Typed by the team	Crop table, soil-salt labels per region, income levels	Manual edits in core.py

Not connected: NASA POWER, NASA SMAP soil moisture, ERA5-Land, FAO datasets, SoilGrids and official Uzbek agro-meteorological data.

How the numbers are calculated

All the rules are in core.py. Nothing is trained; every number can be explained in one sentence.

Frost risk. For each year 2015 to 2025, find the last night from January to June with a minimum temperature at or below the crop's damage temperature. Risk = share of years in which that night came after the crop's sensitive date. The safe date is the date by which 9 years in 10 had their last damaging frost.
Crop score (0 to 100). Frost safety 35% + heat 20% + water 25% + soil salt 20%. Final rank = 0.8 x score + 0.2 x (income level x 20).
7-day threats. Frost is red if the coldest forecast night is at or below the damage temperature and yellow if within 2 C above it. Heat is moderate from 34, high from 37 and critical from 40 C. Rain is moderate from 15, high from 30 and critical from 50 mm in one day. Water shortage is 7-day evapotranspiration minus rain: moderate from 20, high from 35, critical from 50 mm.
Satellite. NDVI = (B08 - B04) / (B08 + B04); NDRE uses band B05; SAVI uses L = 0.5. Clouds and shadows are removed with the scene classification. An observation with under 50% usable field pixels counts as missing.
How reliable are the estimates

These are risk estimates, not predictions.

The weather values are model data for one point per region (its centre), not readings from a station at your field.
The crop table, the thresholds and the score weights are rough teaching numbers and are not verified. Check them with a local agronomist before relying on them.
11 years of history is a small sample: one year changes a risk by about 9 percentage points.
Soil salt is one rough label per region, not a soil test. Income levels are guesses.
Satellite indicators are patterns in numbers, not diagnoses. Clouds can hide the field.
Keep the data fresh
Forecast: updates itself when the site is opened (needs internet).
Saved copies in cache/: run python check_demo.py with internet, then commit and push cache/. Do it right before a demo.
History period is set by HIST_START and HIST_END in core.py and check_demo.py. If you change it, also update the texts that say "2015-2025" in i18n.py.
The free Open-Meteo API has a daily limit. If check_demo.py reports "rate limited", wait and try again later. It waits at most 60 seconds per retry.
Edit the crop table

Open core.py, find CROPS, copy one line and change the numbers. Fields:

Field	Meaning
names	English, Uzbek, Russian
frost_temp	Night temperature (C) that damages the crop
check, sensitive	Date the crop becomes frost-sensitive, and the sensitive months
heat_limit	July daytime temperature (C) above which the crop suffers
water_mm	Water need per season (mm). 1 mm = 10 m3 per hectare
salt_tol	0 sensitive, 1 medium, 2 tolerant
income	1 low to 5 high (rough guess)
cat, sow, period	Category, planting seasons and windows
Project structure
app.py: entry point. Language switch and page navigation.
views/: one file per page.
core.py: regions, crop table, weather download, frost, scoring and warning rules.
i18n.py, i18n_sat.py: all text in English, Uzbek and Russian.
ui.py, DESIGN.md, crop_art.py, icons.py, regionmap.py, make_region_map.py: look and feel, region map, crop pictures.
satellite/: Sentinel-2 access, index maths, saved fields (sentinel.py, indices.py, observations.py, analysis.py, fields.py, service.py, mapview.py).
bot/: Telegram bot (see bot/README.md).
assets/: photos and region outlines. See assets/README.md.
cache/: saved weather copies for the 13 regions.
check_demo.py: refreshes cache/ and checks frost nights.
data/: saved fields and bot subscribers. Not in git.
Deploy

The site runs on Streamlit Community Cloud and rebuilds by itself when the watched branch (normally main) is pushed or a pull request is merged. It uses app.py and the root requirements.txt. If a deploy breaks the site, use Revert on the merged pull request in GitHub. Files written at run time (for example data/fields.json) may be lost when the app restarts.

Before publishing
Add the photos listed in assets/README.md (some are still missing) and note photo credits.
Set the Telegram bot username in CONTACT (in core.py). Contact details stay hidden while empty.
Verify the crop table, thresholds and salt labels with a local expert.
Known limitations
Saved satellite fields have no owner: every user sees every field.
The satellite page uses one Sentinel-2 tile per field (the tile at the field's centre).
Soil moisture and elevation layers are not connected.
The "Replay a real frost" texts are in i18n.py, but no page uses them yet.