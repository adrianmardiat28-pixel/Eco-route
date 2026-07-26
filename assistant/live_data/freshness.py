from __future__ import annotations

from datetime import datetime, timedelta
from types import MappingProxyType
from typing import Mapping

from assistant.live_data.enums import (
    FreshnessStatus,
    LiveDataType,
)
from assistant.memory.shared.temporal import (
    ensure_timezone_aware,
)


_DEFAULT_THRESHOLDS = {
    LiveDataType.FLEET_STATUS: (
        timedelta(minutes=5)
    ),
    LiveDataType.VEHICLE_STATUS: (
        timedelta(minutes=5)
    ),
    LiveDataType.ROUTE_STATUS: (
        timedelta(minutes=10)
    ),
    LiveDataType.OPERATIONAL_ALERT: (
        timedelta(minutes=15)
    ),
    LiveDataType.WASTE_VOLUME: (
        timedelta(minutes=60)
    ),
    LiveDataType.SCHEDULED_EVENTS: (
        timedelta(hours=24)
    ),
}


class FreshnessPolicy:
    """
    Menentukan apakah live data masih fresh atau stale.
    """

    def __init__(
        self,
        *,
        thresholds: Mapping[
            LiveDataType,
            timedelta,
        ] | None = None,
    ) -> None:
        if (
            thresholds is not None
            and not isinstance(
                thresholds,
                Mapping,
            )
        ):
            raise TypeError(
                "thresholds must be a mapping."
            )

        merged = dict(
            _DEFAULT_THRESHOLDS
        )

        if thresholds is not None:
            for data_type, threshold in (
                thresholds.items()
            ):
                if not isinstance(
                    data_type,
                    LiveDataType,
                ):
                    raise TypeError(
                        "threshold keys must be "
                        "LiveDataType values."
                    )

                if not isinstance(
                    threshold,
                    timedelta,
                ):
                    raise TypeError(
                        "threshold values must be "
                        "timedelta."
                    )

                if threshold <= timedelta(0):
                    raise ValueError(
                        "threshold must be positive."
                    )

                merged[data_type] = threshold

        self._thresholds = MappingProxyType(
            merged
        )

    @property
    def thresholds(
        self,
    ) -> Mapping[
        LiveDataType,
        timedelta,
    ]:
        return self._thresholds

    def threshold_for(
        self,
        data_type: LiveDataType,
    ) -> timedelta:
        if not isinstance(
            data_type,
            LiveDataType,
        ):
            raise TypeError(
                "data_type must be LiveDataType."
            )

        return self._thresholds[
            data_type
        ]

    def classify(
        self,
        *,
        data_type: LiveDataType,
        observed_at: datetime,
        reference_at: datetime,
    ) -> FreshnessStatus:
        threshold = self.threshold_for(
            data_type
        )

        observed_at = ensure_timezone_aware(
            observed_at,
            "observed_at",
        )
        reference_at = ensure_timezone_aware(
            reference_at,
            "reference_at",
        )

        if observed_at > reference_at:
            raise ValueError(
                "observed_at must not be after "
                "reference_at."
            )

        age = reference_at - observed_at

        if age <= threshold:
            return FreshnessStatus.FRESH

        return FreshnessStatus.STALE