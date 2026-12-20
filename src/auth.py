"""Authentication, password hashing, and session management for admin users."""

from __future__ import annotations

import hashlib
import hmac
import os
import secrets
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Optional, Tuple

from database.db import (
    create_admin_record,
    get_admin_by_username,
    get_admin_count,
    record_admin_login_failure,
    record_admin_login_success,
    update_admin_password,
)
from src.config import (
    DB_PATH,
    LOCKOUT_MINUTES,
    MAX_FAILED_LOGIN_ATTEMPTS,
    PBKDF2_ITERATIONS,
    SESSION_TIMEOUT_MINUTES,
)
from src.utils import parse_iso_utc
from src.validators import validate_admin_username, validate_password_strength


def hash_password(password: str, iterations: int = PBKDF2_ITERATIONS) -> str:
    """Hash a password with PBKDF2-HMAC-SHA256 and a 16-byte random salt."""
    salt = secrets.token_bytes(16)
    derived = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, iterations)
    return f"pbkdf2_sha256${iterations}${salt.hex()}${derived.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    """Verify a plaintext password against a stored PBKDF2 hash in constant time."""
    if not password or not stored_hash:
        return False
    try:
        algorithm, iter_str, salt_hex, hash_hex = stored_hash.split("$", 3)
        if algorithm != "pbkdf2_sha256":
            return False
        iterations = int(iter_str)
        salt = bytes.fromhex(salt_hex)
        expected = bytes.fromhex(hash_hex)
    except (ValueError, TypeError):
        return False

    derived = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, iterations)
    return hmac.compare_digest(derived, expected)


def bootstrap_admin_from_env(db_path: Path = DB_PATH) -> bool:
    """Optionally create the first admin account from environment variables.

    Reads ``ADMIN_USERNAME``, ``ADMIN_PASSWORD``, and optional ``ADMIN_FULL_NAME``.
    Never creates a hardcoded default password.
    """
    if get_admin_count(db_path) > 0:
        return False
    env_user = os.getenv("ADMIN_USERNAME", "").strip()
    env_pass = os.getenv("ADMIN_PASSWORD", "")
    env_name = os.getenv("ADMIN_FULL_NAME", "System Administrator").strip() or "System Administrator"
    if not env_user or not env_pass:
        return False

    valid_user, _, clean_user = validate_admin_username(env_user)
    valid_pass, _ = validate_password_strength(env_pass)
    if not valid_user or not valid_pass:
        return False

    pw_hash = hash_password(env_pass)
    ok, _ = create_admin_record(clean_user, env_name, pw_hash, role="superadmin", db_path=db_path)
    return ok


def create_admin_account(
    username: str,
    full_name: str,
    password: str,
    role: str = "admin",
    db_path: Path = DB_PATH,
) -> Tuple[bool, str]:
    """Validate and register a new admin account."""
    valid_user, user_err, clean_user = validate_admin_username(username)
    if not valid_user:
        return False, user_err

    clean_name = " ".join((full_name or "").split())
    if len(clean_name) < 2:
        return False, "Full name must be at least 2 characters."

    valid_pass, pass_errors = validate_password_strength(password)
    if not valid_pass:
        return False, " ".join(pass_errors)

    pw_hash = hash_password(password)
    return create_admin_record(clean_user, clean_name, pw_hash, role=role, db_path=db_path)


def authenticate_admin(
    username: str,
    password: str,
    db_path: Path = DB_PATH,
) -> Tuple[bool, str, Optional[Dict[str, str]]]:
    """Authenticate an admin user with lockout protection.

    Returns ``(success, message, session_user_dict)``.
    """
    clean_user = (username or "").strip().lower()
    if not clean_user or not password:
        return False, "Please enter both username and password.", None

    admin = get_admin_by_username(clean_user, db_path=db_path)
    if admin is None:
        # Run a dummy PBKDF2 computation to reduce username enumeration timing leaks
        hash_password(password)
        return False, "Invalid username or password.", None

    locked_until_dt = parse_iso_utc(admin.get("locked_until"))
    now = datetime.now(timezone.utc)
    if locked_until_dt and locked_until_dt > now:
        remaining_min = max(1, int((locked_until_dt - now).total_seconds() // 60) + 1)
        return (
            False,
            f"Account temporarily locked due to repeated failed attempts. Try again in {remaining_min} min.",
            None,
        )

    if not verify_password(password, admin["password_hash"]):
        attempts, locked_until = record_admin_login_failure(
            clean_user,
            max_attempts=MAX_FAILED_LOGIN_ATTEMPTS,
            lockout_minutes=LOCKOUT_MINUTES,
            db_path=db_path,
        )
        if locked_until:
            return (
                False,
                f"Too many failed attempts. Account locked for {LOCKOUT_MINUTES} minutes.",
                None,
            )
        remaining = max(0, MAX_FAILED_LOGIN_ATTEMPTS - attempts)
        return False, f"Invalid username or password. {remaining} attempt(s) remaining before lockout.", None

    record_admin_login_success(clean_user, db_path=db_path)
    return (
        True,
        "Signed in successfully.",
        {
            "username": admin["username"],
            "full_name": admin["full_name"],
            "role": admin["role"],
            "login_at": now.replace(microsecond=0).isoformat(),
        },
    )


def change_admin_password(
    username: str,
    current_password: str,
    new_password: str,
    db_path: Path = DB_PATH,
) -> Tuple[bool, str]:
    """Verify current password and securely update to a new strong password."""
    admin = get_admin_by_username(username, db_path=db_path)
    if admin is None:
        return False, "Admin account not found."
    if not verify_password(current_password, admin["password_hash"]):
        return False, "Current password is incorrect."
    if current_password == new_password:
        return False, "New password must be different from the current password."

    valid_pass, pass_errors = validate_password_strength(new_password)
    if not valid_pass:
        return False, " ".join(pass_errors)

    ok = update_admin_password(username, hash_password(new_password), db_path=db_path)
    return (ok, "Password updated successfully." if ok else "Failed to update password.")


def is_session_valid(session_user: Optional[Dict[str, str]]) -> bool:
    """Return True if an admin session dict exists and has not expired."""
    if not session_user:
        return False
    login_dt = parse_iso_utc(session_user.get("login_at"))
    if login_dt is None:
        return False
    elapsed_minutes = (datetime.now(timezone.utc) - login_dt).total_seconds() / 60.0
    return elapsed_minutes < SESSION_TIMEOUT_MINUTES
