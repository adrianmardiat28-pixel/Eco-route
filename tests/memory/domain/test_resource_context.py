from dataclasses import FrozenInstanceError
from decimal import Decimal

import pytest

from assistant.memory.domain.resource_context import (
    ProcessingCapacity,
    ResourceCategory,
    ResourceCharacteristic,
    ResourceContext,
    ResourceDeploymentPattern,
    ResourceItem,
    ResourceQuantity,
    ResourceStatus,
)
from assistant.memory.shared.numeric import ConfidenceScore
from assistant.memory.shared.units import (
    CountUnit,
    DurationUnit,
    MassUnit,
    VolumeUnit,
)


def test_resource_context_with_single_resource_is_valid() -> None:
    resource = ResourceItem(
        resource_id="RESOURCE-001",
        category=ResourceCategory.VEHICLE,
    )

    context = ResourceContext(
        resources=(resource,),
    )

    assert context.resources == (resource,)
    assert context.processing_capacity is None
    assert context.overall_availability is None
    assert (
        context.deployment_pattern
        is ResourceDeploymentPattern.UNKNOWN
    )
    assert context.characteristics == frozenset()


def test_resource_context_with_processing_capacity_only_is_valid() -> None:
    capacity = ProcessingCapacity(
        expected=Decimal("500"),
        unit=MassUnit.KILOGRAM,
        per=DurationUnit.HOUR,
    )

    context = ResourceContext(
        processing_capacity=capacity,
    )

    assert context.processing_capacity == capacity


def test_resource_context_with_availability_only_is_valid() -> None:
    availability = ConfidenceScore(
        Decimal("0.75")
    )

    context = ResourceContext(
        overall_availability=availability,
    )

    assert context.overall_availability == availability


def test_empty_resource_context_is_rejected() -> None:
    with pytest.raises(
        ValueError,
        match="at least one meaningful resource value",
    ):
        ResourceContext()


def test_resource_quantity_is_valid() -> None:
    quantity = ResourceQuantity(
        minimum=Decimal("5"),
        expected=Decimal("7"),
        maximum=Decimal("10"),
        unit=CountUnit.VEHICLE,
    )

    assert quantity.minimum == Decimal("5")
    assert quantity.expected == Decimal("7")
    assert quantity.maximum == Decimal("10")
    assert quantity.unit is CountUnit.VEHICLE


def test_resource_quantity_expected_only_is_valid() -> None:
    quantity = ResourceQuantity(
        expected=Decimal("12"),
        unit=CountUnit.WORKER,
    )

    assert quantity.minimum is None
    assert quantity.expected == Decimal("12")
    assert quantity.maximum is None


def test_empty_resource_quantity_is_rejected() -> None:
    with pytest.raises(
        ValueError,
        match="at least one",
    ):
        ResourceQuantity(
            unit=CountUnit.ITEM,
        )


@pytest.mark.parametrize(
    "value",
    [
        Decimal("-1"),
        Decimal("-0.1"),
    ],
)
def test_negative_resource_quantity_is_rejected(
    value: Decimal,
) -> None:
    with pytest.raises(
        ValueError,
        match="non-negative",
    ):
        ResourceQuantity(
            expected=value,
            unit=CountUnit.ITEM,
        )


def test_invalid_resource_quantity_order_is_rejected() -> None:
    with pytest.raises(
        ValueError,
        match="ordered",
    ):
        ResourceQuantity(
            minimum=Decimal("10"),
            expected=Decimal("5"),
            unit=CountUnit.ITEM,
        )


@pytest.mark.parametrize(
    "value",
    [
        Decimal("NaN"),
        Decimal("Infinity"),
        Decimal("-Infinity"),
    ],
)
def test_non_finite_resource_quantity_is_rejected(
    value: Decimal,
) -> None:
    with pytest.raises(
        ValueError,
        match="finite",
    ):
        ResourceQuantity(
            expected=value,
            unit=CountUnit.ITEM,
        )


def test_invalid_resource_quantity_unit_is_rejected() -> None:
    with pytest.raises(
        ValueError,
        match="unit",
    ):
        ResourceQuantity(
            expected=Decimal("5"),
            unit=MassUnit.KILOGRAM,  # type: ignore[arg-type]
        )


def test_mass_processing_capacity_is_valid() -> None:
    capacity = ProcessingCapacity(
        minimum=Decimal("400"),
        expected=Decimal("500"),
        maximum=Decimal("600"),
        unit=MassUnit.KILOGRAM,
        per=DurationUnit.HOUR,
    )

    assert capacity.expected == Decimal("500")
    assert capacity.unit is MassUnit.KILOGRAM
    assert capacity.per is DurationUnit.HOUR


def test_volume_processing_capacity_is_valid() -> None:
    capacity = ProcessingCapacity(
        expected=Decimal("12"),
        unit=VolumeUnit.CUBIC_METER,
        per=DurationUnit.HOUR,
    )

    assert capacity.unit is VolumeUnit.CUBIC_METER


def test_empty_processing_capacity_is_rejected() -> None:
    with pytest.raises(
        ValueError,
        match="at least one",
    ):
        ProcessingCapacity(
            unit=MassUnit.KILOGRAM,
            per=DurationUnit.HOUR,
        )


def test_negative_processing_capacity_is_rejected() -> None:
    with pytest.raises(
        ValueError,
        match="non-negative",
    ):
        ProcessingCapacity(
            expected=Decimal("-1"),
            unit=MassUnit.KILOGRAM,
            per=DurationUnit.HOUR,
        )


def test_invalid_processing_capacity_order_is_rejected() -> None:
    with pytest.raises(
        ValueError,
        match="ordered",
    ):
        ProcessingCapacity(
            minimum=Decimal("600"),
            maximum=Decimal("500"),
            unit=MassUnit.KILOGRAM,
            per=DurationUnit.HOUR,
        )


def test_invalid_processing_capacity_unit_is_rejected() -> None:
    with pytest.raises(
        ValueError,
        match="unit",
    ):
        ProcessingCapacity(
            expected=Decimal("500"),
            unit=CountUnit.ITEM,  # type: ignore[arg-type]
            per=DurationUnit.HOUR,
        )


def test_invalid_processing_capacity_duration_is_rejected() -> None:
    with pytest.raises(
        ValueError,
        match="per",
    ):
        ProcessingCapacity(
            expected=Decimal("500"),
            unit=MassUnit.KILOGRAM,
            per=CountUnit.ITEM,  # type: ignore[arg-type]
        )


@pytest.mark.parametrize(
    "resource_id",
    [
        "",
        " ",
        "\n",
        "\t",
    ],
)
def test_blank_resource_id_is_rejected(
    resource_id: str,
) -> None:
    with pytest.raises(
        ValueError,
        match="resource_id",
    ):
        ResourceItem(
            resource_id=resource_id,
            category=ResourceCategory.VEHICLE,
        )


def test_resource_item_text_is_trimmed() -> None:
    resource = ResourceItem(
        resource_id="  RESOURCE-001  ",
        category=ResourceCategory.VEHICLE,
        name="  Truk Kompaktor  ",
    )

    assert resource.resource_id == "RESOURCE-001"
    assert resource.name == "Truk Kompaktor"


def test_blank_optional_resource_name_is_rejected() -> None:
    with pytest.raises(
        ValueError,
        match="name",
    ):
        ResourceItem(
            resource_id="RESOURCE-001",
            category=ResourceCategory.VEHICLE,
            name=" ",
        )


def test_invalid_resource_category_is_rejected() -> None:
    with pytest.raises(
        ValueError,
        match="category",
    ):
        ResourceItem(
            resource_id="RESOURCE-001",
            category="vehicle",  # type: ignore[arg-type]
        )


def test_invalid_resource_status_is_rejected() -> None:
    with pytest.raises(
        ValueError,
        match="status",
    ):
        ResourceItem(
            resource_id="RESOURCE-001",
            category=ResourceCategory.VEHICLE,
            status="available",  # type: ignore[arg-type]
        )


def test_invalid_resource_quantity_type_is_rejected() -> None:
    with pytest.raises(
        ValueError,
        match="quantity",
    ):
        ResourceItem(
            resource_id="RESOURCE-001",
            category=ResourceCategory.VEHICLE,
            quantity=5,  # type: ignore[arg-type]
        )


def test_invalid_resource_capacity_type_is_rejected() -> None:
    with pytest.raises(
        ValueError,
        match="capacity",
    ):
        ResourceItem(
            resource_id="RESOURCE-001",
            category=ResourceCategory.VEHICLE,
            capacity="500 kg",  # type: ignore[arg-type]
        )


def test_invalid_resource_availability_type_is_rejected() -> None:
    with pytest.raises(
        ValueError,
        match="availability",
    ):
        ResourceItem(
            resource_id="RESOURCE-001",
            category=ResourceCategory.VEHICLE,
            availability=Decimal("0.8"),  # type: ignore[arg-type]
        )


def test_complete_resource_item_is_valid() -> None:
    resource = ResourceItem(
        resource_id="RESOURCE-001",
        category=ResourceCategory.VEHICLE,
        name="Truk Kompaktor",
        status=ResourceStatus.AVAILABLE,
        quantity=ResourceQuantity(
            expected=Decimal("3"),
            unit=CountUnit.VEHICLE,
        ),
        capacity=ProcessingCapacity(
            expected=Decimal("5000"),
            unit=MassUnit.KILOGRAM,
            per=DurationUnit.HOUR,
        ),
        availability=ConfidenceScore(
            Decimal("0.9")
        ),
    )

    assert resource.status is ResourceStatus.AVAILABLE
    assert resource.quantity is not None
    assert resource.capacity is not None
    assert resource.availability is not None


def test_duplicate_resource_id_is_rejected() -> None:
    first = ResourceItem(
        resource_id="RESOURCE-001",
        category=ResourceCategory.VEHICLE,
    )
    second = ResourceItem(
        resource_id="RESOURCE-001",
        category=ResourceCategory.WORKER,
    )

    with pytest.raises(
        ValueError,
        match="Duplicate resource_id",
    ):
        ResourceContext(
            resources=(
                first,
                second,
            ),
        )


def test_resources_are_sorted_by_id() -> None:
    second = ResourceItem(
        resource_id="RESOURCE-002",
        category=ResourceCategory.WORKER,
    )
    first = ResourceItem(
        resource_id="RESOURCE-001",
        category=ResourceCategory.VEHICLE,
    )

    context = ResourceContext(
        resources=(
            second,
            first,
        ),
    )

    assert context.resources == (
        first,
        second,
    )


def test_invalid_context_availability_type_is_rejected() -> None:
    with pytest.raises(
        ValueError,
        match="overall_availability",
    ):
        ResourceContext(
            overall_availability=Decimal("0.8"),  # type: ignore[arg-type]
        )


def test_invalid_deployment_pattern_is_rejected() -> None:
    with pytest.raises(
        ValueError,
        match="deployment_pattern",
    ):
        ResourceContext(
            resources=(
                ResourceItem(
                    resource_id="RESOURCE-001",
                    category=ResourceCategory.VEHICLE,
                ),
            ),
            deployment_pattern="fixed",  # type: ignore[arg-type]
        )


def test_invalid_resource_characteristic_is_rejected() -> None:
    with pytest.raises(
        ValueError,
        match="characteristic",
    ):
        ResourceContext(
            characteristics={
                "limited_capacity",  # type: ignore[arg-type]
            },
        )


def test_duplicate_resource_characteristics_are_normalized() -> None:
    context = ResourceContext(
        characteristics=(
            ResourceCharacteristic.LIMITED_CAPACITY,
            ResourceCharacteristic.LIMITED_CAPACITY,
        ),
    )

    assert context.characteristics == frozenset(
        {
            ResourceCharacteristic.LIMITED_CAPACITY,
        }
    )


def test_metadata_is_frozen_defensively() -> None:
    source_metadata = {
        "labels": [
            "fleet",
            "temporary",
        ],
        "details": {
            "source": "user",
        },
    }

    context = ResourceContext(
        resources=(
            ResourceItem(
                resource_id="RESOURCE-001",
                category=ResourceCategory.VEHICLE,
            ),
        ),
        metadata=source_metadata,
    )

    source_metadata["labels"].append("changed")
    source_metadata["details"]["source"] = "system"

    assert context.metadata["labels"] == (
        "fleet",
        "temporary",
    )
    assert context.metadata["details"]["source"] == "user"


def test_resource_quantity_is_immutable() -> None:
    quantity = ResourceQuantity(
        expected=Decimal("5"),
        unit=CountUnit.ITEM,
    )

    with pytest.raises(FrozenInstanceError):
        quantity.expected = Decimal("6")  # type: ignore[misc]


def test_processing_capacity_is_immutable() -> None:
    capacity = ProcessingCapacity(
        expected=Decimal("500"),
        unit=MassUnit.KILOGRAM,
        per=DurationUnit.HOUR,
    )

    with pytest.raises(FrozenInstanceError):
        capacity.expected = Decimal("600")  # type: ignore[misc]


def test_resource_item_is_immutable() -> None:
    resource = ResourceItem(
        resource_id="RESOURCE-001",
        category=ResourceCategory.VEHICLE,
    )

    with pytest.raises(FrozenInstanceError):
        resource.status = ResourceStatus.UNAVAILABLE  # type: ignore[misc]


def test_resource_context_is_immutable() -> None:
    context = ResourceContext(
        resources=(
            ResourceItem(
                resource_id="RESOURCE-001",
                category=ResourceCategory.VEHICLE,
            ),
        ),
    )

    with pytest.raises(FrozenInstanceError):
        context.resources = ()  # type: ignore[misc]


def test_resource_quantity_serialization_round_trip() -> None:
    original = ResourceQuantity(
        minimum=Decimal("2"),
        expected=Decimal("3"),
        maximum=Decimal("5"),
        unit=CountUnit.VEHICLE,
    )

    restored = ResourceQuantity.from_dict(
        original.to_dict()
    )

    assert restored == original


def test_processing_capacity_serialization_round_trip() -> None:
    original = ProcessingCapacity(
        minimum=Decimal("400"),
        expected=Decimal("500"),
        maximum=Decimal("600"),
        unit=MassUnit.KILOGRAM,
        per=DurationUnit.HOUR,
    )

    restored = ProcessingCapacity.from_dict(
        original.to_dict()
    )

    assert restored == original


def test_resource_item_serialization_round_trip() -> None:
    original = ResourceItem(
        resource_id="RESOURCE-001",
        category=ResourceCategory.VEHICLE,
        name="Truk Kompaktor",
        status=ResourceStatus.AVAILABLE,
        quantity=ResourceQuantity(
            expected=Decimal("3"),
            unit=CountUnit.VEHICLE,
        ),
        capacity=ProcessingCapacity(
            expected=Decimal("5000"),
            unit=MassUnit.KILOGRAM,
            per=DurationUnit.HOUR,
        ),
        availability=ConfidenceScore(
            Decimal("0.9")
        ),
    )

    restored = ResourceItem.from_dict(
        original.to_dict()
    )

    assert restored == original


def test_resource_context_serialization_round_trip() -> None:
    original = ResourceContext(
        resources=(
            ResourceItem(
                resource_id="RESOURCE-001",
                category=ResourceCategory.VEHICLE,
                name="Truk Kompaktor",
                quantity=ResourceQuantity(
                    expected=Decimal("3"),
                    unit=CountUnit.VEHICLE,
                ),
                availability=ConfidenceScore(
                    Decimal("0.9")
                ),
            ),
            ResourceItem(
                resource_id="RESOURCE-002",
                category=ResourceCategory.WORKER,
                name="Petugas Lapangan",
                quantity=ResourceQuantity(
                    expected=Decimal("12"),
                    unit=CountUnit.WORKER,
                ),
            ),
        ),
        processing_capacity=ProcessingCapacity(
            expected=Decimal("10000"),
            unit=MassUnit.KILOGRAM,
            per=DurationUnit.HOUR,
        ),
        overall_availability=ConfidenceScore(
            Decimal("0.85")
        ),
        deployment_pattern=(
            ResourceDeploymentPattern.DISTRIBUTED
        ),
        characteristics={
            ResourceCharacteristic.LIMITED_CAPACITY,
            ResourceCharacteristic.SHARED_RESOURCE,
        },
        metadata={
            "source": "user",
            "version": 1,
        },
    )

    restored = ResourceContext.from_dict(
        original.to_dict()
    )

    assert restored == original