from __future__ import annotations

import math
import re
from dataclasses import asdict, dataclass, field, is_dataclass
from enum import Enum
from typing import Any, Iterable

from assistant.reasoning_types import ReasoningContext, ReasoningType


class SupportType(str, Enum):
    """
    Jenis dukungan yang diberikan oleh sebuah evidence.
    """

    METRIC = "metric"
    FACT = "fact"
    DEFINITION = "definition"
    COMPARISON = "comparison"
    RECOMMENDATION = "recommendation"
    RULE = "rule"
    WORKFLOW = "workflow"
    RISK = "risk"
    GENERAL = "general"


@dataclass(slots=True)
class EvidenceItem:
    """
    Satu evidence yang telah dibersihkan dan dinilai.

    Attributes:
        content:
            Isi utama evidence.

        source:
            Sumber evidence, misalnya knowledge base, model metrics,
            live data, atau recommendation engine.

        support_type:
            Kategori dukungan evidence.

        relevance_score:
            Tingkat relevansi evidence terhadap pertanyaan.

        source_score:
            Skor awal dari retriever atau ranking system.

        confidence:
            Tingkat keyakinan evidence setelah seluruh skor digabungkan.

        rank:
            Posisi evidence setelah pengurutan.

        corroboration_count:
            Jumlah evidence lain yang mendukung informasi serupa.
        
        conflicts_with:
            Daftar rank atau identifier evidence lain yang terdeteksi
            bertentangan dengan evidence ini.
        
         metadata:
            Informasi tambahan dari sumber evidence.

    """

    content: str
    source: str
    support_type: SupportType = SupportType.GENERAL
    relevance_score: float = 0.0
    source_score: float = 0.0
    confidence: float = 0.0
    rank: int = 0
    corroboration_count: int = 0
    conflicts_with: list[int] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "content": self.content,
            "source": self.source,
            "support_type": self.support_type.value,
            "relevance_score": round(
                self.relevance_score,
                4,
            ),
            "source_score": round(
                self.source_score,
                4,
            ),
            "confidence": round(
                self.confidence,
                4,
            ),
            "rank": self.rank,
            "corroboration_count": (
                self.corroboration_count
            ),
            "conflicts_with": list(
                self.conflicts_with
            ),
            "metadata": dict(
                self.metadata
            ),
        }
    


@dataclass(slots=True)
class EvidencePackage:
    """
    Paket evidence yang dikirim ke Reasoning Engine.
    """

    items: list[EvidenceItem] = field(default_factory=list)
    overall_confidence: float = 0.0
    coverage: float = 0.0
    total_candidates: int = 0
    duplicates_removed: int = 0
    rejected_items: int = 0
    metadata: dict[str, Any] = field(default_factory=dict)

    @property
    def is_empty(self) -> bool:
        return not self.items

    @property
    def evidence_count(self) -> int:
        return len(self.items)

    def to_dict(self) -> dict[str, Any]:
        return {
            "items": [item.to_dict() for item in self.items],
            "overall_confidence": round(self.overall_confidence, 4),
            "coverage": round(self.coverage, 4),
            "total_candidates": self.total_candidates,
            "evidence_count": self.evidence_count,
            "duplicates_removed": self.duplicates_removed,
            "rejected_items": self.rejected_items,
            "metadata": self.metadata,
        }


class EvidenceBuilder:
    """
    Mengubah knowledge mentah menjadi evidence terstruktur.

    Pipeline:

        knowledge candidates
            ↓
        extraction
            ↓
        cleaning
            ↓
        duplicate removal
            ↓
        support-type detection
            ↓
        relevance scoring
            ↓
        confidence calculation
            ↓
        sorting and limiting
            ↓
        EvidencePackage
    """

    DEFAULT_MAX_ITEMS = 5
    DEFAULT_MIN_RELEVANCE = 0.08
    DUPLICATE_SIMILARITY_THRESHOLD = 0.88

    CONTENT_KEYS: tuple[str, ...] = (
        "content",
        "text",
        "answer",
        "description",
        "knowledge",
        "document",
        "chunk",
        "value",
        "message",
    )

    SOURCE_KEYS: tuple[str, ...] = (
        "source",
        "title",
        "name",
        "document_name",
        "file_name",
        "category",
        "origin",
    )

    SCORE_KEYS: tuple[str, ...] = (
        "score",
        "relevance_score",
        "similarity",
        "similarity_score",
        "ranking_score",
        "confidence",
        "distance_score",
    )

    METRIC_PATTERNS: tuple[str, ...] = (
        r"\bmae\b",
        r"\brmse\b",
        r"\bmse\b",
        r"\br2\b",
        r"\br²\b",
        r"\baccuracy\b",
        r"\bakurasi\b",
        r"\bprecision\b",
        r"\brecall\b",
        r"\bf1(?:-score)?\b",
        r"\bmape\b",
        r"\broc\b",
        r"\bauc\b",

         # Persentase
        r"\b\d+(?:[.,]\d+)?\s*%",
    )

    RISK_TERMS: tuple[str, ...] = (
        "risiko",
        "risk",
        "bahaya",
        "kendala",
        "kelemahan",
        "kegagalan",
        "ancaman",
        "error",
    )

    RECOMMENDATION_TERMS: tuple[str, ...] = (
        "sebaiknya",
        "disarankan",
        "direkomendasikan",
        "rekomendasi",
        "perlu dilakukan",
        "harus dilakukan",
        "solusi",
    )

    DEFINITION_TERMS: tuple[str, ...] = (
        "adalah",
        "merupakan",
        "didefinisikan sebagai",
        "pengertian",
        "definisi",
        "refers to",
        "is a",
    )

    WORKFLOW_TERMS: tuple[str, ...] = (
        "langkah",
        "tahapan",
        "proses",
        "alur",
        "kemudian",
        "selanjutnya",
        "pertama",
        "kedua",
    )

    COMPARISON_TERMS: tuple[str, ...] = (
        "dibandingkan",
        "lebih tinggi",
        "lebih rendah",
        "lebih baik",
        "lebih buruk",
        "perbedaan",
        "sementara",
        "sedangkan",
        "versus",
    )

    def build(
        self,
        context: ReasoningContext,
        reasoning_type: ReasoningType | None = None,
        max_items: int | None = None,
        min_relevance: float | None = None,
    ) -> EvidencePackage:
        """
        Membuat EvidencePackage dari ReasoningContext.

        Args:
            context:
                Konteks reasoning yang berisi knowledge, ranking,
                recommendations, risks, dan live data.

            reasoning_type:
                Strategi reasoning yang sudah dipilih.
                Jika tidak diberikan, digunakan GENERAL.

            max_items:
                Jumlah maksimal evidence yang dikembalikan.

            min_relevance:
                Batas minimal relevansi evidence.

        Returns:
            EvidencePackage yang siap digunakan Reasoning Engine.
        """

        selected_reasoning_type = reasoning_type or ReasoningType.GENERAL
        selected_max_items = max_items or self.DEFAULT_MAX_ITEMS

        selected_min_relevance = (
            self.DEFAULT_MIN_RELEVANCE
            if min_relevance is None
            else self._clamp(min_relevance)
        )

        question = self._clean_text(context.question)

        raw_candidates = self._collect_candidates(context)
        total_candidates = len(raw_candidates)

        prepared_items: list[EvidenceItem] = []
        rejected_items = 0

        for candidate in raw_candidates:
            item = self._prepare_candidate(
                candidate=candidate,
                question=question,
                reasoning_type=selected_reasoning_type,
            )

            if item is None:
                rejected_items += 1
                continue

            if item.relevance_score < selected_min_relevance:
                rejected_items += 1
                continue

            prepared_items.append(item)

        unique_items, duplicates_removed = self._remove_duplicates(
            prepared_items
        )
        
        unique_items, duplicates_removed = self._remove_duplicates(
            prepared_items
        )

        final_items = self._select_diverse_items(
            unique_items,
            max_items=selected_max_items,
        )

        for index, item in enumerate(final_items, start=1):
            item.rank = index

        overall_confidence = self._calculate_overall_confidence(
            final_items
        )

        coverage = self._calculate_coverage(
            items=final_items,
            reasoning_type=selected_reasoning_type,
        )

        return EvidencePackage(
            items=final_items,
            overall_confidence=overall_confidence,
            coverage=coverage,
            total_candidates=total_candidates,
            duplicates_removed=duplicates_removed,
            rejected_items=rejected_items,
            metadata={
                "reasoning_type": selected_reasoning_type.value,
                "max_items": selected_max_items,
                "min_relevance": selected_min_relevance,
            },
        )
    def _apply_corroboration(
        self,
        items: list[EvidenceItem],
        ) -> None:
        """
        Menghitung dukungan silang antar-evidence dari sumber berbeda.

        Evidence yang memiliki isi serupa akan mendapatkan:
        - kenaikan corroboration_count
        - bonus confidence kecil
        """

        if not items:
            return

        for item in items:
            item.corroboration_count = 0

        if len(items) < 2:
            return

        for left_index, left_item in enumerate(items):
            for right_item in items[left_index + 1:]:
                if self._same_source(
                    left_item.source,
                    right_item.source,
                ):
                    continue

                similarity = self._calculate_text_similarity(
                    left_item.content,
                    right_item.content,
                )

                if similarity < 0.55:
                    continue

                left_item.corroboration_count += 1
                right_item.corroboration_count += 1

        for item in items:
            bonus = min(
                item.corroboration_count * 0.03,
                0.10,
            )

            item.confidence = min(
                max(item.confidence + bonus, 0.0),
                1.0,
            )
    @staticmethod
    def _same_source(
        first_source: str,
        second_source: str,
     ) -> bool:
        """
        Memeriksa apakah dua evidence berasal dari sumber yang sama.
        """

        return (
            first_source.strip().lower()
            == second_source.strip().lower()
        )

    def _calculate_text_similarity(
        self,
        first_text: str,
        second_text: str,
        ) -> float:
        """
        Menghitung kemiripan teks menggunakan Jaccard similarity.
        """

        first_tokens = self._tokenize_for_similarity(
            first_text
        )
        second_tokens = self._tokenize_for_similarity(
            second_text
        )

        if not first_tokens or not second_tokens:
            return 0.0

        intersection = first_tokens & second_tokens
        union = first_tokens | second_tokens

        if not union:
            return 0.0

        return len(intersection) / len(union)

    @staticmethod
    def _tokenize_for_similarity(
        text: str,
    ) -> set[str]:
        """
        Menormalisasi teks menjadi sekumpulan token penting.
        """

        cleaned_text = text.lower()

        punctuation = ".,:;!?()[]{}\"'"

        tokens = {
            token.strip(punctuation)
            for token in cleaned_text.split()
        }

        stopwords = {
            "yang",
            "dan",
            "atau",
            "adalah",
            "dengan",
            "untuk",
            "dari",
            "pada",
            "di",
            "ke",
            "ini",
            "itu",
            "sebuah",
            "sekitar",
        }

        return {
            token
            for token in tokens
            if token
            and token not in stopwords
            and len(token) > 1
        }

    def _select_diverse_items(
        self,
        items: list[EvidenceItem],
        *,
        max_items: int,
        ) -> list[EvidenceItem]:
        """
        Memilih evidence dengan memprioritaskan keragaman sumber.

        Putaran pertama mengambil evidence terbaik dari setiap source.
        Jika slot masih tersedia, evidence berikutnya diambil berdasarkan
        ranking global.
        """

        if max_items <= 0 or not items:
            return []

        sorted_items = sorted(
            items,
            key=lambda item: (
                item.confidence,
                item.relevance_score,
                item.source_score,
            ),
            reverse=True,
        )

        selected: list[EvidenceItem] = []
        selected_ids: set[int] = set()
        seen_sources: set[str] = set()

        # Putaran pertama: satu evidence terbaik per source.
        for item in sorted_items:
            normalized_source = item.source.strip().lower()

            if normalized_source in seen_sources:
                continue

            selected.append(item)
            selected_ids.add(id(item))
            seen_sources.add(normalized_source)

            if len(selected) >= max_items:
                return selected

        # Putaran kedua: isi slot tersisa berdasarkan ranking global.
        for item in sorted_items:
            if id(item) in selected_ids:
                continue

            selected.append(item)

            if len(selected) >= max_items:
                break

        return selected

    def _collect_candidates(
        self,
        context: ReasoningContext,
    ) -> list[dict[str, Any]]:
        """
        Mengumpulkan seluruh kandidat evidence dari ReasoningContext.
        """

        candidates: list[dict[str, Any]] = []

        candidates.extend(
            self._convert_collection(
                values=context.knowledges,
                default_source="knowledge_base",
                category="knowledge",
            )
        )

        candidates.extend(
            self._convert_collection(
                values=context.ranking,
                default_source="knowledge_ranking",
                category="ranking",
            )
        )

        candidates.extend(
            self._convert_collection(
                values=context.recommendations,
                default_source="recommendation_engine",
                category="recommendation",
            )
        )

        candidates.extend(
            self._convert_collection(
                values=context.risks,
                default_source="risk_analysis",
                category="risk",
            )
        )

        candidates.extend(
            self._convert_collection(
                values=self._extract_live_data_records(
                    context.live_data
                ),
                default_source="live_data",
                category="live_data",
            )
        )

        return candidates

    def _convert_collection(
        self,
        values: Any,
        default_source: str,
        category: str,
    ) -> list[dict[str, Any]]:
        """
        Mengubah berbagai bentuk data menjadi list dictionary.
        """

        if values is None:
            return []

        if isinstance(values, dict):
            iterable: Iterable[Any] = [values]

        elif isinstance(values, str):
            iterable = [values]

        elif isinstance(values, Iterable):
            iterable = values

        else:
            iterable = [values]

        converted: list[dict[str, Any]] = []

        for value in iterable:
            candidate = self._to_candidate_dict(value)

            if not candidate:
                continue

            candidate.setdefault("source", default_source)
            candidate.setdefault("category", category)

            converted.append(candidate)

        return converted

    def _extract_live_data_records(
        self,
        live_data: Any,
    ) -> list[Any] | tuple[Any, ...]:
        """
         Mengambil hanya record live data yang boleh
        dipromosikan menjadi kandidat evidence.

        Metadata snapshot tetap menjadi context operasional
        dan tidak boleh masuk ke evidence pipeline.
        """

        if not isinstance(
            live_data,
            dict,
        ):
            return []

        records = live_data.get(
            "records",
            [],
        )

        if not isinstance(
            records,
            (list, tuple),
        ):
             return []

        return records

    def _to_candidate_dict(
        self,
        value: Any,
    ) -> dict[str, Any]:
        """
        Mengubah object, dataclass, dictionary, atau string
        menjadi dictionary kandidat evidence.
        """

        if value is None:
            return {}

        if isinstance(value, dict):
            return dict(value)

        if isinstance(value, str):
            return {"content": value}

        if is_dataclass(value) and not isinstance(value, type):
            return asdict(value)

        if hasattr(value, "to_dict") and callable(value.to_dict):
            result = value.to_dict()

            if isinstance(result, dict):
                return result

        if hasattr(value, "__dict__"):
            return {
                key: item
                for key, item in vars(value).items()
                if not key.startswith("_")
            }

        return {"content": str(value)}

    def _prepare_candidate(
        self,
        candidate: dict[str, Any],
        question: str,
        reasoning_type: ReasoningType,
    ) -> EvidenceItem | None:
        """
        Membersihkan dan memberi skor pada satu kandidat.
        """

        content = self._extract_content(candidate)

        if not content:
            return None

        source = self._extract_source(candidate)
        source_score = self._extract_source_score(candidate)

        support_type = self._detect_support_type(
            content=content,
            candidate=candidate,
            reasoning_type=reasoning_type,
        )

        relevance_score = self._calculate_relevance(
            question=question,
            content=content,
            support_type=support_type,
            reasoning_type=reasoning_type,
        )

        confidence = self._calculate_item_confidence(
            relevance_score=relevance_score,
            source_score=source_score,
            support_type=support_type,
            reasoning_type=reasoning_type,
        )

        metadata = self._extract_metadata(candidate)

        return EvidenceItem(
            content=content,
            source=source,
            support_type=support_type,
            relevance_score=relevance_score,
            source_score=source_score,
            confidence=confidence,
            metadata=metadata,
        )

    def _extract_content(
        self,
        candidate: dict[str, Any],
    ) -> str:
        """
        Mengambil konten utama dari kandidat.
        """

        for key in self.CONTENT_KEYS:
            value = candidate.get(key)

            if value is None:
                continue

            if isinstance(value, str):
                cleaned = self._clean_text(value)

                if cleaned:
                    return cleaned

            elif isinstance(value, (int, float, bool)):
                return str(value)

        excluded_keys = {
            *self.SOURCE_KEYS,
            *self.SCORE_KEYS,
            "metadata",
            "category",
            "id",
            "rank",
        }

        useful_parts: list[str] = []

        for key, value in candidate.items():
            if key in excluded_keys or value is None:
                continue

            if isinstance(value, (str, int, float, bool)):
                useful_parts.append(f"{key}: {value}")

        return self._clean_text(". ".join(useful_parts))

    def _extract_source(
        self,
        candidate: dict[str, Any],
    ) -> str:
        """
        Mengambil nama sumber evidence.
        """

        for key in self.SOURCE_KEYS:
            value = candidate.get(key)

            if value is not None and str(value).strip():
                return self._clean_text(str(value))

        return "unknown"

    def _extract_source_score(
        self,
        candidate: dict[str, Any],
    ) -> float:
        """
        Mengambil skor awal dari candidate.
        """

        for key in self.SCORE_KEYS:
            value = candidate.get(key)

            score = self._safe_float(value)

            if score is not None:
                return self._normalize_score(score)

        return 0.50

    def _extract_metadata(
        self,
        candidate: dict[str, Any],
    ) -> dict[str, Any]:
        """
        Menyimpan informasi tambahan yang bukan content/source/score.
        """

        ignored_keys = {
            *self.CONTENT_KEYS,
            *self.SOURCE_KEYS,
            *self.SCORE_KEYS,
        }

        metadata: dict[str, Any] = {}

        nested_metadata = candidate.get("metadata")

        if isinstance(nested_metadata, dict):
            metadata.update(nested_metadata)

        for key, value in candidate.items():
            if key in ignored_keys or key == "metadata":
                continue

            metadata[key] = value

        return metadata

    def _detect_support_type(
        self,
        content: str,
        candidate: dict[str, Any],
        reasoning_type: ReasoningType,
    ) -> SupportType:
        """
        Menentukan jenis evidence berdasarkan category,
        isi evidence, dan reasoning type.
        """

        category = self._clean_text(
            str(candidate.get("category", ""))
        )

        if category == "recommendation":
            return SupportType.RECOMMENDATION

        if category == "risk":
            return SupportType.RISK

        normalized = content.lower()

        if self._contains_regex(normalized, self.METRIC_PATTERNS):
            return SupportType.METRIC

        if self._contains_term(normalized, self.RISK_TERMS):
            return SupportType.RISK

        if self._contains_term(normalized, self.RECOMMENDATION_TERMS):
            return SupportType.RECOMMENDATION

        if self._contains_term(normalized, self.COMPARISON_TERMS):
            return SupportType.COMPARISON

        if self._contains_term(normalized, self.WORKFLOW_TERMS):
            return SupportType.WORKFLOW

        if self._contains_term(normalized, self.DEFINITION_TERMS):
            return SupportType.DEFINITION

        reasoning_mapping = {
            ReasoningType.DEFINITION: SupportType.DEFINITION,
            ReasoningType.COMPARISON: SupportType.COMPARISON,
            ReasoningType.RECOMMENDATION: SupportType.RECOMMENDATION,
            ReasoningType.WORKFLOW: SupportType.WORKFLOW,
        }

        return reasoning_mapping.get(
            reasoning_type,
            SupportType.FACT,
        )

    def _calculate_relevance(
        self,
        question: str,
        content: str,
        support_type: SupportType,
        reasoning_type: ReasoningType,
    ) -> float:
        """
        Menghitung relevansi berbasis kemiripan token
        dan kesesuaian tipe evidence.
        """

        question_tokens = self._tokenize(question)
        content_tokens = self._tokenize(content)

        if not question_tokens or not content_tokens:
            lexical_score = 0.0

        else:
            intersection = question_tokens.intersection(content_tokens)
            union = question_tokens.union(content_tokens)

            jaccard_score = (
                len(intersection) / len(union)
                if union
                else 0.0
            )

            question_coverage = (
                len(intersection) / len(question_tokens)
                if question_tokens
                else 0.0
            )

            lexical_score = (
                jaccard_score * 0.45
                + question_coverage * 0.55
            )

        type_bonus = self._get_type_bonus(
            support_type=support_type,
            reasoning_type=reasoning_type,
        )

        numeric_bonus = 0.08 if self._contains_number(content) else 0.0

        length_bonus = self._calculate_length_bonus(content)

        relevance = (
            lexical_score * 0.72
            + type_bonus
            + numeric_bonus
            + length_bonus
        )
        shared_tokens = len(question_tokens.intersection(content_tokens))

        if shared_tokens == 0:
            relevance *= 0.30

        elif shared_tokens == 1:
            relevance *= 0.60

        return self._clamp(relevance)

    def _calculate_item_confidence(
        self,
        relevance_score: float,
        source_score: float,
        support_type: SupportType,
        reasoning_type: ReasoningType,
    ) -> float:
        """
        Menggabungkan relevance, source score,
        dan kecocokan support type.
        """

        type_alignment = self._get_type_alignment(
            support_type=support_type,
            reasoning_type=reasoning_type,
        )

        confidence = (
            relevance_score * 0.55
            + source_score * 0.30
            + type_alignment * 0.15
        )

        return self._clamp(confidence)

    def _remove_duplicates(
        self,
        items: list[EvidenceItem],
    ) -> tuple[list[EvidenceItem], int]:
        """
        Menghapus evidence identik atau sangat mirip.

        Evidence dengan confidence lebih tinggi dipertahankan.
        """

        sorted_items = sorted(
            items,
            key=lambda item: item.confidence,
            reverse=True,
        )

        unique_items: list[EvidenceItem] = []
        duplicates_removed = 0

        for candidate in sorted_items:
            is_duplicate = any(
                self._text_similarity(
                    candidate.content,
                    existing.content,
                )
                >= self.DUPLICATE_SIMILARITY_THRESHOLD
                for existing in unique_items
            )

            if is_duplicate:
                duplicates_removed += 1
                continue

            unique_items.append(candidate)

        return unique_items, duplicates_removed

    def _calculate_overall_confidence(
        self,
        items: list[EvidenceItem],
    ) -> float:
        """
        Menghitung confidence keseluruhan evidence package.
        """

        if not items:
            return 0.0

        weights = [
            1.0 / math.sqrt(index)
            for index in range(1, len(items) + 1)
        ]

        weighted_sum = sum(
            item.confidence * weight
            for item, weight in zip(items, weights)
        )

        total_weight = sum(weights)

        confidence = weighted_sum / total_weight

        evidence_bonus = min(len(items) * 0.025, 0.10)

        return self._clamp(confidence + evidence_bonus)

    def _calculate_coverage(
        self,
        items: list[EvidenceItem],
        reasoning_type: ReasoningType,
    ) -> float:
        """
        Mengukur apakah evidence cukup beragam untuk reasoning type.
        """

        if not items:
            return 0.0

        unique_types = {
            item.support_type
            for item in items
        }

        quantity_score = min(
            len(items) / self.DEFAULT_MAX_ITEMS,
            1.0,
        )

        diversity_score = min(
            len(unique_types) / 3,
            1.0,
        )

        aligned_items = sum(
            1
            for item in items
            if self._get_type_alignment(
                item.support_type,
                reasoning_type,
            )
            >= 0.75
        )

        alignment_score = aligned_items / len(items)

        coverage = (
            quantity_score * 0.25
            + diversity_score * 0.35
            + alignment_score * 0.40
        )

        return self._clamp(coverage)

    def _get_type_bonus(
        self,
        support_type: SupportType,
        reasoning_type: ReasoningType,
    ) -> float:
        """
        Bonus relevansi berdasarkan kesesuaian tipe.
        """

        alignment = self._get_type_alignment(
            support_type,
            reasoning_type,
        )

        return alignment * 0.15

    @staticmethod
    def _get_type_alignment(
        support_type: SupportType,
        reasoning_type: ReasoningType,
    ) -> float:
        """
        Nilai kesesuaian support type dengan reasoning type.
        """

        preferred_types: dict[
            ReasoningType,
            tuple[SupportType, ...],
        ] = {
            ReasoningType.DEFINITION: (
                SupportType.DEFINITION,
                SupportType.FACT,
            ),
            ReasoningType.COMPARISON: (
                SupportType.COMPARISON,
                SupportType.METRIC,
                SupportType.FACT,
            ),
            ReasoningType.CAUSE_EFFECT: (
                SupportType.FACT,
                SupportType.METRIC,
                SupportType.RISK,
            ),
            ReasoningType.RECOMMENDATION: (
                SupportType.RECOMMENDATION,
                SupportType.RISK,
                SupportType.FACT,
            ),
            ReasoningType.WORKFLOW: (
                SupportType.WORKFLOW,
                SupportType.RULE,
                SupportType.FACT,
            ),
            ReasoningType.MULTI_EVIDENCE: (
                SupportType.METRIC,
                SupportType.FACT,
                SupportType.COMPARISON,
            ),
            ReasoningType.DECISION_JUSTIFICATION: (
                SupportType.METRIC,
                SupportType.COMPARISON,
                SupportType.FACT,
            ),
            ReasoningType.GENERAL: (
                SupportType.FACT,
                SupportType.GENERAL,
                SupportType.DEFINITION,
            ),
        }

        preferred = preferred_types.get(
            reasoning_type,
            (SupportType.FACT,),
        )

        if support_type == preferred[0]:
            return 1.0

        if support_type in preferred:
            return 0.80

        if support_type == SupportType.GENERAL:
            return 0.50

        return 0.35

    @staticmethod
    def _calculate_length_bonus(
        content: str,
    ) -> float:
        """
        Memberikan bonus kecil untuk evidence yang cukup informatif,
        tanpa mengutamakan teks yang terlalu panjang.
        """

        word_count = len(content.split())

        if 8 <= word_count <= 80:
            return 0.05

        if 4 <= word_count < 8:
            return 0.025

        if word_count > 150:
            return -0.03

        return 0.0

    def _text_similarity(
        self,
        first: str,
        second: str,
    ) -> float:
        """
        Menghitung kemiripan dua evidence menggunakan token Jaccard.
        """

        first_tokens = self._tokenize(first)
        second_tokens = self._tokenize(second)

        if not first_tokens or not second_tokens:
            return 0.0

        intersection = first_tokens.intersection(second_tokens)
        union = first_tokens.union(second_tokens)

        return (
            len(intersection) / len(union)
            if union
            else 0.0
        )

    @staticmethod
    def _tokenize(
        text: str,
    ) -> set[str]:
        """
        Tokenisasi sederhana dengan penghapusan stop words umum.
        """

        stop_words = {
            "yang",
            "dan",
            "atau",
            "di",
            "ke",
            "dari",
            "untuk",
            "pada",
            "dengan",
            "adalah",
            "ini",
            "itu",
            "sebagai",
            "dalam",
            "the",
            "a",
            "an",
            "of",
            "to",
            "in",
            "for",
            "and",
            "or",
            "is",
            "are",
        }

        tokens = re.findall(
            r"[a-zA-Z0-9_]+",
            text.lower(),
        )

        return {
            token
            for token in tokens
            if len(token) > 1 and token not in stop_words
        }

    @staticmethod
    def _clean_text(
        value: str | None,
    ) -> str:
        """
        Membersihkan spasi dan karakter kosong.
        """

        if value is None:
            return ""

        return re.sub(
            r"\s+",
            " ",
            str(value),
        ).strip()

    @staticmethod
    def _contains_number(
        text: str,
    ) -> bool:
        return bool(
            re.search(
                r"\b\d+(?:[.,]\d+)?\b",
                text,
            )
        )

    @staticmethod
    def _contains_term(
        text: str,
        terms: tuple[str, ...],
    ) -> bool:
        return any(
            term in text
            for term in terms
        )

    @staticmethod
    def _contains_regex(
        text: str,
        patterns: tuple[str, ...],
    ) -> bool:
        return any(
            re.search(
                pattern,
                text,
                flags=re.IGNORECASE,
            )
            is not None
            for pattern in patterns
        )

    @staticmethod
    def _safe_float(
        value: Any,
    ) -> float | None:
        """
        Mengubah value menjadi float dengan aman.
        """

        if value is None or isinstance(value, bool):
            return None

        try:
            return float(value)

        except (TypeError, ValueError):
            return None

    def _normalize_score(
        self,
        score: float,
    ) -> float:
        """
        Menormalkan berbagai bentuk skor menjadi 0 sampai 1.
        """

        if 0.0 <= score <= 1.0:
            return score

        if 1.0 < score <= 100.0:
            return score / 100.0

        if score < 0:
            return 0.0

        return 1.0

    @staticmethod
    def _clamp(
        value: float,
        minimum: float = 0.0,
        maximum: float = 1.0,
    ) -> float:
        return max(
            minimum,
            min(maximum, value),
        )


# ==============================================================
# GLOBAL INSTANCE
# ==============================================================

evidence_builder = EvidenceBuilder()


# ==============================================================
# PUBLIC FUNCTIONS
# ==============================================================

def build_evidence(
    context: ReasoningContext,
    reasoning_type: ReasoningType | None = None,
    max_items: int | None = None,
    min_relevance: float | None = None,
) -> EvidencePackage:
    """
    Entry point utama Evidence Builder.
    """

    return evidence_builder.build(
        context=context,
        reasoning_type=reasoning_type,
        max_items=max_items,
        min_relevance=min_relevance,
    )


__all__ = [
    "SupportType",
    "EvidenceItem",
    "EvidencePackage",
    "EvidenceBuilder",
    "evidence_builder",
    "build_evidence",
]