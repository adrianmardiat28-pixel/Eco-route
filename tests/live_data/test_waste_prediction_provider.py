from datetime import datetime, timezone

import event_store
import streamlit as st

from assistant.live_data.enums import (
    LiveDataStatus,
    LiveDataType,
)
from assistant.live_data.providers import (
    WasteVolumePredictionProvider,
)
from assistant.live_data.query import (
    LiveDataQuery,
)


def make_query(
    question: str = (
        "Prediksi volume sampah Jakarta Selatan besok."
    ),
) -> LiveDataQuery:
    return LiveDataQuery(
        question=question,
        intent="prediction",
        requested_types=(
            LiveDataType.WASTE_VOLUME,
        ),
        requested_at=datetime(
            2026,
            7,
            27,
            12,
            0,
            tzinfo=timezone.utc,
        ),
    )


def test_prediction_provider_supports_waste_volume():
    provider = WasteVolumePredictionProvider()

    assert provider.supported_types == (
        LiveDataType.WASTE_VOLUME,
    )


def test_prediction_provider_builds_available_snapshot(
    monkeypatch,
):
    monkeypatch.setattr(
        event_store,
        "events_by_date",
        lambda tanggal: [],
    )

    monkeypatch.setattr(
        "assistant.live_data.providers.predict_waste_volume",
        lambda input_data, model_type="ensemble": {
            "predicted_volume_kg": 112600.0,
            "predicted_volume_tons": 112.6,
            "is_anomaly_input": False,
            "model_used": model_type,
        },
    )

    provider = WasteVolumePredictionProvider()

    snapshot = provider.fetch(make_query())

    assert snapshot.status == LiveDataStatus.AVAILABLE
    assert len(snapshot.records) == 1

    record = snapshot.records[0]

    assert record.data_type == LiveDataType.WASTE_VOLUME
    assert "Jakarta Selatan" in record.content
    assert "112.6" in record.content
    assert "ensemble" in record.content


def test_prediction_provider_passes_correct_model_features(
    monkeypatch,
):
    captured_input = {}

    monkeypatch.setattr(
        event_store,
        "events_by_date",
        lambda tanggal: [],
    )

    def fake_predict(
        input_data,
        model_type="ensemble",
    ):
        captured_input.update(input_data)

        return {
            "predicted_volume_kg": 100000.0,
            "predicted_volume_tons": 100.0,
            "is_anomaly_input": False,
            "model_used": model_type,
        }

    monkeypatch.setattr(
        "assistant.live_data.providers.predict_waste_volume",
        fake_predict,
    )

    provider = WasteVolumePredictionProvider()

    provider.fetch(make_query())

    assert captured_input["kota_adm"] == (
        "Jakarta Selatan"
    )
    assert captured_input["day_of_week"] == 1
    assert captured_input["month"] == 7
    assert captured_input["is_weekend"] == 0
    assert captured_input["has_event"] == 0
    assert captured_input["event_visitors"] == 0


def test_prediction_provider_uses_event_visitors(
    monkeypatch,
):
    captured_input = {}

    monkeypatch.setattr(
        event_store,
        "events_by_date",
        lambda tanggal: [
            {
                "wilayah": "Jakarta Selatan",
                "pengunjung": 10000,
            },
            {
                "wilayah": "Jakarta Selatan",
                "pengunjung": 5000,
            },
            {
                "wilayah": "Jakarta Barat",
                "pengunjung": 9000,
            },
        ],
    )

    def fake_predict(
        input_data,
        model_type="ensemble",
    ):
        captured_input.update(input_data)

        return {
            "predicted_volume_kg": 120000.0,
            "predicted_volume_tons": 120.0,
            "is_anomaly_input": False,
            "model_used": model_type,
        }

    monkeypatch.setattr(
        "assistant.live_data.providers.predict_waste_volume",
        fake_predict,
    )

    provider = WasteVolumePredictionProvider()

    provider.fetch(make_query())

    assert captured_input["has_event"] == 1
    assert captured_input["event_visitors"] == 15000


def test_prediction_provider_mentions_weather_assumption(
    monkeypatch,
):
    monkeypatch.setattr(
        event_store,
        "events_by_date",
        lambda tanggal: [],
    )

    monkeypatch.setattr(
        "assistant.live_data.providers.predict_waste_volume",
        lambda input_data, model_type="ensemble": {
            "predicted_volume_kg": 100000.0,
            "predicted_volume_tons": 100.0,
            "is_anomaly_input": False,
            "model_used": model_type,
        },
    )

    provider = WasteVolumePredictionProvider()

    snapshot = provider.fetch(make_query())

    assert "asumsi cuaca" in (
        snapshot.records[0].content.lower()
    )


def test_prediction_provider_raises_for_unknown_region():
    provider = WasteVolumePredictionProvider()

    try:
        provider.fetch(
            make_query(
                "Prediksi volume sampah Bandung besok."
            )
        )
        assert False, "expected ValueError"
    except ValueError as error:
        assert "wilayah" in str(error).lower()

def test_prediction_provider_includes_fleet_requirement(
    monkeypatch,
):
    st.session_state["fleet_per_wilayah"] = {
        "Jakarta Selatan": {
            "total_trucks": 50,
            "trucks_ready": 45,
            "capacity_per_truck": 8.0,
        },
    }

    monkeypatch.setattr(
        event_store,
        "events_by_date",
        lambda tanggal: [],
    )

    monkeypatch.setattr(
        "assistant.live_data.providers.predict_waste_volume",
        lambda input_data, model_type="ensemble": {
            "predicted_volume_kg": 286460.0,
            "predicted_volume_tons": 286.46,
            "is_anomaly_input": False,
            "model_used": model_type,
        },
    )

    provider = WasteVolumePredictionProvider()

    snapshot = provider.fetch(make_query())

    record = snapshot.records[0]

    assert "36 truk" in record.content
    assert "45 truk siap" in record.content
    assert "surplus 9 truk" in record.content

    assert record.metadata["required_trucks"] == 36
    assert record.metadata["ready_trucks"] == 45
    assert record.metadata["shortage"] == 0
    assert record.metadata["surplus"] == 9
    assert record.metadata["is_sufficient"] is True