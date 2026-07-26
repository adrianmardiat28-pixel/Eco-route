from __future__ import annotations

from dataclasses import replace
from datetime import datetime
from typing import Mapping

from assistant.memory.domain.conversation_session import (
    ConversationSession,
    ConversationSessionStatus,
)
from assistant.memory.domain.conversation_turn import (
    ConversationRole,
    ConversationTurn,
)
from assistant.memory.domain.scenario_patch import (
    ScenarioPatch,
    ScenarioUpdater,
)
from assistant.memory.domain.scenario_state import (
    ScenarioState,
)
from assistant.memory.manager.errors import (
    ScenarioAlreadyInitializedError,
    ScenarioNotInitializedError,
    SessionClosedError,
)
from assistant.memory.manager.snapshot import (
    ConversationSnapshot,
)
from assistant.memory.shared.metadata import (
    SerializableMetadataValue,
)
from assistant.memory.store.errors import (
    ScenarioNotFoundError,
)
from assistant.memory.store.protocol import (
    ConversationStore,
)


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


class MemoryManager:
    """
    Mengorkestrasi lifecycle conversation memory.

    Manager tidak melakukan context extraction, retrieval,
    reasoning, atau LLM invocation.
    """

    def __init__(
        self,
        *,
        store: ConversationStore,
    ) -> None:
        if not isinstance(
            store,
            ConversationStore,
        ):
            raise ValueError(
                "store must implement ConversationStore."
            )

        self._store = store

    @property
    def store(self) -> ConversationStore:
        return self._store

    def start_session(
        self,
        *,
        conversation_id: str,
        started_at: datetime,
        metadata: Mapping[
            str,
            SerializableMetadataValue,
        ] | None = None,
    ) -> ConversationSession:
        session = ConversationSession(
            conversation_id=_required_text(
                conversation_id,
                "conversation_id",
            ),
            created_at=started_at,
            updated_at=started_at,
            metadata=(
                metadata
                if metadata is not None
                else {}
            ),
        )

        self._store.create_session(
            session
        )

        return session

    def record_turn(
        self,
        *,
        conversation_id: str,
        turn_id: str,
        role: ConversationRole,
        content: str,
        created_at: datetime,
        metadata: Mapping[
            str,
            SerializableMetadataValue,
        ] | None = None,
    ) -> ConversationTurn:
        normalized_id = _required_text(
            conversation_id,
            "conversation_id",
        )

        session = self._require_active_session(
            normalized_id
        )

        turns = self._store.get_turns(
            normalized_id
        )

        next_sequence = (
            turns[-1].sequence_number + 1
            if turns
            else 1
        )

        turn = ConversationTurn(
            turn_id=turn_id,
            conversation_id=normalized_id,
            sequence_number=next_sequence,
            role=role,
            content=content,
            created_at=created_at,
            metadata=(
                metadata
                if metadata is not None
                else {}
            ),
        )

        self._store.append_turn(
            normalized_id,
            turn,
        )

        if created_at > session.updated_at:
            updated_session = replace(
                session,
                updated_at=created_at,
            )

            self._store.save_session(
                updated_session
            )

        return turn

    def initialize_scenario(
        self,
        *,
        conversation_id: str,
        scenario_id: str,
        created_at: datetime,
        source_turn_id: str | None = None,
        metadata: Mapping[
            str,
            SerializableMetadataValue,
        ] | None = None,
    ) -> ScenarioState:
        normalized_id = _required_text(
            conversation_id,
            "conversation_id",
        )

        session = self._require_active_session(
            normalized_id
        )

        if (
            session.active_scenario_id
            is not None
            or self._store.has_scenario(
                normalized_id
            )
        ):
            raise ScenarioAlreadyInitializedError(
                "Conversation already has an "
                "initialized scenario."
            )

        scenario = ScenarioState(
            scenario_id=scenario_id,
            conversation_id=normalized_id,
            version=1,
            created_at=created_at,
            updated_at=created_at,
            last_updated_by_turn_id=(
                source_turn_id
            ),
            metadata=(
                metadata
                if metadata is not None
                else {}
            ),
        )

        self._store.save_scenario(
            normalized_id,
            scenario,
        )

        updated_session = replace(
            session,
            active_scenario_id=(
                scenario.scenario_id
            ),
            state_version=scenario.version,
            updated_at=max(
                session.updated_at,
                created_at,
            ),
        )

        self._store.save_session(
            updated_session
        )

        return scenario

    def apply_scenario_patch(
        self,
        *,
        conversation_id: str,
        patch: ScenarioPatch,
    ) -> ScenarioState:
        normalized_id = _required_text(
            conversation_id,
            "conversation_id",
        )

        session = self._require_active_session(
            normalized_id
        )

        try:
            current = self._store.get_scenario(
                normalized_id
            )
        except ScenarioNotFoundError as exc:
            raise ScenarioNotInitializedError(
                "Conversation does not have an "
                "initialized scenario."
            ) from exc

        updated = ScenarioUpdater.apply(
            current,
            patch,
        )

        self._store.save_scenario(
            normalized_id,
            updated,
        )

        updated_session = replace(
            session,
            active_scenario_id=(
                updated.scenario_id
            ),
            state_version=updated.version,
            updated_at=max(
                session.updated_at,
                updated.updated_at,
            ),
        )

        self._store.save_session(
            updated_session
        )

        return updated

    def get_snapshot(
        self,
        conversation_id: str,
    ) -> ConversationSnapshot:
        normalized_id = _required_text(
            conversation_id,
            "conversation_id",
        )

        session = self._store.get_session(
            normalized_id
        )
        turns = self._store.get_turns(
            normalized_id
        )

        scenario: ScenarioState | None

        if self._store.has_scenario(
            normalized_id
        ):
            scenario = self._store.get_scenario(
                normalized_id
            )
        else:
            scenario = None

        return ConversationSnapshot(
            session=session,
            turns=turns,
            scenario=scenario,
        )

    def close_session(
        self,
        *,
        conversation_id: str,
        closed_at: datetime,
    ) -> ConversationSession:
        normalized_id = _required_text(
            conversation_id,
            "conversation_id",
        )

        session = self._store.get_session(
            normalized_id
        )

        closed = session.close(
            closed_at=closed_at
        )

        if closed is not session:
            self._store.save_session(
                closed
            )

        return closed

    def clear_session(
        self,
        conversation_id: str,
    ) -> None:
        self._store.clear_session(
            _required_text(
                conversation_id,
                "conversation_id",
            )
        )

    def _require_active_session(
        self,
        conversation_id: str,
    ) -> ConversationSession:
        session = self._store.get_session(
            conversation_id
        )

        if (
            session.status
            is ConversationSessionStatus.CLOSED
        ):
            raise SessionClosedError(
                "Cannot modify a closed "
                "conversation session."
            )

        return session