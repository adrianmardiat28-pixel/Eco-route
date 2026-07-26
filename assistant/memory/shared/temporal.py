from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime


def ensure_timezone_aware(
    value: datetime,
    field_name: str,
) -> datetime:
    """
    Memastikan datetime memiliki informasi timezone aktif.
    """

    if (
        value.tzinfo is None
        or value.utcoffset() is None
    ):
        raise ValueError(
            f"{field_name} must be timezone-aware."
        )

    return value


@dataclass(frozen=True, slots=True)
class DateTimeInterval:
    """
    Interval datetime immutable dengan minimal satu boundary.
    """

    start_at: datetime | None = None
    end_at: datetime | None = None

    def __post_init__(self) -> None:
        if self.start_at is None and self.end_at is None:
            raise ValueError(
                "DateTimeInterval requires at least one boundary."
            )

        start_at = (
            ensure_timezone_aware(
                self.start_at,
                "start_at",
            )
            if self.start_at is not None
            else None
        )
        end_at = (
            ensure_timezone_aware(
                self.end_at,
                "end_at",
            )
            if self.end_at is not None
            else None
        )

        if (
            start_at is not None
            and end_at is not None
            and end_at < start_at
        ):
            raise ValueError(
                "DateTimeInterval end_at must not be before start_at."
            )

        object.__setattr__(
            self,
            "start_at",
            start_at,
        )
        object.__setattr__(
            self,
            "end_at",
            end_at,
        )