from __future__ import annotations

from datetime import datetime, timedelta, timezone

from assistant.live_data.enums import (
    LiveDataStatus,
    LiveDataType,
)
from assistant.live_data.models import (
    LiveDataRecord,
    LiveDataSnapshot,
)
from assistant.live_data.protocol import (
    LiveDataProvider,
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


def make_query() -> LiveDataQuery:
    return LiveDataQuery(
        question="Bagaimana kondisi armada?",
        intent="fleet_status",
        requested_types=(
            LiveDataType.FLEET_STATUS,
        ),
        requested_at=dt(5),
    )


class FakeLiveDataProvider:
    @property
    def provider_name(self) -> str:
        return "fake_provider"

    @property
    def supported_types(
        self,
    ) -> tuple[LiveDataType, ...]:
        return (
            LiveDataType.FLEET_STATUS,
        )

    def fetch(
        self,
        query: LiveDataQuery,
    ) -> LiveDataSnapshot:
        return LiveDataSnapshot(
            query=query,
            records=(
                LiveDataRecord(
                    record_id="LIVE-001",
                    data_type=(
                        LiveDataType.FLEET_STATUS
                    ),
                    content=(
                        "Tiga kendaraan aktif."
                    ),
                    source=self.provider_name,
                    observed_at=dt(1),
                    confidence=0.95,
                ),
            ),
            fetched_at=dt(2),
            provider_name=self.provider_name,
            status=LiveDataStatus.AVAILABLE,
        )


class MissingFetchProvider:
    @property
    def provider_name(self) -> str:
        return "missing_fetch"

    @property
    def supported_types(
        self,
    ) -> tuple[LiveDataType, ...]:
        return (
            LiveDataType.FLEET_STATUS,
        )


def test_fake_provider_matches_protocol() -> None:
    provider = FakeLiveDataProvider()

    assert isinstance(
        provider,
        LiveDataProvider,
    )


def test_provider_without_fetch_does_not_match_protocol() -> None:
    provider = MissingFetchProvider()

    assert not isinstance(
        provider,
        LiveDataProvider,
    )


def test_provider_supported_types_are_tuple() -> None:
    provider = FakeLiveDataProvider()

    assert isinstance(
        provider.supported_types,
        tuple,
    )
    assert provider.supported_types == (
        LiveDataType.FLEET_STATUS,
    )


def test_provider_fetch_returns_snapshot() -> None:
    provider = FakeLiveDataProvider()
    query = make_query()

    snapshot = provider.fetch(
        query
    )

    assert isinstance(
        snapshot,
        LiveDataSnapshot,
    )
    assert snapshot.query is query
    assert snapshot.provider_name == (
        provider.provider_name
    )
    assert (
        snapshot.status
        is LiveDataStatus.AVAILABLE
    )


def test_snapshot_provider_name_matches_provider() -> None:
    provider = FakeLiveDataProvider()

    snapshot = provider.fetch(
        make_query()
    )

    assert (
        snapshot.provider_name
        == provider.provider_name
    )


def test_snapshot_records_use_supported_type() -> None:
    provider = FakeLiveDataProvider()

    snapshot = provider.fetch(
        make_query()
    )

    assert all(
        record.data_type
        in provider.supported_types
        for record in snapshot.records
    )