"""Load the active trusted artifact and serve explanations from its score function."""
import re
from pathlib import Path

import joblib
import pandas as pd
import sklearn

from src.components.schema import FEATURES, LABELS


class ModelService:
    def __init__(self, root: Path):
        version = (root / "current").read_text().strip()
        if not re.fullmatch(r"\d{8}-\d{6}-[a-f0-9]{6}", version):
            raise ValueError("Invalid model version in artifact pointer.")
        bundle = joblib.load(root / version / "pipeline.joblib")
        self.model = bundle["model"]
        self.reference = bundle["reference"]
        self.report = bundle["report"]
        self.info = self.report["info"]
        if self.info["version"] != version or self.info["features"] != list(FEATURES):
            raise ValueError("Artifact metadata does not match the serving schema.")
        if self.info["sklearn_version"] != sklearn.__version__:
            raise ValueError("Artifact scikit-learn version does not match serving.")

    def scores(self, rows: list[dict]):
        return self.model.predict_proba(pd.DataFrame.from_records(rows, columns=FEATURES))[:, 1]

    def explain(self, values: dict, score: float) -> list[dict]:
        replacements = [values | {name: self.reference[name]} for name in FEATURES]
        factors = [
            {
                "feature": name,
                "label": LABELS[name],
                "value": values[name],
                "reference": self.reference[name],
                "probability_delta": score - float(changed),
            }
            for name, changed in zip(FEATURES, self.scores(replacements))
        ]
        return sorted(factors, key=lambda row: abs(row["probability_delta"]), reverse=True)[:5]
