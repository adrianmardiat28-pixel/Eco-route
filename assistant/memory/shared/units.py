from __future__ import annotations

from decimal import Decimal
from enum import Enum
from typing import TypeVar

from assistant.memory.shared.numeric import to_decimal


class UnitConversionError(ValueError):
    """Konversi unit tidak didukung atau tidak kompatibel."""


class MassUnit(str, Enum):
    GRAM = "gram"
    KILOGRAM = "kilogram"
    TONNE = "tonne"


class VolumeUnit(str, Enum):
    MILLILITER = "milliliter"
    LITER = "liter"
    CUBIC_METER = "cubic_meter"


class DurationUnit(str, Enum):
    SECOND = "second"
    MINUTE = "minute"
    HOUR = "hour"


class DistanceUnit(str, Enum):
    METER = "meter"
    KILOMETER = "kilometer"


class SpeedUnit(str, Enum):
    METER_PER_SECOND = "meter_per_second"
    KILOMETER_PER_HOUR = "kilometer_per_hour"


class CountUnit(str, Enum):
    PERSON = "person"
    VEHICLE = "vehicle"
    WORKER = "worker"
    CONTAINER = "container"
    ITEM = "item"
    TRIP = "trip"


class RatioUnit(str, Enum):
    RATIO = "ratio"
    PERCENT = "percent"


class CurrencyUnit(str, Enum):
    IDR = "IDR"


TUnit = TypeVar("TUnit", bound=Enum)


def _convert(
    value: Decimal,
    *,
    from_unit: TUnit,
    to_unit: TUnit,
    factors: dict[TUnit, Decimal],
) -> Decimal:
    converted_value = to_decimal(value)

    if type(from_unit) is not type(to_unit):
        raise UnitConversionError(
            "Cross-dimension unit conversion is not supported."
        )

    try:
        base_value = converted_value * factors[from_unit]
        return base_value / factors[to_unit]
    except KeyError as error:
        raise UnitConversionError(
            f"Unsupported unit conversion: "
            f"{from_unit!r} to {to_unit!r}."
        ) from error


_MASS_FACTORS = {
    MassUnit.GRAM: Decimal("0.001"),
    MassUnit.KILOGRAM: Decimal("1"),
    MassUnit.TONNE: Decimal("1000"),
}

_VOLUME_FACTORS = {
    VolumeUnit.MILLILITER: Decimal("0.001"),
    VolumeUnit.LITER: Decimal("1"),
    VolumeUnit.CUBIC_METER: Decimal("1000"),
}

_DURATION_FACTORS = {
    DurationUnit.SECOND: Decimal("1"),
    DurationUnit.MINUTE: Decimal("60"),
    DurationUnit.HOUR: Decimal("3600"),
}

_DISTANCE_FACTORS = {
    DistanceUnit.METER: Decimal("1"),
    DistanceUnit.KILOMETER: Decimal("1000"),
}


def convert_mass(
    value: Decimal,
    *,
    from_unit: MassUnit,
    to_unit: MassUnit,
) -> Decimal:
    return _convert(
        value,
        from_unit=from_unit,
        to_unit=to_unit,
        factors=_MASS_FACTORS,
    )


def convert_volume(
    value: Decimal,
    *,
    from_unit: VolumeUnit,
    to_unit: VolumeUnit,
) -> Decimal:
    return _convert(
        value,
        from_unit=from_unit,
        to_unit=to_unit,
        factors=_VOLUME_FACTORS,
    )


def convert_duration(
    value: Decimal,
    *,
    from_unit: DurationUnit,
    to_unit: DurationUnit,
) -> Decimal:
    return _convert(
        value,
        from_unit=from_unit,
        to_unit=to_unit,
        factors=_DURATION_FACTORS,
    )


def convert_distance(
    value: Decimal,
    *,
    from_unit: DistanceUnit,
    to_unit: DistanceUnit,
) -> Decimal:
    return _convert(
        value,
        from_unit=from_unit,
        to_unit=to_unit,
        factors=_DISTANCE_FACTORS,
    )