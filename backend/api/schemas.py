"""
HPEA API Pydantic Schemas
"""
from pydantic import BaseModel, Field
from typing import Optional, List


class GenerateRequest(BaseModel):
    model_config = {"protected_namespaces": (), "json_schema_extra": {
        "example": {
            "prompt": "Explain how photosynthesis works.",
            "use_adaptive_routing": True,
            "aggregation_method": "weighted_vote",
        }
    }}

    prompt: str = Field(..., min_length=1, max_length=4096, description="User query")
    use_adaptive_routing: bool = Field(True, description="Use adaptive expert route selection")
    aggregation_method: Optional[str] = Field(
        None,
        description="Override aggregation method: weighted_vote | prob_avg | majority"
    )
    num_routes: Optional[int] = Field(None, ge=2, le=8, description="Number of parallel routes")
    max_new_tokens: Optional[int] = Field(None, ge=10, le=2048)


class RouteMetadata(BaseModel):
    route_id: str
    name: str
    expert_ids: List[int]
    color: str
    temperature: float
    description: str


class AggregationSummary(BaseModel):
    method: str
    winner: str
    confidence: float
    route_breakdown: List[dict]
    dominant_route_pct: float


class GenerateResponse(BaseModel):
    model_config = {"protected_namespaces": ()}

    prompt: str
    final_text: str
    routes: List[dict]
    aggregation: dict
    total_time_ms: float
    mode: str
    model_id: str
    num_routes: int
    route_results: List[dict] = []


class StatusResponse(BaseModel):
    model_config = {"protected_namespaces": ()}

    initialized: bool
    mode: str
    model_id: str
    vram_gb: float
    ram_gb: float
    num_routes: int
    aggregation_method: str
    load_status: dict


class HealthResponse(BaseModel):
    status: str
    version: str = "1.0.0"
    framework: str = "HPEA"
