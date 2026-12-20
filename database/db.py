"""Secure SQLite persistence layer for AI Smart Complaint Analyser 2.0."""

from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Dict, Iterator, List, Optional, Tuple

import pandas as pd

from src.config import (
    CLOSED_STATUSES,
    DB_PATH,
    OPEN_STATUSES,
    PRIORITY_SLA_HOURS,
)
from src.utils import generate_complaint_id, is_sla_breached, utc_now_iso


@contextmanager
def get_connection(db_path: Path = DB_PATH) -> Iterator[sqlite3.Connection]:
    """Yield a SQLite connection with row factory, foreign keys, and WAL mode enabled."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path), timeout=15.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.execute("PRAGMA journal_mode = WAL;")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db(db_path: Path = DB_PATH) -> None:
    """Create all database tables and indexes if they do not exist."""
    with get_connection(db_path) as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS complaints (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                complaint_id TEXT NOT NULL UNIQUE,
                complainant_name TEXT NOT NULL,
                complainant_email TEXT NOT NULL,
                complainant_phone TEXT DEFAULT '',
                channel TEXT NOT NULL,
                location TEXT DEFAULT '',
                reference_number TEXT DEFAULT '',
                title TEXT NOT NULL,
                description TEXT NOT NULL,
                predicted_category TEXT NOT NULL,
                category_confidence REAL NOT NULL,
                sentiment_label TEXT NOT NULL,
                sentiment_score REAL NOT NULL,
                urgency_level TEXT NOT NULL,
                urgency_score INTEGER NOT NULL,
                urgency_signals TEXT DEFAULT '[]',
                priority TEXT NOT NULL,
                sla_hours INTEGER NOT NULL,
                recommended_department TEXT NOT NULL,
                secondary_department TEXT DEFAULT '',
                assigned_department TEXT NOT NULL,
                keywords TEXT DEFAULT '[]',
                analysis_summary TEXT DEFAULT '',
                model_source TEXT DEFAULT '',
                status TEXT NOT NULL DEFAULT 'Submitted',
                public_note TEXT DEFAULT '',
                internal_note TEXT DEFAULT '',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                resolved_at TEXT
            );

            CREATE INDEX IF NOT EXISTS idx_complaints_status ON complaints(status);
            CREATE INDEX IF NOT EXISTS idx_complaints_priority ON complaints(priority);
            CREATE INDEX IF NOT EXISTS idx_complaints_category ON complaints(predicted_category);
            CREATE INDEX IF NOT EXISTS idx_complaints_created_at ON complaints(created_at);
            CREATE INDEX IF NOT EXISTS idx_complaints_department ON complaints(assigned_department);

            CREATE TABLE IF NOT EXISTS status_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                complaint_id TEXT NOT NULL,
                old_status TEXT,
                new_status TEXT NOT NULL,
                changed_by TEXT NOT NULL,
                public_note TEXT DEFAULT '',
                internal_note TEXT DEFAULT '',
                created_at TEXT NOT NULL,
                FOREIGN KEY (complaint_id) REFERENCES complaints(complaint_id) ON DELETE CASCADE
            );

            CREATE INDEX IF NOT EXISTS idx_history_complaint_id ON status_history(complaint_id);

            CREATE TABLE IF NOT EXISTS admins (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL UNIQUE,
                full_name TEXT NOT NULL,
                role TEXT NOT NULL DEFAULT 'admin',
                password_hash TEXT NOT NULL,
                failed_attempts INTEGER NOT NULL DEFAULT 0,
                locked_until TEXT,
                created_at TEXT NOT NULL,
                last_login_at TEXT
            );
            """
        )


def _deserialize_complaint(row: Optional[sqlite3.Row]) -> Optional[Dict[str, Any]]:
    if row is None:
        return None
    record = dict(row)
    for json_field in ("urgency_signals", "keywords"):
        raw = record.get(json_field)
        if isinstance(raw, str):
            try:
                record[json_field] = json.loads(raw)
            except json.JSONDecodeError:
                record[json_field] = []
    return record


def create_complaint(
    submission: Dict[str, str],
    analysis: Dict[str, Any],
    db_path: Path = DB_PATH,
) -> Dict[str, Any]:
    """Persist a new complaint and its initial status history entry."""
    now = utc_now_iso()
    priority = analysis["priority"]
    sla_hours = int(analysis.get("sla_hours") or PRIORITY_SLA_HOURS.get(priority, 48))

    with get_connection(db_path) as conn:
        complaint_id = generate_complaint_id()
        for _ in range(10):
            existing = conn.execute(
                "SELECT 1 FROM complaints WHERE complaint_id = ?",
                (complaint_id,),
            ).fetchone()
            if existing is None:
                break
            complaint_id = generate_complaint_id()
        else:
            raise RuntimeError("Could not generate a unique complaint ID. Please try again.")

        conn.execute(
            """
            INSERT INTO complaints (
                complaint_id, complainant_name, complainant_email, complainant_phone,
                channel, location, reference_number, title, description,
                predicted_category, category_confidence,
                sentiment_label, sentiment_score,
                urgency_level, urgency_score, urgency_signals,
                priority, sla_hours,
                recommended_department, secondary_department, assigned_department,
                keywords, analysis_summary, model_source,
                status, public_note, internal_note,
                created_at, updated_at, resolved_at
            ) VALUES (
                ?, ?, ?, ?,
                ?, ?, ?, ?, ?,
                ?, ?,
                ?, ?,
                ?, ?, ?,
                ?, ?,
                ?, ?, ?,
                ?, ?, ?,
                ?, ?, ?,
                ?, ?, ?
            )
            """,
            (
                complaint_id,
                submission["complainant_name"],
                submission["complainant_email"],
                submission.get("complainant_phone", ""),
                submission["channel"],
                submission.get("location", ""),
                submission.get("reference_number", ""),
                submission["title"],
                submission["description"],
                analysis["category"],
                float(analysis["category_confidence"]),
                analysis["sentiment_label"],
                float(analysis["sentiment_score"]),
                analysis["urgency_level"],
                int(analysis["urgency_score"]),
                json.dumps(analysis.get("urgency_signals", [])),
                priority,
                sla_hours,
                analysis["recommended_department"],
                analysis.get("secondary_department", ""),
                analysis["recommended_department"],
                json.dumps(analysis.get("keywords", [])),
                analysis.get("summary", ""),
                analysis.get("model_source", ""),
                "Submitted",
                f"Complaint received and automatically routed to {analysis['recommended_department']}.",
                "",
                now,
                now,
                None,
            ),
        )

        conn.execute(
            """
            INSERT INTO status_history (
                complaint_id, old_status, new_status, changed_by, public_note, internal_note, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                complaint_id,
                None,
                "Submitted",
                "AI Triage System",
                f"Auto-classified as '{analysis['category']}' ({priority}) and assigned to {analysis['recommended_department']}.",
                "",
                now,
            ),
        )

        row = conn.execute(
            "SELECT * FROM complaints WHERE complaint_id = ?",
            (complaint_id,),
        ).fetchone()
    return _deserialize_complaint(row)  # type: ignore[return-value]


def get_complaint_by_id(
    complaint_id: str,
    db_path: Path = DB_PATH,
) -> Optional[Dict[str, Any]]:
    """Fetch a single complaint record by unique tracking ID."""
    with get_connection(db_path) as conn:
        row = conn.execute(
            "SELECT * FROM complaints WHERE complaint_id = ?",
            (complaint_id.strip().upper(),),
        ).fetchone()
    return _deserialize_complaint(row)


def get_complaint_history(
    complaint_id: str,
    include_internal: bool = False,
    db_path: Path = DB_PATH,
) -> List[Dict[str, Any]]:
    """Return chronological status history entries for a complaint."""
    with get_connection(db_path) as conn:
        rows = conn.execute(
            """
            SELECT id, complaint_id, old_status, new_status, changed_by,
                   public_note, internal_note, created_at
            FROM status_history
            WHERE complaint_id = ?
            ORDER BY created_at ASC, id ASC
            """,
            (complaint_id.strip().upper(),),
        ).fetchall()

    items: List[Dict[str, Any]] = []
    for row in rows:
        item = dict(row)
        if not include_internal:
            item.pop("internal_note", None)
        items.append(item)
    return items


def fetch_complaints_df(
    filters: Optional[Dict[str, Any]] = None,
    db_path: Path = DB_PATH,
) -> pd.DataFrame:
    """Return complaints matching optional filters as a Pandas DataFrame."""
    where_clauses: List[str] = []
    params: List[Any] = []
    filters = filters or {}

    if filters.get("statuses"):
        placeholders = ",".join("?" for _ in filters["statuses"])
        where_clauses.append(f"status IN ({placeholders})")
        params.extend(filters["statuses"])

    if filters.get("priorities"):
        placeholders = ",".join("?" for _ in filters["priorities"])
        where_clauses.append(f"priority IN ({placeholders})")
        params.extend(filters["priorities"])

    if filters.get("categories"):
        placeholders = ",".join("?" for _ in filters["categories"])
        where_clauses.append(f"predicted_category IN ({placeholders})")
        params.extend(filters["categories"])

    if filters.get("sentiments"):
        placeholders = ",".join("?" for _ in filters["sentiments"])
        where_clauses.append(f"sentiment_label IN ({placeholders})")
        params.extend(filters["sentiments"])

    if filters.get("departments"):
        placeholders = ",".join("?" for _ in filters["departments"])
        where_clauses.append(f"assigned_department IN ({placeholders})")
        params.extend(filters["departments"])

    if filters.get("date_from"):
        where_clauses.append("substr(created_at, 1, 10) >= ?")
        params.append(str(filters["date_from"]))

    if filters.get("date_to"):
        where_clauses.append("substr(created_at, 1, 10) <= ?")
        params.append(str(filters["date_to"]))

    search = (filters.get("search") or "").strip()
    if search:
        like_term = f"%{search}%"
        where_clauses.append(
            "(complaint_id LIKE ? OR title LIKE ? OR description LIKE ? "
            "OR complainant_name LIKE ? OR complainant_email LIKE ? OR reference_number LIKE ?)"
        )
        params.extend([like_term] * 6)

    query = "SELECT * FROM complaints"
    if where_clauses:
        query += " WHERE " + " AND ".join(where_clauses)
    query += " ORDER BY created_at DESC, id DESC"

    with get_connection(db_path) as conn:
        df = pd.read_sql_query(query, conn, params=params)
    return df


def update_complaint(
    complaint_id: str,
    new_status: str,
    new_priority: str,
    new_department: str,
    public_note: str,
    internal_note: str,
    changed_by: str,
    db_path: Path = DB_PATH,
) -> bool:
    """Update complaint status/priority/department and record an audit history row."""
    now = utc_now_iso()
    cid = complaint_id.strip().upper()
    new_sla = PRIORITY_SLA_HOURS.get(new_priority, 48)

    with get_connection(db_path) as conn:
        current = conn.execute(
            "SELECT status, priority, assigned_department, resolved_at FROM complaints WHERE complaint_id = ?",
            (cid,),
        ).fetchone()
        if current is None:
            return False

        old_status = current["status"]
        resolved_at = current["resolved_at"]
        if new_status in CLOSED_STATUSES and not resolved_at:
            resolved_at = now
        elif new_status in OPEN_STATUSES:
            resolved_at = None

        conn.execute(
            """
            UPDATE complaints
            SET status = ?,
                priority = ?,
                sla_hours = ?,
                assigned_department = ?,
                public_note = ?,
                internal_note = ?,
                updated_at = ?,
                resolved_at = ?
            WHERE complaint_id = ?
            """,
            (
                new_status,
                new_priority,
                new_sla,
                new_department,
                public_note.strip(),
                internal_note.strip(),
                now,
                resolved_at,
                cid,
            ),
        )

        notes_parts: List[str] = []
        if public_note.strip():
            notes_parts.append(public_note.strip())
        if current["priority"] != new_priority:
            notes_parts.append(f"Priority updated: {current['priority']} → {new_priority}.")
        if current["assigned_department"] != new_department:
            notes_parts.append(
                f"Department reassigned: {current['assigned_department']} → {new_department}."
            )
        history_public = " ".join(notes_parts) or f"Status set to {new_status}."

        conn.execute(
            """
            INSERT INTO status_history (
                complaint_id, old_status, new_status, changed_by, public_note, internal_note, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                cid,
                old_status,
                new_status,
                changed_by,
                history_public,
                internal_note.strip(),
                now,
            ),
        )
    return True


def bulk_update_status(
    complaint_ids: List[str],
    new_status: str,
    public_note: str,
    changed_by: str,
    db_path: Path = DB_PATH,
) -> int:
    """Update status for multiple complaints inside one transaction."""
    if not complaint_ids:
        return 0
    now = utc_now_iso()
    updated = 0
    with get_connection(db_path) as conn:
        for raw_id in complaint_ids:
            cid = raw_id.strip().upper()
            current = conn.execute(
                "SELECT status, resolved_at FROM complaints WHERE complaint_id = ?",
                (cid,),
            ).fetchone()
            if current is None:
                continue
            resolved_at = current["resolved_at"]
            if new_status in CLOSED_STATUSES and not resolved_at:
                resolved_at = now
            elif new_status in OPEN_STATUSES:
                resolved_at = None

            conn.execute(
                """
                UPDATE complaints
                SET status = ?, public_note = ?, updated_at = ?, resolved_at = ?
                WHERE complaint_id = ?
                """,
                (new_status, public_note.strip(), now, resolved_at, cid),
            )
            conn.execute(
                """
                INSERT INTO status_history (
                    complaint_id, old_status, new_status, changed_by, public_note, internal_note, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    cid,
                    current["status"],
                    new_status,
                    changed_by,
                    public_note.strip() or f"Bulk status update to {new_status}.",
                    "",
                    now,
                ),
            )
            updated += 1
    return updated


def delete_complaint(complaint_id: str, db_path: Path = DB_PATH) -> bool:
    """Delete a complaint and its status history."""
    with get_connection(db_path) as conn:
        cursor = conn.execute(
            "DELETE FROM complaints WHERE complaint_id = ?",
            (complaint_id.strip().upper(),),
        )
        return cursor.rowcount > 0


def get_summary_metrics(db_path: Path = DB_PATH) -> Dict[str, Any]:
    """Compute real live KPI metrics directly from SQLite (zero fake numbers)."""
    df = fetch_complaints_df(db_path=db_path)
    if df.empty:
        return {
            "total": 0,
            "open": 0,
            "resolved": 0,
            "critical_high": 0,
            "escalated": 0,
            "negative_sentiment": 0,
            "sla_breached": 0,
            "avg_resolution_hours": None,
            "avg_urgency_score": None,
            "resolution_rate": None,
        }

    total = len(df)
    open_count = int(df["status"].isin(OPEN_STATUSES).sum())
    resolved_count = int(df["status"].isin(["Resolved", "Closed"]).sum())
    critical_high = int(
        (df["priority"].isin(["P1 - Critical", "P2 - High"]) & df["status"].isin(OPEN_STATUSES)).sum()
    )
    escalated = int((df["status"] == "Escalated").sum())
    negative = int((df["sentiment_label"] == "Negative").sum())
    avg_urgency = float(df["urgency_score"].mean())

    sla_breached = sum(
        1
        for _, row in df.iterrows()
        if is_sla_breached(row["created_at"], int(row["sla_hours"]), row["status"], row["resolved_at"])
    )

    resolved_df = df[df["status"].isin(["Resolved", "Closed"]) & df["resolved_at"].notna()].copy()
    avg_resolution_hours: Optional[float] = None
    if not resolved_df.empty:
        created_ts = pd.to_datetime(resolved_df["created_at"], utc=True, errors="coerce")
        resolved_ts = pd.to_datetime(resolved_df["resolved_at"], utc=True, errors="coerce")
        diffs = (resolved_ts - created_ts).dt.total_seconds() / 3600.0
        diffs = diffs.dropna()
        if not diffs.empty:
            avg_resolution_hours = float(diffs.clip(lower=0).mean())

    resolution_rate = (resolved_count / total) * 100.0 if total > 0 else None

    return {
        "total": total,
        "open": open_count,
        "resolved": resolved_count,
        "critical_high": critical_high,
        "escalated": escalated,
        "negative_sentiment": negative,
        "sla_breached": sla_breached,
        "avg_resolution_hours": avg_resolution_hours,
        "avg_urgency_score": avg_urgency,
        "resolution_rate": resolution_rate,
    }


def get_admin_count(db_path: Path = DB_PATH) -> int:
    """Return total number of registered admin accounts."""
    with get_connection(db_path) as conn:
        row = conn.execute("SELECT COUNT(*) AS cnt FROM admins").fetchone()
    return int(row["cnt"]) if row else 0


def create_admin_record(
    username: str,
    full_name: str,
    password_hash: str,
    role: str = "admin",
    db_path: Path = DB_PATH,
) -> Tuple[bool, str]:
    """Insert a new admin user record."""
    now = utc_now_iso()
    try:
        with get_connection(db_path) as conn:
            conn.execute(
                """
                INSERT INTO admins (username, full_name, role, password_hash, created_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (username.strip().lower(), full_name.strip(), role, password_hash, now),
            )
        return True, "Admin account created successfully."
    except sqlite3.IntegrityError:
        return False, "An admin account with that username already exists."


def get_admin_by_username(
    username: str,
    db_path: Path = DB_PATH,
) -> Optional[Dict[str, Any]]:
    """Look up an admin record by username."""
    with get_connection(db_path) as conn:
        row = conn.execute(
            "SELECT * FROM admins WHERE username = ?",
            (username.strip().lower(),),
        ).fetchone()
    return dict(row) if row else None


def list_admins(db_path: Path = DB_PATH) -> List[Dict[str, Any]]:
    """Return non-sensitive metadata for all admin accounts."""
    with get_connection(db_path) as conn:
        rows = conn.execute(
            """
            SELECT id, username, full_name, role, created_at, last_login_at
            FROM admins
            ORDER BY created_at ASC
            """
        ).fetchall()
    return [dict(r) for r in rows]


def record_admin_login_success(username: str, db_path: Path = DB_PATH) -> None:
    """Reset failed attempts and update last login timestamp."""
    with get_connection(db_path) as conn:
        conn.execute(
            """
            UPDATE admins
            SET failed_attempts = 0, locked_until = NULL, last_login_at = ?
            WHERE username = ?
            """,
            (utc_now_iso(), username.strip().lower()),
        )


def record_admin_login_failure(
    username: str,
    max_attempts: int,
    lockout_minutes: int,
    db_path: Path = DB_PATH,
) -> Tuple[int, Optional[str]]:
    """Increment failed login attempts and apply temporary lockout if exceeded."""
    from datetime import datetime, timedelta, timezone

    uname = username.strip().lower()
    with get_connection(db_path) as conn:
        row = conn.execute(
            "SELECT failed_attempts FROM admins WHERE username = ?",
            (uname,),
        ).fetchone()
        if row is None:
            return 0, None
        attempts = int(row["failed_attempts"]) + 1
        locked_until = None
        if attempts >= max_attempts:
            locked_until = (
                datetime.now(timezone.utc) + timedelta(minutes=lockout_minutes)
            ).replace(microsecond=0).isoformat()
        conn.execute(
            "UPDATE admins SET failed_attempts = ?, locked_until = ? WHERE username = ?",
            (attempts, locked_until, uname),
        )
        return attempts, locked_until


def update_admin_password(username: str, new_password_hash: str, db_path: Path = DB_PATH) -> bool:
    """Update an admin user's password hash."""
    with get_connection(db_path) as conn:
        cursor = conn.execute(
            "UPDATE admins SET password_hash = ?, failed_attempts = 0, locked_until = NULL WHERE username = ?",
            (new_password_hash, username.strip().lower()),
        )
        return cursor.rowcount > 0
