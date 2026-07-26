from dataclasses import FrozenInstanceError
from decimal import Decimal

import pytest

from assistant.memory.domain.event_context import (
    ActivityPattern,
    AttendanceEstimate,
    EventCharacteristic,
    EventContext,
    EventScale,
    EventType,
)


def test_minimal_event_context_is_valid() -> None:
    context = EventContext(
        event_type=EventType.FESTIVAL,
    )

    assert context.event_type is EventType.FESTIVAL
    assert context.event_name is None
    assert context.attendance is None
    assert context.event_scale is EventScale.UNKNOWN
    assert context.activity_pattern is ActivityPattern.UNKNOWN
    assert context.characteristics == frozenset()


def test_complete_event_context_is_valid() -> None:
    attendance = AttendanceEstimate(
        minimum=Decimal("4000"),
        expected=Decimal("5000"),
        maximum=Decimal("6000"),
    )

    context = EventContext(
        event_type=EventType.CONCERT,
        event_name="Konser Kota",
        attendance=attendance,
        event_scale=EventScale.LARGE,
        activity_pattern=ActivityPattern.PEAKED,
        characteristics={
            EventCharacteristic.OUTDOOR,
            EventCharacteristic.HIGH_DENSITY,
        },
        metadata={
            "source": "user",
        },
    )

    assert context.event_name == "Konser Kota"
    assert context.attendance == attendance
    assert context.event_scale is EventScale.LARGE
    assert context.activity_pattern is ActivityPattern.PEAKED
    assert context.characteristics == frozenset(
        {
            EventCharacteristic.OUTDOOR,
            EventCharacteristic.HIGH_DENSITY,
        }
    )


def test_attendance_expected_only_is_valid() -> None:
    attendance = AttendanceEstimate(
        expected=Decimal("5000"),
    )

    assert attendance.minimum is None
    assert attendance.expected == Decimal("5000")
    assert attendance.maximum is None


def test_attendance_complete_range_is_valid() -> None:
    attendance = AttendanceEstimate(
        minimum=Decimal("4000"),
        expected=Decimal("5000"),
        maximum=Decimal("6000"),
    )

    assert attendance.minimum == Decimal("4000")
    assert attendance.expected == Decimal("5000")
    assert attendance.maximum == Decimal("6000")


def test_empty_attendance_estimate_is_rejected() -> None:
    with pytest.raises(
        ValueError,
        match="at least one",
    ):
        AttendanceEstimate()


@pytest.mark.parametrize(
    "value",
    [
        Decimal("-1"),
        Decimal("-0.1"),
    ],
)
def test_negative_attendance_is_rejected(
    value: Decimal,
) -> None:
    with pytest.raises(
        ValueError,
        match="non-negative",
    ):
        AttendanceEstimate(
            expected=value,
        )


@pytest.mark.parametrize(
    ("minimum", "expected", "maximum"),
    [
        (
            Decimal("6000"),
            Decimal("5000"),
            Decimal("7000"),
        ),
        (
            Decimal("4000"),
            Decimal("7000"),
            Decimal("6000"),
        ),
        (
            Decimal("6000"),
            None,
            Decimal("5000"),
        ),
    ],
)
def test_invalid_attendance_order_is_rejected(
    minimum: Decimal | None,
    expected: Decimal | None,
    maximum: Decimal | None,
) -> None:
    with pytest.raises(
        ValueError,
        match="ordered",
    ):
        AttendanceEstimate(
            minimum=minimum,
            expected=expected,
            maximum=maximum,
        )


@pytest.mark.parametrize(
    "value",
    [
        Decimal("NaN"),
        Decimal("Infinity"),
        Decimal("-Infinity"),
    ],
)
def test_non_finite_attendance_is_rejected(
    value: Decimal,
) -> None:
    with pytest.raises(
        ValueError,
        match="finite",
    ):
        AttendanceEstimate(
            expected=value,
        )


@pytest.mark.parametrize(
    "event_name",
    [
        "",
        " ",
        "\n",
        "\t",
    ],
)
def test_blank_event_name_is_rejected(
    event_name: str,
) -> None:
    with pytest.raises(
        ValueError,
        match="event_name",
    ):
        EventContext(
            event_type=EventType.FESTIVAL,
            event_name=event_name,
        )


def test_event_name_is_trimmed() -> None:
    context = EventContext(
        event_type=EventType.FESTIVAL,
        event_name="  Festival Kota  ",
    )

    assert context.event_name == "Festival Kota"


def test_invalid_event_type_is_rejected() -> None:
    with pytest.raises(
        ValueError,
        match="event_type",
    ):
        EventContext(
            event_type="festival",  # type: ignore[arg-type]
        )


def test_invalid_event_scale_is_rejected() -> None:
    with pytest.raises(
        ValueError,
        match="event_scale",
    ):
        EventContext(
            event_type=EventType.FESTIVAL,
            event_scale="large",  # type: ignore[arg-type]
        )


def test_invalid_activity_pattern_is_rejected() -> None:
    with pytest.raises(
        ValueError,
        match="activity_pattern",
    ):
        EventContext(
            event_type=EventType.FESTIVAL,
            activity_pattern="peaked",  # type: ignore[arg-type]
        )


def test_invalid_characteristic_is_rejected() -> None:
    with pytest.raises(
        ValueError,
        match="characteristic",
    ):
        EventContext(
            event_type=EventType.FESTIVAL,
            characteristics={
                "outdoor",  # type: ignore[arg-type]
            },
        )


def test_duplicate_characteristics_are_normalized() -> None:
    context = EventContext(
        event_type=EventType.FESTIVAL,
        characteristics=(
            EventCharacteristic.OUTDOOR,
            EventCharacteristic.OUTDOOR,
        ),
    )

    assert context.characteristics == frozenset(
        {
            EventCharacteristic.OUTDOOR,
        }
    )


def test_metadata_is_frozen_defensively() -> None:
    source_metadata = {
        "labels": [
            "festival",
            "public",
        ],
        "details": {
            "language": "id",
        },
    }

    context = EventContext(
        event_type=EventType.FESTIVAL,
        metadata=source_metadata,
    )

    source_metadata["labels"].append("changed")
    source_metadata["details"]["language"] = "en"

    assert context.metadata["labels"] == (
        "festival",
        "public",
    )
    assert context.metadata["details"]["language"] == "id"


def test_attendance_estimate_is_immutable() -> None:
    attendance = AttendanceEstimate(
        expected=Decimal("5000"),
    )

    with pytest.raises(FrozenInstanceError):
        attendance.expected = Decimal("6000")  # type: ignore[misc]


def test_event_context_is_immutable() -> None:
    context = EventContext(
        event_type=EventType.FESTIVAL,
    )

    with pytest.raises(FrozenInstanceError):
        context.event_name = "Changed"  # type: ignore[misc]


def test_attendance_serialization_round_trip() -> None:
    original = AttendanceEstimate(
        minimum=Decimal("4000"),
        expected=Decimal("5000"),
        maximum=Decimal("6000"),
    )

    restored = AttendanceEstimate.from_dict(
        original.to_dict()
    )

    assert restored == original


def test_event_context_serialization_round_trip() -> None:
    original = EventContext(
        event_type=EventType.CONCERT,
        event_name="Konser Kota",
        attendance=AttendanceEstimate(
            expected=Decimal("5000"),
        ),
        event_scale=EventScale.LARGE,
        activity_pattern=ActivityPattern.PEAKED,
        characteristics={
            EventCharacteristic.OUTDOOR,
            EventCharacteristic.HIGH_DENSITY,
        },
        metadata={
            "source": "user",
            "version": 1,
        },
    )

    restored = EventContext.from_dict(
        original.to_dict()
    )

    assert restored == original