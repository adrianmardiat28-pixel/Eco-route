from datetime import datetime, timedelta, timezone

import pytest

from assistant.memory.domain.conversation_session import (
    ConversationSessionStatus,
)
from assistant.memory.domain.conversation_turn import (
    ConversationRole,
)
from assistant.memory.domain.environmental_context import (
    EnvironmentalContext,
    WeatherCondition,
)
from assistant.memory.domain.scenario_patch import (
    ScenarioPatch,
)
from assistant.memory.domain.scenario_state import (
    ScenarioStatus,
)
from assistant.memory.manager import (
    ConversationSnapshot,
    MemoryManager,
    ScenarioAlreadyInitializedError,
    ScenarioNotInitializedError,
    SessionClosedError,
)
from assistant.memory.shared.patching import (
    PatchValue,
)
from assistant.memory.store import (
    InMemoryConversationStore,
    SessionNotFoundError,
)


UTC_PLUS_7 = timezone(
    timedelta(hours=7)
)


def make_datetime(
    hour: int = 10,
    minute: int = 0,
) -> datetime:
    return datetime(
        2026,
        7,
        25,
        hour,
        minute,
        tzinfo=UTC_PLUS_7,
    )


def make_manager() -> MemoryManager:
    return MemoryManager(
        store=InMemoryConversationStore()
    )


def start_default_session(
    manager: MemoryManager,
) -> None:
    manager.start_session(
        conversation_id="CONVERSATION-001",
        started_at=make_datetime(),
        metadata={
            "source": "test",
        },
    )


def test_manager_accepts_store_protocol() -> None:
    manager = make_manager()

    assert isinstance(
        manager.store,
        InMemoryConversationStore,
    )


def test_start_session_creates_active_session() -> None:
    manager = make_manager()

    session = manager.start_session(
        conversation_id="CONVERSATION-001",
        started_at=make_datetime(),
    )

    assert (
        session.conversation_id
        == "CONVERSATION-001"
    )
    assert (
        session.status
        is ConversationSessionStatus.ACTIVE
    )
    assert session.state_version == 0
    assert session.active_scenario_id is None


def test_start_session_trims_conversation_id() -> None:
    manager = make_manager()

    session = manager.start_session(
        conversation_id="  CONVERSATION-001  ",
        started_at=make_datetime(),
    )

    assert (
        session.conversation_id
        == "CONVERSATION-001"
    )


def test_start_duplicate_session_is_rejected() -> None:
    manager = make_manager()

    start_default_session(manager)

    with pytest.raises(Exception):
        start_default_session(manager)


def test_record_first_turn_assigns_sequence_one() -> None:
    manager = make_manager()
    start_default_session(manager)

    turn = manager.record_turn(
        conversation_id="CONVERSATION-001",
        turn_id="TURN-001",
        role=ConversationRole.USER,
        content="Bagaimana kondisi sampah acara?",
        created_at=make_datetime(
            minute=1
        ),
    )

    assert turn.sequence_number == 1


def test_record_following_turn_assigns_next_sequence() -> None:
    manager = make_manager()
    start_default_session(manager)

    first = manager.record_turn(
        conversation_id="CONVERSATION-001",
        turn_id="TURN-001",
        role=ConversationRole.USER,
        content="Pertanyaan pertama.",
        created_at=make_datetime(
            minute=1
        ),
    )
    second = manager.record_turn(
        conversation_id="CONVERSATION-001",
        turn_id="TURN-002",
        role=ConversationRole.ASSISTANT,
        content="Jawaban pertama.",
        created_at=make_datetime(
            minute=2
        ),
    )

    assert first.sequence_number == 1
    assert second.sequence_number == 2


def test_record_turn_persists_turn() -> None:
    manager = make_manager()
    start_default_session(manager)

    recorded = manager.record_turn(
        conversation_id="CONVERSATION-001",
        turn_id="TURN-001",
        role=ConversationRole.USER,
        content="Pertanyaan.",
        created_at=make_datetime(
            minute=1
        ),
    )

    snapshot = manager.get_snapshot(
        "CONVERSATION-001"
    )

    assert snapshot.turns == (
        recorded,
    )


def test_record_turn_requires_existing_session() -> None:
    manager = make_manager()

    with pytest.raises(
        SessionNotFoundError,
    ):
        manager.record_turn(
            conversation_id="CONVERSATION-404",
            turn_id="TURN-001",
            role=ConversationRole.USER,
            content="Pertanyaan.",
            created_at=make_datetime(),
        )


def test_record_turn_rejects_closed_session() -> None:
    manager = make_manager()
    start_default_session(manager)

    manager.close_session(
        conversation_id="CONVERSATION-001",
        closed_at=make_datetime(hour=11),
    )

    with pytest.raises(
        SessionClosedError,
        match="closed",
    ):
        manager.record_turn(
            conversation_id="CONVERSATION-001",
            turn_id="TURN-001",
            role=ConversationRole.USER,
            content="Pertanyaan.",
            created_at=make_datetime(
                hour=11,
                minute=1,
            ),
        )


def test_initialize_scenario_creates_version_one() -> None:
    manager = make_manager()
    start_default_session(manager)

    scenario = manager.initialize_scenario(
        conversation_id="CONVERSATION-001",
        scenario_id="SCENARIO-001",
        created_at=make_datetime(
            minute=2
        ),
        source_turn_id="TURN-001",
    )

    assert scenario.version == 1
    assert (
        scenario.scenario_id
        == "SCENARIO-001"
    )
    assert (
        scenario.conversation_id
        == "CONVERSATION-001"
    )
    assert scenario.status is ScenarioStatus.ACTIVE


def test_initialize_scenario_updates_session_state() -> None:
    manager = make_manager()
    start_default_session(manager)

    manager.initialize_scenario(
        conversation_id="CONVERSATION-001",
        scenario_id="SCENARIO-001",
        created_at=make_datetime(
            minute=2
        ),
        source_turn_id="TURN-001",
    )

    snapshot = manager.get_snapshot(
        "CONVERSATION-001"
    )

    assert (
        snapshot.session.active_scenario_id
        == "SCENARIO-001"
    )
    assert snapshot.session.state_version == 1
    assert snapshot.has_scenario is True


def test_initialize_second_scenario_is_rejected() -> None:
    manager = make_manager()
    start_default_session(manager)

    manager.initialize_scenario(
        conversation_id="CONVERSATION-001",
        scenario_id="SCENARIO-001",
        created_at=make_datetime(
            minute=1
        ),
    )

    with pytest.raises(
        ScenarioAlreadyInitializedError,
    ):
        manager.initialize_scenario(
            conversation_id="CONVERSATION-001",
            scenario_id="SCENARIO-002",
            created_at=make_datetime(
                minute=2
            ),
        )


def test_initialize_scenario_rejects_closed_session() -> None:
    manager = make_manager()
    start_default_session(manager)

    manager.close_session(
        conversation_id="CONVERSATION-001",
        closed_at=make_datetime(hour=11),
    )

    with pytest.raises(
        SessionClosedError,
    ):
        manager.initialize_scenario(
            conversation_id="CONVERSATION-001",
            scenario_id="SCENARIO-001",
            created_at=make_datetime(
                hour=11,
                minute=1,
            ),
        )


def test_apply_patch_updates_scenario() -> None:
    manager = make_manager()
    start_default_session(manager)

    manager.initialize_scenario(
        conversation_id="CONVERSATION-001",
        scenario_id="SCENARIO-001",
        created_at=make_datetime(
            minute=1
        ),
    )

    patch = ScenarioPatch(
        expected_version=1,
        applied_at=make_datetime(
            minute=2
        ),
        source_turn_id="TURN-002",
        environmental_context=PatchValue.set(
            EnvironmentalContext(
                weather_condition=(
                    WeatherCondition.RAINY
                ),
            )
        ),
    )

    updated = manager.apply_scenario_patch(
        conversation_id="CONVERSATION-001",
        patch=patch,
    )

    assert updated.version == 2
    assert (
        updated.environmental_context
        is not None
    )


def test_apply_patch_synchronizes_session_version() -> None:
    manager = make_manager()
    start_default_session(manager)

    manager.initialize_scenario(
        conversation_id="CONVERSATION-001",
        scenario_id="SCENARIO-001",
        created_at=make_datetime(
            minute=1
        ),
    )

    patch = ScenarioPatch(
        expected_version=1,
        applied_at=make_datetime(
            minute=2
        ),
        source_turn_id="TURN-002",
        status=PatchValue.set(
            ScenarioStatus.CLOSED
        ),
    )

    manager.apply_scenario_patch(
        conversation_id="CONVERSATION-001",
        patch=patch,
    )

    snapshot = manager.get_snapshot(
        "CONVERSATION-001"
    )

    assert snapshot.session.state_version == 2
    assert (
        snapshot.session.active_scenario_id
        == "SCENARIO-001"
    )
    assert snapshot.scenario is not None
    assert snapshot.scenario.version == 2


def test_apply_patch_requires_initialized_scenario() -> None:
    manager = make_manager()
    start_default_session(manager)

    patch = ScenarioPatch(
        expected_version=1,
        applied_at=make_datetime(
            minute=1
        ),
        source_turn_id="TURN-001",
        status=PatchValue.set(
            ScenarioStatus.CLOSED
        ),
    )

    with pytest.raises(
        ScenarioNotInitializedError,
    ):
        manager.apply_scenario_patch(
            conversation_id="CONVERSATION-001",
            patch=patch,
        )


def test_apply_patch_rejects_closed_session() -> None:
    manager = make_manager()
    start_default_session(manager)

    manager.initialize_scenario(
        conversation_id="CONVERSATION-001",
        scenario_id="SCENARIO-001",
        created_at=make_datetime(
            minute=1
        ),
    )

    manager.close_session(
        conversation_id="CONVERSATION-001",
        closed_at=make_datetime(hour=11),
    )

    patch = ScenarioPatch(
        expected_version=1,
        applied_at=make_datetime(
            hour=11,
            minute=1,
        ),
        source_turn_id="TURN-002",
        status=PatchValue.set(
            ScenarioStatus.CLOSED
        ),
    )

    with pytest.raises(
        SessionClosedError,
    ):
        manager.apply_scenario_patch(
            conversation_id="CONVERSATION-001",
            patch=patch,
        )


def test_get_snapshot_without_scenario() -> None:
    manager = make_manager()
    start_default_session(manager)

    snapshot = manager.get_snapshot(
        "CONVERSATION-001"
    )

    assert isinstance(
        snapshot,
        ConversationSnapshot,
    )
    assert snapshot.turn_count == 0
    assert snapshot.has_scenario is False
    assert snapshot.scenario is None


def test_snapshot_latest_turn() -> None:
    manager = make_manager()
    start_default_session(manager)

    first = manager.record_turn(
        conversation_id="CONVERSATION-001",
        turn_id="TURN-001",
        role=ConversationRole.USER,
        content="Pertama.",
        created_at=make_datetime(
            minute=1
        ),
    )
    second = manager.record_turn(
        conversation_id="CONVERSATION-001",
        turn_id="TURN-002",
        role=ConversationRole.ASSISTANT,
        content="Kedua.",
        created_at=make_datetime(
            minute=2
        ),
    )

    snapshot = manager.get_snapshot(
        "CONVERSATION-001"
    )

    assert snapshot.turns == (
        first,
        second,
    )
    assert snapshot.latest_turn == second


def test_close_session_returns_closed_snapshot() -> None:
    manager = make_manager()
    start_default_session(manager)

    closed = manager.close_session(
        conversation_id="CONVERSATION-001",
        closed_at=make_datetime(hour=11),
    )

    assert (
        closed.status
        is ConversationSessionStatus.CLOSED
    )
    assert closed.updated_at == make_datetime(
        hour=11
    )


def test_close_session_is_idempotent() -> None:
    manager = make_manager()
    start_default_session(manager)

    first = manager.close_session(
        conversation_id="CONVERSATION-001",
        closed_at=make_datetime(hour=11),
    )
    second = manager.close_session(
        conversation_id="CONVERSATION-001",
        closed_at=make_datetime(hour=12),
    )

    assert second == first


def test_clear_session_removes_memory() -> None:
    manager = make_manager()
    start_default_session(manager)

    manager.clear_session(
        "CONVERSATION-001"
    )

    with pytest.raises(
        SessionNotFoundError,
    ):
        manager.get_snapshot(
            "CONVERSATION-001"
        )