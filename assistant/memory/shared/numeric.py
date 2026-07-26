from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from typing import Any


def to_decimal(value: Any) -> Decimal:
    """
    Mengubah nilai numerik menjadi Decimal secara deterministik.
    """

    if isinstance(value, bool):
        raise TypeError("Boolean is not a valid numeric value.")

    if isinstance(value, Decimal):
        result = value
    else:
        try:
            result = Decimal(str(value))
        except (ValueError, TypeError) as error:
            raise TypeError(
                f"Value {value!r} cannot be converted to Decimal."
            ) from error

    if not result.is_finite():
        raise ValueError("Numeric value must be finite.")

    return result


@dataclass(frozen=True, slots=True)
class NumericRange:
    """
    Rentang numerik immutable tanpa makna unit atau domain.
    """

    minimum: Decimal | None = None
    expected: Decimal | None = None
    maximum: Decimal | None = None

    def __post_init__(self) -> None:
        converted_minimum = (
            to_decimal(self.minimum)
            if self.minimum is not None
            else None
        )
        converted_expected = (
            to_decimal(self.expected)
            if self.expected is not None
            else None
        )
        converted_maximum = (
            to_decimal(self.maximum)
            if self.maximum is not None
            else None
        )

        object.__setattr__(
            self,
            "minimum",
            converted_minimum,
        )
        object.__setattr__(
            self,
            "expected",
            converted_expected,
        )
        object.__setattr__(
            self,
            "maximum",
            converted_maximum,
        )

        if (
            converted_minimum is None
            and converted_expected is None
            and converted_maximum is None
        ):
            raise ValueError(
                "NumericRange requires at least one numeric value."
            )

        if (
            converted_minimum is not None
            and converted_expected is not None
            and converted_minimum > converted_expected
        ):
            raise ValueError(
                "NumericRange values must be ordered: "
                "minimum <= expected."
            )

        if (
            converted_expected is not None
            and converted_maximum is not None
            and converted_expected > converted_maximum
        ):
            raise ValueError(
                "NumericRange values must be ordered: "
                "expected <= maximum."
            )

        if (
            converted_minimum is not None
            and converted_maximum is not None
            and converted_minimum > converted_maximum
        ):
            raise ValueError(
                "NumericRange values must be ordered: "
                "minimum <= maximum."
            )


@dataclass(frozen=True, slots=True)
class ConfidenceScore:
    """
    Skor keyakinan immutable dalam rentang 0 sampai 1.
    """

    value: Decimal

    def __post_init__(self) -> None:
        converted = to_decimal(self.value)

        if converted < Decimal("0") or converted > Decimal("1"):
            raise ValueError(
                "ConfidenceScore must be between 0 and 1."
            )

        object.__setattr__(
            self,
            "value",
            converted,
        )