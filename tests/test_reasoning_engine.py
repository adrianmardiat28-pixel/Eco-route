from assistant.reasoning_engine import ReasoningEngine
from assistant.reasoning_types import (
    ReasoningContext,
    ReasoningType,
)
from assistant.evidence_builder import (
    EvidenceItem,
    EvidencePackage,
)


# ============================================================
# GENERAL
# ============================================================

def test_general_answer_from_evidence():

    engine = ReasoningEngine()

    context = ReasoningContext(
        question="Apa itu XGBoost?"
    )

    evidence = EvidencePackage(
        items=[
            EvidenceItem(
                content="XGBoost adalah algoritma boosting.",
                source="kb",
            )
        ]
    )

    result = engine.reason(
        context=context,
        evidence_package=evidence,
        reasoning_type=ReasoningType.GENERAL,
    )

    assert result.reasoning_type == ReasoningType.GENERAL
    assert isinstance(result.answer, str)
    assert result.answer.strip() != ""
    assert "XGBoost" in result.answer
    assert isinstance(result.reasoning_steps, list)
    assert len(result.reasoning_steps) > 0


# ============================================================
# DEFINITION
# ============================================================

def test_definition_answer_from_evidence():

    engine = ReasoningEngine()

    context = ReasoningContext(
        question="XGBoost"
    )

    evidence = EvidencePackage(
        items=[
            EvidenceItem(
                content=(
                    "XGBoost adalah algoritma machine learning "
                    "berbasis gradient boosting."
                ),
                source="kb",
            )
        ]
    )

    result = engine.reason(
        context=context,
        evidence_package=evidence,
        reasoning_type=ReasoningType.DEFINITION,
    )

    assert result.reasoning_type == ReasoningType.DEFINITION
    assert isinstance(result.answer, str)
    assert result.answer.strip() != ""
    assert "XGBoost" in result.answer
    assert "gradient boosting" in result.answer
    assert isinstance(result.reasoning_steps, list)
    assert len(result.reasoning_steps) > 0


# ============================================================
# COMPARISON
# ============================================================

def test_comparison_answer_from_evidence():

    engine = ReasoningEngine()

    context = ReasoningContext(
        question="Apa perbedaan Random Forest dan XGBoost?"
    )

    evidence = EvidencePackage(
        items=[
            EvidenceItem(
                content=(
                    "Random Forest membangun banyak decision tree "
                    "secara independen."
                ),
                source="kb",
            ),
            EvidenceItem(
                content=(
                    "XGBoost membangun tree secara bertahap "
                    "menggunakan teknik boosting."
                ),
                source="kb",
            ),
        ]
    )

    result = engine.reason(
        context=context,
        evidence_package=evidence,
        reasoning_type=ReasoningType.COMPARISON,
    )

    assert result.reasoning_type == ReasoningType.COMPARISON
    assert isinstance(result.answer, str)
    assert result.answer.strip() != ""
    assert "Random Forest" in result.answer
    assert "XGBoost" in result.answer
    assert isinstance(result.reasoning_steps, list)
    assert len(result.reasoning_steps) > 0


# ============================================================
# CAUSE EFFECT
# ============================================================

def test_cause_effect_answer_from_evidence():

    engine = ReasoningEngine()

    context = ReasoningContext(
        question=(
            "Mengapa curah hujan dapat meningkatkan "
            "volume sampah di saluran air?"
        )
    )

    evidence = EvidencePackage(
        items=[
            EvidenceItem(
                content=(
                    "Curah hujan meningkatkan aliran permukaan "
                    "yang membawa sampah menuju saluran air."
                ),
                source="kb",
            ),
            EvidenceItem(
                content=(
                    "Sampah yang tidak terkelola dapat terbawa "
                    "oleh air hujan dan menumpuk di drainase."
                ),
                source="kb",
            ),
        ]
    )

    result = engine.reason(
        context=context,
        evidence_package=evidence,
        reasoning_type=ReasoningType.CAUSE_EFFECT,
    )

    assert result.reasoning_type == ReasoningType.CAUSE_EFFECT
    assert isinstance(result.answer, str)
    assert result.answer.strip() != ""
    assert "hujan" in result.answer.lower()
    assert "sampah" in result.answer.lower()
    assert isinstance(result.reasoning_steps, list)
    assert len(result.reasoning_steps) > 0


# ============================================================
# WORKFLOW
# ============================================================

def test_workflow_answer_from_evidence():

    engine = ReasoningEngine()

    context = ReasoningContext(
        question="Bagaimana proses pengelolaan sampah?"
    )

    evidence = EvidencePackage(
        items=[
            EvidenceItem(
                content=(
                    "Tahap pertama adalah pengumpulan sampah "
                    "dari sumbernya."
                ),
                source="kb",
            ),
            EvidenceItem(
                content=(
                    "Tahap berikutnya adalah pemilahan sampah "
                    "berdasarkan jenisnya."
                ),
                source="kb",
            ),
            EvidenceItem(
                content=(
                    "Setelah dipilah, sampah diangkut menuju "
                    "tempat pengolahan atau pembuangan."
                ),
                source="kb",
            ),
        ]
    )

    result = engine.reason(
        context=context,
        evidence_package=evidence,
        reasoning_type=ReasoningType.WORKFLOW,
    )

    assert result.reasoning_type == ReasoningType.WORKFLOW
    assert isinstance(result.answer, str)
    assert result.answer.strip() != ""
    assert "pengumpulan" in result.answer.lower()
    assert "pemilahan" in result.answer.lower()
    assert isinstance(result.reasoning_steps, list)
    assert len(result.reasoning_steps) > 0


# ============================================================
# RECOMMENDATION
# ============================================================

def test_recommendation_answer_from_evidence():

    engine = ReasoningEngine()

    context = ReasoningContext(
        question="Bagaimana cara mengurangi sampah plastik?",
        recommendations=[
            "Gunakan produk yang dapat dipakai ulang.",
            "Kurangi penggunaan plastik sekali pakai.",
        ],
    )

    evidence = EvidencePackage(
        items=[
            EvidenceItem(
                content=(
                    "Penggunaan produk yang dapat dipakai ulang "
                    "dapat mengurangi sampah plastik."
                ),
                source="kb",
            ),
            EvidenceItem(
                content=(
                    "Plastik sekali pakai merupakan salah satu "
                    "sumber utama sampah plastik."
                ),
                source="kb",
            ),
        ]
    )

    result = engine.reason(
        context=context,
        evidence_package=evidence,
        reasoning_type=ReasoningType.RECOMMENDATION,
    )

    assert result.reasoning_type == ReasoningType.RECOMMENDATION
    assert isinstance(result.answer, str)
    assert result.answer.strip() != ""
    assert "plastik" in result.answer.lower()
    assert isinstance(result.reasoning_steps, list)
    assert len(result.reasoning_steps) > 0
    assert result.recommendations == context.recommendations


# ============================================================
# DECISION JUSTIFICATION
# ============================================================

def test_decision_justification_answer_from_evidence():

    engine = ReasoningEngine()

    context = ReasoningContext(
        question=(
            "Mengapa XGBoost dipilih dibandingkan "
            "Random Forest?"
        ),
        recommendations=[
            "Gunakan XGBoost sebagai model utama."
        ],
        risks=[
            "Model harus dipantau agar tidak mengalami overfitting."
        ],
    )

    evidence = EvidencePackage(
        items=[
            EvidenceItem(
                content=(
                    "XGBoost memperoleh nilai R2 yang lebih tinggi "
                    "dibandingkan Random Forest."
                ),
                source="evaluation",
            ),
            EvidenceItem(
                content=(
                    "XGBoost memiliki nilai RMSE yang lebih rendah "
                    "dibandingkan Random Forest."
                ),
                source="evaluation",
            ),
        ]
    )

    result = engine.reason(
        context=context,
        evidence_package=evidence,
        reasoning_type=ReasoningType.DECISION_JUSTIFICATION,
    )

    assert (
        result.reasoning_type
        == ReasoningType.DECISION_JUSTIFICATION
    )
    assert isinstance(result.answer, str)
    assert result.answer.strip() != ""
    assert "XGBoost" in result.answer
    assert "Random Forest" in result.answer
    assert isinstance(result.reasoning_steps, list)
    assert len(result.reasoning_steps) > 0
    assert result.recommendations == context.recommendations
    assert result.risks == context.risks


# ============================================================
# MULTI EVIDENCE
# ============================================================

def test_multi_evidence_answer_from_evidence():

    engine = ReasoningEngine()

    context = ReasoningContext(
        question=(
            "Faktor apa saja yang memengaruhi "
            "volume sampah?"
        )
    )

    evidence = EvidencePackage(
        items=[
            EvidenceItem(
                content=(
                    "Kepadatan penduduk memengaruhi jumlah "
                    "sampah yang dihasilkan."
                ),
                source="kb",
            ),
            EvidenceItem(
                content=(
                    "Jumlah pengunjung acara dapat meningkatkan "
                    "volume sampah."
                ),
                source="kb",
            ),
            EvidenceItem(
                content=(
                    "Musim dan kondisi cuaca dapat memengaruhi "
                    "pola produksi sampah."
                ),
                source="kb",
            ),
            EvidenceItem(
                content=(
                    "Jenis kawasan seperti komersial dan wisata "
                    "memiliki karakteristik sampah yang berbeda."
                ),
                source="kb",
            ),
        ]
    )

    result = engine.reason(
        context=context,
        evidence_package=evidence,
        reasoning_type=ReasoningType.MULTI_EVIDENCE,
    )

    assert result.reasoning_type == ReasoningType.MULTI_EVIDENCE
    assert isinstance(result.answer, str)
    assert result.answer.strip() != ""
    assert "penduduk" in result.answer.lower()
    assert "pengunjung" in result.answer.lower()
    assert "cuaca" in result.answer.lower()
    assert isinstance(result.reasoning_steps, list)
    assert len(result.reasoning_steps) > 0


# ============================================================
# CONCLUSION TEXT
# ============================================================

def test_answers_never_contain_english_filler_sentence():

    engine = ReasoningEngine()

    evidence = EvidencePackage(
        items=[
            EvidenceItem(
                content="XGBoost adalah algoritma boosting.",
                source="kb",
            )
        ]
    )

    for reasoning_type in (
        ReasoningType.GENERAL,
        ReasoningType.DEFINITION,
        ReasoningType.COMPARISON,
        ReasoningType.MULTI_EVIDENCE,
    ):
        context = ReasoningContext(
            question="Apa itu XGBoost?"
        )

        result = engine.reason(
            context=context,
            evidence_package=evidence,
            reasoning_type=reasoning_type,
        )

        assert "This conclusion" not in result.answer