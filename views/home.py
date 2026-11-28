"""Landing page: a full-width photo hero at the top, then simple sections that fade in as you scroll.

Texts, numbers and links are the same as before. Only the look changes: one photo in the first part of the
page, four image blocks in the challenge section (each uses its own file in assets/ when it exists, otherwise a
different part of the hero photo), plain columns instead of cards, and reveal-on-scroll.
"""
import streamlit as st
import streamlit.components.v1 as components

import ui
from core import CROPS, frost_stats, load_region
from i18n import t

# Reveal-on-scroll: runs in the page itself (not in the iframe) so it survives reruns.
REVEAL_JS = """
<script>
(function () {
  var p = window.parent;
  if (!p || !p.document || p.__pfReveal) return;
  p.__pfReveal = true;
  var code = "(function(){" +
    "var d=document; d.documentElement.classList.add('js-reveal');" +
    "var io=new IntersectionObserver(function(es){es.forEach(function(e){" +
    "if(e.isIntersecting){e.target.classList.add('in-view'); io.unobserve(e.target);}});}," +
    "{threshold:0.12, rootMargin:'0px 0px -6% 0px'});" +
    "function scan(){d.querySelectorAll('[class*=\\"st-key-rv_\\"]').forEach(function(el){" +
    "if(!el.dataset.rvSeen){el.dataset.rvSeen='1'; io.observe(el);}});}" +
    "scan(); new MutationObserver(scan).observe(d.body,{childList:true,subtree:true});" +
    "})();";
  var s = p.document.createElement('script');
  s.textContent = code;
  p.document.head.appendChild(s);
})();
</script>
"""

# Challenge image blocks: slot name in assets/, and a fallback crop of the hero photo.
CHALLENGE = [
    ("ch_1", "irrigation", "50% 40%", "165%"),
    ("ch_2", "cotton", "12% 78%", "175%"),
    ("ch_3", "valley", "88% 22%", "170%"),
    ("ch_4", "farmer", "42% 92%", "175%"),
]


def _photo_css():
    """One copy of the hero photo as a CSS variable, reused by every image block."""
    hero = ui.photo_uri("hero")
    rules = []
    if hero:
        rules.append(f":root {{ --hero-photo: url('{hero}'); }}")
    for cls, slot, pos, size in CHALLENGE:
        own = ui.photo_uri(slot)
        if own:
            rules.append(f".{cls} {{ background-image: url('{own}'); background-size: cover; background-position: center; }}")
        else:
            rules.append(f".{cls} {{ background-color: #0C1910; background-image: var(--hero-photo, none);"
                         f" background-size: {size}; background-position: {pos}; }}")
    return "<style>" + "".join(rules) + "</style>"


def _full_band_css(key, cta_key, photo_var, min_h, pos):
    """A full-width band (photo + dark tint) that starts at the left edge of the window."""
    lime, forest, off = "#A9D94B", "#0C1910", "#F7F3EA"
    return (
        f"<style>"
        f".st-key-{key} {{ position: relative; isolation: isolate; min-height: {min_h}; display: flex;"
        f" flex-direction: column; justify-content: flex-end; padding: 120px 0 64px; }}"
        f".st-key-{key}::before {{ content: ''; position: absolute; top: 0; bottom: 0; left: calc(50% - 50vw); width: 100vw;"
        f" background-color: {forest}; background-image: var({photo_var}, none); background-size: cover;"
        f" background-position: {pos}; z-index: -2; }}"
        f".st-key-{key}::after {{ content: ''; position: absolute; top: 0; bottom: 0; left: calc(50% - 50vw); width: 100vw;"
        f" background: rgba(12,25,16,.5); z-index: -1; }}"
        f".st-key-{key} h1, .st-key-{key} h2, .st-key-{key} p, .st-key-{key} .eyebrow {{ color: {off}; }}"
        f".st-key-{cta_key} a {{ background: {lime} !important; color: {forest} !important; border-radius: 999px;"
        f" padding: 12px 24px; font-weight: 700; text-decoration: none; border: 0; transition: transform .2s ease, filter .2s ease; }}"
        f".st-key-{cta_key} a p {{ color: {forest} !important; margin: 0; }}"
        f".st-key-{cta_key} a:hover {{ transform: translateY(-1px); filter: brightness(1.06); }}"
        f"@media (max-width: 800px) {{ .st-key-{key} {{ min-height: 78vh; padding: 96px 0 48px; }} }}"
        f"</style>")


def _hero_css():
    return _full_band_css("hero_full", "hero_cta", "--hero-photo", "min(86vh, 780px)", "center")


def _stat_row():
    """Three plain figures computed from the saved weather history (no cards)."""
    crop = CROPS["apricot"]
    cols = st.columns(3, gap="large")
    for col, region in zip(cols, ["Fergana", "Jizzakh", "Tashkent"]):
        loaded = load_region(region)
        with col:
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
    components.html(REVEAL_JS, height=0)
    pages = st.session_state["_pages"]

    # ---- 1. Hero: the only place with the full-width photo
    st.markdown(_photo_css() + _hero_css(), unsafe_allow_html=True)
    st.markdown(
        '<style>'
        ".st-key-hero_link a { color: #F7F3EA !important; font-weight: 600; text-decoration: none;"
        " border-bottom: 1px solid rgba(247,243,234,.55); padding-bottom: 2px; }"
        ".st-key-hero_link a p { color: #F7F3EA !important; margin: 0; }"
        ".st-key-hero_link a:hover { color: #A9D94B !important; border-color: #A9D94B; }"
        "</style>", unsafe_allow_html=True)
    with st.container(key="hero_full"):
        st.markdown(
            f'<div class="eyebrow">Plant + Frost · {t("brand_sub")}</div>'
            f'<h1 style="max-width:760px;margin:10px 0 14px">{t("hero_1")}<br>{t("hero_2")}</h1>'
            f'<p style="max-width:600px;font-size:1.12rem;margin:0 0 26px">{t("hero_sub")}</p>',
            unsafe_allow_html=True)
        c1, c2, _ = st.columns([2, 2, 3], vertical_alignment="center")
        with c1.container(key="hero_cta"):
            st.page_link(pages["explore"], label=t("cta_explore"))
        with c2.container(key="hero_link"):
            st.page_link(pages["method"], label=t("cta_how"))
        st.markdown(f'<div style="color:rgba(247,243,234,.8);font-size:.85rem;margin-top:18px">{t("hero_note")}</div>',
                    unsafe_allow_html=True)

    # ---- 2. The challenge: four image blocks, plain text
    with st.container(key="rv_challenge"):
        ui.section_head(t("ch_eyebrow"), t("ch_title"), t("ch_intro"))
        items = [("ch_1", "ch_water", "ch_water_t"), ("ch_2", "ch_salt", "ch_salt_t"),
                 ("ch_3", "ch_climate", "ch_climate_t"), ("ch_4", "ch_vuln", "ch_vuln_t")]
        for row in (items[:2], items[2:]):
            cols = st.columns(2, gap="large")
            for col, (cls, title_key, body_key) in zip(cols, row):
                with col:
                    st.markdown(f'<div class="{cls}" style="height:230px;border-radius:14px"></div>',
                                unsafe_allow_html=True)
                    st.markdown(f'<div style="margin-bottom:40px"><h3 style="margin:18px 0 6px">{t(title_key)}</h3>'
                                f'<p class="lead" style="margin:0">{t(body_key)}</p></div>', unsafe_allow_html=True)
        st.markdown(f'<div class="note" style="margin-top:22px">{t("ch_stat_note")}</div>', unsafe_allow_html=True)
        _stat_row()

    # ---- 3. How it works: four plain steps
    with st.container(key="rv_steps"):
        ui.section_head(t("how_eyebrow"), t("how_title"))
        cols = st.columns(4, gap="large")
        for i, (col, k) in enumerate(zip(cols, ["st1", "st2", "st3", "st4"]), start=1):
            with col:
                st.markdown(f'<div style="border-top:2px solid #0C1910;padding-top:16px">'
                            f'<div style="font-family:Manrope,Fraunces,serif;font-size:2rem;font-weight:700;color:#3E5A2E">0{i}</div>'
                            f'<h3 style="font-size:1.1rem;margin:8px 0 6px">{t(k + "_t")}</h3>'
                            f'<p class="lead" style="font-size:.95rem;margin:0">{t(k + "_b")}</p></div>',
                            unsafe_allow_html=True)

    # ---- 4. Closing band with its own photo crop
    st.markdown(_full_band_css("final_full", "final_cta", "--hero-photo", "min(62vh, 560px)", "50% 80%"),
                unsafe_allow_html=True)
    with st.container(key="rv_final"):
        with st.container(key="final_full"):
            st.markdown(f'<h2 style="max-width:720px;margin:0 0 12px;font-size:clamp(2rem,4.4vw,3.2rem)">{t("final_title")}</h2>'
                        f'<p style="max-width:600px;margin:0 0 24px">{t("final_sub")}</p>', unsafe_allow_html=True)
            with st.container(key="final_cta"):
                st.page_link(pages["explore"], label=t("cta_start"))

    ui.footer()
