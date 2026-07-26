from __future__ import annotations


class ConversationStoreError(RuntimeError):
    """Base error untuk seluruh operasi ConversationStore."""


class SessionAlreadyExistsError(ConversationStoreError):
    """Session dengan conversation_id yang sama sudah tersimpan."""


class SessionNotFoundError(ConversationStoreError):
    """Session yang diminta tidak ditemukan."""


class SessionVersionRegressionError(ConversationStoreError):
    """Snapshot session baru memiliki state_version lebih rendah."""


class TurnAlreadyExistsError(ConversationStoreError):
    """Turn dengan turn_id yang sama sudah tersimpan."""


class TurnNotFoundError(ConversationStoreError):
    """Turn yang diminta tidak ditemukan."""


class TurnConversationMismatchError(ConversationStoreError):
    """Turn terkait dengan conversation yang berbeda."""


class TurnSequenceConflictError(ConversationStoreError):
    """Sequence number turn berkonflik dengan turn lain."""


class ScenarioNotFoundError(ConversationStoreError):
    """Scenario untuk conversation belum tersimpan."""


class ScenarioConversationMismatchError(ConversationStoreError):
    """Scenario terkait dengan conversation yang berbeda."""


class ScenarioIdentityMismatchError(ConversationStoreError):
    """Scenario baru memiliki scenario_id yang berbeda."""


class ScenarioVersionRegressionError(ConversationStoreError):
    """Versi scenario baru lebih rendah daripada versi tersimpan."""


class ScenarioVersionConflictError(ConversationStoreError):
    """Versi scenario sama tetapi snapshot-nya berbeda."""