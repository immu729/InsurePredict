"""FastAPI application, static dashboard and lifecycle configuration."""
import logging
import os
import sqlite3
from pickle import UnpicklingError
from contextlib import asynccontextmanager
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from app.api.routes import api
from app.services.batch import MAX_CSV_BYTES
from app.services.model import ModelService
from app.services.storage import Store

ROOT = Path(__file__).resolve().parent.parent
logger = logging.getLogger("uvicorn.error")
PAGES = ("/", "/individual", "/batch", "/model", "/history", "/about")


class RequestLimit:
    """Bound prediction request bodies before handing them to the multipart/JSON parser."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or scope["method"] != "POST" or scope["path"] not in {"/predict", "/predict/batch"}:
            await self.app(scope, receive, send)
            return
        limit = MAX_CSV_BYTES + 65_536 if scope["path"] == "/predict/batch" else 16_384
        chunks = bytearray()
        while True:
            message = await receive()
            if message["type"] == "http.disconnect":
                return
            if len(chunks) + len(message.get("body", b"")) > limit:
                await JSONResponse({"detail": "Request exceeds the upload size limit."}, 413)(scope, receive, send)
                return
            chunks.extend(message.get("body", b""))
            if not message.get("more_body"):
                break

        consumed = False

        async def buffered_receive():
            nonlocal consumed
            if consumed:
                return await receive()
            body = bytes(chunks)
            consumed = True
            chunks.clear()
            return {"type": "http.request", "body": body, "more_body": False}

        await self.app(scope, buffered_receive, send)


def create_app(artifact_dir: Path | None = None, db_path: Path | None = None) -> FastAPI:
    load_dotenv(ROOT / ".env")
    artifact_dir = artifact_dir or Path(os.getenv("INSURE_ARTIFACTS", ROOT / "artifacts"))
    db_path = db_path or Path(os.getenv("INSURE_DB", ROOT / "var/predictions.sqlite3"))

    @asynccontextmanager
    async def lifespan(app):
        app.state.store = Store(db_path)
        app.state.model = None
        try:
            model = ModelService(artifact_dir)
        except (OSError, ValueError, ImportError, EOFError, KeyError, UnpicklingError) as error:
            logger.error("model_unavailable error_type=%s", type(error).__name__)
        else:
            app.state.store.register(model.info)
            app.state.model = model
            logger.info("model_loaded version=%s", model.info["version"])
        yield

    application = FastAPI(
        title="InsurePredict API",
        description="Estimate historical vehicle insurance cross-sell response using a calibrated classifier.",
        version="1.0.0", lifespan=lifespan,
    )
    application.add_middleware(RequestLimit)
    application.include_router(api)
    application.mount("/static", StaticFiles(directory=ROOT / "app/static"), name="static")

    @application.exception_handler(RequestValidationError)
    async def invalid_request(request: Request, exc: RequestValidationError):
        errors = [{"loc": item["loc"], "msg": item["msg"], "type": item["type"]} for item in exc.errors()]
        return JSONResponse({"detail": errors}, status_code=422)

    @application.exception_handler(sqlite3.Error)
    async def storage_error(request: Request, exc: sqlite3.Error):
        logger.error("storage_error type=%s", type(exc).__name__)
        return JSONResponse({"detail": "Prediction storage is temporarily unavailable."}, status_code=503)

    archive = os.getenv("INSURE_PROJECT_ARCHIVE")
    if archive:
        @application.get("/project/download", include_in_schema=False)
        def project_download():
            path = Path(archive)
            if not path.is_file():
                raise HTTPException(404, detail="Project archive unavailable.")
            return FileResponse(path, media_type="application/zip", filename="InsurePredict.zip")

    def page():
        return FileResponse(ROOT / "app/templates/dashboard.html", media_type="text/html", headers={
            "Content-Security-Policy": "default-src 'self'; style-src 'self' 'unsafe-inline'",
            "X-Content-Type-Options": "nosniff",
            "Referrer-Policy": "same-origin",
        })

    for route in PAGES:
        application.add_api_route(route, page, methods=["GET"], include_in_schema=False)
    return application


app = create_app()
