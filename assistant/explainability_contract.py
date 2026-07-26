"""
explainability_contract.py

Public, dashboard-safe explanation shapes for one reasoning execution.

These dataclasses are the ONLY explainability shapes allowed to leave the
reasoning pipeline. They intentionally exclude anything that belongs to
internal debugging: rule names, matched patterns, raw metadata dicts,
prompts, tracebacks, and conversation memory content. See
`ExplainabilityBuilder` (explainability_builder.py) for how these are
populated from an `ExpertReasoningTrace`.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(slots=True, frozen=True)
class ExplainabilityEvidenceItem:
    """
    One evidence item, safe for external display.

    Deliberately omits `EvidenceItem.metadata` (arbitrary, unvetted content)
    and the raw `conflicts_with` index list — only `has_conflicts` survives.
    """

    content: str
    source: str
    support_type: str
    confidence: float
    rank: int
    corroboration_count: int
    has_conflicts: bool

    def to_dict(self) -> dict[str, Any]:
        return {
            "content": self.content,
            "source": self.source,
            "support_type": self.support_type,
            "confidence": self.confidence,
            "rank": self.rank,
            "corroboration_count": self.corroboration_count,
            "has_conflicts": self.has_conflicts,
        }


@dataclass(slots=True, frozen=True)
class ExplainabilityEvidenceSummary:
    """
    Aggregate evidence-coverage picture for one answer.
    """

    total_evidence: int
    overall_confidence: float
    coverage: float
    sources: tuple[str, ...] = field(default_factory=tuple)
    items: tuple[ExplainabilityEvidenceItem, ...] = field(
        default_factory=tuple
    )

    def to_dict(self) -> dict[str, Any]:
        return {
            "total_evidence": self.total_evidence,
            "overall_confidence": round(self.overall_confidence, 4),
            "coverage": round(self.coverage, 4),
            "sources": list(self.sources),
            "items": [item.to_dict() for item in self.items],
        }


@dataclass(slots=True, frozen=True)
class ExplainabilitySnapshot:
    """
    Public explanation of a single reasoning execution.

    Intended usage (Phase 8.4): `response["explainability"] = snapshot.to_dict()`.

    `selection_basis` deliberately replaces the internal `matched_rule`
    string: it says *what kind* of signal picked the reasoning strategy
    ("language_rule" | "response_type" | "intent" | "fallback") without
    naming the specific rule or the text pattern that matched it.
    """

    reasoning_type: str
    confidence: float
    selection_basis: str
    reasoning_summary: tuple[str, ...] = field(default_factory=tuple)
    evidence: ExplainabilityEvidenceSummary = field(
        default_factory=lambda: ExplainabilityEvidenceSummary(
            total_evidence=0,
            overall_confidence=0.0,
            coverage=0.0,
        )
    )
    recommendations: tuple[str, ...] = field(default_factory=tuple)
    risks: tuple[str, ...] = field(default_factory=tuple)
    decision: str | None = None
    sufficiency_reasons: tuple[str, ...] = field(default_factory=tuple)
    live_data_status: str | None = None
    memory_used: bool = False
    generated_at: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "reasoning_type": self.reasoning_type,
            "confidence": self.confidence,
            "selection_basis": self.selection_basis,
            "reasoning_summary": list(self.reasoning_summary),
            "evidence": self.evidence.to_dict(),
            "recommendations": list(self.recommendations),
            "risks": list(self.risks),
            "decision": self.decision,
            "sufficiency_reasons": list(self.sufficiency_reasons),
            "live_data_status": self.live_data_status,
            "memory_used": self.memory_used,
            "generated_at": self.generated_at,
        }


__all__ = [
    "ExplainabilityEvidenceItem",
    "ExplainabilityEvidenceSummary",
    "ExplainabilitySnapshot",
]
