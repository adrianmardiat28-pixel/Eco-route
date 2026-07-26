from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest

from assistant.live_data.context_builder import (
    LiveDataContextBuilder,
)
from assistant.live_data.enums import (
    LiveDataStatus,
    LiveDataType,
)
from assistant.live_data.models import (
    LiveDataRecord,
    LiveDataSnapshot,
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
        conversation_id="CONVERSATION-001",
        location_id="LOCATION-001",
    )


def make_record(
    *,
    record_id: str = "LIVE-001",
    observed_at: datetime | None = None,
    confidence: float = 0.95,
) -> LiveDataRecord:
    return LiveDataRecord(
        record_id=record_id,
        data_type=LiveDataType.FLEET_STATUS,
        content="Tiga kendaraan sedang aktif.",
        source="fleet_monitor",
        observed_at=(
            observed_at
            if observed_at is not None
            else dt(1)
        ),
        confidence=confidence,
        metadata={
            "active_vehicle_count": 3,
        },
    )


def make_snapshot(
    *,
    records: tuple[
        LiveDataRecord,
        ...,
    ] | None = None,
    status: LiveDataStatus = (
        LiveDataStatus.AVAILABLE
    ),
    errors: tuple[str, ...] = (),
) -> LiveDataSnapshot:
    selected_records = (
        records
        if records is not None
        else (
            make_record(),
        )
    )

    return LiveDataSnapshot(
        query=make_query(),
        records=selected_records,
        fetched_at=dt(5),
        provider_name="fleet_monitor",
        status=status,
        errors=errors,
        metadata={
            "region": "REGION-001",
        },
    )


def test_build_available_context() -> None:
    builder = LiveDataContextBuilder()
    snapshot = make_snapshot()

    result = builder.build(
        snapshot
    )

    assert result["records"] == [
        {
            "record_id": "LIVE-001",
            "content": (
                "Tiga kendaraan sedang aktif."
            ),
            "source": "fleet_monitor",
            "category": "live_data",
            "data_type": "fleet_status",
            "score": 0.95,
            "confidence": 0.95,
            "observed_at": (
                "2026-07-26T10:01:00+07:00"
            ),
            "metadata": {
                "active_vehicle_count": 3,
            },
        }
    ]

    assert result["metadata"] == {
        "provider_name": "fleet_monitor",
        "status": "available",
        "fetched_at": (
            "2026-07-26T10:05:00+07:00"
        ),
        "record_count": 1,
        "errors": [],
        "query": {
            "conversation_id": "CONVERSATION-001",
            "location_id": "LOCATION-001",
            "requested_types": [
                "fleet_status",
            ],
        },
        "snapshot_metadata": {
            "region": "REGION-001",
        },
    }


def test_build_partial_context() -> None:
    builder = LiveDataContextBuilder()

    snapshot = make_snapshot(
        status=LiveDataStatus.PARTIAL,
        errors=(
            "Sebagian kendaraan tidak merespons.",
        ),
    )

    result = builder.build(
        snapshot
    )

    assert (
        result["metadata"]["status"]
        == "partial"
    )
    assert result["metadata"]["errors"] == [
        "Sebagian kendaraan tidak merespons.",
    ]


def test_build_unavailable_context() -> None:
    builder = LiveDataContextBuilder()

    snapshot = make_snapshot(
        records=(),
        status=LiveDataStatus.UNAVAILABLE,
        errors=(
            "Provider tidak tersedia.",
        ),
    )

    result = builder.build(
        snapshot
    )

    assert result["records"] == []
    assert (
        result["metadata"]["status"]
        == "unavailable"
    )
    assert result["metadata"]["record_count"] == 0


def test_records_are_sorted_deterministically() -> None:
    builder = LiveDataContextBuilder()

    snapshot = make_snapshot(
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

    result = builder.build(
        snapshot
    )

    assert [
        item["record_id"]
        for item in result["records"]
    ] == [
        "LIVE-001",
        "LIVE-002",
    ]


def test_build_rejects_invalid_snapshot() -> None:
    builder = LiveDataContextBuilder()

    with pytest.raises(
        TypeError,
        match=(
            "snapshot must be "
            "LiveDataSnapshot"
        ),
    ):
        builder.build(
            {}
        )


def test_build_returns_defensive_dictionary() -> None:
    builder = LiveDataContextBuilder()
    snapshot = make_snapshot()

    first = builder.build(
        snapshot
    )
    second = builder.build(
        snapshot
    )

    first["records"][0]["metadata"][
        "active_vehicle_count"
    ] = 99

    first["metadata"]["errors"].append(
        "modified"
    )

    assert (
        second["records"][0]["metadata"][
            "active_vehicle_count"
        ]
        == 3
    )
    assert second["metadata"]["errors"] == []


def test_snapshot_metadata_is_not_promoted_to_record() -> None:
    builder = LiveDataContextBuilder()
    snapshot = make_snapshot()

    result = builder.build(
        snapshot
    )

    assert "region" not in result["records"][0]
    assert (
        result["metadata"][
            "snapshot_metadata"
        ]["region"]
        == "REGION-001"
    )


def test_build_dict_alias_matches_build() -> None:
    builder = LiveDataContextBuilder()
    snapshot = make_snapshot()

    assert (
        builder.build_dict(snapshot)
        == builder.build(snapshot)
    )