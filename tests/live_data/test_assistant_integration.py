from __future__ import annotations

from copy import deepcopy
from datetime import datetime, timedelta, timezone

import pytest
import event_store

from assistant.live_data.providers import (
    WasteVolumePredictionProvider,
)
from assistant.assistant import EcoRouteAssistant
from assistant.live_data.context_builder import (
    LiveDataContextBuilder,
)
from assistant.live_data.enums import (
    LiveDataType,
)
from assistant.live_data.freshness import (
    FreshnessPolicy,
)
from assistant.live_data.in_memory import (
    InMemoryLiveDataProvider,
)
from assistant.live_data.manager import (
    LiveDataManager,
)
from assistant.live_data.models import (
    LiveDataRecord,
)
from assistant.reasoning_types import (
    ReasoningResult,
    ReasoningType,
)


UTC_PLUS_7 = timezone(
    timedelta(hours=7)
)

class CapturingReasoner:
    def __init__(self) -> None:
        self.context = None

    def reason(
        self,
        context,
    ) -> ReasoningResult:
        self.context = context

        return ReasoningResult(
            answer="Kondisi armada tersedia.",
            reasoning_type=(
                ReasoningType.GENERAL
            ),
            confidence=0.9,
        )
    
def dt(
    minute: int = 10,
) -> datetime:
    return datetime(
        2026,
        7,
        26,
        10,
        minute,
        tzinfo=UTC_PLUS_7,
    )


def make_manager(
    *,
    records: tuple[
        LiveDataRecord,
        ...,
    ] = (),
) -> LiveDataManager:
    provider = InMemoryLiveDataProvider(
        provider_name="fleet_monitor",
        supported_types=(
            LiveDataType.FLEET_STATUS,
        ),
        records=records,
    )

    return LiveDataManager(
        providers=(provider,),
        freshness_policy=FreshnessPolicy(),
    )


def make_record() -> LiveDataRecord:
    return LiveDataRecord(
        record_id="LIVE-001",
        data_type=LiveDataType.FLEET_STATUS,
        content="Tiga kendaraan sedang aktif.",
        source="fleet_monitor",
        observed_at=dt(7),
        confidence=0.95,
        metadata={
            "active_vehicle_count": 3,
        },
    )


def test_assistant_without_live_data_dependencies() -> None:
    assistant = EcoRouteAssistant()

    assert assistant.live_data_manager is None
    assert (
        assistant.live_data_context_builder
        is None
    )
    assert assistant.live_data_enabled is False


def test_live_data_builder_requires_manager() -> None:
    with pytest.raises(
        ValueError,
        match=(
            "live_data_context_builder requires "
            "live_data_manager"
        ),
    ):
        EcoRouteAssistant(
            live_data_context_builder=(
                LiveDataContextBuilder()
            ),
        )


def test_manager_creates_default_context_builder() -> None:
    manager = make_manager()

    assistant = EcoRouteAssistant(
        live_data_manager=manager,
    )

    assert assistant.live_data_manager is manager

    assert isinstance(
        assistant.live_data_context_builder,
        LiveDataContextBuilder,
    )

    assert assistant.live_data_enabled is True


def test_explicit_live_data_builder_is_preserved() -> None:
    manager = make_manager()
    builder = LiveDataContextBuilder()

    assistant = EcoRouteAssistant(
        live_data_manager=manager,
        live_data_context_builder=builder,
    )

    assert (
        assistant.live_data_context_builder
        is builder
    )


def test_empty_live_data_types_returns_empty_context() -> None:
    assistant = EcoRouteAssistant(
        live_data_manager=make_manager(),
        clock=lambda: dt(10),
    )

    result = (
        assistant._prepare_live_data_context(
            question="Bagaimana kondisi armada?",
            intent="fleet_status",
            live_data_types=(),
            conversation_id="CONVERSATION-001",
            location_id="DEPOT-001",
        )
    )

    assert result == {}


def test_requested_types_require_manager() -> None:
    assistant = EcoRouteAssistant(
        clock=lambda: dt(10),
    )

    with pytest.raises(
        ValueError,
        match=(
            "live_data_types require "
            "live_data_manager"
        ),
    ):
        assistant._prepare_live_data_context(
            question="Bagaimana kondisi armada?",
            intent="fleet_status",
            live_data_types=(
                LiveDataType.FLEET_STATUS,
            ),
            conversation_id=None,
            location_id=None,
        )


def test_live_data_types_must_be_tuple() -> None:
    assistant = EcoRouteAssistant(
        live_data_manager=make_manager(),
    )

    with pytest.raises(
        TypeError,
        match="live_data_types must be a tuple",
    ):
        assistant._prepare_live_data_context(
            question="Bagaimana kondisi armada?",
            intent="fleet_status",
            live_data_types=[
                LiveDataType.FLEET_STATUS,
            ],
            conversation_id=None,
            location_id=None,
        )


def test_live_data_types_must_contain_enum_values() -> None:
    assistant = EcoRouteAssistant(
        live_data_manager=make_manager(),
    )

    with pytest.raises(
        TypeError,
        match=(
            "live_data_types must contain "
            "LiveDataType values"
        ),
    ):
        assistant._prepare_live_data_context(
            question="Bagaimana kondisi armada?",
            intent="fleet_status",
            live_data_types=(
                "fleet_status",
            ),
            conversation_id=None,
            location_id=None,
        )


def test_live_data_types_reject_duplicates() -> None:
    assistant = EcoRouteAssistant(
        live_data_manager=make_manager(),
    )

    with pytest.raises(
        ValueError,
        match=(
            "live_data_types must not "
            "contain duplicates"
        ),
    ):
        assistant._prepare_live_data_context(
            question="Bagaimana kondisi armada?",
            intent="fleet_status",
            live_data_types=(
                LiveDataType.FLEET_STATUS,
                LiveDataType.FLEET_STATUS,
            ),
            conversation_id=None,
            location_id=None,
        )


def test_prepare_live_data_context() -> None:
    assistant = EcoRouteAssistant(
        live_data_manager=make_manager(
            records=(
                make_record(),
            )
        ),
        clock=lambda: dt(10),
    )

    result = (
        assistant._prepare_live_data_context(
            question="Bagaimana kondisi armada?",
            intent="fleet_status",
            live_data_types=(
                LiveDataType.FLEET_STATUS,
            ),
            conversation_id="CONVERSATION-001",
            location_id="DEPOT-001",
        )
    )

    assert len(result["records"]) == 1

    assert result["records"][0][
        "record_id"
    ] == "LIVE-001"

    assert result["records"][0][
        "source"
    ] == "fleet_monitor"

    assert result["metadata"][
        "status"
    ] == "available"

    assert result["metadata"][
        "query"
    ] == {
        "conversation_id": (
            "CONVERSATION-001"
        ),
        "location_id": "DEPOT-001",
        "requested_types": [
            "fleet_status",
        ],
    }

    assert result["metadata"][
        "fetched_at"
    ] == "2026-07-26T10:10:00+07:00"


def test_unavailable_snapshot_preserves_metadata() -> None:
    assistant = EcoRouteAssistant(
        live_data_manager=make_manager(),
        clock=lambda: dt(10),
    )

    result = (
        assistant._prepare_live_data_context(
            question="Bagaimana kondisi armada?",
            intent="fleet_status",
            live_data_types=(
                LiveDataType.FLEET_STATUS,
            ),
            conversation_id=None,
            location_id=None,
        )
    )

    assert result["records"] == []

    assert result["metadata"][
        "status"
    ] == "unavailable"

    assert result["metadata"]["errors"]


def test_reasoning_context_receives_defensive_copy() -> None:
    assistant = EcoRouteAssistant()

    live_data = {
        "records": [
            {
                "record_id": "LIVE-001",
                "content": "Armada aktif.",
            }
        ],
        "metadata": {
            "status": "available",
        },
    }

    context = (
        assistant._build_reasoning_context(
            question="Bagaimana kondisi armada?",
            intent="fleet_status",
            knowledges=[],
            ranking=[],
            recommendations=[],
            risks=[],
            live_data=live_data,
        )
    )

    live_data["records"][0][
        "content"
    ] = "Diubah dari luar."

    live_data["metadata"][
        "status"
    ] = "modified"

    assert context.live_data[
        "records"
    ][0]["content"] == "Armada aktif."

    assert context.live_data[
        "metadata"
    ]["status"] == "available"

def test_ask_without_live_data_types_keeps_empty_context(
    monkeypatch,
) -> None:
    reasoner = CapturingReasoner()

    assistant = EcoRouteAssistant(
        expert_reasoner=reasoner,
        live_data_manager=make_manager(
            records=(
                make_record(),
            )
        ),
        clock=lambda: dt(10),
    )

    monkeypatch.setattr(
        "assistant.assistant.retrieve",
        lambda question: {
            "knowledges": [],
            "intent": "fleet_status",
            "ranking": [],
        },
    )

    monkeypatch.setattr(
        "assistant.assistant.build_recommendations",
        lambda **kwargs: {
            "recommendations": [],
            "risks": [],
        },
    )

    monkeypatch.setattr(
        "assistant.assistant."
        "evaluate_knowledge_sufficiency",
        lambda **kwargs: {
            "decision": "local",
            "reasons": [],
        },
    )

    assistant.ask(
        "Bagaimana kondisi armada?"
    )

    assert reasoner.context is not None
    assert reasoner.context.live_data == {}

def test_ask_passes_live_data_to_reasoning_context(
    monkeypatch,
) -> None:
    reasoner = CapturingReasoner()

    assistant = EcoRouteAssistant(
        expert_reasoner=reasoner,
        live_data_manager=make_manager(
            records=(
                make_record(),
            )
        ),
        clock=lambda: dt(10),
    )

    monkeypatch.setattr(
        "assistant.assistant.retrieve",
        lambda question: {
            "knowledges": [],
            "intent": "fleet_status",
            "ranking": [],
        },
    )

    monkeypatch.setattr(
        "assistant.assistant.build_recommendations",
        lambda **kwargs: {
            "recommendations": [],
            "risks": [],
        },
    )

    monkeypatch.setattr(
        "assistant.assistant."
        "evaluate_knowledge_sufficiency",
        lambda **kwargs: {
            "decision": "local",
            "reasons": [],
        },
    )

    assistant.ask(
        "Bagaimana kondisi armada?",
        live_data_types=(
            LiveDataType.FLEET_STATUS,
        ),
        location_id="DEPOT-001",
    )

    assert reasoner.context is not None

    assert len(
        reasoner.context.live_data[
            "records"
        ]
    ) == 1

    assert reasoner.context.live_data[
        "records"
    ][0]["record_id"] == "LIVE-001"

    assert reasoner.context.live_data[
        "metadata"
    ]["status"] == "available"

    assert reasoner.context.live_data[
        "metadata"
    ]["query"]["location_id"] == (
        "DEPOT-001"
    )
def test_ask_rejects_live_data_types_without_manager(
    monkeypatch,
) -> None:
    assistant = EcoRouteAssistant(
        clock=lambda: dt(10),
    )

    monkeypatch.setattr(
        "assistant.assistant.retrieve",
        lambda question: {
            "knowledges": [],
            "intent": "fleet_status",
            "ranking": [],
        },
    )

    monkeypatch.setattr(
        "assistant.assistant.build_recommendations",
        lambda **kwargs: {
            "recommendations": [],
            "risks": [],
        },
    )

    with pytest.raises(
        ValueError,
        match=(
            "live_data_types require "
            "live_data_manager"
        ),
    ):
        assistant.ask(
            "Bagaimana kondisi armada?",
            live_data_types=(
                LiveDataType.FLEET_STATUS,
            ),
        )

def test_empty_question_does_not_fetch_live_data() -> None:
    assistant = EcoRouteAssistant(
        live_data_manager=make_manager(
            records=(
                make_record(),
            )
        ),
        clock=lambda: dt(10),
    )

    result = assistant.ask(
        "   ",
        live_data_types=(
            LiveDataType.FLEET_STATUS,
        ),
    )

    assert result["answer_mode"] == "empty"

def test_reasoning_context_defaults_to_empty_live_data() -> None:
    assistant = EcoRouteAssistant()

    context = (
        assistant._build_reasoning_context(
            question="Apa itu EcoRoute AI?",
            intent="definition",
            knowledges=[],
            ranking=[],
            recommendations=[],
            risks=[],
        )
    )

    assert context.live_data == {}

def test_live_data_content_reaches_llm_prompt(
    monkeypatch,
) -> None:
    """
    Live data must reach the Groq prompt directly, not only via
    evidence relevance scoring (which can drop it for vague
    questions that share no keywords with the record content).
    """

    reasoner = CapturingReasoner()

    assistant = EcoRouteAssistant(
        expert_reasoner=reasoner,
        live_data_manager=make_manager(
            records=(
                make_record(),
            )
        ),
        clock=lambda: dt(10),
    )

    monkeypatch.setattr(
        "assistant.assistant.retrieve",
        lambda question: {
            "knowledges": [],
            "intent": "fleet_status",
            "ranking": [],
        },
    )

    monkeypatch.setattr(
        "assistant.assistant.build_recommendations",
        lambda **kwargs: {
            "recommendations": [],
            "risks": [],
        },
    )

    captured_prompts = []

    def fake_generate_response(prompt):
        captured_prompts.append(prompt)
        return "Jawaban dari Groq."

    monkeypatch.setattr(
        "assistant.assistant.generate_response",
        fake_generate_response,
    )

    assistant.ask(
        "Bagaimana kondisi armada saat ini?",
        live_data_types=(
            LiveDataType.FLEET_STATUS,
        ),
    )

    assert len(captured_prompts) == 1
    assert (
        "Tiga kendaraan sedang aktif."
        in captured_prompts[0]
    )
    assert "DATA LIVE OPERASIONAL" in captured_prompts[0]

def test_waste_prediction_reaches_reasoning_context(
    monkeypatch,
) -> None:
    reasoner = CapturingReasoner()

    monkeypatch.setattr(
        event_store,
        "events_by_date",
        lambda tanggal: [],
    )

    monkeypatch.setattr(
        "assistant.live_data.providers."
        "predict_waste_volume",
        lambda input_data, model_type="ensemble": {
            "predicted_volume_kg": 112600.0,
            "predicted_volume_tons": 112.6,
            "is_anomaly_input": False,
            "model_used": model_type,
        },
    )

    manager = LiveDataManager(
        providers=(
            WasteVolumePredictionProvider(),
        ),
        freshness_policy=FreshnessPolicy(),
    )

    assistant = EcoRouteAssistant(
        expert_reasoner=reasoner,
        live_data_manager=manager,
        clock=lambda: dt(10),
    )

    monkeypatch.setattr(
        "assistant.assistant.retrieve",
        lambda question: {
            "knowledges": [],
            "intent": "prediction",
            "ranking": [],
        },
    )

    monkeypatch.setattr(
        "assistant.assistant.build_recommendations",
        lambda **kwargs: {
            "recommendations": [],
            "risks": [],
        },
    )

    monkeypatch.setattr(
        "assistant.assistant."
        "evaluate_knowledge_sufficiency",
        lambda **kwargs: {
            "decision": "local",
            "reasons": [],
        },
    )

    assistant.ask(
        (
            "Prediksi volume sampah "
            "Jakarta Selatan besok."
        ),
        live_data_types=(
            LiveDataType.WASTE_VOLUME,
        ),
    )

    assert reasoner.context is not None

    records = reasoner.context.live_data[
        "records"
    ]

    assert len(records) == 1
    assert records[0]["data_type"] == (
        "waste_volume"
    )
    assert "112.6" in records[0]["content"]
    assert "Jakarta Selatan" in (
        records[0]["content"]
    )