"""Complaint tracking page using unique complaint ID."""

from __future__ import annotations

import streamlit as st

from database.db import get_complaint_by_id, get_complaint_history
from src.config import PRIORITY_COLORS, SENTIMENT_COLORS, STATUS_COLORS, URGENCY_COLORS
from src.utils import (
    format_timestamp,
    remaining_sla_text,
    safe_html,
)
from src.validators import validate_tracking_id
from ui.components import (
    priority_badge,
    render_empty_state,
    render_hero,
    render_kpi_card,
    render_section_header,
    render_timeline,
    sentiment_badge,
    status_badge,
    urgency_badge,
)


def _render_progress_bar(status: str) -> None:
    """Render a simple visual workflow progress indicator."""
    steps = ["Submitted", "Under Review", "In Progress", "Resolved", "Closed"]
    if status == "Escalated":
        st.warning("This complaint is currently **Escalated** for priority management attention.")
        return
    if status == "Rejected":
        st.error("This complaint was **Rejected**. Please review the public response note below.")
        return

    current_idx = steps.index(status) if status in steps else 0
    progress_pct = ((current_idx + 1) / len(steps)) * 100
    labels_html = "".join(
        f'<span style="font-size:0.78rem;font-weight:{"800" if i <= current_idx else "500"};'
        f'color:{"#1D4ED8" if i <= current_idx else "#94A3B8"};">{safe_html(step)}</span>'
        for i, step in enumerate(steps)
    )
    st.markdown(
        f"""
        <div class="surface-card" style="padding:1rem 1.2rem;">
            <div style="width:100%;height:9px;background:#E2E8F0;border-radius:999px;overflow:hidden;margin-bottom:0.55rem;">
                <div style="width:{progress_pct:.0f}%;height:100%;background:linear-gradient(90deg,#1D4ED8,#3B82F6);border-radius:999px;"></div>
            </div>
            <div style="display:flex;justify-content:space-between;flex-wrap:wrap;gap:0.4rem;">
                {labels_html}
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_track_complaint_page() -> None:
    """Render the public complaint status tracking experience."""
    render_hero(
        pill="Real-Time Status Tracker",
        title="Track Your Complaint",
        subtitle=(
            "Enter your unique complaint tracking ID (format: CMP-YYYYMMDD-XXXXXX) "
            "to inspect live status, SLA progress, assigned department, and timeline updates."
        ),
    )

    prefill = st.session_state.pop("prefill_tracking_id", None)
    if prefill:
        st.session_state["tracking_id_input"] = prefill
        st.session_state["active_tracking_id"] = prefill

    with st.form("track_complaint_form"):
        c_in, c_btn = st.columns([3.5, 1.0])
        with c_in:
            tracking_input = st.text_input(
                "Complaint Tracking ID",
                key="tracking_id_input",
                placeholder="e.g., CMP-20261220-A1B2C3",
                label_visibility="collapsed",
            )
        with c_btn:
            search_clicked = st.form_submit_button("Track Status", type="primary", width="stretch")

    active_id = tracking_input if search_clicked else st.session_state.get("active_tracking_id", prefill or "")
    if search_clicked:
        valid, err_msg, normalized = validate_tracking_id(tracking_input)
        if not valid:
            st.session_state.pop("active_tracking_id", None)
            st.error(err_msg)
            return
        st.session_state["active_tracking_id"] = normalized
        active_id = normalized

    if not active_id:
        render_empty_state(
            "Enter a Complaint ID to Begin",
            "Tracking IDs are provided immediately upon submission and look like CMP-20261220-A1B2C3.",
        )
        return

    record = get_complaint_by_id(active_id)
    if record is None:
        st.warning(f"No complaint found matching tracking ID **{active_id}**. Please verify the ID and try again.")
        return

    # Header card
    sla_text = remaining_sla_text(
        record["created_at"],
        int(record["sla_hours"]),
        record["status"],
        record.get("resolved_at"),
    )
    st.markdown(
        f"""
        <div class="receipt-box">
            <div style="display:flex;justify-content:space-between;flex-wrap:wrap;gap:0.75rem;align-items:center;">
                <div>
                    <div style="font-size:0.76rem;font-weight:700;color:#64748B;text-transform:uppercase;">Tracking ID</div>
                    <div class="tracking-id-display" style="margin-top:0.2rem;">{safe_html(record['complaint_id'])}</div>
                </div>
                <div style="text-align:right;">
                    {status_badge(record['status'])} &nbsp; {priority_badge(record['priority'])}
                    <div style="font-size:0.82rem;color:#475569;margin-top:0.35rem;">
                        Last updated: {safe_html(format_timestamp(record['updated_at']))}
                    </div>
                </div>
            </div>
            <div style="margin-top:0.9rem;font-size:1.12rem;font-weight:700;color:#0F172A;">
                {safe_html(record['title'])}
            </div>
            <div style="margin-top:0.35rem;font-size:0.90rem;color:#334155;">
                {safe_html(record['description'])}
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    _render_progress_bar(record["status"])

    k1, k2, k3, k4 = st.columns(4)
    with k1:
        render_kpi_card(
            "AI Category",
            record["predicted_category"],
            f"Confidence: {record['category_confidence'] * 100:.1f}%",
            accent="#1D4ED8",
        )
    with k2:
        render_kpi_card(
            "Assigned Dept",
            record["assigned_department"],
            f"Channel: {record['channel']}",
            accent="#0284C7",
        )
    with k3:
        render_kpi_card(
            "SLA Status",
            sla_text,
            f"Target window: {record['sla_hours']} hrs",
            accent=STATUS_COLORS.get(record["status"], "#1D4ED8"),
        )
    with k4:
        render_kpi_card(
            "Urgency / Sentiment",
            f"{record['urgency_level']} ({record['urgency_score']}/100)",
            f"Sentiment: {record['sentiment_label']} ({record['sentiment_score']:+.2f})",
            accent=URGENCY_COLORS.get(record["urgency_level"], "#1D4ED8"),
        )

    st.markdown(
        f"""
        <div class="surface-card">
            <div style="font-size:0.80rem;font-weight:700;color:#64748B;text-transform:uppercase;margin-bottom:0.4rem;">
                Latest Public Update
            </div>
            <div style="font-size:0.94rem;color:#0F172A;margin-bottom:0.65rem;">
                {safe_html(record.get('public_note') or 'Your complaint is awaiting review by the assigned team.')}
            </div>
            <div style="display:flex;flex-wrap:wrap;gap:0.5rem;">
                {sentiment_badge(record['sentiment_label'])}
                {urgency_badge(record['urgency_level'])}
                {priority_badge(record['priority'])}
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    render_section_header("Status History Timeline", "Complete public audit trail for this complaint.")
    history = get_complaint_history(record["complaint_id"], include_internal=False)
    render_timeline(history, show_internal=False)
