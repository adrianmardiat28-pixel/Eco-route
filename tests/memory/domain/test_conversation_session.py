from dataclasses import FrozenInstanceError
from datetime import datetime, timedelta, timezone

import pytest

from assistant.memory.domain.conversation_session import (
    ConversationSession,
    ConversationSessionStatus,
)


UTC_PLUS_7 = timezone(timedelta(hours=7))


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


def test_valid_active_session_is_accepted() -> None:
    session = ConversationSession(
        conversation_id="CONV-001",
        created_at=make_datetime(),
        updated_at=make_datetime(),
    )

    assert session.conversation_id == "CONV-001"
    assert session.status is ConversationSessionStatus.ACTIVE
    assert session.active_scenario_id is None
    assert session.state_version == 0


@pytest.mark.parametrize(
    "conversation_id",
    [
        "",
        " ",
        "\n",
        "\t",
    ],
)
def test_blank_conversation_id_is_rejected(
    conversation_id: str,
) -> None:
    with pytest.raises(
        ValueError,
        match="conversation_id",
    ):
        ConversationSession(
            conversation_id=conversation_id,
            created_at=make_datetime(),
            updated_at=make_datetime(),
        )


def test_naive_created_at_is_rejected() -> None:
    with pytest.raises(
        ValueError,
        match="timezone-aware",
    ):
        ConversationSession(
            conversation_id="CONV-001",
            created_at=datetime(2026, 7, 25, 10, 0),
            updated_at=make_datetime(),
        )


def test_naive_updated_at_is_rejected() -> None:
    with pytest.raises(
        ValueError,
        match="timezone-aware",
    ):
        ConversationSession(
            conversation_id="CONV-001",
            created_at=make_datetime(),
            updated_at=datetime(2026, 7, 25, 10, 0),
        )


def test_updated_at_before_created_at_is_rejected() -> None:
    with pytest.raises(
        ValueError,
        match="updated_at",
    ):
        ConversationSession(
            conversation_id="CONV-001",
            created_at=make_datetime(hour=11),
            updated_at=make_datetime(hour=10),
        )


@pytest.mark.parametrize(
    "state_version",
    [
        -1,
        -10,
    ],
)
def test_negative_state_version_is_rejected(
    state_version: int,
) -> None:
    with pytest.raises(
        ValueError,
        match="state_version",
    ):
        ConversationSession(
            conversation_id="CONV-001",
            created_at=make_datetime(),
            updated_at=make_datetime(),
            state_version=state_version,
        )


def test_boolean_state_version_is_rejected() -> None:
    with pytest.raises(
        ValueError,
        match="state_version",
    ):
        ConversationSession(
            conversation_id="CONV-001",
            created_at=make_datetime(),
            updated_at=make_datetime(),
            state_version=True,  # type: ignore[arg-type]
        )


def test_blank_active_scenario_id_is_rejected() -> None:
    with pytest.raises(
        ValueError,
        match="active_scenario_id",
    ):
        ConversationSession(
            conversation_id="CONV-001",
            created_at=make_datetime(),
            updated_at=make_datetime(),
            active_scenario_id=" ",
        )


def test_active_scenario_requires_positive_state_version() -> None:
    with pytest.raises(
        ValueError,
        match="state_version",
    ):
        ConversationSession(
            conversation_id="CONV-001",
            created_at=make_datetime(),
            updated_at=make_datetime(),
            active_scenario_id="SCN-001",
            state_version=0,
        )


def test_state_version_without_active_scenario_is_rejected() -> None:
    with pytest.raises(
        ValueError,
        match="active_scenario_id",
    ):
        ConversationSession(
            conversation_id="CONV-001",
            created_at=make_datetime(),
            updated_at=make_datetime(),
            state_version=1,
        )


def test_valid_active_scenario_reference_is_accepted() -> None:
    session = ConversationSession(
        conversation_id="CONV-001",
        created_at=make_datetime(),
        updated_at=make_datetime(),
        active_scenario_id="SCN-001",
        state_version=3,
    )

    assert session.active_scenario_id == "SCN-001"
    assert session.state_version == 3


def test_close_active_session_returns_closed_copy() -> None:
    session = ConversationSession(
        conversation_id="CONV-001",
        created_at=make_datetime(),
        updated_at=make_datetime(),
        active_scenario_id="SCN-001",
        state_version=3,
    )

    closed_at = make_datetime(
        hour=12,
    )

    closed_session = session.close(
        closed_at=closed_at,
    )

    assert closed_session is not session
    assert closed_session.status is ConversationSessionStatus.CLOSED
    assert closed_session.updated_at == closed_at

    assert session.status is ConversationSessionStatus.ACTIVE
    assert session.updated_at == make_datetime()


def test_close_preserves_active_scenario_reference() -> None:
    session = ConversationSession(
        conversation_id="CONV-001",
        created_at=make_datetime(),
        updated_at=make_datetime(),
        active_scenario_id="SCN-001",
        state_version=3,
    )

    closed_session = session.close(
        closed_at=make_datetime(hour=12),
    )

    assert closed_session.active_scenario_id == "SCN-001"
    assert closed_session.state_version == 3


def test_close_with_time_before_updated_at_is_rejected() -> None:
    session = ConversationSession(
        conversation_id="CONV-001",
        created_at=make_datetime(),
        updated_at=make_datetime(hour=11),
    )

    with pytest.raises(
        ValueError,
        match="closed_at",
    ):
        session.close(
            closed_at=make_datetime(hour=10),
        )


def test_close_with_naive_datetime_is_rejected() -> None:
    session = ConversationSession(
        conversation_id="CONV-001",
        created_at=make_datetime(),
        updated_at=make_datetime(),
    )

    with pytest.raises(
        ValueError,
        match="timezone-aware",
    ):
        session.close(
            closed_at=datetime(2026, 7, 25, 12, 0),
        )


def test_close_already_closed_session_is_idempotent() -> None:
    session = ConversationSession(
        conversation_id="CONV-001",
        created_at=make_datetime(),
        updated_at=make_datetime(hour=12),
        status=ConversationSessionStatus.CLOSED,
    )

    result = session.close(
        closed_at=make_datetime(hour=13),
    )

    assert result is session
    assert result.updated_at == make_datetime(hour=12)


def test_closed_session_cannot_be_reopened() -> None:
    session = ConversationSession(
        conversation_id="CONV-001",
        created_at=make_datetime(),
        updated_at=make_datetime(hour=12),
        status=ConversationSessionStatus.CLOSED,
    )

    with pytest.raises(
        RuntimeError,
        match="reopen",
    ):
        session.reopen(
            reopened_at=make_datetime(hour=13),
        )


def test_metadata_is_frozen_defensively() -> None:
    source_metadata = {
        "channel": "web",
        "flags": [
            "memory-enabled",
        ],
    }

    session = ConversationSession(
        conversation_id="CONV-001",
        created_at=make_datetime(),
        updated_at=make_datetime(),
        metadata=source_metadata,
    )

    source_metadata["flags"].append("changed")

    assert session.metadata["flags"] == (
        "memory-enabled",
    )


def test_conversation_session_is_immutable() -> None:
    session = ConversationSession(
        conversation_id="CONV-001",
        created_at=make_datetime(),
        updated_at=make_datetime(),
    )

    with pytest.raises(FrozenInstanceError):
        session.state_version = 5  # type: ignore[misc]