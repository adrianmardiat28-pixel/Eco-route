from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from enum import Enum
from typing import Any, Iterable, Mapping

from assistant.memory.shared.metadata import (
    SerializableMetadataValue,
    freeze_metadata,
)
from assistant.memory.shared.numeric import (
    ConfidenceScore,
    NumericRange,
    to_decimal,
)
from assistant.memory.shared.serialization import (
    deserialize_primitive,
    serialize_primitive,
)


class WeatherCondition(str, Enum):
    CLEAR = "clear"
    CLOUDY = "cloudy"
    OVERCAST = "overcast"
    DRIZZLE = "drizzle"
    RAINY = "rainy"
    HEAVY_RAIN = "heavy_rain"
    THUNDERSTORM = "thunderstorm"
    FOGGY = "foggy"
    WINDY = "windy"
    EXTREME_HEAT = "extreme_heat"
    OTHER = "other"
    UNKNOWN = "unknown"


class TerrainCondition(str, Enum):
    DRY = "dry"
    WET = "wet"
    MUDDY = "muddy"
    FLOODED = "flooded"
    SLIPPERY = "slippery"
    DUSTY = "dusty"
    DAMAGED = "damaged"
    OTHER = "other"
    UNKNOWN = "unknown"


class EnvironmentalCharacteristic(str, Enum):
    FLOOD_PRONE = "flood_prone"
    POOR_DRAINAGE = "poor_drainage"
    HIGH_HUMIDITY = "high_humidity"
    HIGH_HEAT_EXPOSURE = "high_heat_exposure"
    STRONG_WIND_EXPOSURE = "strong_wind_exposure"
    AIR_POLLUTION_SENSITIVE = "air_pollution_sensitive"
    WATER_CONTAMINATION_RISK = "water_contamination_risk"
    ODOR_SENSITIVE_AREA = "odor_sensitive_area"
    OTHER = "other"


def _serialize_decimal(
    value: Decimal | None,
) -> Any:
    if value is None:
        return None

    return serialize_primitive(value)


def _deserialize_decimal(
    value: Any,
) -> Decimal | None:
    if value is None:
        return None

    restored = deserialize_primitive(value)

    if not isinstance(restored, Decimal):
        raise ValueError(
            "Serialized numeric value must resolve "
            "to Decimal."
        )

    return restored


def _build_range(
    *,
    minimum: Any,
    expected: Any,
    maximum: Any,
) -> NumericRange:
    return NumericRange(
        minimum=minimum,
        expected=expected,
        maximum=maximum,
    )


def _validate_non_negative_range(
    numeric_range: NumericRange,
    field_name: str,
) -> None:
    for value in (
        numeric_range.minimum,
        numeric_range.expected,
        numeric_range.maximum,
    ):
        if value is not None and value < Decimal("0"):
            raise ValueError(
                f"{field_name} values must be non-negative."
            )


@dataclass(frozen=True, slots=True)
class PrecipitationEstimate:
    minimum_mm: Decimal | None = None
    expected_mm: Decimal | None = None
    maximum_mm: Decimal | None = None
    probability: ConfidenceScore | None = None

    def __post_init__(self) -> None:
        if (
            self.minimum_mm is None
            and self.expected_mm is None
            and self.maximum_mm is None
            and self.probability is None
        ):
            raise ValueError(
                "PrecipitationEstimate requires at least "
                "one amount or probability value."
            )

        numeric_range = None

        if any(
            value is not None
            for value in (
                self.minimum_mm,
                self.expected_mm,
                self.maximum_mm,
            )
        ):
            numeric_range = _build_range(
                minimum=self.minimum_mm,
                expected=self.expected_mm,
                maximum=self.maximum_mm,
            )
            _validate_non_negative_range(
                numeric_range,
                "PrecipitationEstimate",
            )

        if (
            self.probability is not None
            and not isinstance(
                self.probability,
                ConfidenceScore,
            )
        ):
            raise ValueError(
                "probability must be a ConfidenceScore."
            )

        object.__setattr__(
            self,
            "minimum_mm",
            (
                numeric_range.minimum
                if numeric_range is not None
                else None
            ),
        )
        object.__setattr__(
            self,
            "expected_mm",
            (
                numeric_range.expected
                if numeric_range is not None
                else None
            ),
        )
        object.__setattr__(
            self,
            "maximum_mm",
            (
                numeric_range.maximum
                if numeric_range is not None
                else None
            ),
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "minimum_mm": _serialize_decimal(
                self.minimum_mm
            ),
            "expected_mm": _serialize_decimal(
                self.expected_mm
            ),
            "maximum_mm": _serialize_decimal(
                self.maximum_mm
            ),
            "probability": (
                _serialize_decimal(
                    self.probability.value
                )
                if self.probability is not None
                else None
            ),
        }

    @classmethod
    def from_dict(
        cls,
        payload: Mapping[str, Any],
    ) -> PrecipitationEstimate:
        probability = _deserialize_decimal(
            payload.get("probability")
        )

        return cls(
            minimum_mm=_deserialize_decimal(
                payload.get("minimum_mm")
            ),
            expected_mm=_deserialize_decimal(
                payload.get("expected_mm")
            ),
            maximum_mm=_deserialize_decimal(
                payload.get("maximum_mm")
            ),
            probability=(
                ConfidenceScore(probability)
                if probability is not None
                else None
            ),
        )


@dataclass(frozen=True, slots=True)
class TemperatureEstimate:
    minimum_celsius: Decimal | None = None
    expected_celsius: Decimal | None = None
    maximum_celsius: Decimal | None = None

    def __post_init__(self) -> None:
        numeric_range = _build_range(
            minimum=self.minimum_celsius,
            expected=self.expected_celsius,
            maximum=self.maximum_celsius,
        )

        object.__setattr__(
            self,
            "minimum_celsius",
            numeric_range.minimum,
        )
        object.__setattr__(
            self,
            "expected_celsius",
            numeric_range.expected,
        )
        object.__setattr__(
            self,
            "maximum_celsius",
            numeric_range.maximum,
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "minimum_celsius": _serialize_decimal(
                self.minimum_celsius
            ),
            "expected_celsius": _serialize_decimal(
                self.expected_celsius
            ),
            "maximum_celsius": _serialize_decimal(
                self.maximum_celsius
            ),
        }

    @classmethod
    def from_dict(
        cls,
        payload: Mapping[str, Any],
    ) -> TemperatureEstimate:
        return cls(
            minimum_celsius=_deserialize_decimal(
                payload.get("minimum_celsius")
            ),
            expected_celsius=_deserialize_decimal(
                payload.get("expected_celsius")
            ),
            maximum_celsius=_deserialize_decimal(
                payload.get("maximum_celsius")
            ),
        )


@dataclass(frozen=True, slots=True)
class WindEstimate:
    minimum_kph: Decimal | None = None
    expected_kph: Decimal | None = None
    maximum_kph: Decimal | None = None

    def __post_init__(self) -> None:
        numeric_range = _build_range(
            minimum=self.minimum_kph,
            expected=self.expected_kph,
            maximum=self.maximum_kph,
        )

        _validate_non_negative_range(
            numeric_range,
            "WindEstimate",
        )

        object.__setattr__(
            self,
            "minimum_kph",
            numeric_range.minimum,
        )
        object.__setattr__(
            self,
            "expected_kph",
            numeric_range.expected,
        )
        object.__setattr__(
            self,
            "maximum_kph",
            numeric_range.maximum,
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "minimum_kph": _serialize_decimal(
                self.minimum_kph
            ),
            "expected_kph": _serialize_decimal(
                self.expected_kph
            ),
            "maximum_kph": _serialize_decimal(
                self.maximum_kph
            ),
        }

    @classmethod
    def from_dict(
        cls,
        payload: Mapping[str, Any],
    ) -> WindEstimate:
        return cls(
            minimum_kph=_deserialize_decimal(
                payload.get("minimum_kph")
            ),
            expected_kph=_deserialize_decimal(
                payload.get("expected_kph")
            ),
            maximum_kph=_deserialize_decimal(
                payload.get("maximum_kph")
            ),
        )


@dataclass(frozen=True, slots=True)
class AirQualityEstimate:
    index: Decimal

    def __post_init__(self) -> None:
        converted = to_decimal(self.index)

        if converted < Decimal("0"):
            raise ValueError(
                "AirQualityEstimate index must be "
                "non-negative."
            )

        object.__setattr__(
            self,
            "index",
            converted,
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "index": serialize_primitive(
                self.index
            ),
        }

    @classmethod
    def from_dict(
        cls,
        payload: Mapping[str, Any],
    ) -> AirQualityEstimate:
        restored = _deserialize_decimal(
            payload.get("index")
        )

        if restored is None:
            raise ValueError(
                "AirQualityEstimate index is required."
            )

        return cls(
            index=restored,
        )


@dataclass(frozen=True, slots=True)
class EnvironmentalContext:
    weather_condition: WeatherCondition | None = None
    precipitation: PrecipitationEstimate | None = None
    temperature: TemperatureEstimate | None = None
    wind: WindEstimate | None = None
    flood_risk: ConfidenceScore | None = None
    air_quality: AirQualityEstimate | None = None
    terrain_condition: TerrainCondition = (
        TerrainCondition.UNKNOWN
    )
    characteristics: frozenset[
        EnvironmentalCharacteristic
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
        if (
            self.weather_condition is not None
            and not isinstance(
                self.weather_condition,
                WeatherCondition,
            )
        ):
            raise ValueError(
                "weather_condition must be a valid "
                "WeatherCondition."
            )

        if not isinstance(
            self.terrain_condition,
            TerrainCondition,
        ):
            raise ValueError(
                "terrain_condition must be a valid "
                "TerrainCondition."
            )

        for field_name, value, expected_type in (
            (
                "precipitation",
                self.precipitation,
                PrecipitationEstimate,
            ),
            (
                "temperature",
                self.temperature,
                TemperatureEstimate,
            ),
            (
                "wind",
                self.wind,
                WindEstimate,
            ),
            (
                "flood_risk",
                self.flood_risk,
                ConfidenceScore,
            ),
            (
                "air_quality",
                self.air_quality,
                AirQualityEstimate,
            ),
        ):
            if (
                value is not None
                and not isinstance(
                    value,
                    expected_type,
                )
            ):
                raise ValueError(
                    f"{field_name} must be a "
                    f"{expected_type.__name__}."
                )

        characteristics = self._freeze_characteristics(
            self.characteristics
        )

        if (
            self.weather_condition is None
            and self.precipitation is None
            and self.temperature is None
            and self.wind is None
            and self.flood_risk is None
            and self.air_quality is None
            and self.terrain_condition
            is TerrainCondition.UNKNOWN
            and not characteristics
        ):
            raise ValueError(
                "EnvironmentalContext requires at least "
                "one meaningful environmental value."
            )

        metadata = freeze_metadata(
            self.metadata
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

    @staticmethod
    def _freeze_characteristics(
        values: Iterable[
            EnvironmentalCharacteristic
        ],
    ) -> frozenset[EnvironmentalCharacteristic]:
        normalized = frozenset(values)

        for characteristic in normalized:
            if not isinstance(
                characteristic,
                EnvironmentalCharacteristic,
            ):
                raise ValueError(
                    "Each environmental characteristic "
                    "must be a valid "
                    "EnvironmentalCharacteristic."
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
                "EnvironmentalContext metadata must "
                "serialize to a mapping."
            )

        return {
            "weather_condition": (
                self.weather_condition.value
                if self.weather_condition is not None
                else None
            ),
            "precipitation": (
                self.precipitation.to_dict()
                if self.precipitation is not None
                else None
            ),
            "temperature": (
                self.temperature.to_dict()
                if self.temperature is not None
                else None
            ),
            "wind": (
                self.wind.to_dict()
                if self.wind is not None
                else None
            ),
            "flood_risk": (
                serialize_primitive(
                    self.flood_risk.value
                )
                if self.flood_risk is not None
                else None
            ),
            "air_quality": (
                self.air_quality.to_dict()
                if self.air_quality is not None
                else None
            ),
            "terrain_condition": (
                self.terrain_condition.value
            ),
            "characteristics": [
                characteristic.value
                for characteristic in sorted(
                    self.characteristics,
                    key=lambda item: item.value,
                )
            ],
            "metadata": serialized_metadata,
        }

    @classmethod
    def from_dict(
        cls,
        payload: Mapping[str, Any],
    ) -> EnvironmentalContext:
        def optional_mapping(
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

        precipitation_payload = optional_mapping(
            "precipitation"
        )
        temperature_payload = optional_mapping(
            "temperature"
        )
        wind_payload = optional_mapping(
            "wind"
        )
        air_quality_payload = optional_mapping(
            "air_quality"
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

        flood_risk_value = _deserialize_decimal(
            payload.get("flood_risk")
        )

        weather_value = payload.get(
            "weather_condition"
        )

        return cls(
            weather_condition=(
                WeatherCondition(str(weather_value))
                if weather_value is not None
                else None
            ),
            precipitation=(
                PrecipitationEstimate.from_dict(
                    precipitation_payload
                )
                if precipitation_payload is not None
                else None
            ),
            temperature=(
                TemperatureEstimate.from_dict(
                    temperature_payload
                )
                if temperature_payload is not None
                else None
            ),
            wind=(
                WindEstimate.from_dict(
                    wind_payload
                )
                if wind_payload is not None
                else None
            ),
            flood_risk=(
                ConfidenceScore(flood_risk_value)
                if flood_risk_value is not None
                else None
            ),
            air_quality=(
                AirQualityEstimate.from_dict(
                    air_quality_payload
                )
                if air_quality_payload is not None
                else None
            ),
            terrain_condition=TerrainCondition(
                str(
                    payload.get(
                        "terrain_condition",
                        TerrainCondition.UNKNOWN.value,
                    )
                )
            ),
            characteristics=frozenset(
                EnvironmentalCharacteristic(
                    str(value)
                )
                for value in payload.get(
                    "characteristics",
                    [],
                )
            ),
            metadata=metadata_payload,
        )