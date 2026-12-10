"""Score customer records and commit results as one transaction."""
import logging
from datetime import datetime, timezone
from uuid import uuid4

from app.schemas.predictions import Customer
from app.services.model import ModelService
from app.services.storage import Store

logger = logging.getLogger(__name__)


def make_predictions(model: ModelService, store: Store, customers: list[Customer], source: str, *, explain: bool = False) -> list[dict]:
    values = [customer.model_dump() for customer in customers]
    timestamp = datetime.now(timezone.utc).isoformat()
    batch_id = str(uuid4()) if source == "batch" else None
    threshold = model.info["threshold"]
    records = []
    for index, score in enumerate(model.scores(values)):
        probability = float(score)
        records.append({
            "id": str(uuid4()),
            "predicted_class": int(probability >= threshold),
            "probability": probability,
            "threshold": threshold,
            "model_version": model.info["version"],
            "timestamp": timestamp,
            "source": source,
            "batch_id": batch_id,
            "row": index + 2 if batch_id else None,
            "explanation": model.explain(values[index], probability) if explain else None,
        })
    store.save(records, values)
    logger.info("predictions_saved count=%d source=%s model_version=%s", len(records), source, model.info["version"])
    return records
