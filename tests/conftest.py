import os
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.main import create_app


@pytest.fixture
def customer():
    return {
        "Gender": "Female", "Age": 44, "Driving_License": 1, "Region_Code": 28,
        "Previously_Insured": 0, "Vehicle_Age": "1-2 Year", "Vehicle_Damage": "Yes",
        "Annual_Premium": 34000, "Policy_Sales_Channel": 26, "Vintage": 170,
    }


@pytest.fixture
def artifact_dir():
    return Path(os.getenv("INSURE_ARTIFACTS", "artifacts"))


@pytest.fixture
def client(tmp_path, artifact_dir):
    with TestClient(create_app(artifact_dir=artifact_dir, db_path=tmp_path / "app.sqlite")) as instance:
        assert instance.get("/health").status_code == 200, "Train or restore a model artifact before running the API suite."
        yield instance
