"""The CropXphere server: checks photos, and also delivers the web app's pages.

    uvicorn --factory api.main:create_app
"""
import hashlib
import logging
import time
from contextlib import asynccontextmanager

from fastapi import FastAPI, File, Form, Request, UploadFile
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from . import cutout, heatmap, knowledge, leaf
from .db import Database
from .model import Model, load_model
from .photo import MAX_BYTES, PhotoError, read_photo
from .schemas import Candidate, ClassesResponse, ErrorResponse, HealthResponse, PredictResponse
from .settings import Settings, from_env

log = logging.getLogger("uvicorn.error")

MAX_REQUEST = MAX_BYTES + 64 * 1024  # the photo plus the rest of the form


def error(status: int, code: str, message: str) -> JSONResponse:
    return JSONResponse({"error": {"code": code, "message": message}}, status)


def create_app(settings: Settings | None = None, model: Model | None = None) -> FastAPI:
    settings = settings or from_env()
    model = model or load_model(settings.model_dir)
    kb = knowledge.load(settings.knowledge_base)
    if found := knowledge.problems(kb):
        # Better no server than one with a wrong dose.
        raise RuntimeError("The advice file has problems:\n" + "\n".join(found))
    for crop_id, ids in getattr(model, "class_ids", {}).items():
        if set(ids) != set(kb.class_ids(crop_id)):
            raise RuntimeError(f"The {crop_id} model knows {sorted(ids)}, but the advice file has {kb.class_ids(crop_id)}")
    offered = {c.id for c in kb.crops if model.crops is None or c.id in model.crops}

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        app.state.db = Database(settings.database_url)
        cutout.load()  # now, so that the first farmer doesn't wait for it
        yield
        app.state.db.close()

    app = FastAPI(title="CropXphere", version="1", lifespan=lifespan)

    @app.middleware("http")
    async def limit_size(request: Request, call_next):
        """Turns away an oversized upload before reading it."""
        if request.method == "POST":
            length = request.headers.get("content-length", "")
            if not length.isdigit() or int(length) > MAX_REQUEST:
                return error(413, "file_too_large", "The photo is over 8 MB, or its size was not given")
        return await call_next(request)

    if settings.allowed_origins:
        app.add_middleware(CORSMiddleware, allow_origins=settings.allowed_origins, allow_methods=["GET", "POST"])

    @app.exception_handler(PhotoError)
    async def photo_error(_: Request, e: PhotoError):
        return error(e.status, e.code, e.message)

    @app.exception_handler(RequestValidationError)
    async def form_error(_: Request, e: RequestValidationError):
        fields = {str(x["loc"][-1]) for x in e.errors()}
        if "image" in fields:
            return error(400, "invalid_image", "Send the photo as a file in the form field 'image'")
        if "crop" not in fields:
            return error(422, "invalid_point", "leaf_x and leaf_y go together, and each is from 0 to 1")
        return error(422, "unknown_crop", "Send the crop id in the form field 'crop'")

    @app.exception_handler(Exception)
    async def any_other_error(_: Request, e: Exception):
        return error(500, "server_error", "Unexpected error. The server log has the details")

    @app.get("/health")
    def health() -> HealthResponse:
        return HealthResponse(model_version=model.version, sample=model.sample)

    @app.get("/classes")
    def classes() -> ClassesResponse:
        return ClassesResponse(sample=model.sample, crops=[c for c in kb.crops_with_classes() if c.id in offered])

    @app.post("/predict", responses={s: {"model": ErrorResponse} for s in (400, 413, 415, 422, 500)})
    def predict(
        image: UploadFile = File(description="JPG or PNG, at most 8 MB"),
        crop: str = Form(description="A crop id from /classes"),
        sample_answer: str | None = Form(None, description="Stand-in model only: the class id to answer, or 'uncertain'"),
        leaf_x: float | None = Form(None, ge=0, lt=1, description="Where the farmer tapped the leaf, from the left"),
        leaf_y: float | None = Form(None, ge=0, lt=1, description="Where the farmer tapped the leaf, from the top"),
    ) -> PredictResponse:
        started = time.perf_counter()
        chosen = kb.crop(crop)
        if chosen is None or crop not in offered:
            raise PhotoError(422, "unknown_crop", f"Unknown crop: {crop[:40]!r}")
        if (leaf_x is None) != (leaf_y is None):
            raise PhotoError(422, "invalid_point", "leaf_x and leaf_y go together, and each is from 0 to 1")
        tap = None if leaf_x is None else (leaf_x, leaf_y)
        data = image.file.read()
        photo = read_photo(data)

        answer = check_photo(photo, chosen, sample_answer, tap)

        try:
            app.state.db.add(
                image_hash=hashlib.sha256(data).hexdigest(),
                crop=chosen.id,
                status=answer.status,
                disease=answer.disease.id if answer.disease else None,
                confidence=answer.confidence,
                severity_level=answer.severity.level if answer.severity else None,
                severity_pct=answer.severity.lesion_area_pct if answer.severity else None,
                model_version=model.version,
                sample=model.sample,
                duration_ms=round(1000 * (time.perf_counter() - started)),
            )
        except Exception:
            log.exception("The check could not be written to the log")  # the farmer still gets the answer
        return answer

    def check_photo(photo, chosen, sample_answer, tap) -> PredictResponse:
        base = {"sample": model.sample, "model_version": model.version, "crop": chosen}
        check = leaf.inspect(photo, tap)
        if not check.is_leaf:
            return PredictResponse(status="not_a_leaf", **base)

        found = model.predict(photo, kb.class_ids(chosen.id), check, sample_answer if model.sample else None)
        ranked = sorted(found.scores.items(), key=lambda x: -x[1])[:3]
        top_id, confidence = ranked[0]
        if confidence < (found.threshold or model.threshold):
            return PredictResponse(status="uncertain", confidence=round(confidence, 4), **base)  # no guess is sent

        disease = kb.disease(top_id)
        answer = PredictResponse(
            status="ok", disease=disease, confidence=round(confidence, 4),
            top3=[Candidate(id=i, name=kb.disease(i).name, confidence=round(c, 4)) for i, c in ranked],
            **base,
        )
        if not disease.is_healthy:
            answer.severity = leaf.severity(check)
            answer.leaf_image = heatmap.leaf_layer(check.leaf, check.damage)
            answer.gradcam_image = None if found.heat is None else heatmap.to_png_base64(found.heat)
            answer.advice = kb.advice_to_show(top_id)
        return answer

    # Last, so that the addresses above win over file names.
    if settings.web_dir.is_dir():
        app.mount("/", StaticFiles(directory=settings.web_dir, html=True), name="web")
    else:
        log.warning("The web app has not been built, so only the API is running. See README.md")
    return app
