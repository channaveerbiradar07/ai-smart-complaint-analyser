"""Secure admin login and first-time administrator setup page."""

from __future__ import annotations

import streamlit as st

from database.db import get_admin_count
from src.auth import authenticate_admin, create_admin_account
from ui.components import render_hero, render_section_header


def render_admin_login_page() -> None:
    """Render either first-time admin setup (if no admin exists) or secure login."""
    has_admins = get_admin_count() > 0

    if not has_admins:
        render_hero(
            pill="First-Time Security Setup",
            title="Create Administrator Account",
            subtitle=(
                "No administrator account exists yet. For your security, AI Smart Complaint "
                "Analyser 2.0 does not ship with a hardcoded default password. Create your "
                "initial superadmin account below."
            ),
        )
        _, center, _ = st.columns([0.8, 1.8, 0.8])
        with center:
            render_section_header(
                "Initial Superadmin Registration",
                "Credentials are hashed using PBKDF2-HMAC-SHA256 with a random per-user salt.",
            )
            with st.form("initial_admin_setup_form"):
                full_name = st.text_input("Full Name *", placeholder="e.g., System Administrator")
                username = st.text_input("Username *", placeholder="e.g., admin")
                password = st.text_input(
                    "Password *",
                    type="password",
                    help="Min 8 characters with uppercase, lowercase, number, and special character.",
                )
                confirm = st.text_input("Confirm Password *", type="password")
                create_btn = st.form_submit_button(
                    "Create Administrator Account",
                    type="primary",
                    width="stretch",
                )

            if create_btn:
                if password != confirm:
                    st.error("Passwords do not match.")
                else:
                    ok, msg = create_admin_account(
                        username=username,
                        full_name=full_name,
                        password=password,
                        role="superadmin",
                    )
                    if ok:
                        st.success("Administrator account created! Please sign in with your new credentials.")
                        st.rerun()
                    else:
                        st.error(msg)
        return

    render_hero(
        pill="Restricted Management Portal",
        title="Administrator Sign In",
        subtitle=(
            "Sign in with your administrator credentials to manage complaints, update statuses, "
            "view live analytics, inspect AI model metrics, and export CSV reports."
        ),
    )

    _, center, _ = st.columns([0.9, 1.6, 0.9])
    with center:
        with st.form("admin_login_form"):
            username = st.text_input("Username", placeholder="Enter your admin username")
            password = st.text_input("Password", type="password", placeholder="Enter your password")
            login_btn = st.form_submit_button("Sign In", type="primary", width="stretch")

        if login_btn:
            ok, msg, session_user = authenticate_admin(username, password)
            if ok and session_user:
                st.session_state["admin_user"] = session_user
                st.success(f"Welcome back, {session_user['full_name']}!")
                st.rerun()
            else:
                st.error(msg)

        st.caption(
            "Security: Protected by PBKDF2-HMAC-SHA256 hashing, brute-force account lockout "
            "(5 failed attempts → 15 min lock), and automatic 60-minute session timeout."
        )
