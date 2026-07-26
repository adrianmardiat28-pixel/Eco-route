import pytest

from assistant.evidence_builder import (
    EvidenceItem,
    SupportType,
    EvidenceBuilder,
)

def test_evidence_item_serializes_enrichment_fields() -> None:
    item = EvidenceItem(
        content="Model Random Forest memiliki akurasi 95%.",
        source="model_metrics",
        support_type=SupportType.METRIC,
        relevance_score=0.92,
        source_score=0.81,
        confidence=0.87,
        rank=1,
        corroboration_count=2,
        conflicts_with=[3],
        metadata={
            "model": "Random Forest",
        },
    )

    result = item.to_dict()

    assert result["content"] == (
        "Model Random Forest memiliki akurasi 95%."
    )

    assert result["source"] == "model_metrics"

    assert result["support_type"] == (
        SupportType.METRIC.value
    )

    assert result["corroboration_count"] == 2

    assert result["conflicts_with"] == [3]

    assert result["metadata"] == {
        "model": "Random Forest",
    }

def test_evidence_item_default_enrichment_values() -> None:
    item = EvidenceItem(
        content="EcoRoute menggunakan optimasi rute.",
        source="knowledge_base",
    )

    assert item.corroboration_count == 0

    assert item.conflicts_with == []

    result = item.to_dict()

    assert result["corroboration_count"] == 0

    assert result["conflicts_with"] == []

def test_selection_prioritizes_source_diversity() -> None:
    builder = EvidenceBuilder()

    items = [
        EvidenceItem(
            content="Evidence utama dari source A.",
            source="source_a",
            confidence=0.95,
            relevance_score=0.95,
            source_score=0.95,
        ),
        EvidenceItem(
            content="Evidence kedua dari source A.",
            source="source_a",
            confidence=0.94,
            relevance_score=0.94,
            source_score=0.94,
        ),
        EvidenceItem(
            content="Evidence ketiga dari source A.",
            source="source_a",
            confidence=0.93,
            relevance_score=0.93,
            source_score=0.93,
        ),
        EvidenceItem(
            content="Evidence dari source B.",
            source="source_b",
            confidence=0.85,
            relevance_score=0.85,
            source_score=0.85,
        ),
        EvidenceItem(
            content="Evidence dari source C.",
            source="source_c",
            confidence=0.80,
            relevance_score=0.80,
            source_score=0.80,
        ),
    ]

    selected = builder._select_diverse_items(
        items,
        max_items=3,
    )

    selected_sources = [
        item.source
        for item in selected
    ]

    assert selected_sources == [
        "source_a",
        "source_b",
        "source_c",
    ]

def test_corroboration_counts_similar_evidence() -> None:
    builder = EvidenceBuilder()

    items = [
        EvidenceItem(
            content=(
                "Model Random Forest memiliki akurasi 95 persen."
            ),
            source="knowledge_base",
            confidence=0.80,
        ),
        EvidenceItem(
            content=(
                "Random Forest mencapai akurasi sekitar 95 persen."
            ),
            source="model_metrics",
            confidence=0.78,
        ),
        EvidenceItem(
            content=(
                "GPS digunakan untuk menentukan lokasi kendaraan."
            ),
            source="live_data",
            confidence=0.85,
        ),
    ]

    builder._apply_corroboration(items)

    assert items[0].corroboration_count == 1
    assert items[1].corroboration_count == 1
    assert items[2].corroboration_count == 0

def test_corroboration_increases_confidence() -> None:
    builder = EvidenceBuilder()

    items = [
        EvidenceItem(
            content="Model X memiliki akurasi 90 persen.",
            source="knowledge_base",
            confidence=0.80,
        ),
        EvidenceItem(
            content="Akurasi Model X mencapai sekitar 90 persen.",
            source="model_metrics",
            confidence=0.75,
        ),
    ]

    builder._apply_corroboration(items)

    assert items[0].confidence == pytest.approx(0.83)
    assert items[1].confidence == pytest.approx(0.78)