from dataclasses import FrozenInstanceError

import pytest

from assistant.memory.domain.constraint_set import (
    ConstraintCategory,
    ConstraintItem,
    ConstraintSet,
    ConstraintStatus,
    ConstraintType,
)


def make_constraint(
    constraint_id: str = "CONSTRAINT-001",
) -> ConstraintItem:
    return ConstraintItem(
        constraint_id=constraint_id,
        category=ConstraintCategory.OPERATIONAL,
        description=(
            "Pengangkutan harus selesai sebelum "
            "pukul 06.00."
        ),
    )


def test_minimal_constraint_item_is_valid() -> None:
    constraint = make_constraint()

    assert constraint.constraint_id == "CONSTRAINT-001"
    assert (
        constraint.category
        is ConstraintCategory.OPERATIONAL
    )
    assert (
        constraint.constraint_type
        is ConstraintType.HARD
    )
    assert constraint.status is ConstraintStatus.ACTIVE
    assert constraint.source_turn_id is None
    assert constraint.metadata == {}


def test_complete_constraint_item_is_valid() -> None:
    constraint = ConstraintItem(
        constraint_id="CONSTRAINT-001",
        category=ConstraintCategory.ACCESS,
        description=(
            "Truk besar tidak boleh memasuki "
            "jalan lingkungan."
        ),
        constraint_type=ConstraintType.SOFT,
        status=ConstraintStatus.SATISFIED,
        source_turn_id="TURN-004",
        metadata={
            "source": "user",
        },
    )

    assert constraint.category is ConstraintCategory.ACCESS
    assert constraint.constraint_type is ConstraintType.SOFT
    assert constraint.status is ConstraintStatus.SATISFIED
    assert constraint.source_turn_id == "TURN-004"


def test_constraint_set_with_single_constraint_is_valid() -> None:
    constraint = make_constraint()

    constraint_set = ConstraintSet(
        constraints=(constraint,),
    )

    assert constraint_set.constraints == (constraint,)
    assert constraint_set.has_active_constraints is True
    assert constraint_set.has_violations is False


def test_empty_constraint_set_is_rejected() -> None:
    with pytest.raises(
        ValueError,
        match="at least one constraint",
    ):
        ConstraintSet()


@pytest.mark.parametrize(
    "constraint_id",
    [
        "",
        " ",
        "\n",
        "\t",
    ],
)
def test_blank_constraint_id_is_rejected(
    constraint_id: str,
) -> None:
    with pytest.raises(
        ValueError,
        match="constraint_id",
    ):
        ConstraintItem(
            constraint_id=constraint_id,
            category=ConstraintCategory.OPERATIONAL,
            description="Batasan operasional.",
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
def test_blank_constraint_description_is_rejected(
    description: str,
) -> None:
    with pytest.raises(
        ValueError,
        match="description",
    ):
        ConstraintItem(
            constraint_id="CONSTRAINT-001",
            category=ConstraintCategory.OPERATIONAL,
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
        ConstraintItem(
            constraint_id="CONSTRAINT-001",
            category=ConstraintCategory.OPERATIONAL,
            description="Batasan operasional.",
            source_turn_id=source_turn_id,
        )


def test_constraint_text_fields_are_trimmed() -> None:
    constraint = ConstraintItem(
        constraint_id="  CONSTRAINT-001  ",
        category=ConstraintCategory.OPERATIONAL,
        description="  Batasan operasional.  ",
        source_turn_id="  TURN-004  ",
    )

    assert constraint.constraint_id == "CONSTRAINT-001"
    assert constraint.description == "Batasan operasional."
    assert constraint.source_turn_id == "TURN-004"


def test_invalid_constraint_category_is_rejected() -> None:
    with pytest.raises(
        ValueError,
        match="category",
    ):
        ConstraintItem(
            constraint_id="CONSTRAINT-001",
            category="operational",  # type: ignore[arg-type]
            description="Batasan operasional.",
        )


def test_invalid_constraint_type_is_rejected() -> None:
    with pytest.raises(
        ValueError,
        match="constraint_type",
    ):
        ConstraintItem(
            constraint_id="CONSTRAINT-001",
            category=ConstraintCategory.OPERATIONAL,
            description="Batasan operasional.",
            constraint_type="hard",  # type: ignore[arg-type]
        )


def test_invalid_constraint_status_is_rejected() -> None:
    with pytest.raises(
        ValueError,
        match="status",
    ):
        ConstraintItem(
            constraint_id="CONSTRAINT-001",
            category=ConstraintCategory.OPERATIONAL,
            description="Batasan operasional.",
            status="active",  # type: ignore[arg-type]
        )


def test_duplicate_constraint_id_is_rejected() -> None:
    first = ConstraintItem(
        constraint_id="CONSTRAINT-001",
        category=ConstraintCategory.ACCESS,
        description="Akses kendaraan dibatasi.",
    )
    second = ConstraintItem(
        constraint_id="CONSTRAINT-001",
        category=ConstraintCategory.TIME,
        description="Operasi selesai sebelum pagi.",
    )

    with pytest.raises(
        ValueError,
        match="Duplicate constraint_id",
    ):
        ConstraintSet(
            constraints=(
                first,
                second,
            ),
        )


def test_constraint_items_are_sorted_by_id() -> None:
    second = make_constraint(
        "CONSTRAINT-002"
    )
    first = make_constraint(
        "CONSTRAINT-001"
    )

    constraint_set = ConstraintSet(
        constraints=(
            second,
            first,
        ),
    )

    assert constraint_set.constraints == (
        first,
        second,
    )


def test_invalid_constraint_item_is_rejected() -> None:
    with pytest.raises(
        ValueError,
        match="ConstraintItem",
    ):
        ConstraintSet(
            constraints=(
                "invalid",  # type: ignore[arg-type]
            ),
        )


def test_active_constraints_returns_only_active_items() -> None:
    active = make_constraint(
        "CONSTRAINT-001"
    )
    satisfied = ConstraintItem(
        constraint_id="CONSTRAINT-002",
        category=ConstraintCategory.CAPACITY,
        description="Kapasitas minimum tersedia.",
        status=ConstraintStatus.SATISFIED,
    )

    constraint_set = ConstraintSet(
        constraints=(
            satisfied,
            active,
        ),
    )

    assert constraint_set.active_constraints == (
        active,
    )


def test_hard_constraints_returns_only_hard_items() -> None:
    hard = make_constraint(
        "CONSTRAINT-001"
    )
    soft = ConstraintItem(
        constraint_id="CONSTRAINT-002",
        category=ConstraintCategory.SERVICE_LEVEL,
        description=(
            "Waktu tunggu sebaiknya kurang dari "
            "15 menit."
        ),
        constraint_type=ConstraintType.SOFT,
    )

    constraint_set = ConstraintSet(
        constraints=(
            soft,
            hard,
        ),
    )

    assert constraint_set.hard_constraints == (
        hard,
    )


def test_violated_constraints_returns_only_violations() -> None:
    violated = ConstraintItem(
        constraint_id="CONSTRAINT-001",
        category=ConstraintCategory.CAPACITY,
        description="Kapasitas kendaraan tidak mencukupi.",
        status=ConstraintStatus.VIOLATED,
    )
    active = make_constraint(
        "CONSTRAINT-002"
    )

    constraint_set = ConstraintSet(
        constraints=(
            active,
            violated,
        ),
    )

    assert constraint_set.violated_constraints == (
        violated,
    )
    assert constraint_set.has_violations is True


def test_set_without_active_constraints_reports_false() -> None:
    satisfied = ConstraintItem(
        constraint_id="CONSTRAINT-001",
        category=ConstraintCategory.CAPACITY,
        description="Kapasitas mencukupi.",
        status=ConstraintStatus.SATISFIED,
    )

    constraint_set = ConstraintSet(
        constraints=(satisfied,),
    )

    assert constraint_set.has_active_constraints is False


def test_waived_constraint_is_not_active() -> None:
    waived = ConstraintItem(
        constraint_id="CONSTRAINT-001",
        category=ConstraintCategory.BUDGET,
        description="Batas anggaran sementara.",
        status=ConstraintStatus.WAIVED,
    )

    constraint_set = ConstraintSet(
        constraints=(waived,),
    )

    assert constraint_set.active_constraints == ()
    assert constraint_set.has_active_constraints is False


def test_metadata_is_frozen_defensively_on_item() -> None:
    source_metadata = {
        "labels": [
            "access",
            "vehicle",
        ],
        "details": {
            "source": "user",
        },
    }

    constraint = ConstraintItem(
        constraint_id="CONSTRAINT-001",
        category=ConstraintCategory.ACCESS,
        description="Akses kendaraan dibatasi.",
        metadata=source_metadata,
    )

    source_metadata["labels"].append("changed")
    source_metadata["details"]["source"] = "system"

    assert constraint.metadata["labels"] == (
        "access",
        "vehicle",
    )
    assert constraint.metadata["details"]["source"] == "user"


def test_metadata_is_frozen_defensively_on_set() -> None:
    source_metadata = {
        "source": "memory-manager",
        "flags": [
            "validated",
        ],
    }

    constraint_set = ConstraintSet(
        constraints=(
            make_constraint(),
        ),
        metadata=source_metadata,
    )

    source_metadata["flags"].append("changed")

    assert constraint_set.metadata["flags"] == (
        "validated",
    )


def test_constraint_item_is_immutable() -> None:
    constraint = make_constraint()

    with pytest.raises(FrozenInstanceError):
        constraint.status = (  # type: ignore[misc]
            ConstraintStatus.SATISFIED
        )


def test_constraint_set_is_immutable() -> None:
    constraint_set = ConstraintSet(
        constraints=(
            make_constraint(),
        ),
    )

    with pytest.raises(FrozenInstanceError):
        constraint_set.constraints = ()  # type: ignore[misc]


def test_constraint_item_serialization_round_trip() -> None:
    original = ConstraintItem(
        constraint_id="CONSTRAINT-001",
        category=ConstraintCategory.ACCESS,
        description=(
            "Truk besar tidak boleh memasuki "
            "jalan lingkungan."
        ),
        constraint_type=ConstraintType.SOFT,
        status=ConstraintStatus.SATISFIED,
        source_turn_id="TURN-004",
        metadata={
            "source": "user",
            "confidence": "high",
        },
    )

    restored = ConstraintItem.from_dict(
        original.to_dict()
    )

    assert restored == original


def test_constraint_set_serialization_round_trip() -> None:
    original = ConstraintSet(
        constraints=(
            ConstraintItem(
                constraint_id="CONSTRAINT-001",
                category=ConstraintCategory.ACCESS,
                description=(
                    "Truk besar tidak boleh memasuki "
                    "jalan lingkungan."
                ),
                constraint_type=ConstraintType.HARD,
                source_turn_id="TURN-004",
            ),
            ConstraintItem(
                constraint_id="CONSTRAINT-002",
                category=ConstraintCategory.TIME,
                description=(
                    "Pengangkutan harus selesai "
                    "sebelum pukul 06.00."
                ),
                constraint_type=ConstraintType.HARD,
                status=ConstraintStatus.VIOLATED,
            ),
            ConstraintItem(
                constraint_id="CONSTRAINT-003",
                category=ConstraintCategory.SERVICE_LEVEL,
                description=(
                    "Waktu tunggu sebaiknya kurang "
                    "dari 15 menit."
                ),
                constraint_type=ConstraintType.SOFT,
                status=ConstraintStatus.SATISFIED,
            ),
        ),
        metadata={
            "source": "memory-manager",
            "version": 1,
        },
    )

    restored = ConstraintSet.from_dict(
        original.to_dict()
    )

    assert restored == original
    assert restored.has_violations is True