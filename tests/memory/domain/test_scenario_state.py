from dataclasses import FrozenInstanceError
from datetime import datetime, timedelta, timezone
from decimal import Decimal

import pytest

from assistant.memory.domain.assumption_set import (
    AssumptionCategory,
    AssumptionItem,
    AssumptionSet,
)
from assistant.memory.domain.constraint_set import (
    ConstraintCategory,
    ConstraintItem,
    ConstraintSet,
)
from assistant.memory.domain.environmental_context import (
    EnvironmentalContext,
    WeatherCondition,
)
from assistant.memory.domain.event_context import (
    EventContext,
    EventType,
)
from assistant.memory.domain.objective_set import (
    ObjectiveCategory,
    ObjectiveItem,
    ObjectiveSet,
)
from assistant.memory.domain.resource_context import (
    ResourceCategory,
    ResourceContext,
    ResourceItem,
)
from assistant.memory.domain.scenario_state import (
    ScenarioState,
    ScenarioStatus,
)
from assistant.memory.domain.spatial_context import (
    AreaType,
    SpatialContext,
)
from assistant.memory.domain.temporal_context import (
    TemporalCharacteristic,
    TemporalContext,
)
from assistant.memory.domain.waste_context import (
    WasteContext,
    WasteQuantity,
)
from assistant.memory.shared.units import MassUnit


UTC_PLUS_7 = timezone(timedelta(hours=7))


def make_datetime(
    hour: int = 10,
    minute: int = 0,
) -> datetime:
    return datetime(
        2026,
        7,
        25,
        hour,
        minute,
        tzinfo=UTC_PLUS_7,
    )


def make_minimal_state() -> ScenarioState:
    return ScenarioState(
        scenario_id="SCENARIO-001",
        conversation_id="CONVERSATION-001",
        version=1,
        created_at=make_datetime(),
        updated_at=make_datetime(),
    )


def test_minimal_scenario_state_is_valid() -> None:
    state = make_minimal_state()

    assert state.scenario_id == "SCENARIO-001"
    assert state.conversation_id == "CONVERSATION-001"
    assert state.version == 1
    assert state.status is ScenarioStatus.ACTIVE

    assert state.event_context is None
    assert state.spatial_context is None
    assert state.temporal_context is None
    assert state.environmental_context is None
    assert state.waste_context is None
    assert state.resource_context is None
    assert state.constraints is None
    assert state.objectives is None
    assert state.assumptions is None

    assert state.context_count == 0
    assert state.has_context is False


def test_complete_scenario_state_is_valid() -> None:
    state = ScenarioState(
        scenario_id="SCENARIO-001",
        conversation_id="CONVERSATION-001",
        version=3,
        status=ScenarioStatus.ACTIVE,
        event_context=EventContext(
            event_type=EventType.FESTIVAL,
        ),
        spatial_context=SpatialContext(
            area_type=AreaType.EVENT_VENUE,
        ),
        temporal_context=TemporalContext(
            characteristics={
                TemporalCharacteristic.NIGHT_OPERATION,
            },
        ),
        environmental_context=EnvironmentalContext(
            weather_condition=WeatherCondition.RAINY,
        ),
        waste_context=WasteContext(
            total_generation=WasteQuantity(
                expected=Decimal("1200"),
                unit=MassUnit.KILOGRAM,
            ),
        ),
        resource_context=ResourceContext(
            resources=(
                ResourceItem(
                    resource_id="RESOURCE-001",
                    category=ResourceCategory.VEHICLE,
                ),
            ),
        ),
        constraints=ConstraintSet(
            constraints=(
                ConstraintItem(
                    constraint_id="CONSTRAINT-001",
                    category=ConstraintCategory.TIME,
                    description=(
                        "Pengangkutan harus selesai "
                        "sebelum pukul 06.00."
                    ),
                ),
            ),
        ),
        objectives=ObjectiveSet(
            objectives=(
                ObjectiveItem(
                    objective_id="OBJECTIVE-001",
                    category=ObjectiveCategory.EFFICIENCY,
                    description=(
                        "Meminimalkan jarak tempuh armada."
                    ),
                ),
            ),
        ),
        assumptions=AssumptionSet(
            assumptions=(
                AssumptionItem(
                    assumption_id="ASSUMPTION-001",
                    category=AssumptionCategory.DEMAND,
                    statement=(
                        "Jumlah pengunjung sekitar "
                        "5.000 orang."
                    ),
                ),
            ),
        ),
        created_at=make_datetime(),
        updated_at=make_datetime(hour=11),
        last_updated_by_turn_id="TURN-005",
        metadata={
            "source": "memory-manager",
        },
    )

    assert state.version == 3
    assert state.context_count == 9
    assert state.has_context is True
    assert state.last_updated_by_turn_id == "TURN-005"


@pytest.mark.parametrize(
    "scenario_id",
    ["", " ", "\n", "\t"],
)
def test_blank_scenario_id_is_rejected(
    scenario_id: str,
) -> None:
    with pytest.raises(
        ValueError,
        match="scenario_id",
    ):
        ScenarioState(
            scenario_id=scenario_id,
            conversation_id="CONVERSATION-001",
            version=1,
            created_at=make_datetime(),
            updated_at=make_datetime(),
        )


@pytest.mark.parametrize(
    "conversation_id",
    ["", " ", "\n", "\t"],
)
def test_blank_conversation_id_is_rejected(
    conversation_id: str,
) -> None:
    with pytest.raises(
        ValueError,
        match="conversation_id",
    ):
        ScenarioState(
            scenario_id="SCENARIO-001",
            conversation_id=conversation_id,
            version=1,
            created_at=make_datetime(),
            updated_at=make_datetime(),
        )


@pytest.mark.parametrize(
    "version",
    [0, -1, -10, True],
)
def test_invalid_version_is_rejected(
    version: int,
) -> None:
    with pytest.raises(
        ValueError,
        match="version",
    ):
        ScenarioState(
            scenario_id="SCENARIO-001",
            conversation_id="CONVERSATION-001",
            version=version,
            created_at=make_datetime(),
            updated_at=make_datetime(),
        )


def test_naive_created_at_is_rejected() -> None:
    with pytest.raises(
        ValueError,
        match="timezone-aware",
    ):
        ScenarioState(
            scenario_id="SCENARIO-001",
            conversation_id="CONVERSATION-001",
            version=1,
            created_at=datetime(2026, 7, 25, 10, 0),
            updated_at=make_datetime(),
        )


def test_naive_updated_at_is_rejected() -> None:
    with pytest.raises(
        ValueError,
        match="timezone-aware",
    ):
        ScenarioState(
            scenario_id="SCENARIO-001",
            conversation_id="CONVERSATION-001",
            version=1,
            created_at=make_datetime(),
            updated_at=datetime(2026, 7, 25, 10, 0),
        )


def test_updated_at_before_created_at_is_rejected() -> None:
    with pytest.raises(
        ValueError,
        match="updated_at",
    ):
        ScenarioState(
            scenario_id="SCENARIO-001",
            conversation_id="CONVERSATION-001",
            version=1,
            created_at=make_datetime(hour=11),
            updated_at=make_datetime(hour=10),
        )


def test_invalid_status_is_rejected() -> None:
    with pytest.raises(
        ValueError,
        match="status",
    ):
        ScenarioState(
            scenario_id="SCENARIO-001",
            conversation_id="CONVERSATION-001",
            version=1,
            status="active",  # type: ignore[arg-type]
            created_at=make_datetime(),
            updated_at=make_datetime(),
        )


@pytest.mark.parametrize(
    "last_updated_by_turn_id",
    ["", " ", "\n", "\t"],
)
def test_blank_last_updated_by_turn_id_is_rejected(
    last_updated_by_turn_id: str,
) -> None:
    with pytest.raises(
        ValueError,
        match="last_updated_by_turn_id",
    ):
        ScenarioState(
            scenario_id="SCENARIO-001",
            conversation_id="CONVERSATION-001",
            version=1,
            created_at=make_datetime(),
            updated_at=make_datetime(),
            last_updated_by_turn_id=last_updated_by_turn_id,
        )


def test_identity_fields_are_trimmed() -> None:
    state = ScenarioState(
        scenario_id="  SCENARIO-001  ",
        conversation_id="  CONVERSATION-001  ",
        version=1,
        created_at=make_datetime(),
        updated_at=make_datetime(),
        last_updated_by_turn_id="  TURN-005  ",
    )

    assert state.scenario_id == "SCENARIO-001"
    assert state.conversation_id == "CONVERSATION-001"
    assert state.last_updated_by_turn_id == "TURN-005"


@pytest.mark.parametrize(
    ("field_name", "invalid_value"),
    [
        ("event_context", "invalid"),
        ("spatial_context", "invalid"),
        ("temporal_context", "invalid"),
        ("environmental_context", "invalid"),
        ("waste_context", "invalid"),
        ("resource_context", "invalid"),
        ("constraints", "invalid"),
        ("objectives", "invalid"),
        ("assumptions", "invalid"),
    ],
)
def test_invalid_context_type_is_rejected(
    field_name: str,
    invalid_value: str,
) -> None:
    arguments = {
        "scenario_id": "SCENARIO-001",
        "conversation_id": "CONVERSATION-001",
        "version": 1,
        "created_at": make_datetime(),
        "updated_at": make_datetime(),
        field_name: invalid_value,
    }

    with pytest.raises(
        ValueError,
        match=field_name,
    ):
        ScenarioState(**arguments)  # type: ignore[arg-type]


def test_closed_scenario_is_not_active() -> None:
    state = ScenarioState(
        scenario_id="SCENARIO-001",
        conversation_id="CONVERSATION-001",
        version=2,
        status=ScenarioStatus.CLOSED,
        created_at=make_datetime(),
        updated_at=make_datetime(hour=11),
    )

    assert state.is_active is False


def test_active_scenario_reports_active() -> None:
    assert make_minimal_state().is_active is True


def test_metadata_is_frozen_defensively() -> None:
    source_metadata = {
        "labels": [
            "festival",
            "active",
        ],
        "details": {
            "source": "user",
        },
    }

    state = ScenarioState(
        scenario_id="SCENARIO-001",
        conversation_id="CONVERSATION-001",
        version=1,
        created_at=make_datetime(),
        updated_at=make_datetime(),
        metadata=source_metadata,
    )

    source_metadata["labels"].append("changed")
    source_metadata["details"]["source"] = "system"

    assert state.metadata["labels"] == (
        "festival",
        "active",
    )
    assert state.metadata["details"]["source"] == "user"


def test_scenario_state_is_immutable() -> None:
    state = make_minimal_state()

    with pytest.raises(FrozenInstanceError):
        state.version = 2  # type: ignore[misc]


def test_minimal_scenario_serialization_round_trip() -> None:
    original = make_minimal_state()

    restored = ScenarioState.from_dict(
        original.to_dict()
    )

    assert restored == original


def test_complete_scenario_serialization_round_trip() -> None:
    original = ScenarioState(
        scenario_id="SCENARIO-001",
        conversation_id="CONVERSATION-001",
        version=2,
        event_context=EventContext(
            event_type=EventType.FESTIVAL,
        ),
        environmental_context=EnvironmentalContext(
            weather_condition=WeatherCondition.RAINY,
        ),
        constraints=ConstraintSet(
            constraints=(
                ConstraintItem(
                    constraint_id="CONSTRAINT-001",
                    category=ConstraintCategory.TIME,
                    description=(
                        "Pengangkutan selesai "
                        "sebelum pukul 06.00."
                    ),
                ),
            ),
        ),
        objectives=ObjectiveSet(
            objectives=(
                ObjectiveItem(
                    objective_id="OBJECTIVE-001",
                    category=ObjectiveCategory.EFFICIENCY,
                    description=(
                        "Meminimalkan jarak tempuh."
                    ),
                ),
            ),
        ),
        assumptions=AssumptionSet(
            assumptions=(
                AssumptionItem(
                    assumption_id="ASSUMPTION-001",
                    category=AssumptionCategory.DEMAND,
                    statement=(
                        "Pengunjung sekitar 5.000 orang."
                    ),
                ),
            ),
        ),
        created_at=make_datetime(),
        updated_at=make_datetime(hour=11),
        last_updated_by_turn_id="TURN-005",
        metadata={
            "source": "memory-manager",
            "version": 2,
        },
    )

    restored = ScenarioState.from_dict(
        original.to_dict()
    )

    assert restored == original