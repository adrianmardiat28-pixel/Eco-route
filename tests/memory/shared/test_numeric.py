from decimal import Decimal

import pytest

from assistant.memory.shared.numeric import (
    ConfidenceScore,
    NumericRange,
)


def test_numeric_range_with_expected_only_is_valid() -> None:
    numeric_range = NumericRange(
        expected=Decimal("10.5"),
    )

    assert numeric_range.minimum is None
    assert numeric_range.expected == Decimal("10.5")
    assert numeric_range.maximum is None


def test_numeric_range_with_complete_ordered_range_is_valid() -> None:
    numeric_range = NumericRange(
        minimum=Decimal("5"),
        expected=Decimal("7"),
        maximum=Decimal("10"),
    )

    assert numeric_range.minimum == Decimal("5")
    assert numeric_range.expected == Decimal("7")
    assert numeric_range.maximum == Decimal("10")


def test_numeric_range_without_any_value_is_rejected() -> None:
    with pytest.raises(
        ValueError,
        match="at least one numeric value",
    ):
        NumericRange()


@pytest.mark.parametrize(
    "value",
    [
        Decimal("NaN"),
        Decimal("Infinity"),
        Decimal("-Infinity"),
    ],
)
def test_numeric_range_non_finite_value_is_rejected(
    value: Decimal,
) -> None:
    with pytest.raises(
        ValueError,
        match="finite",
    ):
        NumericRange(expected=value)


@pytest.mark.parametrize(
    ("minimum", "expected", "maximum"),
    [
        (Decimal("8"), Decimal("7"), None),
        (None, Decimal("11"), Decimal("10")),
        (Decimal("12"), None, Decimal("10")),
    ],
)
def test_numeric_range_invalid_order_is_rejected(
    minimum: Decimal | None,
    expected: Decimal | None,
    maximum: Decimal | None,
) -> None:
    with pytest.raises(
        ValueError,
        match="ordered",
    ):
        NumericRange(
            minimum=minimum,
            expected=expected,
            maximum=maximum,
        )


@pytest.mark.parametrize(
    "value",
    [
        Decimal("0"),
        Decimal("0.5"),
        Decimal("1"),
    ],
)
def test_confidence_score_within_range_is_valid(
    value: Decimal,
) -> None:
    score = ConfidenceScore(value)

    assert score.value == value


@pytest.mark.parametrize(
    "value",
    [
        Decimal("-0.01"),
        Decimal("1.01"),
        Decimal("NaN"),
        Decimal("Infinity"),
    ],
)
def test_confidence_score_invalid_value_is_rejected(
    value: Decimal,
) -> None:
    with pytest.raises(ValueError):
        ConfidenceScore(value)