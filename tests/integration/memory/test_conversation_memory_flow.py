from __future__ import annotations

from datetime import datetime, timedelta, timezone
from unittest.mock import Mock, patch

import pytest

from assistant.assistant import EcoRouteAssistant
from assistant.memory.context import (
    ConversationContextBuilder,
)
from assistant.memory.domain.assumption_set import (
    AssumptionCategory,
    AssumptionItem,
    AssumptionSet,
    AssumptionStatus,
)
from assistant.memory.domain.constraint_set import (
    ConstraintCategory,
    ConstraintItem,
    ConstraintSet,
    ConstraintStatus,
)
from assistant.memory.domain.conversation_session import (
    ConversationSessionStatus,
)
from assistant.memory.domain.conversation_turn import (
    ConversationRole,
)
from assistant.memory.domain.objective_set import (
    ObjectiveCategory,
    ObjectiveItem,
    ObjectiveSet,
    ObjectiveStatus,
)
from assistant.memory.domain.scenario_patch import (
    ScenarioPatch,
)
from assistant.memory.manager import (
    MemoryManager,
    SessionClosedError,
)
from assistant.memory.shared.patching import (
    PatchValue,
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


class DeterministicClock:
    def __init__(self) -> None:
        self._current = datetime(
            2026,
            7,
            25,
            10,
            0,
            tzinfo=UTC_PLUS_7,
        )

    def __call__(self) -> datetime:
        value = self._current

        self._current = (
            self._current
            + timedelta(minutes=1)
        )

        return value


class DeterministicTurnIdFactory:
    def __init__(self) -> None:
        self._value = 0

    def __call__(self) -> str:
        self._value += 1

        return (
            f"TURN-{self._value:03d}"
        )


class CapturingReasoner:
    def __init__(self) -> None:
        self.contexts = []

    def reason(
        self,
        context,
    ) -> ReasoningResult:
        self.contexts.append(context)

        return ReasoningResult(
            answer=(
                f"Jawaban untuk: "
                f"{context.question}"
            ),
            reasoning_type=(
                ReasoningType.GENERAL
            ),
            confidence=0.9,
        )


def make_system(
    *,
    max_recent_turns: int = 8,
) -> tuple[
    EcoRouteAssistant,
    MemoryManager,
    CapturingReasoner,
]:
    store = InMemoryConversationStore()

    manager = MemoryManager(
        store=store
    )

    reasoner = CapturingReasoner()

    assistant = EcoRouteAssistant(
        expert_reasoner=reasoner,
        memory_manager=manager,
        context_builder=(
            ConversationContextBuilder(
                max_recent_turns=(
                    max_recent_turns
                )
            )
        ),
        clock=DeterministicClock(),
        turn_id_factory=(
            DeterministicTurnIdFactory()
        ),
    )

    return (
        assistant,
        manager,
        reasoner,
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
def test_complete_multi_turn_conversation_flow(
    mock_retrieve: Mock,
    mock_recommendations: Mock,
    mock_sufficiency: Mock,
) -> None:
    (
        assistant,
        manager,
        reasoner,
    ) = make_system()

    configure_local_pipeline(
        mock_retrieve,
        mock_recommendations,
        mock_sufficiency,
    )

    first_result = assistant.ask(
        "Bagaimana rute pertama?",
        conversation_id="CONVERSATION-001",
    )

    second_result = assistant.ask(
        "Bagaimana jika armada terbatas?",
        conversation_id="CONVERSATION-001",
    )

    assert (
        first_result["answer"]
        == "Jawaban untuk: Bagaimana rute pertama?"
    )
    assert (
        second_result["answer"]
        == (
            "Jawaban untuk: "
            "Bagaimana jika armada terbatas?"
        )
    )

    assert len(reasoner.contexts) == 2

    first_context = reasoner.contexts[0]
    second_context = reasoner.contexts[1]

    assert (
        first_context.conversation_context[
            "recent_turns"
        ]
        == []
    )

    assert [
        item["content"]
        for item in (
            second_context
            .conversation_context[
                "recent_turns"
            ]
        )
    ] == [
        "Bagaimana rute pertama?",
        "Jawaban untuk: Bagaimana rute pertama?",
    ]

    snapshot = manager.get_snapshot(
        "CONVERSATION-001"
    )

    assert snapshot.turn_count == 4

    assert [
        turn.sequence_number
        for turn in snapshot.turns
    ] == [
        1,
        2,
        3,
        4,
    ]

    assert [
        turn.role
        for turn in snapshot.turns
    ] == [
        ConversationRole.USER,
        ConversationRole.ASSISTANT,
        ConversationRole.USER,
        ConversationRole.ASSISTANT,
    ]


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
def test_recent_turn_window_is_enforced(
    mock_retrieve: Mock,
    mock_recommendations: Mock,
    mock_sufficiency: Mock,
) -> None:
    (
        assistant,
        _manager,
        reasoner,
    ) = make_system(
        max_recent_turns=4
    )

    configure_local_pipeline(
        mock_retrieve,
        mock_recommendations,
        mock_sufficiency,
    )

    assistant.ask(
        "Pertanyaan 1",
        conversation_id="CONVERSATION-001",
    )
    assistant.ask(
        "Pertanyaan 2",
        conversation_id="CONVERSATION-001",
    )
    assistant.ask(
        "Pertanyaan 3",
        conversation_id="CONVERSATION-001",
    )
    assistant.ask(
        "Pertanyaan 4",
        conversation_id="CONVERSATION-001",
    )

    fourth_context = reasoner.contexts[3]

    recent_turns = (
        fourth_context.conversation_context[
            "recent_turns"
        ]
    )

    assert [
        item["content"]
        for item in recent_turns
    ] == [
        "Pertanyaan 2",
        "Jawaban untuk: Pertanyaan 2",
        "Pertanyaan 3",
        "Jawaban untuk: Pertanyaan 3",
    ]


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
def test_conversations_are_isolated(
    mock_retrieve: Mock,
    mock_recommendations: Mock,
    mock_sufficiency: Mock,
) -> None:
    (
        assistant,
        manager,
        reasoner,
    ) = make_system()

    configure_local_pipeline(
        mock_retrieve,
        mock_recommendations,
        mock_sufficiency,
    )

    assistant.ask(
        "Pertanyaan conversation A",
        conversation_id="CONVERSATION-A",
    )

    assistant.ask(
        "Pertanyaan conversation B",
        conversation_id="CONVERSATION-B",
    )

    context_b = reasoner.contexts[1]

    assert (
        context_b.conversation_context[
            "recent_turns"
        ]
        == []
    )

    snapshot_a = manager.get_snapshot(
        "CONVERSATION-A"
    )
    snapshot_b = manager.get_snapshot(
        "CONVERSATION-B"
    )

    assert [
        turn.content
        for turn in snapshot_a.turns
    ] == [
        "Pertanyaan conversation A",
        (
            "Jawaban untuk: "
            "Pertanyaan conversation A"
        ),
    ]

    assert [
        turn.content
        for turn in snapshot_b.turns
    ] == [
        "Pertanyaan conversation B",
        (
            "Jawaban untuk: "
            "Pertanyaan conversation B"
        ),
    ]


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
def test_closed_session_rejects_new_question(
    mock_retrieve: Mock,
    mock_recommendations: Mock,
    mock_sufficiency: Mock,
) -> None:
    (
        assistant,
        manager,
        _reasoner,
    ) = make_system()

    configure_local_pipeline(
        mock_retrieve,
        mock_recommendations,
        mock_sufficiency,
    )

    assistant.ask(
        "Pertanyaan pertama.",
        conversation_id="CONVERSATION-001",
    )

    manager.close_session(
        conversation_id="CONVERSATION-001",
        closed_at=datetime(
            2026,
            7,
            25,
            11,
            0,
            tzinfo=UTC_PLUS_7,
        ),
    )

    result = assistant.ask(
        "Pertanyaan setelah ditutup.",
        conversation_id="CONVERSATION-001",
    )

    assert result["answer_mode"] == "error"
    assert (
        "closed"
        in result["answer"].lower()
    )

    snapshot = manager.get_snapshot(
        "CONVERSATION-001"
    )

    assert (
        snapshot.session.status
        is ConversationSessionStatus.CLOSED
    )
    assert snapshot.turn_count == 2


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
def test_scenario_context_reaches_reasoner(
    mock_retrieve: Mock,
    mock_recommendations: Mock,
    mock_sufficiency: Mock,
) -> None:
    (
        assistant,
        manager,
        reasoner,
    ) = make_system()

    configure_local_pipeline(
        mock_retrieve,
        mock_recommendations,
        mock_sufficiency,
    )

    manager.start_session(
        conversation_id="CONVERSATION-001",
        started_at=datetime(
            2026,
            7,
            25,
            9,
            0,
            tzinfo=UTC_PLUS_7,
        ),
    )

    manager.initialize_scenario(
        conversation_id="CONVERSATION-001",
        scenario_id="SCENARIO-001",
        created_at=datetime(
            2026,
            7,
            25,
            9,
            1,
            tzinfo=UTC_PLUS_7,
        ),
    )

    constraints = ConstraintSet(
        constraints=(
            ConstraintItem(
                constraint_id="CONSTRAINT-001",
                category=(
                    ConstraintCategory.CAPACITY
                ),
                description=(
                    "Kapasitas armada terbatas."
                ),
                status=(
                    ConstraintStatus.ACTIVE
                ),
            ),
        )
    )

    objectives = ObjectiveSet(
        objectives=(
            ObjectiveItem(
                objective_id="OBJECTIVE-001",
                category=(
                    ObjectiveCategory.EFFICIENCY
                ),
                description=(
                    "Meminimalkan waktu tempuh."
                ),
                status=(
                    ObjectiveStatus.ACTIVE
                ),
            ),
        )
    )

    assumptions = AssumptionSet(
        assumptions=(
            AssumptionItem(
                assumption_id="ASSUMPTION-001",
                category=(
                    AssumptionCategory.DEMAND
                ),
                statement=(
                    "Volume sampah meningkat."
                ),
                status=(
                    AssumptionStatus.PROPOSED
                ),
            ),
        )
    )

    patch = ScenarioPatch(
        expected_version=1,
        applied_at=datetime(
            2026,
            7,
            25,
            9,
            2,
            tzinfo=UTC_PLUS_7,
        ),
        source_turn_id="TURN-SCENARIO-001",
        constraints=PatchValue.set(
            constraints
        ),
        objectives=PatchValue.set(
            objectives
        ),
        assumptions=PatchValue.set(
            assumptions
        ),
    )

    manager.apply_scenario_patch(
        conversation_id="CONVERSATION-001",
        patch=patch,
    )

    assistant.ask(
        "Apa rekomendasi terbaik?",
        conversation_id="CONVERSATION-001",
    )

    context = reasoner.contexts[0]

    scenario_payload = (
        context.conversation_context[
            "scenario"
        ]
    )

    assert (
        scenario_payload["scenario_id"]
        == "SCENARIO-001"
    )
    assert scenario_payload["version"] == 2

    assert [
        item["constraint_id"]
        for item in (
            scenario_payload[
                "constraints"
            ]["active"]
        )
    ] == [
        "CONSTRAINT-001"
    ]

    assert [
        item["objective_id"]
        for item in (
            scenario_payload[
                "objectives"
            ]["active"]
        )
    ] == [
        "OBJECTIVE-001"
    ]

    assert [
        item["assumption_id"]
        for item in (
            scenario_payload[
                "assumptions"
            ]["proposed"]
        )
    ] == [
        "ASSUMPTION-001"
    ]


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
def test_memory_content_is_not_promoted_to_evidence(
    mock_retrieve: Mock,
    mock_recommendations: Mock,
    mock_sufficiency: Mock,
) -> None:
    (
        assistant,
        _manager,
        reasoner,
    ) = make_system()

    configure_local_pipeline(
        mock_retrieve,
        mock_recommendations,
        mock_sufficiency,
    )

    assistant.ask(
        "Pernyataan tanpa evidence.",
        conversation_id="CONVERSATION-001",
    )

    assistant.ask(
        "Gunakan percakapan sebelumnya.",
        conversation_id="CONVERSATION-001",
    )

    context = reasoner.contexts[1]

    assert context.knowledges == []
    assert context.ranking == []
    assert context.live_data == {}

    assert (
        context.conversation_context[
            "metadata"
        ]["memory_is_evidence"]
        is False
    )