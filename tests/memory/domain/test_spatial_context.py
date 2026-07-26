from dataclasses import FrozenInstanceError
from decimal import Decimal

import pytest

from assistant.memory.domain.spatial_context import (
    AccessPoint,
    AccessPointType,
    AreaType,
    OperationalZone,
    ServiceArea,
    SpatialCharacteristic,
    SpatialContext,
)
from assistant.memory.shared.geography import (
    GeoPoint,
    LocationReference,
)


def make_location(
    name: str = "Lapangan Kota",
) -> LocationReference:
    return LocationReference(
        display_name=name,
        coordinates=GeoPoint(
            latitude=Decimal("-6.2088"),
            longitude=Decimal("106.8456"),
        ),
    )


def test_spatial_context_with_primary_location_only_is_valid() -> None:
    context = SpatialContext(
        primary_location=make_location(),
    )

    assert context.primary_location == make_location()
    assert context.operational_zone is None
    assert context.area_type is AreaType.UNKNOWN
    assert context.service_areas == ()
    assert context.access_points == ()
    assert context.characteristics == frozenset()


def test_spatial_context_with_operational_zone_only_is_valid() -> None:
    zone = OperationalZone(
        zone_id="ZONE-001",
        zone_name="Zona Utama",
    )

    context = SpatialContext(
        operational_zone=zone,
    )

    assert context.operational_zone == zone


def test_spatial_context_with_service_area_only_is_valid() -> None:
    area = ServiceArea(
        service_area_id="AREA-001",
        name="Area Tenant",
    )

    context = SpatialContext(
        service_areas=(area,),
    )

    assert context.service_areas == (area,)


def test_spatial_context_with_access_point_only_is_valid() -> None:
    access_point = AccessPoint(
        access_point_id="ACCESS-001",
        name="Gerbang Barat",
        access_point_type=AccessPointType.ENTRANCE,
        location=make_location("Gerbang Barat"),
    )

    context = SpatialContext(
        access_points=(access_point,),
    )

    assert context.access_points == (access_point,)


def test_empty_spatial_context_is_rejected() -> None:
    with pytest.raises(
        ValueError,
        match="at least one meaningful spatial value",
    ):
        SpatialContext()


@pytest.mark.parametrize(
    "zone_id",
    [
        "",
        " ",
        "\n",
        "\t",
    ],
)
def test_blank_operational_zone_id_is_rejected(
    zone_id: str,
) -> None:
    with pytest.raises(
        ValueError,
        match="zone_id",
    ):
        OperationalZone(
            zone_id=zone_id,
        )


@pytest.mark.parametrize(
    "zone_name",
    [
        "",
        " ",
        "\n",
        "\t",
    ],
)
def test_blank_operational_zone_name_is_rejected(
    zone_name: str,
) -> None:
    with pytest.raises(
        ValueError,
        match="zone_name",
    ):
        OperationalZone(
            zone_name=zone_name,
        )


def test_empty_operational_zone_is_rejected() -> None:
    with pytest.raises(
        ValueError,
        match="at least one",
    ):
        OperationalZone()


def test_operational_zone_id_only_is_valid() -> None:
    zone = OperationalZone(
        zone_id="ZONE-001",
    )

    assert zone.zone_id == "ZONE-001"
    assert zone.zone_name is None


def test_operational_zone_name_only_is_valid() -> None:
    zone = OperationalZone(
        zone_name="Zona Selatan",
    )

    assert zone.zone_name == "Zona Selatan"
    assert zone.zone_id is None


def test_operational_zone_text_is_trimmed() -> None:
    zone = OperationalZone(
        zone_id="  ZONE-001  ",
        zone_name="  Zona Selatan  ",
    )

    assert zone.zone_id == "ZONE-001"
    assert zone.zone_name == "Zona Selatan"


@pytest.mark.parametrize(
    "service_area_id",
    [
        "",
        " ",
        "\n",
        "\t",
    ],
)
def test_blank_service_area_id_is_rejected(
    service_area_id: str,
) -> None:
    with pytest.raises(
        ValueError,
        match="service_area_id",
    ):
        ServiceArea(
            service_area_id=service_area_id,
            name="Area A",
        )


@pytest.mark.parametrize(
    "name",
    [
        "",
        " ",
        "\n",
        "\t",
    ],
)
def test_blank_service_area_name_is_rejected(
    name: str,
) -> None:
    with pytest.raises(
        ValueError,
        match="name",
    ):
        ServiceArea(
            service_area_id="AREA-001",
            name=name,
        )


def test_service_area_is_trimmed() -> None:
    area = ServiceArea(
        service_area_id="  AREA-001  ",
        name="  Area Tenant  ",
    )

    assert area.service_area_id == "AREA-001"
    assert area.name == "Area Tenant"


def test_duplicate_service_area_id_is_rejected() -> None:
    first = ServiceArea(
        service_area_id="AREA-001",
        name="Area A",
    )
    second = ServiceArea(
        service_area_id="AREA-001",
        name="Area B",
    )

    with pytest.raises(
        ValueError,
        match="Duplicate service_area_id",
    ):
        SpatialContext(
            service_areas=(
                first,
                second,
            ),
        )


@pytest.mark.parametrize(
    "access_point_id",
    [
        "",
        " ",
        "\n",
        "\t",
    ],
)
def test_blank_access_point_id_is_rejected(
    access_point_id: str,
) -> None:
    with pytest.raises(
        ValueError,
        match="access_point_id",
    ):
        AccessPoint(
            access_point_id=access_point_id,
            name="Gerbang A",
        )


@pytest.mark.parametrize(
    "name",
    [
        "",
        " ",
        "\n",
        "\t",
    ],
)
def test_blank_access_point_name_is_rejected(
    name: str,
) -> None:
    with pytest.raises(
        ValueError,
        match="name",
    ):
        AccessPoint(
            access_point_id="ACCESS-001",
            name=name,
        )


def test_duplicate_access_point_id_is_rejected() -> None:
    first = AccessPoint(
        access_point_id="ACCESS-001",
        name="Gerbang A",
    )
    second = AccessPoint(
        access_point_id="ACCESS-001",
        name="Gerbang B",
    )

    with pytest.raises(
        ValueError,
        match="Duplicate access_point_id",
    ):
        SpatialContext(
            access_points=(
                first,
                second,
            ),
        )


def test_invalid_area_type_is_rejected() -> None:
    with pytest.raises(
        ValueError,
        match="area_type",
    ):
        SpatialContext(
            primary_location=make_location(),
            area_type="urban",  # type: ignore[arg-type]
        )


def test_invalid_spatial_characteristic_is_rejected() -> None:
    with pytest.raises(
        ValueError,
        match="characteristic",
    ):
        SpatialContext(
            primary_location=make_location(),
            characteristics={
                "narrow_road",  # type: ignore[arg-type]
            },
        )


def test_duplicate_characteristics_are_normalized() -> None:
    context = SpatialContext(
        primary_location=make_location(),
        characteristics=(
            SpatialCharacteristic.NARROW_ROAD,
            SpatialCharacteristic.NARROW_ROAD,
        ),
    )

    assert context.characteristics == frozenset(
        {
            SpatialCharacteristic.NARROW_ROAD,
        }
    )


def test_flood_prone_is_not_a_spatial_characteristic() -> None:
    assert not hasattr(
        SpatialCharacteristic,
        "FLOOD_PRONE",
    )


def test_invalid_access_point_type_is_rejected() -> None:
    with pytest.raises(
        ValueError,
        match="access_point_type",
    ):
        AccessPoint(
            access_point_id="ACCESS-001",
            name="Gerbang A",
            access_point_type="entrance",  # type: ignore[arg-type]
        )


def test_metadata_is_frozen_defensively() -> None:
    source_metadata = {
        "labels": [
            "urban",
            "event-zone",
        ],
        "details": {
            "source": "user",
        },
    }

    context = SpatialContext(
        primary_location=make_location(),
        metadata=source_metadata,
    )

    source_metadata["labels"].append("changed")
    source_metadata["details"]["source"] = "system"

    assert context.metadata["labels"] == (
        "urban",
        "event-zone",
    )
    assert context.metadata["details"]["source"] == "user"


def test_operational_zone_is_immutable() -> None:
    zone = OperationalZone(
        zone_id="ZONE-001",
    )

    with pytest.raises(FrozenInstanceError):
        zone.zone_id = "ZONE-002"  # type: ignore[misc]


def test_service_area_is_immutable() -> None:
    area = ServiceArea(
        service_area_id="AREA-001",
        name="Area A",
    )

    with pytest.raises(FrozenInstanceError):
        area.name = "Changed"  # type: ignore[misc]


def test_access_point_is_immutable() -> None:
    access_point = AccessPoint(
        access_point_id="ACCESS-001",
        name="Gerbang A",
    )

    with pytest.raises(FrozenInstanceError):
        access_point.name = "Changed"  # type: ignore[misc]


def test_spatial_context_is_immutable() -> None:
    context = SpatialContext(
        primary_location=make_location(),
    )

    with pytest.raises(FrozenInstanceError):
        context.area_type = AreaType.URBAN  # type: ignore[misc]


def test_operational_zone_serialization_round_trip() -> None:
    original = OperationalZone(
        zone_id="ZONE-001",
        zone_name="Zona Utama",
    )

    restored = OperationalZone.from_dict(
        original.to_dict()
    )

    assert restored == original


def test_service_area_serialization_round_trip() -> None:
    original = ServiceArea(
        service_area_id="AREA-001",
        name="Area Tenant",
        location=make_location("Area Tenant"),
    )

    restored = ServiceArea.from_dict(
        original.to_dict()
    )

    assert restored == original


def test_access_point_serialization_round_trip() -> None:
    original = AccessPoint(
        access_point_id="ACCESS-001",
        name="Gerbang Barat",
        access_point_type=AccessPointType.ENTRANCE,
        location=make_location("Gerbang Barat"),
    )

    restored = AccessPoint.from_dict(
        original.to_dict()
    )

    assert restored == original


def test_spatial_context_serialization_round_trip() -> None:
    original = SpatialContext(
        primary_location=make_location(),
        operational_zone=OperationalZone(
            zone_id="ZONE-001",
            zone_name="Zona Utama",
        ),
        area_type=AreaType.URBAN,
        service_areas=(
            ServiceArea(
                service_area_id="AREA-001",
                name="Area Tenant",
                location=make_location("Area Tenant"),
            ),
        ),
        access_points=(
            AccessPoint(
                access_point_id="ACCESS-001",
                name="Gerbang Barat",
                access_point_type=AccessPointType.ENTRANCE,
                location=make_location("Gerbang Barat"),
            ),
        ),
        characteristics={
            SpatialCharacteristic.NARROW_ROAD,
            SpatialCharacteristic.HIGH_PEDESTRIAN_ACTIVITY,
        },
        metadata={
            "source": "user",
            "version": 1,
        },
    )

    restored = SpatialContext.from_dict(
        original.to_dict()
    )

    assert restored == original