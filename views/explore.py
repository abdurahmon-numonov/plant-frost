"""Explore Uzbekistan: click a region on the map and read its climate, soil, water and crops."""
import folium
import streamlit as st
from streamlit_folium import st_folium

import ui
from core import CROPS, REGIONS, frost_stats, load_region, score_crops
from i18n import lang, t

SALT_LEVEL = {0: "low", 1: "moderate", 2: "high"}


def _map(selected):
    m = folium.Map(location=[41.2, 64.6], zoom_start=6, tiles="OpenStreetMap", control_scale=True)
    for name, (la, lo, _) in REGIONS.items():
        is_sel = name == selected
        folium.CircleMarker(
            location=[la, lo], radius=12 if is_sel else 8, tooltip=name,
            color="#1E3A2C", weight=2, fill=True,
            fill_color="#CFE37A" if is_sel else "#55622F", fill_opacity=0.95,
        ).add_to(m)
    return m


def render():
    st.markdown(f'<h1 style="margin-bottom:4px">{t("ex_title")}</h1>'
                f'<p class="lead" style="margin-top:0">{t("ex_intro")}</p>', unsafe_allow_html=True)

    left, right = st.columns([1.05, 1], gap="large")
    with left:
        with st.container(border=True, key="card_map"):
            st.caption(t("map_hint"))
            out = st_folium(_map(st.session_state.get("region", "Fergana")), height=470, use_container_width=True,
                            returned_objects=["last_object_clicked_tooltip"], key="map")
            clicked = (out or {}).get("last_object_clicked_tooltip")
            if clicked in REGIONS and clicked != st.session_state.get("region"):
                st.session_state["region"] = clicked
                st.rerun()
        region = ui.pick_region("ex_region", t("pick_region"))

    with right:
        loaded = load_region(region)
        st.markdown(f'<div class="eyebrow">{t("ex_selected")}</div>'
                    f'<h2 style="margin:.2rem 0 .6rem">{region}</h2>', unsafe_allow_html=True)
        if loaded is None:
            st.info(t("ex_nodata"))
            ui.footer()
            return
        fc, hist, offline = loaded
        salt = REGIONS[region][2]
        ranked, july_max, rain = score_crops(hist, salt)
        apricot = CROPS["apricot"]
        _, _, median, risk = frost_stats(hist, apricot["frost_temp"], apricot["check"])

        with st.container(border=True, key="card_climate"):
            st.markdown(f'<div class="eyebrow">{t("ex_climate")}</div>', unsafe_allow_html=True)
            st.markdown(
                '<div style="display:grid;grid-template-columns:1fr 1fr;gap:12px;margin-top:6px">'
                + ui.tile(t("ex_temp"), f"{july_max:.1f}°C")
                + ui.tile(t("ex_rain"), f"{rain:.0f} mm")
                + ui.tile(t("ex_frost"), ui.doy_text(median), "−1.5°C")
                + ui.tile(t("ex_soil"), t({"low": "r_low", "moderate": "r_mod", "high": "r_high"}[SALT_LEVEL[salt]]))
                + "</div>", unsafe_allow_html=True)
            st.markdown(f'<div class="note" style="margin-top:10px">{t("ex_soil_t")}</div>', unsafe_allow_html=True)

        with st.container(border=True, key="card_water"):
            st.markdown(f'<div class="eyebrow">{t("ex_water")}</div>', unsafe_allow_html=True)
            top = ranked.iloc[0] if len(ranked) else None
            if top is not None and rain < top["need"] * 0.7:
                st.markdown(f'<div class="lead" style="margin:4px 0 0">{t("ex_water_dry")}</div>', unsafe_allow_html=True)
            else:
                st.markdown(f'<div class="lead" style="margin:4px 0 0">{t("ex_water_wet")}</div>', unsafe_allow_html=True)
            st.markdown(f'<div class="note" style="margin-top:6px">{t("region_note", r=region)}</div>',
                        unsafe_allow_html=True)

        st.markdown(f'<div class="eyebrow" style="margin:18px 0 8px">{t("ex_crops")}</div>', unsafe_allow_html=True)
        cols = st.columns(3, gap="small")
        for col, (_, r) in zip(cols, ranked.head(3).iterrows()):
            with col.container(border=True, key=f"card_top_{r['key']}"):
                st.markdown(f'<div style="text-align:center">{ui.circle(r["final"], size=84, stroke=8)}</div>'
                            f'<div class="crop-name" style="text-align:center;font-size:1.05rem;margin-top:4px">'
                            f'{CROPS[r["key"]]["names"][lang()]}</div>', unsafe_allow_html=True)
        if offline:
            st.caption("⚠️ " + t("offline"))
    ui.footer()
