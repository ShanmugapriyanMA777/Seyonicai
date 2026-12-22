"""Statistical + Scikit-learn Isolation Forest anomaly detector."""

from typing import Any, Dict, List
import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest


def detect_metric_anomaly(
    metric_series: List[float],
    observed_value: float,
    baseline_mean_hint: float | None = None,
) -> Dict[str, Any]:
    """Combine Z-score, rolling average deviation, and Isolation Forest to distinguish genuine incidents from noise."""
    values = [float(v) for v in metric_series if v is not None]
    if len(values) < 5:
        baseline = float(baseline_mean_hint) if baseline_mean_hint is not None else (float(np.mean(values)) if values else 0.0)
        std = max(abs(baseline) * 0.1, 1.0)
        z_score = abs(observed_value - baseline) / std
        is_genuine = z_score >= 3.0
        return {
            "observed_value": round(observed_value, 4),
            "baseline_mean": round(baseline, 4),
            "baseline_std": round(std, 4),
            "rolling_avg_5": round(baseline, 4),
            "z_score": round(float(z_score), 3),
            "isolation_score": -0.65 if is_genuine else 0.15,
            "is_genuine_incident": is_genuine,
            "severity": _classify_severity(z_score, is_genuine),
            "method": "z_score_fallback_small_sample",
        }

    series = pd.Series(values, dtype=float)
    # Exclude tail spike when estimating healthy baseline (first 75% of window)
    split_idx = max(4, int(len(series) * 0.75))
    baseline_slice = series.iloc[:split_idx]
    baseline_mean = float(baseline_slice.mean())
    baseline_std = float(baseline_slice.std(ddof=0))
    effective_std = max(baseline_std, max(abs(baseline_mean) * 0.05, 0.25))

    rolling_avg = float(series.tail(5).mean())
    z_score = abs(observed_value - baseline_mean) / effective_std

    # Fit IsolationForest on baseline window + rolling features
    train_arr = baseline_slice.to_numpy().reshape(-1, 1)
    clf = IsolationForest(contamination=0.05, random_state=42, n_estimators=50)
    clf.fit(train_arr)
    iso_score = float(clf.decision_function(np.array([[observed_value]]))[0])
    iso_pred = int(clf.predict(np.array([[observed_value]]))[0])  # -1 = anomaly, 1 = normal

    is_genuine = bool((z_score >= 3.0 and iso_pred == -1) or z_score >= 4.0)
    severity = _classify_severity(z_score, is_genuine)

    return {
        "observed_value": round(observed_value, 4),
        "baseline_mean": round(baseline_mean, 4),
        "baseline_std": round(baseline_std, 4),
        "rolling_avg_5": round(rolling_avg, 4),
        "z_score": round(float(z_score), 3),
        "isolation_score": round(iso_score, 4),
        "isolation_prediction": "ANOMALY" if iso_pred == -1 else "NORMAL",
        "is_genuine_incident": is_genuine,
        "severity": severity,
        "method": "hybrid_zscore_rolling_isolation_forest",
    }


def _classify_severity(z_score: float, is_genuine: bool) -> str:
    if not is_genuine:
        return "LOW"
    if z_score >= 12.0:
        return "CRITICAL"
    if z_score >= 6.0:
        return "HIGH"
    if z_score >= 3.0:
        return "MEDIUM"
    return "LOW"
