"""Look and feel: colours, type, hover transitions, cards, charts and the footer."""
import base64
import math
from datetime import date
from html import escape
from pathlib import Path

import plotly.graph_objects as go
import streamlit as st

import icons
from core import CONTACT, doy_of, doy_to_date
from i18n import fmt_date, t, weekday

ASSETS = Path(__file__).resolve().parent / "assets"

# Photos the team supplies. Put the files in the assets folder with these names.
PHOTOS = {
    "hero": "hero.jpg",          # full-width field or valley at sunrise
    "wheat": "wheat.jpg",        # wheat field
    "cotton": "cotton.jpg",      # cotton plantation
    "farmer": "farmer.jpg",      # farmer working in the field
    "irrigation": "irrigation.jpg",  # irrigation channel or system
    "valley": "valley.jpg",      # mountains and valley
    "satellite": "satellite.jpg",    # satellite view of farmland
    "final": "final.jpg",        # wide landscape for the closing call-to-action
}

# Colours. The same meaning everywhere: forest/olive = safe, amber = watch, earth red = danger.
C = dict(forest="#1E3A2C", forest2="#2C4F3B", olive="#55622F", off="#F7F3EA", beige="#EAE0CB",
         sand="#D8C9A8", ink="#1D2620", muted="#5F6358", lime="#CFE37A", line="#E2D9C4",
         safe="#4F7A3A", watch="#C48A1E", danger="#B5483B", critical="#7E2424")
RISK_COLOR = {"low": C["safe"], "moderate": C["watch"], "high": "#B25A2B", "critical": C["critical"]}
RISK_KEY = {"low": "r_low", "moderate": "r_mod", "high": "r_high", "critical": "r_crit"}

CSS = f"""
<style>
@import url("https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@700;800&family=Inter:wght@400;500;600;700&display=swap");
:root {{ --forest:{C['forest']}; --olive:{C['olive']}; --off:{C['off']}; --beige:{C['beige']};
        --ink:{C['ink']}; --muted:{C['muted']}; --lime:{C['lime']}; --line:{C['line']}; }}
html, body, .stApp {{ font-family: "Inter", "Segoe UI", system-ui, sans-serif; color: var(--ink); }}
.stApp {{ background: var(--off); }}
.block-container {{ max-width: 1200px; padding-top: 1.2rem; padding-bottom: 2rem; }}
/* Hide the top-right toolbar buttons (Share, favourite, edit, GitHub, Deploy, the ⋮ menu). The page navigation lives in the same toolbar, so only these are hidden. */
.stDeployButton, [data-testid="stAppDeployButton"], [data-testid="stToolbarActions"], [data-testid="stToolbarActionButton"], [data-testid="stMainMenu"] {{ display: none !important; }}
h1, h2, h3, .serif {{ font-family: "Plus Jakarta Sans", Inter, sans-serif; letter-spacing: -0.01em; color: var(--ink); }}
h1 {{ font-size: clamp(2.2rem, 4.2vw, 3.4rem); line-height: 1.08; text-wrap: balance; }}
h2 {{ font-size: clamp(1.7rem, 2.8vw, 2.4rem); line-height: 1.15; text-wrap: balance; }}
h1, h2, h3 {{ font-family: "Plus Jakarta Sans", Inter, sans-serif !important; }}
h1, h2 {{ font-weight: 800 !important; }}
h3 {{ font-size: 1.35rem; font-weight: 700 !important; }}

/* ---------- short hover transitions only (no entrance animation on page redraw) */
.stButton > button, .stDownloadButton > button, .stFormSubmitButton > button {{
  transition: transform .2s ease, box-shadow .25s ease, background-color .25s ease, color .25s ease, border-color .25s ease; }}
.stButton > button:hover, .stDownloadButton > button:hover, .stFormSubmitButton > button:hover {{
  transform: translateY(-1px); box-shadow: 0 6px 16px rgba(30,58,44,.16); }}
.stButton > button:active, .stFormSubmitButton > button:active {{ transform: translateY(0); }}
[data-baseweb="tab"], [data-baseweb="select"] > div, [data-baseweb="input"], [data-testid="stNumberInput"] input {{
  transition: background-color .25s ease, border-color .25s ease, color .25s ease; }}
[data-testid="stPageLink-NavLink"], a[data-testid="stPageLink-NavLink"] {{ transition: color .2s ease, background-color .2s ease; }}

/* ---------- hero */
.hero {{ position: relative; overflow: hidden; border-radius: 26px; color: #F7F3EA; min-height: 540px;
        display: flex; align-items: flex-end; padding: clamp(28px, 5vw, 56px); background: var(--forest);
        background-size: cover; background-position: center; }}
.hero::before {{ content: ""; position: absolute; inset: 0; background: rgba(12, 25, 16, 0.48); }}
.hero-inner {{ position: relative; max-width: 780px; }}
.hero .eyebrow {{ color: var(--lime); }}
.hero h1 {{ color: #F7F3EA; font-size: clamp(2.6rem, 6vw, 4.6rem); margin: .3rem 0 .6rem; }}
.hero p {{ color: rgba(247,243,234,.9); font-size: 1.12rem; max-width: 620px; margin: 0 0 1.4rem; }}
.eyebrow {{ font-size: .78rem; font-weight: 500; letter-spacing: .16em; text-transform: uppercase; color: var(--olive); }}
.lead {{ font-size: 1.08rem; color: var(--muted); max-width: 68ch; margin: .4rem 0 0; }}
.pf-page-hero {{ position: relative; isolation: isolate; display: flex; align-items: flex-end; min-height: 248px;
  margin: 8px 0 28px; padding: clamp(24px,4vw,40px); overflow: hidden; border-radius: 8px;
  background-color: #1E3A2C; background-size: cover; background-position: center; color: #F7F3EA; }}
.pf-page-hero::before {{ content: ""; position: absolute; inset: 0; z-index: -1;
  background: linear-gradient(90deg, rgba(10,25,16,.88), rgba(10,25,16,.34) 72%, rgba(10,25,16,.12)); }}
.pf-page-hero .pf-page-hero__inner {{ max-width: 760px; }}
.pf-page-hero .eyebrow {{ color: #CFE37A; }}
.pf-page-hero h1 {{ color: #FFFFFF; font-size: clamp(2rem,4vw,3.2rem); margin: 8px 0 10px; }}
.pf-page-hero p {{ color: rgba(255,255,255,.88); max-width: 680px; font-size: 1rem; margin: 0; }}
.pf-page-hero--dark {{ min-height: 196px; margin: 0 0 24px; border: 1px solid rgba(155,175,197,.16); }}
.pf-page-hero--dark::before {{ background: linear-gradient(90deg, rgba(8,15,29,.94), rgba(8,15,29,.58) 70%, rgba(8,15,29,.34)); }}
.pf-page-hero--dark h1 {{ color: #F1F5FA; }}
.pf-page-hero--dark p {{ color: #9BAFC5; }}
@media (max-width: 640px) {{ .pf-page-hero {{ min-height: 220px; margin-bottom: 22px; }} }}

.note {{ font-size: .86rem; color: var(--muted); }}
.card-tile {{ background: #FFFDF8; border: 1px solid var(--line); border-radius: 18px; padding: 14px 16px; height: 100%; }}

/* ---------- top navigation (design guide): uppercase, bold, navy ink; current page underlined.
   The language switch sits on the right, so the menu is centred a little to the left of the page and gets
   more room than before. Long Uzbek and Russian names are shown in full: no ellipsis, and the menu wraps
   if it still cannot fit on one line. */
[data-testid="stHeader"] {{ position: relative; }}
[data-testid="stTopNav"] {{ position: absolute !important; top: 6px; left: calc(50% - 90px); transform: translateX(-50%); max-width: calc(100% - 200px);
  justify-content: center !important; flex-wrap: wrap; row-gap: 0; gap: clamp(8px, 1.2vw, 24px); }}
[data-testid="stTopNavLink"] {{ color: #1E3A2C !important; font-family: "Inter", sans-serif; font-weight: 700;
  font-size: clamp(.62rem, .85vw, .7rem); text-transform: uppercase;
  letter-spacing: .5px; text-decoration: none; padding: 6px 0; border-bottom: 2px solid transparent; background: none !important;
  transition: color .25s ease, border-color .25s ease; }}
[data-testid="stTopNavLink"] p {{ color: inherit !important; margin: 0; font-weight: 700; }}
/* Streamlit shortens long labels with an ellipsis. Show the whole name on visible links and in the "more" menu.
   Hidden copies of the links are only used to measure widths, so leave those untouched. */
[data-testid="stTopNav"] .rc-overflow-item:not([aria-hidden="true"]) [data-testid="stTopNavLink"],
[data-testid="stTopNav"] .rc-overflow-item:not([aria-hidden="true"]) [data-testid="stTopNavLink"] p,
[data-testid="stTopNav"] .rc-overflow-item:not([aria-hidden="true"]) .stMarkdownEllipsis,
[data-testid="stTopNavDropdownLink"] .stMarkdownEllipsis {{ white-space: normal !important; max-width: none !important;
  overflow: visible !important; text-overflow: clip !important; }}
[data-testid="stTopNavPopover"] {{ z-index: 999992 !important; width: max-content !important; max-width: min(90vw, 320px) !important; }}
[data-testid="stTopNavLink"]:hover {{ color: #1F5135 !important; border-bottom-color: #1F5135; }}
[data-testid="stTopNavLink"][aria-current="page"] {{ color: #1F5135 !important; border-bottom-color: #1F5135; }}

/* ---------- language switch: one rectangle split into three boxes, fixed in the top-right corner of the header.
   The chosen box is filled green. Hovering a box draws a line under its text.
   DOM (Streamlit 1.5x): radiogroup > div > label[data-testid=stRadioOption][data-selected] > div > (dot, stMarkdownContainer) */
.st-key-lang_pick {{ position: fixed; top: 14px; right: 16px; z-index: 999991; width: auto !important; }}
.st-key-lang_pick [data-testid="stWidgetLabel"] {{ display: none; }}
.st-key-lang_pick [role="radiogroup"] {{ display: inline-flex; flex-wrap: nowrap; gap: 0 !important; padding: 0 !important; min-height: 0 !important;
  background: #FFFFFF; border: 1px solid #D5DFE8; border-radius: 4px; overflow: hidden; }}
.st-key-lang_pick [role="radiogroup"] > div {{ margin: 0 !important; padding: 0 !important; border-left: 1px solid #D5DFE8; }}
.st-key-lang_pick [role="radiogroup"] > div:first-child {{ border-left: none; }}
.st-key-lang_pick [data-testid="stRadioOption"] {{ margin: 0 !important; padding: 0 16px !important; height: 32px; min-height: 0;
  display: flex; align-items: center; cursor: pointer; background: transparent; transition: background-color .25s ease; }}
.st-key-lang_pick [data-testid="stRadioOption"] > div {{ gap: 0 !important; padding: 0 !important; margin: 0 !important; }}
.st-key-lang_pick [data-testid="stRadioOption"] > div > div:not([data-testid="stMarkdownContainer"]) {{ display: none !important; }}
.st-key-lang_pick [data-testid="stRadioOption"] p {{ font-family: "Inter", sans-serif; font-weight: 600; font-size: .75rem;
  letter-spacing: 1px; line-height: 1; color: #1E3A2C; margin: 0; text-decoration: underline 2px transparent;
  text-underline-offset: 6px; transition: color .25s ease, text-decoration-color .25s ease; }}
.st-key-lang_pick [data-testid="stRadioOption"]:hover p {{ text-decoration-color: #1F5135; }}
.st-key-lang_pick [data-testid="stRadioOption"][data-selected="true"] {{ background: #1F5135; }}
.st-key-lang_pick [data-testid="stRadioOption"][data-selected="true"] p {{ color: #FFFFFF; }}
.st-key-lang_pick [data-testid="stRadioOption"][data-selected="true"]:hover p {{ text-decoration-color: #FFFFFF; }}
.st-key-lang_pick [data-testid="stRadioOption"]:has(input:focus-visible) {{ outline: 2px solid #1F5135; outline-offset: -2px; }}

/* ---------- navigation buttons (st.page_link inside keyed containers) */
/* ---------- buttons (design guide): primary solid navy, secondary white with a navy-ink text and light border */
[class*="st-key-cta_primary"] a, [class*="st-key-cta_nav"] a, [class*="st-key-hero_cta"] a, [class*="st-key-final_cta"] a {{
  display: inline-flex; align-items: center; justify-content: center; min-width: 200px; box-sizing: border-box;
  background: #1F5135 !important; color: #FFFFFF !important; border: 1px solid #1F5135; border-radius: 4px;
  padding: 12px 24px; font-family: "Inter", sans-serif; font-weight: 600; font-size: .95rem; text-decoration: none;
  transition: background-color .25s ease, border-color .25s ease, transform .2s ease; }}
[class*="st-key-cta_primary"] a *, [class*="st-key-cta_nav"] a *, [class*="st-key-hero_cta"] a *, [class*="st-key-final_cta"] a * {{ color: #FFFFFF !important; margin: 0; }}
[class*="st-key-cta_primary"] a:hover, [class*="st-key-cta_nav"] a:hover, [class*="st-key-hero_cta"] a:hover, [class*="st-key-final_cta"] a:hover {{
  background: #173F29 !important; border-color: #173F29; transform: translateY(-1px); }}
[class*="st-key-cta_ghost"] a, [class*="st-key-hero_link"] a {{
  display: inline-flex; align-items: center; justify-content: center; min-width: 200px; box-sizing: border-box;
  background: #FFFFFF !important; color: #1E3A2C !important; border: 1px solid #D5DFE8; border-radius: 4px;
  padding: 12px 24px; font-family: "Inter", sans-serif; font-weight: 600; font-size: .95rem; text-decoration: none;
  transition: border-color .25s ease, transform .2s ease; }}
[class*="st-key-cta_ghost"] a *, [class*="st-key-hero_link"] a * {{ color: #1E3A2C !important; margin: 0; }}
[class*="st-key-cta_ghost"] a:hover, [class*="st-key-hero_link"] a:hover {{ border-color: #1E3A2C; transform: translateY(-1px); }}
.cta-row {{ display: flex; gap: 12px; flex-wrap: wrap; }}

/* ---------- section scaffolding and cards */
.section {{ padding: clamp(40px, 6vw, 72px) 0 8px; }}
[class*="st-key-card"] {{ background: #FFFDF8 !important; border: 1px solid var(--line) !important; border-radius: 18px !important;
        transition: transform .35s ease; }}
[class*="st-key-card"]:hover {{ transform: translateY(-2px); }}
.photo {{ border-radius: 6px; min-height: 220px; background-size: cover; background-position: center;
        background-color: var(--forest2); position: relative; overflow: hidden; }}
.photo::after {{ content: ""; position: absolute; inset: 0; background: linear-gradient(180deg, transparent 40%, rgba(14,28,20,.55)); }}
.photo span {{ position: absolute; left: 16px; bottom: 14px; z-index: 1; color: #F7F3EA; font-weight: 600; font-size: .95rem; }}
.stat {{ font-family: "Plus Jakarta Sans", Inter, sans-serif; font-size: 2.6rem; font-weight: 700; color: var(--forest); line-height: 1; }}
.stat-label {{ color: var(--muted); font-size: .92rem; margin-top: .4rem; }}
.step {{ padding: 22px 22px 20px; height: 100%; }}
.step .num {{ font-family: "Plus Jakarta Sans", Inter, sans-serif; font-size: 2.2rem; color: var(--olive); font-weight: 500; }}
.step h3 {{ font-size: 1.15rem; margin: .35rem 0 .4rem; }}
.step p {{ color: var(--muted); font-size: .95rem; margin: 0; }}
.chip {{ display: inline-block; font-size: .78rem; font-weight: 700; letter-spacing: .04em; text-transform: uppercase;
        padding: .22rem .6rem; border-radius: 999px; color: #fff; background: var(--c); }}
.level-bar {{ height: 8px; border-radius: 99px; background: #ECE5D3; overflow: hidden; margin-top: 6px; }}
.level-fill {{ height: 100%; border-radius: 99px; background: var(--c); }}
.banner {{ border-radius: 18px; padding: 18px 20px; display: flex; gap: 16px; align-items: center; border: 1px solid; }}
.banner .icon {{ font-size: 2.2rem; line-height: 1; }}
.banner .t {{ font-family: "Plus Jakarta Sans", Inter, sans-serif; font-weight: 700; font-size: 1.3rem; }}
.banner .m {{ margin-top: 2px; font-size: .98rem; }}
.b-green {{ background: #EAF0E2; border-color: #C5D6B2; color: #2F4A22; }}
.b-yellow {{ background: #FBF0D9; border-color: #E9D09A; color: #5C420C; }}
.b-red {{ background: #F8E3DE; border-color: #E7B5AA; color: #7A2A1E; }}
.b-off {{ background: #ECEFF1; border-color: #CFD8DC; color: #35434B; }}
.demo {{ display: inline-block; font-size: .72rem; font-weight: 700; letter-spacing: .08em; text-transform: uppercase;
        padding: .2rem .55rem; border-radius: 6px; background: #E9DFC9; color: #5C4A1C; margin-left: 8px; vertical-align: 3px; }}
.crop-name {{ font-family: "Plus Jakarta Sans", Inter, sans-serif; font-size: 1.4rem; font-weight: 700; }}
.facts div {{ display: flex; justify-content: space-between; gap: 10px; padding: 7px 0; border-top: 1px dashed var(--line);
        color: var(--muted); font-size: .92rem; }}
.facts b {{ color: var(--ink); text-align: right; }}
.facts div.block {{ display: block; }}
.facts div.block b {{ display: block; text-align: left; margin-top: 2px; }}
.bar-row {{ margin-top: 10px; }}
.bar-top {{ display: flex; justify-content: space-between; font-size: .88rem; color: var(--muted); }}
.bar-top b {{ color: var(--ink); }}
.track {{ height: 8px; background: #ECE5D3; border-radius: 99px; margin-top: 4px; overflow: hidden; }}
.fill {{ height: 100%; border-radius: 99px; }}
.foot {{ margin-top: 56px; padding: 36px 0 12px; border-top: 1px solid var(--line); color: var(--muted); font-size: .92rem; }}
.foot h4 {{ font-family: "Inter", sans-serif; font-size: .78rem; letter-spacing: .14em; text-transform: uppercase; color: var(--olive); margin: 0 0 .5rem; }}
.foot p {{ margin: 0; }}

/* ---------- tabs and widgets */
.stTabs [data-baseweb="tab-list"] {{ gap: 6px; background: #FFFDF8; padding: 6px; border-radius: 14px; border: 1px solid var(--line); }}
.stTabs [data-baseweb="tab"] {{ padding: 8px 16px; border-radius: 10px; height: auto; }}
.stTabs [data-baseweb="tab"] p {{ font-weight: 600; font-size: .98rem; }}
.stTabs [aria-selected="true"] {{ background: var(--forest) !important; }}
.stTabs [aria-selected="true"] p {{ color: #F7F3EA !important; }}
.stTabs [data-baseweb="tab-highlight"], .stTabs [data-baseweb="tab-border"] {{ display: none; }}
label, .stSelectbox label, .stNumberInput label, .stRadio label {{ font-weight: 600 !important; }}

/* ---------- dropdowns (every st.selectbox on the site). One surface: the arrow sits inside the field, drawn as the
   Lucide chevron-down. The colours are variables, so a page can recolour every dropdown at once
   (the satellite dashboard sets dark values). Streamlit 1.5x+ DOM: .react-aria-ComboBox > [role=group] > input + button */
:root {{ --sel-bg: #FFFFFF; --sel-text: #1D2620; --sel-border: #D5DFE8; --sel-border-hover: #9AAA9F; --sel-focus: #1F5135;
        --sel-ring: rgba(31, 81, 53, .16); --sel-icon: #1E3A2C; --sel-menu-bg: #FFFFFF; --sel-option-hover: #F1ECE0;
        --sel-option-text: #1D2620; --sel-option-selected: #1F5135; }}
[data-testid="stSelectbox"] .react-aria-ComboBox > [role="group"] {{ position: relative; display: flex; align-items: center;
  box-sizing: border-box; height: 40px; min-height: 40px; padding: 0; background: var(--sel-bg) !important;
  border: 1px solid var(--sel-border) !important; border-radius: 4px; overflow: hidden;
  transition: border-color .2s ease, box-shadow .2s ease, background-color .2s ease; }}
[data-testid="stSelectbox"] .react-aria-ComboBox > [role="group"]:hover {{ border-color: var(--sel-border-hover) !important; }}
[data-testid="stSelectbox"] .react-aria-ComboBox > [role="group"]:focus-within {{ border-color: var(--sel-focus) !important;
  box-shadow: 0 0 0 3px var(--sel-ring); }}
[data-testid="stSelectbox"] input[role="combobox"] {{ flex: 1 1 auto; min-width: 0; height: 100%; margin: 0; border: 0 !important;
  background: transparent !important; color: var(--sel-text) !important; -webkit-text-fill-color: var(--sel-text);
  font-family: "Inter", sans-serif; font-size: .9rem; font-weight: 500; padding: 0 40px 0 12px !important;
  text-overflow: ellipsis; cursor: pointer; outline: none; }}
[data-testid="stSelectbox"] button[aria-haspopup="listbox"] {{ position: absolute; top: 0; right: 0; bottom: 0; width: 40px;
  margin: 0; padding: 0; display: flex; align-items: center; justify-content: center; border: 0 !important;
  border-radius: 0; background: transparent !important; color: var(--sel-icon) !important; cursor: pointer; }}
[data-testid="stSelectbox"] button[aria-haspopup="listbox"] svg {{ display: none; }}
[data-testid="stSelectbox"] button[aria-haspopup="listbox"]::after {{ content: ""; width: 16px; height: 16px;
  background-color: currentColor; -webkit-mask: {icons.mask("chevron-down")} center / 16px no-repeat;
  mask: {icons.mask("chevron-down")} center / 16px no-repeat; transition: transform .2s ease; }}
[data-testid="stSelectbox"] button[aria-expanded="true"]::after {{ transform: rotate(180deg); }}
[data-testid="stSelectbox"]:has([aria-disabled="true"], input:disabled) .react-aria-ComboBox > [role="group"] {{ opacity: .55; }}
/* the open list */
[data-testid="stSelectboxVirtualDropdown"] {{ background: var(--sel-menu-bg) !important; border: 1px solid var(--sel-border) !important;
  border-radius: 4px !important; }}
[data-testid="stSelectboxVirtualDropdown"] [role="listbox"] {{ background: transparent !important; padding: 4px 0; }}
[data-testid="stSelectboxVirtualDropdown"] [role="option"] {{ background: transparent !important; color: var(--sel-option-text) !important;
  font-family: "Inter", sans-serif; font-size: .9rem; cursor: pointer; }}
[data-testid="stSelectboxVirtualDropdown"] [role="option"] * {{ color: inherit !important; background: transparent !important; }}
[data-testid="stSelectboxVirtualDropdown"] [role="option"][data-focused="true"],
[data-testid="stSelectboxVirtualDropdown"] [role="option"]:hover {{ background: var(--sel-option-hover) !important; }}
[data-testid="stSelectboxVirtualDropdown"] [role="option"][data-selected="true"] {{ color: var(--sel-option-selected) !important; font-weight: 600; }}

@media (max-width: 800px) {{
  .hero {{ min-height: 460px; background-position: 62% center; }}
  .block-container {{ padding-left: 16px; padding-right: 16px; }}
}}
</style>
"""


def inject_css():
    st.markdown(CSS, unsafe_allow_html=True)


def brand_logo():
    """Place the Plant Frost wordmark at the upper-left of every page."""
    logo = ASSETS / "plant-frost-logo.svg"
    if not logo.exists():
        return
    encoded = base64.b64encode(logo.read_bytes()).decode("ascii")
    uri = f"data:image/svg+xml;base64,{encoded}"
    st.markdown(
        f'<style>'
        f'.pf-brand-logo{{position:fixed;top:10px;left:20px;z-index:999990;display:block;width:205px;'
        f'height:auto;line-height:0}}'
        f'.pf-brand-logo img{{display:block;width:100%;height:auto}}'
        f'@media(max-width:800px){{.pf-brand-logo{{top:9px;left:12px;width:142px}}'
        f'[data-testid="stTopNav"]{{left:50%!important;max-width:calc(100% - 300px)!important}}}}'
        f'@media(max-width:520px){{.pf-brand-logo{{width:112px}}'
        f'[data-testid="stTopNav"]{{max-width:calc(100% - 250px)!important;gap:6px!important}}}}'
        f'</style>'
        f'<a class="pf-brand-logo" href="/" aria-label="Plant Frost home">'
        f'<img src="{uri}" alt="Plant Frost"></a>',
        unsafe_allow_html=True,
    )


def photo_uri(key):
    """Base64 data URI for a supplied photo, or None if the file is not there yet."""
    path = ASSETS / PHOTOS[key]
    if not path.exists():
        return None
    return _encode(str(path), path.stat().st_mtime)


@st.cache_data(show_spinner=False)
def _encode(path, _mtime):
    mime = "image/png" if path.lower().endswith(".png") else "image/jpeg"
    with open(path, "rb") as f:
        return f"data:{mime};base64," + base64.b64encode(f.read()).decode()


def bg_style(key, fallback=C["forest"]):
    """CSS background for a photo block. Without a photo, a flat forest colour with faint contour lines."""
    uri = photo_uri(key)
    if uri:
        return f"background-image:url('{uri}');"
    svg = ("<svg xmlns='http://www.w3.org/2000/svg' width='600' height='400'>"
           "<g fill='none' stroke='#F7F3EA' stroke-opacity='0.07' stroke-width='1.2'>"
           + "".join(f"<path d='M-20 {y} C 120 {y-60}, 260 {y+60}, 620 {y-10}'/>" for y in range(-10, 420, 34))
           + "</g></svg>")
    enc = base64.b64encode(svg.encode()).decode()
    return f"background-color:{fallback};background-image:url('data:image/svg+xml;base64,{enc}');"



def page_hero(title, subtitle="", photo="valley", *, dark=False):
    """Consistent photo-led header for secondary pages; falls back gracefully if an asset is absent."""
    uri = photo_uri(photo)
    style = f"background-image:url('{uri}');" if uri else ""
    variant = " pf-page-hero--dark" if dark else ""
    sub = f'<p>{escape(subtitle)}</p>' if subtitle else ""
    st.markdown(
        f'<section class="pf-page-hero{variant}" style="{style}"><div class="pf-page-hero__inner">'
        f'<div class="eyebrow">PLANT + FROST · {escape(t("brand_sub"))}</div>'
        f'<h1>{escape(title)}</h1>{sub}</div></section>',
        unsafe_allow_html=True,
    )


def photo_panel(photo, label="", height=180):
    """Small editorial image panel using a repository asset."""
    uri = photo_uri(photo)
    if not uri:
        return
    st.markdown(
        f'<div style="height:{int(height)}px;border-radius:6px;overflow:hidden;position:relative;'
        f'background:#1E3A2C url(\'{uri}\') center/cover no-repeat">'
        f'<div style="position:absolute;inset:0;background:linear-gradient(0deg,rgba(12,25,16,.62),transparent 68%)"></div>'
        f'<div style="position:absolute;left:16px;bottom:14px;color:#fff;font-weight:700">{escape(label)}</div></div>',
        unsafe_allow_html=True,
    )


def section_head(eyebrow, title, lead=None):
    lead_html = f'<p class="lead">{escape(lead)}</p>' if lead else ""
    st.markdown(f'<div class="section"><div class="eyebrow">{escape(eyebrow)}</div>'
                f'<h2 style="margin:.35rem 0 0">{escape(title)}</h2>{lead_html}</div>', unsafe_allow_html=True)


def score_color(v):
    return C["safe"] if v >= 75 else C["watch"] if v >= 50 else "#B25A2B"


def circle(score, size=104, stroke=9):
    """Circular suitability meter as inline SVG."""
    r = (size - stroke) / 2
    circ = 2 * math.pi * r
    frac = max(0.0, min(100.0, score)) / 100
    off = circ * (1 - frac)
    col = score_color(score)
    cx = size / 2
    return (f'<svg width="{size}" height="{size}" viewBox="0 0 {size} {size}" role="img" '
            f'aria-label="{score:.0f} / 100">'
            f'<circle cx="{cx}" cy="{cx}" r="{r:.1f}" fill="none" stroke="#ECE5D3" stroke-width="{stroke}"/>'
            f'<circle cx="{cx}" cy="{cx}" r="{r:.1f}" fill="none" stroke="{col}" stroke-width="{stroke}" '
            f'stroke-linecap="round" stroke-dasharray="{circ:.1f}" stroke-dashoffset="{off:.1f}" '
            f'transform="rotate(-90 {cx} {cx})"/>'
            f'<text x="50%" y="50%" text-anchor="middle" dominant-baseline="central" font-size="{size*0.24:.0f}" '
            f'font-weight="700" font-family="Plus Jakarta Sans, Inter, sans-serif" fill="{C["ink"]}">{score:.0f}</text></svg>')


def risk_chip(level):
    return f'<span class="chip" style="--c:{RISK_COLOR[level]}">{escape(t(RISK_KEY[level]))}</span>'


def level_bar(level):
    width = {"low": 25, "moderate": 50, "high": 75, "critical": 100}[level]
    return (f'<div class="level-bar"><div class="level-fill" style="--c:{RISK_COLOR[level]};'
            f'width:{width}%"></div></div>')


def banner(level, low, day, crop_name, ft):
    """Big status card for frost. level: green / yellow / red / off."""
    icon = {"green": "✅", "yellow": "⚠️", "red": "❄️", "off": "🌙"}[level]
    box = {"green": "b-green", "yellow": "b-yellow", "red": "b-red", "off": "b-off"}[level]
    msg = t(level, m=f"{low:.1f}", d=day, c=crop_name, t=ft)
    return (f'<div class="banner {box}"><div class="icon">{icon}</div><div>'
            f'<div class="t">{escape(t(level + "_t"))}</div><div class="m">{escape(msg)}</div></div></div>')


def tile(label, value, sub=""):
    return (f'<div class="card-tile"><div class="note">{escape(label)}</div>'
            f'<div class="serif" style="font-size:1.9rem;font-weight:700;margin-top:2px">{escape(value)}</div>'
            f'<div class="note">{escape(sub)}&nbsp;</div></div>')


def night_strip(fc, ft):
    cells = []
    for _, r in fc.iterrows():
        c = score_color_temp(r.tmin, ft)
        cells.append(f'<div style="background:#FFFDF8;border:1px solid {C["line"]};border-top:6px solid {c};'
                     f'border-radius:16px;padding:12px 6px 10px;text-align:center">'
                     f'<div style="font-weight:700">{weekday(r.date)}</div>'
                     f'<div class="note">{fmt_date(r.date)}</div>'
                     f'<div class="serif" style="font-size:1.6rem;font-weight:700;color:{c};margin-top:6px">{r.tmin:.0f}°</div>'
                     f'<div class="note">☀️ {r.tmax:.0f}°</div></div>')
    return ('<div style="display:grid;grid-template-columns:repeat(7,minmax(0,1fr));gap:10px">'
            + "".join(cells) + "</div>")


def score_color_temp(temp, ft):
    if temp <= ft:
        return C["danger"]
    if temp <= ft + 2:
        return C["watch"]
    return C["safe"]


def legend():
    return (f'<div class="note" style="display:flex;gap:18px;flex-wrap:wrap;margin:8px 0 0">'
            f'<span><i style="display:inline-block;width:10px;height:10px;border-radius:50%;background:{C["safe"]};margin-right:6px"></i>{escape(t("lg_safe"))}</span>'
            f'<span><i style="display:inline-block;width:10px;height:10px;border-radius:50%;background:{C["watch"]};margin-right:6px"></i>{escape(t("lg_watch"))}</span>'
            f'<span><i style="display:inline-block;width:10px;height:10px;border-radius:50%;background:{C["danger"]};margin-right:6px"></i>{escape(t("lg_danger"))}</span></div>')


def bar(label, value):
    col = score_color(value)
    return (f'<div class="bar-row"><div class="bar-top"><span>{escape(label)}</span><b>{value:.0f}</b></div>'
            f'<div class="track"><div class="fill" style="width:{value:.0f}%;background:{col}"></div></div></div>')


def stars(n):
    return (f'<span style="color:{C["watch"]}">{"★" * n}</span>'
            f'<span style="color:#CFC6B0">{"★" * (5 - n)}</span>')


# ---------------------------------------------------------------- charts
def _style(fig, height):
    fig.update_layout(
        height=height, margin=dict(l=8, r=8, t=16, b=8), showlegend=False,
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Inter, sans-serif", size=14, color=C["ink"]),
        hoverlabel=dict(bgcolor="white", font_size=14),
    )
    fig.update_xaxes(gridcolor="#E6DFCC", zeroline=False, showline=False, fixedrange=True)
    fig.update_yaxes(gridcolor="#E6DFCC", zeroline=False, showline=False, fixedrange=True)
    return fig


def forecast_chart(fc, ft, crop_name):
    """Each day: a bar from the night low to the day high, a dot at the night low.
    Coloured zones show where the crop is in danger, so no legend is needed to read it."""
    labels = [f"<b>{weekday(d)}</b><br>{fmt_date(d)}" for d in fc.date]
    lo = min(float(fc.tmin.min()), ft) - 4
    hi = float(fc.tmax.max()) + 4
    colors = [score_color_temp(v, ft) for v in fc.tmin]
    fig = go.Figure()
    fig.add_hrect(y0=lo, y1=ft, fillcolor=C["danger"], opacity=0.10, line_width=0, layer="below")
    fig.add_hrect(y0=ft, y1=ft + 2, fillcolor=C["watch"], opacity=0.14, line_width=0, layer="below")
    fig.add_trace(go.Bar(x=labels, y=fc.tmax - fc.tmin, base=fc.tmin, width=0.36,
                         marker=dict(color="#CBD3C0", cornerradius=10), hoverinfo="skip"))
    fig.add_trace(go.Scatter(x=labels, y=fc.tmax, mode="text", text=[f"☀️ {v:.0f}°" for v in fc.tmax],
                             textposition="top center", textfont=dict(color=C["muted"], size=13), hoverinfo="skip"))
    fig.add_trace(go.Scatter(
        x=labels, y=fc.tmin, mode="markers+text", customdata=fc.tmax,
        marker=dict(size=20, color=colors, line=dict(color="white", width=3)),
        text=[f"<b>{v:.1f}°</b>" for v in fc.tmin], textposition="bottom center",
        textfont=dict(size=15, color=colors),
        hovertemplate="🌙 %{y:.1f}°C   ☀️ %{customdata:.1f}°C<extra></extra>"))
    fig.add_hline(y=ft, line=dict(color=C["danger"], width=2),
                  annotation=dict(text=f"<b>❄ {escape(t('dmg_label', c=crop_name, t=ft))}</b>",
                                  font=dict(color=C["danger"], size=13), bgcolor="rgba(255,255,255,.85)"),
                  annotation_position="bottom right")
    fig.update_yaxes(range=[lo, hi], ticksuffix="°")
    return _style(fig, 400)


def _doy_ticks(lo, hi):
    vals = []
    for m in range(1, 13):
        for d in (1, 15):
            v = doy_of(date(2023, m, d))
            if lo <= v <= hi:
                vals.append(v)
    return vals, [doy_text(v) for v in vals]


def doy_text(doy):
    return fmt_date(doy_to_date(doy)) if doy > 0 else "-"


def history_chart(doys, chk, crop_name):
    """One dot per year. Above the dashed line = frost came when the crop was already sensitive."""
    had = doys[doys > 0]
    pts = list(had.values) + [chk]
    lo, hi = min(pts) - 14, max(pts) + 14
    fig = go.Figure()
    fig.add_hrect(y0=chk, y1=hi, fillcolor=C["danger"], opacity=0.08, line_width=0, layer="below",
                  annotation=dict(text=f"<b>{escape(t('zone_bad'))}</b>", font=dict(color=C["danger"], size=13)),
                  annotation_position="top left")
    fig.add_hrect(y0=lo, y1=chk, fillcolor=C["safe"], opacity=0.08, line_width=0, layer="below",
                  annotation=dict(text=f"<b>{escape(t('zone_ok'))}</b>", font=dict(color=C["safe"], size=13)),
                  annotation_position="bottom left")
    fig.add_hline(y=chk, line=dict(color=C["ink"], width=1.5, dash="dash"),
                  annotation=dict(text=escape(t("sens_label", c=crop_name, d=doy_text(chk))),
                                  font=dict(color=C["ink"], size=13), bgcolor="rgba(255,255,255,.85)"),
                  annotation_position="top right")
    colors = [C["danger"] if v > chk else C["safe"] for v in had.values]
    fig.add_trace(go.Scatter(
        x=list(had.index), y=list(had.values), mode="markers",
        marker=dict(size=18, color=colors, line=dict(color="white", width=3)),
        text=[doy_text(v) for v in had.values], hovertemplate="%{x}: %{text}<extra></extra>"))
    none = [y for y, v in doys.items() if v == 0]
    if none:
        fig.add_trace(go.Scatter(
            x=none, y=[lo + 4] * len(none), mode="markers",
            marker=dict(size=14, color="white", line=dict(color=C["safe"], width=2)),
            hovertemplate="%{x}: " + t("no_frost_year") + "<extra></extra>"))
    vals, txt = _doy_ticks(lo, hi)
    fig.update_yaxes(range=[lo, hi], tickvals=vals, ticktext=txt)
    fig.update_xaxes(dtick=1, showgrid=False)
    return _style(fig, 380)


def ranking_chart(ranked):
    names = [t_name for t_name in ranked["name"]]
    colors = [C["safe"] if i < 3 else "#C9CFBE" for i in range(len(ranked))]
    fig = go.Figure(go.Bar(
        x=ranked["final"], y=names, orientation="h", marker=dict(color=colors, cornerradius=8),
        text=[f"<b>{v:.0f}</b>" for v in ranked["final"]], textposition="outside", textfont=dict(size=14),
        hovertemplate="%{y}: %{x:.0f}/100<extra></extra>"))
    fig.update_xaxes(range=[0, 108], showgrid=False, showticklabels=False)
    fig.update_yaxes(autorange="reversed", showgrid=False)
    return _style(fig, max(260, 46 * len(names)))


def factors_chart(ranked):
    """Colour table: every crop against every factor. Red cells are the weak points."""
    names = list(ranked["name"])
    z = ranked[["frost", "heat", "water", "salt"]].values
    fig = go.Figure(go.Heatmap(
        z=z, x=[t("s_frost"), t("s_heat"), t("s_water"), t("s_salt")], y=names,
        zmin=0, zmax=100, xgap=4, ygap=4, showscale=False,
        colorscale=[[0, C["danger"]], [0.5, C["watch"]], [0.75, "#A9C079"], [1, C["safe"]]],
        text=z.round(0).astype(int), texttemplate="<b>%{text}</b>", textfont=dict(color="white", size=14),
        hovertemplate="%{y} · %{x}: %{z:.0f}/100<extra></extra>"))
    fig.update_xaxes(side="top", showgrid=False)
    fig.update_yaxes(autorange="reversed", showgrid=False)
    return _style(fig, max(260, 46 * len(names)))


# ---------------------------------------------------------------- footer
def footer():
    contact = [f"✉ {CONTACT['email']}" if CONTACT["email"] else "", f"Telegram: {CONTACT['telegram']}" if CONTACT["telegram"] else "",
               f"☎ {CONTACT['phone']}" if CONTACT["phone"] else ""]
    contact = [c for c in contact if c]
    contact_html = "<br>".join(escape(c) for c in contact) if contact else escape(t("foot_contact_todo"))
    st.markdown(
        f'<div class="foot"><div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:28px">'
        f'<div><h4>Plant + Frost</h4><p>{escape(t("foot_about_t"))}</p></div>'
        f'<div><h4>{escape(t("foot_tech"))}</h4><p>{escape(t("foot_tech_t"))}</p></div>'
        f'<div><h4>{escape(t("foot_data"))}</h4><p>{escape(t("foot_data_t"))}</p></div>'
        f'<div><h4>{escape(t("foot_contact"))}</h4><p>{contact_html}</p></div></div>'
        f'<p style="margin-top:26px;font-size:.85rem">{escape(t("foot_rights"))}</p></div>',
        unsafe_allow_html=True)


def pick_region(key, label):
    """Region dropdown shared across pages through st.session_state['region']."""
    from core import REGIONS
    from i18n import region_name
    names = list(REGIONS)
    current = st.session_state.get("region", "Fergana")
    idx = names.index(current) if current in names else names.index("Fergana")
    choice = st.selectbox(label, names, index=idx, key=key, format_func=region_name)
    st.session_state["region"] = choice
    return choice


def pick_crop(key, label):
    from core import CROPS
    from i18n import lang as _lang
    keys = list(CROPS)
    current = st.session_state.get("crop", "apricot")
    idx = keys.index(current) if current in keys else keys.index("apricot")
    choice = st.selectbox(label, keys, index=idx, key=key, format_func=lambda k: CROPS[k]["names"][_lang()])
    st.session_state["crop"] = choice
    return choice
