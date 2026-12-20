"""Input validation and sanitization helpers."""

from __future__ import annotations

import re
from typing import Dict, List, Tuple

from src.config import (
    CHANNELS,
    DEPARTMENTS,
    MAX_DESCRIPTION_LENGTH,
    MAX_EMAIL_LENGTH,
    MAX_LOCATION_LENGTH,
    MAX_NAME_LENGTH,
    MAX_NOTE_LENGTH,
    MAX_PHONE_LENGTH,
    MAX_REFERENCE_LENGTH,
    MAX_TITLE_LENGTH,
    MIN_DESCRIPTION_LENGTH,
    MIN_TITLE_LENGTH,
    PRIORITY_LEVELS,
    STATUSES,
)

EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}$")
PHONE_RE = re.compile(r"^[0-9+\-\s()]{7,25}$")
COMPLAINT_ID_RE = re.compile(r"^CMP-\d{8}-[A-Z0-9]{6}$")
USERNAME_RE = re.compile(r"^[A-Za-z0-9_.\-]{3,40}$")


def normalize_whitespace(value: str, preserve_newlines: bool = False) -> str:
    """Trim surrounding whitespace and normalize control characters."""
    if value is None:
        return ""
    cleaned = str(value).replace("\x00", "").strip()
    if preserve_newlines:
        lines = [re.sub(r"[ \t]+", " ", line).strip() for line in cleaned.splitlines()]
        # Collapse excessive blank lines
        result = re.sub(r"\n{3,}", "\n\n", "\n".join(lines))
        return result.strip()
    return re.sub(r"\s+", " ", cleaned)


def validate_complaint_submission(
    full_name: str,
    email: str,
    phone: str,
    channel: str,
    title: str,
    description: str,
    location: str = "",
    reference_number: str = "",
) -> Tuple[bool, List[str], Dict[str, str]]:
    """Validate and clean complaint submission fields.

    Returns ``(is_valid, errors, cleaned_data)``.
    """
    errors: List[str] = []

    c_name = normalize_whitespace(full_name)
    c_email = normalize_whitespace(email).lower()
    c_phone = normalize_whitespace(phone)
    c_channel = normalize_whitespace(channel)
    c_title = normalize_whitespace(title)
    c_description = normalize_whitespace(description, preserve_newlines=True)
    c_location = normalize_whitespace(location)
    c_reference = normalize_whitespace(reference_number)

    if len(c_name) < 2:
        errors.append("Full name must be at least 2 characters.")
    elif len(c_name) > MAX_NAME_LENGTH:
        errors.append(f"Full name must be {MAX_NAME_LENGTH} characters or fewer.")

    if not c_email:
        errors.append("Email address is required.")
    elif len(c_email) > MAX_EMAIL_LENGTH or not EMAIL_RE.match(c_email):
        errors.append("Please enter a valid email address (e.g., name@example.com).")

    if c_phone:
        if len(c_phone) > MAX_PHONE_LENGTH or not PHONE_RE.match(c_phone):
            errors.append("Please enter a valid phone number (7–25 digits/symbols) or leave it blank.")

    if c_channel not in CHANNELS:
        errors.append("Please select a valid submission channel.")

    if len(c_title) < MIN_TITLE_LENGTH:
        errors.append(f"Complaint subject must be at least {MIN_TITLE_LENGTH} characters.")
    elif len(c_title) > MAX_TITLE_LENGTH:
        errors.append(f"Complaint subject must be {MAX_TITLE_LENGTH} characters or fewer.")

    if len(c_description) < MIN_DESCRIPTION_LENGTH:
        errors.append(
            f"Please describe your complaint in at least {MIN_DESCRIPTION_LENGTH} characters so the AI can analyse it accurately."
        )
    elif len(c_description) > MAX_DESCRIPTION_LENGTH:
        errors.append(f"Complaint description must be {MAX_DESCRIPTION_LENGTH} characters or fewer.")

    if len(c_location) > MAX_LOCATION_LENGTH:
        errors.append(f"Location / branch must be {MAX_LOCATION_LENGTH} characters or fewer.")

    if len(c_reference) > MAX_REFERENCE_LENGTH:
        errors.append(f"Order / reference number must be {MAX_REFERENCE_LENGTH} characters or fewer.")

    cleaned = {
        "complainant_name": c_name,
        "complainant_email": c_email,
        "complainant_phone": c_phone,
        "channel": c_channel,
        "title": c_title,
        "description": c_description,
        "location": c_location,
        "reference_number": c_reference,
    }
    return (len(errors) == 0, errors, cleaned)


def validate_tracking_id(tracking_id: str) -> Tuple[bool, str, str]:
    """Validate and normalize a complaint tracking ID."""
    normalized = normalize_whitespace(tracking_id).upper()
    if not normalized:
        return False, "Please enter a complaint tracking ID.", normalized
    if not COMPLAINT_ID_RE.match(normalized):
        return (
            False,
            "Invalid format. Expected format: CMP-YYYYMMDD-XXXXXX (e.g., CMP-20261220-A1B2C3).",
            normalized,
        )
    return True, "", normalized


def validate_admin_username(username: str) -> Tuple[bool, str, str]:
    """Validate an admin username."""
    cleaned = normalize_whitespace(username).lower()
    if not USERNAME_RE.match(cleaned):
        return (
            False,
            "Username must be 3–40 characters using letters, numbers, dots, underscores, or hyphens.",
            cleaned,
        )
    return True, "", cleaned


def validate_password_strength(password: str) -> Tuple[bool, List[str]]:
    """Enforce a sensible minimum password policy for admin accounts."""
    errors: List[str] = []
    if not password or len(password) < 8:
        errors.append("Password must be at least 8 characters long.")
    if len(password) > 128:
        errors.append("Password must be 128 characters or fewer.")
    if not any(ch.isupper() for ch in password):
        errors.append("Password must include at least one uppercase letter.")
    if not any(ch.islower() for ch in password):
        errors.append("Password must include at least one lowercase letter.")
    if not any(ch.isdigit() for ch in password):
        errors.append("Password must include at least one digit.")
    if not any(not ch.isalnum() for ch in password):
        errors.append("Password must include at least one special character (e.g., !@#$%).")
    return (len(errors) == 0, errors)


def validate_status_update(
    status: str,
    priority: str,
    department: str,
    public_note: str,
    internal_note: str,
) -> Tuple[bool, List[str]]:
    """Validate an admin complaint status update."""
    errors: List[str] = []
    if status not in STATUSES:
        errors.append("Selected status is invalid.")
    if priority not in PRIORITY_LEVELS:
        errors.append("Selected priority is invalid.")
    if department not in DEPARTMENTS:
        errors.append("Selected department is invalid.")
    if len(public_note or "") > MAX_NOTE_LENGTH:
        errors.append(f"Public response note must be {MAX_NOTE_LENGTH} characters or fewer.")
    if len(internal_note or "") > MAX_NOTE_LENGTH:
        errors.append(f"Internal note must be {MAX_NOTE_LENGTH} characters or fewer.")
    return (len(errors) == 0, errors)
