"""Training script for the AI Smart Complaint Analyser 2.0 ML classifier.

Trains a TF-IDF + Logistic Regression pipeline on ``data/training_data.csv``,
evaluates it with stratified k-fold cross-validation, and saves both the
serialized model artifact and the honest evaluation metrics JSON.
"""

from __future__ import annotations

import inspect
import json
import sys
from pathlib import Path
from typing import Any, Dict

import joblib
import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix, f1_score
from sklearn.model_selection import StratifiedKFold, cross_val_predict
from sklearn.pipeline import FeatureUnion, Pipeline

# Allow running directly as ``python src/train_model.py``
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.config import METRICS_PATH, MODEL_PATH, TRAINING_DATA_PATH  # noqa: E402
from src.utils import utc_now_iso  # noqa: E402


def build_pipeline() -> Pipeline:
    """Create the Word+Char TF-IDF + Logistic Regression classification pipeline."""
    logreg_kwargs: Dict[str, Any] = {
        "max_iter": 2000,
        "class_weight": "balanced",
        "random_state": 42,
    }
    if "alpha" in inspect.signature(LogisticRegression.__init__).parameters:
        logreg_kwargs["alpha"] = 0.25  # equivalent to C=4.0 in sklearn 1.10+
    else:
        logreg_kwargs["C"] = 4.0

    return Pipeline(
        [
            (
                "features",
                FeatureUnion(
                    [
                        (
                            "word_tfidf",
                            TfidfVectorizer(
                                lowercase=True,
                                stop_words="english",
                                ngram_range=(1, 2),
                                sublinear_tf=True,
                                min_df=1,
                                max_features=6000,
                            ),
                        ),
                        (
                            "char_tfidf",
                            TfidfVectorizer(
                                lowercase=True,
                                analyzer="char_wb",
                                ngram_range=(3, 5),
                                sublinear_tf=True,
                                min_df=2,
                                max_features=12000,
                            ),
                        ),
                    ]
                ),
            ),
            ("clf", LogisticRegression(**logreg_kwargs)),
        ]
    )


def train_and_save(
    data_path: Path = TRAINING_DATA_PATH,
    model_path: Path = MODEL_PATH,
    metrics_path: Path = METRICS_PATH,
) -> Dict[str, Any]:
    """Train the complaint classifier, compute stratified CV metrics, and persist artifacts."""
    if not data_path.exists():
        raise FileNotFoundError(f"Training dataset not found at {data_path}")

    df = pd.read_csv(data_path)
    required_cols = {"text", "category"}
    if not required_cols.issubset(df.columns):
        raise ValueError(f"Training dataset must contain columns: {sorted(required_cols)}")

    df = df.dropna(subset=["text", "category"]).copy()
    df["text"] = df["text"].astype(str).str.strip()
    df["category"] = df["category"].astype(str).str.strip()
    df = df[(df["text"] != "") & (df["category"] != "")]

    X = np.asarray(df["text"].tolist(), dtype=object)
    y = np.asarray(df["category"].tolist(), dtype=object)
    labels = sorted(df["category"].unique().tolist())

    min_class_count = int(df["category"].value_counts().min())
    n_splits = max(2, min(5, min_class_count))
    cv = StratifiedKFold(n_splits=n_splits, shuffle=True, random_state=42)

    eval_pipeline = build_pipeline()
    oof_preds = cross_val_predict(eval_pipeline, X, y, cv=cv)

    accuracy = float(accuracy_score(y, oof_preds))
    macro_f1 = float(f1_score(y, oof_preds, average="macro"))
    weighted_f1 = float(f1_score(y, oof_preds, average="weighted"))
    report = classification_report(y, oof_preds, labels=labels, output_dict=True, zero_division=0)
    cm = confusion_matrix(y, oof_preds, labels=labels)

    # Fit final model on all available labeled data
    final_pipeline = build_pipeline()
    final_pipeline.fit(X, y)

    model_path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(final_pipeline, model_path)

    per_class = []
    for label in labels:
        row = report.get(label, {})
        per_class.append(
            {
                "category": label,
                "precision": round(float(row.get("precision", 0.0)), 4),
                "recall": round(float(row.get("recall", 0.0)), 4),
                "f1_score": round(float(row.get("f1-score", 0.0)), 4),
                "support": int(row.get("support", 0)),
            }
        )

    metrics: Dict[str, Any] = {
        "model_name": "Word+Char TF-IDF + Logistic Regression",
        "trained_at": utc_now_iso(),
        "dataset_path": str(data_path.name),
        "sample_count": int(len(df)),
        "class_count": int(len(labels)),
        "cv_folds": int(n_splits),
        "cv_accuracy": round(accuracy, 4),
        "cv_macro_f1": round(macro_f1, 4),
        "cv_weighted_f1": round(weighted_f1, 4),
        "labels": labels,
        "per_class": per_class,
        "confusion_matrix": np.asarray(cm, dtype=int).tolist(),
        "class_distribution": {k: int(v) for k, v in df["category"].value_counts().sort_index().items()},
    }

    metrics_path.parent.mkdir(parents=True, exist_ok=True)
    metrics_path.write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    return metrics


if __name__ == "__main__":
    result = train_and_save()
    print(f"Trained {result['model_name']} on {result['sample_count']} samples ({result['class_count']} classes).")
    print(
        f"{result['cv_folds']}-fold Stratified CV -> "
        f"Accuracy: {result['cv_accuracy'] * 100:.2f}% | "
        f"Macro F1: {result['cv_macro_f1'] * 100:.2f}% | "
        f"Weighted F1: {result['cv_weighted_f1'] * 100:.2f}%"
    )
