from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Mapping

from assistant.live_data.enums import (
    LiveDataStatus,
    LiveDataType,
)
from assistant.live_data.query import (
    LiveDataQuery,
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


def _normalize_confidence(
    value: Any,
) -> float:
    if isinstance(value, bool):
        raise TypeError(
            "confidence must be a number."
        )

    if not isinstance(
        value,
        (int, float),
    ):
        raise TypeError(
            "confidence must be a number."
        )

    normalized = float(value)

    if not 0.0 <= normalized <= 1.0:
        raise ValueError(
            "confidence must be between 0.0 and 1.0."
        )

    return normalized


@dataclass(frozen=True, slots=True)
class LiveDataRecord:
    """
    Satu observasi live data yang siap dijadikan evidence.
    """

    record_id: str
    data_type: LiveDataType
    content: str
    source: str
    observed_at: datetime
    confidence: float = 1.0
    metadata: Mapping[
        str,
        SerializableMetadataValue,
    ] = field(
        default_factory=dict
    )

    def __post_init__(self) -> None:
        record_id = _required_text(
            self.record_id,
            "record_id",
        )
        content = _required_text(
            self.content,
            "content",
        )
        source = _required_text(
            self.source,
            "source",
        )

        if not isinstance(
            self.data_type,
            LiveDataType,
        ):
            raise TypeError(
                "data_type must be LiveDataType."
            )

        observed_at = ensure_timezone_aware(
            self.observed_at,
            "observed_at",
        )

        confidence = _normalize_confidence(
            self.confidence
        )

        metadata = freeze_metadata(
            self.metadata
        )

        object.__setattr__(
            self,
            "record_id",
            record_id,
        )
        object.__setattr__(
            self,
            "content",
            content,
        )
        object.__setattr__(
            self,
            "source",
            source,
        )
        object.__setattr__(
            self,
            "observed_at",
            observed_at,
        )
        object.__setattr__(
            self,
            "confidence",
            confidence,
        )
        object.__setattr__(
            self,
            "metadata",
            metadata,
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "record_id": self.record_id,
            "data_type": self.data_type.value,
            "content": self.content,
            "source": self.source,
            "observed_at": (
                self.observed_at.isoformat()
            ),
            "confidence": self.confidence,
            "metadata": serialize_primitive(
                self.metadata
            ),
        }


@dataclass(frozen=True, slots=True)
class LiveDataSnapshot:
    """
    Hasil pengambilan data dari satu provider.
    """

    query: LiveDataQuery
    records: tuple[
        LiveDataRecord,
        ...,
    ]
    fetched_at: datetime
    provider_name: str
    status: LiveDataStatus
    errors: tuple[str, ...] = ()
    metadata: Mapping[
        str,
        SerializableMetadataValue,
    ] = field(
        default_factory=dict
    )

    def __post_init__(self) -> None:
        if not isinstance(
            self.query,
            LiveDataQuery,
        ):
            raise TypeError(
                "query must be LiveDataQuery."
            )

        if not isinstance(
            self.records,
            tuple,
        ):
            raise TypeError(
                "records must be a tuple."
            )

        if not all(
            isinstance(
                record,
                LiveDataRecord,
            )
            for record in self.records
        ):
            raise TypeError(
                "records must contain "
                "LiveDataRecord values."
            )

        record_ids = [
            record.record_id
            for record in self.records
        ]

        if len(set(record_ids)) != len(record_ids):
            raise ValueError(
                "record_id values must be unique."
            )

        fetched_at = ensure_timezone_aware(
            self.fetched_at,
            "fetched_at",
        )

        provider_name = _required_text(
            self.provider_name,
            "provider_name",
        )

        if not isinstance(
            self.status,
            LiveDataStatus,
        ):
            raise TypeError(
                "status must be LiveDataStatus."
            )

        normalized_errors = tuple(
            _required_text(
                error,
                "error",
            )
            for error in self.errors
        )

        for record in self.records:
            if record.observed_at > fetched_at:
                raise ValueError(
                    "record observed_at must not be "
                    "after fetched_at."
                )

        if (
            self.status
            is LiveDataStatus.AVAILABLE
            and not self.records
        ):
            raise ValueError(
                "AVAILABLE snapshot requires records."
            )

        if (
            self.status
            is LiveDataStatus.PARTIAL
        ):
            if not self.records:
                raise ValueError(
                    "PARTIAL snapshot requires records."
                )

            if not normalized_errors:
                raise ValueError(
                    "PARTIAL snapshot requires errors."
                )

        if (
            self.status
            is LiveDataStatus.UNAVAILABLE
        ):
            if self.records:
                raise ValueError(
                    "UNAVAILABLE snapshot must not "
                    "contain records."
                )

            if not normalized_errors:
                raise ValueError(
                    "UNAVAILABLE snapshot requires errors."
                )

        metadata = freeze_metadata(
            self.metadata
        )

        object.__setattr__(
            self,
            "fetched_at",
            fetched_at,
        )
        object.__setattr__(
            self,
            "provider_name",
            provider_name,
        )
        object.__setattr__(
            self,
            "errors",
            normalized_errors,
        )
        object.__setattr__(
            self,
            "metadata",
            metadata,
        )

    @property
    def record_count(self) -> int:
        return len(self.records)

    @property
    def is_available(self) -> bool:
        return (
            self.status
            is LiveDataStatus.AVAILABLE
        )

    @property
    def is_partial(self) -> bool:
        return (
            self.status
            is LiveDataStatus.PARTIAL
        )

    @property
    def is_unavailable(self) -> bool:
        return (
            self.status
            is LiveDataStatus.UNAVAILABLE
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "query": self.query.to_dict(),
            "records": [
                record.to_dict()
                for record in self.records
            ],
            "fetched_at": (
                self.fetched_at.isoformat()
            ),
            "provider_name": self.provider_name,
            "status": self.status.value,
            "errors": list(self.errors),
            "record_count": self.record_count,
            "metadata": serialize_primitive(
                self.metadata
            ),
        }