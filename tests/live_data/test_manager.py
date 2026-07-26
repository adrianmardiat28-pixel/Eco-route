from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest

from assistant.live_data.enums import (
    FreshnessStatus,
    LiveDataStatus,
    LiveDataType,
)
from assistant.live_data.freshness import (
    FreshnessPolicy,
)
from assistant.live_data.in_memory import (
    InMemoryLiveDataProvider,
)
from assistant.live_data.manager import (
    LiveDataManager,
)
from assistant.live_data.models import (
    LiveDataRecord,
)
from assistant.live_data.query import (
    LiveDataQuery,
)


UTC_PLUS_7 = timezone(
    timedelta(hours=7)
)


def dt(
    minute: int = 0,
) -> datetime:
    return datetime(
        2026,
        7,
        26,
        10,
        minute,
        tzinfo=UTC_PLUS_7,
    )


def make_record(
    *,
    record_id: str,
    data_type: LiveDataType,
    source: str,
    observed_at: datetime,
) -> LiveDataRecord:
    return LiveDataRecord(
        record_id=record_id,
        data_type=data_type,
        content=f"Data {record_id}.",
        source=source,
        observed_at=observed_at,
        confidence=0.9,
        metadata={
            "original": True,
        },
    )


def make_fleet_provider(
    *,
    records: tuple[
        LiveDataRecord,
        ...,
    ] = (),
) -> InMemoryLiveDataProvider:
    return InMemoryLiveDataProvider(
        provider_name="fleet_monitor",
        supported_types=(
            LiveDataType.FLEET_STATUS,
            LiveDataType.VEHICLE_STATUS,
        ),
        records=records,
    )


def make_route_provider(
    *,
    records: tuple[
        LiveDataRecord,
        ...,
    ] = (),
) -> InMemoryLiveDataProvider:
    return InMemoryLiveDataProvider(
        provider_name="route_monitor",
        supported_types=(
            LiveDataType.ROUTE_STATUS,
        ),
        records=records,
    )


def make_query(
    *,
    requested_types: tuple[
        LiveDataType,
        ...,
    ],
) -> LiveDataQuery:
    return LiveDataQuery(
        question="Bagaimana kondisi operasional?",
        intent="operational_status",
        requested_types=requested_types,
        requested_at=dt(10),
        conversation_id="CONVERSATION-001",
    )


def test_valid_manager() -> None:
    manager = LiveDataManager(
        providers=(
            make_fleet_provider(),
            make_route_provider(),
        ),
        freshness_policy=FreshnessPolicy(),
    )

    assert manager.provider_count == 2

    assert manager.provider_names == (
        "fleet_monitor",
        "route_monitor",
    )


def test_manager_requires_providers_tuple() -> None:
    with pytest.raises(
        TypeError,
        match="providers must be a tuple",
    ):
        LiveDataManager(
            providers=[],
            freshness_policy=FreshnessPolicy(),
        )


def test_manager_requires_provider() -> None:
    with pytest.raises(
        ValueError,
        match="providers must not be empty",
    ):
        LiveDataManager(
            providers=(),
            freshness_policy=FreshnessPolicy(),
        )


def test_manager_rejects_duplicate_provider_name() -> None:
    with pytest.raises(
        ValueError,
        match="provider names must be unique",
    ):
        LiveDataManager(
            providers=(
                make_fleet_provider(),
                make_fleet_provider(),
            ),
            freshness_policy=FreshnessPolicy(),
        )


def test_manager_rejects_overlapping_supported_types() -> None:
    first = InMemoryLiveDataProvider(
        provider_name="provider_one",
        supported_types=(
            LiveDataType.FLEET_STATUS,
        ),
    )

    second = InMemoryLiveDataProvider(
        provider_name="provider_two",
        supported_types=(
            LiveDataType.FLEET_STATUS,
        ),
    )

    with pytest.raises(
        ValueError,
        match=(
            "live data type must be owned "
            "by only one provider"
        ),
    ):
        LiveDataManager(
            providers=(
                first,
                second,
            ),
            freshness_policy=FreshnessPolicy(),
        )


def test_manager_requires_freshness_policy() -> None:
    with pytest.raises(
        TypeError,
        match=(
            "freshness_policy must be "
            "FreshnessPolicy"
        ),
    ):
        LiveDataManager(
            providers=(
                make_fleet_provider(),
            ),
            freshness_policy=None,
        )


def test_fetch_single_provider() -> None:
    provider = make_fleet_provider(
        records=(
            make_record(
                record_id="LIVE-001",
                data_type=(
                    LiveDataType.FLEET_STATUS
                ),
                source="fleet_monitor",
                observed_at=dt(7),
            ),
        )
    )

    manager = LiveDataManager(
        providers=(
            provider,
        ),
        freshness_policy=FreshnessPolicy(),
    )

    snapshot = manager.fetch(
        make_query(
            requested_types=(
                LiveDataType.FLEET_STATUS,
            )
        )
    )

    assert (
        snapshot.status
        is LiveDataStatus.AVAILABLE
    )
    assert snapshot.provider_name == (
        "live_data_manager"
    )
    assert snapshot.record_count == 1

    assert (
        snapshot.records[0]
        .metadata["freshness"]
        == FreshnessStatus.FRESH
    )


def test_fetch_marks_stale_record() -> None:
    provider = make_fleet_provider(
        records=(
            make_record(
                record_id="LIVE-001",
                data_type=(
                    LiveDataType.FLEET_STATUS
                ),
                source="fleet_monitor",
                observed_at=dt(0),
            ),
        )
    )

    manager = LiveDataManager(
        providers=(
            provider,
        ),
        freshness_policy=FreshnessPolicy(),
    )

    snapshot = manager.fetch(
        make_query(
            requested_types=(
                LiveDataType.FLEET_STATUS,
            )
        )
    )

    assert (
        snapshot.records[0]
        .metadata["freshness"]
        == FreshnessStatus.STALE
    )

    assert (
        snapshot.records[0]
        .metadata["age_seconds"]
        == 600
    )


def test_fetch_preserves_original_metadata() -> None:
    provider = make_fleet_provider(
        records=(
            make_record(
                record_id="LIVE-001",
                data_type=(
                    LiveDataType.FLEET_STATUS
                ),
                source="fleet_monitor",
                observed_at=dt(7),
            ),
        )
    )

    manager = LiveDataManager(
        providers=(
            provider,
        ),
        freshness_policy=FreshnessPolicy(),
    )

    snapshot = manager.fetch(
        make_query(
            requested_types=(
                LiveDataType.FLEET_STATUS,
            )
        )
    )

    metadata = snapshot.records[0].metadata

    assert metadata["original"] is True
    assert metadata["freshness"] is (
        FreshnessStatus.FRESH
    )
    assert metadata["provider_name"] == (
        "fleet_monitor"
    )


def test_fetch_combines_multiple_providers() -> None:
    fleet_provider = make_fleet_provider(
        records=(
            make_record(
                record_id="FLEET-001",
                data_type=(
                    LiveDataType.FLEET_STATUS
                ),
                source="fleet_monitor",
                observed_at=dt(7),
            ),
        )
    )

    route_provider = make_route_provider(
        records=(
            make_record(
                record_id="ROUTE-001",
                data_type=(
                    LiveDataType.ROUTE_STATUS
                ),
                source="route_monitor",
                observed_at=dt(5),
            ),
        )
    )

    manager = LiveDataManager(
        providers=(
            fleet_provider,
            route_provider,
        ),
        freshness_policy=FreshnessPolicy(),
    )

    snapshot = manager.fetch(
        make_query(
            requested_types=(
                LiveDataType.FLEET_STATUS,
                LiveDataType.ROUTE_STATUS,
            )
        )
    )

    assert (
        snapshot.status
        is LiveDataStatus.AVAILABLE
    )

    assert [
        record.record_id
        for record in snapshot.records
    ] == [
        "ROUTE-001",
        "FLEET-001",
    ]

    assert snapshot.metadata[
        "providers_used"
    ] == (
        "fleet_monitor",
        "route_monitor",
    )


def test_fetch_returns_partial_when_provider_has_no_data() -> None:
    fleet_provider = make_fleet_provider(
        records=(
            make_record(
                record_id="FLEET-001",
                data_type=(
                    LiveDataType.FLEET_STATUS
                ),
                source="fleet_monitor",
                observed_at=dt(7),
            ),
        )
    )

    route_provider = make_route_provider()

    manager = LiveDataManager(
        providers=(
            fleet_provider,
            route_provider,
        ),
        freshness_policy=FreshnessPolicy(),
    )

    snapshot = manager.fetch(
        make_query(
            requested_types=(
                LiveDataType.FLEET_STATUS,
                LiveDataType.ROUTE_STATUS,
            )
        )
    )

    assert (
        snapshot.status
        is LiveDataStatus.PARTIAL
    )
    assert snapshot.record_count == 1

    assert any(
        "route_status" in error
        for error in snapshot.errors
    )


def test_fetch_returns_unavailable_when_no_data() -> None:
    manager = LiveDataManager(
        providers=(
            make_fleet_provider(),
        ),
        freshness_policy=FreshnessPolicy(),
    )

    snapshot = manager.fetch(
        make_query(
            requested_types=(
                LiveDataType.FLEET_STATUS,
            )
        )
    )

    assert (
        snapshot.status
        is LiveDataStatus.UNAVAILABLE
    )
    assert snapshot.record_count == 0
    assert snapshot.errors


def test_fetch_rejects_unregistered_type() -> None:
    manager = LiveDataManager(
        providers=(
            make_fleet_provider(),
        ),
        freshness_policy=FreshnessPolicy(),
    )

    with pytest.raises(
        ValueError,
        match=(
            "No provider registered for "
            "waste_volume"
        ),
    ):
        manager.fetch(
            make_query(
                requested_types=(
                    LiveDataType.WASTE_VOLUME,
                )
            )
        )


def test_fetch_rejects_empty_requested_types() -> None:
    manager = LiveDataManager(
        providers=(
            make_fleet_provider(),
        ),
        freshness_policy=FreshnessPolicy(),
    )

    with pytest.raises(
        ValueError,
        match=(
            "LiveDataManager requires "
            "requested_types"
        ),
    ):
        manager.fetch(
            make_query(
                requested_types=()
            )
        )


def test_get_provider_for_type() -> None:
    provider = make_fleet_provider()

    manager = LiveDataManager(
        providers=(
            provider,
        ),
        freshness_policy=FreshnessPolicy(),
    )

    assert manager.get_provider_for_type(
        LiveDataType.FLEET_STATUS
    ) is provider


def test_get_provider_for_unregistered_type_returns_none() -> None:
    manager = LiveDataManager(
        providers=(
            make_fleet_provider(),
        ),
        freshness_policy=FreshnessPolicy(),
    )

    assert manager.get_provider_for_type(
        LiveDataType.WASTE_VOLUME
    ) is None