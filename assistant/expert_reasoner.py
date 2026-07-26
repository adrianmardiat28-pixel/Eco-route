"""
expert_reasoner.py

High-level orchestrator for the expert reasoning pipeline.
"""

from __future__ import annotations

from .reasoning_engine import ReasoningEngine
from .reasoning_strategy import (
    StrategyDecision,
    select_reasoning_strategy,
)
from .evidence_builder import (
    EvidencePackage,
    build_evidence,
)
from .reasoning_types import (
    ReasoningContext,
    ReasoningResult,
    ReasoningType,
)
from .reasoning_trace import ExpertReasoningTrace

class ExpertReasoner:

    def __init__(
        self,
        reasoning_engine: ReasoningEngine | None = None,
    ) -> None:

        self._reasoning_engine = (
            reasoning_engine
            or ReasoningEngine()
        )

        self._last_trace: ExpertReasoningTrace | None = None

    @property
    def last_trace(
        self,
    ) -> ExpertReasoningTrace | None:
        """
        Return the trace from the most recent reasoning execution.
        """

        return self._last_trace
    
    def clear_trace(self) -> None:
        """
        Clear the most recent reasoning trace.
        """

        self._last_trace = None

    # ==========================================================
    # PUBLIC API
    # ==========================================================

    def reason(
        self,
        context: ReasoningContext,
    ) -> ReasoningResult:
        """
        Execute the complete reasoning pipeline.
        """

        decision = self._resolve_reasoning_type(
            context
        )

        evidence_package = self._build_evidence(
            context=context,
            reasoning_type=decision.reasoning_type,
        )

        result = self._execute_reasoning(
            context=context,
            reasoning_type=decision.reasoning_type,
            evidence_package=evidence_package,
        )

        self._last_trace = ExpertReasoningTrace(
            strategy=decision,
            evidence=evidence_package,
            result=result,
        )

        return result

    # ==========================================================
    # INTERNAL HELPERS
    # ==========================================================

    def _resolve_reasoning_type(
        self,
        context: ReasoningContext,
    ) -> StrategyDecision:
        """
        Select the best reasoning strategy.
        """

        return select_reasoning_strategy(
            context
        )

    def _apply_strategy_decision(
        self,
        context: ReasoningContext,
        decision: StrategyDecision,
    ) -> None:
        """
        Attach strategy information to the context.
        """

        context.confidence = max(
            context.confidence,
            decision.confidence,
        )

        metadata = dict(context.metadata)

        metadata["strategy"] = {
            "reasoning_type": decision.reasoning_type.value,
            "confidence": decision.confidence,
            "matched_rule": decision.matched_rule,
            "reasons": list(decision.reasons),
        }

        context.metadata = metadata

    def _build_evidence(
        self,
        context: ReasoningContext,
        reasoning_type: ReasoningType,
    ) -> EvidencePackage:
        """
        Build the evidence package.
        """

        return build_evidence(
            context=context,
            reasoning_type=reasoning_type,
        )

    def _execute_reasoning(
        self,
        context: ReasoningContext,
        reasoning_type: ReasoningType,
        evidence_package: EvidencePackage,
    ) -> ReasoningResult:
        """
        Execute the reasoning engine.
        """

        return self._reasoning_engine.reason(
            context=context,
            evidence_package=evidence_package,
            reasoning_type=reasoning_type,
        )