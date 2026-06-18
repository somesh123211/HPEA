"""
HPEA Model Loader
Loads the appropriate model based on detected hardware tier.
Supports: Demo mode (no PyTorch needed), Phi-3 Mini, Mixtral 8x7B (4-bit)

NOTE: torch is imported lazily inside functions so that demo mode works
      without PyTorch installed (saves ~2GB of disk space for prototype).
"""
import logging
import threading
from typing import Optional, Tuple, Any

logger = logging.getLogger(__name__)

_model = None
_tokenizer = None
_load_lock = threading.Lock()
_load_status = {"status": "not_started", "progress": 0, "message": ""}


def get_load_status() -> dict:
    return dict(_load_status)


def _update_status(status: str, progress: int, message: str):
    _load_status["status"] = status
    _load_status["progress"] = progress
    _load_status["message"] = message
    logger.info(f"[ModelLoader] [{status}] {message} ({progress}%)")


def load_model_and_tokenizer(config) -> Tuple[Optional[Any], Optional[Any]]:
    """
    Loads and returns (model, tokenizer) based on config.mode.
    Thread-safe singleton — multiple calls return the same objects.
    """
    global _model, _tokenizer

    with _load_lock:
        if _model is not None:
            return _model, _tokenizer

        mode = config.mode
        _update_status("loading", 5, f"Starting model load (mode={mode})")

        if mode == "demo":
            _model, _tokenizer = _load_demo()
        elif mode in ("phi3_mini", "phi3_mini_cpu"):
            _model, _tokenizer = _load_phi3(config, use_gpu=(mode == "phi3_mini"))
        elif mode == "mixtral_4bit":
            _model, _tokenizer = _load_mixtral(config)
        else:
            logger.warning(f"Unknown mode '{mode}', falling back to demo")
            _model, _tokenizer = _load_demo()

        _update_status("ready", 100, "Model ready for inference")
        return _model, _tokenizer


def _load_demo():
    """Demo mode — returns sentinel objects, actual generation is mocked."""
    _update_status("loading", 100, "Demo mode active (no model needed)")
    return "DEMO", "DEMO"


def _load_phi3(config, use_gpu: bool = True):
    """Load Microsoft Phi-3 Mini 4K Instruct."""
    try:
        import torch
        from transformers import AutoModelForCausalLM, AutoTokenizer

        model_id = config.phi3_model_id
        _update_status("loading", 20, f"Loading tokenizer: {model_id}")

        tokenizer = AutoTokenizer.from_pretrained(model_id, trust_remote_code=True)

        _update_status("loading", 40, f"Loading model: {model_id}")

        device_map = "cuda" if (use_gpu and torch.cuda.is_available()) else "cpu"
        dtype = torch.float16 if use_gpu and torch.cuda.is_available() else torch.float32

        model = AutoModelForCausalLM.from_pretrained(
            model_id,
            torch_dtype=dtype,
            device_map=device_map,
            trust_remote_code=True,
        )
        model.eval()
        _update_status("loading", 90, "Phi-3 Mini loaded successfully")
        return model, tokenizer

    except Exception as e:
        logger.error(f"Failed to load Phi-3: {e}. Falling back to demo mode.")
        return _load_demo()


def _load_mixtral(config):
    """Load Mixtral 8x7B in 4-bit quantization."""
    try:
        import torch
        from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig

        model_id = config.mixtral_model_id
        _update_status("loading", 10, f"Preparing 4-bit quant config for {model_id}")

        bnb_config = BitsAndBytesConfig(
            load_in_4bit=True,
            bnb_4bit_use_double_quant=True,
            bnb_4bit_quant_type="nf4",
            bnb_4bit_compute_dtype=torch.bfloat16,
        )

        _update_status("loading", 20, "Loading tokenizer...")
        tokenizer = AutoTokenizer.from_pretrained(model_id)

        _update_status("loading", 35, "Loading model (this may take several minutes)...")
        model = AutoModelForCausalLM.from_pretrained(
            model_id,
            quantization_config=bnb_config,
            device_map="auto",
        )
        model.eval()
        _update_status("loading", 90, "Mixtral 8x7B loaded in 4-bit")
        return model, tokenizer

    except Exception as e:
        logger.error(f"Failed to load Mixtral: {e}. Falling back to demo mode.")
        return _load_demo()


def is_demo_mode(model) -> bool:
    return model == "DEMO"
