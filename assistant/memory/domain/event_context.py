from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from enum import Enum
from typing import Any, Iterable, Mapping

from assistant.memory.shared.metadata import (
    SerializableMetadataValue,
    freeze_metadata,
)
from assistant.memory.shared.numeric import (
    NumericRange,
)
from assistant.memory.shared.serialization import (
    deserialize_primitive,
    serialize_primitive,
)


class EventType(str, Enum):
    DAILY_OPERATION = "daily_operation"
    CONCERT = "concert"
    FESTIVAL = "festival"
    MARKET = "market"
    SPORT_EVENT = "sport_event"
    RELIGIOUS_EVENT = "religious_event"
    PUBLIC_GATHERING = "public_gathering"
    PRIVATE_EVENT = "private_event"
    EMERGENCY_EVENT = "emergency_event"
    SEASONAL_ACTIVITY = "seasonal_activity"
    OTHER = "other"


class EventScale(str, Enum):
    SMALL = "small"
    MEDIUM = "medium"
    LARGE = "large"
    MASSIVE = "massive"
    UNKNOWN = "unknown"


class ActivityPattern(str, Enum):
    CONTINUOUS = "continuous"
    PEAKED = "peaked"
    PERIODIC = "periodic"
    DISTRIBUTED = "distributed"
    ONE_TIME = "one_time"
    UNKNOWN = "unknown"


class EventCharacteristic(str, Enum):
    INDOOR = "indoor"
    OUTDOOR = "outdoor"
    HIGH_DENSITY = "high_density"
    FOOD_VENDOR_ACTIVITY = "food_vendor_activity"
    MULTI_ZONE = "multi_zone"
    SEATED_ACTIVITY = "seated_activity"
    STANDING_ACTIVITY = "standing_activity"
    OTHER = "other"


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
class AttendanceEstimate:
    """
    Estimasi jumlah kehadiran dalam satuan orang.

    Shared NumericRange menangani finite-value dan ordering.
    Object ini menambahkan invariant bahwa attendance tidak
    boleh bernilai negatif.
    """

    minimum: Decimal | None = None
    expected: Decimal | None = None
    maximum: Decimal | None = None

    def __post_init__(self) -> None:
        numeric_range = NumericRange(
            minimum=self.minimum,
            expected=self.expected,
            maximum=self.maximum,
        )

        values = (
            numeric_range.minimum,
            numeric_range.expected,
            numeric_range.maximum,
        )

        if any(
            value is not None and value < Decimal("0")
            for value in values
        ):
            raise ValueError(
                "AttendanceEstimate values must be non-negative."
            )

        object.__setattr__(
            self,
            "minimum",
            numeric_range.minimum,
        )
        object.__setattr__(
            self,
            "expected",
            numeric_range.expected,
        )
        object.__setattr__(
            self,
            "maximum",
            numeric_range.maximum,
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "minimum": (
                serialize_primitive(self.minimum)
                if self.minimum is not None
                else None
            ),
            "expected": (
                serialize_primitive(self.expected)
                if self.expected is not None
                else None
            ),
            "maximum": (
                serialize_primitive(self.maximum)
                if self.maximum is not None
                else None
            ),
        }

    @classmethod
    def from_dict(
        cls,
        payload: Mapping[str, Any],
    ) -> AttendanceEstimate:
        return cls(
            minimum=(
                deserialize_primitive(payload["minimum"])
                if payload.get("minimum") is not None
                else None
            ),
            expected=(
                deserialize_primitive(payload["expected"])
                if payload.get("expected") is not None
                else None
            ),
            maximum=(
                deserialize_primitive(payload["maximum"])
                if payload.get("maximum") is not None
                else None
            ),
        )


@dataclass(frozen=True, slots=True)
class EventContext:
    """
    Immutable context yang menjelaskan satu aktivitas atau event
    utama dalam ScenarioState.
    """

    event_type: EventType
    event_name: str | None = None
    attendance: AttendanceEstimate | None = None
    event_scale: EventScale = EventScale.UNKNOWN
    activity_pattern: ActivityPattern = ActivityPattern.UNKNOWN
    characteristics: frozenset[EventCharacteristic] = field(
        default_factory=frozenset,
    )
    metadata: Mapping[
        str,
        SerializableMetadataValue,
    ] = field(
        default_factory=dict,
        compare=True,
        repr=False,
    )

    def __post_init__(self) -> None:
        if not isinstance(self.event_type, EventType):
            raise ValueError(
                "event_type must be a valid EventType."
            )

        if not isinstance(self.event_scale, EventScale):
            raise ValueError(
                "event_scale must be a valid EventScale."
            )

        if not isinstance(
            self.activity_pattern,
            ActivityPattern,
        ):
            raise ValueError(
                "activity_pattern must be a valid "
                "ActivityPattern."
            )

        if (
            self.attendance is not None
            and not isinstance(
                self.attendance,
                AttendanceEstimate,
            )
        ):
            raise ValueError(
                "attendance must be an AttendanceEstimate."
            )

        normalized_name = _optional_text(
            self.event_name,
            "event_name",
        )

        normalized_characteristics = self._freeze_characteristics(
            self.characteristics
        )

        frozen_metadata = freeze_metadata(
            self.metadata,
        )

        object.__setattr__(
            self,
            "event_name",
            normalized_name,
        )
        object.__setattr__(
            self,
            "characteristics",
            normalized_characteristics,
        )
        object.__setattr__(
            self,
            "metadata",
            frozen_metadata,
        )

    @staticmethod
    def _freeze_characteristics(
        characteristics: Iterable[EventCharacteristic],
    ) -> frozenset[EventCharacteristic]:
        normalized = frozenset(characteristics)

        for characteristic in normalized:
            if not isinstance(
                characteristic,
                EventCharacteristic,
            ):
                raise ValueError(
                    "Each event characteristic must be a valid "
                    "EventCharacteristic."
                )

        return normalized

    def to_dict(self) -> dict[str, Any]:
        serialized_metadata = serialize_primitive(
            dict(self.metadata)
        )

        if not isinstance(serialized_metadata, dict):
            raise TypeError(
                "EventContext metadata must serialize to a mapping."
            )

        return {
            "event_type": self.event_type.value,
            "event_name": self.event_name,
            "attendance": (
                self.attendance.to_dict()
                if self.attendance is not None
                else None
            ),
            "event_scale": self.event_scale.value,
            "activity_pattern": self.activity_pattern.value,
            "characteristics": [
                characteristic.value
                for characteristic in sorted(
                    self.characteristics,
                    key=lambda item: item.value,
                )
            ],
            "metadata": serialized_metadata,
        }

    @classmethod
    def from_dict(
        cls,
        payload: Mapping[str, Any],
    ) -> EventContext:
        attendance_payload = payload.get("attendance")

        if (
            attendance_payload is not None
            and not isinstance(attendance_payload, Mapping)
        ):
            raise ValueError(
                "attendance payload must be a mapping."
            )

        characteristics_payload = payload.get(
            "characteristics",
            [],
        )

        if not isinstance(
            characteristics_payload,
            (list, tuple, set, frozenset),
        ):
            raise ValueError(
                "characteristics payload must be a collection."
            )

        metadata_payload = deserialize_primitive(
            payload.get("metadata", {})
        )

        if not isinstance(metadata_payload, Mapping):
            raise ValueError(
                "metadata payload must resolve to a mapping."
            )

        return cls(
            event_type=EventType(
                str(payload["event_type"])
            ),
            event_name=payload.get("event_name"),
            attendance=(
                AttendanceEstimate.from_dict(
                    attendance_payload
                )
                if attendance_payload is not None
                else None
            ),
            event_scale=EventScale(
                str(
                    payload.get(
                        "event_scale",
                        EventScale.UNKNOWN.value,
                    )
                )
            ),
            activity_pattern=ActivityPattern(
                str(
                    payload.get(
                        "activity_pattern",
                        ActivityPattern.UNKNOWN.value,
                    )
                )
            ),
            characteristics=frozenset(
                EventCharacteristic(str(value))
                for value in characteristics_payload
            ),
            metadata=metadata_payload,
        )