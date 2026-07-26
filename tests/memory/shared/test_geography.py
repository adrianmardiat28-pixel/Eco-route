from dataclasses import FrozenInstanceError
from decimal import Decimal

import pytest

from assistant.memory.shared.geography import (
    GeoPoint,
    LocationReference,
)


def test_geo_point_with_valid_coordinates_is_valid() -> None:
    point = GeoPoint(
        latitude=Decimal("-6.2088"),
        longitude=Decimal("106.8456"),
    )

    assert point.latitude == Decimal("-6.2088")
    assert point.longitude == Decimal("106.8456")


@pytest.mark.parametrize(
    "latitude",
    [
        Decimal("-90.01"),
        Decimal("90.01"),
    ],
)
def test_geo_point_invalid_latitude_is_rejected(
    latitude: Decimal,
) -> None:
    with pytest.raises(
        ValueError,
        match="latitude",
    ):
        GeoPoint(
            latitude=latitude,
            longitude=Decimal("106"),
        )


@pytest.mark.parametrize(
    "longitude",
    [
        Decimal("-180.01"),
        Decimal("180.01"),
    ],
)
def test_geo_point_invalid_longitude_is_rejected(
    longitude: Decimal,
) -> None:
    with pytest.raises(
        ValueError,
        match="longitude",
    ):
        GeoPoint(
            latitude=Decimal("-6"),
            longitude=longitude,
        )


def test_location_reference_with_name_only_is_valid() -> None:
    location = LocationReference(
        display_name="Zona A",
    )

    assert location.display_name == "Zona A"
    assert location.coordinates is None


def test_location_reference_with_coordinates_only_is_valid() -> None:
    point = GeoPoint(
        latitude=Decimal("-6.2"),
        longitude=Decimal("106.8"),
    )

    location = LocationReference(
        coordinates=point,
    )

    assert location.coordinates == point


def test_empty_location_reference_is_rejected() -> None:
    with pytest.raises(
        ValueError,
        match="at least one",
    ):
        LocationReference()


@pytest.mark.parametrize(
    "display_name",
    ["", " ", "\n", "\t"],
)
def test_blank_location_name_is_rejected(
    display_name: str,
) -> None:
    with pytest.raises(
        ValueError,
        match="display_name",
    ):
        LocationReference(
            display_name=display_name,
        )


def test_geo_point_is_immutable() -> None:
    point = GeoPoint(
        latitude=Decimal("-6"),
        longitude=Decimal("106"),
    )

    with pytest.raises(FrozenInstanceError):
        point.latitude = Decimal("-7")  # type: ignore[misc]