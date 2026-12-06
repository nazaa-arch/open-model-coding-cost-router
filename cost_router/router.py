"""Prompt complexity classifier, BYOM routing engine, and cost-savings ledger."""

from __future__ import annotations

import math
import re
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


COMPLEX_SIGNALS = (
    "architecture",
    "distributed",
    "concurrency",
    "deadlock",
    "race condition",
    "security",
    "vulnerability",
    "cryptography",
    "zero-trust",
    "multi-file",
    "refactor",
    "migration",
    "compiler",
    "kernel",
    "memory leak",
    "performance bottleneck",
)

ROUTINE_SIGNALS = (
    "docstring",
    "comment",
    "boilerplate",
    "unit test",
    "format",
    "rename",
    "regex",
    "type annotation",
    "getter",
    "setter",
    "readme",
    "crud",
    "json schema",
)


def estimate_tokens(text: str) -> int:
    """Rough token estimate (~4 chars per token, minimum 1 for non-empty)."""
    stripped = text.strip()
    if not stripped:
        return 0
    return max(1, math.ceil(len(stripped) / 4))


@dataclass(frozen=True)
class ModelTier:
    """Model tier definition with per-1M token pricing in USD."""

    name: str
    provider: str  # "self-hosted" | "frontier-api"
    tier: str  # "open_small" | "open_medium" | "frontier"
    input_usd_per_1m: float
    output_usd_per_1m: float
    endpoint: str


DEFAULT_TIERS: Dict[str, ModelTier] = {
    "open_small": ModelTier(
        name="qwen2.5-coder-7b-instruct",
        provider="self-hosted",
        tier="open_small",
        input_usd_per_1m=0.05,
        output_usd_per_1m=0.10,
        endpoint="http://localhost:11434/v1/chat/completions",
    ),
    "open_medium": ModelTier(
        name="deepseek-coder-v2-32b",
        provider="self-hosted",
        tier="open_medium",
        input_usd_per_1m=0.18,
        output_usd_per_1m=0.36,
        endpoint="http://localhost:8000/v1/chat/completions",
    ),
    "frontier": ModelTier(
        name="frontier-coder-pro",
        provider="frontier-api",
        tier="frontier",
        input_usd_per_1m=3.00,
        output_usd_per_1m=15.00,
        endpoint="https://api.frontier-provider.example/v1/chat/completions",
    ),
}


@dataclass
class ClassificationResult:
    complexity_score: float
    recommended_tier: str
    estimated_input_tokens: int
    matched_complex_signals: List[str]
    matched_routine_signals: List[str]
    file_reference_count: int


def classify_prompt(prompt: str, file_count: int = 0) -> ClassificationResult:
    """Classify coding prompt complexity into open_small, open_medium, or frontier."""
    lower = prompt.lower()
    tokens = estimate_tokens(prompt)
    matched_complex = [sig for sig in COMPLEX_SIGNALS if sig in lower]
    matched_routine = [sig for sig in ROUTINE_SIGNALS if sig in lower]
    detected_files = len(re.findall(r"[\w/-]+\.(?:py|ts|tsx|js|go|rs|java|cpp|sql)\b", prompt))
    total_files = max(file_count, detected_files)

    score = 0.0
    score += len(matched_complex) * 2.5
    score -= len(matched_routine) * 1.25
    if total_files >= 3:
        score += 3.0
    elif total_files == 2:
        score += 1.5
    if tokens >= 1500:
        score += 3.0
    elif tokens >= 500:
        score += 1.5

    if score >= 4.5:
        tier = "frontier"
    elif score >= 1.5:
        tier = "open_medium"
    else:
        tier = "open_small"

    return ClassificationResult(
        complexity_score=round(score, 2),
        recommended_tier=tier,
        estimated_input_tokens=tokens,
        matched_complex_signals=matched_complex,
        matched_routine_signals=matched_routine,
        file_reference_count=total_files,
    )


@dataclass
class RouteDecision:
    tier: str
    model: ModelTier
    classification: ClassificationResult
    estimated_output_tokens: int
    routed_cost_usd: float
    frontier_baseline_usd: float
    saved_usd: float

    def to_dict(self) -> Dict[str, Any]:
        return {
            "tier": self.tier,
            "model": self.model.name,
            "provider": self.model.provider,
            "endpoint": self.model.endpoint,
            "complexity_score": self.classification.complexity_score,
            "estimated_input_tokens": self.classification.estimated_input_tokens,
            "estimated_output_tokens": self.estimated_output_tokens,
            "routed_cost_usd": round(self.routed_cost_usd, 6),
            "frontier_baseline_usd": round(self.frontier_baseline_usd, 6),
            "saved_usd": round(self.saved_usd, 6),
            "matched_complex_signals": self.classification.matched_complex_signals,
            "matched_routine_signals": self.classification.matched_routine_signals,
        }


@dataclass
class CostLedger:
    """Tracks cumulative spend and savings across routed coding prompts."""

    total_requests: int = 0
    requests_by_tier: Dict[str, int] = field(default_factory=lambda: {"open_small": 0, "open_medium": 0, "frontier": 0})
    total_routed_usd: float = 0.0
    total_frontier_baseline_usd: float = 0.0

    def record(self, decision: RouteDecision) -> None:
        self.total_requests += 1
        self.requests_by_tier[decision.tier] = self.requests_by_tier.get(decision.tier, 0) + 1
        self.total_routed_usd += decision.routed_cost_usd
        self.total_frontier_baseline_usd += decision.frontier_baseline_usd

    @property
    def total_saved_usd(self) -> float:
        return max(0.0, self.total_frontier_baseline_usd - self.total_routed_usd)

    @property
    def savings_pct(self) -> float:
        if self.total_frontier_baseline_usd <= 0:
            return 0.0
        return (self.total_saved_usd / self.total_frontier_baseline_usd) * 100.0

    def summary(self) -> Dict[str, Any]:
        return {
            "total_requests": self.total_requests,
            "requests_by_tier": dict(self.requests_by_tier),
            "total_routed_usd": round(self.total_routed_usd, 6),
            "total_frontier_baseline_usd": round(self.total_frontier_baseline_usd, 6),
            "total_saved_usd": round(self.total_saved_usd, 6),
            "savings_pct": round(self.savings_pct, 2),
        }


class CodingCostRouter:
    """Routes coding prompts between self-hosted open models and frontier APIs."""

    def __init__(self, tiers: Optional[Dict[str, ModelTier]] = None) -> None:
        self.tiers = dict(tiers or DEFAULT_TIERS)
        self.ledger = CostLedger()

    @staticmethod
    def _calc_cost(model: ModelTier, in_tokens: int, out_tokens: int) -> float:
        return (in_tokens / 1_000_000.0) * model.input_usd_per_1m + (
            out_tokens / 1_000_000.0
        ) * model.output_usd_per_1m

    def route(
        self,
        prompt: str,
        expected_output_tokens: int = 400,
        file_count: int = 0,
        force_tier: Optional[str] = None,
    ) -> RouteDecision:
        classification = classify_prompt(prompt, file_count=file_count)
        chosen_tier = force_tier if force_tier in self.tiers else classification.recommended_tier
        model = self.tiers[chosen_tier]
        frontier = self.tiers["frontier"]

        routed_cost = self._calc_cost(model, classification.estimated_input_tokens, expected_output_tokens)
        baseline_cost = self._calc_cost(frontier, classification.estimated_input_tokens, expected_output_tokens)
        saved = max(0.0, baseline_cost - routed_cost)

        decision = RouteDecision(
            tier=chosen_tier,
            model=model,
            classification=classification,
            estimated_output_tokens=expected_output_tokens,
            routed_cost_usd=routed_cost,
            frontier_baseline_usd=baseline_cost,
            saved_usd=saved,
        )
        self.ledger.record(decision)
        return decision
