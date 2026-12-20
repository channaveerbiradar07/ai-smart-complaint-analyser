"""Home page for AI Smart Complaint Analyser 2.0."""

from __future__ import annotations

import streamlit as st

from database.db import get_summary_metrics
from src.config import APP_NAME, CATEGORY_DEPARTMENT_MAP
from src.utils import format_hours_duration, safe_html
from ui.components import render_hero, render_kpi_card, render_section_header


def render_home_page() -> None:
    """Render the professional landing page backed strictly by live SQLite stats."""
    render_hero(
        pill="Intelligent Complaint Management",
        title=APP_NAME,
        subtitle=(
            "Submit, classify, prioritize, and track complaints with real machine learning "
            "classification, sentiment & urgency detection, automated department routing, "
            "and transparent SLA tracking — all persisted securely in SQLite."
        ),
    )

    cta1, cta2, cta3, _ = st.columns([1.2, 1.2, 1.2, 2.0])
    with cta1:
        if st.button("Submit a Complaint", type="primary", width="stretch"):
            st.session_state["pending_nav_page"] = "Submit Complaint"
            st.rerun()
    with cta2:
        if st.button("Track Status by ID", width="stretch"):
            st.session_state["pending_nav_page"] = "Track Complaint"
            st.rerun()
    with cta3:
        if st.button("Admin Portal", width="stretch"):
            st.session_state["pending_nav_page"] = "Admin Portal"
            st.rerun()

    # Live database metrics (never fake statistics)
    render_section_header(
        "Live System Snapshot",
        "Real-time figures calculated directly from the SQLite complaints database.",
    )
    metrics = get_summary_metrics()
    k1, k2, k3, k4 = st.columns(4)
    with k1:
        render_kpi_card(
            "Total Complaints",
            str(metrics["total"]),
            "Recorded permanently in SQLite",
            accent="#1D4ED8",
        )
    with k2:
        render_kpi_card(
            "Active / Open",
            str(metrics["open"]),
            f"{metrics['escalated']} escalated",
            accent="#0284C7",
        )
    with k3:
        res_rate = (
            f"{metrics['resolution_rate']:.1f}% resolution rate"
            if metrics["resolution_rate"] is not None
            else "No complaints yet"
        )
        render_kpi_card(
            "Resolved / Closed",
            str(metrics["resolved"]),
            res_rate,
            accent="#059669",
        )
    with k4:
        avg_res = format_hours_duration(metrics["avg_resolution_hours"])
        avg_sub = (
            f"{metrics['critical_high']} open P1/P2 items"
            if metrics["total"] > 0
            else "Awaiting resolved cases"
        )
        render_kpi_card(
            "Avg Resolution Time",
            avg_res,
            avg_sub,
            accent="#EA580C" if metrics["critical_high"] > 0 else "#475569",
        )

    if metrics["total"] == 0:
        st.info(
            "The database currently has **0 complaints**. Submit your first complaint to watch "
            "live AI classification, SLA tracking, and analytics update automatically."
        )

    # How it works section
    render_section_header(
        "How Our AI Triage Engine Works",
        "Every submitted complaint passes through a transparent four-stage analysis pipeline.",
    )
    steps = [
        ("1", "ML Category Classification", "TF-IDF n-grams and Logistic Regression classify each complaint across 8 domains with calibrated confidence scores."),
        ("2", "Sentiment & Polarity", "VADER lexical scoring calibrated for complaint terminology detects negative emotional intensity in real time."),
        ("3", "Urgency & Priority Matrix", "Safety hazards, security risks, outages, legal cues, and repeat delays combine into an objective P1–P4 SLA priority."),
        ("4", "Smart Department Routing", "Primary and backup teams are recommended automatically, and every status change is logged in a full audit trail."),
    ]
    cols = st.columns(4)
    for col, (num, title, desc) in zip(cols, steps):
        with col:
            st.markdown(
                f"""
                <div class="feature-card">
                    <div class="feature-step">{safe_html(num)}</div>
                    <div class="feature-title">{safe_html(title)}</div>
                    <div class="feature-desc">{safe_html(desc)}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

    # Supported Categories & Departments
    render_section_header(
        "Supported Complaint Categories & Routing",
        "Automated mapping between AI-detected categories and responsible departments.",
    )
    items = list(CATEGORY_DEPARTMENT_MAP.items())
    for start in range(0, len(items), 4):
        row_cols = st.columns(4)
        for col, (cat, info) in zip(row_cols, items[start: start + 4]):
            with col:
                st.markdown(
                    f"""
                    <div class="feature-card" style="border-top:3px solid #3B82F6;">
                        <div class="feature-title" style="color:#1E3A8A;font-size:0.95rem;">{safe_html(cat)}</div>
                        <div style="font-size:0.80rem;font-weight:600;color:#1D4ED8;margin-bottom:0.35rem;">
                            {safe_html(info['department'])}
                        </div>
                        <div class="feature-desc" style="font-size:0.82rem;">{safe_html(info['description'])}</div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
