import numpy as np
import pandas as pd
import pytest
from sklearn.linear_model import LogisticRegression

from app.services.model import ModelService
from src.components.data import validate
from src.components.evaluation import threshold_for_f1
from src.components.model import pipeline
from src.components.schema import FEATURES


def test_validation_removes_invalid_and_duplicate_records(customer):
    rows = [customer | {"id": index, "Response": index % 2} for index in range(48)]
    rows.extend([rows[0], customer | {"id": 100, "Response": 7}, customer | {"id": 101, "Age": "", "Response": 1}])
    rows.extend([customer | {"id": 102, "Response": 0}, customer | {"id": 102, "Response": 1}])
    x, y, eda = validate(pd.DataFrame(rows))
    assert len(x) == len(y) == 49
    assert eda["invalid_rows"] == eda["duplicate_rows"] == eda["missing"]["Age"] == 1
    assert eda["conflicting_id_rows"] == 2
    assert list(x.columns) == list(FEATURES)


def test_missing_column_fails(customer):
    with pytest.raises(ValueError, match="Response"):
        validate(pd.DataFrame([customer]))


def test_pipeline_handles_missing_and_unseen_values(customer):
    values = pd.DataFrame([customer, customer | {"Age": np.nan}, customer | {"Age": 28, "Gender": "Male"}])
    estimator = pipeline(LogisticRegression()).fit(values, [1, 0, 0])
    new_rows = pd.DataFrame([customer | {"Region_Code": 52, "Vehicle_Age": "< 1 Year", "Age": np.nan}])
    score = estimator.predict_proba(new_rows)
    assert score.shape == (1, 2)
    np.testing.assert_allclose(score.sum(axis=1), 1)


def test_threshold_uses_f1():
    assert threshold_for_f1([0, 0, 1, 1], [.11, .27, .29, .92]) == .29


def test_loaded_model_and_local_effects(customer, artifact_dir):
    first = ModelService(artifact_dir)
    second = ModelService(artifact_dir)
    score = first.scores([customer])[0]
    assert second.scores([customer])[0] == score
    factors = first.explain(customer, score)
    assert len(factors) == 5
    assert first.report["metrics"]["pr_auc"] > 0
    for factor in factors:
        replacement = customer | {factor["feature"]: factor["reference"]}
        assert factor["probability_delta"] == pytest.approx(score - first.scores([replacement])[0])


def test_split_keeps_identical_profiles_together(customer):
    from src.pipeline.training import _split

    profiles = pd.DataFrame([customer | {"Age": age} for age in range(20, 50) for _ in range(2)])
    targets = pd.Series([0, 1] * 30)
    groups = pd.util.hash_pandas_object(profiles, index=False)
    fit, held = _split(profiles, targets, groups, 5, 42)
    assert set(groups.iloc[fit]).isdisjoint(groups.iloc[held])
    assert targets.iloc[fit].mean() == targets.iloc[held].mean() == 0.5
