from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest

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
    )


def make_record(
    *,
    record_id: str = "LIVE-001",
    observed_at: datetime | None = None,
) -> LiveDataRecord:
    return LiveDataRecord(
        record_id=record_id,
        data_type=LiveDataType.FLEET_STATUS,
        content=(
            "Tiga kendaraan sedang aktif."
        ),
        source="fleet_monitor",
        observed_at=(
            observed_at
            if observed_at is not None
            else dt(1)
        ),
        confidence=0.95,
        metadata={
            "active_vehicle_count": 3,
        },
    )


def test_valid_live_data_record() -> None:
    record = make_record()

    assert record.record_id == "LIVE-001"
    assert (
        record.data_type
        is LiveDataType.FLEET_STATUS
    )
    assert record.source == "fleet_monitor"
    assert record.confidence == 0.95
    assert (
        record.metadata[
            "active_vehicle_count"
        ]
        == 3
    )


@pytest.mark.parametrize(
    ("field_name", "value"),
    [
        ("record_id", "   "),
        ("content", ""),
        ("source", None),
    ],
)
def test_record_rejects_blank_text(
    field_name: str,
    value,
) -> None:
    values = {
        "record_id": "LIVE-001",
        "data_type": (
            LiveDataType.FLEET_STATUS
        ),
        "content": "Data valid.",
        "source": "fleet_monitor",
        "observed_at": dt(),
    }

    values[field_name] = value

    with pytest.raises(
        ValueError,
        match=f"{field_name} must not be blank",
    ):
        LiveDataRecord(**values)


def test_record_rejects_invalid_data_type() -> None:
    with pytest.raises(
        TypeError,
        match="data_type must be LiveDataType",
    ):
        LiveDataRecord(
            record_id="LIVE-001",
            data_type="fleet_status",
            content="Data valid.",
            source="fleet_monitor",
            observed_at=dt(),
        )


def test_record_rejects_naive_observed_at() -> None:
    with pytest.raises(
        ValueError,
        match="observed_at must be timezone-aware",
    ):
        LiveDataRecord(
            record_id="LIVE-001",
            data_type=(
                LiveDataType.FLEET_STATUS
            ),
            content="Data valid.",
            source="fleet_monitor",
            observed_at=datetime(
                2026,
                7,
                26,
                10,
                0,
            ),
        )


@pytest.mark.parametrize(
    "confidence",
    [
        -0.1,
        1.1,
    ],
)
def test_record_rejects_out_of_range_confidence(
    confidence: float,
) -> None:
    with pytest.raises(
        ValueError,
        match=(
            "confidence must be between "
            "0.0 and 1.0"
        ),
    ):
        LiveDataRecord(
            record_id="LIVE-001",
            data_type=(
                LiveDataType.FLEET_STATUS
            ),
            content="Data valid.",
            source="fleet_monitor",
            observed_at=dt(),
            confidence=confidence,
        )


def test_record_rejects_boolean_confidence() -> None:
    with pytest.raises(
        TypeError,
        match="confidence must be a number",
    ):
        LiveDataRecord(
            record_id="LIVE-001",
            data_type=(
                LiveDataType.FLEET_STATUS
            ),
            content="Data valid.",
            source="fleet_monitor",
            observed_at=dt(),
            confidence=True,
        )


def test_record_metadata_is_defensively_frozen() -> None:
    metadata = {
        "vehicles": [
            "TRUCK-01",
        ],
    }

    record = LiveDataRecord(
        record_id="LIVE-001",
        data_type=LiveDataType.FLEET_STATUS,
        content="Data valid.",
        source="fleet_monitor",
        observed_at=dt(),
        metadata=metadata,
    )

    metadata["vehicles"].append(
        "TRUCK-02"
    )

    assert record.metadata["vehicles"] == (
        "TRUCK-01",
    )


def test_record_to_dict() -> None:
    result = make_record().to_dict()

    assert result["record_id"] == "LIVE-001"
    assert result["data_type"] == "fleet_status"
    assert result["observed_at"] == (
        "2026-07-26T10:01:00+07:00"
    )
    assert result["confidence"] == 0.95
    assert result["metadata"] == {
        "active_vehicle_count": 3,
    }


def test_available_snapshot_is_valid() -> None:
    snapshot = LiveDataSnapshot(
        query=make_query(),
        records=(
            make_record(),
        ),
        fetched_at=dt(2),
        provider_name="fleet_monitor",
        status=LiveDataStatus.AVAILABLE,
    )

    assert snapshot.record_count == 1
    assert snapshot.is_available is True
    assert snapshot.is_partial is False
    assert snapshot.is_unavailable is False


def test_partial_snapshot_is_valid() -> None:
    snapshot = LiveDataSnapshot(
        query=make_query(),
        records=(
            make_record(),
        ),
        fetched_at=dt(2),
        provider_name="fleet_monitor",
        status=LiveDataStatus.PARTIAL,
        errors=(
            "Satu kendaraan tidak merespons.",
        ),
    )

    assert snapshot.is_partial is True
    assert snapshot.record_count == 1


def test_unavailable_snapshot_is_valid() -> None:
    snapshot = LiveDataSnapshot(
        query=make_query(),
        records=(),
        fetched_at=dt(2),
        provider_name="fleet_monitor",
        status=LiveDataStatus.UNAVAILABLE,
        errors=(
            "Provider tidak tersedia.",
        ),
    )

    assert snapshot.is_unavailable is True
    assert snapshot.record_count == 0


def test_snapshot_rejects_duplicate_record_ids() -> None:
    with pytest.raises(
        ValueError,
        match="record_id values must be unique",
    ):
        LiveDataSnapshot(
            query=make_query(),
            records=(
                make_record(
                    record_id="LIVE-001"
                ),
                make_record(
                    record_id="LIVE-001"
                ),
            ),
            fetched_at=dt(2),
            provider_name="fleet_monitor",
            status=LiveDataStatus.AVAILABLE,
        )


def test_snapshot_rejects_future_record() -> None:
    with pytest.raises(
        ValueError,
        match=(
            "record observed_at must not "
            "be after fetched_at"
        ),
    ):
        LiveDataSnapshot(
            query=make_query(),
            records=(
                make_record(
                    observed_at=dt(5)
                ),
            ),
            fetched_at=dt(2),
            provider_name="fleet_monitor",
            status=LiveDataStatus.AVAILABLE,
        )


def test_available_snapshot_requires_records() -> None:
    with pytest.raises(
        ValueError,
        match=(
            "AVAILABLE snapshot requires records"
        ),
    ):
        LiveDataSnapshot(
            query=make_query(),
            records=(),
            fetched_at=dt(2),
            provider_name="fleet_monitor",
            status=LiveDataStatus.AVAILABLE,
        )


def test_partial_snapshot_requires_records() -> None:
    with pytest.raises(
        ValueError,
        match=(
            "PARTIAL snapshot requires records"
        ),
    ):
        LiveDataSnapshot(
            query=make_query(),
            records=(),
            fetched_at=dt(2),
            provider_name="fleet_monitor",
            status=LiveDataStatus.PARTIAL,
            errors=(
                "Sebagian data gagal.",
            ),
        )


def test_partial_snapshot_requires_errors() -> None:
    with pytest.raises(
        ValueError,
        match=(
            "PARTIAL snapshot requires errors"
        ),
    ):
        LiveDataSnapshot(
            query=make_query(),
            records=(
                make_record(),
            ),
            fetched_at=dt(2),
            provider_name="fleet_monitor",
            status=LiveDataStatus.PARTIAL,
        )


def test_unavailable_snapshot_rejects_records() -> None:
    with pytest.raises(
        ValueError,
        match=(
            "UNAVAILABLE snapshot must not "
            "contain records"
        ),
    ):
        LiveDataSnapshot(
            query=make_query(),
            records=(
                make_record(),
            ),
            fetched_at=dt(2),
            provider_name="fleet_monitor",
            status=LiveDataStatus.UNAVAILABLE,
            errors=(
                "Provider gagal.",
            ),
        )


def test_unavailable_snapshot_requires_errors() -> None:
    with pytest.raises(
        ValueError,
        match=(
            "UNAVAILABLE snapshot requires errors"
        ),
    ):
        LiveDataSnapshot(
            query=make_query(),
            records=(),
            fetched_at=dt(2),
            provider_name="fleet_monitor",
            status=LiveDataStatus.UNAVAILABLE,
        )


def test_snapshot_rejects_blank_error() -> None:
    with pytest.raises(
        ValueError,
        match="error must not be blank",
    ):
        LiveDataSnapshot(
            query=make_query(),
            records=(
                make_record(),
            ),
            fetched_at=dt(2),
            provider_name="fleet_monitor",
            status=LiveDataStatus.PARTIAL,
            errors=(
                "   ",
            ),
        )


def test_snapshot_to_dict() -> None:
    snapshot = LiveDataSnapshot(
        query=make_query(),
        records=(
            make_record(),
        ),
        fetched_at=dt(2),
        provider_name="fleet_monitor",
        status=LiveDataStatus.AVAILABLE,
        metadata={
            "region": "REGION-001",
        },
    )

    result = snapshot.to_dict()

    assert result["provider_name"] == "fleet_monitor"
    assert result["status"] == "available"
    assert result["record_count"] == 1
    assert result["errors"] == []
    assert result["metadata"] == {
        "region": "REGION-001",
    }