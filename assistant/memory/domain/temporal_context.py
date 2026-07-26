from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, time
from enum import Enum, IntEnum
from typing import Any, Iterable, Mapping

from assistant.memory.shared.metadata import (
    SerializableMetadataValue,
    freeze_metadata,
)
from assistant.memory.shared.serialization import (
    deserialize_primitive,
    serialize_primitive,
)
from assistant.memory.shared.temporal import (
    DateTimeInterval,
    ensure_timezone_aware,
)


class Weekday(IntEnum):
    MONDAY = 0
    TUESDAY = 1
    WEDNESDAY = 2
    THURSDAY = 3
    FRIDAY = 4
    SATURDAY = 5
    SUNDAY = 6


class RecurrenceFrequency(str, Enum):
    DAILY = "daily"
    WEEKLY = "weekly"
    MONTHLY = "monthly"
    YEARLY = "yearly"


class TemporalCharacteristic(str, Enum):
    NIGHT_OPERATION = "night_operation"
    EARLY_MORNING_OPERATION = "early_morning_operation"
    PEAK_HOUR_SENSITIVE = "peak_hour_sensitive"
    WEEKEND_OPERATION = "weekend_operation"
    HOLIDAY_OPERATION = "holiday_operation"
    SEASONAL_OPERATION = "seasonal_operation"
    MULTI_DAY_OPERATION = "multi_day_operation"
    TIME_RESTRICTED_ACCESS = "time_restricted_access"
    OTHER = "other"


def _serialize_interval(
    interval: DateTimeInterval | None,
) -> dict[str, Any] | None:
    if interval is None:
        return None

    return {
        "start_at": (
            serialize_primitive(interval.start_at)
            if interval.start_at is not None
            else None
        ),
        "end_at": (
            serialize_primitive(interval.end_at)
            if interval.end_at is not None
            else None
        ),
    }


def _deserialize_interval(
    payload: Mapping[str, Any] | None,
) -> DateTimeInterval | None:
    if payload is None:
        return None

    return DateTimeInterval(
        start_at=(
            deserialize_primitive(payload["start_at"])
            if payload.get("start_at") is not None
            else None
        ),
        end_at=(
            deserialize_primitive(payload["end_at"])
            if payload.get("end_at") is not None
            else None
        ),
    )


def _require_complete_interval(
    interval: DateTimeInterval,
    field_name: str,
) -> tuple[datetime, datetime]:
    if (
        interval.start_at is None
        or interval.end_at is None
    ):
        raise ValueError(
            f"{field_name} must have complete boundaries."
        )

    return (
        interval.start_at,
        interval.end_at,
    )


@dataclass(frozen=True, slots=True)
class OperatingHours:
    weekday: Weekday
    opens_at: time
    closes_at: time

    def __post_init__(self) -> None:
        if not isinstance(self.weekday, Weekday):
            raise ValueError(
                "weekday must be a valid Weekday."
            )

        if not isinstance(self.opens_at, time):
            raise ValueError(
                "opens_at must be a time."
            )

        if not isinstance(self.closes_at, time):
            raise ValueError(
                "closes_at must be a time."
            )

        if self.closes_at <= self.opens_at:
            raise ValueError(
                "closes_at must be after opens_at."
            )

    def to_dict(self) -> dict[str, Any]:
        return {
            "weekday": int(self.weekday),
            "opens_at": self.opens_at.isoformat(),
            "closes_at": self.closes_at.isoformat(),
        }

    @classmethod
    def from_dict(
        cls,
        payload: Mapping[str, Any],
    ) -> OperatingHours:
        return cls(
            weekday=Weekday(
                int(payload["weekday"])
            ),
            opens_at=time.fromisoformat(
                str(payload["opens_at"])
            ),
            closes_at=time.fromisoformat(
                str(payload["closes_at"])
            ),
        )


@dataclass(frozen=True, slots=True)
class RecurrenceRule:
    frequency: RecurrenceFrequency
    interval: int = 1
    weekdays: frozenset[Weekday] = field(
        default_factory=frozenset,
    )
    count: int | None = None
    until: datetime | None = None

    def __post_init__(self) -> None:
        if not isinstance(
            self.frequency,
            RecurrenceFrequency,
        ):
            raise ValueError(
                "frequency must be a valid "
                "RecurrenceFrequency."
            )

        if (
            isinstance(self.interval, bool)
            or not isinstance(self.interval, int)
            or self.interval < 1
        ):
            raise ValueError(
                "interval must be an integer >= 1."
            )

        if self.count is not None and (
            isinstance(self.count, bool)
            or not isinstance(self.count, int)
            or self.count < 1
        ):
            raise ValueError(
                "count must be an integer >= 1."
            )

        if (
            self.count is not None
            and self.until is not None
        ):
            raise ValueError(
                "count and until cannot be used together."
            )

        until = (
            ensure_timezone_aware(
                self.until,
                "until",
            )
            if self.until is not None
            else None
        )

        weekdays = frozenset(self.weekdays)

        for weekday in weekdays:
            if not isinstance(weekday, Weekday):
                raise ValueError(
                    "Each weekday must be a valid Weekday."
                )

        if (
            weekdays
            and self.frequency
            is not RecurrenceFrequency.WEEKLY
        ):
            raise ValueError(
                "weekdays are only valid for weekly "
                "recurrence."
            )

        object.__setattr__(
            self,
            "weekdays",
            weekdays,
        )
        object.__setattr__(
            self,
            "until",
            until,
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "frequency": self.frequency.value,
            "interval": self.interval,
            "weekdays": [
                int(weekday)
                for weekday in sorted(self.weekdays)
            ],
            "count": self.count,
            "until": (
                serialize_primitive(self.until)
                if self.until is not None
                else None
            ),
        }

    @classmethod
    def from_dict(
        cls,
        payload: Mapping[str, Any],
    ) -> RecurrenceRule:
        until_payload = payload.get("until")

        return cls(
            frequency=RecurrenceFrequency(
                str(payload["frequency"])
            ),
            interval=int(
                payload.get("interval", 1)
            ),
            weekdays=frozenset(
                Weekday(int(value))
                for value in payload.get(
                    "weekdays",
                    [],
                )
            ),
            count=(
                int(payload["count"])
                if payload.get("count") is not None
                else None
            ),
            until=(
                deserialize_primitive(until_payload)
                if until_payload is not None
                else None
            ),
        )


@dataclass(frozen=True, slots=True)
class TemporalContext:
    event_interval: DateTimeInterval | None = None
    preparation_interval: DateTimeInterval | None = None
    cleanup_interval: DateTimeInterval | None = None
    peak_periods: tuple[DateTimeInterval, ...] = ()
    operating_hours: tuple[OperatingHours, ...] = ()
    recurrence: RecurrenceRule | None = None
    characteristics: frozenset[
        TemporalCharacteristic
    ] = field(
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
        self._validate_optional_types()

        peak_periods = tuple(self.peak_periods)
        operating_hours = tuple(self.operating_hours)
        characteristics = self._freeze_characteristics(
            self.characteristics
        )

        self._validate_preparation()
        self._validate_cleanup()

        peak_periods = self._normalize_peak_periods(
            peak_periods
        )
        operating_hours = self._normalize_operating_hours(
            operating_hours
        )

        if (
            self.event_interval is None
            and self.preparation_interval is None
            and self.cleanup_interval is None
            and not peak_periods
            and not operating_hours
            and self.recurrence is None
            and not characteristics
        ):
            raise ValueError(
                "TemporalContext requires at least one "
                "meaningful temporal value."
            )

        metadata = freeze_metadata(
            self.metadata
        )

        object.__setattr__(
            self,
            "peak_periods",
            peak_periods,
        )
        object.__setattr__(
            self,
            "operating_hours",
            operating_hours,
        )
        object.__setattr__(
            self,
            "characteristics",
            characteristics,
        )
        object.__setattr__(
            self,
            "metadata",
            metadata,
        )

    def _validate_optional_types(self) -> None:
        for field_name, interval in (
            ("event_interval", self.event_interval),
            (
                "preparation_interval",
                self.preparation_interval,
            ),
            ("cleanup_interval", self.cleanup_interval),
        ):
            if (
                interval is not None
                and not isinstance(
                    interval,
                    DateTimeInterval,
                )
            ):
                raise ValueError(
                    f"{field_name} must be a "
                    "DateTimeInterval."
                )

        if (
            self.recurrence is not None
            and not isinstance(
                self.recurrence,
                RecurrenceRule,
            )
        ):
            raise ValueError(
                "recurrence must be a RecurrenceRule."
            )

    def _validate_preparation(self) -> None:
        if self.preparation_interval is None:
            return

        if self.event_interval is None:
            raise ValueError(
                "event_interval is required when "
                "preparation_interval is present."
            )

        event_start, _ = _require_complete_interval(
            self.event_interval,
            "event_interval",
        )
        _, preparation_end = _require_complete_interval(
            self.preparation_interval,
            "preparation_interval",
        )

        if preparation_end > event_start:
            raise ValueError(
                "preparation_interval must end no later "
                "than event_interval starts."
            )

    def _validate_cleanup(self) -> None:
        if self.cleanup_interval is None:
            return

        if self.event_interval is None:
            raise ValueError(
                "event_interval is required when "
                "cleanup_interval is present."
            )

        _, event_end = _require_complete_interval(
            self.event_interval,
            "event_interval",
        )
        cleanup_start, _ = _require_complete_interval(
            self.cleanup_interval,
            "cleanup_interval",
        )

        if cleanup_start < event_end:
            raise ValueError(
                "cleanup_interval must start no earlier "
                "than event_interval ends."
            )

    def _normalize_peak_periods(
        self,
        periods: tuple[DateTimeInterval, ...],
    ) -> tuple[DateTimeInterval, ...]:
        if not periods:
            return ()

        if self.event_interval is None:
            raise ValueError(
                "event_interval is required when "
                "peak_periods are present."
            )

        event_start, event_end = _require_complete_interval(
            self.event_interval,
            "event_interval",
        )

        normalized: list[
            tuple[datetime, datetime, DateTimeInterval]
        ] = []

        for period in periods:
            if not isinstance(
                period,
                DateTimeInterval,
            ):
                raise ValueError(
                    "Each peak period must be a "
                    "DateTimeInterval."
                )

            start_at, end_at = _require_complete_interval(
                period,
                "peak_period",
            )

            if (
                start_at < event_start
                or end_at > event_end
            ):
                raise ValueError(
                    "Each peak period must be within "
                    "event_interval."
                )

            normalized.append(
                (
                    start_at,
                    end_at,
                    period,
                )
            )

        normalized.sort(
            key=lambda item: (
                item[0],
                item[1],
            )
        )

        for previous, current in zip(
            normalized,
            normalized[1:],
        ):
            if current[0] < previous[1]:
                raise ValueError(
                    "Peak periods must not overlap."
                )

        return tuple(
            item[2]
            for item in normalized
        )

    @staticmethod
    def _normalize_operating_hours(
        values: tuple[OperatingHours, ...],
    ) -> tuple[OperatingHours, ...]:
        seen_weekdays: set[Weekday] = set()

        for operating_hours in values:
            if not isinstance(
                operating_hours,
                OperatingHours,
            ):
                raise ValueError(
                    "Each operating hours value must be "
                    "an OperatingHours."
                )

            if (
                operating_hours.weekday
                in seen_weekdays
            ):
                raise ValueError(
                    "Duplicate operating weekday: "
                    f"{operating_hours.weekday.name}."
                )

            seen_weekdays.add(
                operating_hours.weekday
            )

        return tuple(
            sorted(
                values,
                key=lambda value: int(
                    value.weekday
                ),
            )
        )

    @staticmethod
    def _freeze_characteristics(
        values: Iterable[
            TemporalCharacteristic
        ],
    ) -> frozenset[TemporalCharacteristic]:
        normalized = frozenset(values)

        for characteristic in normalized:
            if not isinstance(
                characteristic,
                TemporalCharacteristic,
            ):
                raise ValueError(
                    "Each temporal characteristic must "
                    "be a valid TemporalCharacteristic."
                )

        return normalized

    def to_dict(self) -> dict[str, Any]:
        serialized_metadata = serialize_primitive(
            dict(self.metadata)
        )

        if not isinstance(
            serialized_metadata,
            dict,
        ):
            raise TypeError(
                "TemporalContext metadata must serialize "
                "to a mapping."
            )

        return {
            "event_interval": _serialize_interval(
                self.event_interval
            ),
            "preparation_interval": _serialize_interval(
                self.preparation_interval
            ),
            "cleanup_interval": _serialize_interval(
                self.cleanup_interval
            ),
            "peak_periods": [
                _serialize_interval(period)
                for period in self.peak_periods
            ],
            "operating_hours": [
                operating_hours.to_dict()
                for operating_hours in self.operating_hours
            ],
            "recurrence": (
                self.recurrence.to_dict()
                if self.recurrence is not None
                else None
            ),
            "characteristics": [
                characteristic.value
                for characteristic in sorted(
                    self.characteristics,
                    key=lambda value: value.value,
                )
            ],
            "metadata": serialized_metadata,
        }

    @classmethod
    def from_dict(
        cls,
        payload: Mapping[str, Any],
    ) -> TemporalContext:
        def interval_payload(
            key: str,
        ) -> Mapping[str, Any] | None:
            value = payload.get(key)

            if (
                value is not None
                and not isinstance(value, Mapping)
            ):
                raise ValueError(
                    f"{key} payload must be a mapping."
                )

            return value

        recurrence_payload = payload.get(
            "recurrence"
        )

        if (
            recurrence_payload is not None
            and not isinstance(
                recurrence_payload,
                Mapping,
            )
        ):
            raise ValueError(
                "recurrence payload must be a mapping."
            )

        peak_payloads = payload.get(
            "peak_periods",
            [],
        )
        operating_payloads = payload.get(
            "operating_hours",
            [],
        )

        if not isinstance(
            peak_payloads,
            (list, tuple),
        ):
            raise ValueError(
                "peak_periods payload must be a collection."
            )

        if not isinstance(
            operating_payloads,
            (list, tuple),
        ):
            raise ValueError(
                "operating_hours payload must be "
                "a collection."
            )

        metadata_payload = deserialize_primitive(
            payload.get("metadata", {})
        )

        if not isinstance(
            metadata_payload,
            Mapping,
        ):
            raise ValueError(
                "metadata payload must resolve "
                "to a mapping."
            )

        peak_periods: list[DateTimeInterval] = []

        for item in peak_payloads:
            if not isinstance(item, Mapping):
                raise ValueError(
                    "Each peak period payload must be "
                    "a mapping."
                )

            interval = _deserialize_interval(item)

            if interval is None:
                raise ValueError(
                    "Peak period payload cannot be null."
                )

            peak_periods.append(interval)

        return cls(
            event_interval=_deserialize_interval(
                interval_payload("event_interval")
            ),
            preparation_interval=_deserialize_interval(
                interval_payload(
                    "preparation_interval"
                )
            ),
            cleanup_interval=_deserialize_interval(
                interval_payload("cleanup_interval")
            ),
            peak_periods=tuple(peak_periods),
            operating_hours=tuple(
                OperatingHours.from_dict(item)
                for item in operating_payloads
            ),
            recurrence=(
                RecurrenceRule.from_dict(
                    recurrence_payload
                )
                if recurrence_payload is not None
                else None
            ),
            characteristics=frozenset(
                TemporalCharacteristic(str(value))
                for value in payload.get(
                    "characteristics",
                    [],
                )
            ),
            metadata=metadata_payload,
        )