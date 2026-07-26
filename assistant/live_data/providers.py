"""
providers.py

Production `LiveDataProvider` implementations that read real
application data (the event schedule database and the Armada
Management session state) instead of pre-supplied test records.
"""

from __future__ import annotations

from typing import Any

import streamlit as st

import event_store
from assistant.live_data.enums import (
    LiveDataStatus,
    LiveDataType,
)
from assistant.live_data.models import (
    LiveDataRecord,
    LiveDataSnapshot,
)
from assistant.live_data.query import LiveDataQuery


MAX_EVENT_RECORDS = 20


class EventScheduleProvider:
    """
    Reads the real event schedule from `event_store.py`
    (`event_database.db`) on every fetch — no caching, so it always
    reflects the current database content.
    """

    @property
    def provider_name(self) -> str:
        return "event_store"

    @property
    def supported_types(self) -> tuple[LiveDataType, ...]:
        return (LiveDataType.SCHEDULED_EVENTS,)

    def fetch(
        self,
        query: LiveDataQuery,
    ) -> LiveDataSnapshot:
        events = event_store.load_events()

        if not isinstance(events, list):
            events = []

        records = tuple(
            self._build_record(
                event=event,
                observed_at=query.requested_at,
            )
            for event in events[:MAX_EVENT_RECORDS]
        )

        if not records:
            return LiveDataSnapshot(
                query=query,
                records=(),
                fetched_at=query.requested_at,
                provider_name=self.provider_name,
                status=LiveDataStatus.UNAVAILABLE,
                errors=(
                    "Belum ada event terjadwal di database.",
                ),
            )

        return LiveDataSnapshot(
            query=query,
            records=records,
            fetched_at=query.requested_at,
            provider_name=self.provider_name,
            status=LiveDataStatus.AVAILABLE,
        )

    def _build_record(
        self,
        *,
        event: dict,
        observed_at,
    ) -> LiveDataRecord:
        event_id = str(
            event.get("id") or ""
        ).strip() or "unknown"

        nama = str(
            event.get("nama") or "Event tanpa nama"
        ).strip()

        tanggal = str(
            event.get("tanggal") or "-"
        ).strip()

        jam = str(
            event.get("jam") or "-"
        ).strip()

        lokasi = str(
            event.get("lokasi") or "-"
        ).strip()

        wilayah = str(
            event.get("wilayah") or "-"
        ).strip()

        pengunjung = event.get("pengunjung", 0)

        status = str(
            event.get("status") or "-"
        ).strip()

        content = (
            f"{nama} dijadwalkan pada {tanggal} pukul {jam} "
            f"di {lokasi} (wilayah {wilayah}), perkiraan "
            f"{pengunjung} pengunjung, status: {status}."
        )

        return LiveDataRecord(
            record_id=f"event-{event_id}",
            data_type=LiveDataType.SCHEDULED_EVENTS,
            content=content,
            source=self.provider_name,
            observed_at=observed_at,
            confidence=1.0,
            metadata={
                "tanggal": tanggal,
                "wilayah": wilayah,
            },
        )


class FleetStatusProvider:
    """
    Reads current fleet status from `st.session_state.fleet_per_wilayah`,
    populated by the Armada Management page (`armada.py`). Since
    `chatbot.py` and `armada.py` are pages of the same multi-page app,
    they share one `st.session_state` per browser session.
    """

    @property
    def provider_name(self) -> str:
        return "armada_session_state"

    @property
    def supported_types(self) -> tuple[LiveDataType, ...]:
        return (LiveDataType.FLEET_STATUS,)

    def fetch(
        self,
        query: LiveDataQuery,
    ) -> LiveDataSnapshot:
        fleet_per_wilayah = st.session_state.get(
            "fleet_per_wilayah",
            {},
        )

        if not fleet_per_wilayah:
            raise RuntimeError(
                "Data armada belum tersedia di sesi ini. "
                "Buka halaman Armada Management terlebih "
                "dahulu untuk memuat data."
            )

        records = tuple(
            self._build_record(
                wilayah=wilayah,
                data=data,
                observed_at=query.requested_at,
            )
            for wilayah, data in fleet_per_wilayah.items()
            if isinstance(data, dict)
        )

        if not records:
            raise RuntimeError(
                "Data armada di sesi ini tidak memiliki "
                "format yang valid."
            )

        return LiveDataSnapshot(
            query=query,
            records=records,
            fetched_at=query.requested_at,
            provider_name=self.provider_name,
            status=LiveDataStatus.AVAILABLE,
        )

    def _build_record(
        self,
        *,
        wilayah: str,
        data: dict,
        observed_at,
    ) -> LiveDataRecord:
        pool = str(
            data.get("pool", "-")
        )

        total_trucks = data.get(
            "total_trucks",
            0,
        )

        trucks_ready = data.get(
            "trucks_ready",
            0,
        )

        try:
            readiness_percent = round(
                (
                    float(trucks_ready)
                    / float(total_trucks)
                )
                * 100
            ) if total_trucks else 0
        except (TypeError, ValueError, ZeroDivisionError):
            readiness_percent = 0

        content = (
            f"Wilayah {wilayah} ({pool}): {trucks_ready} dari "
            f"{total_trucks} truk siap operasi "
            f"({readiness_percent}% readiness)."
        )

        return LiveDataRecord(
            record_id=f"fleet-{wilayah}",
            data_type=LiveDataType.FLEET_STATUS,
            content=content,
            source=self.provider_name,
            observed_at=observed_at,
            confidence=1.0,
            metadata={
                "wilayah": str(wilayah),
                "readiness_percent": readiness_percent,
            },
        )


__all__ = [
    "EventScheduleProvider",
    "FleetStatusProvider",
]
