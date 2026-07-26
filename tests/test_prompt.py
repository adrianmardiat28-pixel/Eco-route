from assistant.prompt import build_prompt


def test_build_prompt_includes_live_data_section():

    prompt = build_prompt(
        user_question="Ada event apa bulan ini?",
        live_data=(
            "- Pekan Raya Jakarta dijadwalkan pada "
            "2026-07-14 pukul 10:00 di JIExpo Kemayoran."
        ),
    )

    assert "DATA LIVE OPERASIONAL" in prompt
    assert "Pekan Raya Jakarta" in prompt


def test_build_prompt_defaults_live_data_when_missing():

    prompt = build_prompt(
        user_question="Apa itu XGBoost?"
    )

    assert "Data live operasional belum tersedia." in prompt


def test_build_prompt_includes_all_expected_sections():

    prompt = build_prompt(
        user_question="Apa itu XGBoost?",
        local_answer="XGBoost adalah algoritma boosting.",
        retrieved_context="Konteks knowledge base.",
        recommendations="Gunakan XGBoost untuk prediksi.",
        risks="Perhatikan kualitas data.",
        sources="Machine Learning",
        live_data="Status armada tersedia.",
    )

    for section in (
        "PERTANYAAN PENGGUNA",
        "JENIS RESPONS",
        "JAWABAN LOKAL SEMENTARA",
        "DATA LIVE OPERASIONAL",
        "KNOWLEDGE CONTEXT",
        "KONDISI ATAU RISIKO YANG TERDETEKSI",
        "REKOMENDASI OPERASIONAL",
        "SUMBER KNOWLEDGE",
    ):
        assert section in prompt
