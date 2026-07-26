from datetime import datetime, timedelta, timezone

import pytest

from assistant.memory.context import (
    ConversationContext,
    ConversationContextBuilder,
)
from assistant.memory.domain.conversation_session import (
    ConversationSession,
)
from assistant.memory.domain.conversation_turn import (
    ConversationRole,
    ConversationTurn,
)
from assistant.memory.manager import (
    ConversationSnapshot,
)


UTC_PLUS_7 = timezone(
    timedelta(hours=7)
)


def make_datetime(
    minute: int = 0,
) -> datetime:
    return datetime(
        2026,
        7,
        25,
        10,
        minute,
        tzinfo=UTC_PLUS_7,
    )


def make_session() -> ConversationSession:
    return ConversationSession(
        conversation_id="CONVERSATION-001",
        created_at=make_datetime(),
        updated_at=make_datetime(10),
    )


def make_turn(
    sequence_number: int,
) -> ConversationTurn:
    return ConversationTurn(
        turn_id=f"TURN-{sequence_number:03d}",
        conversation_id="CONVERSATION-001",
        sequence_number=sequence_number,
        role=(
            ConversationRole.USER
            if sequence_number % 2
            else ConversationRole.ASSISTANT
        ),
        content=f"Pesan {sequence_number}",
        created_at=make_datetime(
            sequence_number
        ),
    )


def make_snapshot(
    turn_count: int,
) -> ConversationSnapshot:
    return ConversationSnapshot(
        session=make_session(),
        turns=tuple(
            make_turn(number)
            for number in range(
                1,
                turn_count + 1,
            )
        ),
    )


@pytest.mark.parametrize(
    "value",
    [
        -1,
        True,
        1.5,
        "8",
    ],
)
def test_builder_rejects_invalid_recent_turn_limit(
    value,
) -> None:
    with pytest.raises(
        ValueError,
        match="max_recent_turns",
    ):
        ConversationContextBuilder(
            max_recent_turns=value
        )


def test_builder_default_limit_is_eight() -> None:
    builder = ConversationContextBuilder()

    assert builder.max_recent_turns == 8


def test_builder_returns_conversation_context() -> None:
    builder = ConversationContextBuilder()

    context = builder.build(
        snapshot=make_snapshot(2)
    )

    assert isinstance(
        context,
        ConversationContext,
    )


def test_builder_rejects_invalid_snapshot() -> None:
    builder = ConversationContextBuilder()

    with pytest.raises(
        ValueError,
        match="ConversationSnapshot",
    ):
        builder.build(
            snapshot="invalid"  # type: ignore[arg-type]
        )


def test_builder_keeps_all_turns_below_limit() -> None:
    builder = ConversationContextBuilder(
        max_recent_turns=8
    )

    context = builder.build(
        snapshot=make_snapshot(3)
    )

    assert [
        turn.sequence_number
        for turn in context.recent_turns
    ] == [
        1,
        2,
        3,
    ]


def test_builder_keeps_only_latest_turns() -> None:
    builder = ConversationContextBuilder(
        max_recent_turns=4
    )

    context = builder.build(
        snapshot=make_snapshot(10)
    )

    assert [
        turn.sequence_number
        for turn in context.recent_turns
    ] == [
        7,
        8,
        9,
        10,
    ]


def test_zero_limit_excludes_turn_history() -> None:
    builder = ConversationContextBuilder(
        max_recent_turns=0
    )

    context = builder.build(
        snapshot=make_snapshot(3)
    )

    assert context.recent_turns == ()


def test_build_dict_returns_reasoning_compatible_dict() -> None:
    builder = ConversationContextBuilder(
        max_recent_turns=2
    )

    payload = builder.build_dict(
        snapshot=make_snapshot(4)
    )

    assert isinstance(payload, dict)
    assert (
        payload["conversation_id"]
        == "CONVERSATION-001"
    )
    assert [
        item["sequence_number"]
        for item in payload["recent_turns"]
    ] == [
        3,
        4,
    ]
    assert (
        payload["metadata"]["memory_is_evidence"]
        is False
    )


def test_build_is_deterministic() -> None:
    builder = ConversationContextBuilder(
        max_recent_turns=3
    )
    snapshot = make_snapshot(5)

    first = builder.build_dict(
        snapshot=snapshot
    )
    second = builder.build_dict(
        snapshot=snapshot
    )

    assert first == second