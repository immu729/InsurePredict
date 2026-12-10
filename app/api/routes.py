"""FastAPI endpoints for model inference, reports, and stored results."""
import csv
import sqlite3
from io import StringIO
from pathlib import Path
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, File, HTTPException, Query, Request, UploadFile
from fastapi.responses import Response, StreamingResponse
from starlette.concurrency import run_in_threadpool

from app.schemas.predictions import BatchResult, Customer, Prediction
from app.services.batch import InvalidCSV, MAX_CSV_BYTES, parse_csv
from app.services.model import ModelService
from app.services.predictions import make_predictions
from app.services.storage import EXPORT_COLUMNS
from src.components.schema import FEATURES

api = APIRouter()
Search = Annotated[str, Query(max_length=100)]
PredictedClass = Literal["0", "1"]
Source = Literal["individual", "batch", "demo"]


def model_or_503(request: Request):
    if request.app.state.model is None:
        raise HTTPException(503, detail="Model is unavailable. Train a model, then restart the application.")
    return request.app.state.model


Model = Annotated[ModelService, Depends(model_or_503)]


@api.get("/health", tags=["System"])
def health(request: Request, response: Response):
    model = request.app.state.model
    try:
        with request.app.state.store.connection() as db:
            db.execute("SELECT 1 FROM models LIMIT 1")
        database = "ready"
    except sqlite3.Error:
        database = "unavailable"
    ready = model is not None and database == "ready"
    response.status_code = 200 if ready else 503
    return {"status": "ready" if ready else "degraded", "model": model.info["version"] if model else None, "storage": database}


@api.post("/predict", tags=["Prediction"], response_model=Prediction)
def predict(customer: Customer, request: Request, model: Model, demo: bool = False):
    """Score a customer. Mark synthetic examples with the demo query parameter."""
    source = "demo" if demo else "individual"
    return make_predictions(model, request.app.state.store, [customer], source, explain=True)[0]


@api.post("/predict/batch", tags=["Prediction"], response_model=BatchResult)
async def predict_batch(request: Request, model: Model, file: Annotated[UploadFile, File(description="UTF-8 CSV, at most 2 MiB and 1,000 data rows.")]):
    try:
        if Path(file.filename or "").suffix.lower() != ".csv" or file.content_type not in {
            "text/csv", "text/plain", "application/csv", "application/vnd.ms-excel", "application/octet-stream",
        }:
            raise HTTPException(415, detail="Choose a CSV file.")
        data = await file.read(MAX_CSV_BYTES + 1)
        if len(data) > MAX_CSV_BYTES:
            raise HTTPException(413, detail="CSV files must be 2 MiB or smaller.")
        try:
            customers = parse_csv(data)
        except InvalidCSV as error:
            raise HTTPException(422, detail={"message": str(error), "issues": error.issues}) from error
        predictions = await run_in_threadpool(make_predictions, model, request.app.state.store, customers, "batch")
        return {"batch_id": predictions[0]["batch_id"], "count": len(predictions), "predictions": predictions}
    finally:
        await file.close()


@api.get("/predict/template.csv", tags=["Prediction"])
def template():
    buffer = StringIO()
    writer = csv.writer(buffer)
    writer.writerow(FEATURES)
    writer.writerow(["Female", 44, 1, 28, 0, "1-2 Year", "Yes", 34000, 26, 170])
    return Response(buffer.getvalue(), media_type="text/csv", headers={
        "Content-Disposition": 'attachment; filename="insurepredict-example.csv"'
    })


@api.get("/model/metrics", tags=["Model"])
def metrics(model: Model):
    return model.report


@api.get("/model/info", tags=["Model"])
def model_info(model: Model):
    return model.info


@api.get("/analytics", tags=["Records"])
def analytics(request: Request, days: Annotated[int, Query(ge=7, le=30)] = 7):
    return request.app.state.store.analytics(days)


@api.get("/predictions/history", tags=["Records"])
def history(
    request: Request,
    search: Search = "",
    predicted_class: PredictedClass | None = None,
    source: Source | None = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
):
    return request.app.state.store.history(search, predicted_class, source, limit, offset)


@api.get("/predictions/history/export", tags=["Records"])
def history_export(request: Request, search: Search = "", predicted_class: PredictedClass | None = None, source: Source | None = None):
    def generate():
        buffer = StringIO()
        writer = csv.writer(buffer)
        writer.writerow(EXPORT_COLUMNS)
        yield buffer.getvalue()
        for row in request.app.state.store.export(search, predicted_class, source):
            buffer.seek(0)
            buffer.truncate(0)
            writer.writerow(row)
            yield buffer.getvalue()

    return StreamingResponse(generate(), media_type="text/csv", headers={
        "Content-Disposition": 'attachment; filename="insurepredict-history.csv"'
    })
