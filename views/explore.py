"""Explore Uzbekistan in two steps.

1. The map: the 13 regions, each coloured by how much of a typical crop's water need the rain covers.
2. A click on a region opens its menu with two choices: suitable crops, or water percentage.

The step lives in st.session_state["ex_view"] ("map" or "region"). The chosen region is st.session_state["region"],
which the other pages share.
"""
from html import escape

import streamlit as st

import regionmap
from crop_art import crop_icon
import ui
from core import (CROPS, REGIONS, TYPICAL_NEED, frost_stats, load_region, rain_share, saved_season_rain,
                  score_crops)
from i18n import lang, region_name, t

SALT_KEY = {0: "r_low", 1: "r_mod", 2: "r_high"}
CAT_KEY = {"grain": "cat_grain", "veg": "cat_veg", "fruit": "cat_fruit"}
CHOICES = ("crops", "water")
ICON = {"crops": "🌱", "water": "💧"}

CSS = """
<style>
/* back to the map: the secondary button from the design guide */
.st-key-ex_back button { background: #FFFFFF !important; color: #1E3A2C !important; border: 1px solid #D5DFE8 !important;
  border-radius: 4px !important; padding: 8px 16px !important; min-height: 0 !important; }
.st-key-ex_back button p { font-weight: 600; font-size: .9rem; }
.st-key-ex_back button:hover { border-color: #1E3A2C !important; }

/* region menu: the two choices are cards, the whole card is clickable, the chosen one turns green */
.st-key-ex_choice, .st-key-ex_choice .stRadio { width: 100% !important; }
.st-key-ex_choice [role="radiogroup"] { display: grid !important; grid-template-columns: repeat(2, minmax(0, 1fr));
  align-items: stretch !important; gap: 16px !important; width: 100%; }
.st-key-ex_choice [role="radiogroup"] > div { position: relative; margin: 0 !important; padding: 24px; background: #FFFDF8;
  border: 1px solid var(--line); border-radius: 16px; transition: border-color .25s ease, background-color .25s ease, transform .2s ease; }
.st-key-ex_choice [role="radiogroup"] > div:hover { border-color: #1F5135; transform: translateY(-2px); }
.st-key-ex_choice [data-testid="stRadioOption"] { margin: 0 !important; padding: 0 !important; cursor: pointer; }
.st-key-ex_choice [data-testid="stRadioOption"]::after { content: ""; position: absolute; inset: 0; z-index: 1; border-radius: 16px; }
.st-key-ex_choice [data-testid="stRadioOption"] > div > div:not([data-testid="stMarkdownContainer"]) { display: none !important; }
.st-key-ex_choice [data-testid="stRadioOption"] p { font-family: "Plus Jakarta Sans", Inter, sans-serif; font-size: 1.35rem;
  font-weight: 700; color: var(--ink); margin: 0; }
.st-key-ex_choice [data-testid="stRadioCaption"] { margin: 8px 0 0 !important; padding: 0 !important; opacity: 1 !important; }
.st-key-ex_choice [data-testid="stCaptionContainer"] { opacity: 1 !important; color: var(--muted) !important; }
.st-key-ex_choice [data-testid="stRadioCaption"] p { font-size: .95rem; color: var(--muted); margin: 0; }
.st-key-ex_choice [data-testid="stRadioCaption"] strong { display: inline-block; margin-top: 8px; font-size: 1rem; color: #1F5135; }
.st-key-ex_choice [role="radiogroup"] > div:has(input:checked) { background: #1F5135; border-color: #1F5135; }
.st-key-ex_choice [role="radiogroup"] > div:has(input:checked) p,
.st-key-ex_choice [role="radiogroup"] > div:has(input:checked) strong { color: #FFFFFF !important; }
.st-key-ex_choice [role="radiogroup"] > div:has(input:checked) [data-testid="stRadioCaption"] p { color: rgba(255, 255, 255, .85) !important; }
.st-key-ex_choice [role="radiogroup"] > div:has([data-focus-visible]) { outline: 2px solid #1F5135; outline-offset: 2px; }
@media (max-width: 640px) { .st-key-ex_choice [role="radiogroup"] { grid-template-columns: 1fr; } }

/* suitable crops: one ranked list */
.ex-list > div { display: grid; grid-template-columns: 24px 72px 64px minmax(0, 1fr) minmax(0, 1.3fr); gap: 16px; align-items: center;
  padding: 16px 0; border-top: 1px dashed var(--line); }
.ex-list > div:first-child { border-top: 0; padding-top: 8px; }
.ex-rank { font-family: "Plus Jakarta Sans", Inter, sans-serif; font-weight: 800; font-size: 1.1rem; color: var(--olive); }
.ex-list .crop-name { font-size: 1.15rem; }
.ex-bars { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 0 16px; }
.ex-bars .bar-row { margin-top: 4px; }
.facts span small { display: block; font-size: .8rem; }
@media (max-width: 800px) { .ex-list > div { grid-template-columns: 24px 64px 56px minmax(0, 1fr); } .ex-bars { grid-column: 1 / -1; } }

/* water percentage */
.ex-big { font-family: "Plus Jakarta Sans", Inter, sans-serif; font-weight: 800; font-size: clamp(3.5rem, 7vw, 5rem);
  line-height: 1; color: #1F5135; margin-top: 8px; }
.ex-split { display: flex; height: 16px; border-radius: 4px; overflow: hidden; background: #D8C9A8; }
.ex-split.thin { height: 8px; }
.ex-split .rain { background: #1F5135; }
.ex-key { display: flex; flex-wrap: wrap; gap: 8px 16px; margin-top: 8px; font-size: .86rem; color: var(--muted); }
.ex-key i { display: inline-block; width: 10px; height: 10px; border-radius: 2px; margin-right: 8px; vertical-align: -1px; }
.ex-wrow { padding: 16px 0; border-top: 1px dashed var(--line); }
.ex-wlist .ex-wrow:first-child { border-top: 0; padding-top: 8px; }
.ex-wrow .top { display: flex; justify-content: space-between; align-items: center; gap: 16px; margin-bottom: 8px; }
.ex-wrow .top > span:first-child { display: flex; align-items: center; gap: 8px; }
.ex-art svg { transition: transform .3s ease; }
.ex-list > div:hover .ex-art svg { transform: translateY(-4px) scale(1.06); }
@media (max-width: 800px) { .ex-art svg { width: 64px; height: 64px; } }
</style>
"""


def _num(v):
    """4793 -> '4 790': rounded to 10 (the inputs are rough), narrow no-break space between thousands."""
    return f"{round(v, -1):,.0f}".replace(",", "\u202f")


def _open(region):
    st.session_state["region"] = region
    st.session_state["ex_view"] = "region"
    st.session_state.pop("ex_choice", None)   # a new region starts at its two-choice menu


def _on_map_click():
    region = regionmap.clicked("ex_map")
    if region in REGIONS:
        _open(region)


def _on_list_pick():
    region = st.session_state.get("ex_pick")
    if region in REGIONS:
        _open(region)


def _back():
    st.session_state["ex_view"] = "map"


# ---------------------------------------------------------------- step 1: the map
def _map_view():
    ui.page_hero(t("ex_title"), t("ex_intro"), photo="valley")
    saved = saved_season_rain()
    shares = {name: rain_share(saved[name], TYPICAL_NEED) if name in saved else None for name in REGIONS}
    notes = {name: t("map_tip", p=round(s)) if s is not None else t("map_nodata") for name, s in shares.items()}
    regionmap.render(shares, notes, key="ex_map", on_click=_on_map_click, selected=st.session_state.get("region"),
                     title=t("ex_title"), hint=t("map_hint"), legend=t("map_legend"))
    available = [v for v in shares.values() if v is not None]
    if available:
        high = max(shares, key=lambda k: shares[k] if shares[k] is not None else -1)
        low = min(shares, key=lambda k: shares[k] if shares[k] is not None else 999)
        cols = st.columns(3, gap="large")
        labels = [t("ex_stat_regions"), t("ex_stat_high", r=high), t("ex_stat_low", r=low)]
        for col, value, label in zip(cols, [f"{len(REGIONS)}", f"{max(available):.0f}%", f"{min(available):.0f}%"], labels):
            with col:
                st.markdown(f'<div style="border-top:1px solid #D8D1BE;padding:12px 0 4px">'
                            f'<div class="stat">{escape(value)}</div><div class="stat-label">{escape(label)}</div></div>',
                            unsafe_allow_html=True)
    col, _ = st.columns([1, 2])
    col.selectbox(t("ex_list"), list(REGIONS), index=None, placeholder=t("pick_region"), key="ex_pick",
                  on_change=_on_list_pick, format_func=region_name)


# ---------------------------------------------------------------- step 2: the region menu
def _region_view(region):
    st.button("← " + t("ex_back"), key="ex_back", on_click=_back)
    st.markdown(f'<div class="eyebrow" style="margin-top:16px">{t("ex_selected")}</div>'
                f'<h1 style="margin:4px 0 0">{escape(region_name(region))}</h1>', unsafe_allow_html=True)
    with st.spinner(t("loading")):
        loaded = load_region(region)
    if loaded is None:
        st.info(t("ex_nodata"))
        return
    _, hist, offline = loaded
    salt = REGIONS[region][2]
    ranked, july_max, rain = score_crops(hist, salt)
    share = round(rain_share(rain, TYPICAL_NEED))
    best = CROPS[ranked.iloc[0]["key"]]["names"][lang()]

    st.markdown(f'<h3 style="margin:24px 0 8px">{t("ex_menu_q")}</h3>', unsafe_allow_html=True)
    captions = [f'{t("ex_opt_crops_d")}  \n**{t("ex_opt_crops_top", c=best)}**',
                f'{t("ex_opt_water_d")}  \n**{t("ex_opt_water_top", p=share)}**']
    choice = st.radio(t("ex_menu_q"), CHOICES, index=None, key="ex_choice", horizontal=True,
                      label_visibility="collapsed", captions=captions,
                      format_func=lambda c: f'{ICON[c]} {t("ex_opt_" + c)}')
    st.markdown('<div style="height:16px"></div>', unsafe_allow_html=True)
    if choice == "crops":
        _crops(ranked, hist, july_max, rain, salt)
    elif choice == "water":
        _water(ranked, rain)
    else:
        st.markdown(f'<div class="note">{t("ex_menu_hint")}</div>', unsafe_allow_html=True)
    if offline:
        st.caption("⚠️ " + t("offline"))


def _crop_row(i, r):
    c = CROPS[r["key"]]
    bars = "".join(ui.bar(t(label), r[col]) for label, col in
                   (("s_frost", "frost"), ("s_heat", "heat"), ("s_water", "water"), ("s_salt", "salt")))
    name = c["names"][lang()]
    return (f'<div><div class="ex-rank">{i + 1}</div><div class="ex-art">{crop_icon(r["key"], 72, name)}</div>'
            f'<div>{ui.circle(r["final"], size=64, stroke=7)}</div>'
            f'<div><div class="crop-name">{escape(name)}</div>'
            f'<div class="note">{escape(t(CAT_KEY[c["cat"]]))} · {escape(t("income"))}: {ui.stars(int(r["income"]))}</div></div>'
            f'<div class="ex-bars">{bars}</div></div>')


def _crops(ranked, hist, july_max, rain, salt):
    apricot = CROPS["apricot"]
    _, _, median, _ = frost_stats(hist, apricot["frost_temp"], apricot["check"])
    left, right = st.columns([1, 2.2], gap="large")
    with left:
        with st.container(border=True, key="card_ex_cond"):
            st.markdown(
                f'<div class="eyebrow">{t("ex_climate")}</div>'
                f'<div class="facts" style="margin-top:8px">'
                f'<div><span>{t("ex_temp")}</span><b>{july_max:.1f}°C</b></div>'
                f'<div><span>{t("ex_frost")}<small>−1.5°C</small></span><b>{ui.doy_text(median)}</b></div>'
                f'<div><span>{t("ex_rain")}</span><b>{rain:.0f} mm</b></div>'
                f'<div><span>{t("ex_soil")}</span><b>{t(SALT_KEY[salt])}</b></div></div>'
                f'<div class="note" style="margin:16px 0 0">{t("ex_soil_t")}</div>', unsafe_allow_html=True)
    with right:
        rows = "".join(_crop_row(i, r) for i, r in enumerate(ranked.to_dict("records")))
        with st.container(border=True, key="card_ex_crops"):
            st.markdown(f'<div class="eyebrow">{t("ex_crops")}</div>'
                        f'<div class="note" style="margin:8px 0 0">{t("why_hint")}</div>'
                        f'<div class="ex-list">{rows}</div>', unsafe_allow_html=True)
        st.caption(t("rc_demo"))
        st.markdown(f'<div class="note" style="margin:8px 0">{t("ex_to_advisor_t")}</div>', unsafe_allow_html=True)
        with st.container(key="cta_ghost_ex_advisor"):
            st.page_link(st.session_state["_pages"]["advisor"], label=t("ex_to_advisor"))


def _split(p, thin=False):
    """Bar split in two: the rain share (green) and the rest that irrigation must give (sand)."""
    return (f'<div class="ex-split{" thin" if thin else ""}" role="img" '
            f'aria-label="{escape(t("wa_rain"))} {p}%, {escape(t("wa_irr"))} {100 - p}%">'
            f'<div class="rain" style="width:{p}%"></div></div>')


def _water(ranked, rain):
    p = round(rain_share(rain, TYPICAL_NEED))
    left, right = st.columns([1, 1.25], gap="large")
    with left:
        with st.container(border=True, key="card_ex_water"):
            st.markdown(
                f'<div class="eyebrow">{t("wa_title")}</div>'
                f'<div class="ex-big">{p}%</div>'
                f'<p class="lead" style="margin:8px 0 16px">{t("wa_big", p=p, q=100 - p)}</p>'
                + _split(p)
                + f'<div class="ex-key"><span><i style="background:#1F5135"></i>{t("wa_rain")}</span>'
                  f'<span><i style="background:#D8C9A8"></i>{t("wa_irr")}</span></div>'
                  f'<div class="facts" style="margin-top:16px">'
                  f'<div><span>{t("ex_rain")}</span><b>{rain:.0f} mm</b></div>'
                  f'<div><span>{t("wa_need", n=len(CROPS))}</span><b>{TYPICAL_NEED:.0f} mm</b></div>'
                  f'<div><span>{t("wa_extra")}</span><b>{_num(max(0.0, TYPICAL_NEED - rain) * 10)} m³/ha</b></div></div>',
                unsafe_allow_html=True)
    with right:
        rows = []
        for r in sorted(ranked.to_dict("records"), key=lambda r: r["need"]):
            share = round(rain_share(rain, r["need"]))
            rows.append(f'<div class="ex-wrow"><div class="top">'
                        f'<span>{crop_icon(r["key"], 40)}<span class="crop-name" style="font-size:1.1rem">'
                        f'{escape(CROPS[r["key"]]["names"][lang()])}</span></span>'
                        f'<span class="note">{t("wa_needs", w=r["need"])}</span></div>'
                        + _split(share, thin=True)
                        + f'<div class="note" style="margin-top:8px">'
                          f'{t("wa_row", p=share, q=100 - share, i=_num(r["irrigation"]))}</div></div>')
        with st.container(border=True, key="card_ex_water_crops"):
            st.markdown(f'<div class="eyebrow">{t("wa_crops")}</div><div class="ex-wlist">' + "".join(rows) + "</div>",
                        unsafe_allow_html=True)
    st.caption(t("wa_note"))


def render():
    st.markdown(CSS, unsafe_allow_html=True)
    region = st.session_state.get("region")
    if st.session_state.get("ex_view") == "region" and region in REGIONS:
        _region_view(region)
    else:
        _map_view()
    ui.footer()
