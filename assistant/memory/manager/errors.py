from __future__ import annotations


class MemoryManagerError(RuntimeError):
    """Base error untuk operasi MemoryManager."""


class ScenarioAlreadyInitializedError(
    MemoryManagerError
):
    """Conversation sudah memiliki active scenario."""


class ScenarioNotInitializedError(
    MemoryManagerError
):
    """Conversation belum memiliki scenario."""


class SessionClosedError(
    MemoryManagerError
):
    """Operasi write dilakukan pada session yang telah ditutup."""