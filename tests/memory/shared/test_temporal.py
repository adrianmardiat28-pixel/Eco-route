from dataclasses import FrozenInstanceError
from datetime import datetime, timedelta, timezone

import pytest

from assistant.memory.shared.temporal import DateTimeInterval


UTC_PLUS_7 = timezone(timedelta(hours=7))


def test_datetime_interval_with_start_only_is_valid() -> None:
    start = datetime(
        2026,
        7,
        25,
        19,
        0,
        tzinfo=UTC_PLUS_7,
    )

    interval = DateTimeInterval(start_at=start)

    assert interval.start_at == start
    assert interval.end_at is None


def test_datetime_interval_with_end_only_is_valid() -> None:
    end = datetime(
        2026,
        7,
        25,
        23,
        0,
        tzinfo=UTC_PLUS_7,
    )

    interval = DateTimeInterval(end_at=end)

    assert interval.start_at is None
    assert interval.end_at == end


def test_empty_datetime_interval_is_rejected() -> None:
    with pytest.raises(
        ValueError,
        match="at least one boundary",
    ):
        DateTimeInterval()


def test_naive_datetime_is_rejected() -> None:
    naive = datetime(2026, 7, 25, 19, 0)

    with pytest.raises(
        ValueError,
        match="timezone-aware",
    ):
        DateTimeInterval(start_at=naive)


def test_end_before_start_is_rejected() -> None:
    start = datetime(
        2026,
        7,
        25,
        23,
        0,
        tzinfo=UTC_PLUS_7,
    )
    end = datetime(
        2026,
        7,
        25,
        19,
        0,
        tzinfo=UTC_PLUS_7,
    )

    with pytest.raises(
        ValueError,
        match="end_at",
    ):
        DateTimeInterval(
            start_at=start,
            end_at=end,
        )


def test_cross_midnight_interval_is_valid() -> None:
    start = datetime(
        2026,
        7,
        25,
        20,
        0,
        tzinfo=UTC_PLUS_7,
    )
    end = datetime(
        2026,
        7,
        26,
        2,
        0,
        tzinfo=UTC_PLUS_7,
    )

    interval = DateTimeInterval(
        start_at=start,
        end_at=end,
    )

    assert interval.end_at > interval.start_at


def test_datetime_interval_is_immutable() -> None:
    interval = DateTimeInterval(
        start_at=datetime(
            2026,
            7,
            25,
            19,
            0,
            tzinfo=UTC_PLUS_7,
        )
    )

    with pytest.raises(FrozenInstanceError):
        interval.end_at = interval.start_at  # type: ignore[misc]