from datetime import datetime, timezone

import streamlit as st

import event_store
from assistant.live_data.enums import LiveDataStatus, LiveDataType
from assistant.live_data.providers import (
    EventScheduleProvider,
    FleetStatusProvider,
)
from assistant.live_data.query import LiveDataQuery


def make_query(requested_types):
    return LiveDataQuery(
        question="Ada event apa bulan ini?",
        intent="general",
        requested_types=requested_types,
        requested_at=datetime.now(timezone.utc),
    )


# ==========================================================
# EventScheduleProvider
# ==========================================================


def test_event_provider_builds_records_from_event_store(
    monkeypatch,
):
    monkeypatch.setattr(
        event_store,
        "load_events",
        lambda: [
            {
                "id": "1",
                "nama": "Pekan Raya Jakarta",
                "tanggal": "2026-07-14",
                "jam": "10:00",
                "lokasi": "JIExpo Kemayoran",
                "wilayah": "Jakarta Utara",
                "pengunjung": 5000,
                "status": "scheduled",
            },
        ],
    )

    provider = EventScheduleProvider()

    snapshot = provider.fetch(
        make_query((LiveDataType.SCHEDULED_EVENTS,))
    )

    assert snapshot.status == LiveDataStatus.AVAILABLE
    assert len(snapshot.records) == 1

    record = snapshot.records[0]

    assert record.data_type == LiveDataType.SCHEDULED_EVENTS
    assert "Pekan Raya Jakarta" in record.content
    assert "2026-07-14" in record.content
    assert "Jakarta Utara" in record.content


def test_event_provider_returns_unavailable_when_no_events(
    monkeypatch,
):
    monkeypatch.setattr(
        event_store,
        "load_events",
        lambda: [],
    )

    provider = EventScheduleProvider()

    snapshot = provider.fetch(
        make_query((LiveDataType.SCHEDULED_EVENTS,))
    )

    assert snapshot.status == LiveDataStatus.UNAVAILABLE
    assert snapshot.records == ()
    assert snapshot.errors


def test_event_provider_caps_at_max_records(monkeypatch):
    monkeypatch.setattr(
        event_store,
        "load_events",
        lambda: [
            {
                "id": str(index),
                "nama": f"Event {index}",
                "tanggal": "2026-07-14",
                "jam": "10:00",
                "lokasi": "Lokasi",
                "wilayah": "Jakarta Barat",
                "pengunjung": 100,
                "status": "scheduled",
            }
            for index in range(50)
        ],
    )

    provider = EventScheduleProvider()

    snapshot = provider.fetch(
        make_query((LiveDataType.SCHEDULED_EVENTS,))
    )

    assert len(snapshot.records) == 20


# ==========================================================
# FleetStatusProvider
# ==========================================================


def test_fleet_provider_builds_one_record_per_wilayah():

    st.session_state["fleet_per_wilayah"] = {
        "Jakarta Barat": {
            "pool": "Pool Bambu Larangan",
            "total_trucks": 62,
            "trucks_ready": 50,
        },
        "Jakarta Timur": {
            "pool": "Pool Pinang Ranti",
            "total_trucks": 75,
            "trucks_ready": 60,
        },
    }

    provider = FleetStatusProvider()

    snapshot = provider.fetch(
        make_query((LiveDataType.FLEET_STATUS,))
    )

    assert snapshot.status == LiveDataStatus.AVAILABLE
    assert len(snapshot.records) == 2

    contents = [record.content for record in snapshot.records]

    assert any("Jakarta Barat" in content for content in contents)
    assert any("50 dari 62" in content for content in contents)


def test_fleet_provider_raises_when_session_state_empty():

    st.session_state["fleet_per_wilayah"] = {}

    provider = FleetStatusProvider()

    try:
        provider.fetch(
            make_query((LiveDataType.FLEET_STATUS,))
        )
        assert False, "expected RuntimeError"
    except RuntimeError as error:
        assert "belum tersedia" in str(error)
