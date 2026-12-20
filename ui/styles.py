"""Modern blue-and-white CSS design system for AI Smart Complaint Analyser 2.0."""

from __future__ import annotations

import streamlit as st


def inject_custom_css() -> None:
    """Inject refined blue-and-white responsive styling across the app."""
    st.markdown(
        """
        <style>
        /* Global layout & typography */
        .stApp {
            background-color: #F4F7FC;
            color: #0F172A;
        }
        .block-container {
            padding-top: 1.5rem;
            padding-bottom: 3rem;
            max-width: 1280px;
        }
        h1, h2, h3, h4 {
            color: #0F172A;
            letter-spacing: -0.02em;
        }

        /* Sidebar styling */
        section[data-testid="stSidebar"] {
            background: linear-gradient(180deg, #0F2A6B 0%, #1E3A8A 55%, #1D4ED8 100%);
            border-right: none;
        }
        section[data-testid="stSidebar"] * {
            color: #F8FAFC !important;
        }
        section[data-testid="stSidebar"] hr {
            border-color: rgba(255, 255, 255, 0.22) !important;
        }
        section[data-testid="stSidebar"] .stRadio label {
            background: rgba(255, 255, 255, 0.06);
            border: 1px solid rgba(255, 255, 255, 0.10);
            border-radius: 10px;
            padding: 0.55rem 0.8rem;
            margin-bottom: 0.35rem;
            transition: all 0.18s ease;
        }
        section[data-testid="stSidebar"] .stRadio label:hover {
            background: rgba(255, 255, 255, 0.15);
            border-color: rgba(255, 255, 255, 0.28);
        }
        section[data-testid="stSidebar"] .stRadio div[role="radiogroup"] {
            gap: 0.25rem;
        }
        section[data-testid="stSidebar"] .stButton > button {
            background: rgba(255, 255, 255, 0.14);
            border: 1px solid rgba(255, 255, 255, 0.30);
            color: #FFFFFF !important;
            border-radius: 10px;
        }
        section[data-testid="stSidebar"] .stButton > button:hover {
            background: rgba(255, 255, 255, 0.24);
            border-color: #FFFFFF;
        }

        /* Sidebar brand block */
        .sidebar-brand {
            padding: 0.6rem 0.4rem 0.9rem 0.4rem;
            margin-bottom: 0.5rem;
        }
        .sidebar-brand-title {
            font-size: 1.15rem;
            font-weight: 800;
            color: #FFFFFF;
            line-height: 1.25;
            margin: 0;
        }
        .sidebar-brand-sub {
            font-size: 0.78rem;
            color: #BFDBFE;
            margin-top: 0.25rem;
        }
        .sidebar-meta-box {
            background: rgba(255, 255, 255, 0.10);
            border: 1px solid rgba(255, 255, 255, 0.18);
            border-radius: 12px;
            padding: 0.75rem 0.9rem;
            font-size: 0.80rem;
            color: #E0EFFE;
            margin-top: 0.75rem;
        }

        /* Hero banner */
        .hero-card {
            background: linear-gradient(135deg, #0F2A6B 0%, #1D4ED8 60%, #2563EB 100%);
            color: #FFFFFF;
            padding: 2.3rem 2.4rem;
            border-radius: 20px;
            box-shadow: 0 18px 40px -20px rgba(29, 78, 216, 0.45);
            margin-bottom: 1.6rem;
            position: relative;
            overflow: hidden;
        }
        .hero-pill {
            display: inline-block;
            background: rgba(255, 255, 255, 0.16);
            border: 1px solid rgba(255, 255, 255, 0.28);
            color: #EFF6FF;
            padding: 0.28rem 0.85rem;
            border-radius: 999px;
            font-size: 0.78rem;
            font-weight: 600;
            letter-spacing: 0.03em;
            text-transform: uppercase;
            margin-bottom: 0.95rem;
        }
        .hero-title {
            font-size: 2.15rem;
            font-weight: 800;
            line-height: 1.18;
            color: #FFFFFF !important;
            margin: 0 0 0.7rem 0;
        }
        .hero-subtitle {
            font-size: 1.03rem;
            line-height: 1.6;
            color: #DBEAFE;
            max-width: 780px;
            margin: 0;
        }

        /* Dashboard KPI cards */
        .kpi-card {
            background: #FFFFFF;
            border: 1px solid #E2E8F0;
            border-top: 4px solid #1D4ED8;
            border-radius: 14px;
            padding: 1.1rem 1.2rem;
            box-shadow: 0 4px 14px -6px rgba(15, 23, 42, 0.08);
            transition: transform 0.16s ease, box-shadow 0.16s ease;
            height: 100%;
            margin-bottom: 0.75rem;
        }
        .kpi-card:hover {
            transform: translateY(-2px);
            box-shadow: 0 10px 22px -10px rgba(29, 78, 216, 0.20);
        }
        .kpi-label {
            font-size: 0.78rem;
            font-weight: 600;
            text-transform: uppercase;
            letter-spacing: 0.04em;
            color: #64748B;
            margin-bottom: 0.35rem;
        }
        .kpi-value {
            font-size: 1.85rem;
            font-weight: 800;
            color: #0F172A;
            line-height: 1.1;
            margin-bottom: 0.3rem;
        }
        .kpi-foot {
            font-size: 0.80rem;
            color: #475569;
        }

        /* Surface cards */
        .surface-card {
            background: #FFFFFF;
            border: 1px solid #E2E8F0;
            border-radius: 16px;
            padding: 1.35rem 1.45rem;
            box-shadow: 0 4px 16px -8px rgba(15, 23, 42, 0.08);
            margin-bottom: 1rem;
        }
        .feature-card {
            background: #FFFFFF;
            border: 1px solid #E2E8F0;
            border-radius: 14px;
            padding: 1.2rem 1.25rem;
            box-shadow: 0 3px 10px -6px rgba(15, 23, 42, 0.07);
            height: 100%;
            margin-bottom: 0.75rem;
        }
        .feature-step {
            display: inline-flex;
            align-items: center;
            justify-content: center;
            width: 30px;
            height: 30px;
            border-radius: 8px;
            background: #DBEAFE;
            color: #1D4ED8;
            font-weight: 800;
            font-size: 0.88rem;
            margin-bottom: 0.65rem;
        }
        .feature-title {
            font-size: 1rem;
            font-weight: 700;
            color: #0F172A;
            margin-bottom: 0.3rem;
        }
        .feature-desc {
            font-size: 0.88rem;
            color: #475569;
            line-height: 1.5;
        }

        /* Section headers */
        .section-header {
            margin: 1.1rem 0 0.85rem 0;
            padding-bottom: 0.45rem;
            border-bottom: 2px solid #DBEAFE;
        }
        .section-title {
            font-size: 1.3rem;
            font-weight: 800;
            color: #1E3A8A;
            margin: 0;
        }
        .section-sub {
            font-size: 0.88rem;
            color: #64748B;
            margin: 0.2rem 0 0 0;
        }

        /* Badges & chips */
        .badge {
            display: inline-block;
            padding: 0.22rem 0.65rem;
            border-radius: 999px;
            font-size: 0.76rem;
            font-weight: 700;
            letter-spacing: 0.02em;
            white-space: nowrap;
        }
        .keyword-chip {
            display: inline-block;
            background: #EFF6FF;
            color: #1E40AF;
            border: 1px solid #BFDBFE;
            padding: 0.18rem 0.58rem;
            border-radius: 8px;
            font-size: 0.78rem;
            font-weight: 600;
            margin: 0.15rem 0.25rem 0.15rem 0;
        }

        /* Receipt banner */
        .receipt-box {
            background: linear-gradient(135deg, #EFF6FF 0%, #FFFFFF 100%);
            border: 1.5px solid #93C5FD;
            border-left: 6px solid #1D4ED8;
            border-radius: 14px;
            padding: 1.35rem 1.5rem;
            margin-bottom: 1.1rem;
        }
        .tracking-id-display {
            font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
            font-size: 1.45rem;
            font-weight: 800;
            color: #1E3A8A;
            background: #FFFFFF;
            border: 1px dashed #3B82F6;
            padding: 0.35rem 0.8rem;
            border-radius: 10px;
            display: inline-block;
            letter-spacing: 0.04em;
        }

        /* Timeline */
        .timeline-item {
            background: #FFFFFF;
            border: 1px solid #E2E8F0;
            border-left: 4px solid #1D4ED8;
            border-radius: 10px;
            padding: 0.9rem 1.1rem;
            margin-bottom: 0.75rem;
        }
        .timeline-meta {
            display: flex;
            flex-wrap: wrap;
            justify-content: space-between;
            gap: 0.4rem;
            font-size: 0.82rem;
            color: #64748B;
            margin-bottom: 0.35rem;
        }
        .timeline-note {
            font-size: 0.92rem;
            color: #1E293B;
            line-height: 1.5;
        }
        .timeline-internal {
            margin-top: 0.45rem;
            padding: 0.45rem 0.7rem;
            background: #FEF3C7;
            border-left: 3px solid #D97706;
            border-radius: 6px;
            font-size: 0.83rem;
            color: #78350F;
        }

        /* Empty state */
        .empty-state {
            background: #FFFFFF;
            border: 1.5px dashed #93C5FD;
            border-radius: 16px;
            padding: 2.2rem 1.5rem;
            text-align: center;
            color: #475569;
            margin: 1rem 0;
        }
        .empty-state-title {
            font-size: 1.12rem;
            font-weight: 700;
            color: #1E3A8A;
            margin-bottom: 0.35rem;
        }

        /* Buttons */
        .stButton > button, .stDownloadButton > button {
            border-radius: 10px;
            font-weight: 600;
            padding: 0.48rem 1.05rem;
            transition: all 0.15s ease;
        }
        div[data-testid="stFormSubmitButton"] > button {
            border-radius: 10px;
            font-weight: 700;
        }

        /* Responsive tweaks */
        @media (max-width: 768px) {
            .hero-card {
                padding: 1.45rem 1.35rem;
            }
            .hero-title {
                font-size: 1.55rem;
            }
            .kpi-value {
                font-size: 1.45rem;
            }
            .tracking-id-display {
                font-size: 1.15rem;
            }
        }
        </style>
        """,
        unsafe_allow_html=True,
    )
