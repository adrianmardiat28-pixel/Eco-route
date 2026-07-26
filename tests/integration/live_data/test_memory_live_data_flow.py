from __future__ import annotations

from datetime import datetime, timedelta, timezone

from assistant.assistant import EcoRouteAssistant
from assistant.live_data.enums import (
    LiveDataType,
)
from assistant.live_data.freshness import (
    FreshnessPolicy,
)
from assistant.live_data.in_memory import (
    InMemoryLiveDataProvider,
)
from assistant.live_data.manager import (
    LiveDataManager,
)
from assistant.live_data.models import (
    LiveDataRecord,
)
from assistant.memory.context import (
    ConversationContextBuilder,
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


class DeterministicClock:
    def __init__(self) -> None:
        self._current = datetime(
            2026,
            7,
            26,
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


class CountingProvider(
    InMemoryLiveDataProvider
):
    def __init__(self, **kwargs) -> None:
        super().__init__(**kwargs)
        self.fetch_count = 0

    def fetch(self, query):
        self.fetch_count += 1
        return super().fetch(query)


def make_record() -> LiveDataRecord:
    return LiveDataRecord(
        record_id="FLEET-001",
        data_type=LiveDataType.FLEET_STATUS,
        content=(
            "Kondisi armada saat ini: "
            "tiga kendaraan sedang aktif."
        ),
        source="fleet_monitor",
        observed_at=datetime(
            2026,
            7,
            26,
            9,
            59,
            tzinfo=UTC_PLUS_7,
        ),
        confidence=0.95,
        metadata={
            "active_vehicle_count": 3,
        },
    )


def make_system() -> tuple[
    EcoRouteAssistant,
    MemoryManager,
    CapturingReasoner,
    CountingProvider,
]:
    memory_manager = MemoryManager(
        store=InMemoryConversationStore()
    )

    reasoner = CapturingReasoner()

    provider = CountingProvider(
        provider_name="fleet_monitor",
        supported_types=(
            LiveDataType.FLEET_STATUS,
        ),
        records=(
            make_record(),
        ),
    )

    live_data_manager = LiveDataManager(
        providers=(provider,),
        freshness_policy=FreshnessPolicy(),
    )

    assistant = EcoRouteAssistant(
        expert_reasoner=reasoner,
        memory_manager=memory_manager,
        context_builder=(
            ConversationContextBuilder(
                max_recent_turns=8
            )
        ),
        live_data_manager=live_data_manager,
        clock=DeterministicClock(),
        turn_id_factory=(
            DeterministicTurnIdFactory()
        ),
    )

    return (
        assistant,
        memory_manager,
        reasoner,
        provider,
    )


def patch_local_pipeline(
    monkeypatch,
) -> None:
    monkeypatch.setattr(
        "assistant.assistant.retrieve",
        lambda question: {
            "knowledges": [],
            "intent": "fleet_status",
            "ranking": [],
        },
    )

    monkeypatch.setattr(
        "assistant.assistant.build_recommendations",
        lambda **kwargs: {
            "recommendations": [],
            "risks": [],
        },
    )

    monkeypatch.setattr(
        "assistant.assistant."
        "evaluate_knowledge_sufficiency",
        lambda **kwargs: {
            "decision": "local",
            "confidence": 0.9,
            "reasons": [],
        },
    )


def test_memory_and_live_data_enter_same_context(
    monkeypatch,
) -> None:
    patch_local_pipeline(monkeypatch)

    (
        assistant,
        memory_manager,
        reasoner,
        provider,
    ) = make_system()

    assistant.ask(
        "Bagaimana kondisi sebelumnya?",
        conversation_id="CONVERSATION-001",
    )

    result = assistant.ask(
        "Bagaimana kondisi armada saat ini?",
        conversation_id="CONVERSATION-001",
        live_data_types=(
            LiveDataType.FLEET_STATUS,
        ),
        location_id="DEPOT-001",
    )

    assert result["answer_mode"] == (
        "expert_reasoning"
    )

    assert provider.fetch_count == 1
    assert len(reasoner.contexts) == 2

    context = reasoner.contexts[1]

    assert [
        turn["content"]
        for turn in context.conversation_context[
            "recent_turns"
        ]
    ] == [
        "Bagaimana kondisi sebelumnya?",
        (
            "Jawaban untuk: "
            "Bagaimana kondisi sebelumnya?"
        ),
    ]

    assert len(
        context.live_data["records"]
    ) == 1

    assert context.live_data[
        "records"
    ][0]["record_id"] == "FLEET-001"

    assert context.live_data[
        "metadata"
    ]["query"]["location_id"] == (
        "DEPOT-001"
    )

    snapshot = memory_manager.get_snapshot(
        "CONVERSATION-001"
    )

    assert snapshot.turn_count == 4


def test_memory_and_live_data_remain_separate(
    monkeypatch,
) -> None:
    patch_local_pipeline(monkeypatch)

    (
        assistant,
        _,
        reasoner,
        _,
    ) = make_system()

    assistant.ask(
        "Pertanyaan pertama.",
        conversation_id="CONVERSATION-001",
    )

    assistant.ask(
        "Bagaimana kondisi armada saat ini?",
        conversation_id="CONVERSATION-001",
        live_data_types=(
            LiveDataType.FLEET_STATUS,
        ),
    )

    context = reasoner.contexts[1]

    assert "recent_turns" in (
        context.conversation_context
    )

    assert "records" not in (
        context.conversation_context
    )

    assert "records" in context.live_data

    assert "recent_turns" not in (
        context.live_data
    )

    assert context.conversation_context[
        "metadata"
    ]["memory_is_evidence"] is False


def test_empty_question_does_not_write_memory_or_fetch(
    monkeypatch,
) -> None:
    patch_local_pipeline(monkeypatch)

    (
        assistant,
        memory_manager,
        reasoner,
        provider,
    ) = make_system()

    result = assistant.ask(
        "   ",
        conversation_id="CONVERSATION-001",
        live_data_types=(
            LiveDataType.FLEET_STATUS,
        ),
    )

    assert result["answer_mode"] == "empty"
    assert provider.fetch_count == 0
    assert reasoner.contexts == []

    assert not (
        memory_manager.store.has_session(
            "CONVERSATION-001"
        )
    )