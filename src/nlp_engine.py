"""NLP & ML analysis engine for AI Smart Complaint Analyser 2.0.

Provides:
- Complaint category classification (TF-IDF + Logistic Regression)
- Sentiment analysis (VADER + complaint-domain lexical calibration)
- Urgency detection (multi-signal scoring + explainable triggers)
- Automatic priority assignment (risk-weighted matrix with SLA targets)
- Department recommendation (primary + secondary backup + rationale)
- Keyword extraction
"""

from __future__ import annotations

import json
import re
from collections import Counter
from functools import lru_cache
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import joblib

from src.config import (
    CATEGORY_DEPARTMENT_MAP,
    METRICS_PATH,
    MODEL_PATH,
    PRIORITY_SLA_HOURS,
    TRAINING_DATA_PATH,
)

# Optional VADER sentiment analyzer
try:
    from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer  # type: ignore

    _HAS_VADER = True
except ImportError:
    SentimentIntensityAnalyzer = None  # type: ignore
    _HAS_VADER = False

# Minimal stopword list for keyword extraction
_STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "been", "being", "but", "by",
    "can", "could", "did", "do", "does", "done", "during", "for", "from",
    "get", "got", "had", "has", "have", "having", "he", "her", "here", "him",
    "his", "how", "i", "if", "in", "into", "is", "it", "its", "just", "me",
    "more", "most", "my", "no", "not", "now", "of", "on", "only", "or", "our",
    "out", "over", "she", "should", "so", "some", "still", "such", "than",
    "that", "the", "their", "them", "then", "there", "these", "they", "this",
    "those", "through", "to", "too", "under", "up", "us", "very", "was", "we",
    "were", "what", "when", "where", "which", "while", "who", "will", "with",
    "would", "you", "your", "about", "after", "again", "all", "also", "am",
    "any", "because", "before", "both", "even", "ever", "every", "few", "made",
    "make", "many", "may", "might", "much", "need", "never", "once", "one",
    "other", "own", "please", "same", "since", "two", "until", "yet", "time",
    "day", "days", "week", "weeks", "month", "months", "tried", "trying",
}

# Fallback domain sentiment lexicon when VADER is unavailable
_NEGATIVE_WORDS = {
    "angry", "awful", "bad", "blocked", "breach", "broken", "burn", "burnt",
    "charged", "complaint", "corrupted", "crash", "crashes", "cracked", "damaged",
    "dangerous", "dangerously", "dead", "defective", "delay", "delayed", "denied",
    "dented", "dirty", "disappointed", "disrespectful", "down", "duplicate",
    "error", "expired", "exposed", "fail", "failed", "failing", "failure", "fake",
    "fault", "flooding", "forged", "fraud", "fraudulent", "freezes", "frustrated",
    "furious", "glitch", "hacked", "harassment", "hazard", "horrible", "ignored",
    "illegal", "inacceptable", "incorrect", "injured", "injury", "invalid", "issue",
    "jammed", "late", "leak", "leaking", "leaks", "locked", "lost", "malicious",
    "missing", "misleading", "offline", "outage", "overcharged", "overheats",
    "penalty", "phishing", "poor", "problem", "refused", "rude", "scam", "serious",
    "shattered", "smoke", "spam", "sparking", "stolen", "stuck", "suspended",
    "terrible", "threat", "trapped", "unauthorized", "unacceptable", "unsafe",
    "unprofessional", "unresolved", "urgent", "violated", "warning", "worst", "wrong",
}

_POSITIVE_WORDS = {
    "appreciate", "appreciated", "awesome", "clear", "courteous", "excellent",
    "fast", "friendly", "good", "grateful", "great", "happy", "helpful", "kind",
    "nice", "polite", "professional", "prompt", "quick", "resolved", "satisfied",
    "smooth", "supportive", "thank", "thanks", "thankful", "wonderful", "well",
}

_NEGATIONS = {"not", "no", "never", "neither", "hardly", "without", "didn't", "don't", "doesn't", "can't", "won't", "isn't", "wasn't"}

# Urgency detection signal tiers: (regex_pattern, weight, human_label)
_URGENCY_SIGNALS: List[Tuple[str, int, str]] = [
    # Critical safety / security / outage / legal triggers
    (r"\b(fire|smoke|sparking|explod\w*|electric shock|exposed live|live wire|gas leak|burn\w* injury)\b", 42, "Physical safety / fire hazard"),
    (r"\b(trapped|injur\w*|hospital|bleed\w*|medical emergency|life[- ]threat\w*|fall hazard|sewage)\b", 40, "Safety / health emergency"),
    (r"\b(hacked|data breach|data leak|unauthorized access|account takeover|phishing|identity theft|stolen card|exposed\b.{0,20}\b(token|password|data|id))\b", 38, "Active security / privacy risk"),
    (r"\b(fraud\w*|scam|forged|bribery|extortion|illegal dumping|whistleblower|lawsuit|legal notice|regulatory)\b", 34, "Legal / fraud / compliance escalation"),
    (r"\b(system outage|production down|offline|completely down|all users|entire team|cannot access|blocked from)\b", 34, "Service outage / critical disruption"),
    (r"\b(flood\w*|pipe leak|power outage|elevator\s+\w*\s*stuck)\b", 32, "Severe facility disruption"),
    # High urgency triggers
    (r"\b(urgent\w*|immediately|asap|right now|critical|emergency|severe\w*|danger\w*)\b", 24, "Explicit urgency language"),
    (r"\b(overcharged|charged twice|double charged|deducted twice|unauthorized charge|fraudulent order|payment failed)\b", 22, "Direct financial impact"),
    (r"\b(deadline|missed\b.{0,15}\bdeadline|tomorrow|today|within\s+\d+\s+hours?|expired)\b", 18, "Time-sensitive deadline"),
    (r"\b(third time|fourth time|fifth time|multiple times|repeatedly|still not|no response|weeks? ago|months? ago|escalat\w*)\b", 16, "Repeated / prolonged unresolved issue"),
    (r"\b(lost in transit|never arrived|missing|stolen|shattered|cracked|broken|defective)\b", 14, "Service/product failure"),
    # Moderate urgency triggers
    (r"\b(late|delayed|delay|pending|slow|waiting|wrong item|incorrect)\b", 10, "Service delay or error"),
]

# Category fallback keyword dictionary (used only if ML model cannot be loaded)
_FALLBACK_CATEGORY_KEYWORDS: Dict[str, List[str]] = {
    "Billing & Payments": ["invoice", "bill", "billed", "billing", "charge", "charged", "overcharged", "refund", "payment", "card", "bank", "fee", "gst", "tax", "subscription", "deducted", "renewal", "deposit", "credit"],
    "Technical & IT Support": ["app", "website", "portal", "api", "error", "crash", "crashes", "bug", "server", "outage", "offline", "login", "sync", "backup", "vpn", "wifi", "wi-fi", "software", "ssl", "database", "update"],
    "Customer Service & Conduct": ["rude", "agent", "representative", "staff", "manager", "support", "service", "hold", "callback", "ignored", "unprofessional", "disrespectful", "escalate", "ticket", "communication", "salesperson", "helpline"],
    "Delivery & Logistics": ["delivery", "delivered", "package", "parcel", "courier", "shipping", "shipment", "tracking", "warehouse", "transit", "driver", "freight", "pickup", "carton", "order", "wrong item", "late"],
    "Product Quality & Defects": ["defective", "defect", "broken", "battery", "overheats", "screen", "cracked", "damaged", "motor", "leak", "leaks", "quality", "malfunction", "warranty", "missing screws", "headphone", "machine", "printer"],
    "Account & Security": ["unauthorized", "hacked", "phishing", "breach", "password", "two-factor", "2fa", "account", "locked", "privacy", "token", "suspicious", "identity", "security", "permission", "login", "credentials"],
    "Infrastructure & Facilities": ["pipe", "flooding", "power", "elevator", "hvac", "air conditioning", "staircase", "handrail", "parking", "restroom", "sewage", "ceiling", "ramp", "fire exit", "streetlight", "pothole", "electrical", "building", "water"],
    "Legal, Fraud & Compliance": ["fraud", "fraudulent", "scam", "forged", "contract", "legal", "notice", "lawsuit", "gdpr", "compliance", "regulatory", "counterfeit", "bribery", "whistleblower", "copyright", "trademark", "harassment", "authority"],
}


def preprocess_text(text: str) -> str:
    """Clean complaint text for analysis and keyword extraction."""
    cleaned = re.sub(r"https?://\S+|www\.\S+", " ", text or "")
    cleaned = re.sub(r"\s+", " ", cleaned)
    return cleaned.strip()


@lru_cache(maxsize=1)
def _get_vader_analyzer() -> Any:
    if _HAS_VADER and SentimentIntensityAnalyzer is not None:
        analyzer = SentimentIntensityAnalyzer()
        # Neutralize domain nouns that carry non-sentiment meaning in complaints
        for neutral_term in (
            "credit", "security", "trust", "interest", "warranty",
            "support", "care", "share", "award", "permit", "approval",
        ):
            analyzer.lexicon[neutral_term] = 0.0
        return analyzer
    return None


def _ensure_model_loaded(
    model_path: Path = MODEL_PATH,
    training_path: Path = TRAINING_DATA_PATH,
    metrics_path: Path = METRICS_PATH,
) -> Tuple[Optional[Any], str]:
    """Load the trained ML pipeline, automatically training if missing."""
    if not model_path.exists() and training_path.exists():
        from src.train_model import train_and_save

        train_and_save(data_path=training_path, model_path=model_path, metrics_path=metrics_path)

    if model_path.exists():
        try:
            pipeline = joblib.load(model_path)
            return pipeline, "ML Pipeline (TF-IDF + Logistic Regression)"
        except Exception:
            pass
    return None, "Keyword Heuristic Fallback"


# Cache loaded pipeline in memory; call clear_model_cache() after retraining
_CACHED_MODEL: Optional[Any] = None
_CACHED_SOURCE: str = ""


def clear_model_cache() -> None:
    """Clear the cached ML classifier so newly trained artifacts reload immediately."""
    global _CACHED_MODEL, _CACHED_SOURCE
    _CACHED_MODEL = None
    _CACHED_SOURCE = ""


def get_model_and_source() -> Tuple[Optional[Any], str]:
    """Return cached ML pipeline and descriptive model source label."""
    global _CACHED_MODEL, _CACHED_SOURCE
    if _CACHED_MODEL is None:
        _CACHED_MODEL, _CACHED_SOURCE = _ensure_model_loaded()
    return _CACHED_MODEL, _CACHED_SOURCE


def load_model_metrics(metrics_path: Path = METRICS_PATH) -> Optional[Dict[str, Any]]:
    """Load saved cross-validation evaluation metrics JSON if available."""
    if not metrics_path.exists():
        return None
    try:
        return json.loads(metrics_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None


def classify_complaint(text: str) -> Tuple[str, float, Dict[str, float], str]:
    """Predict category and confidence probabilities across all categories."""
    cleaned = preprocess_text(text)
    model, source = get_model_and_source()

    if model is not None:
        proba = model.predict_proba([cleaned])[0]
        classes = list(model.classes_)
        prob_map = {str(cls): round(float(p), 4) for cls, p in zip(classes, proba)}
        best_category = max(prob_map, key=lambda k: prob_map[k])
        return best_category, prob_map[best_category], dict(sorted(prob_map.items(), key=lambda x: x[1], reverse=True)), source

    # Safe fallback if joblib model is unavailable
    lowered = cleaned.lower()
    raw_scores: Dict[str, float] = {}
    for cat, kws in _FALLBACK_CATEGORY_KEYWORDS.items():
        score = sum(1.0 for kw in kws if kw in lowered)
        raw_scores[cat] = score
    total = sum(raw_scores.values())
    if total == 0:
        uniform = round(1.0 / len(_FALLBACK_CATEGORY_KEYWORDS), 4)
        prob_map = {cat: uniform for cat in _FALLBACK_CATEGORY_KEYWORDS}
        return "Customer Service & Conduct", uniform, prob_map, source
    prob_map = {cat: round(val / total, 4) for cat, val in raw_scores.items()}
    best_cat = max(prob_map, key=lambda k: prob_map[k])
    return best_cat, prob_map[best_cat], dict(sorted(prob_map.items(), key=lambda x: x[1], reverse=True)), source


def analyze_sentiment(text: str) -> Tuple[str, float, str]:
    """Compute sentiment label, compound polarity score (-1 to +1), and engine used."""
    cleaned = preprocess_text(text)
    vader = _get_vader_analyzer()

    if vader is not None:
        scores = vader.polarity_scores(cleaned)
        compound = float(scores["compound"])
        engine = "VADER Sentiment Lexicon"
    else:
        tokens = re.findall(r"[a-z']+", cleaned.lower())
        score = 0.0
        for idx, token in enumerate(tokens):
            window = tokens[max(0, idx - 2): idx]
            negated = any(w in _NEGATIONS for w in window)
            if token in _NEGATIVE_WORDS:
                score += 0.6 if negated else -1.0
            elif token in _POSITIVE_WORDS:
                score += -0.6 if negated else 1.0
        compound = max(-1.0, min(1.0, score / max(2.0, (len(tokens) ** 0.5))))
        engine = "Built-in Domain Sentiment Lexicon"

    # Light domain calibration for strongly negative factual complaint terms
    lowered = cleaned.lower()
    domain_penalties = [
        ("overcharged", -0.15),
        ("charged twice", -0.18),
        ("unauthorized", -0.22),
        ("hacked", -0.25),
        ("data breach", -0.25),
        ("outage", -0.18),
        ("unacceptable", -0.20),
        ("never arrived", -0.16),
        ("not received", -0.18),
        ("no response", -0.15),
        ("scam", -0.25),
        ("forged", -0.25),
        ("sparking", -0.22),
        ("leaking", -0.14),
        ("shattered", -0.16),
        ("double charged", -0.18),
        ("refund pending", -0.12),
    ]
    adjustment = 0.0
    for phrase, delta in domain_penalties:
        if phrase in lowered:
            adjustment += delta
    compound = max(-1.0, min(1.0, compound + max(-0.35, adjustment)))

    if compound <= -0.15:
        label = "Negative"
    elif compound >= 0.20:
        label = "Positive"
    else:
        label = "Neutral"

    return label, round(compound, 4), engine


def detect_urgency(text: str, sentiment_score: float) -> Tuple[str, int, List[str]]:
    """Detect complaint urgency score (0–100), level, and explainable signals."""
    cleaned = preprocess_text(text)
    lowered = cleaned.lower()

    score = 12  # Base score for any submitted complaint
    signals: List[str] = []

    for pattern, weight, label in _URGENCY_SIGNALS:
        if re.search(pattern, lowered):
            score += weight
            if label not in signals:
                signals.append(label)

    # Emotional intensity bonus from sentiment polarity
    if sentiment_score <= -0.70:
        score += 18
        signals.append("Very strong negative sentiment")
    elif sentiment_score <= -0.40:
        score += 10
        signals.append("Strong negative sentiment")
    elif sentiment_score <= -0.15:
        score += 4

    # Punctuation / emphasis indicators
    exclamations = cleaned.count("!")
    if exclamations >= 2:
        score += min(8, exclamations * 2)
        signals.append("High emphasis punctuation")

    alpha_words = [w for w in cleaned.split() if len(w) >= 3 and w.isalpha()]
    if alpha_words:
        caps_words = [w for w in alpha_words if w.isupper()]
        if len(caps_words) >= 2:
            score += 6
            signals.append("All-caps emphasis detected")

    score = max(0, min(100, int(round(score))))

    if score >= 75:
        level = "Critical"
    elif score >= 52:
        level = "High"
    elif score >= 30:
        level = "Medium"
    else:
        level = "Low"

    if not signals:
        signals.append("Standard complaint wording — no acute urgency triggers")

    return level, score, signals


def assign_priority(
    urgency_score: int,
    sentiment_score: float,
    category: str,
) -> Tuple[str, int, str]:
    """Combine urgency, sentiment severity, and category risk into priority + SLA."""
    cat_info = CATEGORY_DEPARTMENT_MAP.get(category, {})
    risk_weight = float(cat_info.get("risk_weight", 0.55))

    # Sentiment severity mapped to 0..100 (most negative = 100)
    sentiment_severity = max(0.0, min(100.0, (-sentiment_score) * 100.0))
    category_risk = risk_weight * 100.0

    composite = (0.58 * urgency_score) + (0.24 * category_risk) + (0.18 * sentiment_severity)

    # Hard escalation guardrails for critical urgency or severe risk
    if urgency_score >= 80 or composite >= 74:
        priority = "P1 - Critical"
    elif urgency_score >= 55 or composite >= 54:
        priority = "P2 - High"
    elif urgency_score >= 30 or composite >= 36:
        priority = "P3 - Medium"
    else:
        priority = "P4 - Low"

    sla_hours = PRIORITY_SLA_HOURS[priority]
    rationale = (
        f"Composite score {composite:.1f}/100 "
        f"(urgency {urgency_score}, category risk {category_risk:.0f}, "
        f"sentiment severity {sentiment_severity:.0f}) → target SLA {sla_hours} hrs."
    )
    return priority, sla_hours, rationale


def recommend_department(category: str, text: str) -> Tuple[str, str, str]:
    """Recommend primary & secondary department with routing explanation."""
    info = CATEGORY_DEPARTMENT_MAP.get(
        category,
        {
            "department": "Customer Relations Department",
            "secondary": "IT & Technical Support Team",
            "description": "General customer issues.",
        },
    )
    primary = info["department"]
    secondary = info["secondary"]
    lowered = text.lower()

    # Cross-department keyword cue adjustments for sharper routing
    if re.search(r"\b(data breach|hacked|unauthorized login|phishing|password reset|2fa|two-factor)\b", lowered):
        if primary != "Information Security & Account Ops":
            secondary = primary
            primary = "Information Security & Account Ops"
            return primary, secondary, "Elevated to Information Security due to account/security indicators."

    if re.search(r"\b(lawsuit|legal notice|regulatory|consumer authority|forged|fraudulent)\b", lowered):
        if primary != "Legal & Compliance Division":
            secondary = primary
            primary = "Legal & Compliance Division"
            return primary, secondary, "Escalated to Legal & Compliance due to legal or regulatory terms."

    return primary, secondary, f"Primary owner for '{category}' complaints ({info['description']})"


def extract_keywords(text: str, top_k: int = 8) -> List[str]:
    """Extract the most salient domain terms from the complaint."""
    cleaned = preprocess_text(text).lower()
    tokens = [
        tok
        for tok in re.findall(r"[a-z][a-z\-]{2,}", cleaned)
        if tok not in _STOPWORDS
    ]
    if not tokens:
        return []
    counts = Counter(tokens)
    return [word for word, _ in counts.most_common(top_k)]


def analyze_complaint(title: str, description: str) -> Dict[str, Any]:
    """Run the full AI complaint analysis pipeline and return structured results."""
    combined = f"{(title or '').strip()}. {(description or '').strip()}".strip(". ")

    category, confidence, all_probs, model_source = classify_complaint(combined)
    sentiment_label, sentiment_score, sentiment_engine = analyze_sentiment(combined)
    urgency_level, urgency_score, urgency_signals = detect_urgency(combined, sentiment_score)
    priority, sla_hours, priority_rationale = assign_priority(urgency_score, sentiment_score, category)
    department, secondary_department, routing_reason = recommend_department(category, combined)
    keywords = extract_keywords(combined)

    summary = (
        f"Classified as **{category}** ({confidence * 100:.1f}% confidence) with "
        f"**{sentiment_label}** sentiment ({sentiment_score:+.2f}) and "
        f"**{urgency_level}** urgency ({urgency_score}/100). "
        f"Assigned priority **{priority}** (SLA {sla_hours}h) and routed to **{department}**."
    )

    return {
        "category": category,
        "category_confidence": round(float(confidence), 4),
        "category_probabilities": all_probs,
        "sentiment_label": sentiment_label,
        "sentiment_score": round(float(sentiment_score), 4),
        "sentiment_engine": sentiment_engine,
        "urgency_level": urgency_level,
        "urgency_score": int(urgency_score),
        "urgency_signals": urgency_signals,
        "priority": priority,
        "sla_hours": int(sla_hours),
        "priority_rationale": priority_rationale,
        "recommended_department": department,
        "secondary_department": secondary_department,
        "routing_reason": routing_reason,
        "keywords": keywords,
        "model_source": model_source,
        "summary": summary,
    }
