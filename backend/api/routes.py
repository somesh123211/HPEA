"""
HPEA FastAPI Routes
"""
import json
import asyncio
import logging
from typing import AsyncIterator

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import StreamingResponse
from sse_starlette.sse import EventSourceResponse

from .schemas import GenerateRequest, GenerateResponse, StatusResponse, HealthResponse

logger = logging.getLogger(__name__)
router = APIRouter()


def get_controller(request: Request):
    """Retrieve the shared HPEAController from app state."""
    return request.app.state.controller


# ─── Health ──────────────────────────────────────────────────────────────────

@router.get("/health", response_model=HealthResponse, tags=["System"])
async def health_check():
    """Health check endpoint."""
    return HealthResponse(status="ok")


# ─── Model Status ─────────────────────────────────────────────────────────────

@router.get("/model/status", response_model=StatusResponse, tags=["System"])
async def model_status(request: Request):
    """Returns current model loading status and hardware info."""
    controller = get_controller(request)
    return controller.get_status()


# ─── Generate (Batch) ─────────────────────────────────────────────────────────

@router.post("/generate", response_model=GenerateResponse, tags=["HPEA"])
async def generate(req: GenerateRequest, request: Request):
    """
    Full HPEA generation pipeline.
    Runs all expert routes in parallel and returns aggregated response with metadata.
    """
    controller = get_controller(request)

    # Apply per-request overrides
    if req.aggregation_method:
        controller.config.aggregation_method = req.aggregation_method
    if req.num_routes:
        controller.config.num_routes = req.num_routes
    if req.max_new_tokens:
        controller.config.max_new_tokens = req.max_new_tokens

    try:
        result = await controller.generate(
            prompt=req.prompt,
            use_adaptive_routing=req.use_adaptive_routing,
        )
        return result.to_dict()
    except Exception as e:
        logger.exception(f"Generation failed: {e}")
        raise HTTPException(status_code=500, detail=f"Generation failed: {str(e)}")


# ─── Generate (Streaming SSE) ─────────────────────────────────────────────────

@router.post("/generate/stream", tags=["HPEA"])
async def generate_stream(req: GenerateRequest, request: Request):
    """
    Streaming HPEA generation via Server-Sent Events.
    Events: routes_ready | inference_start | route_complete | aggregation_start |
            aggregation_complete | token | done
    """
    controller = get_controller(request)

    async def event_generator() -> AsyncIterator[dict]:
        try:
            async for event in controller.generate_stream(
                prompt=req.prompt,
                use_adaptive_routing=req.use_adaptive_routing,
            ):
                yield {
                    "event": event["event"],
                    "data": json.dumps(event["data"]),
                }
        except asyncio.CancelledError:
            logger.info("Stream cancelled by client")
        except Exception as e:
            logger.exception(f"Stream error: {e}")
            yield {"event": "error", "data": json.dumps({"message": str(e)})}

    return EventSourceResponse(event_generator())


# ─── Expert Info ─────────────────────────────────────────────────────────────

@router.get("/experts", tags=["HPEA"])
async def get_experts(request: Request):
    """Returns metadata about all available experts and their domains."""
    controller = get_controller(request)
    return {
        "experts": controller.config.expert_domains,
        "route_configs": controller.config.route_configs,
        "num_experts": len(controller.config.expert_domains),
        "total_possible_pairs": 28,  # C(8,2)
    }


# ─── Config ──────────────────────────────────────────────────────────────────

@router.get("/config", tags=["System"])
async def get_config(request: Request):
    """Returns current HPEA configuration."""
    cfg = get_controller(request).config
    return {
        "mode": cfg.mode,
        "num_routes": cfg.num_routes,
        "max_new_tokens": cfg.max_new_tokens,
        "aggregation_method": cfg.aggregation_method,
        "temperature_range": list(cfg.temperature_range),
        "vram_gb": cfg.vram_gb,
        "ram_gb": cfg.ram_gb,
    }
