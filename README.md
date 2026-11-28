# plant-frost
Internal hackathon at Al beruni international boarding school

## Run it

```bash
pip install -r requirements.txt
streamlit run app.py
```

The app needs internet to download weather data from Open-Meteo. If that fails, it uses the copy saved in `cache/`.

## Structure

- `app.py`: entry point. Language switch and page navigation.
- `views/`: one file per page: home, explore, advisor, alerts, method.
- `core.py`: regions, crop table, weather download, frost, score and warning rules.
- `i18n.py`: all text in Uzbek (default), English and Russian.
- `ui.py`: colours, fonts, animations, cards and charts.
- `assets/`: photos for the home page. See `assets/README.md`.

## Before publishing

- Add the photos listed in `assets/README.md`.
- Fill in the contact details in `CONTACT` (in `core.py`). They stay hidden until then.
- The crop table, warning thresholds and the soil salinity labels are rough. Check them with local agronomists.
