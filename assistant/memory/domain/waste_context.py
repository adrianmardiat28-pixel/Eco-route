from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from enum import Enum
from types import MappingProxyType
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
from assistant.memory.shared.units import (
    DurationUnit,
    MassUnit,
    VolumeUnit,
)


WasteQuantityUnit = MassUnit | VolumeUnit


class WasteCategory(str, Enum):
    ORGANIC = "organic"
    PLASTIC = "plastic"
    PAPER = "paper"
    GLASS = "glass"
    METAL = "metal"
    TEXTILE = "textile"
    WOOD = "wood"
    RESIDUAL = "residual"
    HAZARDOUS = "hazardous"
    ELECTRONIC = "electronic"
    CONSTRUCTION = "construction"
    MIXED = "mixed"
    OTHER = "other"
    UNKNOWN = "unknown"


class WasteCollectionPattern(str, Enum):
    CONTINUOUS = "continuous"
    SCHEDULED = "scheduled"
    ON_DEMAND = "on_demand"
    END_OF_EVENT = "end_of_event"
    PERIODIC = "periodic"
    PEAK_BASED = "peak_based"
    UNKNOWN = "unknown"


class WasteHandlingCharacteristic(str, Enum):
    REQUIRES_SEPARATION = "requires_separation"
    REQUIRES_COVERED_STORAGE = "requires_covered_storage"
    REQUIRES_COLD_STORAGE = "requires_cold_storage"
    LEAKAGE_RISK = "leakage_risk"
    ODOR_SENSITIVE = "odor_sensitive"
    SHARP_OBJECT_RISK = "sharp_object_risk"
    BIOLOGICAL_RISK = "biological_risk"
    FIRE_RISK = "fire_risk"
    BULKY_MATERIAL = "bulky_material"
    HIGH_MOISTURE = "high_moisture"
    OTHER = "other"


def _optional_text(
    value: str | None,
    field_name: str,
) -> str | None:
    if value is None:
        return None

    normalized = str(value).strip()

    if not normalized:
        raise ValueError(
            f"{field_name} must not be blank."
        )

    return normalized


def _required_text(
    value: str,
    field_name: str,
) -> str:
    normalized = str(value).strip()

    if not normalized:
        raise ValueError(
            f"{field_name} must not be blank."
        )

    return normalized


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


def _serialize_quantity_unit(
    unit: WasteQuantityUnit,
) -> dict[str, str]:
    if isinstance(unit, MassUnit):
        family = "mass"
    elif isinstance(unit, VolumeUnit):
        family = "volume"
    else:
        raise ValueError(
            "unit must be a MassUnit or VolumeUnit."
        )

    return {
        "family": family,
        "value": unit.value,
    }


def _deserialize_quantity_unit(
    payload: Mapping[str, Any],
) -> WasteQuantityUnit:
    family = str(payload["family"])
    value = str(payload["value"])

    if family == "mass":
        return MassUnit(value)

    if family == "volume":
        return VolumeUnit(value)

    raise ValueError(
        f"Unsupported waste quantity unit family: {family}."
    )


@dataclass(frozen=True, slots=True)
class WasteQuantity:
    minimum: Decimal | None = None
    expected: Decimal | None = None
    maximum: Decimal | None = None
    unit: WasteQuantityUnit = MassUnit.KILOGRAM

    def __post_init__(self) -> None:
        if not isinstance(
            self.unit,
            (MassUnit, VolumeUnit),
        ):
            raise ValueError(
                "unit must be a MassUnit or VolumeUnit."
            )

        numeric_range = NumericRange(
            minimum=self.minimum,
            expected=self.expected,
            maximum=self.maximum,
        )

        for value in (
            numeric_range.minimum,
            numeric_range.expected,
            numeric_range.maximum,
        ):
            if (
                value is not None
                and value < Decimal("0")
            ):
                raise ValueError(
                    "WasteQuantity values must be "
                    "non-negative."
                )

        object.__setattr__(
            self,
            "minimum",
            numeric_range.minimum,
        )
        object.__setattr__(
            self,
            "expected",
            numeric_range.expected,
        )
        object.__setattr__(
            self,
            "maximum",
            numeric_range.maximum,
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "minimum": _serialize_decimal(
                self.minimum
            ),
            "expected": _serialize_decimal(
                self.expected
            ),
            "maximum": _serialize_decimal(
                self.maximum
            ),
            "unit": _serialize_quantity_unit(
                self.unit
            ),
        }

    @classmethod
    def from_dict(
        cls,
        payload: Mapping[str, Any],
    ) -> WasteQuantity:
        unit_payload = payload.get("unit")

        if not isinstance(unit_payload, Mapping):
            raise ValueError(
                "unit payload must be a mapping."
            )

        return cls(
            minimum=_deserialize_decimal(
                payload.get("minimum")
            ),
            expected=_deserialize_decimal(
                payload.get("expected")
            ),
            maximum=_deserialize_decimal(
                payload.get("maximum")
            ),
            unit=_deserialize_quantity_unit(
                unit_payload
            ),
        )


@dataclass(frozen=True, slots=True)
class GenerationRate:
    quantity: WasteQuantity
    per: DurationUnit

    def __post_init__(self) -> None:
        if not isinstance(
            self.quantity,
            WasteQuantity,
        ):
            raise ValueError(
                "quantity must be a WasteQuantity."
            )

        if not isinstance(
            self.per,
            DurationUnit,
        ):
            raise ValueError(
                "per must be a DurationUnit."
            )

    def to_dict(self) -> dict[str, Any]:
        return {
            "quantity": self.quantity.to_dict(),
            "per": self.per.value,
        }

    @classmethod
    def from_dict(
        cls,
        payload: Mapping[str, Any],
    ) -> GenerationRate:
        quantity_payload = payload.get(
            "quantity"
        )

        if not isinstance(
            quantity_payload,
            Mapping,
        ):
            raise ValueError(
                "quantity payload must be a mapping."
            )

        return cls(
            quantity=WasteQuantity.from_dict(
                quantity_payload
            ),
            per=DurationUnit(
                str(payload["per"])
            ),
        )


@dataclass(frozen=True, slots=True)
class WasteStream:
    stream_id: str
    category: WasteCategory
    name: str | None = None
    quantity: WasteQuantity | None = None

    def __post_init__(self) -> None:
        stream_id = _required_text(
            self.stream_id,
            "stream_id",
        )
        name = _optional_text(
            self.name,
            "name",
        )

        if not isinstance(
            self.category,
            WasteCategory,
        ):
            raise ValueError(
                "category must be a valid "
                "WasteCategory."
            )

        if (
            self.quantity is not None
            and not isinstance(
                self.quantity,
                WasteQuantity,
            )
        ):
            raise ValueError(
                "quantity must be a WasteQuantity."
            )

        object.__setattr__(
            self,
            "stream_id",
            stream_id,
        )
        object.__setattr__(
            self,
            "name",
            name,
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "stream_id": self.stream_id,
            "category": self.category.value,
            "name": self.name,
            "quantity": (
                self.quantity.to_dict()
                if self.quantity is not None
                else None
            ),
        }

    @classmethod
    def from_dict(
        cls,
        payload: Mapping[str, Any],
    ) -> WasteStream:
        quantity_payload = payload.get(
            "quantity"
        )

        if (
            quantity_payload is not None
            and not isinstance(
                quantity_payload,
                Mapping,
            )
        ):
            raise ValueError(
                "quantity payload must be a mapping."
            )

        return cls(
            stream_id=str(
                payload["stream_id"]
            ),
            category=WasteCategory(
                str(payload["category"])
            ),
            name=payload.get("name"),
            quantity=(
                WasteQuantity.from_dict(
                    quantity_payload
                )
                if quantity_payload is not None
                else None
            ),
        )


@dataclass(frozen=True, slots=True)
class WasteComposition:
    percentages: Mapping[
        WasteCategory,
        Decimal,
    ]

    def __post_init__(self) -> None:
        if not self.percentages:
            raise ValueError(
                "WasteComposition requires at least "
                "one category percentage."
            )

        normalized: dict[
            WasteCategory,
            Decimal,
        ] = {}

        for category, value in self.percentages.items():
            if not isinstance(
                category,
                WasteCategory,
            ):
                raise ValueError(
                    "Each composition key must be "
                    "a WasteCategory."
                )

            converted = to_decimal(value)

            if (
                converted < Decimal("0")
                or converted > Decimal("100")
            ):
                raise ValueError(
                    "Composition percentage must be "
                    "between 0 and 100."
                )

            normalized[category] = converted

        total = sum(
            normalized.values(),
            Decimal("0"),
        )

        if total > Decimal("100"):
            raise ValueError(
                "Composition total must not exceed 100."
            )

        ordered = dict(
            sorted(
                normalized.items(),
                key=lambda item: item[0].value,
            )
        )

        object.__setattr__(
            self,
            "percentages",
            MappingProxyType(ordered),
        )

    @property
    def total_percentage(self) -> Decimal:
        return sum(
            self.percentages.values(),
            Decimal("0"),
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            category.value: serialize_primitive(
                value
            )
            for category, value
            in self.percentages.items()
        }

    @classmethod
    def from_dict(
        cls,
        payload: Mapping[str, Any],
    ) -> WasteComposition:
        restored: dict[
            WasteCategory,
            Decimal,
        ] = {}

        for category, value in payload.items():
            decimal_value = _deserialize_decimal(
                value
            )

            if decimal_value is None:
                raise ValueError(
                    "Composition value cannot be null."
                )

            restored[
                WasteCategory(str(category))
            ] = decimal_value

        return cls(
            percentages=restored
        )


@dataclass(frozen=True, slots=True)
class ContaminationEstimate:
    ratio: ConfidenceScore

    def __post_init__(self) -> None:
        if not isinstance(
            self.ratio,
            ConfidenceScore,
        ):
            raise ValueError(
                "ratio must be a ConfidenceScore."
            )

    def to_dict(self) -> dict[str, Any]:
        return {
            "ratio": serialize_primitive(
                self.ratio.value
            ),
        }

    @classmethod
    def from_dict(
        cls,
        payload: Mapping[str, Any],
    ) -> ContaminationEstimate:
        restored = _deserialize_decimal(
            payload.get("ratio")
        )

        if restored is None:
            raise ValueError(
                "Contamination ratio is required."
            )

        return cls(
            ratio=ConfidenceScore(restored)
        )


@dataclass(frozen=True, slots=True)
class WasteContext:
    waste_streams: tuple[WasteStream, ...] = ()
    total_generation: WasteQuantity | None = None
    generation_rate: GenerationRate | None = None
    composition: WasteComposition | None = None
    contamination: ContaminationEstimate | None = None
    collection_pattern: WasteCollectionPattern = (
        WasteCollectionPattern.UNKNOWN
    )
    handling_characteristics: frozenset[
        WasteHandlingCharacteristic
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
        streams = tuple(
            self.waste_streams
        )

        self._validate_streams(streams)
        self._validate_optional_types()

        if not isinstance(
            self.collection_pattern,
            WasteCollectionPattern,
        ):
            raise ValueError(
                "collection_pattern must be a valid "
                "WasteCollectionPattern."
            )

        characteristics = self._freeze_characteristics(
            self.handling_characteristics
        )

        if (
            not streams
            and self.total_generation is None
            and self.generation_rate is None
            and self.composition is None
            and self.contamination is None
            and self.collection_pattern
            is WasteCollectionPattern.UNKNOWN
            and not characteristics
        ):
            raise ValueError(
                "WasteContext requires at least one "
                "meaningful waste value."
            )

        metadata = freeze_metadata(
            self.metadata
        )

        object.__setattr__(
            self,
            "waste_streams",
            streams,
        )
        object.__setattr__(
            self,
            "handling_characteristics",
            characteristics,
        )
        object.__setattr__(
            self,
            "metadata",
            metadata,
        )

    @staticmethod
    def _validate_streams(
        streams: tuple[WasteStream, ...],
    ) -> None:
        seen_ids: set[str] = set()

        for stream in streams:
            if not isinstance(
                stream,
                WasteStream,
            ):
                raise ValueError(
                    "Each waste stream must be "
                    "a WasteStream."
                )

            if stream.stream_id in seen_ids:
                raise ValueError(
                    "Duplicate waste stream_id: "
                    f"{stream.stream_id}."
                )

            seen_ids.add(
                stream.stream_id
            )

    def _validate_optional_types(self) -> None:
        for field_name, value, expected_type in (
            (
                "total_generation",
                self.total_generation,
                WasteQuantity,
            ),
            (
                "generation_rate",
                self.generation_rate,
                GenerationRate,
            ),
            (
                "composition",
                self.composition,
                WasteComposition,
            ),
            (
                "contamination",
                self.contamination,
                ContaminationEstimate,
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

    @staticmethod
    def _freeze_characteristics(
        values: Iterable[
            WasteHandlingCharacteristic
        ],
    ) -> frozenset[
        WasteHandlingCharacteristic
    ]:
        normalized = frozenset(values)

        for characteristic in normalized:
            if not isinstance(
                characteristic,
                WasteHandlingCharacteristic,
            ):
                raise ValueError(
                    "Each waste handling characteristic "
                    "must be a valid "
                    "WasteHandlingCharacteristic."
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
                "WasteContext metadata must serialize "
                "to a mapping."
            )

        return {
            "waste_streams": [
                stream.to_dict()
                for stream in self.waste_streams
            ],
            "total_generation": (
                self.total_generation.to_dict()
                if self.total_generation is not None
                else None
            ),
            "generation_rate": (
                self.generation_rate.to_dict()
                if self.generation_rate is not None
                else None
            ),
            "composition": (
                self.composition.to_dict()
                if self.composition is not None
                else None
            ),
            "contamination": (
                self.contamination.to_dict()
                if self.contamination is not None
                else None
            ),
            "collection_pattern": (
                self.collection_pattern.value
            ),
            "handling_characteristics": [
                characteristic.value
                for characteristic in sorted(
                    self.handling_characteristics,
                    key=lambda item: item.value,
                )
            ],
            "metadata": serialized_metadata,
        }

    @classmethod
    def from_dict(
        cls,
        payload: Mapping[str, Any],
    ) -> WasteContext:
        streams_payload = payload.get(
            "waste_streams",
            [],
        )

        if not isinstance(
            streams_payload,
            (list, tuple),
        ):
            raise ValueError(
                "waste_streams payload must be "
                "a collection."
            )

        def optional_mapping(
            key: str,
        ) -> Mapping[str, Any] | None:
            value = payload.get(key)

            if (
                value is not None
                and not isinstance(
                    value,
                    Mapping,
                )
            ):
                raise ValueError(
                    f"{key} payload must be a mapping."
                )

            return value

        total_payload = optional_mapping(
            "total_generation"
        )
        rate_payload = optional_mapping(
            "generation_rate"
        )
        composition_payload = optional_mapping(
            "composition"
        )
        contamination_payload = optional_mapping(
            "contamination"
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

        return cls(
            waste_streams=tuple(
                WasteStream.from_dict(item)
                for item in streams_payload
            ),
            total_generation=(
                WasteQuantity.from_dict(
                    total_payload
                )
                if total_payload is not None
                else None
            ),
            generation_rate=(
                GenerationRate.from_dict(
                    rate_payload
                )
                if rate_payload is not None
                else None
            ),
            composition=(
                WasteComposition.from_dict(
                    composition_payload
                )
                if composition_payload is not None
                else None
            ),
            contamination=(
                ContaminationEstimate.from_dict(
                    contamination_payload
                )
                if contamination_payload is not None
                else None
            ),
            collection_pattern=WasteCollectionPattern(
                str(
                    payload.get(
                        "collection_pattern",
                        WasteCollectionPattern.UNKNOWN.value,
                    )
                )
            ),
            handling_characteristics=frozenset(
                WasteHandlingCharacteristic(
                    str(value)
                )
                for value in payload.get(
                    "handling_characteristics",
                    [],
                )
            ),
            metadata=metadata_payload,
        )