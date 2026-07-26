from __future__ import annotations

from dataclasses import dataclass, field, replace
from datetime import datetime
from enum import Enum
from typing import Mapping

from assistant.memory.shared.metadata import (
    SerializableMetadataValue,
    freeze_metadata,
)
from assistant.memory.shared.temporal import (
    ensure_timezone_aware,
)


class ConversationSessionStatus(str, Enum):
    ACTIVE = "active"
    CLOSED = "closed"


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


def _optional_text(
    value: str | None,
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
class ConversationSession:
    """
    Aggregate root untuk lifecycle satu conversation session.

    Turn tidak disimpan di dalam object ini. Turn diambil melalui
    ConversationStore.
    """

    conversation_id: str
    created_at: datetime
    updated_at: datetime
    status: ConversationSessionStatus = (
        ConversationSessionStatus.ACTIVE
    )
    active_scenario_id: str | None = None
    state_version: int = 0
    metadata: Mapping[
        str,
        SerializableMetadataValue,
    ] = field(
        default_factory=dict,
        compare=True,
        repr=False,
    )

    def __post_init__(self) -> None:
        conversation_id = _required_text(
            self.conversation_id,
            "conversation_id",
        )
        active_scenario_id = _optional_text(
            self.active_scenario_id,
            "active_scenario_id",
        )

        created_at = ensure_timezone_aware(
            self.created_at,
            "created_at",
        )
        updated_at = ensure_timezone_aware(
            self.updated_at,
            "updated_at",
        )

        if updated_at < created_at:
            raise ValueError(
                "updated_at must not be before created_at."
            )

        if (
            isinstance(self.state_version, bool)
            or not isinstance(self.state_version, int)
            or self.state_version < 0
        ):
            raise ValueError(
                "state_version must be an integer >= 0."
            )

        if not isinstance(
            self.status,
            ConversationSessionStatus,
        ):
            raise ValueError(
                "status must be a valid "
                "ConversationSessionStatus."
            )

        if (
            active_scenario_id is not None
            and self.state_version < 1
        ):
            raise ValueError(
                "state_version must be >= 1 when "
                "active_scenario_id is present."
            )

        if (
            active_scenario_id is None
            and self.state_version != 0
        ):
            raise ValueError(
                "active_scenario_id is required when "
                "state_version is greater than zero."
            )

        metadata = freeze_metadata(
            self.metadata,
        )

        object.__setattr__(
            self,
            "conversation_id",
            conversation_id,
        )
        object.__setattr__(
            self,
            "active_scenario_id",
            active_scenario_id,
        )
        object.__setattr__(
            self,
            "created_at",
            created_at,
        )
        object.__setattr__(
            self,
            "updated_at",
            updated_at,
        )
        object.__setattr__(
            self,
            "metadata",
            metadata,
        )

    def close(
        self,
        *,
        closed_at: datetime,
    ) -> ConversationSession:
        """
        Menutup session secara immutable.

        Close bersifat idempotent. Session yang telah CLOSED
        dikembalikan tanpa perubahan.
        """

        if self.status is ConversationSessionStatus.CLOSED:
            return self

        normalized_closed_at = ensure_timezone_aware(
            closed_at,
            "closed_at",
        )

        if normalized_closed_at < self.updated_at:
            raise ValueError(
                "closed_at must not be before updated_at."
            )

        return replace(
            self,
            status=ConversationSessionStatus.CLOSED,
            updated_at=normalized_closed_at,
        )

    def reopen(
        self,
        *,
        reopened_at: datetime,
    ) -> ConversationSession:
        """
        Reopen sengaja tidak didukung pada MVP.
        """

        ensure_timezone_aware(
            reopened_at,
            "reopened_at",
        )

        raise RuntimeError(
            "ConversationSession cannot be reopened in MVP."
        )