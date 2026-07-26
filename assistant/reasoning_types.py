from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class ReasoningType(str, Enum):
    """
    Strategi penalaran yang didukung Expert Reasoning.
    """

    DEFINITION = "definition"
    COMPARISON = "comparison"
    CAUSE_EFFECT = "cause_effect"
    RECOMMENDATION = "recommendation"
    WORKFLOW = "workflow"
    MULTI_EVIDENCE = "multi_evidence"
    DECISION_JUSTIFICATION = "decision_justification"
    GENERAL = "general"


@dataclass(slots=True)
class Evidence:
    """
    Satu bukti yang digunakan dalam proses reasoning.
    """

    source: str
    category: str
    content: str
    score: float = 0.0
    metadata: dict[str, Any] = field(
        default_factory=dict
    )

    def to_dict(self) -> dict[str, Any]:
        return {
            "source": self.source,
            "category": self.category,
            "content": self.content,
            "score": self.score,
            "metadata": self.metadata,
        }


@dataclass(slots=True)
class ReasoningContext:
    """
    Input lengkap untuk Expert Reasoning.

    Struktur ini nantinya dapat diperluas pada:
    - Phase 6: conversation_context
    - Phase 7: live_data
    - Phase 8: explanation_data
    - Phase 9: decision_data
    """

    question: str
    intent: str = "general"
    response_type: str = "general"
    answer_mode: str = "local"

    knowledges: list[dict[str, Any]] = field(
        default_factory=list
    )

    ranking: list[dict[str, Any]] = field(
        default_factory=list
    )

    recommendations: list[str] = field(
        default_factory=list
    )

    risks: list[str] = field(
        default_factory=list
    )

    local_answer: str = ""
    llm_answer: str = ""
    confidence: float = 0.0

    conversation_context: dict[str, Any] = field(
        default_factory=dict
    )

    live_data: dict[str, Any] = field(
        default_factory=dict
    )

    metadata: dict[str, Any] = field(
        default_factory=dict
    )


@dataclass(slots=True)
class ReasoningResult:
    """
    Output final dari Expert Reasoning.
    """

    answer: str
    reasoning_type: ReasoningType
    reasoning_steps: list[str] = field(
        default_factory=list
    )

    evidence: list[Evidence] = field(
        default_factory=list
    )

    confidence: float = 0.0

    recommendations: list[str] = field(
        default_factory=list
    )

    risks: list[str] = field(
        default_factory=list
    )

    explanation_type: str = "general"
    metadata: dict[str, Any] = field(
        default_factory=dict
    )

    def to_dict(self) -> dict[str, Any]:
        return {
            "answer": self.answer,
            "reasoning_type": self.reasoning_type.value,
            "reasoning_steps": self.reasoning_steps,
            "evidence": [
                item.to_dict()
                for item in self.evidence
            ],
            "confidence": self.confidence,
            "recommendations": self.recommendations,
            "risks": self.risks,
            "explanation_type": self.explanation_type,
            "metadata": self.metadata,
        }