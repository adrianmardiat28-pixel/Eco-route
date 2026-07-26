from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Mapping

from assistant.live_data.enums import (
    LiveDataType,
)
from assistant.memory.shared.metadata import (
    SerializableMetadataValue,
    freeze_metadata,
)
from assistant.memory.shared.serialization import (
    serialize_primitive,
)
from assistant.memory.shared.temporal import (
    ensure_timezone_aware,
)


def _required_text(
    value: Any,
    field_name: str,
) -> str:
    normalized = str(
        value or ""
    ).strip()

    if not normalized:
        raise ValueError(
            f"{field_name} must not be blank."
        )

    return normalized


def _optional_text(
    value: Any,
    field_name: str,
) -> str | None:
    if value is None:
        return None

    normalized = str(value).strip()

    if not normalized:
        raise ValueError(
            f"{field_name} must not be blank."
        )

    return normalized


@dataclass(frozen=True, slots=True)
class LiveDataQuery:
    """
    Permintaan terstruktur untuk mengambil live data.
    """

    question: str
    intent: str
    requested_types: tuple[
        LiveDataType,
        ...,
    ]
    requested_at: datetime
    conversation_id: str | None = None
    location_id: str | None = None
    metadata: Mapping[
        str,
        SerializableMetadataValue,
    ] = field(
        default_factory=dict
    )

    def __post_init__(self) -> None:
        question = _required_text(
            self.question,
            "question",
        )
        intent = _required_text(
            self.intent,
            "intent",
        )

        if not isinstance(
            self.requested_types,
            tuple,
        ):
            raise TypeError(
                "requested_types must be a tuple."
            )

        if not all(
            isinstance(
                data_type,
                LiveDataType,
            )
            for data_type in self.requested_types
        ):
            raise TypeError(
                "requested_types must contain "
                "LiveDataType values."
            )

        if (
            len(set(self.requested_types))
            != len(self.requested_types)
        ):
            raise ValueError(
                "requested_types must not "
                "contain duplicates."
            )

        requested_at = ensure_timezone_aware(
            self.requested_at,
            "requested_at",
        )

        conversation_id = _optional_text(
            self.conversation_id,
            "conversation_id",
        )
        location_id = _optional_text(
            self.location_id,
            "location_id",
        )

        metadata = freeze_metadata(
            self.metadata
        )

        object.__setattr__(
            self,
            "question",
            question,
        )
        object.__setattr__(
            self,
            "intent",
            intent,
        )
        object.__setattr__(
            self,
            "requested_at",
            requested_at,
        )
        object.__setattr__(
            self,
            "conversation_id",
            conversation_id,
        )
        object.__setattr__(
            self,
            "location_id",
            location_id,
        )
        object.__setattr__(
            self,
            "metadata",
            metadata,
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "question": self.question,
            "intent": self.intent,
            "requested_types": [
                data_type.value
                for data_type
                in self.requested_types
            ],
            "requested_at": (
                self.requested_at.isoformat()
            ),
            "conversation_id": (
                self.conversation_id
            ),
            "location_id": self.location_id,
            "metadata": serialize_primitive(
                self.metadata
            ),
        }