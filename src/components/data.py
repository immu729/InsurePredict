"""Dataset ingestion, validation, and aggregate EDA."""
import os
from pathlib import Path

import numpy as np
import pandas as pd

from src.components.schema import BINARY, BOUNDS, CATEGORICAL, CODED, FEATURES, TARGET


def read_data(csv_path: Path | None, mongo_collection: str | None) -> pd.DataFrame:
    if csv_path is not None:
        return pd.read_csv(csv_path, dtype="string", keep_default_na=False)
    uri = os.environ.get("MONGO_URI")
    database = os.environ.get("MONGO_DATABASE")
    if not uri or not database:
        raise ValueError("Mongo ingestion requires MONGO_URI and MONGO_DATABASE.")
    try:
        from pymongo import MongoClient
    except ImportError as exc:
        raise ValueError("Install pymongo==4.13.0 to use Mongo ingestion.") from exc
    columns = {key: 1 for key in (*FEATURES, TARGET, "id")}
    with MongoClient(uri, serverSelectionTimeoutMS=5000) as client:
        return pd.DataFrame(client[database][mongo_collection].find({}, columns))


def normalize_row_frame(frame: pd.DataFrame) -> tuple[pd.DataFrame, pd.Series]:
    """Convert raw values while keeping missing cells distinct from invalid cells."""
    result = frame.loc[:, list(FEATURES)].copy()
    invalid = pd.Series(False, index=frame.index)
    for name in FEATURES:
        raw = result[name].astype("string").str.strip().replace("", pd.NA)
        if name in CATEGORICAL:
            invalid |= raw.notna() & ~raw.isin(CATEGORICAL[name])
            result[name] = raw.astype(object).where(raw.notna(), np.nan)
        else:
            value = pd.to_numeric(raw, errors="coerce").astype(float)
            low, high = BOUNDS.get(name, CODED.get(name, (0, 1)))
            acceptable = value.between(low, high)
            if name != "Annual_Premium":
                acceptable &= value.mod(1).eq(0)
            invalid |= raw.notna() & ~acceptable
            result[name] = value
    return result, invalid


def validate(frame: pd.DataFrame) -> tuple[pd.DataFrame, pd.Series, dict]:
    missing = set((*FEATURES, TARGET)) - set(frame.columns)
    if missing:
        raise ValueError(f"Missing training columns: {', '.join(sorted(missing))}")
    raw_target = pd.to_numeric(frame[TARGET], errors="coerce")
    features, invalid = normalize_row_frame(frame)
    valid = ~invalid & raw_target.isin([0, 1]) & features.notna().any(axis=1)
    x, y = features.loc[valid], raw_target.loc[valid].astype(int)
    if "id" in frame:
        identifiers = frame.loc[valid, "id"].astype("string").str.strip().replace("", pd.NA)
        profiles = pd.util.hash_pandas_object(x.assign(Response=y), index=False)
        conflicts = profiles.loc[identifiers.notna()].groupby(identifiers).nunique()
        conflicting_ids = conflicts[conflicts > 1].index
        accepted = ~identifiers.isin(conflicting_ids)
        duplicate = identifiers.notna() & identifiers.duplicated()
    else:
        accepted = pd.Series(True, index=x.index)
        duplicate = x.assign(Response=y).duplicated()
    dropped_ids = int((~accepted).sum())
    duplicates = int((accepted & duplicate).sum())
    x, y = x.loc[accepted & ~duplicate], y.loc[accepted & ~duplicate]
    if y.nunique() != 2 or min(y.value_counts()) < 20:
        raise ValueError("Training requires at least 20 valid records per class.")
    empty = x.columns[x.isna().all()]
    if len(empty):
        raise ValueError(f"Training columns are entirely missing: {', '.join(empty)}")
    eda = {
        "source_rows": len(frame),
        "valid_rows": len(x),
        "invalid_rows": int((~valid).sum()),
        "duplicate_rows": duplicates,
        "conflicting_id_rows": dropped_ids,
        "target_counts": {str(key): int(value) for key, value in y.value_counts().items()},
        "positive_rate": float(y.mean()),
        "missing": {key: int(value) for key, value in x.isna().sum().items()},
        "numeric_summary": x[list(BOUNDS)].describe().round(3).to_dict(),
        "category_counts": {
            name: {str(key): int(value) for key, value in x[name].value_counts().items()}
            for name in (*CATEGORICAL, *CODED, *BINARY)
        },
    }
    return x.reset_index(drop=True), y.reset_index(drop=True), eda
