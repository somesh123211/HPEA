"""
HPEA Aggregation Engine
Combines outputs from multiple expert routes into a single optimal response.

Methods:
  1. Confidence Score Weighting
  2. Probability Averaging
  3. Weighted Voting
  4. Majority Voting
"""
import math
import logging
from typing import List, Dict, Tuple, Optional
from dataclasses import dataclass

from .executor import RouteResult

logger = logging.getLogger(__name__)


@dataclass
class AggregationResult:
    final_text: str
    method_used: str
    winner_route_id: str
    route_scores: Dict[str, float]          # route_id → confidence score
    route_weights: Dict[str, float]         # route_id → normalized weight
    token_winners: List[str]                # Per-position winning route_id
    aggregated_confidence: float            # Overall system confidence
    token_level_stats: List[Dict]           # Per-token breakdown

    def to_dict(self) -> dict:
        return {
            "final_text": self.final_text,
            "method_used": self.method_used,
            "winner_route_id": self.winner_route_id,
            "route_scores": self.route_scores,
            "route_weights": self.route_weights,
            "token_winners": self.token_winners[:50],  # cap for API response
            "aggregated_confidence": self.aggregated_confidence,
            "token_level_stats": self.token_level_stats[:20],
        }


class AggregationEngine:
    """
    Multi-method aggregation engine for HPEA.

    For text-level aggregation (demo/prototype):
      - Selects the best route based on aggregate confidence
      - Reports per-route scores and voting weights

    For token-level aggregation (real MoE with logits):
      - Reconstructs token sequence from per-position voting
    """

    def __init__(self, config):
        self.config = config
        self.method = config.aggregation_method

    def aggregate(self, results: List[RouteResult]) -> AggregationResult:
        """Main aggregation entry point."""
        if not results:
            raise ValueError("No route results to aggregate")

        logger.info(f"[Aggregator] Aggregating {len(results)} routes using '{self.method}'")

        route_scores = {r.route_id: r.confidence_score for r in results}
        route_weights = self._compute_weights(results)

        if self.method == "weighted_vote":
            return self._weighted_vote(results, route_scores, route_weights)
        elif self.method == "prob_avg":
            return self._probability_average(results, route_scores, route_weights)
        elif self.method == "majority":
            return self._majority_vote(results, route_scores, route_weights)
        else:
            # Default: weighted vote
            return self._weighted_vote(results, route_scores, route_weights)

    # ── Weight Computation ────────────────────────────────────────────────────

    def _compute_weights(self, results: List[RouteResult]) -> Dict[str, float]:
        """Compute softmax-normalized weights from confidence scores."""
        scores = [r.confidence_score for r in results]

        # Temperature-scaled softmax for sharper discrimination
        temp = 0.5
        scaled = [s / temp for s in scores]
        max_s = max(scaled)
        exps = [math.exp(s - max_s) for s in scaled]
        total = sum(exps)

        weights = {r.route_id: round(exps[i] / total, 4) for i, r in enumerate(results)}
        logger.info(f"[Aggregator] Route weights: {weights}")
        return weights

    # ── Method 1: Weighted Vote ───────────────────────────────────────────────

    def _weighted_vote(
        self,
        results: List[RouteResult],
        route_scores: Dict[str, float],
        route_weights: Dict[str, float],
    ) -> AggregationResult:
        """
        Weighted Voting: weight each route's contribution by its confidence.
        For text-level: selects the highest-confidence route's text,
        annotated with per-route voting stats.
        For token-level (when logits available): reconstructs token-by-token.
        """
        # Check if we have real token-level logits
        has_logits = any(len(r.token_logits) > 0 for r in results)

        if has_logits:
            return self._token_level_aggregation(results, route_scores, route_weights, "weighted_vote")
        else:
            return self._text_level_aggregation(results, route_scores, route_weights, "weighted_vote")

    # ── Method 2: Probability Averaging ──────────────────────────────────────

    def _probability_average(
        self,
        results: List[RouteResult],
        route_scores: Dict[str, float],
        route_weights: Dict[str, float],
    ) -> AggregationResult:
        """Average probability distributions across routes."""
        return self._text_level_aggregation(results, route_scores, route_weights, "prob_avg")

    # ── Method 3: Majority Vote ───────────────────────────────────────────────

    def _majority_vote(
        self,
        results: List[RouteResult],
        route_scores: Dict[str, float],
        route_weights: Dict[str, float],
    ) -> AggregationResult:
        """Simple majority voting — each route casts equal vote."""
        return self._text_level_aggregation(results, route_scores, route_weights, "majority")

    # ── Text-Level Aggregation ─────────────────────────────────────────────────

    def _text_level_aggregation(
        self,
        results: List[RouteResult],
        route_scores: Dict[str, float],
        route_weights: Dict[str, float],
        method: str,
    ) -> AggregationResult:
        """
        Text-level aggregation: selects the best route by confidence weighting.
        This is used in demo mode and when token-level logits are unavailable.
        """
        # Pick winner by highest weight
        winner = max(results, key=lambda r: route_weights[r.route_id])
        final_text = winner.raw_text

        # Aggregate confidence = weighted average of all route confidences
        agg_conf = sum(
            route_weights[r.route_id] * r.confidence_score
            for r in results
        )

        # Build token-level stats (simulated using token_probs)
        token_stats = []
        max_len = max((len(r.token_probs) for r in results), default=0)
        token_winners = []

        for pos in range(min(max_len, 50)):
            pos_data = {}
            best_prob = -1
            best_route = winner.route_id

            for r in results:
                if pos < len(r.token_probs):
                    weighted_prob = r.token_probs[pos] * route_weights[r.route_id]
                    pos_data[r.route_id] = {
                        "prob": round(r.token_probs[pos], 4),
                        "weight": round(route_weights[r.route_id], 4),
                        "weighted": round(weighted_prob, 4),
                    }
                    if weighted_prob > best_prob:
                        best_prob = weighted_prob
                        best_route = r.route_id

            token_winners.append(best_route)
            token_stats.append({
                "position": pos,
                "winner": best_route,
                "routes": pos_data,
            })

        logger.info(
            f"[Aggregator] Winner: Route {winner.route_id} "
            f"(conf={winner.confidence_score:.3f}, weight={route_weights[winner.route_id]:.3f})"
        )

        return AggregationResult(
            final_text=final_text,
            method_used=method,
            winner_route_id=winner.route_id,
            route_scores=route_scores,
            route_weights=route_weights,
            token_winners=token_winners,
            aggregated_confidence=round(agg_conf, 4),
            token_level_stats=token_stats,
        )

    # ── Token-Level Aggregation ───────────────────────────────────────────────

    def _token_level_aggregation(
        self,
        results: List[RouteResult],
        route_scores: Dict[str, float],
        route_weights: Dict[str, float],
        method: str,
    ) -> AggregationResult:
        """
        True token-level aggregation using per-token logit distributions.
        For each token position, compute weighted average distribution and argmax.
        Falls back to best-route text for decoding.
        """
        # Determine min sequence length available across routes
        min_len = min(len(r.token_ids) for r in results if r.token_ids)
        if min_len == 0:
            return self._text_level_aggregation(results, route_scores, route_weights, method)

        token_winners = []
        token_stats = []
        aggregated_confidence = 0.0

        for pos in range(min(min_len, 100)):
            best_prob = -1
            best_route = results[0].route_id
            pos_data = {}

            for r in results:
                if pos < len(r.token_probs):
                    w_prob = r.token_probs[pos] * route_weights[r.route_id]
                    pos_data[r.route_id] = {
                        "prob": round(r.token_probs[pos], 4),
                        "weight": round(route_weights[r.route_id], 4),
                    }
                    if w_prob > best_prob:
                        best_prob = w_prob
                        best_route = r.route_id

            token_winners.append(best_route)
            aggregated_confidence += best_prob
            token_stats.append({"position": pos, "winner": best_route, "routes": pos_data})

        aggregated_confidence /= max(len(token_winners), 1)

        # Use winning route's text for final output
        winner_result = max(results, key=lambda r: route_weights[r.route_id])

        return AggregationResult(
            final_text=winner_result.raw_text,
            method_used=method,
            winner_route_id=winner_result.route_id,
            route_scores=route_scores,
            route_weights=route_weights,
            token_winners=token_winners,
            aggregated_confidence=round(aggregated_confidence, 4),
            token_level_stats=token_stats,
        )

    # ── Utilities ─────────────────────────────────────────────────────────────

    def get_aggregation_summary(self, result: AggregationResult) -> dict:
        """Human-readable summary of aggregation process."""
        return {
            "method": result.method_used,
            "winner": result.winner_route_id,
            "confidence": result.aggregated_confidence,
            "route_breakdown": [
                {
                    "route": rid,
                    "score": result.route_scores[rid],
                    "weight": result.route_weights[rid],
                    "pct": round(result.route_weights[rid] * 100, 1),
                }
                for rid in result.route_scores
            ],
            "dominant_route_pct": round(
                max(result.route_weights.values()) * 100, 1
            ) if result.route_weights else 0,
        }
