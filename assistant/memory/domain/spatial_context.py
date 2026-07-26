from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Iterable, Mapping

from assistant.memory.shared.geography import (
    GeoPoint,
    LocationReference,
)
from assistant.memory.shared.metadata import (
    SerializableMetadataValue,
    freeze_metadata,
)
from assistant.memory.shared.serialization import (
    deserialize_primitive,
    serialize_primitive,
)


class AreaType(str, Enum):
    URBAN = "urban"
    SUBURBAN = "suburban"
    RURAL = "rural"
    INDUSTRIAL = "industrial"
    COMMERCIAL = "commercial"
    RESIDENTIAL = "residential"
    EVENT_VENUE = "event_venue"
    MIXED_USE = "mixed_use"
    UNKNOWN = "unknown"


class AccessPointType(str, Enum):
    ENTRANCE = "entrance"
    EXIT = "exit"
    LOADING_POINT = "loading_point"
    UNLOADING_POINT = "unloading_point"
    SERVICE_GATE = "service_gate"
    CHECKPOINT = "checkpoint"
    OTHER = "other"
    UNKNOWN = "unknown"


class SpatialCharacteristic(str, Enum):
    NARROW_ROAD = "narrow_road"
    LIMITED_TURNING_SPACE = "limited_turning_space"
    HIGH_PEDESTRIAN_ACTIVITY = "high_pedestrian_activity"
    HIGH_TRAFFIC_ACTIVITY = "high_traffic_activity"
    RESTRICTED_ACCESS = "restricted_access"
    STEEP_TERRAIN = "steep_terrain"
    UNEVEN_SURFACE = "uneven_surface"
    MULTI_ZONE = "multi_zone"
    TEMPORARY_ACCESS = "temporary_access"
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


def _serialize_location(
    location: LocationReference | None,
) -> dict[str, Any] | None:
    if location is None:
        return None

    return {
        "display_name": location.display_name,
        "external_id": location.external_id,
        "coordinates": (
            {
                "latitude": serialize_primitive(
                    location.coordinates.latitude
                ),
                "longitude": serialize_primitive(
                    location.coordinates.longitude
                ),
            }
            if location.coordinates is not None
            else None
        ),
    }


def _deserialize_location(
    payload: Mapping[str, Any] | None,
) -> LocationReference | None:
    if payload is None:
        return None

    coordinates_payload = payload.get("coordinates")

    coordinates = None

    if coordinates_payload is not None:
        if not isinstance(
            coordinates_payload,
            Mapping,
        ):
            raise ValueError(
                "coordinates payload must be a mapping."
            )

        coordinates = GeoPoint(
            latitude=deserialize_primitive(
                coordinates_payload["latitude"]
            ),
            longitude=deserialize_primitive(
                coordinates_payload["longitude"]
            ),
        )

    return LocationReference(
        display_name=payload.get("display_name"),
        external_id=payload.get("external_id"),
        coordinates=coordinates,
    )


@dataclass(frozen=True, slots=True)
class OperationalZone:
    zone_id: str | None = None
    zone_name: str | None = None

    def __post_init__(self) -> None:
        zone_id = _optional_text(
            self.zone_id,
            "zone_id",
        )
        zone_name = _optional_text(
            self.zone_name,
            "zone_name",
        )

        if zone_id is None and zone_name is None:
            raise ValueError(
                "OperationalZone requires at least one "
                "of zone_id or zone_name."
            )

        object.__setattr__(
            self,
            "zone_id",
            zone_id,
        )
        object.__setattr__(
            self,
            "zone_name",
            zone_name,
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "zone_id": self.zone_id,
            "zone_name": self.zone_name,
        }

    @classmethod
    def from_dict(
        cls,
        payload: Mapping[str, Any],
    ) -> OperationalZone:
        return cls(
            zone_id=payload.get("zone_id"),
            zone_name=payload.get("zone_name"),
        )


@dataclass(frozen=True, slots=True)
class ServiceArea:
    service_area_id: str
    name: str
    location: LocationReference | None = None

    def __post_init__(self) -> None:
        service_area_id = _required_text(
            self.service_area_id,
            "service_area_id",
        )
        name = _required_text(
            self.name,
            "name",
        )

        if (
            self.location is not None
            and not isinstance(
                self.location,
                LocationReference,
            )
        ):
            raise ValueError(
                "location must be a LocationReference."
            )

        object.__setattr__(
            self,
            "service_area_id",
            service_area_id,
        )
        object.__setattr__(
            self,
            "name",
            name,
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "service_area_id": self.service_area_id,
            "name": self.name,
            "location": _serialize_location(
                self.location
            ),
        }

    @classmethod
    def from_dict(
        cls,
        payload: Mapping[str, Any],
    ) -> ServiceArea:
        location_payload = payload.get("location")

        if (
            location_payload is not None
            and not isinstance(
                location_payload,
                Mapping,
            )
        ):
            raise ValueError(
                "location payload must be a mapping."
            )

        return cls(
            service_area_id=str(
                payload["service_area_id"]
            ),
            name=str(payload["name"]),
            location=_deserialize_location(
                location_payload
            ),
        )


@dataclass(frozen=True, slots=True)
class AccessPoint:
    access_point_id: str
    name: str
    access_point_type: AccessPointType = (
        AccessPointType.UNKNOWN
    )
    location: LocationReference | None = None

    def __post_init__(self) -> None:
        access_point_id = _required_text(
            self.access_point_id,
            "access_point_id",
        )
        name = _required_text(
            self.name,
            "name",
        )

        if not isinstance(
            self.access_point_type,
            AccessPointType,
        ):
            raise ValueError(
                "access_point_type must be a valid "
                "AccessPointType."
            )

        if (
            self.location is not None
            and not isinstance(
                self.location,
                LocationReference,
            )
        ):
            raise ValueError(
                "location must be a LocationReference."
            )

        object.__setattr__(
            self,
            "access_point_id",
            access_point_id,
        )
        object.__setattr__(
            self,
            "name",
            name,
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "access_point_id": self.access_point_id,
            "name": self.name,
            "access_point_type": (
                self.access_point_type.value
            ),
            "location": _serialize_location(
                self.location
            ),
        }

    @classmethod
    def from_dict(
        cls,
        payload: Mapping[str, Any],
    ) -> AccessPoint:
        location_payload = payload.get("location")

        if (
            location_payload is not None
            and not isinstance(
                location_payload,
                Mapping,
            )
        ):
            raise ValueError(
                "location payload must be a mapping."
            )

        return cls(
            access_point_id=str(
                payload["access_point_id"]
            ),
            name=str(payload["name"]),
            access_point_type=AccessPointType(
                str(
                    payload.get(
                        "access_point_type",
                        AccessPointType.UNKNOWN.value,
                    )
                )
            ),
            location=_deserialize_location(
                location_payload
            ),
        )


@dataclass(frozen=True, slots=True)
class SpatialContext:
    primary_location: LocationReference | None = None
    operational_zone: OperationalZone | None = None
    area_type: AreaType = AreaType.UNKNOWN
    service_areas: tuple[ServiceArea, ...] = ()
    access_points: tuple[AccessPoint, ...] = ()
    characteristics: frozenset[
        SpatialCharacteristic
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
            self.primary_location is not None
            and not isinstance(
                self.primary_location,
                LocationReference,
            )
        ):
            raise ValueError(
                "primary_location must be a "
                "LocationReference."
            )

        if (
            self.operational_zone is not None
            and not isinstance(
                self.operational_zone,
                OperationalZone,
            )
        ):
            raise ValueError(
                "operational_zone must be an "
                "OperationalZone."
            )

        if not isinstance(
            self.area_type,
            AreaType,
        ):
            raise ValueError(
                "area_type must be a valid AreaType."
            )

        service_areas = tuple(
            self.service_areas
        )
        access_points = tuple(
            self.access_points
        )
        characteristics = self._freeze_characteristics(
            self.characteristics
        )

        self._validate_service_areas(
            service_areas
        )
        self._validate_access_points(
            access_points
        )

        if (
            self.primary_location is None
            and self.operational_zone is None
            and not service_areas
            and not access_points
            and not characteristics
            and self.area_type is AreaType.UNKNOWN
        ):
            raise ValueError(
                "SpatialContext requires at least one "
                "meaningful spatial value."
            )

        metadata = freeze_metadata(
            self.metadata
        )

        object.__setattr__(
            self,
            "service_areas",
            service_areas,
        )
        object.__setattr__(
            self,
            "access_points",
            access_points,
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
    def _validate_service_areas(
        service_areas: tuple[ServiceArea, ...],
    ) -> None:
        seen_ids: set[str] = set()

        for service_area in service_areas:
            if not isinstance(
                service_area,
                ServiceArea,
            ):
                raise ValueError(
                    "Each service area must be a "
                    "ServiceArea."
                )

            if service_area.service_area_id in seen_ids:
                raise ValueError(
                    "Duplicate service_area_id: "
                    f"{service_area.service_area_id}."
                )

            seen_ids.add(
                service_area.service_area_id
            )

    @staticmethod
    def _validate_access_points(
        access_points: tuple[AccessPoint, ...],
    ) -> None:
        seen_ids: set[str] = set()

        for access_point in access_points:
            if not isinstance(
                access_point,
                AccessPoint,
            ):
                raise ValueError(
                    "Each access point must be an "
                    "AccessPoint."
                )

            if access_point.access_point_id in seen_ids:
                raise ValueError(
                    "Duplicate access_point_id: "
                    f"{access_point.access_point_id}."
                )

            seen_ids.add(
                access_point.access_point_id
            )

    @staticmethod
    def _freeze_characteristics(
        characteristics: Iterable[
            SpatialCharacteristic
        ],
    ) -> frozenset[SpatialCharacteristic]:
        normalized = frozenset(
            characteristics
        )

        for characteristic in normalized:
            if not isinstance(
                characteristic,
                SpatialCharacteristic,
            ):
                raise ValueError(
                    "Each spatial characteristic must be "
                    "a valid SpatialCharacteristic."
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
                "SpatialContext metadata must serialize "
                "to a mapping."
            )

        return {
            "primary_location": _serialize_location(
                self.primary_location
            ),
            "operational_zone": (
                self.operational_zone.to_dict()
                if self.operational_zone is not None
                else None
            ),
            "area_type": self.area_type.value,
            "service_areas": [
                area.to_dict()
                for area in self.service_areas
            ],
            "access_points": [
                access_point.to_dict()
                for access_point in self.access_points
            ],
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
    ) -> SpatialContext:
        primary_location_payload = payload.get(
            "primary_location"
        )
        operational_zone_payload = payload.get(
            "operational_zone"
        )

        if (
            primary_location_payload is not None
            and not isinstance(
                primary_location_payload,
                Mapping,
            )
        ):
            raise ValueError(
                "primary_location payload must be "
                "a mapping."
            )

        if (
            operational_zone_payload is not None
            and not isinstance(
                operational_zone_payload,
                Mapping,
            )
        ):
            raise ValueError(
                "operational_zone payload must be "
                "a mapping."
            )

        service_areas_payload = payload.get(
            "service_areas",
            [],
        )
        access_points_payload = payload.get(
            "access_points",
            [],
        )
        characteristics_payload = payload.get(
            "characteristics",
            [],
        )

        if not isinstance(
            service_areas_payload,
            (list, tuple),
        ):
            raise ValueError(
                "service_areas payload must be "
                "a collection."
            )

        if not isinstance(
            access_points_payload,
            (list, tuple),
        ):
            raise ValueError(
                "access_points payload must be "
                "a collection."
            )

        if not isinstance(
            characteristics_payload,
            (list, tuple, set, frozenset),
        ):
            raise ValueError(
                "characteristics payload must be "
                "a collection."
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
            primary_location=_deserialize_location(
                primary_location_payload
            ),
            operational_zone=(
                OperationalZone.from_dict(
                    operational_zone_payload
                )
                if operational_zone_payload
                is not None
                else None
            ),
            area_type=AreaType(
                str(
                    payload.get(
                        "area_type",
                        AreaType.UNKNOWN.value,
                    )
                )
            ),
            service_areas=tuple(
                ServiceArea.from_dict(area)
                for area in service_areas_payload
            ),
            access_points=tuple(
                AccessPoint.from_dict(access_point)
                for access_point in access_points_payload
            ),
            characteristics=frozenset(
                SpatialCharacteristic(str(value))
                for value in characteristics_payload
            ),
            metadata=metadata_payload,
        )