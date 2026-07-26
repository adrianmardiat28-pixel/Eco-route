import pytest

from assistant.expert_reasoner import ExpertReasoner
from assistant.reasoning_types import (
    ReasoningContext,
    ReasoningResult,
    ReasoningType,
)


def build_context() -> ReasoningContext:
    """
    Build a reusable ReasoningContext for testing.
    """

    return ReasoningContext(
        question="Apa itu XGBoost?",
        intent="definition",
        response_type="definition",
        answer_mode="expert",
        knowledges=[
            {
                "content": (
                    "XGBoost adalah algoritma machine learning "
                    "berbasis gradient boosting."
                ),
                "score": 0.95,
                "source": "knowledge_base",
            }
        ],
        ranking=[],
        recommendations=[],
        risks=[],
        local_answer="",
        llm_answer="",
        confidence=0.0,
        conversation_context=[],
        live_data=[],
        metadata={},
    )


def test_reason_returns_reasoning_result():
    """
    ExpertReasoner should return a ReasoningResult.
    """

    expert = ExpertReasoner()

    result = expert.reason(build_context())

    assert isinstance(result, ReasoningResult)


def test_last_trace_created():
    """
    A trace should be available after reasoning.
    """

    expert = ExpertReasoner()

    expert.reason(build_context())

    assert expert.last_trace is not None


def test_trace_contains_strategy():
    """
    Trace should contain a valid strategy decision.
    """

    expert = ExpertReasoner()

    expert.reason(build_context())

    trace = expert.last_trace

    assert trace is not None
    assert trace.strategy.reasoning_type == ReasoningType.DEFINITION


def test_trace_contains_evidence():
    """
    Trace should contain evidence items.
    """

    expert = ExpertReasoner()

    expert.reason(build_context())

    trace = expert.last_trace

    assert trace is not None
    assert trace.evidence.evidence_count > 0


def test_trace_result_matches_returned_result():
    """
    Trace.result should be identical to the returned result.
    """

    expert = ExpertReasoner()

    result = expert.reason(build_context())

    trace = expert.last_trace

    assert trace is not None
    assert trace.result is result


def test_clear_trace():
    """
    clear_trace() should remove the stored trace.
    """

    expert = ExpertReasoner()

    expert.reason(build_context())

    assert expert.last_trace is not None

    expert.clear_trace()

    assert expert.last_trace is None