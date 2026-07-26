from __future__ import annotations

from assistant.memory.context.models import (
    ConversationContext,
)
from assistant.memory.manager.snapshot import (
    ConversationSnapshot,
)


class ConversationContextBuilder:
    """
    Memilih conversation memory yang relevan untuk reasoning.

    Builder tidak melakukan retrieval, extraction, reasoning,
    scenario mutation, atau evidence generation.
    """

    def __init__(
        self,
        *,
        max_recent_turns: int = 8,
    ) -> None:
        if (
            isinstance(max_recent_turns, bool)
            or not isinstance(
                max_recent_turns,
                int,
            )
            or max_recent_turns < 0
        ):
            raise ValueError(
                "max_recent_turns must be an "
                "integer >= 0."
            )

        self._max_recent_turns = (
            max_recent_turns
        )

    @property
    def max_recent_turns(self) -> int:
        return self._max_recent_turns

    def build(
        self,
        *,
        snapshot: ConversationSnapshot,
    ) -> ConversationContext:
        if not isinstance(
            snapshot,
            ConversationSnapshot,
        ):
            raise ValueError(
                "snapshot must be a "
                "ConversationSnapshot."
            )

        recent_turns = self._select_recent_turns(
            snapshot
        )

        return ConversationContext(
            session=snapshot.session,
            recent_turns=recent_turns,
            scenario=snapshot.scenario,
        )

    def build_dict(
        self,
        *,
        snapshot: ConversationSnapshot,
    ) -> dict[str, object]:
        """
        Convenience method untuk ReasoningContext.
        """

        return self.build(
            snapshot=snapshot
        ).to_dict()

    def _select_recent_turns(
        self,
        snapshot: ConversationSnapshot,
    ) -> tuple:
        if self._max_recent_turns == 0:
            return ()

        return snapshot.turns[
            -self._max_recent_turns:
        ]