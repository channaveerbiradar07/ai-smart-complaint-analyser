"""Utility helpers for formatting, ID generation, HTML safety, and CSV exports."""

from __future__ import annotations

import html
import io
import secrets
import string
from datetime import datetime, timezone
from typing import Iterable, Optional

import pandas as pd

_ID_ALPHABET = string.ascii_uppercase + string.digits
_FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r")


def utc_now_iso() -> str:
    """Return current UTC timestamp as an ISO-8601 string (seconds precision)."""
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def parse_iso_utc(timestamp: Optional[str]) -> Optional[datetime]:
    """Parse an ISO-8601 timestamp into a timezone-aware UTC datetime."""
    if not timestamp:
        return None
    try:
        dt = datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc)
    except ValueError:
        return None


def format_timestamp(timestamp: Optional[str]) -> str:
    """Format an ISO timestamp for human-readable UI display."""
    dt = parse_iso_utc(timestamp)
    if dt is None:
        return "—"
    return dt.strftime("%d %b %Y, %H:%M UTC")


def format_hours_duration(hours: Optional[float]) -> str:
    """Format a duration in hours into a concise readable string."""
    if hours is None or pd.isna(hours):
        return "N/A"
    if hours < 1:
        minutes = max(1, round(hours * 60))
        return f"{minutes} min"
    if hours < 48:
        return f"{hours:.1f} hrs"
    days = hours / 24
    return f"{days:.1f} days"


def generate_complaint_id(now: Optional[datetime] = None) -> str:
    """Generate a cryptographically random, human-friendly complaint tracking ID.

    Format: ``CMP-YYYYMMDD-XXXXXX``
    """
    current = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)
    date_part = current.strftime("%Y%m%d")
    suffix = "".join(secrets.choice(_ID_ALPHABET) for _ in range(6))
    return f"CMP-{date_part}-{suffix}"


def safe_html(value: object) -> str:
    """HTML-escape any dynamic value before inserting into custom HTML templates."""
    if value is None:
        return ""
    return html.escape(str(value), quote=True)


def sanitize_csv_cell(value: object) -> object:
    """Prevent spreadsheet formula injection (CWE-1236) on string cells."""
    if isinstance(value, str) and value.startswith(_FORMULA_PREFIXES):
        return "'" + value
    return value


def dataframe_to_csv_bytes(
    df: pd.DataFrame,
    columns: Optional[Iterable[str]] = None,
) -> bytes:
    """Serialize a DataFrame to UTF-8-SIG CSV bytes with formula-injection protection."""
    export_df = df.copy()
    if columns is not None:
        available = [c for c in columns if c in export_df.columns]
        export_df = export_df[available]

    for col in export_df.select_dtypes(include=["object", "string"]).columns:
        export_df[col] = export_df[col].map(sanitize_csv_cell)

    buffer = io.StringIO()
    export_df.to_csv(buffer, index=False, encoding="utf-8")
    return buffer.getvalue().encode("utf-8-sig")


def truncate_text(text: str, max_length: int = 90) -> str:
    """Truncate text cleanly at a word boundary for table previews."""
    cleaned = " ".join((text or "").split())
    if len(cleaned) <= max_length:
        return cleaned
    return cleaned[: max_length - 1].rstrip() + "…"


def is_sla_breached(created_at: str, sla_hours: int, status: str, resolved_at: Optional[str] = None) -> bool:
    """Check whether a complaint has breached its target SLA window."""
    created_dt = parse_iso_utc(created_at)
    if created_dt is None or not sla_hours:
        return False

    if status in {"Resolved", "Closed", "Rejected"} and resolved_at:
        end_dt = parse_iso_utc(resolved_at) or datetime.now(timezone.utc)
    else:
        end_dt = datetime.now(timezone.utc)

    elapsed_hours = (end_dt - created_dt).total_seconds() / 3600.0
    return elapsed_hours > float(sla_hours)


def remaining_sla_text(created_at: str, sla_hours: int, status: str, resolved_at: Optional[str] = None) -> str:
    """Return a concise SLA status label."""
    created_dt = parse_iso_utc(created_at)
    if created_dt is None or not sla_hours:
        return "N/A"

    if status in {"Resolved", "Closed", "Rejected"}:
        end_dt = parse_iso_utc(resolved_at) or datetime.now(timezone.utc)
        elapsed_hours = max(0.0, (end_dt - created_dt).total_seconds() / 3600.0)
        if elapsed_hours <= sla_hours:
            return f"Met ({format_hours_duration(elapsed_hours)})"
        return f"Breached by {format_hours_duration(elapsed_hours - sla_hours)}"

    elapsed_hours = max(0.0, (datetime.now(timezone.utc) - created_dt).total_seconds() / 3600.0)
    remaining = sla_hours - elapsed_hours
    if remaining >= 0:
        return f"{format_hours_duration(remaining)} remaining"
    return f"Overdue by {format_hours_duration(abs(remaining))}"
