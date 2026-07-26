from dataclasses import replace
from datetime import datetime, timedelta, timezone

import pytest

from assistant.memory.domain.conversation_session import (
    ConversationSession,
    ConversationSessionStatus,
)
from assistant.memory.domain.conversation_turn import (
    ConversationRole,
    ConversationTurn,
)
from assistant.memory.domain.scenario_state import (
    ScenarioState,
)
from assistant.memory.store import (
    ConversationStore,
    InMemoryConversationStore,
    ScenarioConversationMismatchError,
    ScenarioIdentityMismatchError,
    ScenarioNotFoundError,
    ScenarioVersionConflictError,
    ScenarioVersionRegressionError,
    SessionAlreadyExistsError,
    SessionNotFoundError,
    SessionVersionRegressionError,
    TurnAlreadyExistsError,
    TurnConversationMismatchError,
    TurnNotFoundError,
    TurnSequenceConflictError,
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


def make_session(
    *,
    conversation_id: str = "CONVERSATION-001",
    updated_hour: int = 10,
    status: ConversationSessionStatus = (
        ConversationSessionStatus.ACTIVE
    ),
    active_scenario_id: str | None = None,
    state_version: int = 0,
) -> ConversationSession:
    return ConversationSession(
        conversation_id=conversation_id,
        created_at=make_datetime(hour=10),
        updated_at=make_datetime(
            hour=updated_hour
        ),
        status=status,
        active_scenario_id=active_scenario_id,
        state_version=state_version,
        metadata={
            "source": "test",
        },
    )


def make_turn(
    *,
    turn_id: str = "TURN-001",
    conversation_id: str = "CONVERSATION-001",
    sequence_number: int = 1,
    role: ConversationRole = ConversationRole.USER,
    content: str = "Bagaimana kondisi sampah acara?",
    hour: int = 10,
    minute: int = 1,
) -> ConversationTurn:
    return ConversationTurn(
        turn_id=turn_id,
        conversation_id=conversation_id,
        sequence_number=sequence_number,
        role=role,
        content=content,
        created_at=make_datetime(
            hour=hour,
            minute=minute,
        ),
    )


def make_scenario(
    *,
    scenario_id: str = "SCENARIO-001",
    conversation_id: str = "CONVERSATION-001",
    version: int = 1,
    updated_hour: int = 10,
) -> ScenarioState:
    return ScenarioState(
        scenario_id=scenario_id,
        conversation_id=conversation_id,
        version=version,
        created_at=make_datetime(hour=10),
        updated_at=make_datetime(
            hour=updated_hour
        ),
    )


def test_store_satisfies_runtime_protocol() -> None:
    store = InMemoryConversationStore()

    assert isinstance(
        store,
        ConversationStore,
    )


def test_create_and_get_session() -> None:
    store = InMemoryConversationStore()
    session = make_session()

    store.create_session(session)

    assert (
        store.get_session(
            session.conversation_id
        )
        == session
    )


def test_create_session_requires_session_object() -> None:
    store = InMemoryConversationStore()

    with pytest.raises(
        ValueError,
        match="ConversationSession",
    ):
        store.create_session(
            "invalid"  # type: ignore[arg-type]
        )


def test_duplicate_session_is_rejected() -> None:
    store = InMemoryConversationStore()
    session = make_session()

    store.create_session(session)

    with pytest.raises(
        SessionAlreadyExistsError,
        match="CONVERSATION-001",
    ):
        store.create_session(session)


def test_get_unknown_session_is_rejected() -> None:
    store = InMemoryConversationStore()

    with pytest.raises(
        SessionNotFoundError,
        match="CONVERSATION-404",
    ):
        store.get_session(
            "CONVERSATION-404"
        )


def test_has_session_returns_false_for_unknown_session() -> None:
    store = InMemoryConversationStore()

    assert (
        store.has_session(
            "CONVERSATION-404"
        )
        is False
    )


def test_has_session_returns_true_for_existing_session() -> None:
    store = InMemoryConversationStore()
    session = make_session()

    store.create_session(session)

    assert (
        store.has_session(
            session.conversation_id
        )
        is True
    )


def test_session_lookup_id_is_trimmed() -> None:
    store = InMemoryConversationStore()
    session = make_session()

    store.create_session(session)

    assert (
        store.get_session(
            "  CONVERSATION-001  "
        )
        == session
    )


@pytest.mark.parametrize(
    "conversation_id",
    [
        "",
        " ",
        "\n",
        "\t",
    ],
)
def test_blank_session_lookup_id_is_rejected(
    conversation_id: str,
) -> None:
    store = InMemoryConversationStore()

    with pytest.raises(
        ValueError,
        match="conversation_id",
    ):
        store.get_session(
            conversation_id
        )


def test_save_session_replaces_existing_snapshot() -> None:
    store = InMemoryConversationStore()
    original = make_session()

    updated = replace(
        original,
        updated_at=make_datetime(hour=11),
        metadata={
            "source": "updated",
        },
    )

    store.create_session(original)
    store.save_session(updated)

    assert (
        store.get_session(
            original.conversation_id
        )
        == updated
    )
    assert original.metadata["source"] == "test"


def test_save_unknown_session_is_rejected() -> None:
    store = InMemoryConversationStore()

    with pytest.raises(
        SessionNotFoundError,
        match="CONVERSATION-001",
    ):
        store.save_session(
            make_session()
        )


def test_save_session_requires_session_object() -> None:
    store = InMemoryConversationStore()

    with pytest.raises(
        ValueError,
        match="ConversationSession",
    ):
        store.save_session(
            "invalid"  # type: ignore[arg-type]
        )


def test_save_session_cannot_change_created_at() -> None:
    store = InMemoryConversationStore()
    original = make_session()

    changed = replace(
        original,
        created_at=make_datetime(hour=9),
        updated_at=make_datetime(hour=11),
    )

    store.create_session(original)

    with pytest.raises(
        ValueError,
        match="created_at",
    ):
        store.save_session(changed)


def test_save_session_state_version_regression_is_rejected() -> None:
    store = InMemoryConversationStore()

    original = make_session(
        active_scenario_id="SCENARIO-001",
        state_version=3,
    )
    regressed = make_session(
        updated_hour=11,
        active_scenario_id="SCENARIO-001",
        state_version=2,
    )

    store.create_session(original)

    with pytest.raises(
        SessionVersionRegressionError,
        match="state_version",
    ):
        store.save_session(regressed)


def test_save_session_same_state_version_is_allowed() -> None:
    store = InMemoryConversationStore()

    original = make_session(
        active_scenario_id="SCENARIO-001",
        state_version=2,
    )
    updated = make_session(
        updated_hour=11,
        status=ConversationSessionStatus.CLOSED,
        active_scenario_id="SCENARIO-001",
        state_version=2,
    )

    store.create_session(original)
    store.save_session(updated)

    assert (
        store.get_session(
            original.conversation_id
        )
        == updated
    )


def test_save_session_updated_at_regression_is_rejected() -> None:
    store = InMemoryConversationStore()

    original = make_session(
        updated_hour=11,
    )
    regressed = make_session(
        updated_hour=10,
    )

    store.create_session(original)

    with pytest.raises(
        ValueError,
        match="updated_at",
    ):
        store.save_session(regressed)


def test_append_and_get_turn() -> None:
    store = InMemoryConversationStore()
    session = make_session()
    turn = make_turn()

    store.create_session(session)
    store.append_turn(
        session.conversation_id,
        turn,
    )

    assert (
        store.get_turn(
            session.conversation_id,
            turn.turn_id,
        )
        == turn
    )


def test_append_turn_requires_existing_session() -> None:
    store = InMemoryConversationStore()

    with pytest.raises(
        SessionNotFoundError,
        match="CONVERSATION-001",
    ):
        store.append_turn(
            "CONVERSATION-001",
            make_turn(),
        )


def test_append_turn_requires_turn_object() -> None:
    store = InMemoryConversationStore()
    store.create_session(
        make_session()
    )

    with pytest.raises(
        ValueError,
        match="ConversationTurn",
    ):
        store.append_turn(
            "CONVERSATION-001",
            "invalid",  # type: ignore[arg-type]
        )


def test_turn_conversation_mismatch_is_rejected() -> None:
    store = InMemoryConversationStore()

    store.create_session(
        make_session(
            conversation_id="CONVERSATION-001"
        )
    )

    turn = make_turn(
        conversation_id="CONVERSATION-002"
    )

    with pytest.raises(
        TurnConversationMismatchError,
        match="CONVERSATION-002",
    ):
        store.append_turn(
            "CONVERSATION-001",
            turn,
        )


def test_duplicate_turn_id_is_rejected() -> None:
    store = InMemoryConversationStore()
    store.create_session(
        make_session()
    )

    first = make_turn(
        turn_id="TURN-001",
        sequence_number=1,
    )
    duplicate = make_turn(
        turn_id="TURN-001",
        sequence_number=2,
    )

    store.append_turn(
        "CONVERSATION-001",
        first,
    )

    with pytest.raises(
        TurnAlreadyExistsError,
        match="TURN-001",
    ):
        store.append_turn(
            "CONVERSATION-001",
            duplicate,
        )


def test_duplicate_turn_sequence_is_rejected() -> None:
    store = InMemoryConversationStore()
    store.create_session(
        make_session()
    )

    first = make_turn(
        turn_id="TURN-001",
        sequence_number=1,
    )
    conflict = make_turn(
        turn_id="TURN-002",
        sequence_number=1,
    )

    store.append_turn(
        "CONVERSATION-001",
        first,
    )

    with pytest.raises(
        TurnSequenceConflictError,
        match="sequence_number 1",
    ):
        store.append_turn(
            "CONVERSATION-001",
            conflict,
        )


def test_get_turns_returns_empty_tuple_for_new_session() -> None:
    store = InMemoryConversationStore()
    store.create_session(
        make_session()
    )

    assert (
        store.get_turns(
            "CONVERSATION-001"
        )
        == ()
    )


def test_get_turns_requires_existing_session() -> None:
    store = InMemoryConversationStore()

    with pytest.raises(
        SessionNotFoundError,
        match="CONVERSATION-404",
    ):
        store.get_turns(
            "CONVERSATION-404"
        )


def test_get_turns_are_sorted_deterministically() -> None:
    store = InMemoryConversationStore()
    store.create_session(
        make_session()
    )

    third = make_turn(
        turn_id="TURN-003",
        sequence_number=3,
        role=ConversationRole.USER,
        minute=3,
    )
    first = make_turn(
        turn_id="TURN-001",
        sequence_number=1,
        role=ConversationRole.USER,
        minute=1,
    )
    second = make_turn(
        turn_id="TURN-002",
        sequence_number=2,
        role=ConversationRole.ASSISTANT,
        minute=2,
    )

    store.append_turn(
        "CONVERSATION-001",
        third,
    )
    store.append_turn(
        "CONVERSATION-001",
        first,
    )
    store.append_turn(
        "CONVERSATION-001",
        second,
    )

    assert store.get_turns(
        "CONVERSATION-001"
    ) == (
        first,
        second,
        third,
    )


def test_get_turns_returns_immutable_tuple() -> None:
    store = InMemoryConversationStore()
    store.create_session(
        make_session()
    )

    store.append_turn(
        "CONVERSATION-001",
        make_turn(),
    )

    turns = store.get_turns(
        "CONVERSATION-001"
    )

    assert isinstance(turns, tuple)


def test_get_unknown_turn_is_rejected() -> None:
    store = InMemoryConversationStore()
    store.create_session(
        make_session()
    )

    with pytest.raises(
        TurnNotFoundError,
        match="TURN-404",
    ):
        store.get_turn(
            "CONVERSATION-001",
            "TURN-404",
        )


def test_save_and_get_first_scenario() -> None:
    store = InMemoryConversationStore()
    session = make_session()
    scenario = make_scenario()

    store.create_session(session)
    store.save_scenario(
        session.conversation_id,
        scenario,
    )

    assert (
        store.get_scenario(
            session.conversation_id
        )
        == scenario
    )


def test_save_scenario_requires_existing_session() -> None:
    store = InMemoryConversationStore()

    with pytest.raises(
        SessionNotFoundError,
        match="CONVERSATION-001",
    ):
        store.save_scenario(
            "CONVERSATION-001",
            make_scenario(),
        )


def test_save_scenario_requires_scenario_object() -> None:
    store = InMemoryConversationStore()
    store.create_session(
        make_session()
    )

    with pytest.raises(
        ValueError,
        match="ScenarioState",
    ):
        store.save_scenario(
            "CONVERSATION-001",
            "invalid",  # type: ignore[arg-type]
        )


def test_scenario_conversation_mismatch_is_rejected() -> None:
    store = InMemoryConversationStore()
    store.create_session(
        make_session(
            conversation_id="CONVERSATION-001"
        )
    )

    scenario = make_scenario(
        conversation_id="CONVERSATION-002"
    )

    with pytest.raises(
        ScenarioConversationMismatchError,
        match="CONVERSATION-002",
    ):
        store.save_scenario(
            "CONVERSATION-001",
            scenario,
        )


def test_higher_scenario_version_replaces_snapshot() -> None:
    store = InMemoryConversationStore()
    store.create_session(
        make_session()
    )

    version_one = make_scenario(
        version=1,
    )
    version_two = make_scenario(
        version=2,
        updated_hour=11,
    )

    store.save_scenario(
        "CONVERSATION-001",
        version_one,
    )
    store.save_scenario(
        "CONVERSATION-001",
        version_two,
    )

    assert (
        store.get_scenario(
            "CONVERSATION-001"
        )
        == version_two
    )


def test_scenario_version_regression_is_rejected() -> None:
    store = InMemoryConversationStore()
    store.create_session(
        make_session()
    )

    version_two = make_scenario(
        version=2,
        updated_hour=11,
    )
    version_one = make_scenario(
        version=1,
    )

    store.save_scenario(
        "CONVERSATION-001",
        version_two,
    )

    with pytest.raises(
        ScenarioVersionRegressionError,
        match="version 1",
    ):
        store.save_scenario(
            "CONVERSATION-001",
            version_one,
        )


def test_identical_same_version_scenario_is_idempotent() -> None:
    store = InMemoryConversationStore()
    store.create_session(
        make_session()
    )

    scenario = make_scenario(
        version=2,
        updated_hour=11,
    )

    store.save_scenario(
        "CONVERSATION-001",
        scenario,
    )
    store.save_scenario(
        "CONVERSATION-001",
        scenario,
    )

    assert (
        store.get_scenario(
            "CONVERSATION-001"
        )
        == scenario
    )


def test_different_same_version_scenario_is_rejected() -> None:
    store = InMemoryConversationStore()
    store.create_session(
        make_session()
    )

    current = make_scenario(
        version=2,
        updated_hour=11,
    )
    conflicting = replace(
        current,
        metadata={
            "source": "different",
        },
    )

    store.save_scenario(
        "CONVERSATION-001",
        current,
    )

    with pytest.raises(
        ScenarioVersionConflictError,
        match="version 2",
    ):
        store.save_scenario(
            "CONVERSATION-001",
            conflicting,
        )


def test_scenario_identity_change_is_rejected() -> None:
    store = InMemoryConversationStore()
    store.create_session(
        make_session()
    )

    first = make_scenario(
        scenario_id="SCENARIO-001",
        version=1,
    )
    replacement = make_scenario(
        scenario_id="SCENARIO-002",
        version=2,
        updated_hour=11,
    )

    store.save_scenario(
        "CONVERSATION-001",
        first,
    )

    with pytest.raises(
        ScenarioIdentityMismatchError,
        match="SCENARIO-002",
    ):
        store.save_scenario(
            "CONVERSATION-001",
            replacement,
        )


def test_get_unknown_scenario_is_rejected() -> None:
    store = InMemoryConversationStore()
    store.create_session(
        make_session()
    )

    with pytest.raises(
        ScenarioNotFoundError,
        match="CONVERSATION-001",
    ):
        store.get_scenario(
            "CONVERSATION-001"
        )


def test_has_scenario_returns_false_when_missing() -> None:
    store = InMemoryConversationStore()
    store.create_session(
        make_session()
    )

    assert (
        store.has_scenario(
            "CONVERSATION-001"
        )
        is False
    )


def test_has_scenario_returns_true_when_present() -> None:
    store = InMemoryConversationStore()
    store.create_session(
        make_session()
    )
    store.save_scenario(
        "CONVERSATION-001",
        make_scenario(),
    )

    assert (
        store.has_scenario(
            "CONVERSATION-001"
        )
        is True
    )


def test_clear_session_removes_session_turns_and_scenario() -> None:
    store = InMemoryConversationStore()
    store.create_session(
        make_session()
    )
    store.append_turn(
        "CONVERSATION-001",
        make_turn(),
    )
    store.save_scenario(
        "CONVERSATION-001",
        make_scenario(),
    )

    store.clear_session(
        "CONVERSATION-001"
    )

    assert (
        store.has_session(
            "CONVERSATION-001"
        )
        is False
    )

    with pytest.raises(SessionNotFoundError):
        store.get_turns(
            "CONVERSATION-001"
        )

    with pytest.raises(SessionNotFoundError):
        store.get_scenario(
            "CONVERSATION-001"
        )


def test_clear_unknown_session_is_rejected() -> None:
    store = InMemoryConversationStore()

    with pytest.raises(
        SessionNotFoundError,
        match="CONVERSATION-404",
    ):
        store.clear_session(
            "CONVERSATION-404"
        )


def test_clear_all_removes_all_data() -> None:
    store = InMemoryConversationStore()

    first_session = make_session(
        conversation_id="CONVERSATION-001"
    )
    second_session = make_session(
        conversation_id="CONVERSATION-002"
    )

    store.create_session(first_session)
    store.create_session(second_session)

    store.append_turn(
        "CONVERSATION-001",
        make_turn(
            conversation_id="CONVERSATION-001"
        ),
    )
    store.save_scenario(
        "CONVERSATION-001",
        make_scenario(
            conversation_id="CONVERSATION-001"
        ),
    )

    store.clear_all()

    assert (
        store.has_session(
            "CONVERSATION-001"
        )
        is False
    )
    assert (
        store.has_session(
            "CONVERSATION-002"
        )
        is False
    )


def test_store_instances_do_not_share_state() -> None:
    first_store = InMemoryConversationStore()
    second_store = InMemoryConversationStore()

    first_store.create_session(
        make_session()
    )

    assert (
        first_store.has_session(
            "CONVERSATION-001"
        )
        is True
    )
    assert (
        second_store.has_session(
            "CONVERSATION-001"
        )
        is False
    )