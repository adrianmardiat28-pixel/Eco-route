from __future__ import annotations

from datetime import datetime, timedelta, timezone

from assistant.live_data.enums import (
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
    minute: int = 10,
) -> datetime:
    return datetime(
        2026,
        7,
        26,
        10,
        minute,
        tzinfo=UTC_PLUS_7,
    )


def make_query(
    *requested_types: LiveDataType,
) -> LiveDataQuery:
    return LiveDataQuery(
        question="Bagaimana kondisi operasional?",
        intent="operational_status",
        requested_types=requested_types,
        requested_at=dt(10),
    )


def make_record(
    *,
    record_id: str,
    data_type: LiveDataType,
    source: str,
) -> LiveDataRecord:
    return LiveDataRecord(
        record_id=record_id,
        data_type=data_type,
        content=f"Data operasional {record_id}.",
        source=source,
        observed_at=dt(8),
        confidence=0.9,
    )


class FailingProvider:
    def __init__(
        self,
        *,
        provider_name: str,
        supported_types: tuple[
            LiveDataType,
            ...,
        ],
        error: Exception,
    ) -> None:
        self._provider_name = provider_name
        self._supported_types = supported_types
        self._error = error
        self.fetch_count = 0

    @property
    def provider_name(self) -> str:
        return self._provider_name

    @property
    def supported_types(
        self,
    ) -> tuple[LiveDataType, ...]:
        return self._supported_types

    def fetch(
        self,
        query: LiveDataQuery,
    ):
        self.fetch_count += 1
        raise self._error


def make_manager(
    *providers,
) -> LiveDataManager:
    return LiveDataManager(
        providers=tuple(providers),
        freshness_policy=FreshnessPolicy(),
    )


def test_one_provider_failure_returns_partial() -> None:
    healthy = InMemoryLiveDataProvider(
        provider_name="fleet_monitor",
        supported_types=(
            LiveDataType.FLEET_STATUS,
        ),
        records=(
            make_record(
                record_id="FLEET-001",
                data_type=(
                    LiveDataType.FLEET_STATUS
                ),
                source="fleet_monitor",
            ),
        ),
    )

    failing = FailingProvider(
        provider_name="route_monitor",
        supported_types=(
            LiveDataType.ROUTE_STATUS,
        ),
        error=RuntimeError(
            "route API timeout"
        ),
    )

    snapshot = make_manager(
        healthy,
        failing,
    ).fetch(
        make_query(
            LiveDataType.FLEET_STATUS,
            LiveDataType.ROUTE_STATUS,
        )
    )

    assert snapshot.status is (
        LiveDataStatus.PARTIAL
    )
    assert snapshot.record_count == 1
    assert snapshot.records[0].record_id == (
        "FLEET-001"
    )


def test_provider_failure_error_contains_name() -> None:
    failing = FailingProvider(
        provider_name="route_monitor",
        supported_types=(
            LiveDataType.ROUTE_STATUS,
        ),
        error=RuntimeError(
            "connection refused"
        ),
    )

    snapshot = make_manager(
        failing
    ).fetch(
        make_query(
            LiveDataType.ROUTE_STATUS
        )
    )

    assert any(
        "route_monitor" in error
        for error in snapshot.errors
    )

    assert any(
        "connection refused" in error
        for error in snapshot.errors
    )


def test_all_provider_failures_return_unavailable() -> None:
    fleet = FailingProvider(
        provider_name="fleet_monitor",
        supported_types=(
            LiveDataType.FLEET_STATUS,
        ),
        error=TimeoutError(
            "fleet timeout"
        ),
    )

    route = FailingProvider(
        provider_name="route_monitor",
        supported_types=(
            LiveDataType.ROUTE_STATUS,
        ),
        error=RuntimeError(
            "route offline"
        ),
    )

    snapshot = make_manager(
        fleet,
        route,
    ).fetch(
        make_query(
            LiveDataType.FLEET_STATUS,
            LiveDataType.ROUTE_STATUS,
        )
    )

    assert snapshot.status is (
        LiveDataStatus.UNAVAILABLE
    )
    assert snapshot.records == ()
    assert len(snapshot.errors) == 2


def test_failure_does_not_stop_next_provider() -> None:
    failing = FailingProvider(
        provider_name="fleet_monitor",
        supported_types=(
            LiveDataType.FLEET_STATUS,
        ),
        error=RuntimeError(
            "fleet offline"
        ),
    )

    healthy = InMemoryLiveDataProvider(
        provider_name="route_monitor",
        supported_types=(
            LiveDataType.ROUTE_STATUS,
        ),
        records=(
            make_record(
                record_id="ROUTE-001",
                data_type=(
                    LiveDataType.ROUTE_STATUS
                ),
                source="route_monitor",
            ),
        ),
    )

    snapshot = make_manager(
        failing,
        healthy,
    ).fetch(
        make_query(
            LiveDataType.FLEET_STATUS,
            LiveDataType.ROUTE_STATUS,
        )
    )

    assert failing.fetch_count == 1
    assert snapshot.record_count == 1
    assert snapshot.records[0].record_id == (
        "ROUTE-001"
    )


def test_failure_metadata_tracks_providers() -> None:
    failing = FailingProvider(
        provider_name="fleet_monitor",
        supported_types=(
            LiveDataType.FLEET_STATUS,
        ),
        error=RuntimeError(
            "provider failed"
        ),
    )

    snapshot = make_manager(
        failing
    ).fetch(
        make_query(
            LiveDataType.FLEET_STATUS
        )
    )

    assert snapshot.metadata[
        "providers_used"
    ] == (
        "fleet_monitor",
    )

    assert snapshot.metadata[
        "failed_providers"
    ] == (
        "fleet_monitor",
    )

    assert snapshot.metadata[
        "successful_providers"
    ] == ()


def test_success_metadata_tracks_provider() -> None:
    healthy = InMemoryLiveDataProvider(
        provider_name="fleet_monitor",
        supported_types=(
            LiveDataType.FLEET_STATUS,
        ),
        records=(
            make_record(
                record_id="FLEET-001",
                data_type=(
                    LiveDataType.FLEET_STATUS
                ),
                source="fleet_monitor",
            ),
        ),
    )

    snapshot = make_manager(
        healthy
    ).fetch(
        make_query(
            LiveDataType.FLEET_STATUS
        )
    )

    assert snapshot.metadata[
        "successful_providers"
    ] == (
        "fleet_monitor",
    )
    assert snapshot.metadata[
        "failed_providers"
    ] == ()