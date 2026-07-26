import dataclasses

from assistant.explainability_contract import (
    ExplainabilityEvidenceItem,
    ExplainabilityEvidenceSummary,
    ExplainabilitySnapshot,
)


_BANNED_FIELD_NAMES = {
    "metadata",
    "matched_rule",
    "prompt",
    "traceback",
}


def test_evidence_item_to_dict():

    item = ExplainabilityEvidenceItem(
        content="XGBoost adalah algoritma boosting.",
        source="knowledge_base",
        support_type="fact",
        confidence=0.87,
        rank=1,
        corroboration_count=2,
        has_conflicts=False,
    )

    result = item.to_dict()

    assert result == {
        "content": "XGBoost adalah algoritma boosting.",
        "source": "knowledge_base",
        "support_type": "fact",
        "confidence": 0.87,
        "rank": 1,
        "corroboration_count": 2,
        "has_conflicts": False,
    }


def test_evidence_summary_to_dict_rounds_floats_and_serializes_items():

    summary = ExplainabilityEvidenceSummary(
        total_evidence=1,
        overall_confidence=0.123456,
        coverage=0.987654,
        sources=("knowledge_base",),
        items=(
            ExplainabilityEvidenceItem(
                content="Isi evidence.",
                source="knowledge_base",
                support_type="fact",
                confidence=0.5,
                rank=1,
                corroboration_count=0,
                has_conflicts=False,
            ),
        ),
    )

    result = summary.to_dict()

    assert result["total_evidence"] == 1
    assert result["overall_confidence"] == 0.1235
    assert result["coverage"] == 0.9877
    assert result["sources"] == ["knowledge_base"]
    assert result["items"] == [
        {
            "content": "Isi evidence.",
            "source": "knowledge_base",
            "support_type": "fact",
            "confidence": 0.5,
            "rank": 1,
            "corroboration_count": 0,
            "has_conflicts": False,
        }
    ]


def test_evidence_summary_defaults_to_empty():

    summary = ExplainabilityEvidenceSummary(
        total_evidence=0,
        overall_confidence=0.0,
        coverage=0.0,
    )

    result = summary.to_dict()

    assert result["sources"] == []
    assert result["items"] == []


def test_snapshot_to_dict_shape():

    snapshot = ExplainabilitySnapshot(
        reasoning_type="definition",
        confidence=0.8,
        selection_basis="language_rule",
        reasoning_summary=(
            "Analyze the user's question.",
            "Compose the final answer.",
        ),
        evidence=ExplainabilityEvidenceSummary(
            total_evidence=1,
            overall_confidence=0.9,
            coverage=1.0,
            sources=("knowledge_base",),
            items=(),
        ),
        recommendations=("Gunakan hasil optimasi rute.",),
        risks=("Perhatikan kualitas data.",),
        decision="local",
        sufficiency_reasons=("Knowledge lokal memadai.",),
        live_data_status="available",
        memory_used=True,
        generated_at="2026-07-26T00:00:00+00:00",
    )

    result = snapshot.to_dict()

    assert result == {
        "reasoning_type": "definition",
        "confidence": 0.8,
        "selection_basis": "language_rule",
        "reasoning_summary": [
            "Analyze the user's question.",
            "Compose the final answer.",
        ],
        "evidence": {
            "total_evidence": 1,
            "overall_confidence": 0.9,
            "coverage": 1.0,
            "sources": ["knowledge_base"],
            "items": [],
        },
        "recommendations": ["Gunakan hasil optimasi rute."],
        "risks": ["Perhatikan kualitas data."],
        "decision": "local",
        "sufficiency_reasons": ["Knowledge lokal memadai."],
        "live_data_status": "available",
        "memory_used": True,
        "generated_at": "2026-07-26T00:00:00+00:00",
    }


def test_snapshot_defaults_are_safe_and_empty():

    snapshot = ExplainabilitySnapshot(
        reasoning_type="general",
        confidence=0.0,
        selection_basis="fallback",
    )

    result = snapshot.to_dict()

    assert result["reasoning_summary"] == []
    assert result["recommendations"] == []
    assert result["risks"] == []
    assert result["decision"] is None
    assert result["sufficiency_reasons"] == []
    assert result["live_data_status"] is None
    assert result["memory_used"] is False
    assert result["evidence"] == {
        "total_evidence": 0,
        "overall_confidence": 0.0,
        "coverage": 0.0,
        "sources": [],
        "items": [],
    }


def test_contract_dataclasses_never_declare_banned_field_names():
    """
    Regression guard for the explainability audit rule: raw metadata,
    matched_rule, prompt, and traceback must never become fields on the
    public contract, even indirectly.
    """

    for dataclass_type in (
        ExplainabilityEvidenceItem,
        ExplainabilityEvidenceSummary,
        ExplainabilitySnapshot,
    ):
        field_names = {
            field.name
            for field in dataclasses.fields(dataclass_type)
        }

        assert field_names.isdisjoint(_BANNED_FIELD_NAMES)
