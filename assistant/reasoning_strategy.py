import re
from dataclasses import dataclass

from assistant.reasoning_types import ReasoningContext, ReasoningType


@dataclass(slots=True, frozen=True)
class ReasoningRule:
    """
    Satu aturan untuk mengenali strategi reasoning.

    Attributes:
        name:
            Nama unik rule untuk kebutuhan debugging.

        reasoning_type:
            Jenis reasoning yang dihasilkan ketika rule cocok.

        priority:
            Nilai prioritas rule. Nilai lebih tinggi diperiksa lebih dahulu.

        phrase_patterns:
            Frasa biasa yang harus muncul secara berurutan.

        regex_patterns:
            Pola fleksibel untuk mengenali kata yang tidak harus berdekatan.

        confidence:
            Nilai keyakinan dasar ketika rule cocok.
    """

    name: str
    reasoning_type: ReasoningType
    priority: int

    phrase_patterns: tuple[str, ...] = ()
    regex_patterns: tuple[str, ...] = ()

    confidence: float = 0.80


@dataclass(slots=True, frozen=True)
class RuleMatch:
    """
    Informasi hasil pencocokan sebuah rule.
    """

    rule: ReasoningRule
    matched_pattern: str
    match_type: str

    def to_dict(self) -> dict[str, object]:
        return {
            "rule_name": self.rule.name,
            "reasoning_type": self.rule.reasoning_type.value,
            "priority": self.rule.priority,
            "matched_pattern": self.matched_pattern,
            "match_type": self.match_type,
        }


@dataclass(slots=True, frozen=True)
class StrategyDecision:
    """
    Hasil akhir pemilihan strategi reasoning.
    """

    reasoning_type: ReasoningType
    confidence: float
    reasons: tuple[str, ...]
    matched_rule: str | None = None

    def to_dict(self) -> dict[str, object]:
        return {
            "reasoning_type": self.reasoning_type.value,
            "confidence": self.confidence,
            "reasons": list(self.reasons),
            "matched_rule": self.matched_rule,
        }


class ReasoningStrategySelector:
    """
    Menentukan strategi reasoning berdasarkan pertanyaan pengguna.

    Urutan keputusan:

    1. Rule bahasa yang sangat spesifik.
    2. Rule bahasa yang lebih umum.
    3. Response type dari classifier.
    4. Intent dari retrieval pipeline.
    5. General fallback.

    Rule menggunakan prinsip first-match wins setelah diurutkan
    berdasarkan priority. Karena itu, pola khusus harus mempunyai
    prioritas lebih tinggi daripada pola umum.
    """

    RULES: tuple[ReasoningRule, ...] = (
        # ==========================================================
        # DECISION JUSTIFICATION
        # ==========================================================
        ReasoningRule(
            name="decision_justification",
            reasoning_type=ReasoningType.DECISION_JUSTIFICATION,
            priority=100,
            phrase_patterns=(
                "mengapa memilih",
                "kenapa memilih",
                "mengapa dipilih",
                "kenapa dipilih",
                "alasan memilih",
                "alasan dipilih",
                "alasan pemilihan",
                "dasar memilih",
                "dasar pemilihan",
                "dasar keputusan",
                "alasan keputusan",
                "mengapa sistem memilih",
                "kenapa sistem memilih",
                "why choose",
                "why selected",
                "why was selected",
                "reason for choosing",
                "reason for selection",
                "justify the decision",
            ),
            regex_patterns=(
                # Mengapa XGBoost dipilih?
                # Kenapa model tersebut akhirnya dipilih?
                r"\b(?:mengapa|kenapa)\b.{0,100}\b(?:dipilih|memilih)\b",

                # Apa alasan XGBoost dipilih?
                # Jelaskan alasan sistem memilih rute ini.
                r"\b(?:apa|jelaskan)\b.{0,80}\balasan\b"
                r".{0,100}\b(?:dipilih|memilih|pemilihan)\b",

                # Why was XGBoost selected?
                r"\bwhy\b.{0,100}\b(?:choose|chosen|selected)\b",
            ),
            confidence=0.94,
        ),

        # ==========================================================
        # COMPARISON
        # ==========================================================
        ReasoningRule(
            name="comparison",
            reasoning_type=ReasoningType.COMPARISON,
            priority=90,
            phrase_patterns=(
                "bandingkan",
                "perbandingan",
                "dibandingkan dengan",
                "dibandingkan",
                "mana yang lebih baik",
                "mana lebih baik",
                "apa perbedaannya",
                "apa perbedaan",
                "perbedaan antara",
                "versus",
                "lebih baik daripada",
                "compare",
                "comparison",
                "difference between",
                "better than",
            ),
            regex_patterns=(
                # XGBoost vs Random Forest
                r"\b[\w-]+\s+vs\.?\s+[\w-]+\b",

                # Apa perbedaan XGBoost dan Random Forest?
                r"\b(?:apa|jelaskan)\b.{0,50}\bperbedaan\b"
                r".{0,100}\b(?:dan|dengan|antara)\b",
            ),
            confidence=0.91,
        ),

        # ==========================================================
        # RECOMMENDATION
        # ==========================================================
        ReasoningRule(
            name="recommendation",
            reasoning_type=ReasoningType.RECOMMENDATION,
            priority=80,
            phrase_patterns=(
                "apa yang harus dilakukan",
                "apa yang harus",
                "apa sebaiknya",
                "apa yang sebaiknya",
                "sebaiknya",
                "rekomendasi",
                "berikan rekomendasi",
                "sarankan",
                "beri saran",
                "saran untuk",
                "solusi untuk",
                "tindakan apa",
                "langkah apa yang harus",
                "what should be done",
                "what should",
                "recommend",
                "recommendation",
                "suggest",
            ),
            regex_patterns=(
                # Apa tindakan yang perlu dilakukan?
                r"\bapa\b.{0,60}\b(?:tindakan|langkah|solusi)\b"
                r".{0,80}\b(?:dilakukan|diambil|diterapkan)\b",

                # Bagaimana sebaiknya armada dialokasikan?
                r"\bbagaimana\b.{0,50}\bsebaiknya\b",
            ),
            confidence=0.89,
        ),

        # ==========================================================
        # WORKFLOW
        # ==========================================================
        ReasoningRule(
            name="workflow",
            reasoning_type=ReasoningType.WORKFLOW,
            priority=70,
            phrase_patterns=(
                "bagaimana cara",
                "cara kerja",
                "bagaimana proses",
                "langkah-langkah",
                "langkah langkah",
                "alur kerja",
                "alur proses",
                "proses kerja",
                "tahapan",
                "urutan proses",
                "how to",
                "how does",
                "workflow",
                "step by step",
                "steps",
            ),
            regex_patterns=(
                # Bagaimana sistem menentukan rute?
                r"\bbagaimana\b.{0,100}\b"
                r"(?:menentukan|menghitung|memproses|menjalankan|bekerja)\b",
            ),
            confidence=0.87,
        ),

        # ==========================================================
        # DEFINITION
        # ==========================================================
        ReasoningRule(
            name="definition",
            reasoning_type=ReasoningType.DEFINITION,
            priority=60,
            phrase_patterns=(
                "apa itu",
                "apa yang dimaksud",
                "apakah yang dimaksud",
                "jelaskan pengertian",
                "jelaskan definisi",
                "definisi",
                "pengertian",
                "arti dari",
                "what is",
                "what does",
                "define",
                "definition of",
            ),
            regex_patterns=(
                # Jelaskan XGBoost.
                r"\bjelaskan\b\s+(?:tentang\s+)?[\w-]+\s*[?.!]*$",
            ),
            confidence=0.86,
        ),

        # ==========================================================
        # MULTI EVIDENCE
        # ==========================================================
        ReasoningRule(
            name="multi_evidence",
            reasoning_type=ReasoningType.MULTI_EVIDENCE,
            priority=50,
            phrase_patterns=(
                "berdasarkan data",
                "berdasarkan metrik",
                "berdasarkan hasil",
                "berdasarkan bukti",
                "berdasarkan informasi",
                "analisis data",
                "analisis hasil",
                "evaluasi hasil",
                "bukti yang mendukung",
                "indikator yang digunakan",
                "based on data",
                "based on metrics",
                "based on evidence",
                "evaluate the results",
            ),
            regex_patterns=(
                # Analisis berdasarkan MAE, RMSE, dan R2.
                r"\b(?:analisis|evaluasi)\b.{0,120}\b"
                r"(?:data|hasil|metrik|indikator|bukti)\b",
            ),
            confidence=0.84,
        ),

        # ==========================================================
        # CAUSE AND EFFECT
        # Rule ini sengaja ditempatkan setelah rule yang lebih khusus.
        # ==========================================================
        ReasoningRule(
            name="cause_effect",
            reasoning_type=ReasoningType.CAUSE_EFFECT,
            priority=40,
            phrase_patterns=(
                "apa penyebab",
                "penyebab",
                "faktor penyebab",
                "faktor yang menyebabkan",
                "dampak dari",
                "akibat dari",
                "pengaruh terhadap",
                "mengapa",
                "kenapa",
                "why",
                "cause",
                "effect",
                "impact",
            ),
            regex_patterns=(
                # Faktor apa yang menyebabkan kenaikan volume sampah?
                r"\b(?:faktor|hal)\b.{0,80}\bmenyebabkan\b",

                # Apa dampak event terhadap volume sampah?
                r"\b(?:apa|jelaskan)\b.{0,40}\b"
                r"(?:dampak|akibat|pengaruh)\b",
            ),
            confidence=0.82,
        ),
    )

    RESPONSE_TYPE_MAP: dict[str, ReasoningType] = {
        "definition": ReasoningType.DEFINITION,
        "comparison": ReasoningType.COMPARISON,
        "recommendation": ReasoningType.RECOMMENDATION,
        "workflow": ReasoningType.WORKFLOW,
        "calculation": ReasoningType.MULTI_EVIDENCE,
        "analysis": ReasoningType.MULTI_EVIDENCE,
    }

    INTENT_MAP: dict[str, ReasoningType] = {
        "definition": ReasoningType.DEFINITION,
        "comparison": ReasoningType.COMPARISON,
        "model_comparison": ReasoningType.COMPARISON,

        "recommendation": ReasoningType.RECOMMENDATION,
        "optimization": ReasoningType.RECOMMENDATION,
        "operational_action": ReasoningType.RECOMMENDATION,

        "workflow": ReasoningType.WORKFLOW,
        "process": ReasoningType.WORKFLOW,
        "procedure": ReasoningType.WORKFLOW,
        "routing_process": ReasoningType.WORKFLOW,

        "model_selection": ReasoningType.DECISION_JUSTIFICATION,
        "decision_justification": ReasoningType.DECISION_JUSTIFICATION,
        "selection_reason": ReasoningType.DECISION_JUSTIFICATION,

        "cause": ReasoningType.CAUSE_EFFECT,
        "impact": ReasoningType.CAUSE_EFFECT,
        "causal_analysis": ReasoningType.CAUSE_EFFECT,

        "analysis": ReasoningType.MULTI_EVIDENCE,
        "evaluation": ReasoningType.MULTI_EVIDENCE,
        "data_analysis": ReasoningType.MULTI_EVIDENCE,
    }

    BASE_FALLBACK_CONFIDENCE: float = 0.40


# ==============================================================
# END BAGIAN 1
# Jangan jalankan file dahulu. Bagian 2 akan melanjutkan
# method-method di dalam class ReasoningStrategySelector.
# ==============================================================

    # ==========================================================
    # PUBLIC API
    # ==========================================================

    def select(
        self,
        context: ReasoningContext,
    ) -> StrategyDecision:
        """
        Menentukan strategi reasoning terbaik.

        Prioritas keputusan:

        1. Rule bahasa
        2. Response Type
        3. Intent
        4. General
        """

        question = self._normalize(context.question)

        response_type = self._normalize(
            context.response_type
        )

        intent = self._normalize(
            context.intent
        )

        # --------------------------------------------------
        # STEP 1
        # Rule bahasa memiliki prioritas tertinggi
        # --------------------------------------------------

        matched_rule = self._match_rule(
            question
        )

        if matched_rule is not None:

            return StrategyDecision(
                reasoning_type=matched_rule.rule.reasoning_type,
                confidence=matched_rule.rule.confidence,
                reasons=(
                    (
                        f"Rule '{matched_rule.rule.name}' "
                        f"cocok menggunakan "
                        f"{matched_rule.match_type}: "
                        f"{matched_rule.matched_pattern}"
                    ),
                ),
                matched_rule=matched_rule.rule.name,
            )

        # --------------------------------------------------
        # STEP 2
        # Gunakan response type
        # --------------------------------------------------

        mapped_response = self.RESPONSE_TYPE_MAP.get(
            response_type
        )

        if mapped_response is not None:

            return StrategyDecision(
                reasoning_type=mapped_response,
                confidence=0.75,
                reasons=(
                    (
                        "Tidak ada rule bahasa yang cocok. "
                        f"Menggunakan response_type "
                        f"'{response_type}'."
                    ),
                ),
                matched_rule="response_type",
            )

        # --------------------------------------------------
        # STEP 3
        # Gunakan intent
        # --------------------------------------------------

        mapped_intent = self.INTENT_MAP.get(
            intent
        )

        if mapped_intent is not None:

            return StrategyDecision(
                reasoning_type=mapped_intent,
                confidence=0.70,
                reasons=(
                    (
                        "Tidak ada rule bahasa yang cocok. "
                        f"Menggunakan intent "
                        f"'{intent}'."
                    ),
                ),
                matched_rule="intent",
            )

        # --------------------------------------------------
        # STEP 4
        # General fallback
        # --------------------------------------------------

        return StrategyDecision(
            reasoning_type=ReasoningType.GENERAL,
            confidence=self.BASE_FALLBACK_CONFIDENCE,
            reasons=(
                (
                    "Tidak ditemukan pola bahasa, "
                    "response type, ataupun intent."
                ),
            ),
            matched_rule=None,
        )

    # ==========================================================
    # RULE MATCHING
    # ==========================================================

    def _match_rule(
        self,
        question: str,
    ) -> RuleMatch | None:
        """
        Mengambil rule pertama
        berdasarkan prioritas.

        Rule dengan priority lebih tinggi
        akan diperiksa lebih dahulu.
        """

        sorted_rules = sorted(
            self.RULES,
            key=lambda rule: rule.priority,
            reverse=True,
        )

        for rule in sorted_rules:

            phrase = self._match_phrase(
                question,
                rule,
            )

            if phrase is not None:

                return RuleMatch(
                    rule=rule,
                    matched_pattern=phrase,
                    match_type="phrase",
                )

            regex = self._match_regex(
                question,
                rule,
            )

            if regex is not None:

                return RuleMatch(
                    rule=rule,
                    matched_pattern=regex,
                    match_type="regex",
                )

        return None

        # ==========================================================
    # PHRASE MATCHING
    # ==========================================================

    def _match_phrase(
        self,
        question: str,
        rule: ReasoningRule,
    ) -> str | None:
        """
        Mengembalikan phrase pertama yang cocok.
        """

        for phrase in rule.phrase_patterns:

            if self._contains_phrase(
                question,
                phrase,
            ):
                return phrase

        return None

    # ==========================================================
    # REGEX MATCHING
    # ==========================================================

    def _match_regex(
        self,
        question: str,
        rule: ReasoningRule,
    ) -> str | None:
        """
        Mengembalikan regex pertama yang cocok.
        """

        for pattern in rule.regex_patterns:

            if re.search(
                pattern,
                question,
                flags=re.IGNORECASE,
            ):
                return pattern

        return None

    # ==========================================================
    # TEXT UTILITIES
    # ==========================================================

    @staticmethod
    def _normalize(
        value: str | None,
    ) -> str:
        """
        Normalisasi sederhana.
        """

        if value is None:
            return ""

        return (
            value
            .strip()
            .lower()
        )

    @staticmethod
    def _contains_phrase(
        question: str,
        phrase: str,
    ) -> bool:
        """
        Mengecek apakah seluruh kata dalam phrase
        muncul berurutan.

        Contoh:

        phrase:
            "apa itu"

        cocok:

            apa itu xgboost

        tidak cocok:

            apa sebenarnya itu
        """

        question_words = question.split()
        phrase_words = phrase.split()

        if len(phrase_words) > len(question_words):
            return False

        max_start = (
            len(question_words)
            - len(phrase_words)
            + 1
        )

        for start in range(max_start):

            candidate = question_words[
                start:start + len(phrase_words)
            ]

            if candidate == phrase_words:
                return True

        return False

    # ==========================================================
    # DEBUG
    # ==========================================================

    def explain(
        self,
        context: ReasoningContext,
    ) -> dict[str, object]:
        """
        Menampilkan alasan pemilihan strategy.

        Berguna ketika debugging.
        """

        decision = self.select(
            context
        )

        return decision.to_dict()

    # ==============================================================
# GLOBAL SELECTOR INSTANCE
# ==============================================================

reasoning_strategy_selector = ReasoningStrategySelector()


# ==============================================================
# PUBLIC FUNCTIONS
# ==============================================================

def select_reasoning_strategy(
    context: ReasoningContext,
) -> StrategyDecision:
    """
    Fungsi publik untuk memilih strategi reasoning.

    Fungsi ini menjadi entry point utama yang dipanggil
    oleh module lain seperti reasoning_engine.py.
    """

    return reasoning_strategy_selector.select(context)


def explain_reasoning_strategy(
    context: ReasoningContext,
) -> dict[str, object]:
    """
    Mengembalikan hasil pemilihan strategi dalam bentuk dictionary.

    Cocok digunakan untuk debugging dan testing.
    """

    return reasoning_strategy_selector.explain(context)


# ==============================================================
# MODULE EXPORTS
# ==============================================================

__all__ = [
    "ReasoningRule",
    "RuleMatch",
    "StrategyDecision",
    "ReasoningStrategySelector",
    "reasoning_strategy_selector",
    "select_reasoning_strategy",
    "explain_reasoning_strategy",
]