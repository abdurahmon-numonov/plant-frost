"""Satellite Monitoring: a dark dashboard on real Sentinel-2 observations.

Layout: a light section list on the left; on the right the page header, the filters, a statistics row and the map
with its layer rail, then the field facts, the historical comparison and, in Crop Health, the analysis.
Content sits on the page background. Lines and whitespace separate sections; boxes are kept for things that need a
frame (the map, inputs). Design rules: DESIGN.md, section 7a.
"""
import json
from datetime import date, timedelta
from html import escape

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from streamlit_folium import st_folium

import icons
import ui
from core import CROPS, REGIONS
from i18n import fmt_date, lang, t
from satellite import analysis as A
from satellite import fields as F
from satellite import indices as IX
from satellite import mapview as MV
from satellite import observations as O
from satellite import sentinel as S
from satellite import service as SV

SECTIONS = ["overview", "fields", "monitor", "health", "soil", "alerts", "reports", "settings"]
ICON = {"overview": "layout-dashboard", "fields": "map", "monitor": "satellite", "health": "sprout",
        "soil": "shovel", "alerts": "triangle-alert", "reports": "file-text", "settings": "settings"}  # Lucide names
WINDOWS = [60, 90, 180]
LAYER_DEFAULTS = {"true": False, "ndvi": True, "ndre": False, "savi": False, "bound": True}
CAT_COLOR = {"very_low": "#A50026", "low": "#E8653C", "medium": "#F3D27A", "high": "#2F8A4A"}
CAT_KEY = {"very_low": "sx_vlow", "low": "sx_low", "medium": "sx_med", "high": "sx_high"}
LEVEL_KEY = {"low": "r_low", "moderate": "r_mod", "high": "r_high"}
LEVEL_COLOR = {"low": "#A5D64A", "moderate": "#E3A548", "high": "#E26B5A"}
MAP_HEIGHT = 640

# Colour tokens of the dashboard (also used by the chart and the NDVI gauge, which cannot read CSS variables).
TOK = dict(bg="#080F1D", text="#F1F5FA", muted="#9BAFC5", faint="#71859D", accent="#A5D64A",
           line="rgba(155,175,197,0.14)", grid="rgba(155,175,197,0.10)")

_CSS = """
<style>
@keyframes satFade { from { opacity: 0; } to { opacity: 1; } }

/* ---------- tokens. Set on body so the dropdown lists, which open outside the app, get them too. */
body:has(.st-key-sat_root) {
  --sx-bg: #080F1D; --sx-surface: #0B1424; --sx-hover: #101B2E; --sx-text: #F1F5FA; --sx-muted: #9BAFC5;
  --sx-faint: #71859D; --sx-accent: #A5D64A; --sx-accent-ink: #0A1426; --sx-line: rgba(155, 175, 197, .14);
  --sx-line-strong: rgba(155, 175, 197, .28); --sx-warn: #E3A548;
  --sel-bg: #0B1424; --sel-text: #F1F5FA; --sel-border: rgba(155, 175, 197, .28); --sel-border-hover: rgba(155, 175, 197, .5);
  --sel-focus: #A5D64A; --sel-ring: rgba(165, 214, 74, .18); --sel-icon: #9BAFC5; --sel-menu-bg: #0D1729;
  --sel-option-hover: #13203A; --sel-option-text: #F1F5FA; --sel-option-selected: #A5D64A;
  background: #080F1D; }

/* ---------- page: the dashboard fills the screen. No framed box; the top navigation sits on the same background. */
.stApp:has(.st-key-sat_root) { background: var(--sx-bg); }
.stApp:has(.st-key-sat_root) [data-testid="stHeader"] { background: transparent; }
.block-container:has(.st-key-sat_root) { max-width: 1600px !important; padding-left: 40px; padding-right: 40px; }
.st-key-sat_root { color: var(--sx-text); animation: satFade .5s ease both; }
.stApp:has(.st-key-sat_root) [data-testid="stTopNavLink"] { color: var(--sx-muted) !important; }
.stApp:has(.st-key-sat_root) [data-testid="stTopNavLink"] * { color: inherit !important; }
.stApp:has(.st-key-sat_root) [data-testid="stTopNavLink"]:hover,
.stApp:has(.st-key-sat_root) [data-testid="stTopNavLink"][aria-current="page"] { color: var(--sx-text) !important; border-bottom-color: var(--sx-accent); }
/* the "N more" menu on narrower screens and the menu button on phones */
.stApp:has(.st-key-sat_root) :is([data-testid="stTopNavSection"], [data-testid="stExpandSidebarButton"]),
.stApp:has(.st-key-sat_root) :is([data-testid="stTopNavSection"], [data-testid="stExpandSidebarButton"]) * { color: var(--sx-muted) !important; }
.stApp:has(.st-key-sat_root) .st-key-lang_pick [role="radiogroup"] { background: transparent; border-color: var(--sx-line-strong); }
.stApp:has(.st-key-sat_root) .st-key-lang_pick [role="radiogroup"] > div { border-left-color: var(--sx-line-strong); }
.stApp:has(.st-key-sat_root) .st-key-lang_pick [data-testid="stRadioOption"] p { color: var(--sx-muted); }
.stApp:has(.st-key-sat_root) .st-key-lang_pick [data-testid="stRadioOption"]:hover p { text-decoration-color: var(--sx-accent); }
.stApp:has(.st-key-sat_root) .st-key-lang_pick [data-testid="stRadioOption"][data-selected="true"] { background: var(--sx-accent); }
.stApp:has(.st-key-sat_root) .st-key-lang_pick [data-testid="stRadioOption"][data-selected="true"] p { color: var(--sx-accent-ink); }
.stApp:has(.st-key-sat_root) .st-key-lang_pick [data-testid="stRadioOption"][data-selected="true"]:hover p { text-decoration-color: var(--sx-accent-ink); }
.stApp:has(.st-key-sat_root) .st-key-lang_pick [data-testid="stRadioOption"]:has(input:focus-visible) { outline-color: var(--sx-accent); }

/* ---------- type: Inter for text, Plus Jakarta Sans for headings and key numbers */
.st-key-sat_root :is(p, li, label, input, textarea, button, small, td, th, dt, dd, span:not([data-testid="stIconMaterial"])) { font-family: "Inter", sans-serif; }
.st-key-sat_root p, .st-key-sat_root li { color: var(--sx-muted); }
.st-key-sat_root :is(h1, h2, h3, h4) { color: var(--sx-text); font-family: "Plus Jakarta Sans", Inter, sans-serif !important; letter-spacing: -0.01em; }
.st-key-sat_root .sx-title { font-size: 2rem; font-weight: 800 !important; line-height: 1.15; margin: 0; padding: 0; }
.st-key-sat_root .sx-lead { font-size: .95rem; color: var(--sx-muted); margin: 8px 0 8px; }
.st-key-sat_root .sx-h3 { font-size: 1.25rem; font-weight: 700 !important; margin: 0 0 4px; padding: 0; }
.st-key-sat_root .sx-eyebrow { font-family: "Inter", sans-serif; font-size: .7rem; font-weight: 600; letter-spacing: .12em;
  text-transform: uppercase; color: var(--sx-faint); margin: 0 0 8px; }
.st-key-sat_root .sx-small { font-size: .8rem; color: var(--sx-faint); margin: 8px 0 0; line-height: 1.5; }
.st-key-sat_root .sx-section { border-top: 1px solid var(--sx-line); padding-top: 32px; margin-top: 24px; }
.st-key-sat_root .sx-rule { border: 0; border-top: 1px solid var(--sx-line); margin: 16px 0; }
.st-key-sat_root .sx-icon { flex: none; vertical-align: -3px; }
.st-key-sat_root [data-testid="stWidgetLabel"] p { color: var(--sx-muted) !important; font-size: .8rem !important; font-weight: 500 !important; }

/* ---------- statistics row: columns split by hairlines, no card backgrounds */
.st-key-sat_root .sx-stats { display: grid; grid-template-columns: repeat(var(--n, 4), minmax(0, 1fr));
  border-top: 1px solid var(--sx-line); border-bottom: 1px solid var(--sx-line); padding: 24px 0; margin: 8px 0; }
.st-key-sat_root .sx-stat { padding: 0 24px; border-left: 1px solid var(--sx-line); min-width: 0; }
.st-key-sat_root .sx-stat:first-child { padding-left: 0; border-left: 0; }
.st-key-sat_root .sx-stat-label { font-size: .8rem; font-weight: 500; color: var(--sx-muted); }
.st-key-sat_root .sx-stat-value { font-family: "Plus Jakarta Sans", Inter, sans-serif; font-size: 2.25rem; font-weight: 800;
  color: var(--sx-text); line-height: 1.15; margin-top: 8px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.st-key-sat_root .sx-stat-sub { font-size: .8rem; color: var(--sx-faint); margin-top: 4px; }
.st-key-sat_root .sx-stats--compact { border: 0; padding: 0; margin: 0; row-gap: 16px; }
.st-key-sat_root .sx-stats--compact .sx-stat { padding: 0 16px; }
.st-key-sat_root .sx-stats--compact .sx-stat-value { font-size: 1.35rem; font-weight: 700; margin-top: 4px; overflow: visible; }
.st-key-sat_root .sx-stats--grid { grid-template-columns: 1fr 1fr; }
.st-key-sat_root .sx-stats--grid .sx-stat { display: flex; flex-direction: column; justify-content: space-between; }
.st-key-sat_root .sx-stats--grid .sx-stat:nth-child(odd) { padding-left: 0; border-left: 0; }

/* ---------- field facts */
.st-key-sat_root .sx-field-name { font-size: 1.5rem; font-weight: 800 !important; line-height: 1.2; margin: 0 0 16px; padding: 0; }
.st-key-sat_root .sx-facts { margin: 0; }
.st-key-sat_root .sx-facts > div { display: flex; justify-content: space-between; gap: 16px; padding: 8px 0;
  border-top: 1px solid var(--sx-line); }
.st-key-sat_root .sx-facts > div:last-child { border-bottom: 1px solid var(--sx-line); }
.st-key-sat_root .sx-facts dt { font-size: .85rem; font-weight: 400; color: var(--sx-muted); margin: 0; }
.st-key-sat_root .sx-facts dd { font-size: .85rem; font-weight: 600; color: var(--sx-text); margin: 0; text-align: right; }
.st-key-sat_root .sx-facts dd span { display: block; font-weight: 400; color: var(--sx-faint); font-size: .8rem; }
.st-key-sat_root .sx-block { margin-top: 32px; }
.st-key-sat_root .sx-gauge { display: flex; align-items: center; gap: 16px; margin-bottom: 16px; }
.st-key-sat_root .sx-bar { margin-top: 12px; }
.st-key-sat_root .sx-bar-top { display: flex; justify-content: space-between; gap: 8px; font-size: .85rem; color: var(--sx-muted); }
.st-key-sat_root .sx-bar-top b { color: var(--sx-text); font-weight: 600; }
.st-key-sat_root .sx-bar-track { height: 4px; background: var(--sx-line); border-radius: 2px; overflow: hidden; margin-top: 8px; }
.st-key-sat_root .sx-bar-fill { height: 100%; border-radius: 2px; transition: width .8s cubic-bezier(.2,.7,.2,1); }

/* ---------- notes: a thin coloured rule on the left instead of a filled box */
.st-key-sat_root .sx-note { display: flex; gap: 12px; align-items: flex-start; border-left: 2px solid var(--sx-line-strong);
  padding: 4px 0 4px 16px; margin: 16px 0; font-size: .875rem; line-height: 1.55; color: var(--sx-muted); }
.st-key-sat_root .sx-note .sx-icon { margin-top: 2px; color: var(--sx-faint); }
.st-key-sat_root .sx-note--warn { border-left-color: var(--sx-warn); }
.st-key-sat_root .sx-note--warn .sx-icon { color: var(--sx-warn); }

/* ---------- list rows (indicators) */
.st-key-sat_root .sx-list > div { display: grid; grid-template-columns: 112px 1fr; gap: 16px; padding: 16px 0; border-top: 1px solid var(--sx-line); }
.st-key-sat_root .sx-list > div:last-child { border-bottom: 1px solid var(--sx-line); }
.st-key-sat_root .sx-level { display: inline-flex; align-items: center; gap: 8px; font-size: .75rem; font-weight: 600;
  letter-spacing: .06em; text-transform: uppercase; color: var(--c); }
.st-key-sat_root .sx-level::before { content: ""; width: 8px; height: 8px; border-radius: 50%; background: var(--c); }
.st-key-sat_root .sx-list-title { color: var(--sx-text); font-weight: 600; font-size: .95rem; }
.st-key-sat_root .sx-list-text { color: var(--sx-muted); font-size: .875rem; margin-top: 4px; line-height: 1.55; }
.st-key-sat_root .sx-status { display: inline-flex; align-items: center; gap: 8px; color: var(--sx-text); font-weight: 600; }
.st-key-sat_root .sx-status::before { content: ""; width: 8px; height: 8px; border-radius: 50%; background: var(--c); }

/* ---------- section list on the left: icon + label, no radio dots; the current section has a green rule */
.st-key-sat_nav { position: sticky; top: 24px; }
.st-key-sat_nav .sx-eyebrow { padding: 0 12px; margin: 8px 0; }
.st-key-sat_nav [data-testid="stElementContainer"], .st-key-sat_nav [data-testid="stRadio"] { width: 100% !important; }
.st-key-sat_nav [data-testid="stRadioGroup"] { gap: 2px; width: 100%; }
.st-key-sat_nav [data-testid="stRadioGroup"] > div { width: 100%; margin: 0 !important; }
.st-key-sat_nav [data-testid="stRadioOption"] { position: relative; display: flex; align-items: center; gap: 12px; width: 100%; box-sizing: border-box;
  padding: 8px 12px !important; margin: 0 !important; border-radius: 4px; color: var(--sx-muted); cursor: pointer;
  transition: background-color .2s ease, color .2s ease; }
.st-key-sat_nav [data-testid="stRadioOption"]::before { content: ""; flex: none; width: 18px; height: 18px; background-color: currentColor;
  -webkit-mask: var(--sx-ic) center / 18px no-repeat; mask: var(--sx-ic) center / 18px no-repeat; transition: background-color .2s ease; }
.st-key-sat_nav [data-testid="stRadioOption"] > div { gap: 0 !important; padding: 0 !important; margin: 0 !important; }
.st-key-sat_nav [data-testid="stRadioOption"] > div > div:not([data-testid="stMarkdownContainer"]) { display: none !important; }
.st-key-sat_nav [data-testid="stRadioOption"] p { color: inherit !important; font-size: .9rem; font-weight: 500; margin: 0; line-height: 1.3; }
.st-key-sat_nav [data-testid="stRadioOption"]:hover { color: var(--sx-text); background: var(--sx-hover); }
.st-key-sat_nav [data-testid="stRadioOption"][data-selected="true"] { color: var(--sx-text); background: var(--sx-hover);
  box-shadow: inset 2px 0 0 var(--sx-accent); }
.st-key-sat_nav [data-testid="stRadioOption"][data-selected="true"]::before { background-color: var(--sx-accent); }
.st-key-sat_nav [data-testid="stRadioOption"][data-focus-visible="true"] { outline: 2px solid var(--sx-accent); outline-offset: -2px; }
__NAV_ICONS__
/* a hairline between the section list and the content */
.st-key-sat_root > [data-testid="stLayoutWrapper"] > [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:first-child {
  border-right: 1px solid var(--sx-line); padding-right: 16px; }

/* ---------- map with its layer rail: one frame, the rail is split from the map by a hairline */
.st-key-sat_mapframe { border: 1px solid var(--sx-line); border-radius: 6px; background: var(--sx-surface); overflow: hidden; gap: 0; }
.st-key-sat_mapframe [data-testid="stHorizontalBlock"] { gap: 0 !important; }
.st-key-sat_mapframe [data-testid="stColumn"] + [data-testid="stColumn"] { border-left: 1px solid var(--sx-line); padding: 16px 20px; }
.st-key-sat_mapframe iframe { display: block; border: 0; border-radius: 0; }
.st-key-sat_drawframe { border: 1px solid var(--sx-line); border-radius: 6px; overflow: hidden; }
.st-key-sat_drawframe iframe { display: block; border: 0; }
.st-key-sat_layers { gap: 8px; }
.st-key-sat_layers .sx-hint { font-size: .75rem; line-height: 1.45; color: var(--sx-faint); margin: -4px 0 4px 44px; }
.st-key-sat_root .sx-legend-row { display: flex; align-items: center; gap: 12px; padding: 4px 0; font-size: .85rem; color: var(--sx-muted); }
.st-key-sat_root .sx-legend-row b { margin-left: auto; color: var(--sx-text); font-weight: 600; }
.st-key-sat_root .sx-swatch { width: 12px; height: 12px; border-radius: 2px; flex: none; }
.st-key-sat_root .sx-maphint { font-size: .8rem; color: var(--sx-faint); margin: 8px 0 0; line-height: 1.5; }

/* ---------- switches (layers) */
.st-key-sat_root [data-testid="stCheckbox"] label > span + div { background: rgba(155, 175, 197, .22) !important; }
.st-key-sat_root [data-testid="stCheckbox"] label > span + div > div { background: var(--sx-text) !important; }
.st-key-sat_root [data-testid="stCheckbox"][data-selected="true"] label > span + div { background: var(--sx-accent) !important; }
.st-key-sat_root [data-testid="stCheckbox"][data-selected="true"] label > span + div > div { background: var(--sx-accent-ink) !important; }
.st-key-sat_root [data-testid="stCheckbox"] [data-testid="stWidgetLabel"] p { color: var(--sx-text) !important; font-size: .875rem !important;
  font-weight: 500 !important; }
.st-key-sat_root [data-testid="stCheckbox"][data-disabled="true"] { opacity: .45; }
.st-key-sat_root [data-testid="stCheckbox"] label[data-focus-visible="true"] > span + div { outline: 2px solid var(--sx-accent); outline-offset: 2px; }

/* ---------- buttons, links, text fields, file drop, tabs, messages */
.st-key-sat_root button:is([kind^="secondary"], [kind^="primary"]) { min-height: 40px; padding: 0 16px; border-radius: 4px;
  font-weight: 600; box-shadow: none !important; transition: background-color .2s ease, border-color .2s ease, color .2s ease; }
.st-key-sat_root button[kind^="secondary"] { background: transparent !important; color: var(--sx-text) !important;
  border: 1px solid var(--sx-line-strong) !important; }
.st-key-sat_root button[kind^="secondary"]:hover { background: var(--sx-hover) !important; border-color: var(--sx-muted) !important; transform: none; }
.st-key-sat_root button[kind^="primary"] { background: var(--sx-accent) !important; color: var(--sx-accent-ink) !important; border: 1px solid var(--sx-accent) !important; }
.st-key-sat_root button[kind^="primary"]:hover { filter: brightness(1.08); transform: none; }
.st-key-sat_root button:is([kind^="secondary"], [kind^="primary"]) p { color: inherit !important; font-weight: 600; font-size: .875rem; }
.st-key-sat_root button:is([kind^="secondary"], [kind^="primary"]):focus-visible { outline: 2px solid var(--sx-accent); outline-offset: 2px; }
.st-key-sat_root [data-testid="stPageLink-NavLink"] { display: inline-flex; align-items: center; min-height: 40px; padding: 0 16px;
  border: 1px solid var(--sx-line-strong); border-radius: 4px; background: transparent !important; transition: background-color .2s ease, border-color .2s ease; }
.st-key-sat_root [data-testid="stPageLink-NavLink"]:hover { background: var(--sx-hover) !important; border-color: var(--sx-muted); }
.st-key-sat_root [data-testid="stPageLink-NavLink"] p { color: var(--sx-accent) !important; font-weight: 600; }
.st-key-sat_root [data-testid="stTextInputRootElement"] { height: 40px; background: var(--sx-surface) !important;
  border: 1px solid var(--sx-line-strong) !important; border-radius: 4px; transition: border-color .2s ease, box-shadow .2s ease; }
.st-key-sat_root [data-testid="stTextInputRootElement"]:hover { border-color: rgba(155, 175, 197, .5) !important; }
.st-key-sat_root [data-testid="stTextInputRootElement"]:focus-within { border-color: var(--sx-accent) !important; box-shadow: 0 0 0 3px rgba(165, 214, 74, .18); }
.st-key-sat_root [data-testid="stTextInputRootElement"] input { background: transparent !important; color: var(--sx-text) !important;
  -webkit-text-fill-color: var(--sx-text); font-size: .9rem; }
.st-key-sat_root [data-testid="stTextInputRootElement"] input::placeholder { color: var(--sx-faint); -webkit-text-fill-color: var(--sx-faint); }
.st-key-sat_root [data-testid="stFileUploaderDropzone"] { background: transparent !important; border: 1px dashed var(--sx-line-strong) !important; border-radius: 4px; }
.st-key-sat_root [data-testid="stFileUploaderDropzoneInstructions"] * { color: var(--sx-muted) !important; }
.st-key-sat_root [data-testid="stFileUploaderDropzone"] [data-testid="stIconMaterial"] { color: var(--sx-faint) !important; }
.st-key-sat_root [data-testid="stTabs"] [role="tablist"] { gap: 24px; background: transparent; border: 0; border-bottom: 1px solid var(--sx-line);
  border-radius: 0; padding: 0; }
.st-key-sat_root .stTabs [data-testid="stTab"], .st-key-sat_root .stTabs [data-testid="stTab"][aria-selected="true"] {
  background: transparent !important; padding: 8px 0 !important; border-radius: 0; height: auto; }
.st-key-sat_root .stTabs [data-testid="stTab"] p { color: var(--sx-muted) !important; font-size: .9rem !important; font-weight: 500 !important; }
.st-key-sat_root .stTabs [data-testid="stTab"]:hover p, .st-key-sat_root .stTabs [data-testid="stTab"][aria-selected="true"] p { color: var(--sx-text) !important; }
.st-key-sat_root .stTabs [data-testid="stTab"] .react-aria-SelectionIndicator { background: var(--sx-accent) !important; }
.st-key-sat_root [data-testid="stAlert"] [data-testid="stAlertContainer"] { background: transparent !important; border: 0;
  border-left: 2px solid var(--sx-line-strong); border-radius: 0; padding: 4px 0 4px 16px; }
.st-key-sat_root [data-testid="stAlert"] [data-testid="stAlertContainer"] * { color: var(--sx-muted) !important; }
.st-key-sat_root [data-testid="stAlert"] [data-testid="stAlertContainer"]:has([data-testid="stAlertContentWarning"], [data-testid="stAlertContentError"]) { border-left-color: var(--sx-warn); }
.st-key-sat_root [data-testid="stSpinner"] * { color: var(--sx-muted) !important; }

/* ---------- tables: Streamlit draws them on a canvas in the light site theme; inverting turns them dark navy
   (cream -> #080C15, ink -> light grey) while sorting, search, full screen and download keep working. */
.st-key-sat_root [data-testid="stDataFrame"] > div:not([data-testid="stElementToolbar"]) { filter: invert(1); }
.st-key-sat_root [data-testid="stImage"] img { border-radius: 4px; }
.st-key-sat_root [data-testid="stImageCaption"], .st-key-sat_root [data-testid="caption"] { color: var(--sx-faint) !important; font-size: .8rem; }

/* ---------- footer on the dark page */
.st-key-sat_root .foot { border-top-color: var(--sx-line); margin-top: 48px; }
.st-key-sat_root .foot h4 { color: var(--sx-faint) !important; font-family: "Inter", sans-serif !important; }
.st-key-sat_root .foot p { color: var(--sx-muted); }

/* ---------- tablet: the section list becomes a scrollable row above the content; the map row stacks (map first) */
@media (max-width: 1100px) {
  .st-key-sat_root > [data-testid="stLayoutWrapper"] > [data-testid="stHorizontalBlock"] { flex-direction: column; gap: 24px; }
  .st-key-sat_root > [data-testid="stLayoutWrapper"] > [data-testid="stHorizontalBlock"] > [data-testid="stColumn"] {
    width: 100% !important; min-width: 100% !important; flex: 1 1 auto !important; }
  .st-key-sat_root > [data-testid="stLayoutWrapper"] > [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:first-child {
    border-right: 0; padding-right: 0; border-bottom: 1px solid var(--sx-line); }
  .st-key-sat_nav { position: static; }
  .st-key-sat_nav .sx-eyebrow { display: none; }
  .st-key-sat_nav [data-testid="stRadioGroup"] { position: relative; max-width: 100%; flex-direction: row; flex-wrap: nowrap; overflow-x: auto; scrollbar-width: none; gap: 4px; }
  .st-key-sat_nav [data-testid="stRadioGroup"] > div { width: auto; flex: none; }
  .st-key-sat_nav [data-testid="stRadioOption"] { white-space: nowrap; width: auto; }
  .st-key-sat_nav [data-testid="stRadioOption"][data-selected="true"] { background: transparent; box-shadow: inset 0 -2px 0 var(--sx-accent); border-radius: 0; }
  .st-key-sat_main > [data-testid="stLayoutWrapper"] > [data-testid="stHorizontalBlock"] { flex-direction: column; gap: 32px; }
  .st-key-sat_main > [data-testid="stLayoutWrapper"] > [data-testid="stHorizontalBlock"] > [data-testid="stColumn"] {
    width: 100% !important; min-width: 100% !important; flex: 1 1 auto !important; }
  .st-key-sat_main > [data-testid="stLayoutWrapper"] > [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:last-child { order: -1; }
  .st-key-sat_root .sx-info { display: grid; grid-template-columns: repeat(auto-fit, minmax(280px, 1fr)); column-gap: 48px; }
  .st-key-sat_root .sx-info .sx-block { margin-top: 0; }
}
/* phones and small tablets: the layer rail moves under the map; statistics go two by two */
@media (max-width: 900px) {
  .st-key-sat_mapframe [data-testid="stHorizontalBlock"] { flex-direction: column; }
  .st-key-sat_mapframe [data-testid="stHorizontalBlock"] > [data-testid="stColumn"] { width: 100% !important; min-width: 100% !important; flex: 1 1 auto !important; }
  .st-key-sat_mapframe [data-testid="stColumn"] + [data-testid="stColumn"] { border-left: 0; border-top: 1px solid var(--sx-line); }
}
@media (max-width: 768px) {
  .block-container:has(.st-key-sat_root) { padding-left: 16px; padding-right: 16px; }
  .st-key-sat_root .sx-title { font-size: 1.6rem; }
  .st-key-sat_root .sx-stats:not(.sx-stats--compact) { grid-template-columns: 1fr 1fr; row-gap: 16px; }
  .st-key-sat_root .sx-stats:not(.sx-stats--compact) .sx-stat:nth-child(odd) { padding-left: 0; border-left: 0; }
  .st-key-sat_root .sx-stats:not(.sx-stats--compact) .sx-stat:nth-child(n+3) { border-top: 1px solid var(--sx-line); padding-top: 16px; }
  .st-key-sat_root .sx-stat-value { font-size: 1.75rem; }
  .st-key-sat_root .sx-list > div { grid-template-columns: 1fr; gap: 8px; }
}
@media (prefers-reduced-motion: reduce) { .st-key-sat_root, .st-key-sat_root * { animation: none !important; transition: none !important; } }
</style>
"""


def _nav_icon_css():
    """One Lucide icon per section, matched by the radio input's value (the section's index)."""
    return "\n".join(f'.st-key-sat_nav [data-testid="stRadioOption"]:has(input[value="{i}"]) {{ --sx-ic: {icons.mask(ICON[s])}; }}'
                     for i, s in enumerate(SECTIONS))


DARK_CSS = _CSS.replace("__NAV_ICONS__", _nav_icon_css())


# ---------------------------------------------------------------- small helpers
def _nav(name):
    return t("sx_nav_" + name)


def _label(row):
    d = date.fromisoformat(row["date"])
    return f"{fmt_date(d)} {d.year} · ☁ {row['tile_cloud']:.0f}% · {row['usable'] * 100:.0f}%"


def _usable(rows):
    """One usable observation per date (the one with more clear pixels), sorted by date."""
    best = {}
    for r in rows:
        if not r.get("usable_ok"):
            continue
        cur = best.get(r["date"])
        if cur is None or r["usable"] > cur["usable"]:
            best[r["date"]] = r
    return sorted(best.values(), key=lambda r: r["date"])


def _previous(usable, row):
    earlier = [r for r in usable if r["date"] < row["date"]]
    return earlier[-1] if earlier else None


def _same_period_last_year(usable, row, tol_days=21):
    target = date.fromisoformat(row["date"]) - timedelta(days=365)
    best, best_gap = None, None
    for r in usable:
        gap = abs((date.fromisoformat(r["date"]) - target).days)
        if gap <= tol_days and (best_gap is None or gap < best_gap):
            best, best_gap = r, gap
    return best


def _ring(value, size=88):
    v = 0.0 if value is None or np.isnan(value) else float(value)
    frac = max(0.0, min(1.0, v))
    r = (size - 10) / 2
    circ = 2 * np.pi * r
    col = TOK["accent"] if v >= 0.6 else "#E3C55A" if v >= 0.4 else "#E3A548" if v >= 0.2 else "#E26B5A"
    c = size / 2
    return (f'<svg width="{size}" height="{size}" viewBox="0 0 {size} {size}" role="img" aria-label="NDVI {v:.2f}">'
            f'<circle cx="{c}" cy="{c}" r="{r:.1f}" fill="none" stroke="{TOK["line"]}" stroke-width="6"/>'
            f'<circle cx="{c}" cy="{c}" r="{r:.1f}" fill="none" stroke="{col}" stroke-width="6" stroke-linecap="round" '
            f'stroke-dasharray="{circ:.1f}" stroke-dashoffset="{circ * (1 - frac):.1f}" transform="rotate(-90 {c} {c})" '
            f'style="transition:stroke-dashoffset .9s cubic-bezier(.2,.7,.2,1)"/>'
            f'<text x="50%" y="50%" text-anchor="middle" dominant-baseline="central" font-size="{size * 0.22:.0f}" '
            f'font-weight="800" fill="{TOK["text"]}" font-family="Plus Jakarta Sans, Inter, sans-serif">{v:.2f}</text></svg>')


def _stats(items, cls=""):
    """A row of statistics split by hairlines. items: (label, value, sub); sub None leaves the line out."""
    cells = "".join(f'<div class="sx-stat"><div class="sx-stat-label">{escape(lab)}</div>'
                    f'<div class="sx-stat-value" title="{escape(val)}">{escape(val)}</div>'
                    + ("" if sub is None else f'<div class="sx-stat-sub">{escape(sub) or "&nbsp;"}</div>') + "</div>"
                    for lab, val, sub in items)
    return f'<div class="sx-stats {cls}" style="--n:{len(items)}">{cells}</div>'


def _note(text, kind="info"):
    icon = "triangle-alert" if kind == "warn" else "info"
    return f'<div class="sx-note sx-note--{kind}">{icons.svg(icon)}<div>{text}</div></div>'


def _bar(label, pct, color):
    return (f'<div class="sx-bar"><div class="sx-bar-top"><span>{label}</span><b>{pct:.0f}%</b></div>'
            f'<div class="sx-bar-track"><div class="sx-bar-fill" style="width:{pct:.0f}%;background:{color}"></div></div></div>')


def _header(title, lead=None):
    st.markdown(f'<h1 class="sx-title">{escape(title)}</h1>' + (f'<p class="sx-lead">{lead}</p>' if lead else ""),
                unsafe_allow_html=True)


def _section(title):
    """Start of a page section: a hairline above and a heading."""
    st.markdown(f'<div class="sx-section"><h3 class="sx-h3">{title}</h3></div>', unsafe_allow_html=True)


def _crop(arr, field):
    """Cut an image array to the bounding box of the field (rows and columns with any field pixel)."""
    rows = np.where(field.any(axis=1))[0]
    cols = np.where(field.any(axis=0))[0]
    if rows.size == 0:
        return arr
    return arr[rows[0]:rows[-1] + 1, cols[0]:cols[-1] + 1]


def _rgba_ndvi(index, valid, field):
    rgba = IX.colorize(index, valid & field, IX.NDVI_STOPS, -0.2, 0.9)
    return _crop(rgba, field)


def _seed_example(fields):
    """A sample boundary so the dashboard has something to show. It is labelled as an example."""
    if fields:
        return fields
    geom = {"type": "Polygon", "coordinates": [[[71.775, 40.375], [71.79, 40.375], [71.79, 40.385],
                                                 [71.775, 40.385], [71.775, 40.375]]]}
    ex = F.new_field("Example field (Fergana)", "Fergana", "wheat", geom, "example")
    fields = [ex]
    try:
        F.save_fields(fields)
    except OSError:
        pass
    return fields


def _crop_label(key):
    if key in CROPS:
        return CROPS[key]["names"][lang()]
    return t("sx_f_crop_other")


# ---------------------------------------------------------------- data for the dashboard
def _context(fields):
    """Pick field, window and observation; load the arrays needed. None if nothing can be shown."""
    fid_list = [f["id"] for f in fields]
    t1, t2, t3 = st.columns([2.2, 1.3, 2.4], gap="medium")
    with t1:
        if st.session_state.get("sat_field") not in fid_list:
            st.session_state["sat_field"] = fid_list[0]
        fid = st.selectbox(t("sx_field"), fid_list, key="sat_field",
                           format_func=lambda i: next(f["name"] for f in fields if f["id"] == i))
    with t2:
        days = st.selectbox(t("sx_window"), WINDOWS, index=1, key="sat_window",
                            format_func=lambda d: t("sx_days", n=d))
    field = next(f for f in fields if f["id"] == fid)
    geom = field["geometry"]
    geom_json = json.dumps(geom, sort_keys=True)
    try:
        with st.spinner(t("sx_loading")):
            data = SV.observation_list(geom_json, days, date.today().isoformat())
    except S.SentinelError:
        st.markdown(_note(t("sx_unreachable"), "warn"), unsafe_allow_html=True)
        return None
    rows = data["rows"]
    usable = _usable(rows)
    with t3:
        if not usable:
            st.info(t("sx_no_obs"))
            return None
        folders = [r["folder"] for r in usable]
        if st.session_state.get("sat_obs") not in folders:
            st.session_state["sat_obs"] = folders[-1]
        pick = st.selectbox(t("sx_obs_pick"), folders, key="sat_obs",
                            format_func=lambda f: _label(next(r for r in usable if r["folder"] == f)))
    cur = next(r for r in usable if r["folder"] == pick)
    prev = _previous(usable, cur)
    ly = _same_period_last_year(usable, cur)
    ctx = {"field": field, "geom_json": geom_json, "rows": rows, "usable": usable, "cur": cur,
           "prev": prev, "ly": ly, "days": days, "tile": data["tile"]}
    ctx["cur_b"] = SV.bundle_for(cur["folder"], cur["baseline"], geom_json, True)
    ctx["prev_b"] = SV.bundle_for(prev["folder"], prev["baseline"], geom_json, False) if prev else None
    ctx["ly_b"] = SV.bundle_for(ly["folder"], ly["baseline"], geom_json, False) if ly else None
    return ctx


# ---------------------------------------------------------------- dashboard panels
def _field_panel(ctx):
    """Field facts, NDVI statistics and the vegetation distribution, as plain text split by hairlines."""
    field, cur = ctx["field"], ctx["cur"]
    lon, lat = F.centroid(field["geometry"])
    n = cur["ndvi"]
    coords = f'{abs(lat):.4f}°{"N" if lat >= 0 else "S"}, {abs(lon):.4f}°{"E" if lon >= 0 else "W"}'
    head = f'<div class="sx-eyebrow">{t("sx_field")}</div><h3 class="sx-field-name">{escape(field["name"])}</h3>'
    if field.get("example"):
        head += _note(t("sx_example"), "warn")
    head += ('<dl class="sx-facts">'
             f'<div><dt>{t("sx_location")}</dt><dd>{escape(field["region"])}<span>{coords}</span></dd></div>'
             f'<div><dt>{t("sx_area")}</dt><dd>{field["area_ha"]:.1f} ha</dd></div>'
             f'<div><dt>{t("sx_crop")}</dt><dd>{escape(_crop_label(field.get("crop", "")))}</dd></div></dl>')
    ndvi = (f'<div class="sx-block"><div class="sx-eyebrow">NDVI</div>'
            f'<div class="sx-gauge">{_ring(n["mean"])}<div><div class="sx-stat-label">{t("sx_gauge")}</div>'
            f'<div class="sx-small">{t("sx_pixels_note")}: {cur["usable"] * 100:.0f}%</div></div></div>'
            + _stats([(t("sx_ndvi_avg"), f"{n['mean']:.2f}", None), (t("sx_ndvi_min"), f"{n['min']:.2f}", None),
                      (t("sx_ndvi_max"), f"{n['max']:.2f}", None), (t("sx_ndvi_std"), f"{n['std']:.2f}", None)],
                     "sx-stats--compact sx-stats--grid") + "</div>")
    bars = "".join(_bar(t(CAT_KEY[k]), n["dist"][k], CAT_COLOR[k]) for k in ["high", "medium", "low", "very_low"])
    dist = f'<div class="sx-block"><div class="sx-eyebrow">{t("sx_dist")}</div>{bars}</div>'
    st.markdown(f'<div class="sx-info"><div>{head}</div>{ndvi}{dist}</div>', unsafe_allow_html=True)


def _layer_rail(ctx):
    """Layer switches and the NDVI legend, in the rail on the right of the map."""
    cur = ctx["cur"]
    st.markdown(f'<div class="sx-eyebrow" style="margin:0 0 4px">{t("sx_layers")}</div>', unsafe_allow_html=True)
    layers = {}
    for key, label in [("true", "sx_l_true"), ("ndvi", "sx_l_ndvi"), ("ndre", "sx_l_ndre"), ("savi", "sx_l_savi")]:
        layers[key] = st.toggle(t(label), value=LAYER_DEFAULTS[key], key=f"sat_lyr_{key}")
    for key, label, note in [("moist", "sx_l_moist", "sx_not_conn_moist"), ("elev", "sx_l_elev", "sx_not_conn_elev")]:
        st.toggle(t(label), value=False, disabled=True, key=f"sat_lyr_{key}")
        st.markdown(f'<div class="sx-hint">{t(note)}</div>', unsafe_allow_html=True)
    layers["bound"] = st.toggle(t("sx_l_bound"), value=LAYER_DEFAULTS["bound"], key="sat_lyr_bound")
    rows = "".join(f'<div class="sx-legend-row"><span class="sx-swatch" style="background:{CAT_COLOR[k]}"></span>'
                   f'<span>{t(CAT_KEY[k])}</span><b>{cur["ndvi"]["dist"][k]:.0f}%</b></div>'
                   for k in ["high", "medium", "low", "very_low"])
    st.markdown(f'<hr class="sx-rule"><div class="sx-eyebrow">{t("sx_legend")}</div>{rows}'
                f'<div class="sx-small">{t("sx_legend_note")}</div>', unsafe_allow_html=True)
    return layers


def _map(ctx, layers):
    field, cur_b = ctx["field"], ctx["cur_b"]
    lon, lat = F.centroid(field["geometry"])
    m = MV.dashboard_map((lon, lat), 14, field["geometry"], cur_b, layers)
    st_folium(m, height=MAP_HEIGHT, use_container_width=True, returned_objects=[], key="sat_map")


def _map_hint(ctx):
    cloud = f"{ctx['cur']['tile_cloud']:.0f}"
    usable_pct = f"{ctx['cur']['usable'] * 100:.0f}"
    st.markdown(f'<p class="sx-maphint">{t("sx_map_hint")} · {t("sx_basemap")}<br>{t("sx_obs_info", c=cloud, u=usable_pct)}</p>',
                unsafe_allow_html=True)


def _main_row(ctx):
    """Field facts on the left; the map and its layer rail, in one frame, on the right."""
    with st.container(key="sat_main"):
        info_col, map_col = st.columns([1.55, 4.45], gap="large")
        with map_col:
            with st.container(key="sat_mapframe"):
                map_part, rail_part = st.columns([3.4, 1.25], gap="small")
                with rail_part:
                    with st.container(key="sat_layers"):
                        layers = _layer_rail(ctx)
                with map_part:
                    _map(ctx, layers)
            _map_hint(ctx)
        with info_col:
            _field_panel(ctx)


def _kpis(ctx):
    cur = ctx["cur"]
    flags = len(A.indicators(cur, ctx["prev"], ctx["ly"], ctx["cur_b"], ctx["prev_b"]))
    usable_n = len(ctx["usable"])
    d = date.fromisoformat(cur["date"])
    st.markdown(_stats([(t("sx_ov_kpi_fields"), str(len(ctx.get("fields", [])) or ""), ""),
                        (t("sx_ov_kpi_obs"), str(usable_n), t("sx_usable_count", u=usable_n, n=len(ctx["rows"]))),
                        (t("sx_ov_kpi_latest"), fmt_date(d), str(d.year)),
                        (t("sx_ov_kpi_flags"), str(flags), "" if flags else t("sx_ov_flags_none"))]),
                unsafe_allow_html=True)


def _comparison(ctx):
    cur, prev, ly = ctx["cur"], ctx["prev"], ctx["ly"]
    _section(t("sx_compare"))
    if prev is None and ly is None:
        st.markdown(_note(t("sx_cmp_missing")), unsafe_allow_html=True)
    rows = [(t("sx_cmp_cur"), cur), (t("sx_cmp_prev"), prev), (t("sx_cmp_year"), ly)]
    recs = []
    for label, r in rows:
        if r is None:
            dash = "—"
            recs.append({t("sx_cmp_obs"): f"{label} · {t('sx_cmp_none')}", t("sx_cmp_usable"): dash, t("sx_cmp_mean"): dash,
                         t("sx_ndvi_min"): dash, t("sx_ndvi_max"): dash, t("sx_ndvi_std"): dash,
                         "%": dash, "%%": dash})
            continue
        n = r["ndvi"]
        recs.append({t("sx_cmp_obs"): f"{label} · {fmt_date(date.fromisoformat(r['date']))} {date.fromisoformat(r['date']).year}",
                     t("sx_cmp_usable"): round(r["usable"] * 100),
                     t("sx_cmp_mean"): round(n["mean"], 3), t("sx_ndvi_min"): round(n["min"], 2),
                     t("sx_ndvi_max"): round(n["max"], 2), t("sx_ndvi_std"): round(n["std"], 3),
                     "%": round(n["dist"]["very_low"] + n["dist"]["low"]),
                     "%%": round(n["dist"]["high"])})
    df = pd.DataFrame(recs)
    df = df.rename(columns={"%": t("sx_low") + " %", "%%": t("sx_high") + " %"})
    st.dataframe(df, hide_index=True, width="stretch")

    if ctx["prev_b"] is not None:
        ch = O.change_stats(ctx["cur_b"], ctx["prev_b"])
        if ch:
            st.markdown(_stats([(t("sx_cmp_drop"), f"{ch['share_drop']:.0f}%", None),
                                (t("sx_cmp_gain"), f"{ch['share_gain']:.0f}%", None)]), unsafe_allow_html=True)
    img_cols = st.columns(3, gap="medium")
    field = ctx["cur_b"]["field"]
    with img_cols[0]:
        st.image(_rgba_ndvi(ctx["cur_b"]["ndvi_arr"], ctx["cur_b"]["valid"], field), caption=t("sx_img_cur"), width="stretch")
    if ctx["prev_b"] is not None:
        with img_cols[1]:
            st.image(_rgba_ndvi(ctx["prev_b"]["ndvi_arr"], ctx["prev_b"]["valid"], field), caption=t("sx_img_prev"), width="stretch")
        ch = O.change_stats(ctx["cur_b"], ctx["prev_b"])
        if ch:
            with img_cols[2]:
                diff = IX.colorize(ch["delta"], ch["both"] & field, IX.DIFF_STOPS, -0.3, 0.3)
                st.image(_crop(diff, field), caption=t("sx_img_diff"), width="stretch")

    series = [r for r in ctx["usable"]]
    if len(series) >= 2:
        x = [date.fromisoformat(r["date"]) for r in series]
        mean = [r["ndvi"]["mean"] for r in series]
        lo = [r["ndvi"]["mean"] - r["ndvi"]["std"] for r in series]
        hi = [r["ndvi"]["mean"] + r["ndvi"]["std"] for r in series]
        fig = go.Figure()
        fig.add_trace(go.Scatter(x=x + x[::-1], y=hi + lo[::-1], fill="toself", fillcolor="rgba(165,214,74,0.08)",
                                 line=dict(color="rgba(0,0,0,0)"), name=t("sx_ts_band"), hoverinfo="skip"))
        fig.add_trace(go.Scatter(x=x, y=mean, mode="lines+markers", line=dict(color=TOK["accent"], width=2),
                                 marker=dict(size=6, color=TOK["accent"], line=dict(color=TOK["bg"], width=1.5)),
                                 name=t("sx_gauge"), hovertemplate="%{x|%d %b %Y}: %{y:.2f}<extra></extra>"))
        fig.update_layout(height=300, margin=dict(l=8, r=8, t=40, b=8), paper_bgcolor="rgba(0,0,0,0)",
                          plot_bgcolor="rgba(0,0,0,0)", font=dict(color=TOK["muted"], family="Inter, sans-serif", size=12),
                          title=dict(text=t("sx_ts"), x=0, font=dict(size=15, color=TOK["text"],
                                                                      family="Plus Jakarta Sans, Inter, sans-serif")),
                          showlegend=False, hoverlabel=dict(bgcolor="#0D1729", bordercolor=TOK["line"],
                                                            font=dict(color=TOK["text"], family="Inter, sans-serif")),
                          yaxis=dict(range=[-0.1, 1.0], gridcolor=TOK["grid"], zeroline=False, title=t("sx_ts_axis")),
                          xaxis=dict(gridcolor=TOK["grid"], zeroline=False, linecolor=TOK["line"]))
        st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})


def _analysis(ctx):
    cur, prev, ly = ctx["cur"], ctx["prev"], ctx["ly"]
    _section(t("sx_analysis"))
    st.markdown(_note(t("sx_disclaimer"), "warn"), unsafe_allow_html=True)
    found = A.indicators(cur, prev, ly, ctx["cur_b"], ctx["prev_b"])
    zone, zshare = A.zone_hint(ctx["cur_b"])
    html = f'<div class="sx-eyebrow" style="margin-top:24px">{t("sx_ind_title")}</div>'
    if not found:
        html += _note(t("sx_ind_none"))
    else:
        html += '<div class="sx-list">' + "".join(
            f'<div><span class="sx-level" style="--c:{LEVEL_COLOR[f["level"]]}">{t(LEVEL_KEY[f["level"]])}</span>'
            f'<div><div class="sx-list-title">{t(f["key"], **f["params"])}</div>'
            f'<div class="sx-list-text">{t(f["rec"])}</div></div></div>' for f in found) + "</div>"
    if zone:
        html += _note(t("sx_zone", z=t("sx_zone_" + zone)))
    html += f'<div class="sx-eyebrow" style="margin-top:32px">{t("sx_rec_title")}</div>'
    if zone:
        html += _note(t("rec_inspect", z=t("sx_zone_" + zone)))
    if not found:
        html += _note(t("rec_none"))
    html += f'<p class="sx-small">{t("sx_ind_refs")}</p>'
    st.markdown(html, unsafe_allow_html=True)


# ---------------------------------------------------------------- other sections
def _fields_section(fields):
    _header(t("sx_nav_fields"))
    _section(t("sx_f_saved"))
    if not fields:
        st.info(t("sx_f_none"))
    else:
        df = pd.DataFrame([{t("sx_f_name"): f["name"], t("sx_f_region"): f["region"],
                            t("sx_f_crop"): _crop_label(f.get("crop", "")), t("sx_f_area_col"): f["area_ha"],
                            t("sx_f_source"): t({"drawn": "sx_src_draw", "uploaded": "sx_src_upload",
                                                 "example": "sx_src_example"}.get(f["source"], "sx_src_example"))}
                           for f in fields])
        st.dataframe(df, hide_index=True, width="stretch")
        c1, c2, _ = st.columns([2.2, 1, 1.8], gap="medium", vertical_alignment="bottom")
        pick = c1.selectbox(t("sx_f_delete_pick"), [f["id"] for f in fields], key="sat_del_pick",
                            format_func=lambda i: next(f["name"] for f in fields if f["id"] == i))
        if c2.button(t("sx_f_delete"), key="sat_del_btn"):
            fields[:] = [f for f in fields if f["id"] != pick]
            F.save_fields(fields)
            st.session_state.pop("sat_obs", None)
            st.success(t("sx_f_gone"))
            st.rerun()

    _section(t("sx_f_add"))
    tab_draw, tab_up, tab_search = st.tabs([t("sx_f_draw"), t("sx_f_upload"), t("sx_f_search")])
    with tab_search:
        q = st.text_input(t("sx_f_search"), key="sat_query", placeholder="Fergana, Uzbekistan")
        if st.button(t("sx_f_search_btn"), key="sat_query_btn"):
            hit = F.geocode(q) if q.strip() else None
            if hit:
                st.session_state["sat_center"] = hit
            else:
                st.error(t("sx_f_search_fail"))
    with tab_draw:
        st.caption(t("sx_f_draw_hint"))
        center = st.session_state.get("sat_center")
        if center is None and fields:
            center = F.centroid(fields[0]["geometry"])
        center = center or (64.6, 41.2)
        m = MV.drawing_map(center, 12 if st.session_state.get("sat_center") else 7)
        with st.container(key="sat_drawframe"):
            out = st_folium(m, height=420, use_container_width=True, returned_objects=["all_drawings"], key="sat_draw")
        drawn = [d for d in ((out or {}).get("all_drawings") or []) if (d.get("geometry") or {}).get("type") == "Polygon"]
        if st.button(t("sx_f_use"), key="sat_use_drawn"):
            if drawn:
                try:
                    geom, warns = F.parse_geojson(json.dumps({"type": "Feature", "geometry": drawn[-1]["geometry"]}))
                    st.session_state["sat_pending"] = {"geometry": geom, "source": "drawn", "warn": warns}
                except F.FieldError as e:
                    st.error(t("sx_f_err_" + e.args[0]))
            else:
                st.warning(t("sx_f_pick_first"))
    with tab_up:
        st.caption(t("sx_f_upload_help"))
        up = st.file_uploader(t("sx_f_upload"), type=["geojson", "json"], key="sat_upload")
        if up is not None:
            try:
                geom, warns = F.parse_geojson(up.getvalue().decode("utf-8", errors="replace"))
                st.session_state["sat_pending"] = {"geometry": geom, "source": "uploaded", "warn": warns}
            except F.FieldError as e:
                st.error(t("sx_f_err_" + e.args[0]))

    pending = st.session_state.get("sat_pending")
    if pending:
        for _w in pending["warn"]:
            st.warning(t("sx_f_warn_outside"))
        ha = F.area_ha(pending["geometry"])
        st.info(t("sx_f_drawn", ha=f"{ha:.1f}"))
        with st.form("sat_save_form", border=False):
            name = st.text_input(t("sx_f_name"), key="sat_new_name")
            c1, c2 = st.columns(2)
            crop = c1.selectbox(t("sx_f_crop"), list(CROPS) + ["other"], key="sat_new_crop",
                                format_func=lambda k: t("sx_f_crop_other") if k == "other" else _crop_label(k))
            region = c2.selectbox(t("sx_f_region"), list(REGIONS), key="sat_new_region")
            if st.form_submit_button(t("sx_f_save"), type="primary"):
                fields.append(F.new_field(name or "Field", region, crop, pending["geometry"], pending["source"]))
                F.save_fields(fields)
                st.session_state["sat_field"] = fields[-1]["id"]
                st.session_state.pop("sat_pending", None)
                st.session_state.pop("sat_obs", None)
                st.success(t("sx_f_saved_ok"))
                st.rerun()


def _soil_section():
    _header(t("sx_soil_title"))
    st.markdown(_note(t("sx_soil_text")), unsafe_allow_html=True)


def _reports_section(fields):
    _header(t("sx_rep_title"), t("sx_rep_note"))
    if not fields:
        st.info(t("sx_f_none"))
        return
    c1, _ = st.columns([2.2, 3.8], gap="medium")
    pick = c1.selectbox(t("sx_field"), [f["id"] for f in fields], key="sat_rep_field",
                        format_func=lambda i: next(f["name"] for f in fields if f["id"] == i))
    field = next(f for f in fields if f["id"] == pick)
    try:
        with st.spinner(t("sx_loading")):
            data = SV.observation_list(json.dumps(field["geometry"], sort_keys=True), 90, date.today().isoformat())
    except S.SentinelError:
        st.markdown(_note(t("sx_unreachable"), "warn"), unsafe_allow_html=True)
        return
    recs = []
    for r in data["rows"]:
        n = r.get("ndvi") or {}
        d = n.get("dist", {})
        recs.append({"date": r["date"], "tile_cloud_pct": round(r["tile_cloud"], 1) if r.get("tile_cloud") is not None else None,
                     "usable_pct": round(r["usable"] * 100, 1), "usable_ok": r.get("usable_ok"),
                     "ndvi_mean": round(n["mean"], 4) if n else None, "ndvi_min": round(n["min"], 4) if n else None,
                     "ndvi_max": round(n["max"], 4) if n else None, "ndvi_std": round(n["std"], 4) if n else None,
                     "very_low_pct": round(d.get("very_low", 0), 1) if n else None,
                     "low_pct": round(d.get("low", 0), 1) if n else None,
                     "medium_pct": round(d.get("medium", 0), 1) if n else None,
                     "high_pct": round(d.get("high", 0), 1) if n else None})
    df = pd.DataFrame(recs)
    _section(escape(field["name"]))
    st.dataframe(df, hide_index=True, width="stretch")
    c1, c2, _ = st.columns([1, 1, 1], gap="small")
    c1.download_button(t("sx_rep_csv"), df.to_csv(index=False).encode("utf-8"),
                       file_name=f"{field['name']}_observations.csv", mime="text/csv")
    c2.download_button(t("sx_rep_geo"), json.dumps({"type": "Feature", "properties": {"name": field["name"]},
                                                     "geometry": field["geometry"]}, ensure_ascii=False).encode("utf-8"),
                       file_name=f"{field['name']}.geojson", mime="application/geo+json")


def _settings_section():
    _header(t("sx_nav_settings"))
    ok = SV.service_reachable()
    status = (f'<span class="sx-status" style="--c:{TOK["accent"] if ok else "#E26B5A"}">'
              f'{t("sx_set_ok") if ok else t("sx_set_bad")}</span>')
    st.markdown(f'<div class="sx-section"><h3 class="sx-h3">{t("sx_set_title")}</h3></div>'
                f'<p>{t("sx_set_src")}</p>'
                f'<dl class="sx-facts" style="max-width:560px;margin:16px 0"><div><dt>{t("sx_set_status")}</dt><dd>{status}</dd></div></dl>'
                f'<p>{t("sx_set_gee")}</p><p class="sx-small">{t("sx_set_limits")}</p>', unsafe_allow_html=True)


# ---------------------------------------------------------------- page
def render():
    fields = _seed_example(F.load_fields())
    pages = st.session_state.get("_pages", {})
    st.markdown(DARK_CSS, unsafe_allow_html=True)
    with st.container(key="sat_root"):
        col_nav, col_body = st.columns([1.15, 6.0], gap="large")
        with col_nav:
            with st.container(key="sat_nav"):
                st.markdown(f'<div class="sx-eyebrow">{t("sx_title")}</div>', unsafe_allow_html=True)
                section = st.radio("nav", SECTIONS, key="sat_section", label_visibility="collapsed", format_func=_nav)
        with col_body:
            if section == "alerts":
                _header(_nav("alerts"))
                if "alerts" in pages:
                    st.page_link(pages["alerts"], label=t("sx_alerts_link"))
                return
            if section == "fields":
                _fields_section(fields)
                return
            if section == "soil":
                _soil_section()
                return
            if section == "reports":
                _reports_section(fields)
                return
            if section == "settings":
                _settings_section()
                return

            hero_uri = ui.photo_uri("valley")
            ui.page_hero(_nav(section), t("sx_sub"), photo="valley", dark=True)
            ctx = _context(fields)
            if ctx is None:
                return
            ctx["fields"] = fields
            if section == "overview":
                _kpis(ctx)
            if section == "health":
                _analysis(ctx)
                _comparison(ctx)
                ui.footer()
                return
            _main_row(ctx)
            if section in ("overview", "monitor"):
                _comparison(ctx)
            ui.footer()
