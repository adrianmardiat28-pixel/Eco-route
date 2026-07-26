from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest

from assistant.live_data.enums import (
    LiveDataStatus,
    LiveDataType,
)
from assistant.live_data.errors import (
    UnsupportedLiveDataTypeError,
)
from assistant.live_data.in_memory import (
    InMemoryLiveDataProvider,
)
from assistant.live_data.models import (
    LiveDataRecord,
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


def make_record(
    *,
    record_id: str = "LIVE-001",
    data_type: LiveDataType = (
        LiveDataType.FLEET_STATUS
    ),
    observed_at: datetime | None = None,
    source: str = "fleet_monitor",
) -> LiveDataRecord:
    return LiveDataRecord(
        record_id=record_id,
        data_type=data_type,
        content=f"Data untuk {record_id}.",
        source=source,
        observed_at=(
            observed_at
            if observed_at is not None
            else dt(1)
        ),
        confidence=0.9,
    )


def make_query(
    *,
    requested_types: tuple[
        LiveDataType,
        ...,
    ] = (
        LiveDataType.FLEET_STATUS,
    ),
) -> LiveDataQuery:
    return LiveDataQuery(
        question="Bagaimana kondisi operasional?",
        intent="operational_status",
        requested_types=requested_types,
        requested_at=dt(5),
    )


def make_provider(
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


def test_provider_matches_protocol() -> None:
    provider = make_provider()

    assert isinstance(
        provider,
        LiveDataProvider,
    )


def test_valid_provider() -> None:
    provider = make_provider(
        records=(
            make_record(),
        )
    )

    assert provider.provider_name == "fleet_monitor"
    assert provider.supported_types == (
        LiveDataType.FLEET_STATUS,
        LiveDataType.VEHICLE_STATUS,
    )
    assert provider.record_count == 1


@pytest.mark.parametrize(
    "provider_name",
    [
        "",
        "   ",
        None,
    ],
)
def test_provider_rejects_blank_name(
    provider_name,
) -> None:
    with pytest.raises(
        ValueError,
        match="provider_name must not be blank",
    ):
        InMemoryLiveDataProvider(
            provider_name=provider_name,
            supported_types=(
                LiveDataType.FLEET_STATUS,
            ),
        )


def test_provider_requires_supported_types_tuple() -> None:
    with pytest.raises(
        TypeError,
        match="supported_types must be a tuple",
    ):
        InMemoryLiveDataProvider(
            provider_name="fleet_monitor",
            supported_types=[
                LiveDataType.FLEET_STATUS
            ],
        )


def test_provider_requires_supported_type() -> None:
    with pytest.raises(
        ValueError,
        match=(
            "supported_types must not be empty"
        ),
    ):
        InMemoryLiveDataProvider(
            provider_name="fleet_monitor",
            supported_types=(),
        )


def test_provider_rejects_invalid_supported_type() -> None:
    with pytest.raises(
        TypeError,
        match=(
            "supported_types must contain "
            "LiveDataType values"
        ),
    ):
        InMemoryLiveDataProvider(
            provider_name="fleet_monitor",
            supported_types=(
                "fleet_status",
            ),
        )


def test_provider_rejects_duplicate_supported_types() -> None:
    with pytest.raises(
        ValueError,
        match=(
            "supported_types must not "
            "contain duplicates"
        ),
    ):
        InMemoryLiveDataProvider(
            provider_name="fleet_monitor",
            supported_types=(
                LiveDataType.FLEET_STATUS,
                LiveDataType.FLEET_STATUS,
            ),
        )


def test_provider_requires_records_tuple() -> None:
    with pytest.raises(
        TypeError,
        match="records must be a tuple",
    ):
        InMemoryLiveDataProvider(
            provider_name="fleet_monitor",
            supported_types=(
                LiveDataType.FLEET_STATUS,
            ),
            records=[
                make_record()
            ],
        )


def test_provider_rejects_duplicate_record_id() -> None:
    with pytest.raises(
        ValueError,
        match="record_id values must be unique",
    ):
        make_provider(
            records=(
                make_record(
                    record_id="LIVE-001"
                ),
                make_record(
                    record_id="LIVE-001"
                ),
            )
        )


def test_provider_rejects_record_from_other_source() -> None:
    with pytest.raises(
        ValueError,
        match=(
            "record source must match "
            "provider_name"
        ),
    ):
        make_provider(
            records=(
                make_record(
                    source="other_provider"
                ),
            )
        )


def test_provider_rejects_unsupported_record_type() -> None:
    with pytest.raises(
        ValueError,
        match=(
            "record data_type must be "
            "supported by provider"
        ),
    ):
        make_provider(
            records=(
                make_record(
                    data_type=(
                        LiveDataType.WASTE_VOLUME
                    )
                ),
            )
        )


def test_add_record() -> None:
    provider = make_provider()

    provider.add_record(
        make_record()
    )

    assert provider.record_count == 1
    assert provider.has_record(
        "LIVE-001"
    ) is True


def test_add_record_rejects_duplicate_id() -> None:
    provider = make_provider(
        records=(
            make_record(),
        )
    )

    with pytest.raises(
        ValueError,
        match="record_id already exists",
    ):
        provider.add_record(
            make_record()
        )


def test_remove_record() -> None:
    provider = make_provider(
        records=(
            make_record(),
        )
    )

    provider.remove_record(
        "LIVE-001"
    )

    assert provider.record_count == 0
    assert provider.has_record(
        "LIVE-001"
    ) is False


def test_remove_unknown_record_is_noop() -> None:
    provider = make_provider()

    provider.remove_record(
        "UNKNOWN"
    )

    assert provider.record_count == 0


def test_get_records_returns_sorted_tuple() -> None:
    provider = make_provider(
        records=(
            make_record(
                record_id="LIVE-002",
                observed_at=dt(2),
            ),
            make_record(
                record_id="LIVE-001",
                observed_at=dt(1),
            ),
        )
    )

    records = provider.get_records()

    assert isinstance(records, tuple)

    assert [
        record.record_id
        for record in records
    ] == [
        "LIVE-001",
        "LIVE-002",
    ]


def test_clear_removes_all_records() -> None:
    provider = make_provider(
        records=(
            make_record(),
        )
    )

    provider.clear()

    assert provider.record_count == 0


def test_fetch_available_snapshot() -> None:
    provider = make_provider(
        records=(
            make_record(),
        )
    )

    snapshot = provider.fetch(
        make_query()
    )

    assert (
        snapshot.status
        is LiveDataStatus.AVAILABLE
    )
    assert snapshot.record_count == 1
    assert snapshot.errors == ()
    assert snapshot.provider_name == (
        provider.provider_name
    )


def test_fetch_empty_requested_types_uses_all_supported() -> None:
    provider = make_provider(
        records=(
            make_record(
                record_id="LIVE-001",
                data_type=(
                    LiveDataType.FLEET_STATUS
                ),
            ),
            make_record(
                record_id="LIVE-002",
                data_type=(
                    LiveDataType.VEHICLE_STATUS
                ),
            ),
        )
    )

    snapshot = provider.fetch(
        make_query(
            requested_types=()
        )
    )

    assert snapshot.record_count == 2
    assert (
        snapshot.status
        is LiveDataStatus.AVAILABLE
    )


def test_fetch_rejects_unsupported_requested_type() -> None:
    provider = make_provider()

    with pytest.raises(
        UnsupportedLiveDataTypeError,
        match="Unsupported live data type",
    ):
        provider.fetch(
            make_query(
                requested_types=(
                    LiveDataType.WASTE_VOLUME,
                )
            )
        )


def test_fetch_partial_when_one_type_has_no_data() -> None:
    provider = make_provider(
        records=(
            make_record(
                data_type=(
                    LiveDataType.FLEET_STATUS
                )
            ),
        )
    )

    snapshot = provider.fetch(
        make_query(
            requested_types=(
                LiveDataType.FLEET_STATUS,
                LiveDataType.VEHICLE_STATUS,
            )
        )
    )

    assert (
        snapshot.status
        is LiveDataStatus.PARTIAL
    )
    assert snapshot.record_count == 1

    assert snapshot.errors == (
        (
            "No records available for "
            "vehicle_status."
        ),
    )


def test_fetch_unavailable_when_no_records() -> None:
    provider = make_provider()

    snapshot = provider.fetch(
        make_query()
    )

    assert (
        snapshot.status
        is LiveDataStatus.UNAVAILABLE
    )
    assert snapshot.record_count == 0

    assert snapshot.errors == (
        (
            "No records available for "
            "fleet_status."
        ),
    )


def test_fetch_filters_by_requested_type() -> None:
    provider = make_provider(
        records=(
            make_record(
                record_id="LIVE-001",
                data_type=(
                    LiveDataType.FLEET_STATUS
                ),
            ),
            make_record(
                record_id="LIVE-002",
                data_type=(
                    LiveDataType.VEHICLE_STATUS
                ),
            ),
        )
    )

    snapshot = provider.fetch(
        make_query(
            requested_types=(
                LiveDataType.VEHICLE_STATUS,
            )
        )
    )

    assert [
        record.record_id
        for record in snapshot.records
    ] == [
        "LIVE-002",
    ]