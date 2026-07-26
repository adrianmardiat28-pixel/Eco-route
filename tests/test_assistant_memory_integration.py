from datetime import datetime, timedelta, timezone
from unittest.mock import Mock, patch

from assistant.assistant import EcoRouteAssistant
from assistant.memory.context import (
    ConversationContextBuilder,
)
from assistant.memory.domain.conversation_turn import (
    ConversationRole,
)
from assistant.memory.manager import (
    MemoryManager,
)
from assistant.memory.store import (
    InMemoryConversationStore,
)
from assistant.reasoning_types import (
    ReasoningResult,
    ReasoningType,
)


UTC_PLUS_7 = timezone(
    timedelta(hours=7)
)


def make_clock():
    values = iter(
        [
            datetime(
                2026,
                7,
                25,
                10,
                0,
                tzinfo=UTC_PLUS_7,
            ),
            datetime(
                2026,
                7,
                25,
                10,
                1,
                tzinfo=UTC_PLUS_7,
            ),
            datetime(
                2026,
                7,
                25,
                10,
                2,
                tzinfo=UTC_PLUS_7,
            ),
            datetime(
                2026,
                7,
                25,
                10,
                3,
                tzinfo=UTC_PLUS_7,
            ),
            datetime(
                2026,
                7,
                25,
                10,
                4,
                tzinfo=UTC_PLUS_7,
            ),
            datetime(
                2026,
                7,
                25,
                10,
                5,
                tzinfo=UTC_PLUS_7,
            ),
        ]
    )

    return lambda: next(values)


def make_turn_id_factory():
    values = iter(
        [
            "TURN-001",
            "TURN-002",
            "TURN-003",
            "TURN-004",
        ]
    )

    return lambda: next(values)


def make_reasoner() -> Mock:
    reasoner = Mock()

    reasoner.reason.return_value = (
        ReasoningResult(
            answer="Jawaban expert.",
            reasoning_type=(
                ReasoningType.GENERAL
            ),
            confidence=0.9,
        )
    )

    return reasoner


def make_assistant(
    reasoner: Mock,
) -> EcoRouteAssistant:
    manager = MemoryManager(
        store=InMemoryConversationStore()
    )

    return EcoRouteAssistant(
        expert_reasoner=reasoner,
        memory_manager=manager,
        context_builder=(
            ConversationContextBuilder(
                max_recent_turns=8
            )
        ),
        clock=make_clock(),
        turn_id_factory=(
            make_turn_id_factory()
        ),
    )


def configure_local_pipeline(
    mock_retrieve: Mock,
    mock_recommendations: Mock,
    mock_sufficiency: Mock,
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
        "decision": "local",
        "confidence": 0.9,
        "reasons": [],
    }


@patch(
    "assistant.assistant."
    "evaluate_knowledge_sufficiency"
)
@patch(
    "assistant.assistant.build_recommendations"
)
@patch(
    "assistant.assistant.retrieve"
)
def test_memory_mode_creates_session_and_turns(
    mock_retrieve: Mock,
    mock_recommendations: Mock,
    mock_sufficiency: Mock,
) -> None:
    reasoner = make_reasoner()
    assistant = make_assistant(reasoner)

    configure_local_pipeline(
        mock_retrieve,
        mock_recommendations,
        mock_sufficiency,
    )

    result = assistant.ask(
        "Bagaimana optimasi rute?",
        conversation_id="CONVERSATION-001",
    )

    assert result["answer"] == "Jawaban expert."

    assert assistant.memory_manager is not None

    snapshot = (
        assistant.memory_manager.get_snapshot(
            "CONVERSATION-001"
        )
    )

    assert snapshot.turn_count == 2
    assert (
        snapshot.turns[0].role
        is ConversationRole.USER
    )
    assert (
        snapshot.turns[1].role
        is ConversationRole.ASSISTANT
    )
    assert (
        snapshot.turns[0].content
        == "Bagaimana optimasi rute?"
    )
    assert (
        snapshot.turns[1].content
        == "Jawaban expert."
    )


@patch(
    "assistant.assistant."
    "evaluate_knowledge_sufficiency"
)
@patch(
    "assistant.assistant.build_recommendations"
)
@patch(
    "assistant.assistant.retrieve"
)
def test_first_question_receives_empty_history(
    mock_retrieve: Mock,
    mock_recommendations: Mock,
    mock_sufficiency: Mock,
) -> None:
    reasoner = make_reasoner()
    assistant = make_assistant(reasoner)

    configure_local_pipeline(
        mock_retrieve,
        mock_recommendations,
        mock_sufficiency,
    )

    assistant.ask(
        "Pertanyaan pertama.",
        conversation_id="CONVERSATION-001",
    )

    context = (
        reasoner.reason.call_args.args[0]
    )

    assert (
        context.conversation_context[
            "recent_turns"
        ]
        == []
    )
    assert (
        context.conversation_context[
            "metadata"
        ]["memory_is_evidence"]
        is False
    )


@patch(
    "assistant.assistant."
    "evaluate_knowledge_sufficiency"
)
@patch(
    "assistant.assistant.build_recommendations"
)
@patch(
    "assistant.assistant.retrieve"
)
def test_second_question_receives_previous_exchange(
    mock_retrieve: Mock,
    mock_recommendations: Mock,
    mock_sufficiency: Mock,
) -> None:
    reasoner = make_reasoner()
    assistant = make_assistant(reasoner)

    configure_local_pipeline(
        mock_retrieve,
        mock_recommendations,
        mock_sufficiency,
    )

    assistant.ask(
        "Pertanyaan pertama.",
        conversation_id="CONVERSATION-001",
    )

    assistant.ask(
        "Pertanyaan kedua.",
        conversation_id="CONVERSATION-001",
    )

    context = (
        reasoner.reason.call_args.args[0]
    )

    recent_turns = (
        context.conversation_context[
            "recent_turns"
        ]
    )

    assert [
        item["content"]
        for item in recent_turns
    ] == [
        "Pertanyaan pertama.",
        "Jawaban expert.",
    ]

    assert (
        context.question
        == "Pertanyaan kedua."
    )


def test_empty_question_does_not_create_session() -> None:
    reasoner = make_reasoner()
    assistant = make_assistant(reasoner)

    result = assistant.ask(
        "   ",
        conversation_id="CONVERSATION-001",
    )

    assert result["answer_mode"] == "empty"
    assert assistant.memory_manager is not None

    assert (
        assistant.memory_manager.store.has_session(
            "CONVERSATION-001"
        )
        is False
    )


@patch(
    "assistant.assistant.retrieve"
)
def test_pipeline_error_keeps_only_user_turn(
    mock_retrieve: Mock,
) -> None:
    reasoner = make_reasoner()
    assistant = make_assistant(reasoner)

    mock_retrieve.side_effect = RuntimeError(
        "Retrieval gagal."
    )

    result = assistant.ask(
        "Pertanyaan valid.",
        conversation_id="CONVERSATION-001",
    )

    assert result["answer_mode"] == "error"
    assert assistant.memory_manager is not None

    snapshot = (
        assistant.memory_manager.get_snapshot(
            "CONVERSATION-001"
        )
    )

    assert snapshot.turn_count == 1
    assert (
        snapshot.turns[0].role
        is ConversationRole.USER
    )


def test_legacy_mode_does_not_require_memory() -> None:
    reasoner = make_reasoner()

    assistant = EcoRouteAssistant(
        expert_reasoner=reasoner,
    )

    assert assistant.memory_enabled is False
    assert assistant.memory_manager is None
    assert assistant.context_builder is None


def test_context_builder_without_manager_is_rejected() -> None:
    reasoner = make_reasoner()

    try:
        EcoRouteAssistant(
            expert_reasoner=reasoner,
            context_builder=(
                ConversationContextBuilder()
            ),
        )
    except ValueError as error:
        assert (
            "context_builder requires memory_manager"
            in str(error)
        )
    else:
        raise AssertionError(
            "Expected ValueError."
        )