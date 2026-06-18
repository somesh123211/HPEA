"""
HPEA Expert Router
Generates diverse expert route combinations for parallel inference.
Each route specifies which experts to bias/force during MoE forward pass.
"""
import random
import itertools
import logging
from typing import List, Dict, Any

logger = logging.getLogger(__name__)


class RouteConfig:
    """Represents a single expert routing path."""
    def __init__(
        self,
        route_id: str,
        name: str,
        expert_ids: List[int],
        color: str,
        temperature: float,
        top_p: float,
        description: str = "",
    ):
        self.route_id = route_id
        self.name = name
        self.expert_ids = expert_ids
        self.color = color
        self.temperature = temperature
        self.top_p = top_p
        self.description = description

    def to_dict(self) -> dict:
        return {
            "route_id": self.route_id,
            "name": self.name,
            "expert_ids": self.expert_ids,
            "color": self.color,
            "temperature": self.temperature,
            "top_p": self.top_p,
            "description": self.description,
        }


class ExpertRouter:
    """
    Generates and manages expert routing configurations for HPEA.

    In a real Mixtral model, expert routing is modified by injecting hooks
    into the SparseMoE gating layers. In demo/Phi-3 mode, routing is simulated
    via diverse temperature/sampling configurations.
    """

    # Expert domain definitions (8 experts for Mixtral-style MoE)
    EXPERT_DOMAINS = {
        0: {"name": "Language & Syntax",  "color": "#6366f1", "specialty": "grammar, style, fluency"},
        1: {"name": "World Knowledge",    "color": "#8b5cf6", "specialty": "facts, entities, geography"},
        2: {"name": "Science & Physics",  "color": "#06b6d4", "specialty": "natural sciences, chemistry"},
        3: {"name": "Math & Logic",       "color": "#10b981", "specialty": "arithmetic, proofs, equations"},
        4: {"name": "Code & Engineering", "color": "#f59e0b", "specialty": "programming, algorithms"},
        5: {"name": "Reasoning",          "color": "#ef4444", "specialty": "inference, causality, analysis"},
        6: {"name": "Astronomy & Space",  "color": "#3b82f6", "specialty": "cosmology, physics, astronomy"},
        7: {"name": "History & Culture",  "color": "#ec4899", "specialty": "history, arts, social science"},
    }

    # Predefined diverse route pairings
    DEFAULT_ROUTES = [
        {
            "id": "A",
            "name": "Route Alpha",
            "experts": [0, 1],
            "color": "#6366f1",
            "desc": "Language & World Knowledge",
            "temp": 0.65,
        },
        {
            "id": "B",
            "name": "Route Beta",
            "experts": [2, 3],
            "color": "#06b6d4",
            "desc": "Science & Mathematical Logic",
            "temp": 0.72,
        },
        {
            "id": "C",
            "name": "Route Gamma",
            "experts": [4, 5],
            "color": "#10b981",
            "desc": "Code & Deep Reasoning",
            "temp": 0.80,
        },
        {
            "id": "D",
            "name": "Route Delta",
            "experts": [6, 7],
            "color": "#f59e0b",
            "desc": "Astronomical & Cultural Context",
            "temp": 0.90,
        },
    ]

    def __init__(self, config):
        self.config = config
        self.num_routes = config.num_routes

    def generate_routes(self, prompt: str) -> List[RouteConfig]:
        """
        Generate expert route configurations for a given prompt.
        Routes are selected to maximize expert diversity.
        """
        routes = []
        route_defs = self.DEFAULT_ROUTES[:self.num_routes]

        for r in route_defs:
            route = RouteConfig(
                route_id=r["id"],
                name=r["name"],
                expert_ids=r["experts"],
                color=r["color"],
                temperature=r["temp"],
                top_p=self.config.top_p,
                description=r["desc"],
            )
            routes.append(route)

        logger.info(f"[Router] Generated {len(routes)} routes for prompt (len={len(prompt)})")
        return routes

    def generate_adaptive_routes(self, prompt: str) -> List[RouteConfig]:
        """
        Adaptive route generation — analyzes prompt to select best expert combos.
        Detects domain hints (code, science, math, etc.) and biases routes accordingly.
        """
        # Keyword-based domain detection
        prompt_lower = prompt.lower()
        domain_scores = {i: 0.0 for i in range(8)}

        hints = {
            (4, 5): ["code", "python", "function", "algorithm", "programming", "debug", "class"],
            (2, 3): ["science", "chemistry", "physics", "equation", "formula", "molecule"],
            (3, 5): ["math", "calculate", "prove", "theorem", "integral", "derivative"],
            (6, 2): ["space", "astronomy", "planet", "galaxy", "solar", "eclipse", "star"],
            (1, 7): ["history", "culture", "when", "who", "where", "capital", "country"],
            (0, 5): ["explain", "why", "how", "what", "reason", "analyze", "compare"],
        }

        # Score expert pairs based on keyword matches
        pair_scores = {}
        for experts, keywords in hints.items():
            score = sum(1 for kw in keywords if kw in prompt_lower)
            pair_scores[experts] = score

        # Sort by relevance, always include default diverse routes
        sorted_pairs = sorted(pair_scores.items(), key=lambda x: x[1], reverse=True)

        routes = []
        colors = ["#6366f1", "#06b6d4", "#10b981", "#f59e0b"]
        ids = ["A", "B", "C", "D"]
        temps = [0.65, 0.72, 0.80, 0.90]
        names = ["Route Alpha", "Route Beta", "Route Gamma", "Route Delta"]

        for i, ((e1, e2), score) in enumerate(sorted_pairs[:self.num_routes]):
            d1 = self.EXPERT_DOMAINS[e1]["name"]
            d2 = self.EXPERT_DOMAINS[e2]["name"]
            route = RouteConfig(
                route_id=ids[i],
                name=names[i],
                expert_ids=[e1, e2],
                color=colors[i],
                temperature=temps[i],
                top_p=self.config.top_p,
                description=f"{d1} + {d2}",
            )
            routes.append(route)

        logger.info(f"[Router] Adaptive routes: {[(r.route_id, r.expert_ids) for r in routes]}")
        return routes

    @staticmethod
    def get_all_possible_pairs() -> List[tuple]:
        """Returns all C(8,2)=28 possible expert pairs for Mixtral."""
        return list(itertools.combinations(range(8), 2))

    def get_expert_info(self, expert_id: int) -> dict:
        return self.EXPERT_DOMAINS.get(expert_id, {"name": f"Expert {expert_id}", "color": "#888"})
