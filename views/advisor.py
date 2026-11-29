"""Crop advisor: validated inputs, ranked recommendations and transparent details."""
from datetime import date
from html import escape

import streamlit as st

import ui
from crop_art import crop_icon
from core import CROPS, REGIONS, load_region, score_crops
from i18n import fmt_date, lang, t

SOILS = ["unknown", "sandy", "loam", "clay", "salty"]
SEASONS = ["spring", "autumn"]
CATS = ["all", "grain", "veg", "fruit"]


def _period(key, season):
    p = CROPS[key]["period"].get(season)
    if not p:
        return "—"
    (m1, d1), (m2, d2) = p
    return f"{fmt_date(date(2023, m1, d1))} – {fmt_date(date(2023, m2, d2))}"


def _risks(r):
    out = []
    if r["risk"] > 0:
        out.append(t("rc_risk_frost", p=round(r["risk"] * 100)))
    if r["heat"] < 80:
        out.append(t("rc_risk_heat"))
    if r["gap"] > 0:
        out.append(t("rc_risk_water", g=round(r["gap"])))
    return out or [t("rc_risk_none")]


CARD_CSS = """
<style>
.advisor-card { display:flex; flex-direction:column; min-height:100%; }
.ad-top { display:flex; align-items:flex-start; gap:16px; }
.ad-name { flex:1; min-width:0; }
.ad-rank { color:var(--olive); font-size:.72rem; font-weight:700; letter-spacing:.14em; text-transform:uppercase; }
.ad-name .crop-name { margin:5px 0 0; color:var(--ink); font-family:"Plus Jakarta Sans",Inter,sans-serif;
  font-size:1.35rem; font-weight:800; line-height:1.2; overflow-wrap:anywhere; }
.ad-verdict { display:inline-flex; margin-top:10px; padding:5px 10px; border-radius:3px; font-size:.78rem;
  font-weight:700; color:#fff; background:var(--c); }
.ad-score { flex:none; }
.ad-facts { display:flex; flex-wrap:wrap; gap:10px 24px; margin-top:18px; padding-top:14px;
  border-top:1px solid var(--line); color:var(--muted); font-size:.9rem; }
.ad-facts b { color:var(--ink); font-weight:600; }
.ad-art-panel { display:flex; align-items:center; justify-content:center; min-height:132px; margin-top:18px;
  padding:10px 16px; border-radius:4px; background:linear-gradient(135deg,#F2EBDD 0%,#E8EEDC 100%);
  overflow:hidden; }
.ad-art-panel svg { width:112px; height:112px; filter:drop-shadow(0 8px 8px rgba(29,38,32,.10));
  transition:transform .35s ease; }
[class*="st-key-card_rec_"]:hover .ad-art-panel svg { transform:translateY(-4px) scale(1.06); }
.ad-details { margin-top:10px; }
@media(max-width:640px) {
  .ad-top { gap:10px; } .ad-name .crop-name { font-size:1.15rem; }
  .ad-art-panel { min-height:112px; } .ad-art-panel svg { width:96px; height:96px; }
}
@media(prefers-reduced-motion:reduce) { .ad-art-panel svg { transition:none; } }
</style>
"""


def _verdict(score):
    if score >= 85:
        return "fit_great", ui.C["safe"]
    if score >= 70:
        return "fit_good", ui.C["olive"]
    return "fit_ok", ui.C["watch"]


def _card(i, r, season, water):
    """A quieter recommendation card with the crop illustration anchored at the bottom."""
    key = r["key"]
    c = CROPS[key]
    name = c["names"][lang()]
    verdict, color = _verdict(r["final"])
    art = crop_icon(key, 112, name)
    st.markdown(
        f'<div class="advisor-card">'
        f'<div class="ad-top"><div class="ad-name"><div class="ad-rank">RECOMMENDATION {i + 1:02d}</div>'
        f'<div class="crop-name">{escape(name)}</div>'
        f'<span class="ad-verdict" style="--c:{color}">{escape(t(verdict))}</span></div>'
        f'<div class="ad-score">{ui.circle(r["final"], size=72, stroke=7)}</div></div>'
        f'<div class="ad-facts"><span>📅 <b>{_period(key, season)}</b></span>'
        f'<span>💧 <b>{c["water_mm"]} mm</b></span></div>'
        f'<div class="ad-art-panel" role="img" aria-label="{escape(name)} illustration">{art}</div>'
        f'</div>',
        unsafe_allow_html=True,
    )
    with st.expander(t("rc_more")):
        risks = "".join(f"<li>{escape(x)}</li>" for x in _risks(r))
        st.markdown(
            f'<div class="facts">'
            f'<div><span>📅 {t("rc_period")}</span><b>{_period(key, season)}</b></div>'
            f'<div><span>💧 {t("rc_water_req")}</span><b>{c["water_mm"]} mm</b></div>'
            f'<div class="block"><span>🌡️ {t("rc_temp")}</span><b>{t("rc_temp_t", t=c["frost_temp"], h=c["heat_limit"])}</b></div>'
            f'<div class="block"><span>🧪 {t("rc_soil_c")}</span><b>{t("rc_soil_t2", s=c["salt_tol"], r=r.get("region_salt", "—"))}</b></div>'
            f'</div>'
            f'<div style="margin-top:8px"><div class="eyebrow">{t("rc_risks")}</div>'
            f'<ul style="margin:4px 0 0 18px;color:#5F6358;font-size:.95rem;padding:0">{risks}</ul></div>',
            unsafe_allow_html=True,
        )


def render():
    st.markdown(
        f'<h1 style="margin-bottom:4px">{t("rc_title")}</h1>'
        f'<p class="lead" style="margin-top:0">{t("rc_intro")}</p>',
        unsafe_allow_html=True,
    )

    names = list(REGIONS)
    current = st.session_state.get("region", "Fergana")
    with st.form("advisor_form", border=True):
        c1, c2 = st.columns(2)
        region = c1.selectbox(t("rc_region"), names, index=names.index(current), key="rc_region")
        soil = c2.selectbox(
            t("rc_soil"), SOILS, index=0, key="rc_soil",
            format_func=lambda s: t({
                "unknown": "soil_unknown", "sandy": "soil_sandy", "loam": "soil_loam",
                "clay": "soil_clay", "salty": "soil_salty",
            }[s]),
        )
        st.caption(t("rc_soil_t"))
        c3, c4 = st.columns(2)
        water = c3.number_input(t("rc_water"), min_value=0, max_value=3000, value=450, step=10, key="rc_water")
        season = c4.selectbox(
            t("rc_season"), SEASONS, index=None, placeholder=t("season_pick"), key="rc_season",
            format_func=lambda s: t("season_" + s),
        )
        cat = st.selectbox(
            t("rc_cat"), CATS, index=0, key="rc_cat",
            format_func=lambda s: t({
                "all": "cat_all", "grain": "cat_grain", "veg": "cat_veg", "fruit": "cat_fruit",
            }[s]),
        )
        submitted = st.form_submit_button(t("rc_submit"), type="primary")

    if submitted:
        errors = []
        if season is None:
            errors.append(t("rc_err_season"))
        if not (0 <= water <= 3000):
            errors.append(t("rc_err_water"))
        if errors:
            for error in errors:
                st.error(error)
            st.session_state.pop("advice", None)
        else:
            st.session_state["advice"] = dict(
                region=region, soil=soil, water=water, season=season, cat=cat,
            )
            st.session_state["region"] = region

    advice = st.session_state.get("advice")
    if not advice:
        return

    loaded = load_region(advice["region"])
    if loaded is None:
        st.error(t("api_error"))
        ui.footer()
        return
    fc, hist, offline = loaded
    salt = REGIONS[advice["region"]][2]
    if advice["soil"] == "salty":
        salt = min(2, salt + 1)
    cats = None if advice["cat"] == "all" else {advice["cat"]}
    ranked, july_max, rain = score_crops(
        hist, salt, extra_water=advice["water"], cats=cats, season=advice["season"],
    )

    st.markdown(CARD_CSS, unsafe_allow_html=True)
    st.markdown(
        f'<div class="section" style="padding-bottom:0"><h2 style="margin:0">{t("rc_best")}'
        f'<span class="demo">{t("demo_badge")}</span></h2>'
        f'<p class="note" style="margin-top:6px">{t("rc_demo")}</p></div>',
        unsafe_allow_html=True,
    )
    if offline:
        st.caption("⚠️ " + t("offline"))
    if ranked.empty:
        st.info(t("rc_none"))
        ui.footer()
        return

    for row_start in range(0, min(len(ranked), 6), 2):
        cols = st.columns(2, gap="medium")
        for j, col in enumerate(cols):
            idx = row_start + j
            if idx >= min(len(ranked), 6):
                break
            row = ranked.iloc[idx].to_dict()
            row["region_salt"] = {0: t("r_low"), 1: t("r_mod"), 2: t("r_high")}[salt]
            with col.container(border=True, key=f"card_rec_{row['key']}"):
                _card(idx, row, advice["season"], advice["water"])
    ui.footer()
