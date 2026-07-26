from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest

from assistant.live_data.enums import (
    FreshnessStatus,
    LiveDataType,
)
from assistant.live_data.freshness import (
    FreshnessPolicy,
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


def test_default_thresholds() -> None:
    policy = FreshnessPolicy()

    assert policy.threshold_for(
        LiveDataType.FLEET_STATUS
    ) == timedelta(minutes=5)

    assert policy.threshold_for(
        LiveDataType.VEHICLE_STATUS
    ) == timedelta(minutes=5)

    assert policy.threshold_for(
        LiveDataType.ROUTE_STATUS
    ) == timedelta(minutes=10)

    assert policy.threshold_for(
        LiveDataType.OPERATIONAL_ALERT
    ) == timedelta(minutes=15)

    assert policy.threshold_for(
        LiveDataType.WASTE_VOLUME
    ) == timedelta(minutes=60)


def test_fresh_record() -> None:
    policy = FreshnessPolicy()

    result = policy.classify(
        data_type=LiveDataType.FLEET_STATUS,
        observed_at=dt(0),
        reference_at=dt(5),
    )

    assert result is FreshnessStatus.FRESH


def test_record_at_threshold_is_fresh() -> None:
    policy = FreshnessPolicy()

    result = policy.classify(
        data_type=LiveDataType.ROUTE_STATUS,
        observed_at=dt(0),
        reference_at=dt(10),
    )

    assert result is FreshnessStatus.FRESH


def test_record_after_threshold_is_stale() -> None:
    policy = FreshnessPolicy()

    result = policy.classify(
        data_type=LiveDataType.ROUTE_STATUS,
        observed_at=dt(0),
        reference_at=dt(11),
    )

    assert result is FreshnessStatus.STALE


def test_custom_threshold() -> None:
    policy = FreshnessPolicy(
        thresholds={
            LiveDataType.WASTE_VOLUME: (
                timedelta(minutes=30)
            ),
        }
    )

    assert policy.threshold_for(
        LiveDataType.WASTE_VOLUME
    ) == timedelta(minutes=30)

    result = policy.classify(
        data_type=LiveDataType.WASTE_VOLUME,
        observed_at=dt(0),
        reference_at=dt(31),
    )

    assert result is FreshnessStatus.STALE


def test_custom_thresholds_merge_with_defaults() -> None:
    policy = FreshnessPolicy(
        thresholds={
            LiveDataType.WASTE_VOLUME: (
                timedelta(minutes=30)
            ),
        }
    )

    assert policy.threshold_for(
        LiveDataType.FLEET_STATUS
    ) == timedelta(minutes=5)


def test_rejects_invalid_data_type() -> None:
    policy = FreshnessPolicy()

    with pytest.raises(
        TypeError,
        match="data_type must be LiveDataType",
    ):
        policy.classify(
            data_type="fleet_status",
            observed_at=dt(0),
            reference_at=dt(5),
        )


def test_rejects_naive_observed_at() -> None:
    policy = FreshnessPolicy()

    with pytest.raises(
        ValueError,
        match="observed_at must be timezone-aware",
    ):
        policy.classify(
            data_type=LiveDataType.FLEET_STATUS,
            observed_at=datetime(
                2026,
                7,
                26,
                10,
                0,
            ),
            reference_at=dt(5),
        )


def test_rejects_naive_reference_at() -> None:
    policy = FreshnessPolicy()

    with pytest.raises(
        ValueError,
        match="reference_at must be timezone-aware",
    ):
        policy.classify(
            data_type=LiveDataType.FLEET_STATUS,
            observed_at=dt(0),
            reference_at=datetime(
                2026,
                7,
                26,
                10,
                5,
            ),
        )


def test_rejects_future_observation() -> None:
    policy = FreshnessPolicy()

    with pytest.raises(
        ValueError,
        match=(
            "observed_at must not be after "
            "reference_at"
        ),
    ):
        policy.classify(
            data_type=LiveDataType.FLEET_STATUS,
            observed_at=dt(6),
            reference_at=dt(5),
        )


def test_thresholds_must_be_mapping() -> None:
    with pytest.raises(
        TypeError,
        match="thresholds must be a mapping",
    ):
        FreshnessPolicy(
            thresholds=[
                (
                    LiveDataType.FLEET_STATUS,
                    timedelta(minutes=5),
                )
            ]
        )


def test_threshold_key_must_be_live_data_type() -> None:
    with pytest.raises(
        TypeError,
        match=(
            "threshold keys must be "
            "LiveDataType values"
        ),
    ):
        FreshnessPolicy(
            thresholds={
                "fleet_status": (
                    timedelta(minutes=5)
                ),
            }
        )


@pytest.mark.parametrize(
    "threshold",
    [
        timedelta(0),
        timedelta(minutes=-1),
    ],
)
def test_threshold_must_be_positive(
    threshold: timedelta,
) -> None:
    with pytest.raises(
        ValueError,
        match="threshold must be positive",
    ):
        FreshnessPolicy(
            thresholds={
                LiveDataType.FLEET_STATUS: (
                    threshold
                ),
            }
        )


def test_threshold_value_must_be_timedelta() -> None:
    with pytest.raises(
        TypeError,
        match=(
            "threshold values must be timedelta"
        ),
    ):
        FreshnessPolicy(
            thresholds={
                LiveDataType.FLEET_STATUS: 5,
            }
        )


def test_threshold_mapping_is_defensively_copied() -> None:
    thresholds = {
        LiveDataType.FLEET_STATUS: (
            timedelta(minutes=2)
        ),
    }

    policy = FreshnessPolicy(
        thresholds=thresholds
    )

    thresholds[
        LiveDataType.FLEET_STATUS
    ] = timedelta(minutes=100)

    assert policy.threshold_for(
        LiveDataType.FLEET_STATUS
    ) == timedelta(minutes=2)