"""Complaint submission page with optional live AI preview and receipt."""

from __future__ import annotations

import streamlit as st

from database.db import create_complaint
from src.config import (
    CHANNELS,
    MAX_DESCRIPTION_LENGTH,
    MAX_TITLE_LENGTH,
)
from src.nlp_engine import analyze_complaint
from src.utils import format_timestamp, safe_html
from src.validators import validate_complaint_submission
from ui.components import (
    render_analysis_panel,
    render_hero,
    render_section_header,
)


def render_submit_complaint_page() -> None:
    """Render the complaint intake form, AI preview, and confirmation receipt."""
    render_hero(
        pill="Citizen & Customer Intake",
        title="Submit a Complaint",
        subtitle=(
            "Describe your issue clearly. Our AI engine will automatically classify the complaint, "
            "measure sentiment and urgency, assign priority and SLA, route it to the right department, "
            "and issue a unique tracking ID."
        ),
    )

    # Show confirmation receipt if a complaint was just submitted
    last_receipt = st.session_state.get("last_submission_receipt")
    if last_receipt:
        record = last_receipt["record"]
        analysis = last_receipt["analysis"]
        st.markdown(
            f"""
            <div class="receipt-box">
                <div style="font-size:0.82rem;font-weight:700;color:#059669;text-transform:uppercase;letter-spacing:0.05em;">
                    Complaint Submitted Successfully
                </div>
                <div style="font-size:0.95rem;color:#334155;margin:0.35rem 0 0.65rem 0;">
                    Save this unique tracking ID to check progress and department updates at any time:
                </div>
                <div class="tracking-id-display">{safe_html(record['complaint_id'])}</div>
                <div style="font-size:0.83rem;color:#475569;margin-top:0.6rem;">
                    Submitted: {safe_html(format_timestamp(record['created_at']))} &nbsp;&middot;&nbsp;
                    Assigned Department: <strong>{safe_html(record['assigned_department'])}</strong> &nbsp;&middot;&nbsp;
                    Status: <strong>{safe_html(record['status'])}</strong>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        act1, act2, _ = st.columns([1.3, 1.3, 2.4])
        with act1:
            if st.button("Track This Complaint", type="primary", width="stretch"):
                st.session_state["prefill_tracking_id"] = record["complaint_id"]
                st.session_state["pending_nav_page"] = "Track Complaint"
                st.rerun()
        with act2:
            if st.button("Submit Another Complaint", width="stretch"):
                st.session_state.pop("last_submission_receipt", None)
                st.session_state.pop("ai_preview_result", None)
                st.rerun()

        render_section_header("AI Triage Summary", "Automated assessment generated for your complaint.")
        render_analysis_panel(analysis, show_probability_chart=True)
        return

    render_section_header(
        "Complaint Details",
        "Fields marked with * are required. Preview AI analysis before submitting if desired.",
    )

    with st.form("complaint_submission_form", clear_on_submit=False):
        col1, col2 = st.columns(2)
        with col1:
            full_name = st.text_input("Full Name *", placeholder="e.g., Priya Nair", max_chars=100)
            email = st.text_input("Email Address *", placeholder="e.g., priya.nair@example.com", max_chars=150)
            channel = st.selectbox("Submission Channel *", CHANNELS, index=0)
        with col2:
            phone = st.text_input("Phone Number (optional)", placeholder="e.g., +91 98765 43210", max_chars=25)
            location = st.text_input("Location / Branch (optional)", placeholder="e.g., Downtown Branch / Floor 3", max_chars=150)
            reference_number = st.text_input("Order / Ticket / Invoice Ref (optional)", placeholder="e.g., INV-2026-4821", max_chars=60)

        title = st.text_input(
            "Complaint Subject *",
            placeholder="Brief summary (e.g., Charged twice for monthly subscription)",
            max_chars=MAX_TITLE_LENGTH,
        )
        description = st.text_area(
            "Detailed Description *",
            placeholder=(
                "Include what happened, when it occurred, any impact or safety risk, "
                "and previous follow-up attempts..."
            ),
            height=170,
            max_chars=MAX_DESCRIPTION_LENGTH,
        )

        btn_col1, btn_col2, _ = st.columns([1.2, 1.4, 2.2])
        with btn_col1:
            preview_clicked = st.form_submit_button("Preview AI Analysis", width="stretch")
        with btn_col2:
            submit_clicked = st.form_submit_button(
                "Submit Complaint",
                type="primary",
                width="stretch",
            )

    if preview_clicked or submit_clicked:
        is_valid, errors, cleaned = validate_complaint_submission(
            full_name=full_name,
            email=email,
            phone=phone,
            channel=channel,
            title=title,
            description=description,
            location=location,
            reference_number=reference_number,
        )
        if not is_valid:
            st.error("Please fix the following issues before continuing:\n- " + "\n- ".join(errors))
            return

        with st.spinner("Running AI classification, sentiment, urgency, and routing analysis..."):
            analysis = analyze_complaint(cleaned["title"], cleaned["description"])

        if preview_clicked:
            st.session_state["ai_preview_result"] = analysis
            st.success("AI preview generated below. Review the assessment and click **Submit Complaint** when ready.")
        elif submit_clicked:
            try:
                record = create_complaint(cleaned, analysis)
            except Exception as exc:
                st.error(f"Could not save your complaint due to a database error: {exc}")
                return
            st.session_state["last_submission_receipt"] = {
                "record": record,
                "analysis": analysis,
            }
            st.session_state.pop("ai_preview_result", None)
            st.rerun()

    preview = st.session_state.get("ai_preview_result")
    if preview:
        render_section_header(
            "AI Analysis Preview (Not Yet Submitted)",
            "Click 'Submit Complaint' above to permanently record this complaint and generate a tracking ID.",
        )
        render_analysis_panel(preview, show_probability_chart=True)
