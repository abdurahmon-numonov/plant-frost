"""Landing page: hero, the challenge, how it works, closing call to action."""
import streamlit as st

import ui
from core import CROPS, frost_stats, load_region
from i18n import t


def _stat_cards():
    """Numbers computed from the saved weather history, not from outside estimates."""
    crop = CROPS["apricot"]
    cols = st.columns(3)
    for col, region in zip(cols, ["Fergana", "Jizzakh", "Tashkent"]):
        loaded = load_region(region)
        with col.container(border=True, key=f"card_stat_{region}"):
            if loaded is None:
                st.markdown(f'<div class="note">{region}: —</div>', unsafe_allow_html=True)
                continue
            _, hist, _ = loaded
            doys, _, median, risk = frost_stats(hist, crop["frost_temp"], crop["check"])
            late = int(round(risk * len(doys)))
            st.markdown(
                f'<div class="stat">{late} / {len(doys)}</div>'
                f'<div class="stat-label"><b>{region}</b> · {t("ch_stat_frost")}</div>'
                f'<div class="note" style="margin-top:6px">{ui.doy_text(median)} · {t("m2")}</div>',
                unsafe_allow_html=True)


def render():
    pages = st.session_state["_pages"]

    st.markdown(
        f'<div class="hero fade" style="{ui.bg_style("hero")}"><div class="hero-inner rise">'
        f'<div class="eyebrow">Plant + Frost · {t("brand_sub")}</div>'
        f'<h1>{t("hero_1")}<br>{t("hero_2")}</h1>'
        f'<p>{t("hero_sub")}</p></div></div>',
        unsafe_allow_html=True)
    st.markdown('<div class="cta-spacer"></div>', unsafe_allow_html=True)
    c1, c2, _ = st.columns([1, 1, 2])
    with c1.container(key="cta_primary_hero"):
        st.page_link(pages["explore"], label=t("cta_explore"))
    with c2.container(key="cta_ghost"):
        st.page_link(pages["method"], label=t("cta_how"))
    st.caption(t("hero_note"))

    # ---- 2. The challenge
    ui.section_head(t("ch_eyebrow"), t("ch_title"), t("ch_intro"))
    items = [("water", "irrigation", "ch_water", "ch_water_t"),
             ("salt", "cotton", "ch_salt", "ch_salt_t"),
             ("climate", "valley", "ch_climate", "ch_climate_t"),
             ("vuln", "farmer", "ch_vuln", "ch_vuln_t")]
    for row in (items[:2], items[2:]):
        cols = st.columns(2, gap="medium")
        for col, (k, photo, title_key, body_key) in zip(cols, row):
            with col.container(border=True, key=f"card_ch_{k}"):
                st.markdown(
                    f'<div class="photo" style="{ui.bg_style(photo)};min-height:190px">'
                    f'</div>', unsafe_allow_html=True)
                st.markdown(f'<h3 style="margin:14px 0 6px">{t(title_key)}</h3>'
                            f'<p class="lead" style="margin:0">{t(body_key)}</p>', unsafe_allow_html=True)

    st.markdown(f'<div class="note" style="margin-top:18px">{t("ch_stat_note")}</div>', unsafe_allow_html=True)
    _stat_cards()

    # ---- 3. How it works (short)
    ui.section_head(t("how_eyebrow"), t("how_title"))
    cols = st.columns(4, gap="medium")
    for i, (col, k) in enumerate(zip(cols, ["st1", "st2", "st3", "st4"]), start=1):
        with col.container(border=True, key=f"card_{k}"):
            st.markdown(f'<div class="step rise" style="animation-delay:{i*0.12:.2f}s">'
                        f'<div class="num">0{i}</div><h3>{t(k + "_t")}</h3><p>{t(k + "_b")}</p></div>',
                        unsafe_allow_html=True)
    c3, _ = st.columns([1, 3])
    with c3.container(key="cta_nav_how"):
        st.page_link(pages["method"], label=t("cta_how"))

    # ---- 4. Closing call to action
    st.markdown(
        f'<div class="section"></div><div class="hero" style="min-height:400px;{ui.bg_style("final")}">'
        f'<div class="hero-inner"><h2 style="color:#F7F3EA;font-size:clamp(2rem,4vw,3rem)">{t("final_title")}</h2>'
        f'<p>{t("final_sub")}</p></div></div>', unsafe_allow_html=True)
    st.markdown('<div class="cta-spacer" style="height:22px"></div>', unsafe_allow_html=True)
    c4, _ = st.columns([1, 3])
    with c4.container(key="cta_primary_end"):
        st.page_link(pages["explore"], label=t("cta_start"))

    ui.footer()
