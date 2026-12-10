"""Local transactional storage for prediction results and model metadata."""
import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path

EXPORT_COLUMNS = ("id", "predicted_class", "probability", "model_version", "threshold", "timestamp", "source", "batch_id", "row")


class Store:
    def __init__(self, path: Path):
        self.path = path
        path.parent.mkdir(parents=True, exist_ok=True)
        with self.connection() as db:
            db.execute("PRAGMA journal_mode=WAL")
            db.executescript("""
                CREATE TABLE IF NOT EXISTS models (
                    version TEXT PRIMARY KEY, metadata TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS batches (
                    id TEXT PRIMARY KEY, timestamp TEXT NOT NULL, model_version TEXT NOT NULL,
                    row_count INTEGER NOT NULL, FOREIGN KEY (model_version) REFERENCES models(version)
                );
                CREATE TABLE IF NOT EXISTS predictions (
                    id TEXT PRIMARY KEY, timestamp TEXT NOT NULL,
                    predicted_class INTEGER NOT NULL CHECK (predicted_class IN (0,1)),
                    probability REAL NOT NULL, threshold REAL NOT NULL,
                    model_version TEXT NOT NULL, source TEXT NOT NULL, batch_id TEXT, row INTEGER,
                    vehicle_age TEXT NOT NULL, previously_insured INTEGER NOT NULL,
                    FOREIGN KEY (model_version) REFERENCES models(version),
                    FOREIGN KEY (batch_id) REFERENCES batches(id)
                );
                CREATE INDEX IF NOT EXISTS predictions_time ON predictions(timestamp DESC, id DESC);
            """)

    @contextmanager
    def connection(self):
        db = sqlite3.connect(self.path, timeout=10)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys=ON")
        try:
            with db:
                yield db
        finally:
            db.close()

    def register(self, info: dict):
        with self.connection() as db:
            db.execute("INSERT OR IGNORE INTO models VALUES (?, ?)", (info["version"], json.dumps(info)))

    def save(self, records: list[dict], inputs: list[dict]):
        first = records[0]
        with self.connection() as db:
            if first["batch_id"]:
                db.execute("INSERT INTO batches VALUES (?, ?, ?, ?)",
                           (first["batch_id"], first["timestamp"], first["model_version"], len(records)))
            columns = ", ".join(EXPORT_COLUMNS)
            db.executemany(f"""
                INSERT INTO predictions ({columns}, vehicle_age, previously_insured)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, [
                tuple(row[key] for key in EXPORT_COLUMNS) + (given["Vehicle_Age"], given["Previously_Insured"])
                for row, given in zip(records, inputs)
            ])

    @staticmethod
    def filters(search, predicted_class, source):
        conditions, args = [], []
        if search:
            term = "%" + search.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"
            conditions.append("(id LIKE ? ESCAPE '\\' OR model_version LIKE ? ESCAPE '\\' OR batch_id LIKE ? ESCAPE '\\')")
            args.extend([term] * 3)
        if predicted_class is not None:
            conditions.append("predicted_class = ?")
            args.append(predicted_class)
        if source is not None:
            conditions.append("source = ?")
            args.append(source)
        return ("WHERE " + " AND ".join(conditions) if conditions else ""), args

    def history(self, search, predicted_class, source, limit, offset):
        sql, args = self.filters(search, predicted_class, source)
        columns = ", ".join(EXPORT_COLUMNS)
        with self.connection() as db:
            db.execute("BEGIN")
            count = db.execute(f"SELECT COUNT(*) FROM predictions {sql}", args).fetchone()[0]
            rows = db.execute(f"""
                SELECT {columns} FROM predictions {sql}
                ORDER BY timestamp DESC, id DESC LIMIT ? OFFSET ?
            """, [*args, limit, offset]).fetchall()
        return {"total": count, "items": [dict(row) for row in rows], "limit": limit, "offset": offset}

    def export(self, search, predicted_class, source):
        sql, args = self.filters(search, predicted_class, source)
        columns = ", ".join(EXPORT_COLUMNS)
        with self.connection() as db:
            yield from db.execute(f"SELECT {columns} FROM predictions {sql} ORDER BY timestamp DESC, id DESC", args)

    def analytics(self, days):
        current = datetime.now(timezone.utc).date()
        first = current - timedelta(days=days - 1)
        dates = [(first + timedelta(days=index)).isoformat() for index in range(days)]
        with self.connection() as db:
            db.execute("BEGIN")
            total, interested, demo = db.execute("""
                SELECT COUNT(*), COALESCE(SUM(predicted_class), 0), COALESCE(SUM(source = 'demo'), 0)
                FROM predictions
            """).fetchone()
            daily = {
                row["date"]: (row["total"], row["interested"])
                for row in db.execute("""
                    SELECT substr(timestamp, 1, 10) AS date, COUNT(*) AS total, SUM(predicted_class) AS interested
                    FROM predictions WHERE timestamp >= ? GROUP BY date
                """, (dates[0],))
            }
            vehicle = dict(db.execute("SELECT vehicle_age, COUNT(*) FROM predictions GROUP BY vehicle_age"))
        return {
            "total": total, "interested": interested, "not_interested": total - interested, "demo": demo,
            "interest_rate": interested / total if total else None,
            "vehicle_age": vehicle,
            "trend": [
                {"date": date, "total": daily.get(date, (0, 0))[0], "interested": daily.get(date, (0, 0))[1]}
                for date in dates
            ],
        }
