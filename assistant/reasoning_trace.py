"""
reasoning_trace.py

Structured trace object for the expert reasoning pipeline.

This module stores internal reasoning information for debugging,
observability, audit, and explainability without mixing pipeline
details into ReasoningResult.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from .evidence_builder import EvidencePackage
from .reasoning_strategy import StrategyDecision
from .reasoning_types import ReasoningResult


@dataclass(slots=True)
class ExpertReasoningTrace:
    """
    Complete trace of one expert reasoning execution.

    Attributes:
        strategy:
            Strategy decision selected for the request.

        evidence:
            Evidence package constructed from ReasoningContext.

        result:
            Final result produced by ReasoningEngine.
    """

    strategy: StrategyDecision
    evidence: EvidencePackage
    result: ReasoningResult

    def to_dict(self) -> dict[str, Any]:
        """
        Convert the complete reasoning trace into a dictionary.

        Returns:
            Dictionary containing strategy, evidence, and result data.
        """

        return {
            "strategy": self._serialize_strategy(),
            "evidence": self._serialize_evidence(),
            "result": self._serialize_result(),
        }

    def _serialize_strategy(self) -> dict[str, Any]:
        """
        Serialize the strategy decision.
        """

        return self.strategy.to_dict()

    def _serialize_evidence(self) -> dict[str, Any]:
        """
        Serialize the evidence package.
        """

        return self.evidence.to_dict()

    def _serialize_result(self) -> dict[str, Any]:
        """
        Serialize the reasoning result safely.
        """

        if hasattr(self.result, "to_dict"):
            serialized = self.result.to_dict()

            if isinstance(serialized, dict):
                return serialized

        return {
            "answer": self.result.answer,
            "reasoning_type": self.result.reasoning_type.value,
            "reasoning_steps": list(self.result.reasoning_steps),
            "confidence": self.result.confidence,
            "recommendations": list(self.result.recommendations),
            "risks": list(self.result.risks),
        }


__all__ = [
    "ExpertReasoningTrace",
]