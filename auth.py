"""Supabase email/password authentication for Plant + Frost.

Configure SUPABASE_URL and SUPABASE_ANON_KEY in Streamlit secrets.
A Supabase client is kept in each Streamlit browser session (never shared globally).
"""
import streamlit as st
from supabase import create_client


def _settings():
    try:
        url = st.secrets.get("SUPABASE_URL") or st.secrets.get("supabase", {}).get("url")
        key = st.secrets.get("SUPABASE_ANON_KEY") or st.secrets.get("supabase", {}).get("anon_key")
    except Exception:
        return None, None
    return url, key


def _client():
    client = st.session_state.get("_supabase_client")
    if client is not None:
        return client

    url, key = _settings()
    if not url or not key:
        return None

    client = create_client(url, key)
    st.session_state["_supabase_client"] = client
    return client


def _auth_styles():
    st.markdown(
        """
        <style>
        .auth-wrap { max-width: 520px; margin: 5vh auto 2rem; }
        .auth-brand { color: #55622F; font-size: .76rem; font-weight: 700;
                      letter-spacing: .16em; text-transform: uppercase; }
        .auth-title { color: #1E3A2C; font-family: 'Plus Jakarta Sans', sans-serif;
                      font-size: clamp(2rem, 4vw, 2.7rem); font-weight: 800;
                      letter-spacing: -.04em; margin: .35rem 0 .4rem; }
        .auth-copy { color: #5F6358; margin-bottom: 1.5rem; }
        </style>
        """,
        unsafe_allow_html=True,
    )


def _set_user(response):
    user = getattr(response, "user", None)
    session = getattr(response, "session", None)
    if user and session:
        st.session_state["authenticated_user"] = user
        st.rerun()


def require_auth():
    """Render sign-in/sign-up and return True only for an authenticated session."""
    if st.session_state.get("authenticated_user"):
        return True

    client = _client()
    if client is None:
        st.markdown(
            '<div class="auth-wrap"><div class="auth-brand">Plant + Frost</div>'
            '<div class="auth-title">Authentication setup required</div>'
            '<p class="auth-copy">Connect a Supabase project to enable accounts.</p></div>',
            unsafe_allow_html=True,
        )
        st.warning(
            "Add SUPABASE_URL and SUPABASE_ANON_KEY to your Streamlit secrets. "
            "See AUTH_SETUP.md for setup instructions."
        )
        return False

    _auth_styles()
    st.markdown(
        '<div class="auth-wrap"><div class="auth-brand">Plant + Frost</div>'
        '<div class="auth-title">Your fields, all in one place.</div>'
        '<p class="auth-copy">Sign in to continue to your frost and crop intelligence dashboard.</p></div>',
        unsafe_allow_html=True,
    )

    login_tab, signup_tab = st.tabs(["Sign in", "Create account"])

    with login_tab:
        with st.form("login_form"):
            email = st.text_input("Email address", placeholder="you@example.com")
            password = st.text_input("Password", type="password", placeholder="Your password")
            submitted = st.form_submit_button("Sign in", type="primary", use_container_width=True)
        if submitted:
            if not email.strip() or not password:
                st.error("Enter your email address and password.")
            else:
                try:
                    response = client.auth.sign_in_with_password(
                        {"email": email.strip(), "password": password}
                    )
                    _set_user(response)
                    st.error("We couldn't complete sign-in. Check your details and try again.")
                except Exception:
                    st.error("Sign-in failed. Check your details and try again.")

        with st.expander("Forgot your password?"):
            with st.form("reset_password_form"):
                reset_email = st.text_input("Account email", key="reset_email")
                reset_submitted = st.form_submit_button("Send reset email")
            if reset_submitted:
                if not reset_email.strip():
                    st.error("Enter your account email.")
                else:
                    try:
                        client.auth.reset_password_for_email(reset_email.strip())
                        st.success("If an account exists for that email, a password-reset message will be sent.")
                    except Exception:
                        st.error("We couldn't send the reset email. Please try again later.")

    with signup_tab:
        with st.form("signup_form"):
            full_name = st.text_input("Full name", placeholder="Your name")
            email = st.text_input("Email address", key="signup_email", placeholder="you@example.com")
            password = st.text_input("Password", type="password", key="signup_password",
                                     help="Use at least 8 characters.")
            confirm = st.text_input("Confirm password", type="password")
            submitted = st.form_submit_button("Create account", type="primary", use_container_width=True)
        if submitted:
            if not full_name.strip() or not email.strip() or not password:
                st.error("Complete all fields to create your account.")
            elif len(password) < 8:
                st.error("Your password must contain at least 8 characters.")
            elif password != confirm:
                st.error("The passwords do not match.")
            else:
                try:
                    response = client.auth.sign_up({
                        "email": email.strip(),
                        "password": password,
                        "options": {"data": {"full_name": full_name.strip()}},
                    })
                    if getattr(response, "session", None):
                        _set_user(response)
                    else:
                        st.success("Account created. Check your email to confirm your address, then sign in.")
                except Exception:
                    st.error("We couldn't create the account. Check the email and password requirements, then try again.")

    return False


def render_account_controls():
    """Show the signed-in account and a logout action in the sidebar."""
    user = st.session_state.get("authenticated_user")
    if not user:
        return

    email = getattr(user, "email", None) or "Signed-in user"
    with st.sidebar:
        st.caption("SIGNED IN")
        st.write(email)
        if st.button("Sign out", use_container_width=True):
            client = _client()
            try:
                if client:
                    client.auth.sign_out()
            finally:
                st.session_state.pop("authenticated_user", None)
                st.session_state.pop("_supabase_client", None)
                st.rerun()
