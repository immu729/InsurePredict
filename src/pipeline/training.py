"""Fit, select, calibrate, and publish a versioned cross-sell model."""
import hashlib
import json
import logging
import os
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

import joblib
import pandas as pd
import sklearn
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GridSearchCV, StratifiedGroupKFold
from threadpoolctl import threadpool_limits

from src.components.data import read_data, validate
from src.components.evaluation import evaluate, permutation_effects, threshold_for_f1
from src.components.model import CalibratedPipeline, pipeline, raw_score
from src.components.schema import FEATURES, LABELS, NUMERIC

logger = logging.getLogger(__name__)


def _split(x, y, groups, folds, seed):
    splitter = StratifiedGroupKFold(folds, shuffle=True, random_state=seed)
    return next(splitter.split(x, y, groups))


def train(csv_path: Path | None, mongo_collection: str | None, config: dict, artifact_dir: Path):
    now = datetime.now(timezone.utc)
    version = now.strftime("%Y%m%d-%H%M%S") + "-" + uuid4().hex[:6]
    source_hash = None
    if csv_path:
        with csv_path.open("rb") as source:
            source_hash = hashlib.file_digest(source, "sha256").hexdigest()
    x, y, eda = validate(read_data(csv_path, mongo_collection))
    logger.info("dataset_validated rows=%d positives=%d", len(x), y.sum())
    groups = pd.util.hash_pandas_object(x, index=False)
    seed = config["seed"]
    rest, test = _split(x, y, groups, config["holdout_folds"], seed)
    fit, cal = _split(x.iloc[rest], y.iloc[rest], groups.iloc[rest], config["calibration_folds"], seed + 1)
    fit, cal = rest[fit], rest[cal]
    splitter = StratifiedGroupKFold(config["cv_folds"], shuffle=True, random_state=seed + 2)
    candidates = [
        ("Logistic Regression", LogisticRegression(max_iter=450, class_weight="balanced", random_state=seed),
         {"model__C": [0.2, 1.0, 5.0]}),
        ("Random Forest", RandomForestClassifier(n_estimators=config["forest_trees"],
         class_weight="balanced_subsample", random_state=seed, n_jobs=1),
         {"model__max_depth": [12, 22], "model__min_samples_leaf": [12, 35]}),
    ]
    comparison = []
    selection = None
    winner = None
    best_score = -1.0
    for name, classifier, grid in candidates:
        logger.info("training_candidate name=%s", name)
        search = GridSearchCV(
            pipeline(classifier), grid, cv=splitter,
            scoring={"pr_auc": "average_precision", "roc_auc": "roc_auc"},
            refit="pr_auc", n_jobs=config["jobs"], error_score="raise",
        )
        with joblib.parallel_config(backend="loky", inner_max_num_threads=1), threadpool_limits(1):
            search.fit(x.iloc[fit], y.iloc[fit], groups=groups.iloc[fit])
        index = search.best_index_
        result = {
            "model": name,
            "pr_auc": float(search.best_score_),
            "pr_auc_std": float(search.cv_results_["std_test_pr_auc"][index]),
            "roc_auc": float(search.cv_results_["mean_test_roc_auc"][index]),
            "parameters": {key.removeprefix("model__"): value for key, value in search.best_params_.items()},
        }
        comparison.append(result)
        logger.info("candidate_scored name=%s cv_average_precision=%.6f", name, search.best_score_)
        if search.best_score_ > best_score:
            best_score = search.best_score_
            selection = search.best_estimator_
            winner = name

    calibration_x, calibration_y = x.iloc[cal], y.iloc[cal]
    calibrator = LogisticRegression(C=1e4, random_state=seed).fit(raw_score(selection, calibration_x), calibration_y)
    model = CalibratedPipeline(selection, calibrator)
    threshold = threshold_for_f1(calibration_y, model.predict_proba(calibration_x)[:, 1])
    test_x, test_y = x.iloc[test], y.iloc[test]
    metrics = evaluate(test_y, model.predict_proba(test_x)[:, 1], selection.predict_proba(test_x)[:, 1], threshold)
    importance_x = calibration_x.sample(n=min(5000, len(calibration_x)), random_state=seed)
    effects = permutation_effects(model, importance_x, y.loc[importance_x.index], seed)
    global_importance = sorted([
        {"feature": feature, "label": LABELS[feature], "importance": value, "std": std}
        for feature, (value, std) in effects.items()
    ], key=lambda row: row["importance"], reverse=True)
    reference = {
        name: float(x.iloc[fit][name].median()) if name in NUMERIC else x.iloc[fit][name].mode().iloc[0]
        for name in FEATURES
    }
    reference = {name: value.item() if hasattr(value, "item") else value for name, value in reference.items()}
    metadata = {
        "version": version,
        "model": winner,
        "trained_at": now.isoformat(),
        "threshold": threshold,
        "dataset_rows": len(x),
        "train_rows": len(fit),
        "calibration_rows": len(cal),
        "test_rows": len(test),
        "source_type": "CSV" if csv_path else "MongoDB",
        "source_sha256": source_hash,
        "seed": seed,
        "sklearn_version": sklearn.__version__,
        "features": list(FEATURES),
        "target": "Response",
        "config": config,
    }
    report = {"info": metadata, "metrics": metrics, "comparison": comparison, "feature_importance": global_importance}
    destination = artifact_dir / version
    destination.mkdir(parents=True)
    joblib.dump({"model": model, "reference": reference, "report": report}, destination / "pipeline.joblib", compress=3)
    for filename, content in [("evaluation.json", report), ("eda.json", eda)]:
        (destination / filename).write_text(json.dumps(content, indent=2, allow_nan=False) + "\n")
    pointer = artifact_dir / f".{version}.tmp"
    pointer.write_text(version + "\n")
    os.replace(pointer, artifact_dir / "current")
    logger.info("artifact_published version=%s test_pr_auc=%.6f", version, metrics["pr_auc"])
    return report
