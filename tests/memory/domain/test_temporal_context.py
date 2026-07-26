from dataclasses import FrozenInstanceError
from datetime import datetime, time, timedelta, timezone

import pytest

from assistant.memory.domain.temporal_context import (
    OperatingHours,
    RecurrenceFrequency,
    RecurrenceRule,
    TemporalCharacteristic,
    TemporalContext,
    Weekday,
)
from assistant.memory.shared.temporal import DateTimeInterval


UTC_PLUS_7 = timezone(timedelta(hours=7))


def make_datetime(
    day: int = 25,
    hour: int = 10,
    minute: int = 0,
) -> datetime:
    return datetime(
        2026,
        7,
        day,
        hour,
        minute,
        tzinfo=UTC_PLUS_7,
    )


def make_event_interval() -> DateTimeInterval:
    return DateTimeInterval(
        start_at=make_datetime(hour=18),
        end_at=make_datetime(hour=22),
    )


def test_temporal_context_with_event_interval_is_valid() -> None:
    context = TemporalContext(
        event_interval=make_event_interval(),
    )

    assert context.event_interval == make_event_interval()
    assert context.preparation_interval is None
    assert context.cleanup_interval is None
    assert context.peak_periods == ()
    assert context.operating_hours == ()
    assert context.recurrence is None
    assert context.characteristics == frozenset()


def test_temporal_context_with_characteristic_only_is_valid() -> None:
    context = TemporalContext(
        characteristics={
            TemporalCharacteristic.NIGHT_OPERATION,
        },
    )

    assert context.characteristics == frozenset(
        {
            TemporalCharacteristic.NIGHT_OPERATION,
        }
    )


def test_empty_temporal_context_is_rejected() -> None:
    with pytest.raises(
        ValueError,
        match="at least one meaningful temporal value",
    ):
        TemporalContext()


def test_preparation_before_event_is_valid() -> None:
    context = TemporalContext(
        event_interval=make_event_interval(),
        preparation_interval=DateTimeInterval(
            start_at=make_datetime(hour=14),
            end_at=make_datetime(hour=18),
        ),
    )

    assert context.preparation_interval is not None


def test_preparation_ending_after_event_start_is_rejected() -> None:
    with pytest.raises(
        ValueError,
        match="preparation_interval",
    ):
        TemporalContext(
            event_interval=make_event_interval(),
            preparation_interval=DateTimeInterval(
                start_at=make_datetime(hour=14),
                end_at=make_datetime(hour=19),
            ),
        )


def test_preparation_relation_requires_complete_boundaries() -> None:
    with pytest.raises(
        ValueError,
        match="complete boundaries",
    ):
        TemporalContext(
            event_interval=DateTimeInterval(
                end_at=make_datetime(hour=22),
            ),
            preparation_interval=DateTimeInterval(
                start_at=make_datetime(hour=14),
                end_at=make_datetime(hour=18),
            ),
        )


def test_cleanup_after_event_is_valid() -> None:
    context = TemporalContext(
        event_interval=make_event_interval(),
        cleanup_interval=DateTimeInterval(
            start_at=make_datetime(hour=22),
            end_at=make_datetime(day=26, hour=1),
        ),
    )

    assert context.cleanup_interval is not None


def test_cleanup_starting_before_event_end_is_rejected() -> None:
    with pytest.raises(
        ValueError,
        match="cleanup_interval",
    ):
        TemporalContext(
            event_interval=make_event_interval(),
            cleanup_interval=DateTimeInterval(
                start_at=make_datetime(hour=21),
                end_at=make_datetime(hour=23),
            ),
        )


def test_cleanup_relation_requires_complete_boundaries() -> None:
    with pytest.raises(
        ValueError,
        match="complete boundaries",
    ):
        TemporalContext(
            event_interval=DateTimeInterval(
                start_at=make_datetime(hour=18),
            ),
            cleanup_interval=DateTimeInterval(
                start_at=make_datetime(hour=22),
                end_at=make_datetime(hour=23),
            ),
        )


def test_peak_period_inside_event_is_valid() -> None:
    peak = DateTimeInterval(
        start_at=make_datetime(hour=19),
        end_at=make_datetime(hour=20),
    )

    context = TemporalContext(
        event_interval=make_event_interval(),
        peak_periods=(peak,),
    )

    assert context.peak_periods == (peak,)


def test_peak_period_requires_event_interval() -> None:
    with pytest.raises(
        ValueError,
        match="event_interval",
    ):
        TemporalContext(
            peak_periods=(
                DateTimeInterval(
                    start_at=make_datetime(hour=19),
                    end_at=make_datetime(hour=20),
                ),
            ),
        )


def test_peak_period_requires_complete_boundaries() -> None:
    with pytest.raises(
        ValueError,
        match="complete boundaries",
    ):
        TemporalContext(
            event_interval=make_event_interval(),
            peak_periods=(
                DateTimeInterval(
                    start_at=make_datetime(hour=19),
                ),
            ),
        )


@pytest.mark.parametrize(
    ("start_hour", "end_hour"),
    [
        (17, 19),
        (21, 23),
    ],
)
def test_peak_period_outside_event_is_rejected(
    start_hour: int,
    end_hour: int,
) -> None:
    with pytest.raises(
        ValueError,
        match="within event_interval",
    ):
        TemporalContext(
            event_interval=make_event_interval(),
            peak_periods=(
                DateTimeInterval(
                    start_at=make_datetime(hour=start_hour),
                    end_at=make_datetime(hour=end_hour),
                ),
            ),
        )


def test_overlapping_peak_periods_are_rejected() -> None:
    with pytest.raises(
        ValueError,
        match="overlap",
    ):
        TemporalContext(
            event_interval=make_event_interval(),
            peak_periods=(
                DateTimeInterval(
                    start_at=make_datetime(hour=19),
                    end_at=make_datetime(hour=20, minute=30),
                ),
                DateTimeInterval(
                    start_at=make_datetime(hour=20),
                    end_at=make_datetime(hour=21),
                ),
            ),
        )


def test_adjacent_peak_periods_are_valid() -> None:
    first = DateTimeInterval(
        start_at=make_datetime(hour=19),
        end_at=make_datetime(hour=20),
    )
    second = DateTimeInterval(
        start_at=make_datetime(hour=20),
        end_at=make_datetime(hour=21),
    )

    context = TemporalContext(
        event_interval=make_event_interval(),
        peak_periods=(
            second,
            first,
        ),
    )

    assert context.peak_periods == (
        first,
        second,
    )


def test_operating_hours_is_valid() -> None:
    hours = OperatingHours(
        weekday=Weekday.SATURDAY,
        opens_at=time(8, 0),
        closes_at=time(22, 0),
    )

    assert hours.weekday is Weekday.SATURDAY
    assert hours.opens_at == time(8, 0)
    assert hours.closes_at == time(22, 0)


def test_operating_hours_with_equal_times_is_rejected() -> None:
    with pytest.raises(
        ValueError,
        match="closes_at",
    ):
        OperatingHours(
            weekday=Weekday.SATURDAY,
            opens_at=time(8, 0),
            closes_at=time(8, 0),
        )


def test_operating_hours_closing_before_opening_is_rejected() -> None:
    with pytest.raises(
        ValueError,
        match="closes_at",
    ):
        OperatingHours(
            weekday=Weekday.SATURDAY,
            opens_at=time(22, 0),
            closes_at=time(8, 0),
        )


def test_invalid_weekday_is_rejected() -> None:
    with pytest.raises(
        ValueError,
        match="weekday",
    ):
        OperatingHours(
            weekday="saturday",  # type: ignore[arg-type]
            opens_at=time(8, 0),
            closes_at=time(22, 0),
        )


def test_duplicate_operating_day_is_rejected() -> None:
    first = OperatingHours(
        weekday=Weekday.SATURDAY,
        opens_at=time(8, 0),
        closes_at=time(12, 0),
    )
    second = OperatingHours(
        weekday=Weekday.SATURDAY,
        opens_at=time(13, 0),
        closes_at=time(22, 0),
    )

    with pytest.raises(
        ValueError,
        match="Duplicate operating weekday",
    ):
        TemporalContext(
            operating_hours=(
                first,
                second,
            ),
        )


def test_operating_hours_are_sorted_by_weekday() -> None:
    sunday = OperatingHours(
        weekday=Weekday.SUNDAY,
        opens_at=time(8, 0),
        closes_at=time(22, 0),
    )
    monday = OperatingHours(
        weekday=Weekday.MONDAY,
        opens_at=time(8, 0),
        closes_at=time(22, 0),
    )

    context = TemporalContext(
        operating_hours=(
            sunday,
            monday,
        ),
    )

    assert context.operating_hours == (
        monday,
        sunday,
    )


def test_minimal_recurrence_rule_is_valid() -> None:
    rule = RecurrenceRule(
        frequency=RecurrenceFrequency.DAILY,
    )

    assert rule.frequency is RecurrenceFrequency.DAILY
    assert rule.interval == 1
    assert rule.weekdays == frozenset()
    assert rule.count is None
    assert rule.until is None


@pytest.mark.parametrize(
    "interval",
    [
        0,
        -1,
        -10,
        True,
    ],
)
def test_invalid_recurrence_interval_is_rejected(
    interval: int,
) -> None:
    with pytest.raises(
        ValueError,
        match="interval",
    ):
        RecurrenceRule(
            frequency=RecurrenceFrequency.DAILY,
            interval=interval,
        )


def test_invalid_recurrence_count_is_rejected() -> None:
    with pytest.raises(
        ValueError,
        match="count",
    ):
        RecurrenceRule(
            frequency=RecurrenceFrequency.DAILY,
            count=0,
        )


def test_recurrence_count_and_until_are_mutually_exclusive() -> None:
    with pytest.raises(
        ValueError,
        match="count and until",
    ):
        RecurrenceRule(
            frequency=RecurrenceFrequency.WEEKLY,
            count=4,
            until=make_datetime(day=31),
        )


def test_recurrence_until_must_be_timezone_aware() -> None:
    with pytest.raises(
        ValueError,
        match="timezone-aware",
    ):
        RecurrenceRule(
            frequency=RecurrenceFrequency.DAILY,
            until=datetime(2026, 7, 31, 10, 0),
        )


def test_weekdays_are_only_valid_for_weekly_recurrence() -> None:
    with pytest.raises(
        ValueError,
        match="weekdays",
    ):
        RecurrenceRule(
            frequency=RecurrenceFrequency.DAILY,
            weekdays={
                Weekday.SATURDAY,
            },
        )


def test_weekly_recurrence_with_weekdays_is_valid() -> None:
    rule = RecurrenceRule(
        frequency=RecurrenceFrequency.WEEKLY,
        weekdays={
            Weekday.SATURDAY,
            Weekday.SUNDAY,
        },
        count=4,
    )

    assert rule.weekdays == frozenset(
        {
            Weekday.SATURDAY,
            Weekday.SUNDAY,
        }
    )


def test_duplicate_characteristics_are_normalized() -> None:
    context = TemporalContext(
        characteristics=(
            TemporalCharacteristic.NIGHT_OPERATION,
            TemporalCharacteristic.NIGHT_OPERATION,
        ),
    )

    assert context.characteristics == frozenset(
        {
            TemporalCharacteristic.NIGHT_OPERATION,
        }
    )


def test_invalid_characteristic_is_rejected() -> None:
    with pytest.raises(
        ValueError,
        match="characteristic",
    ):
        TemporalContext(
            characteristics={
                "night_operation",  # type: ignore[arg-type]
            },
        )


def test_metadata_is_frozen_defensively() -> None:
    source_metadata = {
        "labels": [
            "festival",
            "night",
        ],
        "details": {
            "source": "user",
        },
    }

    context = TemporalContext(
        event_interval=make_event_interval(),
        metadata=source_metadata,
    )

    source_metadata["labels"].append("changed")
    source_metadata["details"]["source"] = "system"

    assert context.metadata["labels"] == (
        "festival",
        "night",
    )
    assert context.metadata["details"]["source"] == "user"


def test_operating_hours_is_immutable() -> None:
    hours = OperatingHours(
        weekday=Weekday.SATURDAY,
        opens_at=time(8, 0),
        closes_at=time(22, 0),
    )

    with pytest.raises(FrozenInstanceError):
        hours.opens_at = time(9, 0)  # type: ignore[misc]


def test_recurrence_rule_is_immutable() -> None:
    rule = RecurrenceRule(
        frequency=RecurrenceFrequency.DAILY,
    )

    with pytest.raises(FrozenInstanceError):
        rule.interval = 2  # type: ignore[misc]


def test_temporal_context_is_immutable() -> None:
    context = TemporalContext(
        event_interval=make_event_interval(),
    )

    with pytest.raises(FrozenInstanceError):
        context.event_interval = None  # type: ignore[misc]


def test_operating_hours_serialization_round_trip() -> None:
    original = OperatingHours(
        weekday=Weekday.SATURDAY,
        opens_at=time(8, 0),
        closes_at=time(22, 0),
    )

    restored = OperatingHours.from_dict(
        original.to_dict()
    )

    assert restored == original


def test_recurrence_rule_serialization_round_trip() -> None:
    original = RecurrenceRule(
        frequency=RecurrenceFrequency.WEEKLY,
        interval=2,
        weekdays={
            Weekday.SATURDAY,
            Weekday.SUNDAY,
        },
        count=6,
    )

    restored = RecurrenceRule.from_dict(
        original.to_dict()
    )

    assert restored == original


def test_temporal_context_serialization_round_trip() -> None:
    original = TemporalContext(
        event_interval=make_event_interval(),
        preparation_interval=DateTimeInterval(
            start_at=make_datetime(hour=14),
            end_at=make_datetime(hour=18),
        ),
        cleanup_interval=DateTimeInterval(
            start_at=make_datetime(hour=22),
            end_at=make_datetime(day=26, hour=1),
        ),
        peak_periods=(
            DateTimeInterval(
                start_at=make_datetime(hour=19),
                end_at=make_datetime(hour=20),
            ),
            DateTimeInterval(
                start_at=make_datetime(hour=20),
                end_at=make_datetime(hour=21),
            ),
        ),
        operating_hours=(
            OperatingHours(
                weekday=Weekday.SATURDAY,
                opens_at=time(8, 0),
                closes_at=time(22, 0),
            ),
        ),
        recurrence=RecurrenceRule(
            frequency=RecurrenceFrequency.WEEKLY,
            weekdays={
                Weekday.SATURDAY,
            },
            count=4,
        ),
        characteristics={
            TemporalCharacteristic.NIGHT_OPERATION,
            TemporalCharacteristic.PEAK_HOUR_SENSITIVE,
        },
        metadata={
            "source": "user",
            "version": 1,
        },
    )

    restored = TemporalContext.from_dict(
        original.to_dict()
    )

    assert restored == original