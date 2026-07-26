"""
explainability_builder.py

Transforms an internal `ExpertReasoningTrace` into a public,
dashboard-safe `ExplainabilitySnapshot`.

This module is the single boundary between reasoning internals
(matched rule names, matched patterns, raw evidence metadata, strategy
reasons) and anything that may reach a user or a dashboard. Nothing
downstream of `ExplainabilityBuilder.build()` should ever need to
inspect `ExpertReasoningTrace` directly.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from .explainability_contract import (
    ExplainabilityEvidenceItem,
    ExplainabilityEvidenceSummary,
    ExplainabilitySnapshot,
)
from .evidence_builder import EvidencePackage
from .reasoning_trace import ExpertReasoningTrace
from .reasoning_types import ReasoningContext


_BASIS_RESPONSE_TYPE = "response_type"
_BASIS_INTENT = "intent"
_BASIS_LANGUAGE_RULE = "language_rule"
_BASIS_FALLBACK = "fallback"


class ExplainabilityBuilder:
    """
    Builds `ExplainabilitySnapshot` instances from reasoning traces.
    """

    def build(
        self,
        trace: ExpertReasoningTrace,
        *,
        context: ReasoningContext | None = None,
        sufficiency: dict[str, Any] | None = None,
        confidence: float | None = None,
        now: datetime | None = None,
    ) -> ExplainabilitySnapshot:
        """
        Build a safe explainability snapshot for one reasoning execution.

        `context` and `sufficiency` are optional: they are produced
        outside `ExpertReasoner` (in `EcoRouteAssistant.ask()`), so this
        builder must work standalone with only a trace.

        `confidence`, if given, overrides `trace.result.confidence`.
        `ReasoningContext.confidence` is always 0.0 by the time
        `ExpertReasoner.reason()` runs (`EcoRouteAssistant` only knows
        the real, sufficiency-derived confidence afterwards), so
        `trace.result.confidence` alone is never meaningful for a real
        turn — callers with the resolved value should pass it here.
        """

        if not isinstance(trace, ExpertReasoningTrace):
            raise TypeError(
                "trace must be an ExpertReasoningTrace."
            )

        generated_at = now or datetime.now(timezone.utc)

        resolved_confidence = (
            trace.result.confidence
            if confidence is None
            else confidence
        )

        return ExplainabilitySnapshot(
            reasoning_type=trace.result.reasoning_type.value,
            confidence=self._clamp_confidence(
                resolved_confidence
            ),
            selection_basis=self._resolve_selection_basis(
                trace.strategy.matched_rule
            ),
            reasoning_summary=tuple(
                str(step).strip()
                for step in trace.result.reasoning_steps
                if str(step).strip()
            ),
            evidence=self._build_evidence_summary(
                trace.evidence
            ),
            recommendations=tuple(
                str(item).strip()
                for item in trace.result.recommendations
                if str(item).strip()
            ),
            risks=tuple(
                str(item).strip()
                for item in trace.result.risks
                if str(item).strip()
            ),
            decision=self._extract_decision(sufficiency),
            sufficiency_reasons=self._extract_sufficiency_reasons(
                sufficiency
            ),
            live_data_status=self._extract_live_data_status(
                context
            ),
            memory_used=self._extract_memory_used(context),
            generated_at=generated_at.isoformat(),
        )

    # ==========================================================
    # EVIDENCE
    # ==========================================================

    def _build_evidence_summary(
        self,
        evidence_package: EvidencePackage,
    ) -> ExplainabilityEvidenceSummary:
        items = tuple(
            ExplainabilityEvidenceItem(
                content=item.content,
                source=item.source,
                support_type=(
                    item.support_type.value
                    if hasattr(item.support_type, "value")
                    else str(item.support_type)
                ),
                confidence=round(float(item.confidence), 4),
                rank=item.rank,
                corroboration_count=item.corroboration_count,
                has_conflicts=bool(item.conflicts_with),
            )
            for item in evidence_package.items
        )

        sources = tuple(
            dict.fromkeys(
                item.source for item in evidence_package.items
            )
        )

        return ExplainabilityEvidenceSummary(
            total_evidence=evidence_package.evidence_count,
            overall_confidence=evidence_package.overall_confidence,
            coverage=evidence_package.coverage,
            sources=sources,
            items=items,
        )

    # ==========================================================
    # STRATEGY
    # ==========================================================

    def _resolve_selection_basis(
        self,
        matched_rule: str | None,
    ) -> str:
        """
        Map the internal `matched_rule` sentinel to a safe, generic
        classification. Never returns the actual rule name.
        """

        if matched_rule is None:
            return _BASIS_FALLBACK

        if matched_rule == _BASIS_RESPONSE_TYPE:
            return _BASIS_RESPONSE_TYPE

        if matched_rule == _BASIS_INTENT:
            return _BASIS_INTENT

        return _BASIS_LANGUAGE_RULE

    def _clamp_confidence(self, value: Any) -> float:
        try:
            confidence = float(value)
        except (TypeError, ValueError):
            return 0.0

        confidence = max(0.0, confidence)
        confidence = min(1.0, confidence)

        return confidence

    # ==========================================================
    # SUFFICIENCY (optional, produced outside ExpertReasoner)
    # ==========================================================

    def _extract_decision(
        self,
        sufficiency: dict[str, Any] | None,
    ) -> str | None:
        if not isinstance(sufficiency, dict):
            return None

        decision = sufficiency.get("decision")

        if not decision:
            return None

        return str(decision).strip() or None

    def _extract_sufficiency_reasons(
        self,
        sufficiency: dict[str, Any] | None,
    ) -> tuple[str, ...]:
        if not isinstance(sufficiency, dict):
            return ()

        reasons = sufficiency.get("reasons", [])

        if not isinstance(reasons, list):
            return ()

        return tuple(
            str(reason).strip()
            for reason in reasons
            if str(reason).strip()
        )

    # ==========================================================
    # CONTEXT (optional, live-data status + memory-used flag only)
    # ==========================================================

    def _extract_live_data_status(
        self,
        context: ReasoningContext | None,
    ) -> str | None:
        if context is None:
            return None

        live_data = context.live_data

        if not isinstance(live_data, dict) or not live_data:
            return None

        metadata = live_data.get("metadata", {})

        if not isinstance(metadata, dict):
            return None

        status = metadata.get("status")

        if not status:
            return None

        return str(status).strip() or None

    def _extract_memory_used(
        self,
        context: ReasoningContext | None,
    ) -> bool:
        if context is None:
            return False

        return bool(context.conversation_context)


explainability_builder = ExplainabilityBuilder()


def build_explainability_snapshot(
    trace: ExpertReasoningTrace,
    *,
    context: ReasoningContext | None = None,
    sufficiency: dict[str, Any] | None = None,
    confidence: float | None = None,
    now: datetime | None = None,
) -> ExplainabilitySnapshot:
    """
    Public convenience function.
    """

    return explainability_builder.build(
        trace,
        context=context,
        sufficiency=sufficiency,
        confidence=confidence,
        now=now,
    )


__all__ = [
    "ExplainabilityBuilder",
    "build_explainability_snapshot",
]
