from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from assistant.memory.domain.conversation_session import (
    ConversationSession,
)
from assistant.memory.domain.conversation_turn import (
    ConversationTurn,
)
from assistant.memory.domain.scenario_state import (
    ScenarioState,
)
from assistant.memory.shared.serialization import (
    serialize_primitive,
)


@dataclass(frozen=True, slots=True)
class ConversationContext:
    """
    Selected conversation memory untuk reasoning pipeline.

    Context ini bukan evidence dan tidak boleh dimasukkan ke
    EvidenceBuilder sebagai knowledge faktual.
    """

    session: ConversationSession
    recent_turns: tuple[ConversationTurn, ...] = ()
    scenario: ScenarioState | None = None

    def __post_init__(self) -> None:
        if not isinstance(
            self.session,
            ConversationSession,
        ):
            raise ValueError(
                "session must be a ConversationSession."
            )

        turns = tuple(self.recent_turns)

        for turn in turns:
            if not isinstance(
                turn,
                ConversationTurn,
            ):
                raise ValueError(
                    "Each recent turn must be a "
                    "ConversationTurn."
                )

            if (
                turn.conversation_id
                != self.session.conversation_id
            ):
                raise ValueError(
                    "Turn conversation_id must match "
                    "the context session."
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
                "the context session."
            )

        if self.scenario is None:
            if (
                self.session.active_scenario_id
                is not None
            ):
                raise ValueError(
                    "scenario is required when the "
                    "session has active_scenario_id."
                )

            if self.session.state_version != 0:
                raise ValueError(
                    "Session state_version must be zero "
                    "when context has no scenario."
                )

        else:
            if (
                self.session.active_scenario_id
                != self.scenario.scenario_id
            ):
                raise ValueError(
                    "Session active_scenario_id must "
                    "match scenario_id."
                )

            if (
                self.session.state_version
                != self.scenario.version
            ):
                raise ValueError(
                    "Session state_version must match "
                    "scenario version."
                )

        object.__setattr__(
            self,
            "recent_turns",
            ordered_turns,
        )

    @property
    def conversation_id(self) -> str:
        return self.session.conversation_id

    @property
    def turn_count(self) -> int:
        return len(self.recent_turns)

    @property
    def has_scenario(self) -> bool:
        return self.scenario is not None

    def to_dict(self) -> dict[str, Any]:
        return {
            "conversation_id": self.conversation_id,
            "session": self._serialize_session(),
            "recent_turns": [
                self._serialize_turn(turn)
                for turn in self.recent_turns
            ],
            "scenario": self._serialize_scenario(),
            "metadata": {
                "context_type": (
                    "conversation_memory"
                ),
                "memory_is_evidence": False,
                "recent_turn_count": (
                    self.turn_count
                ),
            },
        }

    def _serialize_session(
        self,
    ) -> dict[str, Any]:
        serialized_metadata = serialize_primitive(
            dict(self.session.metadata)
        )

        if not isinstance(
            serialized_metadata,
            dict,
        ):
            raise TypeError(
                "Session metadata must serialize "
                "to a mapping."
            )

        return {
            "status": self.session.status.value,
            "state_version": (
                self.session.state_version
            ),
            "active_scenario_id": (
                self.session.active_scenario_id
            ),
            "created_at": serialize_primitive(
                self.session.created_at
            ),
            "updated_at": serialize_primitive(
                self.session.updated_at
            ),
            "metadata": serialized_metadata,
        }

    @staticmethod
    def _serialize_turn(
        turn: ConversationTurn,
    ) -> dict[str, Any]:
        serialized_metadata = serialize_primitive(
            dict(turn.metadata)
        )

        if not isinstance(
            serialized_metadata,
            dict,
        ):
            raise TypeError(
                "Turn metadata must serialize "
                "to a mapping."
            )

        return {
            "turn_id": turn.turn_id,
            "sequence_number": (
                turn.sequence_number
            ),
            "role": turn.role.value,
            "content": turn.content,
            "created_at": serialize_primitive(
                turn.created_at
            ),
            "metadata": serialized_metadata,
        }

    def _serialize_scenario(
        self,
    ) -> dict[str, Any] | None:
        scenario = self.scenario

        if scenario is None:
            return None

        constraints = scenario.constraints
        objectives = scenario.objectives
        assumptions = scenario.assumptions

        return {
            "scenario_id": scenario.scenario_id,
            "version": scenario.version,
            "status": scenario.status.value,
            "created_at": serialize_primitive(
                scenario.created_at
            ),
            "updated_at": serialize_primitive(
                scenario.updated_at
            ),
            "last_updated_by_turn_id": (
                scenario.last_updated_by_turn_id
            ),
            "event_context": (
                scenario.event_context.to_dict()
                if scenario.event_context is not None
                else None
            ),
            "spatial_context": (
                scenario.spatial_context.to_dict()
                if scenario.spatial_context is not None
                else None
            ),
            "temporal_context": (
                scenario.temporal_context.to_dict()
                if scenario.temporal_context is not None
                else None
            ),
            "environmental_context": (
                scenario.environmental_context.to_dict()
                if (
                    scenario.environmental_context
                    is not None
                )
                else None
            ),
            "waste_context": (
                scenario.waste_context.to_dict()
                if scenario.waste_context is not None
                else None
            ),
            "resource_context": (
                scenario.resource_context.to_dict()
                if scenario.resource_context is not None
                else None
            ),
            "constraints": {
                "active": [
                    item.to_dict()
                    for item in (
                        constraints.active_constraints
                        if constraints is not None
                        else ()
                    )
                ],
                "violated": [
                    item.to_dict()
                    for item in (
                        constraints.violated_constraints
                        if constraints is not None
                        else ()
                    )
                ],
            },
            "objectives": {
                "active": [
                    item.to_dict()
                    for item in (
                        objectives.active_objectives
                        if objectives is not None
                        else ()
                    )
                ],
                "unmet": [
                    item.to_dict()
                    for item in (
                        objectives.unmet_objectives
                        if objectives is not None
                        else ()
                    )
                ],
            },
            "assumptions": {
                "proposed": [
                    item.to_dict()
                    for item in (
                        assumptions.proposed_assumptions
                        if assumptions is not None
                        else ()
                    )
                ],
                "confirmed": [
                    item.to_dict()
                    for item in (
                        assumptions.confirmed_assumptions
                        if assumptions is not None
                        else ()
                    )
                ],
            },
        }