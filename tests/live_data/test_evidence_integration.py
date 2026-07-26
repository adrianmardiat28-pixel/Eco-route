from __future__ import annotations

from assistant.evidence_builder import (
    EvidenceBuilder,
)
from assistant.reasoning_types import (
    ReasoningContext,
)


def make_context(
    *,
    live_data: dict | None = None,
    knowledges: list[dict] | None = None,
) -> ReasoningContext:
    return ReasoningContext(
        question=(
            "Bagaimana kondisi armada saat ini?"
        ),
        intent="fleet_status",
        knowledges=(
            knowledges
            if knowledges is not None
            else []
        ),
        live_data=(
            live_data
            if live_data is not None
            else {}
        ),
    )


def make_live_record() -> dict:
    return {
        "record_id": "LIVE-001",
        "content": (
            "Tiga kendaraan sedang aktif."
        ),
        "source": "fleet_monitor",
        "category": "live_data",
        "data_type": "fleet_status",
        "score": 0.95,
        "confidence": 0.95,
        "observed_at": (
            "2026-07-26T10:01:00+07:00"
        ),
        "metadata": {
            "freshness": "fresh",
            "age_seconds": 240,
        },
    }


def test_collects_live_data_records() -> None:
    builder = EvidenceBuilder()

    context = make_context(
        live_data={
            "records": [
                make_live_record(),
            ],
            "metadata": {
                "status": "available",
            },
        }
    )

    candidates = builder._collect_candidates(
        context
    )

    assert len(candidates) == 1
    assert candidates[0]["record_id"] == (
        "LIVE-001"
    )
    assert candidates[0]["content"] == (
        "Tiga kendaraan sedang aktif."
    )
    assert candidates[0]["source"] == (
        "fleet_monitor"
    )
    assert candidates[0]["category"] == (
        "live_data"
    )


def test_snapshot_metadata_is_not_candidate() -> None:
    builder = EvidenceBuilder()

    context = make_context(
        live_data={
            "records": [
                make_live_record(),
            ],
            "metadata": {
                "provider_name": (
                    "live_data_manager"
                ),
                "status": "available",
                "errors": [],
            },
        }
    )

    candidates = builder._collect_candidates(
        context
    )

    assert len(candidates) == 1

    assert not any(
        candidate.get("provider_name")
        == "live_data_manager"
        for candidate in candidates
    )

    assert not any(
        candidate.get("status")
        == "available"
        for candidate in candidates
    )


def test_empty_live_data_has_no_candidates() -> None:
    builder = EvidenceBuilder()

    context = make_context(
        live_data={}
    )

    assert (
        builder._collect_candidates(context)
        == []
    )


def test_empty_records_has_no_candidates() -> None:
    builder = EvidenceBuilder()

    context = make_context(
        live_data={
            "records": [],
            "metadata": {
                "status": "unavailable",
                "errors": [
                    "Provider tidak tersedia.",
                ],
            },
        }
    )

    assert (
        builder._collect_candidates(context)
        == []
    )


def test_tuple_records_are_supported() -> None:
    builder = EvidenceBuilder()

    context = make_context(
        live_data={
            "records": (
                make_live_record(),
            ),
            "metadata": {},
        }
    )

    candidates = builder._collect_candidates(
        context
    )

    assert len(candidates) == 1
    assert candidates[0]["record_id"] == (
        "LIVE-001"
    )


def test_invalid_records_container_is_ignored() -> None:
    builder = EvidenceBuilder()

    context = make_context(
        live_data={
            "records": {
                "record_id": "LIVE-001",
                "content": "Tidak boleh masuk.",
            },
            "metadata": {},
        }
    )

    assert (
        builder._collect_candidates(context)
        == []
    )


def test_legacy_single_live_data_dict_is_not_promoted() -> None:
    builder = EvidenceBuilder()

    context = make_context(
        live_data={
            "record_id": "LIVE-LEGACY",
            "content": (
                "Format lama tidak boleh masuk."
            ),
            "source": "legacy_provider",
        }
    )

    assert (
        builder._collect_candidates(context)
        == []
    )


def test_live_record_fields_are_preserved() -> None:
    builder = EvidenceBuilder()

    context = make_context(
        live_data={
            "records": [
                make_live_record(),
            ],
            "metadata": {},
        }
    )

    candidate = (
        builder._collect_candidates(
            context
        )[0]
    )

    assert candidate["score"] == 0.95
    assert candidate["confidence"] == 0.95
    assert candidate["data_type"] == (
        "fleet_status"
    )
    assert candidate["observed_at"] == (
        "2026-07-26T10:01:00+07:00"
    )
    assert candidate["metadata"] == {
        "freshness": "fresh",
        "age_seconds": 240,
    }


def test_existing_knowledge_candidates_still_work() -> None:
    builder = EvidenceBuilder()

    context = make_context(
        knowledges=[
            {
                "content": (
                    "Sampah organik dapat diolah "
                    "menjadi kompos."
                ),
                "source": "knowledge_base",
            }
        ],
        live_data={
            "records": [
                make_live_record(),
            ],
            "metadata": {},
        },
    )

    candidates = builder._collect_candidates(
        context
    )

    assert len(candidates) == 2

    assert {
        candidate["source"]
        for candidate in candidates
    } == {
        "knowledge_base",
        "fleet_monitor",
    }