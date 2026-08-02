from contextlib import asynccontextmanager
from time import perf_counter

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from app.api.routes import all_routers
from app.config import settings
from app.search import SearchEngine
from app.services.search_service import SearchService
from app.utils import setup_logger

logger = setup_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Load the SearchEngine exactly once for the FastAPI application lifecycle."""
    logger.info("Starting CBIR API and loading SearchEngine once.")
    engine = SearchEngine()
    try:
        engine.index.load()
    except FileNotFoundError as exc:
        logger.warning(f"FAISS index not loaded at startup: {exc}")
    app.state.search_service = SearchService(engine)
    yield
    logger.info("Shutting down CBIR API.")


app = FastAPI(
    title="CBIR Search API",
    description="Production-ready FastAPI layer for SigLIP + FAISS image retrieval.",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def log_requests(request: Request, call_next):
    """Emit one structured access log for every API and static-file request."""
    started_at = perf_counter()
    try:
        response = await call_next(request)
    except Exception:
        logger.exception("Request failed | method=%s path=%s", request.method, request.url.path)
        raise
    logger.info(
        "Request completed | method=%s path=%s status=%s duration_ms=%.2f",
        request.method,
        request.url.path,
        response.status_code,
        (perf_counter() - started_at) * 1000,
    )
    return response


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    logger.exception(f"Unhandled error for {request.method} {request.url}: {exc}")
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error."},
    )


# StaticFiles requires the directory at import time. Create the empty dataset
# directory on first run so a new installation can start before any upload.
settings.IMAGE_FOLDER.mkdir(parents=True, exist_ok=True)
app.mount("/images", StaticFiles(directory=str(settings.IMAGE_FOLDER)), name="images")

# Register all route modules from a single source of truth.
for router in all_routers:
    app.include_router(router)
