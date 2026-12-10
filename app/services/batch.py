"""Bounded, strict CSV validation with actionable source row messages."""
import csv
from io import StringIO

from pydantic import ValidationError

from app.schemas.predictions import Customer
from src.components.schema import FEATURES

MAX_CSV_BYTES = 2 * 1024 * 1024
MAX_ROWS = 1000


class InvalidCSV(ValueError):
    def __init__(self, message: str, issues: list[dict] | None = None):
        self.issues = issues or []
        super().__init__(message)


def parse_csv(payload: bytes) -> list[Customer]:
    try:
        reader = csv.reader(StringIO(payload.decode("utf-8-sig"), newline=""), strict=True)
        original = next(reader, [])
        headers = [name.strip() for name in original]
        missing = set(FEATURES) - set(headers)
        unexpected = set(headers) - set(FEATURES)
        if missing or unexpected or len(headers) != len(FEATURES):
            issues = []
            if missing:
                issues.append({"message": "Missing columns: " + ", ".join(sorted(missing))})
            if unexpected:
                issues.append({"message": "Unexpected columns: " + ", ".join(sorted(unexpected))})
            if len(set(headers)) < len(headers):
                issues.append({"message": "CSV contains duplicate column names."})
            raise InvalidCSV("CSV columns must match the prediction template.", issues)
        records, issues = [], []
        for row_number, cells in enumerate(reader, start=2):
            if row_number > MAX_ROWS + 1:
                raise InvalidCSV(f"CSV files may contain at most {MAX_ROWS:,} data rows.")
            if len(cells) != len(headers):
                issues.append({"row": row_number, "message": f"Expected {len(headers)} fields, received {len(cells)}."})
            else:
                try:
                    records.append(Customer.model_validate({name: cell.strip() for name, cell in zip(headers, cells)}))
                except ValidationError as error:
                    for issue in error.errors(include_url=False):
                        issues.append({"row": row_number, "field": issue["loc"][0], "message": issue["msg"]})
            if len(issues) >= 20:
                break
    except (UnicodeDecodeError, csv.Error) as error:
        raise InvalidCSV("Upload a well-formed UTF-8 CSV file.") from error
    if issues:
        raise InvalidCSV("Correct the invalid CSV rows and upload again.", issues[:20])
    if not records:
        raise InvalidCSV("The CSV must contain at least one customer row.")
    return records
