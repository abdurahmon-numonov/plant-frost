"""Plant + Frost: entry point. Sets the language, the look and the page navigation.

Run locally:  streamlit run app.py
Pages live in views/. Shared text is in i18n.py, the science in core.py, the look in ui.py.
"""
import streamlit as st

import ui
from i18n import DEFAULT_LANG, LANGS, t
from views import advisor, alerts, explore, home, method, satellite

st.set_page_config(page_title="Plant + Frost", page_icon="🌱", layout="wide",
                   initial_sidebar_state="collapsed")

# Language switch sits at the top of every page, always visible (the sidebar starts collapsed).
st.markdown('<div style="height:58px"></div>', unsafe_allow_html=True)  # keep clear of the top navigation bar
_, lang_col = st.columns([3, 2])
with lang_col:
    choice = st.radio("🌐 Language / Til / Язык", list(LANGS), index=DEFAULT_LANG, key="lang_pick",
                      horizontal=True, label_visibility="collapsed")
st.session_state["lang"] = LANGS[choice]
ui.inject_css()

pages = {
    "home": st.Page(home.render, title=t("nav_home"), url_path="home", default=True),
    "explore": st.Page(explore.render, title=t("nav_explore"), url_path="explore"),
    "advisor": st.Page(advisor.render, title=t("nav_recommend"), url_path="advisor"),
    "alerts": st.Page(alerts.render, title=t("nav_alerts"), url_path="alerts"),
    "method": st.Page(method.render, title=t("nav_method"), url_path="method"),
    "satellite": st.Page(satellite.render, title=t("nav_satellite"), url_path="satellite"),
}
st.session_state["_pages"] = pages
st.navigation(list(pages.values()), position="top").run()
