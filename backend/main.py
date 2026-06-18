"""
HPEA FastAPI Application Entry Point
"""
import logging
import coloredlogs
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware

from config import config
from hpea.controller import HPEAController
from api.routes import router

# ─── Logging Setup ────────────────────────────────────────────────────────────

coloredlogs.install(
    level="INFO",
    fmt="%(asctime)s %(name)s %(levelname)s %(message)s",
)
logger = logging.getLogger("hpea")

# ─── Lifespan ─────────────────────────────────────────────────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize HPEA components on startup."""
    logger.info("=" * 60)
    logger.info("  HPEA — Hyper-Parallel Expert Aggregation")
    logger.info("=" * 60)
    logger.info(f"  Mode     : {config.mode.upper()}")
    logger.info(f"  VRAM     : {config.vram_gb:.1f} GB")
    logger.info(f"  RAM      : {config.ram_gb:.1f} GB")
    logger.info(f"  Routes   : {config.num_routes}")
    logger.info(f"  Method   : {config.aggregation_method}")
    logger.info("=" * 60)

    controller = HPEAController(config)
    app.state.controller = controller

    # Initialize asynchronously (loads model)
    await controller.initialize()
    logger.info("[Main] HPEA ready to serve requests")

    yield

    logger.info("[Main] Shutting down HPEA")


# ─── App Factory ─────────────────────────────────────────────────────────────

app = FastAPI(
    title="HPEA — Hyper-Parallel Expert Aggregation",
    description=(
        "A training-free MoE inference framework that explores multiple expert routing "
        "paths in parallel and aggregates their outputs for improved accuracy."
    ),
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

# ─── Middleware ───────────────────────────────────────────────────────────────

app.add_middleware(
    CORSMiddleware,
    allow_origins=config.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(GZipMiddleware, minimum_size=1000)

# ─── Routes ───────────────────────────────────────────────────────────────────

app.include_router(router, prefix="/api")


@app.get("/", tags=["System"])
async def root():
    return {
        "name": "HPEA API",
        "version": "1.0.0",
        "docs": "/docs",
        "status": "/api/health",
    }


# ─── Entry Point ──────────────────────────────────────────────────────────────

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host=config.host,
        port=config.port,
        reload=False,
        log_level="info",
    )
