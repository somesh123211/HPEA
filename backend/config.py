"""
HPEA Configuration Module
Handles hardware detection and model selection automatically.
"""
import os
import psutil
import logging
from dataclasses import dataclass, field
from typing import Optional
from dotenv import load_dotenv

load_dotenv()
logger = logging.getLogger(__name__)

# ─── Hardware Detection ────────────────────────────────────────────────────────

def get_available_vram_gb() -> float:
    """Returns available GPU VRAM in GB, or 0 if no GPU / torch not installed."""
    try:
        import torch  # lazy import — torch may not be installed in demo mode
        if torch.cuda.is_available():
            device = torch.cuda.current_device()
            total = torch.cuda.get_device_properties(device).total_memory
            return total / (1024 ** 3)
        return 0.0
    except (ImportError, Exception):
        return 0.0

def get_available_ram_gb() -> float:
    """Returns available system RAM in GB."""
    return psutil.virtual_memory().total / (1024 ** 3)

VRAM_GB = get_available_vram_gb()
RAM_GB = get_available_ram_gb()

# ─── Model Tier Selection ──────────────────────────────────────────────────────

def select_model_config():
    """Auto-selects model backend based on available hardware."""
    # Check env override first
    mode = os.getenv("HPEA_MODE", "").lower()
    if mode == "demo":
        return "demo"
    if mode == "api":
        return "api"

    if VRAM_GB >= 24:
        return "mixtral_4bit"   # Full Mixtral 8x7B 4-bit quantized
    elif VRAM_GB >= 8:
        return "phi3_mini"      # Microsoft Phi-3 Mini (3.8B, MoE-simulated)
    elif VRAM_GB >= 4:
        return "phi3_mini_cpu"  # Phi-3 Mini on CPU/partial GPU
    else:
        return "demo"           # Demo mode — always works

# ─── Config Dataclass ─────────────────────────────────────────────────────────

@dataclass
class HPEAConfig:
    # Hardware
    vram_gb: float = field(default_factory=get_available_vram_gb)
    ram_gb: float = field(default_factory=get_available_ram_gb)

    # HPEA Core
    num_routes: int = 4                    # Number of parallel expert routes
    max_new_tokens: int = 512              # Max tokens per generation
    temperature_range: tuple = (0.6, 1.0) # Range across routes for diversity
    top_p: float = 0.95
    aggregation_method: str = "weighted_vote"  # weighted_vote | prob_avg | majority

    # Model backend
    mode: str = field(default_factory=select_model_config)

    # Mixtral (if available)
    mixtral_model_id: str = "mistralai/Mixtral-8x7B-Instruct-v0.1"
    mixtral_load_in_4bit: bool = True

    # Phi-3 Mini (for 4-8GB VRAM)
    phi3_model_id: str = "microsoft/Phi-3-mini-4k-instruct"

    # Demo mode settings
    demo_response_delay: float = 0.04    # seconds per token
    demo_num_tokens: int = 80

    # API
    host: str = "0.0.0.0"
    port: int = 8001
    cors_origins: list = field(default_factory=lambda: [
        "http://localhost:5173",
        "http://localhost:8001",
        "http://127.0.0.1:5173",
    ])

    # Expert definitions (for visualization)
    expert_domains: dict = field(default_factory=lambda: {
        0: {"name": "Language & Syntax",   "color": "#6366f1", "icon": "📝"},
        1: {"name": "World Knowledge",     "color": "#8b5cf6", "icon": "🌍"},
        2: {"name": "Science & Physics",   "color": "#06b6d4", "icon": "⚗️"},
        3: {"name": "Math & Logic",        "color": "#10b981", "icon": "🔢"},
        4: {"name": "Code & Engineering",  "color": "#f59e0b", "icon": "💻"},
        5: {"name": "Reasoning",           "color": "#ef4444", "icon": "🧠"},
        6: {"name": "Astronomy & Space",   "color": "#3b82f6", "icon": "🔭"},
        7: {"name": "History & Culture",   "color": "#ec4899", "icon": "📚"},
    })

    # Route definitions
    route_configs: list = field(default_factory=lambda: [
        {"id": "A", "name": "Route Alpha",   "experts": [0, 1], "color": "#6366f1"},
        {"id": "B", "name": "Route Beta",    "experts": [2, 3], "color": "#06b6d4"},
        {"id": "C", "name": "Route Gamma",   "experts": [4, 5], "color": "#10b981"},
        {"id": "D", "name": "Route Delta",   "experts": [6, 7], "color": "#f59e0b"},
    ])


# Singleton config
config = HPEAConfig()

logger.info(f"[Config] VRAM={config.vram_gb:.1f}GB  RAM={config.ram_gb:.1f}GB  Mode={config.mode}")
logger.info(f"[Config] Routes={config.num_routes}  Method={config.aggregation_method}")
