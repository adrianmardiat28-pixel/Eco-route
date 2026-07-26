import pytest

from assistant.evidence_builder import (
    EvidenceItem,
    EvidencePackage,
    SupportType,
)
from assistant.expert_reasoner import ExpertReasoner
from assistant.explainability_builder import (
    ExplainabilityBuilder,
    build_explainability_snapshot,
)
from assistant.reasoning_strategy import StrategyDecision
from assistant.reasoning_trace import ExpertReasoningTrace
from assistant.reasoning_types import (
    ReasoningContext,
    ReasoningResult,
    ReasoningType,
)


_BANNED_KEYS = {"matched_rule", "metadata", "prompt", "traceback"}


def make_trace(
    *,
    matched_rule=None,
    reasoning_type=ReasoningType.GENERAL,
    confidence=0.5,
    evidence_items=None,
    reasoning_steps=None,
    recommendations=None,
    risks=None,
):
    return ExpertReasoningTrace(
        strategy=StrategyDecision(
            reasoning_type=reasoning_type,
            confidence=confidence,
            reasons=("internal rule reason",),
            matched_rule=matched_rule,
        ),
        evidence=EvidencePackage(
            items=list(evidence_items or []),
            overall_confidence=0.8,
            coverage=0.9,
        ),
        result=ReasoningResult(
            answer="Jawaban.",
            reasoning_type=reasoning_type,
            reasoning_steps=list(
                reasoning_steps or ["Step 1.", "Step 2."]
            ),
            confidence=confidence,
            recommendations=list(recommendations or []),
            risks=list(risks or []),
        ),
    )


def _find_banned_key(value):

    if isinstance(value, dict):
        for key, sub_value in value.items():
            if key in _BANNED_KEYS:
                return key

            found = _find_banned_key(sub_value)

            if found is not None:
                return found

    elif isinstance(value, list):
        for item in value:
            found = _find_banned_key(item)

            if found is not None:
                return found

    return None


def _flatten_strings(value):

    if isinstance(value, dict):
        for sub_value in value.values():
            yield from _flatten_strings(sub_value)

    elif isinstance(value, list):
        for item in value:
            yield from _flatten_strings(item)

    elif isinstance(value, str):
        yield value


# ==========================================================
# BASIC BUILD
# ==========================================================


def test_build_from_expert_reasoner_last_trace():

    expert = ExpertReasoner()

    context = ReasoningContext(
        question="Apa itu XGBoost?"
    )

    expert.reason(context)

    trace = expert.last_trace

    assert trace is not None

    snapshot = build_explainability_snapshot(trace)

    assert snapshot.reasoning_type
    assert isinstance(snapshot.reasoning_summary, tuple)
    assert len(snapshot.reasoning_summary) > 0


def test_build_raises_type_error_for_non_trace_input():

    with pytest.raises(TypeError, match="ExpertReasoningTrace"):
        build_explainability_snapshot("not-a-trace")


# ==========================================================
# SELECTION BASIS
# ==========================================================


def test_selection_basis_maps_named_rule_to_language_rule():

    trace = make_trace(
        matched_rule="decision_justification_why"
    )

    snapshot = build_explainability_snapshot(trace)

    assert snapshot.selection_basis == "language_rule"


def test_selection_basis_maps_response_type_sentinel():

    trace = make_trace(matched_rule="response_type")

    snapshot = build_explainability_snapshot(trace)

    assert snapshot.selection_basis == "response_type"


def test_selection_basis_maps_intent_sentinel():

    trace = make_trace(matched_rule="intent")

    snapshot = build_explainability_snapshot(trace)

    assert snapshot.selection_basis == "intent"


def test_selection_basis_maps_none_to_fallback():

    trace = make_trace(matched_rule=None)

    snapshot = build_explainability_snapshot(trace)

    assert snapshot.selection_basis == "fallback"


# ==========================================================
# CONFIDENCE
# ==========================================================


def test_confidence_is_clamped_to_unit_range():

    high_snapshot = build_explainability_snapshot(
        make_trace(confidence=5.0)
    )

    low_snapshot = build_explainability_snapshot(
        make_trace(confidence=-2.0)
    )

    assert high_snapshot.confidence == 1.0
    assert low_snapshot.confidence == 0.0


def test_confidence_override_takes_precedence_over_trace_result():
    """
    `trace.result.confidence` is always 0.0 for a real turn (set by
    `EcoRouteAssistant._build_reasoning_context`), so callers with a
    real, sufficiency-derived confidence must be able to override it.
    """

    trace = make_trace(confidence=0.0)

    snapshot = build_explainability_snapshot(
        trace,
        confidence=0.73,
    )

    assert snapshot.confidence == 0.73


def test_confidence_override_is_also_clamped():

    trace = make_trace(confidence=0.0)

    snapshot = build_explainability_snapshot(
        trace,
        confidence=5.0,
    )

    assert snapshot.confidence == 1.0


# ==========================================================
# OPTIONAL CONTEXT / SUFFICIENCY
# ==========================================================


def test_missing_context_and_sufficiency_default_to_safe_values():

    trace = make_trace()

    snapshot = build_explainability_snapshot(trace)

    assert snapshot.decision is None
    assert snapshot.sufficiency_reasons == ()
    assert snapshot.live_data_status is None
    assert snapshot.memory_used is False


def test_sufficiency_decision_and_reasons_are_extracted():

    trace = make_trace()

    sufficiency = {
        "decision": "local",
        "reasons": ["Knowledge lokal memadai.", ""],
    }

    snapshot = build_explainability_snapshot(
        trace,
        sufficiency=sufficiency,
    )

    assert snapshot.decision == "local"
    assert snapshot.sufficiency_reasons == (
        "Knowledge lokal memadai.",
    )


def test_live_data_status_is_extracted_from_context():

    trace = make_trace()

    context = ReasoningContext(
        question="Bagaimana status armada?",
        live_data={
            "records": [],
            "metadata": {"status": "partial"},
        },
    )

    snapshot = build_explainability_snapshot(
        trace,
        context=context,
    )

    assert snapshot.live_data_status == "partial"


def test_live_data_status_is_none_when_live_data_empty():

    trace = make_trace()

    context = ReasoningContext(
        question="Pertanyaan tanpa live data."
    )

    snapshot = build_explainability_snapshot(
        trace,
        context=context,
    )

    assert snapshot.live_data_status is None


def test_memory_used_true_when_conversation_context_present():

    trace = make_trace()

    context = ReasoningContext(
        question="Lanjutkan pertanyaan sebelumnya.",
        conversation_context={
            "turns": [
                {"role": "user", "content": "..."},
            ],
        },
    )

    snapshot = build_explainability_snapshot(
        trace,
        context=context,
    )

    assert snapshot.memory_used is True


def test_memory_used_false_when_conversation_context_empty():

    trace = make_trace()

    context = ReasoningContext(
        question="Pertanyaan baru."
    )

    snapshot = build_explainability_snapshot(
        trace,
        context=context,
    )

    assert snapshot.memory_used is False


# ==========================================================
# EVIDENCE MAPPING
# ==========================================================


def test_evidence_sources_are_unique_and_order_preserving():

    items = [
        EvidenceItem(content="A", source="knowledge_base"),
        EvidenceItem(content="B", source="live_data"),
        EvidenceItem(content="C", source="knowledge_base"),
    ]

    trace = make_trace(evidence_items=items)

    snapshot = build_explainability_snapshot(trace)

    assert snapshot.evidence.sources == (
        "knowledge_base",
        "live_data",
    )
    assert snapshot.evidence.total_evidence == 3


def test_evidence_item_has_conflicts_flag_and_drops_raw_metadata():

    item = EvidenceItem(
        content="Ada dua metrik yang bertentangan.",
        source="model_metrics",
        support_type=SupportType.METRIC,
        confidence=0.7,
        rank=2,
        corroboration_count=1,
        conflicts_with=[1],
        metadata={"internal_debug_key": "should-not-leak"},
    )

    trace = make_trace(evidence_items=[item])

    snapshot = build_explainability_snapshot(trace)

    assert len(snapshot.evidence.items) == 1

    explainable_item = snapshot.evidence.items[0]

    assert explainable_item.has_conflicts is True
    assert not hasattr(explainable_item, "metadata")
    assert not hasattr(explainable_item, "conflicts_with")


# ==========================================================
# REGRESSION GUARD: NOTHING INTERNAL LEAKS
# ==========================================================


def test_snapshot_to_dict_never_contains_banned_keys_or_values():

    item = EvidenceItem(
        content="Evidence dengan metadata internal.",
        source="knowledge_base",
        support_type=SupportType.FACT,
        confidence=0.6,
        rank=1,
        conflicts_with=[2],
        metadata={
            "matched_rule": "should-not-leak",
            "prompt": "secret prompt",
        },
    )

    trace = make_trace(
        matched_rule="decision_justification_why",
        evidence_items=[item],
    )

    sufficiency = {
        "decision": "local",
        "reasons": ["ok"],
    }

    context = ReasoningContext(
        question="Mengapa armada dipilih?",
        conversation_context={"turns": ["..."]},
        live_data={
            "records": [],
            "metadata": {"status": "available"},
        },
    )

    snapshot = build_explainability_snapshot(
        trace,
        context=context,
        sufficiency=sufficiency,
    )

    payload = snapshot.to_dict()

    assert _find_banned_key(payload) is None

    flattened = " ".join(_flatten_strings(payload))

    assert "should-not-leak" not in flattened
    assert "secret prompt" not in flattened
    assert "decision_justification_why" not in flattened


def test_builder_is_reusable_across_multiple_calls():

    builder = ExplainabilityBuilder()

    first = builder.build(make_trace(matched_rule="intent"))
    second = builder.build(make_trace(matched_rule="response_type"))

    assert first.selection_basis == "intent"
    assert second.selection_basis == "response_type"
