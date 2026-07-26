from __future__ import annotations

from enum import Enum


class LiveDataType(str, Enum):
    """
    Jenis data operasional yang dapat disediakan.
    """

    FLEET_STATUS = "fleet_status"
    VEHICLE_STATUS = "vehicle_status"
    WASTE_VOLUME = "waste_volume"
    ROUTE_STATUS = "route_status"
    OPERATIONAL_ALERT = "operational_alert"
    SCHEDULED_EVENTS = "scheduled_events"


class LiveDataStatus(str, Enum):
    """
    Status ketersediaan sebuah live-data snapshot.
    """

    AVAILABLE = "available"
    PARTIAL = "partial"
    UNAVAILABLE = "unavailable"


class FreshnessStatus(str, Enum):
    """
    Status kesegaran data operasional.
    """

    FRESH = "fresh"
    STALE = "stale"
    UNKNOWN = "unknown"