from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Mapping

from assistant.memory.shared.metadata import (
    SerializableMetadataValue,
    freeze_metadata,
)
from assistant.memory.shared.temporal import (
    ensure_timezone_aware,
)


class ConversationRole(str, Enum):
    USER = "user"
    ASSISTANT = "assistant"


def _required_text(
    value: str,
    field_name: str,
) -> str:
    normalized = str(value).strip()

    if not normalized:
        raise ValueError(
            f"{field_name} must not be blank."
        )

    return normalized


@dataclass(frozen=True, slots=True)
class ConversationTurn:
    """
    Satu pesan immutable dalam sebuah conversation session.

    Object ini hanya menyimpan urutan dan isi komunikasi.
    Ia tidak menyimpan intent, scenario patch, atau reasoning result.
    """

    turn_id: str
    conversation_id: str
    sequence_number: int
    role: ConversationRole
    content: str
    created_at: datetime
    metadata: Mapping[
        str,
        SerializableMetadataValue,
    ] = field(
        default_factory=dict,
        compare=True,
        repr=False,
    )

    def __post_init__(self) -> None:
        turn_id = _required_text(
            self.turn_id,
            "turn_id",
        )
        conversation_id = _required_text(
            self.conversation_id,
            "conversation_id",
        )
        content = _required_text(
            self.content,
            "content",
        )

        if (
            isinstance(self.sequence_number, bool)
            or not isinstance(self.sequence_number, int)
            or self.sequence_number < 1
        ):
            raise ValueError(
                "sequence_number must be an integer >= 1."
            )

        if not isinstance(self.role, ConversationRole):
            raise ValueError(
                "role must be a valid ConversationRole."
            )

        created_at = ensure_timezone_aware(
            self.created_at,
            "created_at",
        )

        metadata = freeze_metadata(
            self.metadata,
        )

        object.__setattr__(
            self,
            "turn_id",
            turn_id,
        )
        object.__setattr__(
            self,
            "conversation_id",
            conversation_id,
        )
        object.__setattr__(
            self,
            "content",
            content,
        )
        object.__setattr__(
            self,
            "created_at",
            created_at,
        )
        object.__setattr__(
            self,
            "metadata",
            metadata,
        )