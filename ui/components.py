"""Reusable UI components for AI Smart Complaint Analyser 2.0."""

from __future__ import annotations

from typing import Any, Dict, List, Optional

import plotly.graph_objects as go
import streamlit as st

from src.config import (
    PRIORITY_COLORS,
    SENTIMENT_COLORS,
    STATUS_COLORS,
    URGENCY_COLORS,
)
from src.utils import format_timestamp, safe_html


def render_hero(pill: str, title: str, subtitle: str) -> None:
    """Render the blue gradient hero banner."""
    st.markdown(
        f"""
        <div class="hero-card">
            <div class="hero-pill">{safe_html(pill)}</div>
            <h1 class="hero-title">{safe_html(title)}</h1>
            <p class="hero-subtitle">{safe_html(subtitle)}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_section_header(title: str, subtitle: str = "") -> None:
    """Render a consistent styled section divider."""
    sub_html = f'<p class="section-sub">{safe_html(subtitle)}</p>' if subtitle else ""
    st.markdown(
        f"""
        <div class="section-header">
            <h2 class="section-title">{safe_html(title)}</h2>
            {sub_html}
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_kpi_card(label: str, value: str, footnote: str = "", accent: str = "#1D4ED8") -> None:
    """Render a modern white KPI card with a colored top border."""
    foot_html = f'<div class="kpi-foot">{safe_html(footnote)}</div>' if footnote else ""
    st.markdown(
        f"""
        <div class="kpi-card" style="border-top-color: {safe_html(accent)};">
            <div class="kpi-label">{safe_html(label)}</div>
            <div class="kpi-value">{safe_html(value)}</div>
            {foot_html}
        </div>
        """,
        unsafe_allow_html=True,
    )


def badge_html(label: str, color: str) -> str:
    """Return safe HTML for a pill badge with translucent tinted background."""
    bg_alpha = f"{color}1A"
    border_alpha = f"{color}44"
    return (
        f'<span class="badge" style="background:{safe_html(bg_alpha)};'
        f'color:{safe_html(color)};border:1px solid {safe_html(border_alpha)};">'
        f"{safe_html(label)}</span>"
    )


def status_badge(status: str) -> str:
    return badge_html(status, STATUS_COLORS.get(status, "#475569"))


def priority_badge(priority: str) -> str:
    return badge_html(priority, PRIORITY_COLORS.get(priority, "#1D4ED8"))


def sentiment_badge(sentiment: str) -> str:
    return badge_html(sentiment, SENTIMENT_COLORS.get(sentiment, "#64748B"))


def urgency_badge(urgency: str) -> str:
    return badge_html(urgency, URGENCY_COLORS.get(urgency, "#1D4ED8"))


def render_empty_state(title: str, description: str) -> None:
    """Render a clean blue-and-white empty state panel."""
    st.markdown(
        f"""
        <div class="empty-state">
            <div class="empty-state-title">{safe_html(title)}</div>
            <div>{safe_html(description)}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_analysis_panel(analysis: Dict[str, Any], show_probability_chart: bool = True) -> None:
    """Display structured AI analysis results with cards, signals, and chart."""
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        render_kpi_card(
            "AI Category",
            analysis["category"],
            f"Confidence: {analysis['category_confidence'] * 100:.1f}%",
            accent="#1D4ED8",
        )
    with c2:
        s_label = analysis["sentiment_label"]
        render_kpi_card(
            "Sentiment",
            s_label,
            f"Polarity score: {analysis['sentiment_score']:+.2f}",
            accent=SENTIMENT_COLORS.get(s_label, "#64748B"),
        )
    with c3:
        u_level = analysis["urgency_level"]
        render_kpi_card(
            "Urgency",
            f"{u_level} ({analysis['urgency_score']}/100)",
            "Multi-signal urgency detection",
            accent=URGENCY_COLORS.get(u_level, "#1D4ED8"),
        )
    with c4:
        prio = analysis["priority"]
        render_kpi_card(
            "Auto Priority",
            prio,
            f"Target SLA: {analysis['sla_hours']} hrs",
            accent=PRIORITY_COLORS.get(prio, "#1D4ED8"),
        )

    dept_col, signals_col = st.columns([1.15, 1.0])
    with dept_col:
        keywords_html = "".join(
            f'<span class="keyword-chip">{safe_html(kw)}</span>'
            for kw in analysis.get("keywords", [])
        ) or '<span style="color:#64748B;">No prominent keywords extracted.</span>'

        st.markdown(
            f"""
            <div class="surface-card">
                <div style="font-size:0.78rem;font-weight:700;color:#64748B;text-transform:uppercase;letter-spacing:0.04em;">
                    Recommended Department Routing
                </div>
                <div style="font-size:1.18rem;font-weight:800;color:#1E3A8A;margin-top:0.25rem;">
                    {safe_html(analysis['recommended_department'])}
                </div>
                <div style="font-size:0.86rem;color:#475569;margin-top:0.3rem;">
                    <strong>Backup team:</strong> {safe_html(analysis.get('secondary_department', '—'))}
                </div>
                <div style="font-size:0.86rem;color:#475569;margin-top:0.35rem;">
                    {safe_html(analysis.get('routing_reason', ''))}
                </div>
                <hr style="border:none;border-top:1px solid #E2E8F0;margin:0.85rem 0;">
                <div style="font-size:0.78rem;font-weight:700;color:#64748B;text-transform:uppercase;letter-spacing:0.04em;margin-bottom:0.35rem;">
                    Extracted Keywords
                </div>
                <div>{keywords_html}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with signals_col:
        signals = analysis.get("urgency_signals", [])
        items_html = "".join(
            f"<li style='margin-bottom:0.28rem;color:#1E293B;font-size:0.88rem;'>{safe_html(sig)}</li>"
            for sig in signals
        )
        st.markdown(
            f"""
            <div class="surface-card">
                <div style="font-size:0.78rem;font-weight:700;color:#64748B;text-transform:uppercase;letter-spacing:0.04em;margin-bottom:0.4rem;">
                    Detected Urgency Signals
                </div>
                <ul style="padding-left:1.2rem;margin:0 0 0.7rem 0;">{items_html}</ul>
                <div style="font-size:0.82rem;color:#475569;background:#EFF6FF;border-radius:8px;padding:0.55rem 0.75rem;">
                    <strong>Priority rationale:</strong> {safe_html(analysis.get('priority_rationale', ''))}
                </div>
                <div style="font-size:0.76rem;color:#64748B;margin-top:0.55rem;">
                    Model: {safe_html(analysis.get('model_source', '—'))} &middot;
                    Sentiment: {safe_html(analysis.get('sentiment_engine', '—'))}
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    if show_probability_chart and analysis.get("category_probabilities"):
        probs = analysis["category_probabilities"]
        labels = list(probs.keys())[::-1]
        values = [probs[k] * 100 for k in labels]
        bar_colors = [
            "#1D4ED8" if k == analysis["category"] else "#BFDBFE"
            for k in labels
        ]
        fig = go.Figure(
            go.Bar(
                x=values,
                y=labels,
                orientation="h",
                marker_color=bar_colors,
                text=[f"{v:.1f}%" for v in values],
                textposition="outside",
                hovertemplate="%{y}: %{x:.2f}%<extra></extra>",
            )
        )
        fig.update_layout(
            title="Category Classification Probabilities",
            height=300,
            margin=dict(l=10, r=40, t=40, b=20),
            paper_bgcolor="#FFFFFF",
            plot_bgcolor="#FFFFFF",
            xaxis=dict(range=[0, 108], title="Probability (%)", gridcolor="#E2E8F0"),
            yaxis=dict(title=""),
            font=dict(color="#0F172A"),
        )
        st.plotly_chart(fig, width="stretch")


def render_timeline(history: List[Dict[str, Any]], show_internal: bool = False) -> None:
    """Render chronological complaint status history entries."""
    if not history:
        render_empty_state("No timeline updates yet", "Status transitions will appear here automatically.")
        return

    for entry in history:
        new_status = entry.get("new_status", "Updated")
        old_status = entry.get("old_status")
        transition = (
            f"{safe_html(old_status)} &rarr; {status_badge(new_status)}"
            if old_status
            else status_badge(new_status)
        )
        internal_html = ""
        if show_internal and entry.get("internal_note"):
            internal_html = (
                f'<div class="timeline-internal"><strong>Internal note:</strong> '
                f"{safe_html(entry['internal_note'])}</div>"
            )
        st.markdown(
            f"""
            <div class="timeline-item" style="border-left-color:{safe_html(STATUS_COLORS.get(new_status, '#1D4ED8'))};">
                <div class="timeline-meta">
                    <span>{transition} &nbsp;&middot;&nbsp; <strong>{safe_html(entry.get('changed_by', 'System'))}</strong></span>
                    <span>{safe_html(format_timestamp(entry.get('created_at')))}</span>
                </div>
                <div class="timeline-note">{safe_html(entry.get('public_note') or 'Status updated.')}</div>
                {internal_html}
            </div>
            """,
            unsafe_allow_html=True,
        )
