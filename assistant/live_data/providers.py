"""
providers.py

Production `LiveDataProvider` implementations that read real
application data (the event schedule database and the Armada
Management session state) instead of pre-supplied test records.
"""

from __future__ import annotations

from typing import Any

import streamlit as st
from datetime import timedelta

from Model.src.inference import predict_waste_volume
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
from assistant.live_data.fleet_requirement import (
    FleetRequirementCalculator,
)



MAX_EVENT_RECORDS = 20

PREDICTION_REGION_CONFIG = {
    "Jakarta Pusat": {
        "zone": "urban",
        "population_density": 22000,
    },
    "Jakarta Selatan": {
        "zone": "urban",
        "population_density": 17550,
    },
    "Jakarta Timur": {
        "zone": "suburban",
        "population_density": 18000,
    },
    "Jakarta Barat": {
        "zone": "komersial",
        "population_density": 19000,
    },
    "Jakarta Utara": {
        "zone": "industri",
        "population_density": 13500,
    },
    "Kepulauan Seribu": {
        "zone": "wisata",
        "population_density": 450,
    },
}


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


class WasteVolumePredictionProvider:
    """
    Menjalankan model prediksi volume sampah berdasarkan
    wilayah, tanggal, event, dan asumsi cuaca terkontrol.
    """

    @property
    def provider_name(self) -> str:
        return "waste_prediction_model"

    @property
    def supported_types(self) -> tuple[LiveDataType, ...]:
        return (LiveDataType.WASTE_VOLUME,)

    def fetch(
        self,
        query: LiveDataQuery,
    ) -> LiveDataSnapshot:
        wilayah = self._extract_region(
            query.question
        )

        prediction_date = self._extract_date(
            question=query.question,
            requested_at=query.requested_at,
        )

        events = event_store.events_by_date(
            prediction_date.isoformat()
        )

        matching_events = [
            event
            for event in events
            if str(
                event.get("wilayah", "")
            ).strip() == wilayah
        ]

        event_visitors = sum(
            self._safe_int(
                event.get("pengunjung", 0)
            )
            for event in matching_events
        )

        config = PREDICTION_REGION_CONFIG[
            wilayah
        ]

        month = prediction_date.month

        input_data = {
            "kota_adm": wilayah,
            "zone": config["zone"],
            "population_density": (
                config["population_density"]
            ),
            "day_of_week": (
                prediction_date.weekday()
            ),
            "month": month,
            "is_weekend": int(
                prediction_date.weekday() >= 5
            ),
            "season": (
                "Hujan"
                if month in (11, 12, 1, 2, 3)
                else "Kemarau"
            ),
            "weather": "Cerah",
            "temperature_c": 30.5,
            "humidity_pct": 73.6,
            "rainfall_mm": 6.1,
            "has_event": int(
                event_visitors > 0
            ),
            "event_visitors": event_visitors,
        }

        prediction = predict_waste_volume(
            input_data,
            model_type="ensemble",
        )

        predicted_tons = float(
            prediction[
                "predicted_volume_tons"
            ]
        )

        model_used = str(
            prediction.get(
                "model_used",
                "ensemble",
            )
        )

        is_anomaly = bool(
            prediction.get(
                "is_anomaly_input",
                False,
            )
        )
        fleet_data = st.session_state.get(
            "fleet_per_wilayah",
            {},
        ).get(
            wilayah,
            {},
        )

        ready_trucks = int(
            fleet_data.get(
                "trucks_ready",
                0,
            )
        )

        capacity_per_truck = float(
            fleet_data.get(
                "capacity_per_truck",
                8.0,
            )
        )

        fleet_requirement = (
            FleetRequirementCalculator().calculate(
                predicted_volume_tons=predicted_tons,
                capacity_per_truck_tons=(
                    capacity_per_truck
                ),
                ready_trucks=ready_trucks,
                trips_per_truck=1,
            )
        )

        if fleet_requirement["is_sufficient"]:
            fleet_summary = (
                f"Armada mencukupi dengan surplus "
                f"{fleet_requirement['surplus']} truk."
            )
        else:
            fleet_summary = (
                f"Armada belum mencukupi dengan kekurangan "
                f"{fleet_requirement['shortage']} truk."
            )

        content = (
            f"Prediksi volume sampah {wilayah} "
            f"untuk {prediction_date.isoformat()} "
            f"adalah {predicted_tons} ton "
            f"menggunakan model {model_used}. "
            f"Dengan kapasitas {capacity_per_truck} ton "
            f"per truk dan asumsi satu ritase, "
            f"dibutuhkan {fleet_requirement['required_trucks']} "
            f"truk. "
            f"Tersedia {fleet_requirement['ready_trucks']} "
            f"truk siap operasi. "
            f"{fleet_summary} "
            f"Prediksi menggunakan asumsi cuaca "
            f"terkontrol. "
            f"Input model "
            f"{'terdeteksi' if is_anomaly else 'tidak terdeteksi'} "
            f"sebagai anomali."
        )

        record = LiveDataRecord(
            record_id=(
                "waste-prediction-"
                f"{wilayah.lower().replace(' ', '-')}-"
                f"{prediction_date.isoformat()}"
            ),
            data_type=LiveDataType.WASTE_VOLUME,
            content=content,
            source=self.provider_name,
            observed_at=query.requested_at,
            confidence=0.85,
            metadata={
                "wilayah": wilayah,
                "prediction_date": prediction_date.isoformat(),
                "predicted_volume_tons": predicted_tons,
                "model_used": model_used,
                "is_anomaly_input": is_anomaly,
                "weather_source": "controlled_default",
                "has_event": int(event_visitors > 0),
                "event_visitors": event_visitors,

                "capacity_per_truck_tons": capacity_per_truck,
                "trips_per_truck": 1,
                "required_trucks": fleet_requirement["required_trucks"],
                "ready_trucks": fleet_requirement["ready_trucks"],
                "shortage": fleet_requirement["shortage"],
                "surplus": fleet_requirement["surplus"],
                "is_sufficient": fleet_requirement["is_sufficient"],
                },
            )
        return LiveDataSnapshot(
            query=query,
            records=(record,),
            fetched_at=query.requested_at,
            provider_name=self.provider_name,
            status=LiveDataStatus.AVAILABLE,
        )

    def _extract_region(
        self,
        question: str,
    ) -> str:
        normalized = question.lower()

        for wilayah in (
            PREDICTION_REGION_CONFIG
        ):
            if wilayah.lower() in normalized:
                return wilayah

        raise ValueError(
            "Wilayah prediksi tidak ditemukan "
            "dalam pertanyaan."
        )

    def _extract_date(
        self,
        *,
        question: str,
        requested_at,
    ):
        normalized = question.lower()

        if "besok" in normalized:
            return (
                requested_at.date()
                + timedelta(days=1)
            )

        return requested_at.date()

    def _safe_int(
        self,
        value: Any,
    ) -> int:
        try:
            return max(
                0,
                int(value or 0),
            )
        except (TypeError, ValueError):
            return 0

__all__ = [
    "EventScheduleProvider",
    "FleetStatusProvider",
    "WasteVolumePredictionProvider",
]
