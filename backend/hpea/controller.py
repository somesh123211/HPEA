"""
HPEA Controller
Orchestrates the full HPEA pipeline:
  Prompt → Route Generation → Parallel Inference → Aggregation → Response
"""
import asyncio
import logging
import time
from typing import List, AsyncIterator, Optional
from dataclasses import dataclass, field

from .router import ExpertRouter, RouteConfig
from .executor import ParallelExecutor, RouteResult
from .aggregator import AggregationEngine, AggregationResult
from .model_loader import load_model_and_tokenizer

logger = logging.getLogger(__name__)


@dataclass
class HPEAResponse:
    prompt: str
    final_text: str
    routes: List[dict]
    aggregation: dict
    total_time_ms: float
    mode: str
    model_id: str
    num_routes: int
    route_results: List[dict] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "prompt": self.prompt,
            "final_text": self.final_text,
            "routes": self.routes,
            "aggregation": self.aggregation,
            "total_time_ms": round(self.total_time_ms, 1),
            "mode": self.mode,
            "model_id": self.model_id,
            "num_routes": self.num_routes,
            "route_results": self.route_results,
        }


class HPEAController:
    """
    Main HPEA orchestrator.
    Manages model loading, routing, execution, and aggregation lifecycle.
    """

    def __init__(self, config):
        self.config = config
        self._model = None
        self._tokenizer = None
        self._router: Optional[ExpertRouter] = None
        self._executor: Optional[ParallelExecutor] = None
        self._aggregator: Optional[AggregationEngine] = None
        self._initialized = False

    async def initialize(self):
        """Load model and set up components. Called once at startup."""
        if self._initialized:
            return

        logger.info("[Controller] Initializing HPEA components...")
        loop = asyncio.get_event_loop()

        # Load model in thread to avoid blocking event loop
        self._model, self._tokenizer = await loop.run_in_executor(
            None,
            load_model_and_tokenizer,
            self.config,
        )

        self._router = ExpertRouter(self.config)
        self._executor = ParallelExecutor(self.config, self._model, self._tokenizer)
        self._aggregator = AggregationEngine(self.config)
        self._initialized = True

        mode_str = self.config.mode.upper()
        logger.info(f"[Controller] Initialized — mode={mode_str}")

    async def generate(self, prompt: str, use_adaptive_routing: bool = True) -> HPEAResponse:
        """
        Full HPEA generation pipeline.
        Returns HPEAResponse with final text and all route metadata.
        """
        if not self._initialized:
            await self.initialize()

        start = time.perf_counter()

        # Step 1: Generate expert routes
        logger.info(f"[Controller] Step 1/4: Route generation for prompt (len={len(prompt)})")
        if use_adaptive_routing:
            routes = self._router.generate_adaptive_routes(prompt)
        else:
            routes = self._router.generate_routes(prompt)

        route_dicts = [r.to_dict() for r in routes]

        # Step 2: Parallel inference
        logger.info("[Controller] Step 2/4: Parallel expert execution")
        results: List[RouteResult] = await self._executor.run_all_routes(prompt, routes)

        # Step 3: Aggregation
        logger.info("[Controller] Step 3/4: Aggregating results")
        agg_result: AggregationResult = self._aggregator.aggregate(results)
        agg_summary = self._aggregator.get_aggregation_summary(agg_result)

        # Step 4: Build response
        logger.info("[Controller] Step 4/4: Building response")
        total_ms = (time.perf_counter() - start) * 1000

        return HPEAResponse(
            prompt=prompt,
            final_text=agg_result.final_text,
            routes=route_dicts,
            aggregation={
                **agg_result.to_dict(),
                "summary": agg_summary,
            },
            total_time_ms=total_ms,
            mode=self.config.mode,
            model_id=self._get_model_id(),
            num_routes=self.config.num_routes,
            route_results=[r.to_dict() for r in results],
        )

    async def generate_stream(
        self,
        prompt: str,
        use_adaptive_routing: bool = True,
    ) -> AsyncIterator[dict]:
        """
        Streaming HPEA generation.
        Yields SSE-compatible events: route_start, route_complete, aggregation, token, done
        """
        if not self._initialized:
            await self.initialize()

        # 1. Emit routes metadata immediately
        routes = (
            self._router.generate_adaptive_routes(prompt)
            if use_adaptive_routing
            else self._router.generate_routes(prompt)
        )

        yield {
            "event": "routes_ready",
            "data": {
                "routes": [r.to_dict() for r in routes],
                "num_routes": len(routes),
            },
        }
        await asyncio.sleep(0)

        # 2. Launch parallel inference
        yield {"event": "inference_start", "data": {"message": "Running parallel inference..."}}

        results = await self._executor.run_all_routes(prompt, routes)

        # 3. Stream per-route completions
        for r in sorted(results, key=lambda x: x.confidence_score, reverse=True):
            yield {
                "event": "route_complete",
                "data": {
                    "route_id": r.route_id,
                    "route_name": r.route_name,
                    "confidence": r.confidence_score,
                    "inference_time_ms": r.inference_time_ms,
                    "expert_ids": r.expert_ids,
                    "color": r.color,
                    "preview": r.raw_text[:120] + "..." if len(r.raw_text) > 120 else r.raw_text,
                },
            }
            await asyncio.sleep(0.05)

        # 4. Aggregate
        yield {"event": "aggregation_start", "data": {"message": "Aggregating routes..."}}
        agg_result = self._aggregator.aggregate(results)
        agg_summary = self._aggregator.get_aggregation_summary(agg_result)

        yield {
            "event": "aggregation_complete",
            "data": {
                "winner_route": agg_result.winner_route_id,
                "confidence": agg_result.aggregated_confidence,
                "method": agg_result.method_used,
                "weights": agg_result.route_weights,
                "summary": agg_summary,
                "token_winners": agg_result.token_winners[:30],
            },
        }

        # 5. Stream final text word-by-word
        words = agg_result.final_text.split()
        buffer = ""
        for i, word in enumerate(words):
            buffer += word + " "
            if i % 3 == 2 or i == len(words) - 1:
                yield {"event": "token", "data": {"text": buffer, "index": i}}
                buffer = ""
                await asyncio.sleep(0.02)

        # 6. Done
        yield {
            "event": "done",
            "data": {
                "full_text": agg_result.final_text,
                "aggregation": agg_result.to_dict(),
                "mode": self.config.mode,
            },
        }

    def _get_model_id(self) -> str:
        mode = self.config.mode
        if mode == "demo":
            return "HPEA Demo (Simulated Mixtral 8x7B)"
        elif mode == "mixtral_4bit":
            return self.config.mixtral_model_id
        elif mode in ("phi3_mini", "phi3_mini_cpu"):
            return self.config.phi3_model_id
        return "Unknown"

    def get_status(self) -> dict:
        from .model_loader import get_load_status
        return {
            "initialized": self._initialized,
            "mode": self.config.mode,
            "model_id": self._get_model_id(),
            "vram_gb": self.config.vram_gb,
            "ram_gb": self.config.ram_gb,
            "num_routes": self.config.num_routes,
            "aggregation_method": self.config.aggregation_method,
            "load_status": get_load_status(),
        }
