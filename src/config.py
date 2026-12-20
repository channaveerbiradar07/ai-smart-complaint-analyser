"""Configuration constants for AI Smart Complaint Analyser 2.0."""

from pathlib import Path

# Paths
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
MODELS_DIR = BASE_DIR / "models"
DB_PATH = DATA_DIR / "complaints.db"
TRAINING_DATA_PATH = DATA_DIR / "training_data.csv"
MODEL_PATH = MODELS_DIR / "complaint_classifier.joblib"
METRICS_PATH = MODELS_DIR / "metrics.json"

# Ensure required runtime directories exist
DATA_DIR.mkdir(parents=True, exist_ok=True)
MODELS_DIR.mkdir(parents=True, exist_ok=True)

# Application metadata
APP_NAME = "AI Smart Complaint Analyser 2.0"
APP_SHORT_NAME = "Complaint Analyser 2.0"
APP_VERSION = "2.0.0"

# Complaint categories
CATEGORIES = [
    "Billing & Payments",
    "Technical & IT Support",
    "Customer Service & Conduct",
    "Delivery & Logistics",
    "Product Quality & Defects",
    "Account & Security",
    "Infrastructure & Facilities",
    "Legal, Fraud & Compliance",
]

# Category -> primary department, secondary backup, and base risk weight (0.0 - 1.0)
CATEGORY_DEPARTMENT_MAP = {
    "Billing & Payments": {
        "department": "Finance & Billing Department",
        "secondary": "Customer Relations Department",
        "risk_weight": 0.60,
        "description": "Invoices, duplicate charges, refunds, payment failures, and pricing disputes.",
    },
    "Technical & IT Support": {
        "department": "IT & Technical Support Team",
        "secondary": "Quality Assurance & Engineering",
        "risk_weight": 0.68,
        "description": "Software bugs, outages, app crashes, integration errors, and connectivity problems.",
    },
    "Customer Service & Conduct": {
        "department": "Customer Relations Department",
        "secondary": "Human Resources & Ethics",
        "risk_weight": 0.50,
        "description": "Support delays, staff behavior, miscommunication, and unresolved follow-ups.",
    },
    "Delivery & Logistics": {
        "department": "Logistics & Fulfillment Department",
        "secondary": "Customer Relations Department",
        "risk_weight": 0.55,
        "description": "Late shipments, lost packages, wrong items delivered, and damaged parcels.",
    },
    "Product Quality & Defects": {
        "department": "Quality Assurance & Engineering",
        "secondary": "Logistics & Fulfillment Department",
        "risk_weight": 0.72,
        "description": "Hardware malfunctions, defective items, safety defects, and missing components.",
    },
    "Account & Security": {
        "department": "Information Security & Account Ops",
        "secondary": "IT & Technical Support Team",
        "risk_weight": 0.90,
        "description": "Unauthorized access, data leaks, phishing, login lockouts, and privacy issues.",
    },
    "Infrastructure & Facilities": {
        "department": "Facilities & Maintenance Department",
        "secondary": "Health, Safety & Environment",
        "risk_weight": 0.75,
        "description": "Power outages, water leaks, HVAC failures, accessibility, and physical hazards.",
    },
    "Legal, Fraud & Compliance": {
        "department": "Legal & Compliance Division",
        "secondary": "Information Security & Account Ops",
        "risk_weight": 0.95,
        "description": "Fraudulent activity, regulatory violations, contract breaches, and formal disputes.",
    },
}

DEPARTMENTS = sorted(
    {info["department"] for info in CATEGORY_DEPARTMENT_MAP.values()}
    | {info["secondary"] for info in CATEGORY_DEPARTMENT_MAP.values()}
)

# Workflow statuses
STATUSES = [
    "Submitted",
    "Under Review",
    "In Progress",
    "Escalated",
    "Resolved",
    "Closed",
    "Rejected",
]

OPEN_STATUSES = ["Submitted", "Under Review", "In Progress", "Escalated"]
CLOSED_STATUSES = ["Resolved", "Closed", "Rejected"]

# Priority levels and target SLA response windows (in hours)
PRIORITY_LEVELS = ["P1 - Critical", "P2 - High", "P3 - Medium", "P4 - Low"]

PRIORITY_SLA_HOURS = {
    "P1 - Critical": 4,
    "P2 - High": 12,
    "P3 - Medium": 48,
    "P4 - Low": 96,
}

URGENCY_LEVELS = ["Critical", "High", "Medium", "Low"]
SENTIMENT_LABELS = ["Negative", "Neutral", "Positive"]

# Allowed input channels
CHANNELS = [
    "Web Portal",
    "Mobile App",
    "Email",
    "Phone Call",
    "Walk-in / Branch",
    "Social Media",
]

# Validation bounds
MAX_NAME_LENGTH = 100
MAX_EMAIL_LENGTH = 150
MAX_PHONE_LENGTH = 25
MAX_TITLE_LENGTH = 140
MIN_TITLE_LENGTH = 5
MAX_DESCRIPTION_LENGTH = 4000
MIN_DESCRIPTION_LENGTH = 20
MAX_LOCATION_LENGTH = 150
MAX_REFERENCE_LENGTH = 60
MAX_NOTE_LENGTH = 2000

# Security settings
PBKDF2_ITERATIONS = 200_000
MAX_FAILED_LOGIN_ATTEMPTS = 5
LOCKOUT_MINUTES = 15
SESSION_TIMEOUT_MINUTES = 60

# Color palette (Blue & White professional theme)
COLORS = {
    "primary": "#1D4ED8",
    "primary_dark": "#1E3A8A",
    "primary_light": "#3B82F6",
    "primary_soft": "#DBEAFE",
    "bg": "#F8FAFC",
    "surface": "#FFFFFF",
    "border": "#CBD5E1",
    "text": "#0F172A",
    "muted": "#475569",
    "success": "#059669",
    "warning": "#D97706",
    "danger": "#DC2626",
    "info": "#0284C7",
}

PRIORITY_COLORS = {
    "P1 - Critical": "#DC2626",
    "P2 - High": "#EA580C",
    "P3 - Medium": "#2563EB",
    "P4 - Low": "#059669",
}

STATUS_COLORS = {
    "Submitted": "#2563EB",
    "Under Review": "#7C3AED",
    "In Progress": "#0284C7",
    "Escalated": "#DC2626",
    "Resolved": "#059669",
    "Closed": "#475569",
    "Rejected": "#991B1B",
}

SENTIMENT_COLORS = {
    "Negative": "#DC2626",
    "Neutral": "#64748B",
    "Positive": "#059669",
}

URGENCY_COLORS = {
    "Critical": "#DC2626",
    "High": "#EA580C",
    "Medium": "#D97706",
    "Low": "#059669",
}
