from __future__ import annotations

from assistant.memory.domain.conversation_session import (
    ConversationSession,
)
from assistant.memory.domain.conversation_turn import (
    ConversationTurn,
)
from assistant.memory.domain.scenario_state import (
    ScenarioState,
)
from assistant.memory.store.errors import (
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


class InMemoryConversationStore:
    """
    Session-only ConversationStore implementation.

    Seluruh state disimpan di dalam process memory. Store ini
    tidak melakukan persistence, extraction, reasoning, atau
    scenario mutation.
    """

    def __init__(self) -> None:
        self._sessions: dict[
            str,
            ConversationSession,
        ] = {}

        self._turns: dict[
            str,
            dict[str, ConversationTurn],
        ] = {}

        self._scenarios: dict[
            str,
            ScenarioState,
        ] = {}

    def create_session(
        self,
        session: ConversationSession,
    ) -> None:
        if not isinstance(
            session,
            ConversationSession,
        ):
            raise ValueError(
                "session must be a ConversationSession."
            )

        conversation_id = (
            session.conversation_id
        )

        if conversation_id in self._sessions:
            raise SessionAlreadyExistsError(
                "Conversation session already exists: "
                f"{conversation_id}."
            )

        self._sessions[
            conversation_id
        ] = session

        self._turns[
            conversation_id
        ] = {}

    def get_session(
        self,
        conversation_id: str,
    ) -> ConversationSession:
        normalized_id = _required_text(
            conversation_id,
            "conversation_id",
        )

        session = self._sessions.get(
            normalized_id
        )

        if session is None:
            raise SessionNotFoundError(
                "Conversation session not found: "
                f"{normalized_id}."
            )

        return session

    def save_session(
        self,
        session: ConversationSession,
    ) -> None:
        if not isinstance(
            session,
            ConversationSession,
        ):
            raise ValueError(
                "session must be a ConversationSession."
            )

        current = self.get_session(
            session.conversation_id
        )

        if (
            session.created_at
            != current.created_at
        ):
            raise ValueError(
                "Session created_at cannot be changed."
            )

        if (
            session.updated_at
            < current.updated_at
        ):
            raise ValueError(
                "Session updated_at must not move "
                "backwards."
            )

        if (
            session.state_version
            < current.state_version
        ):
            raise SessionVersionRegressionError(
                "Session state_version must not "
                "regress from "
                f"{current.state_version} to "
                f"{session.state_version}."
            )

        self._sessions[
            session.conversation_id
        ] = session

    def has_session(
        self,
        conversation_id: str,
    ) -> bool:
        normalized_id = _required_text(
            conversation_id,
            "conversation_id",
        )

        return normalized_id in self._sessions

    def append_turn(
        self,
        conversation_id: str,
        turn: ConversationTurn,
    ) -> None:
        normalized_id = _required_text(
            conversation_id,
            "conversation_id",
        )

        self.get_session(
            normalized_id
        )

        if not isinstance(
            turn,
            ConversationTurn,
        ):
            raise ValueError(
                "turn must be a ConversationTurn."
            )

        if (
            turn.conversation_id
            != normalized_id
        ):
            raise TurnConversationMismatchError(
                "Turn conversation_id "
                f"{turn.conversation_id} does not "
                "match store conversation_id "
                f"{normalized_id}."
            )

        turns = self._turns[
            normalized_id
        ]

        if turn.turn_id in turns:
            raise TurnAlreadyExistsError(
                "Conversation turn already exists: "
                f"{turn.turn_id}."
            )

        for existing_turn in turns.values():
            if (
                existing_turn.sequence_number
                == turn.sequence_number
            ):
                raise TurnSequenceConflictError(
                    "Conversation already contains "
                    "sequence_number "
                    f"{turn.sequence_number}."
                )

        turns[
            turn.turn_id
        ] = turn

    def get_turn(
        self,
        conversation_id: str,
        turn_id: str,
    ) -> ConversationTurn:
        normalized_id = _required_text(
            conversation_id,
            "conversation_id",
        )
        normalized_turn_id = _required_text(
            turn_id,
            "turn_id",
        )

        self.get_session(
            normalized_id
        )

        turn = self._turns[
            normalized_id
        ].get(
            normalized_turn_id
        )

        if turn is None:
            raise TurnNotFoundError(
                "Conversation turn not found: "
                f"{normalized_turn_id}."
            )

        return turn

    def get_turns(
        self,
        conversation_id: str,
    ) -> tuple[ConversationTurn, ...]:
        normalized_id = _required_text(
            conversation_id,
            "conversation_id",
        )

        self.get_session(
            normalized_id
        )

        turns = self._turns[
            normalized_id
        ].values()

        return tuple(
            sorted(
                turns,
                key=lambda turn: (
                    turn.sequence_number,
                    turn.created_at,
                    turn.turn_id,
                ),
            )
        )

    def save_scenario(
        self,
        conversation_id: str,
        scenario: ScenarioState,
    ) -> None:
        normalized_id = _required_text(
            conversation_id,
            "conversation_id",
        )

        self.get_session(
            normalized_id
        )

        if not isinstance(
            scenario,
            ScenarioState,
        ):
            raise ValueError(
                "scenario must be a ScenarioState."
            )

        if (
            scenario.conversation_id
            != normalized_id
        ):
            raise ScenarioConversationMismatchError(
                "Scenario conversation_id "
                f"{scenario.conversation_id} does not "
                "match store conversation_id "
                f"{normalized_id}."
            )

        current = self._scenarios.get(
            normalized_id
        )

        if current is None:
            self._scenarios[
                normalized_id
            ] = scenario
            return

        if (
            scenario.scenario_id
            != current.scenario_id
        ):
            raise ScenarioIdentityMismatchError(
                "Scenario identity cannot change from "
                f"{current.scenario_id} to "
                f"{scenario.scenario_id}."
            )

        if scenario.version < current.version:
            raise ScenarioVersionRegressionError(
                "Scenario version regression: "
                f"received version {scenario.version}, "
                f"current version is {current.version}."
            )

        if (
            scenario.version
            == current.version
        ):
            if scenario == current:
                return

            raise ScenarioVersionConflictError(
                "Different scenario snapshot already "
                "exists for version "
                f"{scenario.version}."
            )

        self._scenarios[
            normalized_id
        ] = scenario

    def get_scenario(
        self,
        conversation_id: str,
    ) -> ScenarioState:
        normalized_id = _required_text(
            conversation_id,
            "conversation_id",
        )

        self.get_session(
            normalized_id
        )

        scenario = self._scenarios.get(
            normalized_id
        )

        if scenario is None:
            raise ScenarioNotFoundError(
                "Scenario not found for conversation: "
                f"{normalized_id}."
            )

        return scenario

    def has_scenario(
        self,
        conversation_id: str,
    ) -> bool:
        normalized_id = _required_text(
            conversation_id,
            "conversation_id",
        )

        self.get_session(
            normalized_id
        )

        return normalized_id in self._scenarios

    def clear_session(
        self,
        conversation_id: str,
    ) -> None:
        normalized_id = _required_text(
            conversation_id,
            "conversation_id",
        )

        self.get_session(
            normalized_id
        )

        del self._sessions[
            normalized_id
        ]

        self._turns.pop(
            normalized_id,
            None,
        )

        self._scenarios.pop(
            normalized_id,
            None,
        )

    def clear_all(self) -> None:
        self._sessions.clear()
        self._turns.clear()
        self._scenarios.clear()