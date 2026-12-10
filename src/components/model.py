"""Shared train and serving transformations."""
import numpy as np
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from src.components.schema import BINARY, CATEGORICAL, CODED, NUMERIC


def pipeline(classifier) -> Pipeline:
    transform = ColumnTransformer([
        ("numeric", Pipeline([
            ("impute", SimpleImputer(strategy="median")),
            ("scale", StandardScaler()),
        ]), list(NUMERIC)),
        ("binary", SimpleImputer(strategy="most_frequent"), list(BINARY)),
        ("category", Pipeline([
            ("impute", SimpleImputer(strategy="most_frequent")),
            ("encode", OneHotEncoder(handle_unknown="ignore")),
        ]), [*CATEGORICAL, *CODED]),
    ], sparse_threshold=1.0)
    return Pipeline([("preprocess", transform), ("model", classifier)])


def raw_score(estimator, frame):
    """Log odds of the base model score, clipped for finite calibration."""
    score = np.clip(estimator.predict_proba(frame)[:, 1], 1e-6, 1 - 1e-6)
    return np.log(score / (1 - score)).reshape(-1, 1)


class CalibratedPipeline:
    """Serializable fitted preprocessing and classifier with held-out sigmoid calibration."""

    def __init__(self, estimator, calibrator):
        self.estimator = estimator
        self.calibrator = calibrator

    def predict_proba(self, frame):
        return self.calibrator.predict_proba(raw_score(self.estimator, frame))
