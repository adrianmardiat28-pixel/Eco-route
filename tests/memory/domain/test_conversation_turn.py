from dataclasses import FrozenInstanceError
from datetime import datetime, timedelta, timezone

import pytest

from assistant.memory.domain.conversation_turn import (
    ConversationRole,
    ConversationTurn,
)


UTC_PLUS_7 = timezone(timedelta(hours=7))


def make_datetime(
    hour: int = 10,
) -> datetime:
    return datetime(
        2026,
        7,
        25,
        hour,
        0,
        tzinfo=UTC_PLUS_7,
    )


def test_valid_user_turn_is_accepted() -> None:
    turn = ConversationTurn(
        turn_id="TURN-001",
        conversation_id="CONV-001",
        sequence_number=1,
        role=ConversationRole.USER,
        content="Ada festival besar besok malam.",
        created_at=make_datetime(),
    )

    assert turn.turn_id == "TURN-001"
    assert turn.conversation_id == "CONV-001"
    assert turn.sequence_number == 1
    assert turn.role is ConversationRole.USER
    assert turn.content == "Ada festival besar besok malam."


def test_valid_assistant_turn_is_accepted() -> None:
    turn = ConversationTurn(
        turn_id="TURN-002",
        conversation_id="CONV-001",
        sequence_number=2,
        role=ConversationRole.ASSISTANT,
        content="Berapa perkiraan jumlah pengunjung?",
        created_at=make_datetime(),
    )

    assert turn.role is ConversationRole.ASSISTANT


@pytest.mark.parametrize(
    "turn_id",
    [
        "",
        " ",
        "\n",
        "\t",
    ],
)
def test_blank_turn_id_is_rejected(
    turn_id: str,
) -> None:
    with pytest.raises(
        ValueError,
        match="turn_id",
    ):
        ConversationTurn(
            turn_id=turn_id,
            conversation_id="CONV-001",
            sequence_number=1,
            role=ConversationRole.USER,
            content="Pesan",
            created_at=make_datetime(),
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
def test_blank_conversation_id_is_rejected(
    conversation_id: str,
) -> None:
    with pytest.raises(
        ValueError,
        match="conversation_id",
    ):
        ConversationTurn(
            turn_id="TURN-001",
            conversation_id=conversation_id,
            sequence_number=1,
            role=ConversationRole.USER,
            content="Pesan",
            created_at=make_datetime(),
        )


@pytest.mark.parametrize(
    "sequence_number",
    [
        0,
        -1,
        -10,
    ],
)
def test_sequence_number_below_one_is_rejected(
    sequence_number: int,
) -> None:
    with pytest.raises(
        ValueError,
        match="sequence_number",
    ):
        ConversationTurn(
            turn_id="TURN-001",
            conversation_id="CONV-001",
            sequence_number=sequence_number,
            role=ConversationRole.USER,
            content="Pesan",
            created_at=make_datetime(),
        )


def test_boolean_sequence_number_is_rejected() -> None:
    with pytest.raises(
        ValueError,
        match="sequence_number",
    ):
        ConversationTurn(
            turn_id="TURN-001",
            conversation_id="CONV-001",
            sequence_number=True,  # type: ignore[arg-type]
            role=ConversationRole.USER,
            content="Pesan",
            created_at=make_datetime(),
        )


@pytest.mark.parametrize(
    "content",
    [
        "",
        " ",
        "\n",
        "\t",
    ],
)
def test_blank_content_is_rejected(
    content: str,
) -> None:
    with pytest.raises(
        ValueError,
        match="content",
    ):
        ConversationTurn(
            turn_id="TURN-001",
            conversation_id="CONV-001",
            sequence_number=1,
            role=ConversationRole.USER,
            content=content,
            created_at=make_datetime(),
        )


def test_naive_created_at_is_rejected() -> None:
    with pytest.raises(
        ValueError,
        match="timezone-aware",
    ):
        ConversationTurn(
            turn_id="TURN-001",
            conversation_id="CONV-001",
            sequence_number=1,
            role=ConversationRole.USER,
            content="Pesan",
            created_at=datetime(2026, 7, 25, 10, 0),
        )


def test_text_fields_are_trimmed() -> None:
    turn = ConversationTurn(
        turn_id="  TURN-001  ",
        conversation_id="  CONV-001  ",
        sequence_number=1,
        role=ConversationRole.USER,
        content="  Pesan pengguna  ",
        created_at=make_datetime(),
    )

    assert turn.turn_id == "TURN-001"
    assert turn.conversation_id == "CONV-001"
    assert turn.content == "Pesan pengguna"


def test_metadata_is_frozen_defensively() -> None:
    source_metadata = {
        "extraction": {
            "language": "id",
        },
        "labels": [
            "scenario",
            "event",
        ],
    }

    turn = ConversationTurn(
        turn_id="TURN-001",
        conversation_id="CONV-001",
        sequence_number=1,
        role=ConversationRole.USER,
        content="Pesan",
        created_at=make_datetime(),
        metadata=source_metadata,
    )

    source_metadata["extraction"]["language"] = "en"
    source_metadata["labels"].append("changed")

    assert turn.metadata["extraction"]["language"] == "id"
    assert turn.metadata["labels"] == (
        "scenario",
        "event",
    )


def test_conversation_turn_is_immutable() -> None:
    turn = ConversationTurn(
        turn_id="TURN-001",
        conversation_id="CONV-001",
        sequence_number=1,
        role=ConversationRole.USER,
        content="Pesan",
        created_at=make_datetime(),
    )

    with pytest.raises(FrozenInstanceError):
        turn.content = "Diubah"  # type: ignore[misc]