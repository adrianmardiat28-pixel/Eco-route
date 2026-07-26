from unittest.mock import Mock, patch

import pytest

from assistant.assistant import EcoRouteAssistant
from assistant.reasoning_types import (
    ReasoningResult,
    ReasoningType,
)


@pytest.fixture
def reasoning_result() -> ReasoningResult:
    return ReasoningResult(
        answer="EcoRoute mengoptimalkan pengelolaan armada.",
        reasoning_type=ReasoningType.DEFINITION,
        reasoning_steps=[
            "Identifikasi konsep utama.",
            "Gunakan evidence yang tersedia.",
        ],
        evidence=[],
        confidence=0.85,
        recommendations=[
            "Gunakan hasil optimasi rute.",
        ],
        risks=[
            "Perhatikan kualitas data.",
        ],
        explanation_type="definition",
        metadata={},
    )


@pytest.fixture
def expert_reasoner(
    reasoning_result: ReasoningResult,
) -> Mock:
    reasoner = Mock()
    reasoner.reason.return_value = reasoning_result
    return reasoner


def test_empty_question_returns_empty_response(
    expert_reasoner: Mock,
) -> None:
    assistant = EcoRouteAssistant(
        expert_reasoner=expert_reasoner,
    )

    result = assistant.ask("   ")

    assert result["answer_mode"] == "empty"
    assert result["intent"] == "general"
    assert result["confidence"] == 0.0
    assert result["sources"] == []
    assert result["explainability"] == {
        "status": "unavailable",
    }

    expert_reasoner.reason.assert_not_called()


@patch(
    "assistant.assistant.evaluate_knowledge_sufficiency"
)
@patch(
    "assistant.assistant.build_recommendations"
)
@patch(
    "assistant.assistant.retrieve"
)
def test_local_response_uses_expert_reasoner(
    mock_retrieve: Mock,
    mock_recommendations: Mock,
    mock_sufficiency: Mock,
    expert_reasoner: Mock,
) -> None:
    mock_retrieve.return_value = {
        "knowledges": [
            {
                "title": "Optimasi Armada",
                "description": "Knowledge pengelolaan armada.",
            }
        ],
        "intent": "definition",
        "ranking": [
            {
                "score": 0.9,
            }
        ],
    }

    mock_recommendations.return_value = {
        "recommendations": [
            "Gunakan optimasi rute.",
        ],
        "risks": [
            "Data yang buruk menurunkan akurasi.",
        ],
    }

    mock_sufficiency.return_value = {
        "decision": "local",
        "confidence": 0.88,
        "reasons": [
            "Knowledge relevan tersedia.",
        ],
    }

    assistant = EcoRouteAssistant(
        expert_reasoner=expert_reasoner,
    )

    result = assistant.ask(
        "Apa itu optimasi armada?"
    )

    assert result["answer_mode"] == "expert_reasoning"
    assert result["intent"] == "definition"
    assert result["response_type"] == "definition"
    assert result["confidence"] == pytest.approx(0.88)
    assert result["sources"] == [
        "Optimasi Armada",
    ]
    assert result["reasoning_type"] == "definition"
    assert result["explainability"] == {
        "status": "unavailable",
    }

    expert_reasoner.reason.assert_called_once()

    context = expert_reasoner.reason.call_args.args[0]

    assert context.question == (
        "Apa itu optimasi armada?"
    )
    assert context.intent == "definition"
    assert context.recommendations == [
        "Gunakan optimasi rute.",
    ]


@patch(
    "assistant.assistant.evaluate_knowledge_sufficiency"
)
@patch(
    "assistant.assistant.build_recommendations"
)
@patch(
    "assistant.assistant.retrieve"
)
def test_out_of_domain_response(
    mock_retrieve: Mock,
    mock_recommendations: Mock,
    mock_sufficiency: Mock,
    expert_reasoner: Mock,
) -> None:
    mock_retrieve.return_value = {
        "knowledges": [],
        "intent": "general",
        "ranking": [],
    }

    mock_recommendations.return_value = {
        "recommendations": [],
        "risks": [],
    }

    mock_sufficiency.return_value = {
        "decision": "out_of_domain",
        "confidence": 0.0,
        "reasons": [
            "Pertanyaan berada di luar domain.",
        ],
    }

    assistant = EcoRouteAssistant(
        expert_reasoner=expert_reasoner,
    )

    result = assistant.ask(
        "Siapa juara liga sepak bola?"
    )

    assert result["answer_mode"] == "out_of_domain"
    assert result["intent"] == "out_of_domain"
    assert result["confidence"] == 0.0
    assert result["explainability"] == {
        "status": "unavailable",
    }


@patch(
    "assistant.assistant.generate_response"
)
@patch(
    "assistant.assistant.evaluate_knowledge_sufficiency"
)
@patch(
    "assistant.assistant.build_recommendations"
)
@patch(
    "assistant.assistant.retrieve"
)
def test_llm_fallback_response(
    mock_retrieve: Mock,
    mock_recommendations: Mock,
    mock_sufficiency: Mock,
    mock_generate_response: Mock,
    expert_reasoner: Mock,
) -> None:
    mock_retrieve.return_value = {
        "knowledges": [
            {
                "title": "Routing",
                "description": "Knowledge routing.",
            }
        ],
        "intent": "comparison",
        "ranking": [
            {
                "score": 0.4,
            }
        ],
    }

    mock_recommendations.return_value = {
        "recommendations": [],
        "risks": [],
    }

    mock_sufficiency.return_value = {
        "decision": "llm",
        "confidence": 0.45,
        "reasons": [
            "Knowledge lokal belum cukup.",
        ],
    }

    mock_generate_response.return_value = (
        "Jawaban sintesis dari LLM."
    )

    assistant = EcoRouteAssistant(
        expert_reasoner=expert_reasoner,
    )

    result = assistant.ask(
        "Bandingkan seluruh metode routing."
    )

    assert result["answer_mode"] == "llm_fallback"
    assert result["answer"] == (
        "Jawaban sintesis dari LLM."
    )
    assert result["confidence"] == pytest.approx(0.45)
    assert result["explainability"] == {
        "status": "unavailable",
    }

    mock_generate_response.assert_called_once()


@patch(
    "assistant.assistant.retrieve"
)
def test_exception_returns_error_response(
    mock_retrieve: Mock,
    expert_reasoner: Mock,
) -> None:
    mock_retrieve.side_effect = RuntimeError(
        "Retrieval gagal."
    )

    assistant = EcoRouteAssistant(
        expert_reasoner=expert_reasoner,
    )

    result = assistant.ask(
        "Jelaskan EcoRoute."
    )

    assert result["answer_mode"] == "error"
    assert result["intent"] == "error"
    assert result["confidence"] == 0.0
    assert "Retrieval gagal" in result["answer"]
    assert result["explainability"] == {
        "status": "unavailable",
    }


def test_confidence_is_clamped(
    expert_reasoner: Mock,
) -> None:
    assistant = EcoRouteAssistant(
        expert_reasoner=expert_reasoner,
    )

    assert assistant._normalize_confidence(-1) == 0.0
    assert assistant._normalize_confidence(0.5) == 0.5
    assert assistant._normalize_confidence(4) == 1.0
    assert assistant._normalize_confidence("invalid") == 0.0


def test_explainability_snapshot_is_attached_for_real_reasoning() -> None:
    """
    Using a real ExpertReasoner (no mocks) proves the builder is
    correctly wired end-to-end, not just safely falling back.
    """

    assistant = EcoRouteAssistant()

    result = assistant.ask("Apa itu XGBoost?")

    explainability = result["explainability"]

    assert "status" not in explainability
    assert isinstance(explainability["reasoning_type"], str)
    assert explainability["reasoning_type"] != ""

    # The panel's confidence must match what the rest of the response
    # already shows, not the always-0.0 ReasoningResult.confidence.
    assert explainability["confidence"] == pytest.approx(
        result["confidence"]
    )