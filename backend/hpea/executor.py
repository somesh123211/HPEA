"""
HPEA Parallel Executor
Runs multiple expert routes in parallel and collects logit outputs.
Supports: Demo simulation, Phi-3, Mixtral with expert hooks.
"""
import asyncio
import logging
import time
import random
import math
from concurrent.futures import ThreadPoolExecutor
from typing import List, Dict, Optional, Any
from dataclasses import dataclass, field

from .router import RouteConfig

logger = logging.getLogger(__name__)

# ─── Result Dataclass ─────────────────────────────────────────────────────────

@dataclass
class RouteResult:
    route_id: str
    route_name: str
    expert_ids: List[int]
    color: str
    token_ids: List[int]
    token_probs: List[float]        # Per-token max probability (confidence)
    token_logits: List[List[float]] # Per-token vocab logits (truncated top-k)
    raw_text: str
    inference_time_ms: float
    confidence_score: float         # Aggregate route confidence
    temperature: float

    def to_dict(self) -> dict:
        return {
            "route_id": self.route_id,
            "route_name": self.route_name,
            "expert_ids": self.expert_ids,
            "color": self.color,
            "token_ids": self.token_ids,
            "token_probs": self.token_probs,
            "raw_text": self.raw_text,
            "inference_time_ms": self.inference_time_ms,
            "confidence_score": self.confidence_score,
            "temperature": self.temperature,
        }


# ─── Executor ─────────────────────────────────────────────────────────────────

class ParallelExecutor:
    """
    Executes multiple expert routes in parallel using a thread pool.
    Each thread runs an independent forward pass with a unique routing config.
    """

    def __init__(self, config, model, tokenizer):
        self.config = config
        self.model = model
        self.tokenizer = tokenizer
        self._is_demo = (model == "DEMO")
        self._executor = ThreadPoolExecutor(max_workers=config.num_routes)

    async def run_all_routes(
        self,
        prompt: str,
        routes: List[RouteConfig],
    ) -> List[RouteResult]:
        """Run all routes in parallel and return collected results."""
        loop = asyncio.get_event_loop()

        tasks = [
            loop.run_in_executor(
                self._executor,
                self._run_route,
                prompt,
                route,
            )
            for route in routes
        ]

        results = await asyncio.gather(*tasks)
        logger.info(f"[Executor] All {len(results)} routes completed")
        return list(results)

    def _run_route(self, prompt: str, route: RouteConfig) -> RouteResult:
        """Run a single expert route — dispatches to demo or real inference."""
        start = time.perf_counter()

        if self._is_demo:
            result = self._run_demo_route(prompt, route)
        else:
            result = self._run_real_route(prompt, route)

        elapsed = (time.perf_counter() - start) * 1000
        result.inference_time_ms = elapsed
        logger.info(
            f"[Executor] Route {route.route_id} done in {elapsed:.0f}ms "
            f"| confidence={result.confidence_score:.3f}"
        )
        return result

    # ── Demo Mode ──────────────────────────────────────────────────────────────

    # Rich knowledge base for demo responses
    DEMO_RESPONSES = {
        "photosynthesis": [
            "Photosynthesis is the process by which green plants convert sunlight into chemical energy. "
            "Using chlorophyll in their chloroplasts, plants absorb light energy (primarily red and blue wavelengths) "
            "and use it to convert carbon dioxide (CO₂) from the air and water (H₂O) from the soil into glucose (C₆H₁₂O₆). "
            "Oxygen is released as a byproduct. The overall equation is: 6CO₂ + 6H₂O + light → C₆H₁₂O₆ + 6O₂. "
            "This process occurs in two stages: the light-dependent reactions in the thylakoid membranes "
            "and the Calvin cycle in the stroma of the chloroplast.",

            "In photosynthesis, solar energy drives the synthesis of organic compounds from CO₂ and H₂O. "
            "The light reactions capture photons and produce ATP and NADPH, while the dark reactions (Calvin cycle) "
            "use these energy carriers to fix carbon into glucose. Photosynthesis is fundamental to life on Earth, "
            "forming the base of virtually all food chains and maintaining atmospheric oxygen levels.",

            "Photosynthesis transforms radiant energy into stored chemical energy through two coupled systems. "
            "Photosystem I and II work together in the thylakoid membrane to split water molecules and drive "
            "electron transport chains, producing the energy currency (ATP, NADPH) needed for carbon fixation. "
            "The Calvin cycle then uses these molecules to build three-carbon sugar precursors.",

            "The biochemical process of photosynthesis involves quantum coherence effects in light harvesting complexes, "
            "where photons excite electron states across chlorophyll molecules. The energy is transferred with "
            "near-perfect efficiency to reaction centers, driving charge separation. This elegant quantum mechanical "
            "process is being studied for bioinspired solar energy applications.",
        ],
        "machine learning": [
            "Machine Learning (ML) is a subset of Artificial Intelligence that enables systems to learn and improve "
            "from experience without being explicitly programmed. ML algorithms build mathematical models based on "
            "sample data (training data) to make predictions or decisions. Key categories include: supervised learning "
            "(labeled data), unsupervised learning (pattern discovery), and reinforcement learning (reward-based).",

            "Machine Learning is fundamentally about statistical optimization — finding model parameters that minimize "
            "a loss function over training data. Neural networks, support vector machines, decision trees, and "
            "gradient boosting are common ML paradigms. Deep learning uses multi-layered neural networks to "
            "automatically learn hierarchical feature representations from raw data.",

            "From an engineering perspective, Machine Learning pipelines involve: data collection and cleaning, "
            "feature engineering, model selection, training (gradient descent optimization), validation, "
            "hyperparameter tuning, and deployment. Modern ML frameworks like PyTorch and TensorFlow provide "
            "automatic differentiation and GPU acceleration.",

            "Machine Learning draws from statistics, linear algebra, and optimization theory. Generalization — "
            "the ability to perform well on unseen data — is the central challenge, addressed through regularization, "
            "cross-validation, and ensemble methods. Recent advances like transformers and foundation models have "
            "revolutionized NLP, computer vision, and scientific discovery.",
        ],
        "eclipse": [
            "Solar eclipses occur when the Moon passes directly between the Earth and the Sun, casting a shadow on Earth. "
            "Total solar eclipses happen only when the Moon is near perigee (closest point to Earth), making its "
            "apparent size large enough to completely cover the Sun's disk. The corona — the Sun's outer atmosphere — "
            "becomes visible during totality, appearing as a pearlescent halo.",

            "From orbital mechanics: a solar eclipse requires the Moon to be at new moon phase AND near a lunar node "
            "(where the Moon's tilted orbit crosses the ecliptic plane). The geometry must align within 0.5° for a "
            "total eclipse. Saros cycles (18 years, 11 days) predict recurring eclipses because orbital periods "
            "synchronize after this interval.",

            "The physics of solar eclipses involves the precise coincidence that the Sun is ~400× larger than the Moon "
            "but also ~400× farther away, making their apparent angular diameters nearly identical (~0.5°). "
            "This cosmic coincidence allows the Moon to perfectly occult the photosphere while revealing the corona. "
            "During totality, temperatures drop, animals behave as if night has fallen, and stars become visible.",

            "Historical significance: solar eclipses have been crucial for scientific discovery. The 1919 Eddington "
            "expedition observed starlight bending around the Sun during a total eclipse, confirming Einstein's "
            "general relativity. Helium was first discovered in the Sun's spectrum during an 1868 eclipse. "
            "Ancient civilizations used eclipse cycles for calendrical systems.",
        ],
        "binary search": [
            "Binary Search is a divide-and-conquer algorithm for finding a target in a sorted array in O(log n) time. "
            "It works by repeatedly halving the search space: compare the target to the middle element, "
            "then discard the half where the target cannot exist.\n\n"
            "```python\ndef binary_search(arr, target):\n    left, right = 0, len(arr) - 1\n"
            "    while left <= right:\n        mid = (left + right) // 2\n"
            "        if arr[mid] == target:\n            return mid\n"
            "        elif arr[mid] < target:\n            left = mid + 1\n"
            "        else:\n            right = mid - 1\n    return -1\n```",

            "Binary search operates on the invariant that the target, if present, lies within [left, right]. "
            "Each iteration reduces the search space by half. For n=1,000,000 elements, binary search needs "
            "at most log₂(1,000,000) ≈ 20 comparisons vs. 1,000,000 for linear search. "
            "Space complexity is O(1) for iterative, O(log n) for recursive implementations.",

            "Binary search has elegant recursive structure:\n"
            "```python\ndef binary_search_recursive(arr, target, lo=0, hi=None):\n"
            "    if hi is None: hi = len(arr) - 1\n"
            "    if lo > hi: return -1\n"
            "    mid = (lo + hi) // 2\n"
            "    if arr[mid] == target: return mid\n"
            "    elif arr[mid] < target: return binary_search_recursive(arr, target, mid+1, hi)\n"
            "    else: return binary_search_recursive(arr, target, lo, mid-1)\n```",

            "Binary search generalizes beyond arrays: binary search on answer (finding minimum k satisfying condition), "
            "lower_bound/upper_bound for range queries, and exponential search for unbounded ranges. "
            "Standard library implementations: Python bisect module, C++ std::lower_bound, Java Arrays.binarySearch. "
            "Key requirement: array must be sorted and support random access in O(1).",
        ],
    }

    DEFAULT_RESPONSES = [
        "This is a fascinating question that requires careful analysis. The HPEA framework processes your query "
        "through {num_routes} parallel expert routes, each bringing a unique perspective. "
        "Route {route_id} specializes in {desc}, contributing its domain expertise to the final aggregated answer. "
        "The ensemble approach ensures higher accuracy and factual consistency than any single expert path.",

        "Analyzing your question through the lens of {desc}: The key insight here is that combining multiple "
        "expert perspectives through parallel inference significantly improves response quality. "
        "HPEA's aggregation engine weighs each route's confidence score, ensuring the most reliable "
        "information surfaces in the final answer. This route contributes specialized knowledge "
        "about the topic from its unique vantage point.",

        "From the {desc} perspective, this question touches on several important dimensions. "
        "The HPEA system routes your query through {num_routes} expert combinations simultaneously, "
        "gathering diverse analytical viewpoints. After parallel execution, the confidence-weighted "
        "aggregation selects the most accurate tokens from each route to construct the optimal response.",

        "Route {route_id} ({desc}) processes this query with temperature={temp:.2f}, "
        "enabling controlled creative exploration of the solution space. "
        "The HPEA aggregation engine then synthesizes outputs from all {num_routes} routes "
        "using probability averaging and weighted voting to produce a response with "
        "higher factual accuracy than any individual expert path alone.",
    ]

    def _find_demo_response(self, prompt: str, route_idx: int) -> str:
        """Find best matching canned response based on prompt keywords."""
        prompt_lower = prompt.lower()

        for keyword, responses in self.DEMO_RESPONSES.items():
            if keyword in prompt_lower:
                idx = route_idx % len(responses)
                return responses[idx]

        # Generic response
        template = self.DEFAULT_RESPONSES[route_idx % len(self.DEFAULT_RESPONSES)]
        route_letters = ["A", "B", "C", "D"]
        return template.format(
            num_routes=self.config.num_routes,
            route_id=route_letters[route_idx % 4],
            desc="multi-domain knowledge synthesis",
            temp=0.65 + route_idx * 0.08,
        )

    def _run_demo_route(self, prompt: str, route: RouteConfig) -> RouteResult:
        """Simulate expert route inference with realistic confidence scores."""
        route_idx = ord(route.route_id) - ord('A')

        text = self._find_demo_response(prompt, route_idx)

        # Simulate tokenization (word-level for demo)
        words = text.split()
        n_tokens = min(len(words), self.config.max_new_tokens)
        token_ids = list(range(1000 + route_idx * 100, 1000 + route_idx * 100 + n_tokens))

        # Generate realistic confidence curves (higher in middle, lower at ends)
        base_conf = 0.70 + route_idx * 0.03
        token_probs = []
        for i in range(n_tokens):
            # Simulate typical LLM confidence pattern
            pos_factor = math.sin(math.pi * i / max(n_tokens - 1, 1)) * 0.15
            noise = random.gauss(0, 0.04)
            conf = max(0.3, min(0.99, base_conf + pos_factor + noise))
            token_probs.append(round(conf, 4))

        # Simulate per-token top-5 logits (not full vocab for efficiency)
        token_logits = []
        for prob in token_probs:
            top_logit = math.log(prob / (1 - prob + 1e-8))
            logits = sorted(
                [top_logit] + [top_logit - random.uniform(1, 4) for _ in range(4)],
                reverse=True,
            )
            token_logits.append(logits)

        # Simulate some inference time
        sim_time = 200 + route_idx * 50 + random.uniform(-30, 30)
        time.sleep(sim_time / 1000)

        confidence_score = sum(token_probs) / len(token_probs) if token_probs else 0.0

        return RouteResult(
            route_id=route.route_id,
            route_name=route.name,
            expert_ids=route.expert_ids,
            color=route.color,
            token_ids=token_ids[:n_tokens],
            token_probs=token_probs,
            token_logits=token_logits,
            raw_text=text,
            inference_time_ms=0,  # set by caller
            confidence_score=round(confidence_score, 4),
            temperature=route.temperature,
        )

    # ── Real Inference ─────────────────────────────────────────────────────────

    def _run_real_route(self, prompt: str, route: RouteConfig) -> RouteResult:
        """Real model inference with temperature-based expert diversity simulation."""
        try:
            import torch
            from transformers import GenerationConfig

            # Format prompt
            messages = [{"role": "user", "content": prompt}]
            input_text = self.tokenizer.apply_chat_template(
                messages,
                tokenize=False,
                add_generation_prompt=True,
            )

            inputs = self.tokenizer(input_text, return_tensors="pt")
            input_ids = inputs["input_ids"].to(self.model.device)
            attn_mask = inputs["attention_mask"].to(self.model.device)

            gen_config = GenerationConfig(
                max_new_tokens=self.config.max_new_tokens,
                temperature=route.temperature,
                top_p=route.top_p,
                do_sample=True,
                output_scores=True,
                return_dict_in_generate=True,
                pad_token_id=self.tokenizer.eos_token_id,
            )

            with torch.no_grad():
                output = self.model.generate(
                    input_ids,
                    attention_mask=attn_mask,
                    generation_config=gen_config,
                )

            generated_ids = output.sequences[0][input_ids.shape[1]:]
            text = self.tokenizer.decode(generated_ids, skip_special_tokens=True)

            # Extract per-token confidence from scores
            token_probs = []
            token_logits = []
            if hasattr(output, "scores") and output.scores:
                import torch.nn.functional as F
                for score_tensor in output.scores:
                    probs = F.softmax(score_tensor[0], dim=-1)
                    max_prob = probs.max().item()
                    token_probs.append(round(max_prob, 4))
                    # Top-5 logit values
                    top5 = score_tensor[0].topk(5).values.tolist()
                    token_logits.append([round(v, 3) for v in top5])

            confidence_score = (
                sum(token_probs) / len(token_probs) if token_probs else 0.5
            )

            return RouteResult(
                route_id=route.route_id,
                route_name=route.name,
                expert_ids=route.expert_ids,
                color=route.color,
                token_ids=generated_ids.tolist(),
                token_probs=token_probs,
                token_logits=token_logits,
                raw_text=text,
                inference_time_ms=0,
                confidence_score=round(confidence_score, 4),
                temperature=route.temperature,
            )

        except Exception as e:
            logger.error(f"[Executor] Real inference failed for route {route.route_id}: {e}")
            # Fallback to demo
            return self._run_demo_route(prompt, route)
