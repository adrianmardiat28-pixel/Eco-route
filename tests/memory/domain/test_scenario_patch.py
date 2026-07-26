from dataclasses import FrozenInstanceError
from datetime import datetime, timedelta, timezone

import pytest

from assistant.memory.domain.environmental_context import (
    EnvironmentalContext,
    WeatherCondition,
)
from assistant.memory.domain.event_context import (
    EventContext,
    EventType,
)
from assistant.memory.domain.scenario_patch import (
    ScenarioPatch,
    ScenarioUpdater,
    ScenarioVersionConflictError,
)
from assistant.memory.domain.scenario_state import (
    ScenarioState,
    ScenarioStatus,
)
from assistant.memory.domain.spatial_context import (
    AreaType,
    SpatialContext,
)
from assistant.memory.shared.patching import (
    CLEAR,
    PatchValue,
)


UTC_PLUS_7 = timezone(
    timedelta(hours=7)
)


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


def make_state(
    *,
    version: int = 1,
    status: ScenarioStatus = ScenarioStatus.ACTIVE,
) -> ScenarioState:
    return ScenarioState(
        scenario_id="SCENARIO-001",
        conversation_id="CONVERSATION-001",
        version=version,
        status=status,
        event_context=EventContext(
            event_type=EventType.FESTIVAL,
        ),
        created_at=make_datetime(),
        updated_at=make_datetime(),
        last_updated_by_turn_id="TURN-001",
        metadata={
            "source": "initial",
            "stable": True,
        },
    )


def test_patch_with_single_set_operation_is_valid() -> None:
    environmental_context = EnvironmentalContext(
        weather_condition=WeatherCondition.RAINY,
    )

    patch = ScenarioPatch(
        expected_version=1,
        applied_at=make_datetime(hour=11),
        source_turn_id="TURN-002",
        environmental_context=PatchValue.set(
            environmental_context
        ),
    )

    assert patch.expected_version == 1
    assert patch.environmental_context.is_set
    assert (
        patch.environmental_context.value
        == environmental_context
    )


def test_patch_defaults_all_fields_to_unset() -> None:
    patch = ScenarioPatch(
        expected_version=1,
        applied_at=make_datetime(hour=11),
        source_turn_id="TURN-002",
        status=PatchValue.set(
            ScenarioStatus.CLOSED
        ),
    )

    assert patch.event_context.is_unset
    assert patch.spatial_context.is_unset
    assert patch.temporal_context.is_unset
    assert patch.environmental_context.is_unset
    assert patch.waste_context.is_unset
    assert patch.resource_context.is_unset
    assert patch.constraints.is_unset
    assert patch.objectives.is_unset
    assert patch.assumptions.is_unset
    assert patch.metadata.is_unset


def test_empty_patch_is_rejected() -> None:
    with pytest.raises(
        ValueError,
        match="at least one operation",
    ):
        ScenarioPatch(
            expected_version=1,
            applied_at=make_datetime(hour=11),
            source_turn_id="TURN-002",
        )


@pytest.mark.parametrize(
    "expected_version",
    [
        0,
        -1,
        -10,
        True,
    ],
)
def test_invalid_expected_version_is_rejected(
    expected_version: int,
) -> None:
    with pytest.raises(
        ValueError,
        match="expected_version",
    ):
        ScenarioPatch(
            expected_version=expected_version,
            applied_at=make_datetime(hour=11),
            source_turn_id="TURN-002",
            status=PatchValue.set(
                ScenarioStatus.CLOSED
            ),
        )


def test_naive_applied_at_is_rejected() -> None:
    with pytest.raises(
        ValueError,
        match="timezone-aware",
    ):
        ScenarioPatch(
            expected_version=1,
            applied_at=datetime(
                2026,
                7,
                25,
                11,
                0,
            ),
            source_turn_id="TURN-002",
            status=PatchValue.set(
                ScenarioStatus.CLOSED
            ),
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
        ScenarioPatch(
            expected_version=1,
            applied_at=make_datetime(hour=11),
            source_turn_id=source_turn_id,
            status=PatchValue.set(
                ScenarioStatus.CLOSED
            ),
        )


def test_source_turn_id_is_trimmed() -> None:
    patch = ScenarioPatch(
        expected_version=1,
        applied_at=make_datetime(hour=11),
        source_turn_id="  TURN-002  ",
        status=PatchValue.set(
            ScenarioStatus.CLOSED
        ),
    )

    assert patch.source_turn_id == "TURN-002"


def test_non_patch_value_is_rejected() -> None:
    with pytest.raises(
        ValueError,
        match="event_context",
    ):
        ScenarioPatch(
            expected_version=1,
            applied_at=make_datetime(hour=11),
            source_turn_id="TURN-002",
            event_context=EventContext(  # type: ignore[arg-type]
                event_type=EventType.CONCERT,
            ),
        )


def test_set_value_with_invalid_domain_type_is_rejected() -> None:
    with pytest.raises(
        ValueError,
        match="event_context",
    ):
        ScenarioPatch(
            expected_version=1,
            applied_at=make_datetime(hour=11),
            source_turn_id="TURN-002",
            event_context=PatchValue.set(
                "invalid"  # type: ignore[arg-type]
            ),
        )


def test_status_cannot_be_cleared() -> None:
    with pytest.raises(
        ValueError,
        match="status",
    ):
        ScenarioPatch(
            expected_version=1,
            applied_at=make_datetime(hour=11),
            source_turn_id="TURN-002",
            status=CLEAR,
        )


def test_status_set_requires_scenario_status() -> None:
    with pytest.raises(
        ValueError,
        match="status",
    ):
        ScenarioPatch(
            expected_version=1,
            applied_at=make_datetime(hour=11),
            source_turn_id="TURN-002",
            status=PatchValue.set(
                "closed"  # type: ignore[arg-type]
            ),
        )


def test_metadata_set_requires_mapping() -> None:
    with pytest.raises(
        ValueError,
        match="metadata",
    ):
        ScenarioPatch(
            expected_version=1,
            applied_at=make_datetime(hour=11),
            source_turn_id="TURN-002",
            metadata=PatchValue.set(
                "invalid"  # type: ignore[arg-type]
            ),
        )


def test_metadata_can_be_cleared() -> None:
    patch = ScenarioPatch(
        expected_version=1,
        applied_at=make_datetime(hour=11),
        source_turn_id="TURN-002",
        metadata=CLEAR,
    )

    assert patch.metadata.is_clear


def test_apply_set_adds_new_context() -> None:
    current = make_state()

    spatial = SpatialContext(
        area_type=AreaType.EVENT_VENUE,
    )

    patch = ScenarioPatch(
        expected_version=1,
        applied_at=make_datetime(hour=11),
        source_turn_id="TURN-002",
        spatial_context=PatchValue.set(
            spatial
        ),
    )

    updated = ScenarioUpdater.apply(
        current,
        patch,
    )

    assert updated is not current
    assert updated.spatial_context == spatial
    assert current.spatial_context is None


def test_apply_set_replaces_existing_context() -> None:
    current = make_state()

    replacement = EventContext(
        event_type=EventType.CONCERT,
    )

    patch = ScenarioPatch(
        expected_version=1,
        applied_at=make_datetime(hour=11),
        source_turn_id="TURN-002",
        event_context=PatchValue.set(
            replacement
        ),
    )

    updated = ScenarioUpdater.apply(
        current,
        patch,
    )

    assert updated.event_context == replacement
    assert current.event_context is not None
    assert (
        current.event_context.event_type
        is EventType.FESTIVAL
    )


def test_apply_clear_removes_optional_context() -> None:
    current = make_state()

    patch = ScenarioPatch(
        expected_version=1,
        applied_at=make_datetime(hour=11),
        source_turn_id="TURN-002",
        event_context=CLEAR,
    )

    updated = ScenarioUpdater.apply(
        current,
        patch,
    )

    assert updated.event_context is None
    assert current.event_context is not None


def test_apply_unset_preserves_existing_values() -> None:
    current = make_state()

    patch = ScenarioPatch(
        expected_version=1,
        applied_at=make_datetime(hour=11),
        source_turn_id="TURN-002",
        environmental_context=PatchValue.set(
            EnvironmentalContext(
                weather_condition=WeatherCondition.RAINY,
            )
        ),
    )

    updated = ScenarioUpdater.apply(
        current,
        patch,
    )

    assert updated.event_context == current.event_context
    assert updated.metadata == current.metadata
    assert updated.status is current.status


def test_apply_increments_version_exactly_once() -> None:
    current = make_state(
        version=4
    )

    patch = ScenarioPatch(
        expected_version=4,
        applied_at=make_datetime(hour=11),
        source_turn_id="TURN-002",
        status=PatchValue.set(
            ScenarioStatus.CLOSED
        ),
    )

    updated = ScenarioUpdater.apply(
        current,
        patch,
    )

    assert updated.version == 5


def test_apply_preserves_identity_and_created_at() -> None:
    current = make_state()

    patch = ScenarioPatch(
        expected_version=1,
        applied_at=make_datetime(hour=11),
        source_turn_id="TURN-002",
        status=PatchValue.set(
            ScenarioStatus.CLOSED
        ),
    )

    updated = ScenarioUpdater.apply(
        current,
        patch,
    )

    assert updated.scenario_id == current.scenario_id
    assert (
        updated.conversation_id
        == current.conversation_id
    )
    assert updated.created_at == current.created_at


def test_apply_updates_timestamp_and_source_turn() -> None:
    current = make_state()
    applied_at = make_datetime(hour=11)

    patch = ScenarioPatch(
        expected_version=1,
        applied_at=applied_at,
        source_turn_id="TURN-002",
        spatial_context=PatchValue.set(
            SpatialContext(
                area_type=AreaType.EVENT_VENUE,
            )
        ),
    )

    updated = ScenarioUpdater.apply(
        current,
        patch,
    )

    assert updated.updated_at == applied_at
    assert (
        updated.last_updated_by_turn_id
        == "TURN-002"
    )


def test_apply_before_current_updated_at_is_rejected() -> None:
    current = ScenarioState(
        scenario_id="SCENARIO-001",
        conversation_id="CONVERSATION-001",
        version=1,
        created_at=make_datetime(),
        updated_at=make_datetime(hour=12),
    )

    patch = ScenarioPatch(
        expected_version=1,
        applied_at=make_datetime(hour=11),
        source_turn_id="TURN-002",
        status=PatchValue.set(
            ScenarioStatus.CLOSED
        ),
    )

    with pytest.raises(
        ValueError,
        match="applied_at",
    ):
        ScenarioUpdater.apply(
            current,
            patch,
        )


def test_version_conflict_is_rejected() -> None:
    current = make_state(
        version=3
    )

    patch = ScenarioPatch(
        expected_version=2,
        applied_at=make_datetime(hour=11),
        source_turn_id="TURN-002",
        status=PatchValue.set(
            ScenarioStatus.CLOSED
        ),
    )

    with pytest.raises(
        ScenarioVersionConflictError,
        match="Expected version 2",
    ):
        ScenarioUpdater.apply(
            current,
            patch,
        )


def test_closed_scenario_cannot_be_updated() -> None:
    current = make_state(
        status=ScenarioStatus.CLOSED,
    )

    patch = ScenarioPatch(
        expected_version=1,
        applied_at=make_datetime(hour=11),
        source_turn_id="TURN-002",
        spatial_context=PatchValue.set(
            SpatialContext(
                area_type=AreaType.EVENT_VENUE,
            )
        ),
    )

    with pytest.raises(
        RuntimeError,
        match="closed scenario",
    ):
        ScenarioUpdater.apply(
            current,
            patch,
        )


def test_patch_can_close_active_scenario() -> None:
    current = make_state()

    patch = ScenarioPatch(
        expected_version=1,
        applied_at=make_datetime(hour=11),
        source_turn_id="TURN-002",
        status=PatchValue.set(
            ScenarioStatus.CLOSED
        ),
    )

    updated = ScenarioUpdater.apply(
        current,
        patch,
    )

    assert updated.status is ScenarioStatus.CLOSED


def test_patch_cannot_reopen_scenario() -> None:
    current = make_state(
        status=ScenarioStatus.CLOSED,
    )

    patch = ScenarioPatch(
        expected_version=1,
        applied_at=make_datetime(hour=11),
        source_turn_id="TURN-002",
        status=PatchValue.set(
            ScenarioStatus.ACTIVE
        ),
    )

    with pytest.raises(
        RuntimeError,
        match="closed scenario",
    ):
        ScenarioUpdater.apply(
            current,
            patch,
        )


def test_metadata_set_replaces_existing_metadata() -> None:
    current = make_state()

    patch = ScenarioPatch(
        expected_version=1,
        applied_at=make_datetime(hour=11),
        source_turn_id="TURN-002",
        metadata=PatchValue.set(
            {
                "source": "new",
            }
        ),
    )

    updated = ScenarioUpdater.apply(
        current,
        patch,
    )

    assert updated.metadata == {
        "source": "new",
    }


def test_metadata_clear_removes_all_metadata() -> None:
    current = make_state()

    patch = ScenarioPatch(
        expected_version=1,
        applied_at=make_datetime(hour=11),
        source_turn_id="TURN-002",
        metadata=CLEAR,
    )

    updated = ScenarioUpdater.apply(
        current,
        patch,
    )

    assert updated.metadata == {}


def test_patch_is_immutable() -> None:
    patch = ScenarioPatch(
        expected_version=1,
        applied_at=make_datetime(hour=11),
        source_turn_id="TURN-002",
        status=PatchValue.set(
            ScenarioStatus.CLOSED
        ),
    )

    with pytest.raises(FrozenInstanceError):
        patch.expected_version = 2  # type: ignore[misc]


def test_patch_serialization_round_trip() -> None:
    original = ScenarioPatch(
        expected_version=3,
        applied_at=make_datetime(hour=11),
        source_turn_id="TURN-006",
        event_context=CLEAR,
        environmental_context=PatchValue.set(
            EnvironmentalContext(
                weather_condition=(
                    WeatherCondition.HEAVY_RAIN
                ),
            )
        ),
        status=PatchValue.set(
            ScenarioStatus.CLOSED
        ),
        metadata=PatchValue.set(
            {
                "source": "memory-manager",
                "version": 4,
            }
        ),
    )

    restored = ScenarioPatch.from_dict(
        original.to_dict()
    )

    assert restored == original