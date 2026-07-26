from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

from assistant.memory.shared.numeric import to_decimal


def _normalize_optional_text(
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


@dataclass(frozen=True, slots=True)
class GeoPoint:
    """
    Titik geografis immutable berbasis latitude dan longitude.
    """

    latitude: Decimal
    longitude: Decimal

    def __post_init__(self) -> None:
        latitude = to_decimal(self.latitude)
        longitude = to_decimal(self.longitude)

        if latitude < Decimal("-90") or latitude > Decimal("90"):
            raise ValueError(
                "GeoPoint latitude must be between -90 and 90."
            )

        if (
            longitude < Decimal("-180")
            or longitude > Decimal("180")
        ):
            raise ValueError(
                "GeoPoint longitude must be between -180 and 180."
            )

        object.__setattr__(
            self,
            "latitude",
            latitude,
        )
        object.__setattr__(
            self,
            "longitude",
            longitude,
        )


@dataclass(frozen=True, slots=True)
class LocationReference:
    """
    Referensi lokasi immutable yang dapat dikenali melalui
    nama, external ID, atau koordinat.
    """

    display_name: str | None = None
    coordinates: GeoPoint | None = None
    external_id: str | None = None

    def __post_init__(self) -> None:
        display_name = _normalize_optional_text(
            self.display_name,
            "display_name",
        )
        external_id = _normalize_optional_text(
            self.external_id,
            "external_id",
        )

        if (
            display_name is None
            and external_id is None
            and self.coordinates is None
        ):
            raise ValueError(
                "LocationReference requires at least one of "
                "display_name, external_id, or coordinates."
            )

        object.__setattr__(
            self,
            "display_name",
            display_name,
        )
        object.__setattr__(
            self,
            "external_id",
            external_id,
        )