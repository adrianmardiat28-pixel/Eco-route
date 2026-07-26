from __future__ import annotations

from datetime import datetime, timedelta, timezone

from assistant.assistant import EcoRouteAssistant
from assistant.expert_reasoner import ExpertReasoner
from assistant.live_data.enums import (
    LiveDataStatus,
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
from assistant.live_data.query import (
    LiveDataQuery,
)


UTC_PLUS_7 = timezone(
    timedelta(hours=7)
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


def patch_local_pipeline(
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
            "confidence": 0.9,
            "reasons": [],
        },
    )


def make_record(
    *,
    record_id: str,
    data_type: LiveDataType,
    source: str,
    observed_at: datetime,
    content: str,
) -> LiveDataRecord:
    return LiveDataRecord(
        record_id=record_id,
        data_type=data_type,
        content=content,
        source=source,
        observed_at=observed_at,
        confidence=0.95,
        metadata={
            "test_marker": record_id,
        },
    )


def make_manager(
    *providers,
) -> LiveDataManager:
    return LiveDataManager(
        providers=tuple(providers),
        freshness_policy=FreshnessPolicy(),
    )


class FailingProvider:
    def __init__(
        self,
        *,
        provider_name: str,
        supported_types: tuple[
            LiveDataType,
            ...,
        ],
        error: Exception,
    ) -> None:
        self._provider_name = provider_name
        self._supported_types = supported_types
        self._error = error
        self.fetch_count = 0

    @property
    def provider_name(self) -> str:
        return self._provider_name

    @property
    def supported_types(
        self,
    ) -> tuple[LiveDataType, ...]:
        return self._supported_types

    def fetch(
        self,
        query: LiveDataQuery,
    ):
        self.fetch_count += 1
        raise self._error


class CountingProvider(
    InMemoryLiveDataProvider
):
    def __init__(self, **kwargs) -> None:
        super().__init__(**kwargs)
        self.fetch_count = 0

    def fetch(
        self,
        query: LiveDataQuery,
    ):
        self.fetch_count += 1
        return super().fetch(query)


def test_available_record_reaches_evidence_pipeline(
    monkeypatch,
) -> None:
    patch_local_pipeline(monkeypatch)

    provider = InMemoryLiveDataProvider(
        provider_name="fleet_monitor",
        supported_types=(
            LiveDataType.FLEET_STATUS,
        ),
        records=(
            make_record(
                record_id="FLEET-001",
                data_type=(
                    LiveDataType.FLEET_STATUS
                ),
                source="fleet_monitor",
                observed_at=dt(8),
                content=(
                    "Kondisi armada saat ini:"
                    "Tiga kendaraan sedang aktif."
                ),
            ),
        ),
    )

    reasoner = ExpertReasoner()

    assistant = EcoRouteAssistant(
        expert_reasoner=reasoner,
        live_data_manager=make_manager(
            provider
        ),
        clock=lambda: dt(10),
    )

    response = assistant.ask(
        "Bagaimana kondisi armada?",
        live_data_types=(
            LiveDataType.FLEET_STATUS,
        ),
        location_id="DEPOT-001",
    )

    assert response["answer_mode"] == (
        "expert_reasoning"
    )

    trace = reasoner.last_trace

    assert trace is not None

    live_items = [
        item
        for item in trace.evidence.items
        if item.source == "fleet_monitor"
    ]

    assert len(live_items) == 1
    assert live_items[0].content == (
        "Kondisi armada saat ini:"
        "Tiga kendaraan sedang aktif."
    )

    assert live_items[0].metadata[
        "freshness"
    ]["value"] == "fresh"

    assert live_items[0].metadata[
        "freshness"
    ]["value"] == "fresh"


def test_stale_record_remains_available_as_evidence(
    monkeypatch,
) -> None:
    patch_local_pipeline(monkeypatch)

    provider = InMemoryLiveDataProvider(
        provider_name="fleet_monitor",
        supported_types=(
            LiveDataType.FLEET_STATUS,
        ),
        records=(
            make_record(
                record_id="FLEET-STALE",
                data_type=(
                    LiveDataType.FLEET_STATUS
                ),
                source="fleet_monitor",
                observed_at=dt(0),
                content=(
                    "Data armada terakhir diterima "
                    "sepuluh menit lalu."
                ),
            ),
        ),
    )

    reasoner = ExpertReasoner()

    assistant = EcoRouteAssistant(
        expert_reasoner=reasoner,
        live_data_manager=make_manager(
            provider
        ),
        clock=lambda: dt(10),
    )

    assistant.ask(
        "Bagaimana kondisi armada?",
        live_data_types=(
            LiveDataType.FLEET_STATUS,
        ),
    )

    assert reasoner.last_trace is not None

    live_item = next(
        item
        for item
        in reasoner.last_trace.evidence.items
        if item.source == "fleet_monitor"
    )

    assert live_item.metadata[
        "freshness"
    ]["value"] == "stale"
    assert live_item.metadata[
        "age_seconds"
    ] == 600


def test_partial_provider_failure_keeps_healthy_evidence(
    monkeypatch,
) -> None:
    patch_local_pipeline(monkeypatch)

    healthy = InMemoryLiveDataProvider(
        provider_name="fleet_monitor",
        supported_types=(
            LiveDataType.FLEET_STATUS,
        ),
        records=(
            make_record(
                record_id="FLEET-001",
                data_type=(
                    LiveDataType.FLEET_STATUS
                ),
                source="fleet_monitor",
                observed_at=dt(8),
                content=
                         "Kondisi operasional armada "
                         "masih aktif."
            ),
        ),
    )

    failing = FailingProvider(
        provider_name="route_monitor",
        supported_types=(
            LiveDataType.ROUTE_STATUS,
        ),
        error=TimeoutError(
            "route provider timeout"
        ),
    )

    manager = make_manager(
        healthy,
        failing,
    )

    query = LiveDataQuery(
        question="Bagaimana kondisi operasional?",
        intent="operational_status",
        requested_types=(
            LiveDataType.FLEET_STATUS,
            LiveDataType.ROUTE_STATUS,
        ),
        requested_at=dt(10),
    )

    manager_snapshot = manager.fetch(query)

    assert manager_snapshot.status is (
        LiveDataStatus.PARTIAL
    )

    reasoner = ExpertReasoner()

    assistant = EcoRouteAssistant(
        expert_reasoner=reasoner,
        live_data_manager=manager,
        clock=lambda: dt(10),
    )

    response = assistant.ask(
        "Bagaimana kondisi operasional?",
        live_data_types=(
            LiveDataType.FLEET_STATUS,
            LiveDataType.ROUTE_STATUS,
        ),
    )

    assert response["answer_mode"] != "error"
    assert failing.fetch_count == 2

    assert reasoner.last_trace is not None

    assert any(
        item.source == "fleet_monitor"
        for item
        in reasoner.last_trace.evidence.items
    )


def test_all_provider_failures_preserve_knowledge_reasoning(
    monkeypatch,
) -> None:
    patch_local_pipeline(
        monkeypatch,
        knowledges=[
            {
                "title": "Fleet Monitoring",
                "content": (
                    "Pemantauan armada membantu "
                    "efisiensi operasional."
                ),
                "source": "knowledge_base",
            }
        ],
    )

    failing = FailingProvider(
        provider_name="fleet_monitor",
        supported_types=(
            LiveDataType.FLEET_STATUS,
        ),
        error=RuntimeError(
            "fleet provider offline"
        ),
    )

    reasoner = ExpertReasoner()

    assistant = EcoRouteAssistant(
        expert_reasoner=reasoner,
        live_data_manager=make_manager(
            failing
        ),
        clock=lambda: dt(10),
    )

    response = assistant.ask(
        "Bagaimana kondisi armada?",
        live_data_types=(
            LiveDataType.FLEET_STATUS,
        ),
    )

    assert response["answer_mode"] == (
        "expert_reasoning"
    )
    assert response["intent"] != "error"

    assert reasoner.last_trace is not None

    evidence_items = (
        reasoner.last_trace.evidence.items
    )

    assert any(
        item.source == "knowledge_base"
        for item in evidence_items
    )

    assert not any(
        item.source == "fleet_monitor"
        for item in evidence_items
    )

    assert not any(
        "fleet provider offline"
        in item.content
        for item in evidence_items
    )


def test_ask_without_live_data_types_does_not_fetch(
    monkeypatch,
) -> None:
    patch_local_pipeline(monkeypatch)

    provider = CountingProvider(
        provider_name="fleet_monitor",
        supported_types=(
            LiveDataType.FLEET_STATUS,
        ),
        records=(
            make_record(
                record_id="FLEET-001",
                data_type=(
                    LiveDataType.FLEET_STATUS
                ),
                source="fleet_monitor",
                observed_at=dt(8),
                content="Armada aktif.",
            ),
        ),
    )

    reasoner = ExpertReasoner()

    assistant = EcoRouteAssistant(
        expert_reasoner=reasoner,
        live_data_manager=make_manager(
            provider
        ),
        clock=lambda: dt(10),
    )

    response = assistant.ask(
        "Apa manfaat pemantauan armada?"
    )

    assert provider.fetch_count == 0
    assert response["answer_mode"] == (
        "expert_reasoning"
    )

    assert reasoner.last_trace is not None

    assert not any(
        item.source == "fleet_monitor"
        for item
        in reasoner.last_trace.evidence.items
    )