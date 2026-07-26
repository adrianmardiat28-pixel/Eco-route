from __future__ import annotations

from typing import Protocol, runtime_checkable

from assistant.memory.domain.conversation_session import (
    ConversationSession,
)
from assistant.memory.domain.conversation_turn import (
    ConversationTurn,
)
from assistant.memory.domain.scenario_state import (
    ScenarioState,
)


@runtime_checkable
class ConversationStore(Protocol):
    """
    Kontrak penyimpanan memory percakapan.

    Implementasi tidak melakukan extraction, reasoning,
    patch generation, ataupun prompt construction.
    """

    def create_session(
        self,
        session: ConversationSession,
    ) -> None:
        """Menyimpan session baru."""

    def get_session(
        self,
        conversation_id: str,
    ) -> ConversationSession:
        """Mengambil session yang sudah tersimpan."""

    def save_session(
        self,
        session: ConversationSession,
    ) -> None:
        """Mengganti snapshot session yang sudah ada."""

    def has_session(
        self,
        conversation_id: str,
    ) -> bool:
        """Memeriksa keberadaan session tanpa exception."""

    def append_turn(
        self,
        conversation_id: str,
        turn: ConversationTurn,
    ) -> None:
        """Menambahkan turn baru ke session."""

    def get_turn(
        self,
        conversation_id: str,
        turn_id: str,
    ) -> ConversationTurn:
        """Mengambil satu turn berdasarkan ID."""

    def get_turns(
        self,
        conversation_id: str,
    ) -> tuple[ConversationTurn, ...]:
        """Mengambil seluruh turn secara deterministik."""

    def save_scenario(
        self,
        conversation_id: str,
        scenario: ScenarioState,
    ) -> None:
        """Menyimpan snapshot scenario terbaru."""

    def get_scenario(
        self,
        conversation_id: str,
    ) -> ScenarioState:
        """Mengambil snapshot scenario terbaru."""

    def has_scenario(
        self,
        conversation_id: str,
    ) -> bool:
        """Memeriksa keberadaan scenario tanpa exception."""

    def clear_session(
        self,
        conversation_id: str,
    ) -> None:
        """Menghapus session, turns, dan scenario terkait."""

    def clear_all(self) -> None:
        """Menghapus seluruh data dari store."""