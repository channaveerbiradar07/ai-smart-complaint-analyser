"""Main Streamlit entry point for AI Smart Complaint Analyser 2.0."""

from __future__ import annotations

import streamlit as st

from database.db import get_summary_metrics, init_db
from src.auth import bootstrap_admin_from_env, is_session_valid
from src.config import APP_NAME, APP_SHORT_NAME, APP_VERSION
from src.utils import safe_html
from ui.admin_dashboard import render_admin_dashboard
from ui.admin_login import render_admin_login_page
from ui.home import render_home_page
from ui.styles import inject_custom_css
from ui.submit_complaint import render_submit_complaint_page
from ui.track_complaint import render_track_complaint_page

st.set_page_config(
    page_title=APP_NAME,
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded",
)

NAV_OPTIONS = [
    "Home",
    "Submit Complaint",
    "Track Complaint",
    "Admin Portal",
]


def _bootstrap_app() -> None:
    """Initialize SQLite schema and optional env/secrets-based admin account once."""
    import os

    init_db()
    # Support Streamlit Community Cloud secrets as optional fallback for admin bootstrap
    try:
        for key in ("ADMIN_USERNAME", "ADMIN_PASSWORD", "ADMIN_FULL_NAME"):
            if not os.getenv(key) and key in st.secrets:
                os.environ[key] = str(st.secrets[key])
    except Exception:
        # No local secrets.toml configured — first-time UI setup will handle admin creation
        pass
    bootstrap_admin_from_env()


def main() -> None:
    _bootstrap_app()
    inject_custom_css()

    # Validate admin session timeout
    admin_user = st.session_state.get("admin_user")
    if admin_user and not is_session_valid(admin_user):
        st.session_state.pop("admin_user", None)
        admin_user = None
        st.warning("Your admin session expired due to timeout. Please sign in again.")

    # Apply programmatic navigation requests BEFORE creating the radio widget
    pending_nav = st.session_state.pop("pending_nav_page", None)
    if pending_nav in NAV_OPTIONS:
        st.session_state["nav_page"] = pending_nav
    elif "nav_page" not in st.session_state or st.session_state["nav_page"] not in NAV_OPTIONS:
        st.session_state["nav_page"] = "Home"

    # Sidebar Navigation
    with st.sidebar:
        st.markdown(
            f"""
            <div class="sidebar-brand">
                <p class="sidebar-brand-title">🛡️ {APP_SHORT_NAME}</p>
                <p class="sidebar-brand-sub">AI-Powered Complaint Management</p>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.divider()

        selected_page = st.radio(
            "Navigation",
            options=NAV_OPTIONS,
            key="nav_page",
            label_visibility="collapsed",
        )

        st.divider()
        live_metrics = get_summary_metrics()
        st.markdown(
            f"""
            <div class="sidebar-meta-box">
                <div style="font-weight:700;margin-bottom:0.3rem;">Live Database Status</div>
                <div>Total complaints: <strong>{live_metrics['total']}</strong></div>
                <div>Open queue: <strong>{live_metrics['open']}</strong></div>
                <div>Resolved: <strong>{live_metrics['resolved']}</strong></div>
                <div style="margin-top:0.35rem;font-size:0.72rem;color:#BFDBFE;">
                    Version {APP_VERSION} &middot; SQLite Local Store
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        if admin_user:
            st.markdown(
                f"""
                <div class="sidebar-meta-box" style="margin-top:0.6rem;">
                    <div style="font-weight:700;">Admin Session</div>
                    <div>{safe_html(admin_user['full_name'])}</div>
                    <div style="font-size:0.73rem;color:#BFDBFE;">Role: {safe_html(admin_user['role'])}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
            if st.button("Sign Out", width="stretch"):
                st.session_state.pop("admin_user", None)
                st.session_state["pending_nav_page"] = "Home"
                st.rerun()

    # Route pages
    if selected_page == "Home":
        render_home_page()
    elif selected_page == "Submit Complaint":
        render_submit_complaint_page()
    elif selected_page == "Track Complaint":
        render_track_complaint_page()
    elif selected_page == "Admin Portal":
        if admin_user:
            render_admin_dashboard(admin_user)
        else:
            render_admin_login_page()


if __name__ == "__main__":
    main()
