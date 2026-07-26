from dataclasses import FrozenInstanceError
from decimal import Decimal

import pytest

from assistant.memory.domain.environmental_context import (
    AirQualityEstimate,
    EnvironmentalCharacteristic,
    EnvironmentalContext,
    PrecipitationEstimate,
    TemperatureEstimate,
    TerrainCondition,
    WeatherCondition,
    WindEstimate,
)
from assistant.memory.shared.numeric import ConfidenceScore


def test_environmental_context_with_weather_only_is_valid() -> None:
    context = EnvironmentalContext(
        weather_condition=WeatherCondition.RAINY,
    )

    assert context.weather_condition is WeatherCondition.RAINY
    assert context.precipitation is None
    assert context.temperature is None
    assert context.wind is None
    assert context.flood_risk is None
    assert context.air_quality is None
    assert context.terrain_condition is TerrainCondition.UNKNOWN
    assert context.characteristics == frozenset()


def test_environmental_context_with_characteristic_only_is_valid() -> None:
    context = EnvironmentalContext(
        characteristics={
            EnvironmentalCharacteristic.FLOOD_PRONE,
        },
    )

    assert context.characteristics == frozenset(
        {
            EnvironmentalCharacteristic.FLOOD_PRONE,
        }
    )


def test_empty_environmental_context_is_rejected() -> None:
    with pytest.raises(
        ValueError,
        match="at least one meaningful environmental value",
    ):
        EnvironmentalContext()


def test_precipitation_expected_only_is_valid() -> None:
    estimate = PrecipitationEstimate(
        expected_mm=Decimal("25.5"),
    )

    assert estimate.minimum_mm is None
    assert estimate.expected_mm == Decimal("25.5")
    assert estimate.maximum_mm is None
    assert estimate.probability is None


def test_precipitation_range_is_valid() -> None:
    estimate = PrecipitationEstimate(
        minimum_mm=Decimal("10"),
        expected_mm=Decimal("20"),
        maximum_mm=Decimal("30"),
        probability=ConfidenceScore(Decimal("0.8")),
    )

    assert estimate.minimum_mm == Decimal("10")
    assert estimate.expected_mm == Decimal("20")
    assert estimate.maximum_mm == Decimal("30")
    assert estimate.probability == ConfidenceScore(
        Decimal("0.8")
    )


def test_precipitation_probability_only_is_valid() -> None:
    estimate = PrecipitationEstimate(
        probability=ConfidenceScore(Decimal("0.6")),
    )

    assert estimate.probability == ConfidenceScore(
        Decimal("0.6")
    )


def test_empty_precipitation_estimate_is_rejected() -> None:
    with pytest.raises(
        ValueError,
        match="at least one",
    ):
        PrecipitationEstimate()


@pytest.mark.parametrize(
    "value",
    [
        Decimal("-1"),
        Decimal("-0.1"),
    ],
)
def test_negative_precipitation_is_rejected(
    value: Decimal,
) -> None:
    with pytest.raises(
        ValueError,
        match="non-negative",
    ):
        PrecipitationEstimate(
            expected_mm=value,
        )


def test_invalid_precipitation_order_is_rejected() -> None:
    with pytest.raises(
        ValueError,
        match="ordered",
    ):
        PrecipitationEstimate(
            minimum_mm=Decimal("30"),
            expected_mm=Decimal("20"),
            maximum_mm=Decimal("40"),
        )


@pytest.mark.parametrize(
    "value",
    [
        Decimal("NaN"),
        Decimal("Infinity"),
        Decimal("-Infinity"),
    ],
)
def test_non_finite_precipitation_is_rejected(
    value: Decimal,
) -> None:
    with pytest.raises(
        ValueError,
        match="finite",
    ):
        PrecipitationEstimate(
            expected_mm=value,
        )


def test_temperature_expected_only_is_valid() -> None:
    estimate = TemperatureEstimate(
        expected_celsius=Decimal("31.5"),
    )

    assert estimate.expected_celsius == Decimal("31.5")


def test_negative_temperature_is_valid() -> None:
    estimate = TemperatureEstimate(
        minimum_celsius=Decimal("-5"),
        expected_celsius=Decimal("0"),
        maximum_celsius=Decimal("4"),
    )

    assert estimate.minimum_celsius == Decimal("-5")


def test_empty_temperature_estimate_is_rejected() -> None:
    with pytest.raises(
        ValueError,
        match="at least one",
    ):
        TemperatureEstimate()


def test_invalid_temperature_order_is_rejected() -> None:
    with pytest.raises(
        ValueError,
        match="ordered",
    ):
        TemperatureEstimate(
            minimum_celsius=Decimal("35"),
            expected_celsius=Decimal("30"),
        )


def test_wind_expected_only_is_valid() -> None:
    estimate = WindEstimate(
        expected_kph=Decimal("25"),
    )

    assert estimate.expected_kph == Decimal("25")


def test_negative_wind_speed_is_rejected() -> None:
    with pytest.raises(
        ValueError,
        match="non-negative",
    ):
        WindEstimate(
            expected_kph=Decimal("-1"),
        )


def test_empty_wind_estimate_is_rejected() -> None:
    with pytest.raises(
        ValueError,
        match="at least one",
    ):
        WindEstimate()


def test_invalid_wind_order_is_rejected() -> None:
    with pytest.raises(
        ValueError,
        match="ordered",
    ):
        WindEstimate(
            minimum_kph=Decimal("40"),
            maximum_kph=Decimal("20"),
        )


def test_air_quality_index_is_valid() -> None:
    estimate = AirQualityEstimate(
        index=Decimal("85"),
    )

    assert estimate.index == Decimal("85")


def test_negative_air_quality_index_is_rejected() -> None:
    with pytest.raises(
        ValueError,
        match="non-negative",
    ):
        AirQualityEstimate(
            index=Decimal("-1"),
        )


@pytest.mark.parametrize(
    "value",
    [
        Decimal("NaN"),
        Decimal("Infinity"),
        Decimal("-Infinity"),
    ],
)
def test_non_finite_air_quality_index_is_rejected(
    value: Decimal,
) -> None:
    with pytest.raises(
        ValueError,
        match="finite",
    ):
        AirQualityEstimate(
            index=value,
        )


def test_flood_risk_zero_and_one_are_valid() -> None:
    zero = EnvironmentalContext(
        flood_risk=ConfidenceScore(Decimal("0")),
    )
    one = EnvironmentalContext(
        flood_risk=ConfidenceScore(Decimal("1")),
    )

    assert zero.flood_risk == ConfidenceScore(
        Decimal("0")
    )
    assert one.flood_risk == ConfidenceScore(
        Decimal("1")
    )


def test_invalid_weather_condition_is_rejected() -> None:
    with pytest.raises(
        ValueError,
        match="weather_condition",
    ):
        EnvironmentalContext(
            weather_condition="rainy",  # type: ignore[arg-type]
        )


def test_invalid_terrain_condition_is_rejected() -> None:
    with pytest.raises(
        ValueError,
        match="terrain_condition",
    ):
        EnvironmentalContext(
            weather_condition=WeatherCondition.RAINY,
            terrain_condition="muddy",  # type: ignore[arg-type]
        )


def test_invalid_characteristic_is_rejected() -> None:
    with pytest.raises(
        ValueError,
        match="characteristic",
    ):
        EnvironmentalContext(
            characteristics={
                "flood_prone",  # type: ignore[arg-type]
            },
        )


def test_duplicate_characteristics_are_normalized() -> None:
    context = EnvironmentalContext(
        characteristics=(
            EnvironmentalCharacteristic.FLOOD_PRONE,
            EnvironmentalCharacteristic.FLOOD_PRONE,
        ),
    )

    assert context.characteristics == frozenset(
        {
            EnvironmentalCharacteristic.FLOOD_PRONE,
        }
    )


def test_flood_prone_is_an_environmental_characteristic() -> None:
    assert (
        EnvironmentalCharacteristic.FLOOD_PRONE.value
        == "flood_prone"
    )


def test_metadata_is_frozen_defensively() -> None:
    source_metadata = {
        "labels": [
            "weather",
            "forecast",
        ],
        "details": {
            "source": "user",
        },
    }

    context = EnvironmentalContext(
        weather_condition=WeatherCondition.RAINY,
        metadata=source_metadata,
    )

    source_metadata["labels"].append("changed")
    source_metadata["details"]["source"] = "system"

    assert context.metadata["labels"] == (
        "weather",
        "forecast",
    )
    assert context.metadata["details"]["source"] == "user"


def test_precipitation_estimate_is_immutable() -> None:
    estimate = PrecipitationEstimate(
        expected_mm=Decimal("20"),
    )

    with pytest.raises(FrozenInstanceError):
        estimate.expected_mm = Decimal("25")  # type: ignore[misc]


def test_temperature_estimate_is_immutable() -> None:
    estimate = TemperatureEstimate(
        expected_celsius=Decimal("30"),
    )

    with pytest.raises(FrozenInstanceError):
        estimate.expected_celsius = Decimal("31")  # type: ignore[misc]


def test_wind_estimate_is_immutable() -> None:
    estimate = WindEstimate(
        expected_kph=Decimal("20"),
    )

    with pytest.raises(FrozenInstanceError):
        estimate.expected_kph = Decimal("25")  # type: ignore[misc]


def test_air_quality_estimate_is_immutable() -> None:
    estimate = AirQualityEstimate(
        index=Decimal("80"),
    )

    with pytest.raises(FrozenInstanceError):
        estimate.index = Decimal("90")  # type: ignore[misc]


def test_environmental_context_is_immutable() -> None:
    context = EnvironmentalContext(
        weather_condition=WeatherCondition.RAINY,
    )

    with pytest.raises(FrozenInstanceError):
        context.weather_condition = (  # type: ignore[misc]
            WeatherCondition.CLEAR
        )


def test_precipitation_serialization_round_trip() -> None:
    original = PrecipitationEstimate(
        minimum_mm=Decimal("10"),
        expected_mm=Decimal("20"),
        maximum_mm=Decimal("30"),
        probability=ConfidenceScore(Decimal("0.8")),
    )

    restored = PrecipitationEstimate.from_dict(
        original.to_dict()
    )

    assert restored == original


def test_temperature_serialization_round_trip() -> None:
    original = TemperatureEstimate(
        minimum_celsius=Decimal("28"),
        expected_celsius=Decimal("31"),
        maximum_celsius=Decimal("34"),
    )

    restored = TemperatureEstimate.from_dict(
        original.to_dict()
    )

    assert restored == original


def test_wind_serialization_round_trip() -> None:
    original = WindEstimate(
        minimum_kph=Decimal("10"),
        expected_kph=Decimal("20"),
        maximum_kph=Decimal("30"),
    )

    restored = WindEstimate.from_dict(
        original.to_dict()
    )

    assert restored == original


def test_air_quality_serialization_round_trip() -> None:
    original = AirQualityEstimate(
        index=Decimal("85"),
    )

    restored = AirQualityEstimate.from_dict(
        original.to_dict()
    )

    assert restored == original


def test_environmental_context_serialization_round_trip() -> None:
    original = EnvironmentalContext(
        weather_condition=WeatherCondition.HEAVY_RAIN,
        precipitation=PrecipitationEstimate(
            minimum_mm=Decimal("20"),
            expected_mm=Decimal("40"),
            maximum_mm=Decimal("60"),
            probability=ConfidenceScore(
                Decimal("0.85")
            ),
        ),
        temperature=TemperatureEstimate(
            minimum_celsius=Decimal("25"),
            expected_celsius=Decimal("28"),
            maximum_celsius=Decimal("31"),
        ),
        wind=WindEstimate(
            expected_kph=Decimal("35"),
        ),
        flood_risk=ConfidenceScore(
            Decimal("0.75")
        ),
        air_quality=AirQualityEstimate(
            index=Decimal("90"),
        ),
        terrain_condition=TerrainCondition.MUDDY,
        characteristics={
            EnvironmentalCharacteristic.FLOOD_PRONE,
            EnvironmentalCharacteristic.POOR_DRAINAGE,
        },
        metadata={
            "source": "user",
            "version": 1,
        },
    )

    restored = EnvironmentalContext.from_dict(
        original.to_dict()
    )

    assert restored == original