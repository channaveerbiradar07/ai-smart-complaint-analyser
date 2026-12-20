"""Admin dashboard, complaint management, analytics, AI metrics, CSV export & security."""

from __future__ import annotations

from datetime import date, datetime, timezone
from typing import Any, Dict

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from database.db import (
    bulk_update_status,
    delete_complaint,
    fetch_complaints_df,
    get_complaint_by_id,
    get_complaint_history,
    get_summary_metrics,
    list_admins,
    update_complaint,
)
from src.auth import change_admin_password, create_admin_account
from src.config import (
    CATEGORIES,
    DEPARTMENTS,
    PRIORITY_COLORS,
    PRIORITY_LEVELS,
    SENTIMENT_COLORS,
    SENTIMENT_LABELS,
    STATUS_COLORS,
    STATUSES,
    URGENCY_COLORS,
)
from src.nlp_engine import clear_model_cache, load_model_metrics
from src.train_model import train_and_save
from src.utils import (
    dataframe_to_csv_bytes,
    format_hours_duration,
    format_timestamp,
    is_sla_breached,
    remaining_sla_text,
    safe_html,
)
from src.validators import validate_status_update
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

EXPORT_COLUMNS = [
    "complaint_id",
    "created_at",
    "updated_at",
    "resolved_at",
    "status",
    "priority",
    "sla_hours",
    "urgency_level",
    "urgency_score",
    "predicted_category",
    "category_confidence",
    "sentiment_label",
    "sentiment_score",
    "recommended_department",
    "assigned_department",
    "channel",
    "location",
    "reference_number",
    "complainant_name",
    "complainant_email",
    "complainant_phone",
    "title",
    "description",
    "public_note",
    "internal_note",
]

_PLOTLY_LAYOUT = dict(
    paper_bgcolor="#FFFFFF",
    plot_bgcolor="#FFFFFF",
    font=dict(color="#0F172A", size=12),
    margin=dict(l=16, r=20, t=46, b=24),
)


def _render_kpis(metrics: Dict[str, Any]) -> None:
    k1, k2, k3, k4, k5 = st.columns(5)
    with k1:
        render_kpi_card("Total", str(metrics["total"]), "All recorded complaints", "#1D4ED8")
    with k2:
        render_kpi_card("Open", str(metrics["open"]), f"{metrics['escalated']} escalated", "#0284C7")
    with k3:
        rate_str = (
            f"{metrics['resolution_rate']:.1f}% resolved"
            if metrics["resolution_rate"] is not None
            else "No data yet"
        )
        render_kpi_card("Resolved", str(metrics["resolved"]), rate_str, "#059669")
    with k4:
        render_kpi_card("Open P1/P2", str(metrics["critical_high"]), "High-priority queue", "#EA580C")
    with k5:
        render_kpi_card(
            "SLA Breached",
            str(metrics["sla_breached"]),
            f"Avg resolve: {format_hours_duration(metrics['avg_resolution_hours'])}",
            "#DC2626" if metrics["sla_breached"] > 0 else "#059669",
        )


def _render_complaints_tab(admin_user: Dict[str, str]) -> None:
    metrics = get_summary_metrics()
    _render_kpis(metrics)

    all_df = fetch_complaints_df()
    if all_df.empty:
        render_empty_state(
            "No Complaints Submitted Yet",
            "Complaints submitted via the 'Submit Complaint' page will appear here for triage, status management, and CSV export.",
        )
        return

    render_section_header("Filter & Search Complaints", "Narrow down the queue by status, priority, category, department, date, or keyword.")
    with st.expander("Filters", expanded=True):
        f1, f2, f3, f4 = st.columns(4)
        with f1:
            sel_status = st.multiselect("Status", STATUSES, placeholder="All statuses")
            sel_priority = st.multiselect("Priority", PRIORITY_LEVELS, placeholder="All priorities")
        with f2:
            sel_category = st.multiselect("AI Category", CATEGORIES, placeholder="All categories")
            sel_sentiment = st.multiselect("Sentiment", SENTIMENT_LABELS, placeholder="All sentiments")
        with f3:
            sel_dept = st.multiselect("Assigned Department", DEPARTMENTS, placeholder="All departments")
            search_q = st.text_input("Search", placeholder="ID, title, name, email, ref...")
        with f4:
            use_date_filter = st.checkbox("Filter by date range")
            date_from: date | None = None
            date_to: date | None = None
            if use_date_filter:
                date_from = st.date_input("From date", value=date.today().replace(day=1))
                date_to = st.date_input("To date", value=date.today())

    filters = {
        "statuses": sel_status,
        "priorities": sel_priority,
        "categories": sel_category,
        "sentiments": sel_sentiment,
        "departments": sel_dept,
        "search": search_q,
        "date_from": date_from.isoformat() if date_from else None,
        "date_to": date_to.isoformat() if date_to else None,
    }
    filtered_df = fetch_complaints_df(filters=filters)

    # Toolbar: count + CSV export
    bar1, bar2, bar3 = st.columns([2.2, 1.1, 1.1])
    with bar1:
        st.markdown(f"Showing **{len(filtered_df)}** of **{len(all_df)}** complaints.")
    with bar2:
        timestamp_slug = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M")
        st.download_button(
            label="Export Filtered CSV",
            data=dataframe_to_csv_bytes(filtered_df, EXPORT_COLUMNS),
            file_name=f"complaints_filtered_{timestamp_slug}.csv",
            mime="text/csv",
            width="stretch",
            disabled=filtered_df.empty,
        )
    with bar3:
        st.download_button(
            label="Export All CSV",
            data=dataframe_to_csv_bytes(all_df, EXPORT_COLUMNS),
            file_name=f"complaints_all_{timestamp_slug}.csv",
            mime="text/csv",
            width="stretch",
        )

    if filtered_df.empty:
        render_empty_state("No matching complaints", "Try relaxing your filter or search criteria.")
        return

    # Display table
    display_df = filtered_df[
        [
            "complaint_id",
            "title",
            "predicted_category",
            "sentiment_label",
            "urgency_score",
            "priority",
            "assigned_department",
            "status",
            "created_at",
        ]
    ].copy()
    display_df["created_at"] = display_df["created_at"].map(format_timestamp)
    display_df = display_df.rename(
        columns={
            "complaint_id": "ID",
            "title": "Subject",
            "predicted_category": "Category",
            "sentiment_label": "Sentiment",
            "urgency_score": "Urgency",
            "priority": "Priority",
            "assigned_department": "Department",
            "status": "Status",
            "created_at": "Submitted",
        }
    )
    st.dataframe(display_df, width="stretch", hide_index=True, height=300)

    # Bulk update expander
    with st.expander("Bulk Status Update"):
        b_ids = st.multiselect(
            "Select complaints to update",
            options=filtered_df["complaint_id"].tolist(),
            key="bulk_ids",
        )
        b_col1, b_col2 = st.columns([1.2, 2.8])
        with b_col1:
            b_status = st.selectbox("New Status", STATUSES, key="bulk_status")
        with b_col2:
            b_note = st.text_input("Public note (optional)", key="bulk_note", placeholder="Reason for bulk update...")
        if st.button("Apply Bulk Update", disabled=not b_ids):
            updated_count = bulk_update_status(b_ids, b_status, b_note, admin_user["full_name"])
            st.success(f"Updated {updated_count} complaint(s) to **{b_status}**.")
            st.rerun()

    # Detailed Complaint Management Panel
    render_section_header(
        "Manage Selected Complaint",
        "Inspect AI diagnostics, update workflow status, reassign departments, add notes, or delete records.",
    )
    selected_id = st.selectbox(
        "Select Complaint ID",
        options=filtered_df["complaint_id"].tolist(),
        format_func=lambda cid: (
            f"{cid} — {filtered_df.loc[filtered_df['complaint_id'] == cid, 'title'].iloc[0][:60]}"
        ),
    )
    record = get_complaint_by_id(selected_id)
    if record is None:
        return

    sla_status = remaining_sla_text(
        record["created_at"], int(record["sla_hours"]), record["status"], record.get("resolved_at")
    )
    detail_col, form_col = st.columns([1.25, 1.0])

    with detail_col:
        kw_html = "".join(
            f'<span class="keyword-chip">{safe_html(k)}</span>'
            for k in record.get("keywords", [])
        ) or "—"
        sig_html = "".join(
            f"<li>{safe_html(s)}</li>" for s in record.get("urgency_signals", [])
        ) or "<li>None</li>"

        st.markdown(
            f"""
            <div class="surface-card">
                <div style="display:flex;justify-content:space-between;flex-wrap:wrap;gap:0.5rem;margin-bottom:0.65rem;">
                    <strong style="font-size:1.05rem;color:#1E3A8A;">{safe_html(record['complaint_id'])}</strong>
                    <span>{status_badge(record['status'])} {priority_badge(record['priority'])}</span>
                </div>
                <div style="font-size:1.08rem;font-weight:700;color:#0F172A;margin-bottom:0.4rem;">
                    {safe_html(record['title'])}
                </div>
                <div style="font-size:0.90rem;color:#334155;line-height:1.55;margin-bottom:0.8rem;white-space:pre-wrap;">{safe_html(record['description'])}</div>
                <div style="font-size:0.83rem;color:#475569;display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:0.4rem;">
                    <div><strong>Reporter:</strong> {safe_html(record['complainant_name'])}</div>
                    <div><strong>Email:</strong> {safe_html(record['complainant_email'])}</div>
                    <div><strong>Phone:</strong> {safe_html(record.get('complainant_phone') or '—')}</div>
                    <div><strong>Channel:</strong> {safe_html(record['channel'])}</div>
                    <div><strong>Location:</strong> {safe_html(record.get('location') or '—')}</div>
                    <div><strong>Ref #:</strong> {safe_html(record.get('reference_number') or '—')}</div>
                    <div><strong>Category:</strong> {safe_html(record['predicted_category'])} ({record['category_confidence']*100:.1f}%)</div>
                    <div><strong>SLA:</strong> {safe_html(sla_status)}</div>
                </div>
                <div style="margin-top:0.75rem;">
                    {sentiment_badge(record['sentiment_label'])}
                    {urgency_badge(f"{record['urgency_level']} ({record['urgency_score']}/100)")}
                </div>
                <hr style="border:none;border-top:1px solid #E2E8F0;margin:0.8rem 0;">
                <div style="font-size:0.80rem;font-weight:700;color:#64748B;text-transform:uppercase;">Urgency Signals</div>
                <ul style="font-size:0.84rem;color:#1E293B;padding-left:1.2rem;margin:0.3rem 0 0.6rem 0;">{sig_html}</ul>
                <div style="font-size:0.80rem;font-weight:700;color:#64748B;text-transform:uppercase;margin-bottom:0.25rem;">Keywords</div>
                <div>{kw_html}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with form_col:
        with st.form(f"update_form_{record['complaint_id']}"):
            st.markdown("#### Update Status & Assignment")
            new_status = st.selectbox(
                "Status",
                STATUSES,
                index=STATUSES.index(record["status"]) if record["status"] in STATUSES else 0,
            )
            new_priority = st.selectbox(
                "Priority",
                PRIORITY_LEVELS,
                index=PRIORITY_LEVELS.index(record["priority"]) if record["priority"] in PRIORITY_LEVELS else 2,
            )
            dept_options = DEPARTMENTS if record["assigned_department"] in DEPARTMENTS else DEPARTMENTS + [record["assigned_department"]]
            new_department = st.selectbox(
                "Assigned Department",
                dept_options,
                index=dept_options.index(record["assigned_department"]),
            )
            public_note = st.text_area(
                "Public Response Note (visible on tracker)",
                value=record.get("public_note", ""),
                height=100,
            )
            internal_note = st.text_area(
                "Internal Admin Note (staff only)",
                value=record.get("internal_note", ""),
                height=80,
            )
            save_btn = st.form_submit_button("Save Changes", type="primary", width="stretch")

        if save_btn:
            ok, errs = validate_status_update(new_status, new_priority, new_department, public_note, internal_note)
            if not ok:
                st.error(" • ".join(errs))
            else:
                updated = update_complaint(
                    complaint_id=record["complaint_id"],
                    new_status=new_status,
                    new_priority=new_priority,
                    new_department=new_department,
                    public_note=public_note,
                    internal_note=internal_note,
                    changed_by=admin_user["full_name"],
                )
                if updated:
                    st.success(f"Complaint **{record['complaint_id']}** updated successfully.")
                    st.rerun()
                else:
                    st.error("Complaint could not be updated.")

        with st.expander("Danger Zone: Delete Complaint"):
            st.warning("Deleting permanently removes the complaint and its entire status history.")
            confirm_del = st.checkbox(
                f"Confirm deletion of {record['complaint_id']}",
                key=f"confirm_del_{record['complaint_id']}",
            )
            if st.button(
                "Delete Permanently",
                disabled=not confirm_del,
                key=f"del_btn_{record['complaint_id']}",
            ):
                if delete_complaint(record["complaint_id"]):
                    st.success(f"Deleted {record['complaint_id']}.")
                    st.rerun()

    st.markdown("#### Full Audit Timeline (Including Internal Notes)")
    history = get_complaint_history(record["complaint_id"], include_internal=True)
    render_timeline(history, show_internal=True)


def _render_analytics_tab() -> None:
    df = fetch_complaints_df()
    if df.empty:
        render_empty_state(
            "No Analytics Data Yet",
            "Charts and graphical reports are generated exclusively from real SQLite records. Submit complaints to populate analytics.",
        )
        return

    metrics = get_summary_metrics()
    _render_kpis(metrics)

    # Summary export
    summary_rows = (
        df.groupby(["predicted_category", "assigned_department", "status"], as_index=False)
        .agg(
            count=("complaint_id", "count"),
            avg_urgency=("urgency_score", "mean"),
            avg_sentiment=("sentiment_score", "mean"),
        )
    )
    summary_rows["avg_urgency"] = summary_rows["avg_urgency"].round(2)
    summary_rows["avg_sentiment"] = summary_rows["avg_sentiment"].round(3)

    st.download_button(
        "Download Analytics Summary CSV",
        data=dataframe_to_csv_bytes(summary_rows),
        file_name=f"complaint_analytics_summary_{datetime.now(timezone.utc).strftime('%Y%m%d')}.csv",
        mime="text/csv",
    )

    df["created_date"] = pd.to_datetime(df["created_at"], utc=True, errors="coerce").dt.date

    # Row 1: Category & Status
    c1, c2 = st.columns(2)
    with c1:
        cat_counts = df["predicted_category"].value_counts().reset_index()
        cat_counts.columns = ["Category", "Count"]
        fig_cat = px.bar(
            cat_counts,
            x="Count",
            y="Category",
            orientation="h",
            title="Complaints by AI Category",
            color="Count",
            color_continuous_scale=["#93C5FD", "#1D4ED8"],
        )
        fig_cat.update_layout(**_PLOTLY_LAYOUT, showlegend=False, coloraxis_showscale=False, yaxis={"categoryorder": "total ascending"})
        st.plotly_chart(fig_cat, width="stretch")

    with c2:
        status_counts = df["status"].value_counts().reset_index()
        status_counts.columns = ["Status", "Count"]
        fig_status = px.pie(
            status_counts,
            names="Status",
            values="Count",
            hole=0.48,
            title="Complaints by Workflow Status",
            color="Status",
            color_discrete_map=STATUS_COLORS,
        )
        fig_status.update_layout(**_PLOTLY_LAYOUT)
        st.plotly_chart(fig_status, width="stretch")

    # Row 2: Sentiment & Priority
    c3, c4 = st.columns(2)
    with c3:
        sent_counts = df["sentiment_label"].value_counts().reset_index()
        sent_counts.columns = ["Sentiment", "Count"]
        fig_sent = px.bar(
            sent_counts,
            x="Sentiment",
            y="Count",
            title="Sentiment Breakdown",
            color="Sentiment",
            color_discrete_map=SENTIMENT_COLORS,
            text="Count",
        )
        fig_sent.update_layout(**_PLOTLY_LAYOUT, showlegend=False)
        st.plotly_chart(fig_sent, width="stretch")

    with c4:
        prio_counts = (
            df["priority"]
            .value_counts()
            .reindex(PRIORITY_LEVELS, fill_value=0)
            .reset_index()
        )
        prio_counts.columns = ["Priority", "Count"]
        fig_prio = px.bar(
            prio_counts,
            x="Priority",
            y="Count",
            title="Priority Distribution",
            color="Priority",
            color_discrete_map=PRIORITY_COLORS,
            text="Count",
        )
        fig_prio.update_layout(**_PLOTLY_LAYOUT, showlegend=False)
        st.plotly_chart(fig_prio, width="stretch")

    # Row 3: Volume Over Time & Department Workload
    c5, c6 = st.columns(2)
    with c5:
        trend = df.groupby("created_date").size().reset_index(name="Count").sort_values("created_date")
        fig_trend = px.line(
            trend,
            x="created_date",
            y="Count",
            markers=True,
            title="Complaint Volume Over Time (UTC Date)",
        )
        fig_trend.update_traces(line_color="#1D4ED8", line_width=3, marker_size=8)
        fig_trend.update_layout(**_PLOTLY_LAYOUT, xaxis_title="Date", yaxis_title="Complaints")
        st.plotly_chart(fig_trend, width="stretch")

    with c6:
        dept_counts = df["assigned_department"].value_counts().reset_index()
        dept_counts.columns = ["Department", "Count"]
        fig_dept = px.bar(
            dept_counts,
            x="Count",
            y="Department",
            orientation="h",
            title="Workload by Assigned Department",
            color_discrete_sequence=["#2563EB"],
            text="Count",
        )
        fig_dept.update_layout(**_PLOTLY_LAYOUT, yaxis={"categoryorder": "total ascending"})
        st.plotly_chart(fig_dept, width="stretch")

    # Row 4: Urgency vs Sentiment Scatter & SLA Compliance
    c7, c8 = st.columns(2)
    with c7:
        fig_scatter = px.scatter(
            df,
            x="sentiment_score",
            y="urgency_score",
            color="urgency_level",
            color_discrete_map=URGENCY_COLORS,
            hover_data=["complaint_id", "title", "predicted_category", "priority"],
            title="Sentiment Polarity vs Urgency Score",
            labels={"sentiment_score": "Sentiment Polarity (-1 to +1)", "urgency_score": "Urgency Score (0–100)"},
        )
        fig_scatter.update_traces(marker=dict(size=10, opacity=0.85))
        fig_scatter.update_layout(**_PLOTLY_LAYOUT)
        st.plotly_chart(fig_scatter, width="stretch")

    with c8:
        sla_flags = [
            "Breached" if is_sla_breached(r["created_at"], int(r["sla_hours"]), r["status"], r["resolved_at"]) else "Within SLA"
            for _, r in df.iterrows()
        ]
        sla_df = pd.Series(sla_flags).value_counts().reset_index()
        sla_df.columns = ["SLA Status", "Count"]
        fig_sla = px.pie(
            sla_df,
            names="SLA Status",
            values="Count",
            hole=0.5,
            title="SLA Compliance Status",
            color="SLA Status",
            color_discrete_map={"Within SLA": "#059669", "Breached": "#DC2626"},
        )
        fig_sla.update_layout(**_PLOTLY_LAYOUT)
        st.plotly_chart(fig_sla, width="stretch")


def _render_model_tab() -> None:
    render_section_header(
        "ML Classifier Evaluation (Offline Training Dataset)",
        "Stratified cross-validation metrics computed strictly by scikit-learn on data/training_data.csv.",
    )
    if st.button("Retrain ML Model Now", type="primary"):
        with st.spinner("Training TF-IDF + Logistic Regression pipeline and running stratified CV..."):
            metrics = train_and_save()
            clear_model_cache()
        st.success(
            f"Model retrained successfully! {metrics['cv_folds']}-fold CV Accuracy: "
            f"**{metrics['cv_accuracy'] * 100:.2f}%**."
        )
        st.rerun()

    metrics = load_model_metrics()
    if not metrics:
        render_empty_state(
            "Model metrics not generated yet",
            "Click 'Retrain ML Model Now' above to train the classifier and compute honest evaluation metrics.",
        )
        return

    m1, m2, m3, m4 = st.columns(4)
    with m1:
        render_kpi_card("CV Accuracy", f"{metrics['cv_accuracy'] * 100:.2f}%", f"{metrics['cv_folds']}-fold stratified CV", "#1D4ED8")
    with m2:
        render_kpi_card("Macro F1", f"{metrics['cv_macro_f1'] * 100:.2f}%", "Balanced across categories", "#0284C7")
    with m3:
        render_kpi_card("Weighted F1", f"{metrics['cv_weighted_f1'] * 100:.2f}%", f"{metrics['class_count']} classes", "#059669")
    with m4:
        render_kpi_card("Training Samples", str(metrics["sample_count"]), format_timestamp(metrics["trained_at"]), "#475569")

    st.caption(
        "Note: These figures measure cross-validation performance on the labeled offline training dataset "
        f"(`data/{metrics['dataset_path']}`), not live production complaint accuracy."
    )

    col_cm, col_tbl = st.columns([1.2, 1.0])
    with col_cm:
        labels = metrics["labels"]
        short_labels = [lbl.split("&")[0].strip()[:14] for lbl in labels]
        cm = metrics["confusion_matrix"]
        fig_cm = go.Figure(
            data=go.Heatmap(
                z=cm,
                x=short_labels,
                y=short_labels,
                colorscale="Blues",
                text=cm,
                texttemplate="%{text}",
                hovertemplate="Actual: %{y}<br>Predicted: %{x}<br>Count: %{z}<extra></extra>",
            )
        )
        fig_cm.update_layout(
            title="Confusion Matrix (Out-of-Fold CV Predictions)",
            xaxis_title="Predicted Category",
            yaxis_title="Actual Category",
            height=430,
            **_PLOTLY_LAYOUT,
        )
        st.plotly_chart(fig_cm, width="stretch")

    with col_tbl:
        st.markdown("#### Per-Class CV Metrics")
        per_class_df = pd.DataFrame(metrics["per_class"])
        per_class_df["precision"] = (per_class_df["precision"] * 100).round(1).astype(str) + "%"
        per_class_df["recall"] = (per_class_df["recall"] * 100).round(1).astype(str) + "%"
        per_class_df["f1_score"] = (per_class_df["f1_score"] * 100).round(1).astype(str) + "%"
        per_class_df = per_class_df.rename(
            columns={
                "category": "Category",
                "precision": "Precision",
                "recall": "Recall",
                "f1_score": "F1",
                "support": "Samples",
            }
        )
        st.dataframe(per_class_df, width="stretch", hide_index=True, height=360)


def _render_security_tab(admin_user: Dict[str, str]) -> None:
    render_section_header("Admin Account & Security", "Manage your password and administrator access.")
    c1, c2 = st.columns(2)
    with c1:
        st.markdown("#### Change Your Password")
        with st.form("change_password_form"):
            cur_pw = st.text_input("Current Password", type="password")
            new_pw = st.text_input(
                "New Password",
                type="password",
                help="Min 8 chars, upper, lower, digit, special character.",
            )
            cfm_pw = st.text_input("Confirm New Password", type="password")
            sub = st.form_submit_button("Update Password", type="primary")
        if sub:
            if new_pw != cfm_pw:
                st.error("New passwords do not match.")
            else:
                ok, msg = change_admin_password(admin_user["username"], cur_pw, new_pw)
                if ok:
                    st.success(msg)
                else:
                    st.error(msg)

    with c2:
        st.markdown("#### Add New Administrator")
        with st.form("add_admin_form"):
            a_name = st.text_input("Full Name", placeholder="e.g., Operations Manager")
            a_user = st.text_input("Username", placeholder="e.g., ops_manager")
            a_role = st.selectbox("Role", ["admin", "superadmin"])
            a_pass = st.text_input("Temporary Password", type="password")
            a_add = st.form_submit_button("Create Admin Account", type="primary")
        if a_add:
            ok, msg = create_admin_account(a_user, a_name, a_pass, role=a_role)
            if ok:
                st.success(msg)
                st.rerun()
            else:
                st.error(msg)

    st.markdown("#### Registered Administrator Accounts")
    admins = list_admins()
    if admins:
        adf = pd.DataFrame(admins)
        adf["created_at"] = adf["created_at"].map(format_timestamp)
        adf["last_login_at"] = adf["last_login_at"].map(format_timestamp)
        st.dataframe(adf, width="stretch", hide_index=True)


def render_admin_dashboard(admin_user: Dict[str, str]) -> None:
    """Render the authenticated administrator portal."""
    render_hero(
        pill=f"Signed in as {admin_user['full_name']} ({admin_user['role']})",
        title="Admin Operations Dashboard",
        subtitle=(
            "Monitor incoming complaints, update statuses with full audit trails, "
            "explore live Plotly analytics, inspect ML model metrics, and export CSV reports."
        ),
    )

    tab_manage, tab_analytics, tab_model, tab_security = st.tabs(
        [
            "Complaints & Status Management",
            "Analytics & Graphical Reports",
            "AI Model Metrics",
            "Admin & Security",
        ]
    )

    with tab_manage:
        _render_complaints_tab(admin_user)
    with tab_analytics:
        _render_analytics_tab()
    with tab_model:
        _render_model_tab()
    with tab_security:
        _render_security_tab(admin_user)
