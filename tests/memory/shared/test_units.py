from decimal import Decimal

import pytest

from assistant.memory.shared.units import (
    DistanceUnit,
    DurationUnit,
    MassUnit,
    UnitConversionError,
    VolumeUnit,
    convert_distance,
    convert_duration,
    convert_mass,
    convert_volume,
)


def test_convert_tonne_to_kilogram() -> None:
    result = convert_mass(
        Decimal("1.5"),
        from_unit=MassUnit.TONNE,
        to_unit=MassUnit.KILOGRAM,
    )

    assert result == Decimal("1500")


def test_convert_kilogram_to_tonne() -> None:
    result = convert_mass(
        Decimal("2500"),
        from_unit=MassUnit.KILOGRAM,
        to_unit=MassUnit.TONNE,
    )

    assert result == Decimal("2.5")


def test_convert_hour_to_minute() -> None:
    result = convert_duration(
        Decimal("2"),
        from_unit=DurationUnit.HOUR,
        to_unit=DurationUnit.MINUTE,
    )

    assert result == Decimal("120")


def test_convert_kilometer_to_meter() -> None:
    result = convert_distance(
        Decimal("1.25"),
        from_unit=DistanceUnit.KILOMETER,
        to_unit=DistanceUnit.METER,
    )

    assert result == Decimal("1250")


def test_convert_cubic_meter_to_liter() -> None:
    result = convert_volume(
        Decimal("1.2"),
        from_unit=VolumeUnit.CUBIC_METER,
        to_unit=VolumeUnit.LITER,
    )

    assert result == Decimal("1200")


def test_same_unit_conversion_preserves_value() -> None:
    result = convert_mass(
        Decimal("15"),
        from_unit=MassUnit.KILOGRAM,
        to_unit=MassUnit.KILOGRAM,
    )

    assert result == Decimal("15")


def test_non_finite_conversion_value_is_rejected() -> None:
    with pytest.raises(ValueError, match="finite"):
        convert_mass(
            Decimal("NaN"),
            from_unit=MassUnit.KILOGRAM,
            to_unit=MassUnit.TONNE,
        )


def test_cross_dimension_conversion_is_not_supported() -> None:
    with pytest.raises(UnitConversionError):
        convert_mass(
            Decimal("10"),
            from_unit=MassUnit.KILOGRAM,
            to_unit=VolumeUnit.LITER,  # type: ignore[arg-type]
        )