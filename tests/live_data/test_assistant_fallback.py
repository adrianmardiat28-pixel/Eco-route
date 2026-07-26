from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest

from assistant.assistant import EcoRouteAssistant
from assistant.live_data.enums import LiveDataType
from assistant.reasoning_types import (
    ReasoningResult,
    ReasoningType,
)


UTC_PLUS_7 = timezone(
    timedelta(hours=7)
)


def dt() -> datetime:
    return datetime(
        2026,
        7,
        26,
        10,
        10,
        tzinfo=UTC_PLUS_7,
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
            answer="Jawaban lokal tetap tersedia.",
            reasoning_type=ReasoningType.GENERAL,
            confidence=0.8,
        )


class FailingManager:
    def __init__(
        self,
        error: Exception,
    ) -> None:
        self.error = error
        self.fetch_count = 0

    def fetch(self, query):
        self.fetch_count += 1
        raise self.error


class FailingContextBuilder:
    def build(self, snapshot):
        raise RuntimeError(
            "context builder failed"
        )


def patch_pipeline(
    monkeypatch,
    *,
    knowledges: list[dict] | None = None,
) -> None:
    monkeypatch.setattr(
        "assistant.assistant.retrieve",
        lambda question: {
            "knowledges": (
                knowledges
                if knowledges is not None
                else []
            ),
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
            "confidence": 0.8,
            "reasons": [],
        },
    )


def test_manager_failure_still_calls_reasoner(
    monkeypatch,
) -> None:
    reasoner = CapturingReasoner()
    manager = FailingManager(
        RuntimeError("provider network failure")
    )

    assistant = EcoRouteAssistant(
        expert_reasoner=reasoner,
        live_data_manager=manager,
        clock=dt,
    )

    patch_pipeline(monkeypatch)

    result = assistant.ask(
        "Bagaimana kondisi armada?",
        live_data_types=(
            LiveDataType.FLEET_STATUS,
        ),
        location_id="DEPOT-001",
    )

    assert manager.fetch_count == 1
    assert reasoner.context is not None
    assert result["answer_mode"] != "error"


def test_manager_failure_builds_unavailable_context(
    monkeypatch,
) -> None:
    reasoner = CapturingReasoner()

    assistant = EcoRouteAssistant(
        expert_reasoner=reasoner,
        live_data_manager=FailingManager(
            TimeoutError("provider timeout")
        ),
        clock=dt,
    )

    patch_pipeline(monkeypatch)

    assistant.ask(
        "Bagaimana kondisi armada?",
        live_data_types=(
            LiveDataType.FLEET_STATUS,
        ),
        location_id="DEPOT-001",
    )

    live_data = reasoner.context.live_data

    assert live_data["records"] == []
    assert (
        live_data["metadata"]["status"]
        == "unavailable"
    )
    assert any(
        "provider timeout" in error
        for error
        in live_data["metadata"]["errors"]
    )


def test_fallback_preserves_query_metadata(
    monkeypatch,
) -> None:
    reasoner = CapturingReasoner()

    assistant = EcoRouteAssistant(
        expert_reasoner=reasoner,
        live_data_manager=FailingManager(
            RuntimeError("offline")
        ),
        clock=dt,
    )

    patch_pipeline(monkeypatch)

    assistant.ask(
        "Bagaimana kondisi armada?",
        live_data_types=(
            LiveDataType.FLEET_STATUS,
        ),
        location_id="DEPOT-001",
    )

    metadata = (
        reasoner.context
        .live_data["metadata"]
    )

    assert metadata["query"] == {
        "conversation_id": None,
        "location_id": "DEPOT-001",
        "requested_types": [
            "fleet_status",
        ],
    }

    assert metadata["fetched_at"] == (
        "2026-07-26T10:10:00+07:00"
    )


def test_knowledge_remains_available_when_live_data_fails(
    monkeypatch,
) -> None:
    reasoner = CapturingReasoner()

    assistant = EcoRouteAssistant(
        expert_reasoner=reasoner,
        live_data_manager=FailingManager(
            RuntimeError("offline")
        ),
        clock=dt,
    )

    patch_pipeline(
        monkeypatch,
        knowledges=[
            {
                "content": (
                    "Pemantauan armada membantu "
                    "efisiensi operasional."
                ),
                "source": "knowledge_base",
            }
        ],
    )

    assistant.ask(
        "Bagaimana kondisi armada?",
        live_data_types=(
            LiveDataType.FLEET_STATUS,
        ),
    )

    assert reasoner.context.knowledges == [
        {
            "content": (
                "Pemantauan armada membantu "
                "efisiensi operasional."
            ),
            "source": "knowledge_base",
        }
    ]


def test_context_builder_failure_uses_fallback(
    monkeypatch,
) -> None:
    reasoner = CapturingReasoner()

    class SuccessfulManager:
        def fetch(self, query):
            return object()

    assistant = EcoRouteAssistant(
        expert_reasoner=reasoner,
        live_data_manager=SuccessfulManager(),
        live_data_context_builder=(
            FailingContextBuilder()
        ),
        clock=dt,
    )

    patch_pipeline(monkeypatch)

    assistant.ask(
        "Bagaimana kondisi armada?",
        live_data_types=(
            LiveDataType.FLEET_STATUS,
        ),
    )

    assert reasoner.context is not None
    assert (
        reasoner.context.live_data[
            "metadata"
        ]["status"]
        == "unavailable"
    )

    assert any(
        "context builder failed" in error
        for error
        in reasoner.context.live_data[
            "metadata"
        ]["errors"]
    )


def test_invalid_public_input_still_raises() -> None:
    assistant = EcoRouteAssistant(
        live_data_manager=FailingManager(
            RuntimeError("offline")
        ),
        clock=dt,
    )

    with pytest.raises(
        TypeError,
        match="live_data_types must be a tuple",
    ):
        assistant.ask(
            "Bagaimana kondisi armada?",
            live_data_types=[
                LiveDataType.FLEET_STATUS,
            ],
        )