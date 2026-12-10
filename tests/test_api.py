import csv
from io import StringIO

from fastapi.testclient import TestClient

from app.main import create_app
from app.services.batch import MAX_CSV_BYTES


def test_predict_analyze_and_export(client, customer):
    response = client.post("/predict", json=customer)
    assert response.status_code == 200, response.text
    prediction = response.json()
    expected_class = int(prediction["probability"] >= prediction["threshold"])
    assert prediction["predicted_class"] == expected_class
    assert len(prediction["explanation"]) == 5
    assert client.get("/model/info").json()["version"] == prediction["model_version"]
    assert client.get("/model/metrics").json()["metrics"]["confusion_matrix"]
    analytics = client.get("/analytics?days=30").json()
    assert analytics["total"] == 1
    assert analytics["interested"] == expected_class
    assert len(analytics["trend"]) == 30
    assert sum(record["total"] for record in analytics["trend"]) == 1
    assert client.get("/predictions/history", params={"search": prediction["id"][:8]}).json()["total"] == 1
    assert client.get("/predictions/history", params={"search": "%"}).json()["total"] == 0
    assert client.get("/predictions/history", params={"predicted_class": str(1 - expected_class)}).json()["total"] == 0
    exported = client.get("/predictions/history/export")
    assert exported.headers["content-type"].startswith("text/csv")
    assert list(csv.DictReader(StringIO(exported.text)))[0]["id"] == prediction["id"]


def test_demo_source_and_filter(client, customer):
    result = client.post("/predict?demo=true", json=customer).json()
    assert result["source"] == "demo"
    assert client.get("/analytics").json()["demo"] == 1
    assert client.get("/predictions/history?source=demo").json()["total"] == 1


def test_invalid_payload_does_not_write(client, customer):
    for invalid in [{"Age": 2}, {"Region_Code": 53}, {"Driving_License": True}, {"Annual_Premium": "nan"}, {"extra": "unknown"}]:
        response = client.post("/predict", json=customer | invalid)
        assert response.status_code == 422
    assert client.post("/predict", content=b"").status_code == 422
    assert client.get("/predictions/history").json()["total"] == 0


def test_batch_matches_individual(client, customer):
    example = client.get("/predict/template.csv").text
    header, row = example.splitlines()
    data = f"{header}\n{row}\n{row}\n"
    response = client.post("/predict/batch", files={"file": ("customers.csv", data, "text/csv")})
    assert response.status_code == 200, response.text
    batch = response.json()
    assert batch["count"] == 2
    assert [item["row"] for item in batch["predictions"]] == [2, 3]
    assert all(item["batch_id"] == batch["batch_id"] for item in batch["predictions"])
    individual = client.post("/predict", json=customer).json()
    assert batch["predictions"][0]["probability"] == individual["probability"]
    assert client.get("/predictions/history", params={"search": batch["batch_id"]}).json()["total"] == 2


def test_invalid_or_oversized_csv_is_atomic(client):
    example = client.get("/predict/template.csv").text
    header, row = example.splitlines()
    invalid = client.post("/predict/batch", files={"file": ("customers.csv", f"{header}\n{row}\n{row.replace('44', '200')}\n", "text/csv")})
    assert invalid.status_code == 422
    assert invalid.json()["detail"]["issues"][0]["row"] == 3
    malformed = client.post("/predict/batch", files={"file": ("customers.csv", f"{header}\n\"open", "text/csv")})
    assert malformed.status_code == 422
    missing_columns = client.post("/predict/batch", files={"file": ("customers.csv", "Age,Gender\n44,Female", "text/csv")})
    assert missing_columns.status_code == 422
    too_many = client.post("/predict/batch", files={"file": ("customers.csv", f"{header}\n" + (row + "\n") * 1001, "text/csv")})
    assert too_many.status_code == 422
    wrong_type = client.post("/predict/batch", files={"file": ("customers.pdf", example, "application/pdf")})
    assert wrong_type.status_code == 415
    oversized = client.post("/predict/batch", files={"file": ("customers.csv", b"x" * (MAX_CSV_BYTES + 1), "text/csv")})
    assert oversized.status_code == 413
    assert client.get("/predictions/history").json()["total"] == 0


def test_dashboard_and_api_docs(client):
    for route in ("/", "/individual", "/batch", "/model", "/history", "/about"):
        assert "<title>" in client.get(route).text
    schema = client.get("/openapi.json").json()
    assert "/predict/batch" in schema["paths"]
    assert client.get("/static/dashboard.js").status_code == 200


def test_missing_artifact_returns_degraded_status(tmp_path, customer):
    with TestClient(create_app(artifact_dir=tmp_path / "missing", db_path=tmp_path / "test.db")) as client:
        assert client.get("/health").status_code == 503
        assert client.post("/predict", json=customer).status_code == 503
        assert client.get("/analytics").json()["total"] == 0
        assert client.get("/").status_code == 200
