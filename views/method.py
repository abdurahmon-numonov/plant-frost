"""How it works: the method, what is really connected, and what the app does not do."""
import re

import streamlit as st

import ui
from i18n import t
from crop_data import SOURCE_CATALOG


def render():
    st.markdown(f'<h1 style="margin-bottom:4px">{t("me_title")}</h1>'
                f'<p class="lead" style="margin-top:0">{t("me_intro")}</p>', unsafe_allow_html=True)

    cols = st.columns(4, gap="medium")
    for i, (col, k) in enumerate(zip(cols, ["st1", "st2", "st3", "st4"]), start=1):
        with col.container(border=True, key=f"card_m_{k}"):
            st.markdown(f'<div class="step"><div class="num">0{i}</div><h3>{t(k + "_t")}</h3>'
                        f'<p>{t(k + "_b")}</p></div>', unsafe_allow_html=True)

    ui.section_head(t("how_eyebrow"), t("me_convert"))
    steps = [x.strip() for x in re.split(r"\s(?=\d\)\s)", t("me_convert_t")) if x.strip()]
    items = "".join(f"<li style='margin-bottom:8px'>{x[3:] if x[:1].isdigit() else x}</li>" for x in steps)
    st.markdown(f'<ol class="lead" style="max-width:80ch;padding-left:20px">{items}</ol>', unsafe_allow_html=True)

    ui.section_head("", t("me_src_title"))
    c1, c2 = st.columns(2, gap="medium")
    with c1.container(border=True, key="card_src_on"):
        st.markdown(f'<div class="eyebrow">✓ {t("me_src_on")}</div><p style="margin-top:8px">{t("me_src_on_t")}</p>',
                    unsafe_allow_html=True)
    with c2.container(border=True, key="card_src_off"):
        st.markdown(f'<div class="eyebrow">○ {t("me_src_off")}</div><p style="margin-top:8px">{t("me_src_off_t")}</p>',
                    unsafe_allow_html=True)

    ui.section_head("", t("me_limits"))
    st.markdown(f'<p class="lead" style="max-width:80ch">{t("me_limits_t")}</p>', unsafe_allow_html=True)

    st.warning(
        "Scientific limitation: crop ranking is still experimental climate screening. "
        "Some frost-damage temperatures, heat limits and planting windows are provisional and "
        "must not be presented as validated Uzbekistan agronomy. Regional salinity classes are "
        "geographic placeholders, not soil tests. FAO-56 Kc values are published as references but are not yet integrated into daily ETc calculations. Guessed income weighting has been removed."
    )
    ui.section_head("REFERENCES", "Primary agricultural data sources")
    for source in SOURCE_CATALOG.values():
        st.markdown(f"- **[{source['title']}]({source['url']})** — {source['scope']}")
    ui.footer()
