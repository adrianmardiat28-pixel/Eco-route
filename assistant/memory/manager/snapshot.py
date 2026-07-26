from __future__ import annotations

from dataclasses import dataclass

from assistant.memory.domain.conversation_session import (
    ConversationSession,
)
from assistant.memory.domain.conversation_turn import (
    ConversationTurn,
)
from assistant.memory.domain.scenario_state import (
    ScenarioState,
)


@dataclass(frozen=True, slots=True)
class ConversationSnapshot:
    """
    Snapshot immutable dari seluruh memory satu conversation.

    Snapshot tidak melakukan reasoning atau context extraction.
    """

    session: ConversationSession
    turns: tuple[ConversationTurn, ...]
    scenario: ScenarioState | None = None

    def __post_init__(self) -> None:
        if not isinstance(
            self.session,
            ConversationSession,
        ):
            raise ValueError(
                "session must be a ConversationSession."
            )

        turns = tuple(self.turns)

        for turn in turns:
            if not isinstance(
                turn,
                ConversationTurn,
            ):
                raise ValueError(
                    "Each turn must be a ConversationTurn."
                )

            if (
                turn.conversation_id
                != self.session.conversation_id
            ):
                raise ValueError(
                    "Turn conversation_id must match "
                    "snapshot session."
                )

        if (
            self.scenario is not None
            and not isinstance(
                self.scenario,
                ScenarioState,
            )
        ):
            raise ValueError(
                "scenario must be a ScenarioState."
            )

        if (
            self.scenario is not None
            and self.scenario.conversation_id
            != self.session.conversation_id
        ):
            raise ValueError(
                "Scenario conversation_id must match "
                "snapshot session."
            )

        ordered_turns = tuple(
            sorted(
                turns,
                key=lambda item: (
                    item.sequence_number,
                    item.created_at,
                    item.turn_id,
                ),
            )
        )

        object.__setattr__(
            self,
            "turns",
            ordered_turns,
        )

    @property
    def conversation_id(self) -> str:
        return self.session.conversation_id

    @property
    def turn_count(self) -> int:
        return len(self.turns)

    @property
    def has_scenario(self) -> bool:
        return self.scenario is not None

    @property
    def latest_turn(
        self,
    ) -> ConversationTurn | None:
        if not self.turns:
            return None

        return self.turns[-1]