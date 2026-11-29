"""Satellite Monitoring: a dark three-panel dashboard on real Sentinel-2 observations.

Left column: sections. Left panel: field facts and statistics. Centre: map with date selection.
Right panel: layers and legend. Below: historical comparison and, in Crop Health, the analysis.
"""
import json
from datetime import date, timedelta

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from streamlit_folium import st_folium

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
ICON = {"overview": "◉", "fields": "▦", "monitor": "◎", "health": "♣", "soil": "▤", "alerts": "⚠",
        "reports": "▥", "settings": "⚙"}
WINDOWS = [60, 90, 180]
LAYER_DEFAULTS = {"true": False, "ndvi": True, "ndre": False, "savi": False, "bound": True}
CAT_COLOR = {"very_low": "#A50026", "low": "#E8653C", "medium": "#F3D27A", "high": "#2F8A4A"}
CAT_KEY = {"very_low": "sx_vlow", "low": "sx_low", "medium": "sx_med", "high": "sx_high"}
LEVEL_KEY = {"low": "r_low", "moderate": "r_mod", "high": "r_high"}
LEVEL_COLOR = {"low": "#7FD67E", "moderate": "#E8A33D", "high": "#E0664F"}

DARK_CSS = """
<style>
@keyframes satFade { from { opacity: 0; } to { opacity: 1; } }
@keyframes satRise { from { opacity: 0; transform: translateY(14px); } to { opacity: 1; transform: none; } }
/* The dashboard fills the whole screen instead of sitting in a framed box: the dark background is set on the app
   itself (the top navigation included) and the content uses more of the screen width. */
.stApp:has(.st-key-sat_root) { background: radial-gradient(1100px 480px at 15% -12%, #17305A 0%, #0A1426 55%, #08101E 100%); }
.stApp:has(.st-key-sat_root) [data-testid="stHeader"] { background: transparent; }
.block-container:has(.st-key-sat_root) { max-width: 1600px !important; padding-left: 32px; padding-right: 32px; }
.st-key-sat_root { color: #E6EEF8; animation: satFade .7s ease both; }
/* top navigation and language switch, recoloured for the dark page */
.stApp:has(.st-key-sat_root) [data-testid="stTopNavLink"] { color: #C5D3E6 !important; }
.stApp:has(.st-key-sat_root) [data-testid="stTopNavLink"] * { color: inherit !important; }
.stApp:has(.st-key-sat_root) [data-testid="stTopNavLink"]:hover,
.stApp:has(.st-key-sat_root) [data-testid="stTopNavLink"][aria-current="page"] { color: #F2F6FC !important; border-bottom-color: #7FD67E; }
/* the "N more" menu on narrower screens and the menu button on phones */
.stApp:has(.st-key-sat_root) :is([data-testid="stTopNavSection"], [data-testid="stExpandSidebarButton"]),
.stApp:has(.st-key-sat_root) :is([data-testid="stTopNavSection"], [data-testid="stExpandSidebarButton"]) * { color: #C5D3E6 !important; }
.stApp:has(.st-key-sat_root) .st-key-lang_pick [role="radiogroup"] { background: #0E1B2E; border-color: #24406B; }
.stApp:has(.st-key-sat_root) .st-key-lang_pick [role="radiogroup"] > div { border-left-color: #24406B; }
.stApp:has(.st-key-sat_root) .st-key-lang_pick [data-testid="stRadioOption"] p { color: #C5D3E6; }
.stApp:has(.st-key-sat_root) .st-key-lang_pick [data-testid="stRadioOption"]:hover p { text-decoration-color: #7FD67E; }
.stApp:has(.st-key-sat_root) .st-key-lang_pick [data-testid="stRadioOption"][data-selected="true"] { background: #7FD67E; }
.stApp:has(.st-key-sat_root) .st-key-lang_pick [data-testid="stRadioOption"][data-selected="true"] p { color: #0A1426; }
.stApp:has(.st-key-sat_root) .st-key-lang_pick [data-testid="stRadioOption"][data-selected="true"]:hover p { text-decoration-color: #0A1426; }
.stApp:has(.st-key-sat_root) .st-key-lang_pick [data-testid="stRadioOption"]:has(input:focus-visible) { outline-color: #7FD67E; }
.st-key-sat_root h1, .st-key-sat_root h2, .st-key-sat_root h3, .st-key-sat_root h4 { color: #F2F6FC; letter-spacing: -0.01em; }
.st-key-sat_root p, .st-key-sat_root span, .st-key-sat_root label, .st-key-sat_root li, .st-key-sat_root small { color: #C5D3E6; }
.st-key-sat_root .sat-muted { color: #8EA2BF; font-size: .86rem; }
.st-key-sat_root .sat-big { font-family: "Plus Jakarta Sans", Inter, sans-serif; font-size: 2.2rem; font-weight: 700; color: #F2F6FC; line-height: 1.05; }
[class*="st-key-sat_card"] { background: #0E1B2E !important; border: 1px solid #1F3558 !important; border-radius: 16px !important; padding: 14px 16px !important;
  transition: transform .35s ease, border-color .35s ease, box-shadow .35s ease; animation: satRise .6s cubic-bezier(.2,.7,.2,1) both; }
[class*="st-key-sat_card"]:hover { border-color: #2E4B7A !important; box-shadow: 0 12px 28px rgba(0,0,0,.35); transform: translateY(-2px); }
.st-key-sat_root [data-baseweb="select"] > div, .st-key-sat_root [data-baseweb="input"], .st-key-sat_root input,
.st-key-sat_root textarea, .st-key-sat_root [data-testid="stNumberInput"] input {
  background: #13243F !important; color: #E6EEF8 !important; border-color: #24406B !important; }
.st-key-sat_root [data-testid="stFileUploader"] section { background: #13243F !important; border: 1px dashed #2E4B7A !important; }
.st-key-sat_root [data-testid="stBaseButton-secondary"], .st-key-sat_root [data-testid="stBaseButton-primary"] {
  background: #1B3A63 !important; color: #F2F6FC !important; border: 1px solid #2E4B7A !important; border-radius: 12px;
  transition: background .25s ease, transform .25s ease; }
.st-key-sat_root [data-testid="stBaseButton-primary"] { background: #7FD67E !important; color: #0A1426 !important; border: 0 !important; }
.st-key-sat_root [data-testid="stBaseButton-secondary"]:hover, .st-key-sat_root [data-testid="stBaseButton-primary"]:hover {
  transform: translateY(-1px); filter: brightness(1.08); }
.st-key-sat_nav label { padding: 10px 12px !important; border-radius: 12px; transition: background .25s ease, transform .25s ease; }
.st-key-sat_nav label:hover { background: #13243F; transform: translateX(3px); }
.st-key-sat_nav label:has(input:checked) { background: linear-gradient(90deg, #1E3A63, #16304F); }
.st-key-sat_root .sat-tile { background: #0E1B2E; border: 1px solid #1F3558; border-radius: 14px; padding: 12px 14px;
  transition: border-color .3s ease; }
.st-key-sat_root .sat-tile:hover { border-color: #2E4B7A; }
.st-key-sat_root .sat-chip { display: inline-block; font-size: .72rem; font-weight: 700; letter-spacing: .05em;
  text-transform: uppercase; padding: .2rem .55rem; border-radius: 999px; color: #0A1426; }
.st-key-sat_root .sat-bar { height: 8px; background: #17294A; border-radius: 99px; overflow: hidden; margin-top: 6px; }
.st-key-sat_root .sat-fill { height: 100%; border-radius: 99px; transition: width .8s cubic-bezier(.2,.7,.2,1); }
.st-key-sat_root .sat-legend-row { display: flex; align-items: center; gap: 10px; padding: 6px 0; }
.st-key-sat_root .sat-swatch { width: 22px; height: 12px; border-radius: 4px; flex: none; }
.st-key-sat_root .sat-info { background: #102A44; border: 1px solid #24527C; border-radius: 14px; padding: 12px 14px; }
.st-key-sat_root [data-testid="stAlert"] { background: #13263F !important; border: 1px solid #24406B !important; }
.st-key-sat_root [data-testid="stAlert"], .st-key-sat_root [data-testid="stAlert"] * { color: #F2F6FC !important; }
.st-key-sat_root [data-testid="stTab"] p { color: #C5D3E6 !important; }
.st-key-sat_root [aria-selected="true"] p { color: #F2F6FC !important; }
.st-key-sat_root .sat-warn { background: #3A2A12; border: 1px solid #6B4B1E; border-radius: 14px; padding: 12px 14px; }
.sat-map-wrap iframe { border-radius: 14px; transition: opacity .6s ease; }
@media (max-width: 800px) { .block-container:has(.st-key-sat_root) { padding-left: 16px; padding-right: 16px; }
  .st-key-sat_root .sat-big { font-size: 1.7rem; } }
@media (prefers-reduced-motion: reduce) { .st-key-sat_root, [class*="st-key-sat_card"] { animation: none !important; transition: none !important; } }
</style>
"""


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


def _ring(value, size=132):
    v = 0.0 if value is None or np.isnan(value) else float(value)
    frac = max(0.0, min(1.0, v))
    r = (size - 14) / 2
    circ = 2 * np.pi * r
    col = "#7FD67E" if v >= 0.6 else "#CFE37A" if v >= 0.4 else "#E8A33D" if v >= 0.2 else "#E0664F"
    c = size / 2
    return (f'<svg width="{size}" height="{size}" viewBox="0 0 {size} {size}" role="img" aria-label="NDVI {v:.2f}">'
            f'<circle cx="{c}" cy="{c}" r="{r:.1f}" fill="none" stroke="#17294A" stroke-width="10"/>'
            f'<circle cx="{c}" cy="{c}" r="{r:.1f}" fill="none" stroke="{col}" stroke-width="10" stroke-linecap="round" '
            f'stroke-dasharray="{circ:.1f}" stroke-dashoffset="{circ * (1 - frac):.1f}" transform="rotate(-90 {c} {c})" '
            f'style="transition:stroke-dashoffset .9s cubic-bezier(.2,.7,.2,1)"/>'
            f'<text x="50%" y="46%" text-anchor="middle" font-size="24" font-weight="700" fill="#F2F6FC" '
            f'font-family="Plus Jakarta Sans, Inter, sans-serif">{v:.2f}</text>'
            f'<text x="50%" y="62%" text-anchor="middle" font-size="11" fill="#8EA2BF">NDVI</text></svg>')


def _tile(label, value, sub=""):
    return (f'<div class="sat-tile"><div class="sat-muted">{label}</div>'
            f'<div class="sat-big" style="font-size:1.6rem">{value}</div>'
            f'<div class="sat-muted">{sub}&nbsp;</div></div>')


def _bar(label, pct, color):
    return (f'<div style="margin-top:10px"><div style="display:flex;justify-content:space-between;font-size:.88rem">'
            f'<span>{label}</span><b style="color:#F2F6FC">{pct:.0f}%</b></div>'
            f'<div class="sat-bar"><div class="sat-fill" style="width:{pct:.0f}%;background:{color}"></div></div></div>')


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
    t1, t2, t3 = st.columns([2.2, 1.1, 2.4], gap="medium")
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
        st.markdown(f'<div class="sat-warn">{t("sx_unreachable")}</div>', unsafe_allow_html=True)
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
def _left_panel(ctx):
    field, cur = ctx["field"], ctx["cur"]
    lon, lat = F.centroid(field["geometry"])
    n = cur["ndvi"]
    st.markdown(f'<div class="sat-muted">{t("sx_field")}</div>'
                f'<h3 style="margin:2px 0 8px">{field["name"]}</h3>', unsafe_allow_html=True)
    if field.get("example"):
        st.markdown(f'<div class="sat-warn" style="margin-bottom:10px">{t("sx_example")}</div>', unsafe_allow_html=True)
    st.markdown(
        f'<div class="sat-tile" style="margin-bottom:10px"><div class="sat-muted">{t("sx_location")}</div>'
        f'<div style="color:#F2F6FC;font-weight:600">{field["region"]}</div>'
        f'<div class="sat-muted">{abs(lat):.4f}°{"N" if lat >= 0 else "S"}, {abs(lon):.4f}°{"E" if lon >= 0 else "W"}</div></div>'
        f'<div style="display:grid;grid-template-columns:1fr 1fr;gap:10px">'
        + _tile(t("sx_area"), f"{field['area_ha']:.1f} ha")
        + _tile(t("sx_crop"), _crop_label(field.get("crop", "")))
        + "</div>", unsafe_allow_html=True)
    st.markdown('<div style="display:grid;grid-template-columns:1fr 1fr;gap:10px;margin-top:10px">'
                + _tile(t("sx_ndvi_avg"), f"{n['mean']:.2f}")
                + _tile(t("sx_ndvi_min"), f"{n['min']:.2f}")
                + _tile(t("sx_ndvi_max"), f"{n['max']:.2f}")
                + _tile(t("sx_ndvi_std"), f"{n['std']:.2f}")
                + "</div>", unsafe_allow_html=True)
    bars = "".join(_bar(t(CAT_KEY[k]), n["dist"][k], CAT_COLOR[k]) for k in ["high", "medium", "low", "very_low"])
    st.markdown(f'<div style="margin-top:14px"><div class="sat-muted">{t("sx_dist")}</div>{bars}'
                f'<div class="sat-muted" style="margin-top:8px">{t("sx_pixels_note")}: {cur["usable"] * 100:.0f}%</div></div>',
                unsafe_allow_html=True)


def _right_panel(ctx):
    cur = ctx["cur"]
    st.markdown(f'<h4 style="margin:0 0 6px">{t("sx_layers")}</h4>', unsafe_allow_html=True)
    layers = {}
    for key, label in [("true", "sx_l_true"), ("ndvi", "sx_l_ndvi"), ("ndre", "sx_l_ndre"), ("savi", "sx_l_savi")]:
        layers[key] = st.toggle(t(label), value=LAYER_DEFAULTS[key], key=f"sat_lyr_{key}")
    for key, label, note in [("moist", "sx_l_moist", "sx_not_conn_moist"), ("elev", "sx_l_elev", "sx_not_conn_elev")]:
        st.toggle(t(label), value=False, disabled=True, key=f"sat_lyr_{key}")
        st.markdown(f'<div class="sat-muted" style="margin:-6px 0 6px">{t(note)}</div>', unsafe_allow_html=True)
    layers["bound"] = st.toggle(t("sx_l_bound"), value=LAYER_DEFAULTS["bound"], key="sat_lyr_bound")
    st.markdown(f'<div style="margin-top:14px" class="sat-tile"><h4 style="margin:0">{t("sx_legend")}</h4>'
                + "".join(
                    f'<div class="sat-legend-row"><span class="sat-swatch" style="background:{CAT_COLOR[k]}"></span>'
                    f'<span style="flex:1">{t(CAT_KEY[k])}</span><b style="color:#F2F6FC">{cur["ndvi"]["dist"][k]:.0f}%</b></div>'
                    for k in ["high", "medium", "low", "very_low"])
                + f'<div class="sat-muted" style="margin-top:6px">{t("sx_legend_note")}</div></div>',
                unsafe_allow_html=True)
    st.markdown(f'<div class="sat-tile" style="margin-top:14px;text-align:center"><div class="sat-muted">{t("sx_gauge")}</div>'
                f'<div style="margin-top:6px">{_ring(cur["ndvi"]["mean"])}</div></div>', unsafe_allow_html=True)
    return layers


def _map_panel(ctx, layers):
    field, cur_b = ctx["field"], ctx["cur_b"]
    lon, lat = F.centroid(field["geometry"])
    m = MV.dashboard_map((lon, lat), 14, field["geometry"], cur_b, layers)
    st_folium(m, height=520, use_container_width=True, returned_objects=[], key="sat_map")
    cloud = f"{ctx['cur']['tile_cloud']:.0f}"
    usable_pct = f"{ctx['cur']['usable'] * 100:.0f}"
    st.markdown(f'<div class="sat-muted">{t("sx_map_hint")} · {t("sx_basemap")}</div>'
                f'<div class="sat-muted">{t("sx_obs_info", c=cloud, u=usable_pct)}</div>', unsafe_allow_html=True)


def _kpis(ctx):
    cur = ctx["cur"]
    flags = len(A.indicators(cur, ctx["prev"], ctx["ly"], ctx["cur_b"], ctx["prev_b"]))
    usable_n = len(ctx["usable"])
    cols = st.columns(4, gap="medium")
    tiles = [(t("sx_ov_kpi_fields"), str(len(ctx.get("fields", [])) or ""), ""),
             (t("sx_ov_kpi_obs"), str(usable_n), t("sx_usable_count", u=usable_n, n=len(ctx["rows"]))),
             (t("sx_ov_kpi_latest"), fmt_date(date.fromisoformat(cur["date"])), str(date.fromisoformat(cur["date"]).year)),
             (t("sx_ov_kpi_flags"), str(flags), "" if flags else t("sx_ov_flags_none"))]
    for col, (lab, val, sub) in zip(cols, tiles):
        with col.container(key=f"sat_card_kpi_{lab[:6]}"):
            st.markdown(f'<div class="sat-muted">{lab}</div><div class="sat-big" style="font-size:1.8rem">{val}</div>'
                        f'<div class="sat-muted">{sub}&nbsp;</div>', unsafe_allow_html=True)


def _comparison(ctx):
    cur, prev, ly = ctx["cur"], ctx["prev"], ctx["ly"]
    st.markdown(f'<h3 style="margin:22px 0 8px">{t("sx_compare")}</h3>', unsafe_allow_html=True)
    if prev is None and ly is None:
        st.markdown(f'<div class="sat-info">{t("sx_cmp_missing")}</div>', unsafe_allow_html=True)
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
            c1, c2 = st.columns(2, gap="medium")
            c1.markdown(_tile(t("sx_cmp_drop"), f"{ch['share_drop']:.0f}%"), unsafe_allow_html=True)
            c2.markdown(_tile(t("sx_cmp_gain"), f"{ch['share_gain']:.0f}%"), unsafe_allow_html=True)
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
        fig.add_trace(go.Scatter(x=x + x[::-1], y=hi + lo[::-1], fill="toself", fillcolor="rgba(127,214,126,0.10)",
                                 line=dict(color="rgba(0,0,0,0)"), name=t("sx_ts_band"), hoverinfo="skip"))
        fig.add_trace(go.Scatter(x=x, y=mean, mode="lines+markers", line=dict(color="#7FD67E", width=3),
                                 marker=dict(size=7, color="#CFE37A"), name=t("sx_gauge")))
        fig.update_layout(height=300, margin=dict(l=8, r=8, t=28, b=8), paper_bgcolor="rgba(0,0,0,0)",
                          plot_bgcolor="rgba(0,0,0,0)", font=dict(color="#C5D3E6", family="Inter, sans-serif"),
                          title=dict(text=t("sx_ts"), font=dict(size=15, color="#F2F6FC")), showlegend=False,
                          yaxis=dict(range=[-0.1, 1.0], gridcolor="#17294A", title=t("sx_ts_axis")),
                          xaxis=dict(gridcolor="#17294A"))
        st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})


def _analysis(ctx):
    cur, prev, ly = ctx["cur"], ctx["prev"], ctx["ly"]
    st.markdown(f'<h3 style="margin:6px 0 8px">{t("sx_analysis")}</h3>'
                f'<div class="sat-warn" style="margin-bottom:12px">{t("sx_disclaimer")}</div>', unsafe_allow_html=True)
    found = A.indicators(cur, prev, ly, ctx["cur_b"], ctx["prev_b"])
    zone, zshare = A.zone_hint(ctx["cur_b"])
    st.markdown(f'<h4 style="margin:10px 0 6px">{t("sx_ind_title")}</h4>', unsafe_allow_html=True)
    if not found:
        st.markdown(f'<div class="sat-info">{t("sx_ind_none")}</div>', unsafe_allow_html=True)
    for i, f in enumerate(found):
        color = LEVEL_COLOR[f["level"]]
        with st.container(key=f"sat_card_ind_{i}"):
            st.markdown(f'<span class="sat-chip" style="background:{color}">{t(LEVEL_KEY[f["level"]])}</span>'
                        f'<div style="margin-top:8px;color:#F2F6FC;font-weight:600">{t(f["key"], **f["params"])}</div>'
                        f'<div class="sat-muted" style="margin-top:6px">{t(f["rec"])}</div>', unsafe_allow_html=True)
    if zone:
        st.markdown(f'<div class="sat-info" style="margin-top:12px">{t("sx_zone", z=t("sx_zone_" + zone))}</div>',
                    unsafe_allow_html=True)
    st.markdown(f'<h4 style="margin:14px 0 6px">{t("sx_rec_title")}</h4>', unsafe_allow_html=True)
    if zone:
        st.markdown(f'<div class="sat-info">{t("rec_inspect", z=t("sx_zone_" + zone))}</div>', unsafe_allow_html=True)
    if not found:
        st.markdown(f'<div class="sat-info">{t("rec_none")}</div>', unsafe_allow_html=True)
    st.markdown(f'<div class="sat-muted" style="margin-top:10px">{t("sx_ind_refs")}</div>', unsafe_allow_html=True)


# ---------------------------------------------------------------- other sections
def _fields_section(fields):
    st.markdown(f'<h2 style="margin:0 0 8px">{t("sx_nav_fields")}</h2>', unsafe_allow_html=True)
    with st.container(key="sat_card_list"):
        st.markdown(f'<h4 style="margin:0 0 8px">{t("sx_f_saved")}</h4>', unsafe_allow_html=True)
        if not fields:
            st.info(t("sx_f_none"))
        else:
            df = pd.DataFrame([{t("sx_f_name"): f["name"], t("sx_f_region"): f["region"],
                                t("sx_f_crop"): _crop_label(f.get("crop", "")), t("sx_f_area_col"): f["area_ha"],
                                t("sx_f_source"): t({"drawn": "sx_src_draw", "uploaded": "sx_src_upload",
                                                     "example": "sx_src_example"}.get(f["source"], "sx_src_example"))}
                               for f in fields])
            st.dataframe(df, hide_index=True, width="stretch")
            with st.container(key="sat_card_delete"):
                pick = st.selectbox(t("sx_f_delete_pick"), [f["id"] for f in fields], key="sat_del_pick",
                                    format_func=lambda i: next(f["name"] for f in fields if f["id"] == i))
                if st.button(t("sx_f_delete"), key="sat_del_btn"):
                    fields[:] = [f for f in fields if f["id"] != pick]
                    F.save_fields(fields)
                    st.session_state.pop("sat_obs", None)
                    st.success(t("sx_f_gone"))
                    st.rerun()

    with st.container(key="sat_card_add"):
        st.markdown(f'<h4 style="margin:0 0 6px">{t("sx_f_add")}</h4>', unsafe_allow_html=True)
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
    st.markdown(f'<h2 style="margin:0 0 8px">{t("sx_soil_title")}</h2>', unsafe_allow_html=True)
    st.markdown(f'<div class="sat-info">{t("sx_soil_text")}</div>', unsafe_allow_html=True)


def _reports_section(fields):
    st.markdown(f'<h2 style="margin:0 0 8px">{t("sx_rep_title")}</h2>', unsafe_allow_html=True)
    if not fields:
        st.info(t("sx_f_none"))
        return
    pick = st.selectbox(t("sx_field"), [f["id"] for f in fields], key="sat_rep_field",
                        format_func=lambda i: next(f["name"] for f in fields if f["id"] == i))
    field = next(f for f in fields if f["id"] == pick)
    try:
        with st.spinner(t("sx_loading")):
            data = SV.observation_list(json.dumps(field["geometry"], sort_keys=True), 90, date.today().isoformat())
    except S.SentinelError:
        st.error(t("sx_unreachable"))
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
    st.markdown(f'<div class="sat-muted">{t("sx_rep_note")}</div>', unsafe_allow_html=True)
    st.dataframe(df, hide_index=True, width="stretch")
    c1, c2 = st.columns(2)
    c1.download_button(t("sx_rep_csv"), df.to_csv(index=False).encode("utf-8"),
                       file_name=f"{field['name']}_observations.csv", mime="text/csv")
    c2.download_button(t("sx_rep_geo"), json.dumps({"type": "Feature", "properties": {"name": field["name"]},
                                                     "geometry": field["geometry"]}, ensure_ascii=False).encode("utf-8"),
                       file_name=f"{field['name']}.geojson", mime="application/geo+json")


def _settings_section():
    st.markdown(f'<h2 style="margin:0 0 8px">{t("sx_nav_settings")}</h2>', unsafe_allow_html=True)
    ok = SV.service_reachable()
    st.markdown(f'<div class="sat-tile"><h4 style="margin:0 0 6px">{t("sx_set_title")}</h4>'
                f'<p>{t("sx_set_src")}</p>'
                f'<p><b style="color:{"#7FD67E" if ok else "#E0664F"}">{t("sx_set_status")}: '
                f'{t("sx_set_ok") if ok else t("sx_set_bad")}</b></p>'
                f'<p>{t("sx_set_gee")}</p><p class="sat-muted">{t("sx_set_limits")}</p></div>', unsafe_allow_html=True)


# ---------------------------------------------------------------- page
def render():
    fields = _seed_example(F.load_fields())
    pages = st.session_state.get("_pages", {})
    st.markdown(DARK_CSS, unsafe_allow_html=True)
    with st.container(key="sat_root"):
        col_nav, col_body = st.columns([1.0, 6.0], gap="medium")
        with col_nav:
            with st.container(key="sat_nav"):
                st.markdown(f'<div class="sat-muted" style="margin:4px 0 8px;letter-spacing:.12em;text-transform:uppercase">'
                            f'{t("sx_title")}</div>', unsafe_allow_html=True)
                section = st.radio("nav", SECTIONS, key="sat_section", label_visibility="collapsed",
                                   format_func=lambda s: f"{ICON[s]}  {_nav(s)}")
        with col_body:
            if section == "alerts":
                st.markdown(f'<h2 style="margin:0 0 10px">{_nav("alerts")}</h2>', unsafe_allow_html=True)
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

            st.markdown(f'<h2 style="margin:0 0 4px">{_nav(section)}</h2>'
                        f'<div class="sat-muted" style="margin-bottom:10px">{t("sx_sub")}</div>', unsafe_allow_html=True)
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
            L, M, R = st.columns([2.05, 3.9, 2.0], gap="medium")
            with R:
                with st.container(key="sat_card_right"):
                    layers = _right_panel(ctx)
            with L:
                with st.container(key="sat_card_left"):
                    _left_panel(ctx)
            with M:
                with st.container(key="sat_card_map"):
                    _map_panel(ctx, layers)
            if section in ("overview", "monitor"):
                _comparison(ctx)
            ui.footer()
