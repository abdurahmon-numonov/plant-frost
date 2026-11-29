"""Crop advisor: a validated form, then ranked recommendations with reasons and risks."""
from datetime import date

from html import escape

import streamlit as st

import ui
from crop_art import crop_icon
from core import CROPS, REGIONS, load_region, score_crops
from crop_data import CROP_EVIDENCE, SOURCE_CATALOG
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
.ad-top { display: flex; align-items: center; gap: 16px; }
.ad-art { flex: none; perspective: 400px; }
.ad-art svg { transition: transform .5s cubic-bezier(.2,.7,.2,1); }
[class*="st-key-card_rec_"]:hover .ad-art svg { transform: rotateY(18deg) translateY(-4px) scale(1.06); }
.ad-name { flex: 1; min-width: 0; }
.ad-verdict { display: inline-block; margin-top: 8px; padding: 4px 8px; border-radius: 4px; font-size: .85rem;
  font-weight: 700; color: #FFFFFF; background: var(--c); }
.ad-chips { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 16px; }
.ad-chip { display: inline-flex; align-items: center; gap: 4px; padding: 4px 8px; border-radius: 4px; font-size: .85rem;
  font-weight: 600; border: 1px solid; cursor: default; }
.ad-chip.ok { color: #2F4A22; background: #EAF0E2; border-color: #C5D6B2; }
.ad-chip.bad { color: #5C420C; background: #FBF0D9; border-color: #E9D09A; }
.ad-facts { display: flex; flex-wrap: wrap; gap: 8px 24px; margin-top: 16px; font-size: .95rem; color: var(--muted); }
.ad-facts b { color: var(--ink); }
.ad-name .crop-name { word-break: normal; overflow-wrap: normal; hyphens: auto; }
@media (max-width: 640px) { .ad-top { gap: 8px; } .ad-art svg { width: 72px; height: 72px; }
  .ad-top > div:last-child svg { width: 56px; height: 56px; } .ad-name .crop-name { font-size: 1.15rem; } }
@media (prefers-reduced-motion: reduce) { .ad-art svg { transition: none; } }
</style>
"""

# Short label, is it fine, and the full sentence shown on hover.
def _checks(r):
    return [("s_frost", r["risk"] <= 0.3, "w_frost_ok" if r["risk"] <= 0.3 else "w_frost_bad"),
            ("s_water", r["water"] >= 80, "w_water_ok" if r["water"] >= 80 else "w_water_bad"),
            ("s_heat", r["heat"] >= 80, "w_heat_ok" if r["heat"] >= 80 else "w_heat_bad")]


def _verdict(score):
    if score >= 85:
        return "fit_great", ui.C["safe"]
    if score >= 70:
        return "fit_good", ui.C["olive"]
    return "fit_ok", ui.C["watch"]


def _card(i, r, season, water):
    """Short card: picture, name, one-word verdict, four checks and two facts. Details sit in an expander."""
    key = r["key"]
    c = CROPS[key]
    name = c["names"][lang()]
    verdict, color = _verdict(r["final"])
    chips = "".join(f'<span class="ad-chip {"ok" if ok else "bad"}" title="{escape(t(long))}">'
                    f'{"✓" if ok else "!"} {escape(t(label))}</span>' for label, ok, long in _checks(r))
    st.markdown(
        f'<div class="ad-top"><div class="ad-art">{crop_icon(key, 104, name)}</div>'
        f'<div class="ad-name"><div class="eyebrow">#{i + 1}</div><div class="crop-name">{escape(name)}</div>'
        f'<span class="ad-verdict" style="--c:{color}">{escape(t(verdict))}</span></div>'
        f'<div>{ui.circle(r["final"], size=72, stroke=7)}</div></div>'
        f'<div class="ad-chips">{chips}</div>'
        f'<div class="ad-facts"><span>📅 <b>Indicative window: {_period(key, season)}</b></span>'
        f'<span>💧 <b>Provisional estimate: ~{c["water_mm"]} mm</b></span></div>',
        unsafe_allow_html=True)
    with st.expander(t("rc_more")):
        risks = "".join(f"<li>{x}</li>" for x in _risks(r))
        st.markdown(
            f'<div class="facts">'
            f'<div><span>📅 Indicative planting window</span><b>{_period(key, season)}</b></div>'
            f'<div><span>💧 Provisional seasonal estimate</span><b>~{c["water_mm"]} mm</b></div>'
            f'<div class="block"><span>🌡️ Provisional temperature thresholds</span><b>{t("rc_temp_t", t=c["frost_temp"], h=c["heat_limit"])}</b></div>'
            f'<div class="block"><span>🧪 Salinity assessment</span><b>Not scored: measured soil ECe required</b></div>'
            f'</div>'
            f'<div style="margin-top:8px"><div class="eyebrow">{t("rc_risks")}</div>'
            f'<ul style="margin:4px 0 0 18px;color:#5F6358;font-size:.95rem;padding:0">{risks}</ul></div>',
            unsafe_allow_html=True)


def render():
    st.markdown(f'<h1 style="margin-bottom:4px">{t("rc_title")}</h1>'
                f'<p class="lead" style="margin-top:0">{t("rc_intro")}</p>', unsafe_allow_html=True)

    names = list(REGIONS)
    current = st.session_state.get("region", "Fergana")
    with st.form("advisor_form", border=True):
        c1, c2 = st.columns(2)
        region = c1.selectbox(t("rc_region"), names, index=names.index(current), key="rc_region")
        soil = c2.selectbox(t("rc_soil"), SOILS, index=0, key="rc_soil",
                            format_func=lambda s: t({"unknown": "soil_unknown", "sandy": "soil_sandy", "loam": "soil_loam",
                                                     "clay": "soil_clay", "salty": "soil_salty"}[s]))
        st.caption("Soil type is contextual only. Salinity is not scored without a measured soil ECe laboratory result.")
        c3, c4 = st.columns(2)
        water = c3.number_input(t("rc_water"), min_value=0, max_value=3000, value=450, step=10, key="rc_water")
        season = c4.selectbox(t("rc_season"), SEASONS, index=None, placeholder=t("season_pick"), key="rc_season",
                              format_func=lambda s: t("season_" + s))
        cat = st.selectbox(t("rc_cat"), CATS, index=0, key="rc_cat",
                           format_func=lambda s: t({"all": "cat_all", "grain": "cat_grain", "veg": "cat_veg", "fruit": "cat_fruit"}[s]))
        submitted = st.form_submit_button(t("rc_submit"), type="primary")

    if submitted:
        errors = []
        if season is None:
            errors.append(t("rc_err_season"))
        if not (0 <= water <= 3000):
            errors.append(t("rc_err_water"))
        if errors:
            for e in errors:
                st.error(e)
            st.session_state.pop("advice", None)
        else:
            st.session_state["advice"] = dict(region=region, soil=soil, water=water, season=season, cat=cat)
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
    salt = REGIONS[advice["region"]][2]  # legacy argument retained for compatibility; not used in ranking
    cats = None if advice["cat"] == "all" else {advice["cat"]}
    ranked, july_max, rain = score_crops(hist, salt, extra_water=advice["water"], cats=cats, season=advice["season"])

    st.markdown(CARD_CSS, unsafe_allow_html=True)
    st.markdown(f'<div class="section" style="padding-bottom:0"><h2 style="margin:0">{t("rc_best")}'
                f'<span class="demo">{t("demo_badge")}</span></h2>'
                f'<p class="note" style="margin-top:6px">{t("rc_demo")}</p></div>', unsafe_allow_html=True)
    if offline:
        st.caption("⚠️ " + t("offline"))
    st.warning(
        "Experimental screening only: the current frost, heat, seasonal-water and planting-window parameters "
        "are provisional estimates, not verified Uzbekistan-specific crop recommendations. Salinity is excluded "
        "from the score because regional labels are not soil tests. Use the linked sources and obtain local "
        "agronomic/soil-test confirmation before making planting decisions."
    )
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
            r = ranked.iloc[idx].to_dict()
            with col.container(border=True, key=f"card_rec_{r['key']}"):
                _card(idx, r, advice["season"], advice["water"])

    with st.expander("Scientific references and data limitations"):
        st.warning(
            "This is an experimental climate-screening tool, not a validated agronomic prescription. "
            "Frost thresholds, heat limits and planting windows in the current model are provisional. "
            "Regional salinity labels are not soil measurements. FAO-56 Kc values below are reference values only and are not yet integrated into the water score. Do not use the score alone to make farm decisions."
        )
        st.markdown("**Verified reference parameters**")
        for crop_key, evidence in CROP_EVIDENCE.items():
            crop_name = CROPS[crop_key]["names"][lang()]
            sal = evidence.get("salinity")
            kc = evidence.get("kc")
            parts = []
            if sal and sal.get("threshold_ec") is not None:
                parts.append(
                    f"Salinity threshold: {sal['threshold_ec']} dS/m ECe "
                    f"(basis: {sal['basis']}; slope: {sal.get('slope')}% per dS/m)."
                )
            else:
                parts.append("No numeric yield-threshold value included; not inferred.")
            if kc and kc.get("mid") is not None:
                parts.append(
                    f"FAO-56 Kc (initial/mid/end): {kc.get('initial')} / {kc.get('mid')} / {kc.get('end')}."
                )
            else:
                parts.append("Crop-coefficient profile not yet populated.")
            st.markdown(f"**{crop_name}.** " + " ".join(parts))
        st.markdown("**Primary references**")
        for source in SOURCE_CATALOG.values():
            st.markdown(f"- [{source['title']}]({source['url']}) — {source['scope']}")
    ui.footer()
