"""Plant + Frost: entry point. Sets the language, authentication and page navigation.

Run locally:  streamlit run app.py
Pages live in views/. Shared text is in i18n.py, the science in core.py, the look in ui.py.
"""
import streamlit as st

import auth
import ui
from i18n import DEFAULT_LANG, LANG_CODES, LANGS, t
from views import advisor, alerts, explore, home, method, satellite

st.set_page_config(page_title="Plant + Frost", page_icon="🌱", layout="wide",
                   initial_sidebar_state="collapsed")

# Language switch: three boxes (EN, UZ, RU). ui.py pins it to the top-right corner of every page.
choice = st.radio("Language", list(LANGS), index=DEFAULT_LANG, key="lang_pick", horizontal=True,
                  format_func=LANG_CODES.get, label_visibility="collapsed")
st.session_state["lang"] = LANGS[choice]
ui.inject_css()

# Keep the existing dashboard behind authentication.
if not auth.require_auth():
    st.stop()

auth.render_account_controls()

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
