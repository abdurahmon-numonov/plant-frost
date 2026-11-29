"""Early warnings: 7-day risk by threat, a day-by-day timeline, and a subscription form."""
import re

import streamlit as st

import ui
from core import CROPS, REGIONS, load_region, threats, timeline
from i18n import fmt_date, region_name, t, weekday

PHONE = re.compile(r"^\+998\d{9}$")
TELEGRAM = re.compile(r"^@[A-Za-z0-9_]{4,}$")
EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
FLAG_KEY = {"frost": "th_frost", "heat": "th_heat", "rain": "th_rain"}
FLAG_COLOR = {"frost": "#2C4F3B", "heat": "#B25A2B", "rain": "#4A6C8C"}


def _value_text(th):
    if th["key"] == "frost":
        return f"{th['value']:.1f}°C"
    if th["key"] == "heat":
        return f"{th['value']:.1f}°C"
    if th["key"] == "rain":
        return f"{th['value']:.0f} mm"
    return f"{max(0.0, th['value']):.0f} mm"


def _threat_card(th):
    key = th["key"]
    level = th["level"]
    when = fmt_date(th["day"]) if th["day"] is not None else ""
    value = _value_text(th)
    title = t("th_" + key)
    if th["off"]:
        body = t("off_t")
    else:
        body = f"{value}" + (f" · {when}" if when else "")
    st.markdown(
        f'<div class="eyebrow">{title}</div>'
        f'<div style="display:flex;justify-content:space-between;align-items:center;margin-top:6px">'
        f'<div class="serif" style="font-size:1.45rem;font-weight:700">{body}</div>{ui.risk_chip(level)}</div>'
        f'{ui.level_bar(level)}'
        f'<p style="margin:12px 0 4px;font-weight:600">{t("tw_" + key)}</p>'
        f'<p class="note" style="margin:0">{t("al_do")}: {t("tk_" + key)}</p>',
        unsafe_allow_html=True)


def _timeline_row(row):
    chips = "".join(
        f'<span class="chip" style="--c:{FLAG_COLOR[f]};margin-right:6px">{t(FLAG_KEY[f])}</span>'
        for f in row["flags"]) or f'<span class="note">{t("al_none_day")}</span>'
    return (f'<div style="display:grid;grid-template-columns:110px 1fr;gap:12px;align-items:center;'
            f'padding:10px 0;border-top:1px dashed #E2D9C4">'
            f'<div><b>{weekday(row["date"])}</b><div class="note">{fmt_date(row["date"])}</div></div>'
            f'<div><div class="note">🌙 {row["tmin"]:.0f}° · ☀️ {row["tmax"]:.0f}° · 🌧 {row["rain"]:.0f} mm</div>'
            f'<div style="margin-top:6px">{chips}</div></div></div>')


def _subscribe():
    st.markdown(f'<div class="eyebrow" style="margin-top:8px">{t("al_sub_title")}</div>', unsafe_allow_html=True)
    with st.form("subscribe_form", border=True):
        names = list(REGIONS)
        region = st.selectbox(t("al_sub_region"), names,
                              index=names.index(st.session_state.get("region", "Fergana")), key="sub_region",
                              format_func=region_name)
        channel = st.radio(t("al_sub_channel"), ["sms", "telegram", "email"], horizontal=True, key="sub_channel",
                           format_func=lambda c: t({"sms": "ch_sms", "telegram": "ch_telegram", "email": "ch_email"}[c]))
        contact = st.text_input(t("al_sub_contact"), key="sub_contact")
        ok_btn = st.form_submit_button(t("al_sub_btn"), type="primary")
    if ok_btn:
        value = contact.strip().replace(" ", "").replace("-", "")
        valid = {"sms": PHONE.match(value), "telegram": TELEGRAM.match(value), "email": EMAIL.match(value)}[channel]
        if not valid:
            st.error(t("al_err_contact"))
        else:
            st.success(t("al_sub_ok", r=region_name(region)))
    st.caption(t("al_sub_demo"))


def render():
    st.markdown(f'<h1 style="margin-bottom:4px">{t("al_title")}</h1>'
                f'<p class="lead" style="margin-top:0">{t("al_intro")}</p>', unsafe_allow_html=True)
    c1, c2 = st.columns(2)
    with c1:
        region = ui.pick_region("al_region", t("pick_region"))
    with c2:
        crop_key = ui.pick_crop("al_crop", t("al_crop"))
    crop = CROPS[crop_key]

    loaded = load_region(region)
    if loaded is None:
        st.error(t("api_error"))
        _subscribe()
        ui.footer()
        return
    fc, hist, offline = loaded
    ths = threats(fc, crop)

    st.markdown(f'<div class="section" style="padding-bottom:4px"><h2 style="margin:0">{t("al_summary")}</h2></div>',
                unsafe_allow_html=True)
    cols = st.columns(2, gap="medium")
    for i, th in enumerate(ths):
        with cols[i % 2].container(border=True, key=f"card_th_{th['key']}"):
            _threat_card(th)

    st.markdown(f'<div class="section" style="padding-bottom:4px"><h2 style="margin:0">{t("al_timeline")}</h2></div>',
                unsafe_allow_html=True)
    with st.container(border=True, key="card_timeline"):
        for row in timeline(fc, crop):
            st.markdown(_timeline_row(row), unsafe_allow_html=True)
    st.markdown(f'<div class="note" style="margin-top:8px">{t("al_live")}</div>', unsafe_allow_html=True)
    if offline:
        st.caption("⚠️ " + t("offline"))

    _subscribe()
    ui.footer()
