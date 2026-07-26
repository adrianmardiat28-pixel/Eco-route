from dataclasses import FrozenInstanceError
from decimal import Decimal

import pytest

from assistant.memory.domain.objective_set import (
    ObjectiveCategory,
    ObjectiveDirection,
    ObjectiveItem,
    ObjectivePriority,
    ObjectiveSet,
    ObjectiveStatus,
)
from assistant.memory.shared.numeric import ConfidenceScore


def make_objective(
    objective_id: str = "OBJECTIVE-001",
) -> ObjectiveItem:
    return ObjectiveItem(
        objective_id=objective_id,
        category=ObjectiveCategory.EFFICIENCY,
        description="Meminimalkan jarak tempuh armada.",
    )


def test_minimal_objective_item_is_valid() -> None:
    objective = make_objective()

    assert objective.objective_id == "OBJECTIVE-001"
    assert objective.category is ObjectiveCategory.EFFICIENCY
    assert objective.direction is ObjectiveDirection.MINIMIZE
    assert objective.priority is ObjectivePriority.MEDIUM
    assert objective.status is ObjectiveStatus.ACTIVE
    assert objective.weight is None
    assert objective.source_turn_id is None
    assert objective.metadata == {}


def test_complete_objective_item_is_valid() -> None:
    objective = ObjectiveItem(
        objective_id="OBJECTIVE-001",
        category=ObjectiveCategory.RECYCLING,
        description="Memaksimalkan tingkat pemilahan.",
        direction=ObjectiveDirection.MAXIMIZE,
        priority=ObjectivePriority.HIGH,
        status=ObjectiveStatus.ACHIEVED,
        weight=ConfidenceScore(
            Decimal("0.8")
        ),
        source_turn_id="TURN-005",
        metadata={
            "source": "user",
        },
    )

    assert objective.category is ObjectiveCategory.RECYCLING
    assert objective.direction is ObjectiveDirection.MAXIMIZE
    assert objective.priority is ObjectivePriority.HIGH
    assert objective.status is ObjectiveStatus.ACHIEVED
    assert objective.weight == ConfidenceScore(
        Decimal("0.8")
    )
    assert objective.source_turn_id == "TURN-005"


def test_objective_set_with_single_objective_is_valid() -> None:
    objective = make_objective()

    objective_set = ObjectiveSet(
        objectives=(objective,),
    )

    assert objective_set.objectives == (objective,)
    assert objective_set.has_active_objectives is True
    assert objective_set.has_unmet_objectives is False


def test_empty_objective_set_is_rejected() -> None:
    with pytest.raises(
        ValueError,
        match="at least one objective",
    ):
        ObjectiveSet()


@pytest.mark.parametrize(
    "objective_id",
    [
        "",
        " ",
        "\n",
        "\t",
    ],
)
def test_blank_objective_id_is_rejected(
    objective_id: str,
) -> None:
    with pytest.raises(
        ValueError,
        match="objective_id",
    ):
        ObjectiveItem(
            objective_id=objective_id,
            category=ObjectiveCategory.EFFICIENCY,
            description="Meminimalkan jarak tempuh.",
        )


@pytest.mark.parametrize(
    "description",
    [
        "",
        " ",
        "\n",
        "\t",
    ],
)
def test_blank_objective_description_is_rejected(
    description: str,
) -> None:
    with pytest.raises(
        ValueError,
        match="description",
    ):
        ObjectiveItem(
            objective_id="OBJECTIVE-001",
            category=ObjectiveCategory.EFFICIENCY,
            description=description,
        )


@pytest.mark.parametrize(
    "source_turn_id",
    [
        "",
        " ",
        "\n",
        "\t",
    ],
)
def test_blank_source_turn_id_is_rejected(
    source_turn_id: str,
) -> None:
    with pytest.raises(
        ValueError,
        match="source_turn_id",
    ):
        ObjectiveItem(
            objective_id="OBJECTIVE-001",
            category=ObjectiveCategory.EFFICIENCY,
            description="Meminimalkan jarak tempuh.",
            source_turn_id=source_turn_id,
        )


def test_objective_text_fields_are_trimmed() -> None:
    objective = ObjectiveItem(
        objective_id="  OBJECTIVE-001  ",
        category=ObjectiveCategory.EFFICIENCY,
        description="  Meminimalkan jarak tempuh.  ",
        source_turn_id="  TURN-005  ",
    )

    assert objective.objective_id == "OBJECTIVE-001"
    assert objective.description == "Meminimalkan jarak tempuh."
    assert objective.source_turn_id == "TURN-005"


def test_invalid_objective_category_is_rejected() -> None:
    with pytest.raises(
        ValueError,
        match="category",
    ):
        ObjectiveItem(
            objective_id="OBJECTIVE-001",
            category="efficiency",  # type: ignore[arg-type]
            description="Meminimalkan jarak tempuh.",
        )


def test_invalid_objective_direction_is_rejected() -> None:
    with pytest.raises(
        ValueError,
        match="direction",
    ):
        ObjectiveItem(
            objective_id="OBJECTIVE-001",
            category=ObjectiveCategory.EFFICIENCY,
            description="Meminimalkan jarak tempuh.",
            direction="minimize",  # type: ignore[arg-type]
        )


def test_invalid_objective_priority_is_rejected() -> None:
    with pytest.raises(
        ValueError,
        match="priority",
    ):
        ObjectiveItem(
            objective_id="OBJECTIVE-001",
            category=ObjectiveCategory.EFFICIENCY,
            description="Meminimalkan jarak tempuh.",
            priority="high",  # type: ignore[arg-type]
        )


def test_invalid_objective_status_is_rejected() -> None:
    with pytest.raises(
        ValueError,
        match="status",
    ):
        ObjectiveItem(
            objective_id="OBJECTIVE-001",
            category=ObjectiveCategory.EFFICIENCY,
            description="Meminimalkan jarak tempuh.",
            status="active",  # type: ignore[arg-type]
        )


def test_invalid_objective_weight_type_is_rejected() -> None:
    with pytest.raises(
        ValueError,
        match="weight",
    ):
        ObjectiveItem(
            objective_id="OBJECTIVE-001",
            category=ObjectiveCategory.EFFICIENCY,
            description="Meminimalkan jarak tempuh.",
            weight=Decimal("0.8"),  # type: ignore[arg-type]
        )


def test_duplicate_objective_id_is_rejected() -> None:
    first = ObjectiveItem(
        objective_id="OBJECTIVE-001",
        category=ObjectiveCategory.EFFICIENCY,
        description="Meminimalkan jarak tempuh.",
    )
    second = ObjectiveItem(
        objective_id="OBJECTIVE-001",
        category=ObjectiveCategory.COST,
        description="Meminimalkan biaya operasional.",
    )

    with pytest.raises(
        ValueError,
        match="Duplicate objective_id",
    ):
        ObjectiveSet(
            objectives=(
                first,
                second,
            ),
        )


def test_objectives_are_sorted_by_id() -> None:
    second = make_objective(
        "OBJECTIVE-002"
    )
    first = make_objective(
        "OBJECTIVE-001"
    )

    objective_set = ObjectiveSet(
        objectives=(
            second,
            first,
        ),
    )

    assert objective_set.objectives == (
        first,
        second,
    )


def test_invalid_objective_item_is_rejected() -> None:
    with pytest.raises(
        ValueError,
        match="ObjectiveItem",
    ):
        ObjectiveSet(
            objectives=(
                "invalid",  # type: ignore[arg-type]
            ),
        )


def test_active_objectives_returns_only_active_items() -> None:
    active = make_objective(
        "OBJECTIVE-001"
    )
    achieved = ObjectiveItem(
        objective_id="OBJECTIVE-002",
        category=ObjectiveCategory.RECYCLING,
        description="Meningkatkan tingkat pemilahan.",
        direction=ObjectiveDirection.MAXIMIZE,
        status=ObjectiveStatus.ACHIEVED,
    )

    objective_set = ObjectiveSet(
        objectives=(
            achieved,
            active,
        ),
    )

    assert objective_set.active_objectives == (
        active,
    )


def test_high_priority_objectives_returns_high_and_critical() -> None:
    high = ObjectiveItem(
        objective_id="OBJECTIVE-001",
        category=ObjectiveCategory.SAFETY,
        description="Meminimalkan risiko keselamatan.",
        priority=ObjectivePriority.HIGH,
    )
    critical = ObjectiveItem(
        objective_id="OBJECTIVE-002",
        category=ObjectiveCategory.SERVICE_LEVEL,
        description="Menjaga layanan tetap berjalan.",
        priority=ObjectivePriority.CRITICAL,
    )
    medium = make_objective(
        "OBJECTIVE-003"
    )

    objective_set = ObjectiveSet(
        objectives=(
            medium,
            critical,
            high,
        ),
    )

    assert objective_set.high_priority_objectives == (
        high,
        critical,
    )


def test_unmet_objectives_returns_only_unmet_items() -> None:
    unmet = ObjectiveItem(
        objective_id="OBJECTIVE-001",
        category=ObjectiveCategory.CAPACITY,
        description="Memenuhi kapasitas pengangkutan.",
        status=ObjectiveStatus.UNMET,
    )
    active = make_objective(
        "OBJECTIVE-002"
    )

    objective_set = ObjectiveSet(
        objectives=(
            active,
            unmet,
        ),
    )

    assert objective_set.unmet_objectives == (
        unmet,
    )
    assert objective_set.has_unmet_objectives is True


def test_set_without_active_objectives_reports_false() -> None:
    achieved = ObjectiveItem(
        objective_id="OBJECTIVE-001",
        category=ObjectiveCategory.RECYCLING,
        description="Meningkatkan tingkat pemilahan.",
        direction=ObjectiveDirection.MAXIMIZE,
        status=ObjectiveStatus.ACHIEVED,
    )

    objective_set = ObjectiveSet(
        objectives=(achieved,),
    )

    assert objective_set.has_active_objectives is False


def test_cancelled_objective_is_not_active() -> None:
    cancelled = ObjectiveItem(
        objective_id="OBJECTIVE-001",
        category=ObjectiveCategory.COST,
        description="Meminimalkan biaya.",
        status=ObjectiveStatus.CANCELLED,
    )

    objective_set = ObjectiveSet(
        objectives=(cancelled,),
    )

    assert objective_set.active_objectives == ()
    assert objective_set.has_active_objectives is False


def test_weighted_objectives_are_sorted_by_weight_descending() -> None:
    lower = ObjectiveItem(
        objective_id="OBJECTIVE-001",
        category=ObjectiveCategory.COST,
        description="Meminimalkan biaya.",
        weight=ConfidenceScore(
            Decimal("0.4")
        ),
    )
    higher = ObjectiveItem(
        objective_id="OBJECTIVE-002",
        category=ObjectiveCategory.SAFETY,
        description="Meminimalkan risiko.",
        weight=ConfidenceScore(
            Decimal("0.9")
        ),
    )
    no_weight = ObjectiveItem(
        objective_id="OBJECTIVE-003",
        category=ObjectiveCategory.EFFICIENCY,
        description="Meminimalkan jarak tempuh.",
    )

    objective_set = ObjectiveSet(
        objectives=(
            no_weight,
            lower,
            higher,
        ),
    )

    assert objective_set.weighted_objectives == (
        higher,
        lower,
    )


def test_metadata_is_frozen_defensively_on_item() -> None:
    source_metadata = {
        "labels": [
            "efficiency",
            "routing",
        ],
        "details": {
            "source": "user",
        },
    }

    objective = ObjectiveItem(
        objective_id="OBJECTIVE-001",
        category=ObjectiveCategory.EFFICIENCY,
        description="Meminimalkan jarak tempuh.",
        metadata=source_metadata,
    )

    source_metadata["labels"].append("changed")
    source_metadata["details"]["source"] = "system"

    assert objective.metadata["labels"] == (
        "efficiency",
        "routing",
    )
    assert objective.metadata["details"]["source"] == "user"


def test_metadata_is_frozen_defensively_on_set() -> None:
    source_metadata = {
        "source": "memory-manager",
        "flags": [
            "prioritized",
        ],
    }

    objective_set = ObjectiveSet(
        objectives=(
            make_objective(),
        ),
        metadata=source_metadata,
    )

    source_metadata["flags"].append("changed")

    assert objective_set.metadata["flags"] == (
        "prioritized",
    )


def test_objective_item_is_immutable() -> None:
    objective = make_objective()

    with pytest.raises(FrozenInstanceError):
        objective.status = (  # type: ignore[misc]
            ObjectiveStatus.ACHIEVED
        )


def test_objective_set_is_immutable() -> None:
    objective_set = ObjectiveSet(
        objectives=(
            make_objective(),
        ),
    )

    with pytest.raises(FrozenInstanceError):
        objective_set.objectives = ()  # type: ignore[misc]


def test_objective_item_serialization_round_trip() -> None:
    original = ObjectiveItem(
        objective_id="OBJECTIVE-001",
        category=ObjectiveCategory.RECYCLING,
        description="Memaksimalkan tingkat pemilahan.",
        direction=ObjectiveDirection.MAXIMIZE,
        priority=ObjectivePriority.HIGH,
        status=ObjectiveStatus.ACHIEVED,
        weight=ConfidenceScore(
            Decimal("0.8")
        ),
        source_turn_id="TURN-005",
        metadata={
            "source": "user",
            "confidence": "high",
        },
    )

    restored = ObjectiveItem.from_dict(
        original.to_dict()
    )

    assert restored == original


def test_objective_set_serialization_round_trip() -> None:
    original = ObjectiveSet(
        objectives=(
            ObjectiveItem(
                objective_id="OBJECTIVE-001",
                category=ObjectiveCategory.EFFICIENCY,
                description="Meminimalkan jarak tempuh.",
                direction=ObjectiveDirection.MINIMIZE,
                priority=ObjectivePriority.HIGH,
                weight=ConfidenceScore(
                    Decimal("0.8")
                ),
                source_turn_id="TURN-003",
            ),
            ObjectiveItem(
                objective_id="OBJECTIVE-002",
                category=ObjectiveCategory.RECYCLING,
                description=(
                    "Memaksimalkan tingkat pemilahan."
                ),
                direction=ObjectiveDirection.MAXIMIZE,
                priority=ObjectivePriority.CRITICAL,
                status=ObjectiveStatus.UNMET,
                weight=ConfidenceScore(
                    Decimal("1")
                ),
            ),
            ObjectiveItem(
                objective_id="OBJECTIVE-003",
                category=ObjectiveCategory.COST,
                description="Meminimalkan biaya operasional.",
                direction=ObjectiveDirection.MINIMIZE,
                priority=ObjectivePriority.MEDIUM,
                status=ObjectiveStatus.ACHIEVED,
            ),
        ),
        metadata={
            "source": "memory-manager",
            "version": 1,
        },
    )

    restored = ObjectiveSet.from_dict(
        original.to_dict()
    )

    assert restored == original
    assert restored.has_unmet_objectives is True