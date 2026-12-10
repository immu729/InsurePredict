"""Evaluation of final probabilities on the frozen test split."""
import numpy as np
from sklearn.calibration import calibration_curve
from sklearn.metrics import (
    accuracy_score, average_precision_score, brier_score_loss, confusion_matrix,
    f1_score, log_loss, precision_recall_curve, precision_score, recall_score,
    roc_auc_score, roc_curve,
)


def threshold_for_f1(labels, scores):
    precision, recall, thresholds = precision_recall_curve(labels, scores)
    f1 = 2 * precision[:-1] * recall[:-1] / np.maximum(precision[:-1] + recall[:-1], 1e-12)
    return float(thresholds[np.argmax(f1)])


def points(x, y, limit=320):
    positions = np.unique(np.linspace(0, len(x) - 1, min(limit, len(x))).astype(int))
    return [[round(float(x[i]), 6), round(float(y[i]), 6)] for i in positions]


def evaluate(y, probabilities, uncalibrated, threshold):
    prediction = probabilities >= threshold
    fpr, tpr, _ = roc_curve(y, probabilities)
    precision, recall, _ = precision_recall_curve(y, probabilities)
    fraction, mean = calibration_curve(y, probabilities, n_bins=10, strategy="quantile")
    return {
        "accuracy": accuracy_score(y, prediction),
        "precision": precision_score(y, prediction, zero_division=0),
        "recall": recall_score(y, prediction, zero_division=0),
        "f1": f1_score(y, prediction, zero_division=0),
        "roc_auc": roc_auc_score(y, probabilities),
        "pr_auc": average_precision_score(y, probabilities),
        "prevalence": float(y.mean()),
        "confusion_matrix": confusion_matrix(y, prediction, labels=[0, 1]).tolist(),
        "roc_curve": points(fpr, tpr),
        "precision_recall_curve": points(recall[::-1], precision[::-1]),
        "calibration": {
            "brier": brier_score_loss(y, probabilities),
            "uncalibrated_brier": brier_score_loss(y, uncalibrated),
            "log_loss": log_loss(y, probabilities),
            "uncalibrated_log_loss": log_loss(y, uncalibrated),
            "curve": points(mean, fraction),
        },
    }

def permutation_effects(model, frame, labels, seed, repeats=4):
    """Measure average-precision loss after independently shuffling each raw input."""
    baseline = average_precision_score(labels, model.predict_proba(frame)[:, 1])
    rng = np.random.default_rng(seed)
    effects = {}
    for feature in frame.columns:
        shuffled = frame.copy()
        values = frame[feature].to_numpy()
        losses = []
        for _ in range(repeats):
            shuffled[feature] = rng.permutation(values)
            score = average_precision_score(labels, model.predict_proba(shuffled)[:, 1])
            losses.append(baseline - score)
        effects[feature] = (float(np.mean(losses)), float(np.std(losses)))
    return effects
