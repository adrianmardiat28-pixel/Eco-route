from chatbot import normalize_result


def test_normalize_result_dict_passes_through_real_explainability():

    result = {
        "answer": "Jawaban.",
        "explainability": {
            "reasoning_type": "definition",
            "confidence": 0.8,
            "selection_basis": "language_rule",
        },
    }

    normalized = normalize_result(result)

    assert normalized["explainability"] == {
        "reasoning_type": "definition",
        "confidence": 0.8,
        "selection_basis": "language_rule",
    }


def test_normalize_result_dict_defaults_missing_explainability():

    result = {
        "answer": "Jawaban tanpa explainability.",
    }

    normalized = normalize_result(result)

    assert normalized["explainability"] == {
        "status": "unavailable",
    }


def test_normalize_result_string_input_defaults_explainability():

    normalized = normalize_result("Jawaban string biasa.")

    assert normalized["explainability"] == {
        "status": "unavailable",
    }


def test_normalize_result_unknown_type_defaults_explainability():

    normalized = normalize_result(42)

    assert normalized["explainability"] == {
        "status": "unavailable",
    }
