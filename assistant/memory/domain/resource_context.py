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
)
from assistant.memory.shared.serialization import (
    deserialize_primitive,
    serialize_primitive,
)
from assistant.memory.shared.units import (
    CountUnit,
    DurationUnit,
    MassUnit,
    VolumeUnit,
)


CapacityUnit = MassUnit | VolumeUnit


class ResourceCategory(str, Enum):
    VEHICLE = "vehicle"
    WORKER = "worker"
    CONTAINER = "container"
    EQUIPMENT = "equipment"
    FACILITY = "facility"
    COLLECTION_POINT = "collection_point"
    TRANSFER_STATION = "transfer_station"
    PROCESSING_UNIT = "processing_unit"
    STORAGE_AREA = "storage_area"
    OTHER = "other"
    UNKNOWN = "unknown"


class ResourceStatus(str, Enum):
    AVAILABLE = "available"
    PARTIALLY_AVAILABLE = "partially_available"
    RESERVED = "reserved"
    IN_USE = "in_use"
    MAINTENANCE = "maintenance"
    UNAVAILABLE = "unavailable"
    UNKNOWN = "unknown"


class ResourceDeploymentPattern(str, Enum):
    FIXED = "fixed"
    MOBILE = "mobile"
    CENTRALIZED = "centralized"
    DISTRIBUTED = "distributed"
    ON_DEMAND = "on_demand"
    SCHEDULED = "scheduled"
    TEMPORARY = "temporary"
    UNKNOWN = "unknown"


class ResourceCharacteristic(str, Enum):
    LIMITED_CAPACITY = "limited_capacity"
    SHARED_RESOURCE = "shared_resource"
    TEMPORARY_RESOURCE = "temporary_resource"
    MANUAL_OPERATION = "manual_operation"
    MECHANIZED_OPERATION = "mechanized_operation"
    REQUIRES_TRAINED_OPERATOR = "requires_trained_operator"
    REQUIRES_MAINTENANCE = "requires_maintenance"
    LIMITED_AVAILABILITY = "limited_availability"
    HIGH_MOBILITY = "high_mobility"
    OTHER = "other"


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


def _serialize_capacity_unit(
    unit: CapacityUnit,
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


def _deserialize_capacity_unit(
    payload: Mapping[str, Any],
) -> CapacityUnit:
    family = str(payload["family"])
    value = str(payload["value"])

    if family == "mass":
        return MassUnit(value)

    if family == "volume":
        return VolumeUnit(value)

    raise ValueError(
        f"Unsupported capacity unit family: {family}."
    )


@dataclass(frozen=True, slots=True)
class ResourceQuantity:
    minimum: Decimal | None = None
    expected: Decimal | None = None
    maximum: Decimal | None = None
    unit: CountUnit = CountUnit.ITEM

    def __post_init__(self) -> None:
        if not isinstance(self.unit, CountUnit):
            raise ValueError(
                "unit must be a CountUnit."
            )

        numeric_range = NumericRange(
            minimum=self.minimum,
            expected=self.expected,
            maximum=self.maximum,
        )

        _validate_non_negative_range(
            numeric_range,
            "ResourceQuantity",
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
            "minimum": _serialize_decimal(self.minimum),
            "expected": _serialize_decimal(self.expected),
            "maximum": _serialize_decimal(self.maximum),
            "unit": self.unit.value,
        }

    @classmethod
    def from_dict(
        cls,
        payload: Mapping[str, Any],
    ) -> ResourceQuantity:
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
            unit=CountUnit(
                str(payload["unit"])
            ),
        )


@dataclass(frozen=True, slots=True)
class ProcessingCapacity:
    minimum: Decimal | None = None
    expected: Decimal | None = None
    maximum: Decimal | None = None
    unit: CapacityUnit = MassUnit.KILOGRAM
    per: DurationUnit = DurationUnit.HOUR

    def __post_init__(self) -> None:
        if not isinstance(
            self.unit,
            (MassUnit, VolumeUnit),
        ):
            raise ValueError(
                "unit must be a MassUnit or VolumeUnit."
            )

        if not isinstance(self.per, DurationUnit):
            raise ValueError(
                "per must be a DurationUnit."
            )

        numeric_range = NumericRange(
            minimum=self.minimum,
            expected=self.expected,
            maximum=self.maximum,
        )

        _validate_non_negative_range(
            numeric_range,
            "ProcessingCapacity",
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
            "minimum": _serialize_decimal(self.minimum),
            "expected": _serialize_decimal(self.expected),
            "maximum": _serialize_decimal(self.maximum),
            "unit": _serialize_capacity_unit(self.unit),
            "per": self.per.value,
        }

    @classmethod
    def from_dict(
        cls,
        payload: Mapping[str, Any],
    ) -> ProcessingCapacity:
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
            unit=_deserialize_capacity_unit(
                unit_payload
            ),
            per=DurationUnit(
                str(payload["per"])
            ),
        )


@dataclass(frozen=True, slots=True)
class ResourceItem:
    resource_id: str
    category: ResourceCategory
    name: str | None = None
    status: ResourceStatus = ResourceStatus.UNKNOWN
    quantity: ResourceQuantity | None = None
    capacity: ProcessingCapacity | None = None
    availability: ConfidenceScore | None = None

    def __post_init__(self) -> None:
        resource_id = _required_text(
            self.resource_id,
            "resource_id",
        )
        name = _optional_text(
            self.name,
            "name",
        )

        if not isinstance(
            self.category,
            ResourceCategory,
        ):
            raise ValueError(
                "category must be a valid ResourceCategory."
            )

        if not isinstance(
            self.status,
            ResourceStatus,
        ):
            raise ValueError(
                "status must be a valid ResourceStatus."
            )

        if (
            self.quantity is not None
            and not isinstance(
                self.quantity,
                ResourceQuantity,
            )
        ):
            raise ValueError(
                "quantity must be a ResourceQuantity."
            )

        if (
            self.capacity is not None
            and not isinstance(
                self.capacity,
                ProcessingCapacity,
            )
        ):
            raise ValueError(
                "capacity must be a ProcessingCapacity."
            )

        if (
            self.availability is not None
            and not isinstance(
                self.availability,
                ConfidenceScore,
            )
        ):
            raise ValueError(
                "availability must be a ConfidenceScore."
            )

        object.__setattr__(
            self,
            "resource_id",
            resource_id,
        )
        object.__setattr__(
            self,
            "name",
            name,
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "resource_id": self.resource_id,
            "category": self.category.value,
            "name": self.name,
            "status": self.status.value,
            "quantity": (
                self.quantity.to_dict()
                if self.quantity is not None
                else None
            ),
            "capacity": (
                self.capacity.to_dict()
                if self.capacity is not None
                else None
            ),
            "availability": (
                serialize_primitive(
                    self.availability.value
                )
                if self.availability is not None
                else None
            ),
        }

    @classmethod
    def from_dict(
        cls,
        payload: Mapping[str, Any],
    ) -> ResourceItem:
        quantity_payload = payload.get("quantity")
        capacity_payload = payload.get("capacity")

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

        if (
            capacity_payload is not None
            and not isinstance(
                capacity_payload,
                Mapping,
            )
        ):
            raise ValueError(
                "capacity payload must be a mapping."
            )

        availability_value = _deserialize_decimal(
            payload.get("availability")
        )

        return cls(
            resource_id=str(
                payload["resource_id"]
            ),
            category=ResourceCategory(
                str(payload["category"])
            ),
            name=payload.get("name"),
            status=ResourceStatus(
                str(
                    payload.get(
                        "status",
                        ResourceStatus.UNKNOWN.value,
                    )
                )
            ),
            quantity=(
                ResourceQuantity.from_dict(
                    quantity_payload
                )
                if quantity_payload is not None
                else None
            ),
            capacity=(
                ProcessingCapacity.from_dict(
                    capacity_payload
                )
                if capacity_payload is not None
                else None
            ),
            availability=(
                ConfidenceScore(
                    availability_value
                )
                if availability_value is not None
                else None
            ),
        )


@dataclass(frozen=True, slots=True)
class ResourceContext:
    resources: tuple[ResourceItem, ...] = ()
    processing_capacity: ProcessingCapacity | None = None
    overall_availability: ConfidenceScore | None = None
    deployment_pattern: ResourceDeploymentPattern = (
        ResourceDeploymentPattern.UNKNOWN
    )
    characteristics: frozenset[
        ResourceCharacteristic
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
        resources = self._normalize_resources(
            tuple(self.resources)
        )

        if (
            self.processing_capacity is not None
            and not isinstance(
                self.processing_capacity,
                ProcessingCapacity,
            )
        ):
            raise ValueError(
                "processing_capacity must be a "
                "ProcessingCapacity."
            )

        if (
            self.overall_availability is not None
            and not isinstance(
                self.overall_availability,
                ConfidenceScore,
            )
        ):
            raise ValueError(
                "overall_availability must be a "
                "ConfidenceScore."
            )

        if not isinstance(
            self.deployment_pattern,
            ResourceDeploymentPattern,
        ):
            raise ValueError(
                "deployment_pattern must be a valid "
                "ResourceDeploymentPattern."
            )

        characteristics = self._freeze_characteristics(
            self.characteristics
        )

        if (
            not resources
            and self.processing_capacity is None
            and self.overall_availability is None
            and self.deployment_pattern
            is ResourceDeploymentPattern.UNKNOWN
            and not characteristics
        ):
            raise ValueError(
                "ResourceContext requires at least one "
                "meaningful resource value."
            )

        metadata = freeze_metadata(
            self.metadata
        )

        object.__setattr__(
            self,
            "resources",
            resources,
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
    def _normalize_resources(
        resources: tuple[ResourceItem, ...],
    ) -> tuple[ResourceItem, ...]:
        seen_ids: set[str] = set()

        for resource in resources:
            if not isinstance(
                resource,
                ResourceItem,
            ):
                raise ValueError(
                    "Each resource must be a ResourceItem."
                )

            if resource.resource_id in seen_ids:
                raise ValueError(
                    "Duplicate resource_id: "
                    f"{resource.resource_id}."
                )

            seen_ids.add(resource.resource_id)

        return tuple(
            sorted(
                resources,
                key=lambda item: item.resource_id,
            )
        )

    @staticmethod
    def _freeze_characteristics(
        values: Iterable[
            ResourceCharacteristic
        ],
    ) -> frozenset[ResourceCharacteristic]:
        normalized = frozenset(values)

        for characteristic in normalized:
            if not isinstance(
                characteristic,
                ResourceCharacteristic,
            ):
                raise ValueError(
                    "Each resource characteristic must "
                    "be a valid ResourceCharacteristic."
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
                "ResourceContext metadata must serialize "
                "to a mapping."
            )

        return {
            "resources": [
                resource.to_dict()
                for resource in self.resources
            ],
            "processing_capacity": (
                self.processing_capacity.to_dict()
                if self.processing_capacity is not None
                else None
            ),
            "overall_availability": (
                serialize_primitive(
                    self.overall_availability.value
                )
                if self.overall_availability is not None
                else None
            ),
            "deployment_pattern": (
                self.deployment_pattern.value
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
    ) -> ResourceContext:
        resources_payload = payload.get(
            "resources",
            [],
        )

        if not isinstance(
            resources_payload,
            (list, tuple),
        ):
            raise ValueError(
                "resources payload must be a collection."
            )

        capacity_payload = payload.get(
            "processing_capacity"
        )

        if (
            capacity_payload is not None
            and not isinstance(
                capacity_payload,
                Mapping,
            )
        ):
            raise ValueError(
                "processing_capacity payload must be "
                "a mapping."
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

        availability_value = _deserialize_decimal(
            payload.get("overall_availability")
        )

        return cls(
            resources=tuple(
                ResourceItem.from_dict(item)
                for item in resources_payload
            ),
            processing_capacity=(
                ProcessingCapacity.from_dict(
                    capacity_payload
                )
                if capacity_payload is not None
                else None
            ),
            overall_availability=(
                ConfidenceScore(
                    availability_value
                )
                if availability_value is not None
                else None
            ),
            deployment_pattern=ResourceDeploymentPattern(
                str(
                    payload.get(
                        "deployment_pattern",
                        ResourceDeploymentPattern.UNKNOWN.value,
                    )
                )
            ),
            characteristics=frozenset(
                ResourceCharacteristic(str(value))
                for value in payload.get(
                    "characteristics",
                    [],
                )
            ),
            metadata=metadata_payload,
        )