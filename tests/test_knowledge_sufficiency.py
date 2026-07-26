from assistant.knowledge_sufficiency import (
    MAX_LLM_FALLBACK_CONFIDENCE,
    evaluate_knowledge_sufficiency,
)


def make_ranking(top_score, second_score=0):
    return [
        {"score": top_score},
        {"score": second_score},
    ]


def make_local_result(
    answer=(
        "Jawaban lokal yang cukup panjang untuk "
        "dianggap valid oleh sistem."
    ),
    response_type="definition",
    faq_matched=False,
):
    return {
        "answer": answer,
        "response_type": response_type,
        "faq_matched": faq_matched,
    }


def test_previously_local_case_now_decides_llm():

    ranking = make_ranking(top_score=90, second_score=10)
    local_result = make_local_result()

    result = evaluate_knowledge_sufficiency(
        question="Apa itu armada?",
        ranking=ranking,
        local_result=local_result,
    )

    assert result["decision"] == "llm"
    assert result["is_sufficient"] is False


def test_strong_faq_match_now_decides_llm():

    ranking = make_ranking(top_score=95, second_score=5)
    local_result = make_local_result(faq_matched=True)

    result = evaluate_knowledge_sufficiency(
        question="Apa itu armada?",
        ranking=ranking,
        local_result=local_result,
    )

    assert result["decision"] == "llm"
    assert result["is_sufficient"] is False


def test_out_of_domain_is_unaffected():

    result = evaluate_knowledge_sufficiency(
        question="Siapa juara sepak bola dunia?",
        ranking=[],
        local_result={},
    )

    assert result["decision"] == "out_of_domain"
    assert result["is_sufficient"] is False


def test_confidence_never_exceeds_llm_fallback_ceiling():

    ranking = make_ranking(top_score=100, second_score=0)
    local_result = make_local_result(faq_matched=True)

    result = evaluate_knowledge_sufficiency(
        question="Apa itu armada?",
        ranking=ranking,
        local_result=local_result,
    )

    assert result["confidence"] <= MAX_LLM_FALLBACK_CONFIDENCE


def test_complex_question_still_decides_llm():

    ranking = make_ranking(top_score=20, second_score=18)
    local_result = make_local_result(
        answer="",
        response_type="general",
    )

    result = evaluate_knowledge_sufficiency(
        question=(
            "Mengapa XGBoost lebih baik dibandingkan "
            "model lain?"
        ),
        ranking=ranking,
        local_result=local_result,
    )

    assert result["decision"] == "llm"
    assert any(
        "analisis" in reason.lower()
        for reason in result["reasons"]
    )


def test_llm_decision_reason_is_included():

    ranking = make_ranking(top_score=50, second_score=10)
    local_result = make_local_result()

    result = evaluate_knowledge_sufficiency(
        question="Apa itu armada?",
        ranking=ranking,
        local_result=local_result,
    )

    assert any(
        "LLM" in reason
        for reason in result["reasons"]
    )
