"""
Reasoning Engine

Responsible for transforming evidence into an explainable answer.

Pipeline:
    Context + Evidence
            ↓
    Resolve Reasoning Type
            ↓
    Build Reasoning Steps
            ↓
    Build Answer
            ↓
    Build Result
"""

from __future__ import annotations

from typing import Optional, List

from .reasoning_types import (ReasoningContext, ReasoningResult, ReasoningType)
from .reasoning_strategy import select_reasoning_strategy
from .evidence_builder import EvidencePackage

class ReasoningEngine:
    """
    Main reasoning engine.

    This class orchestrates the complete reasoning process.
    """
    # ==========================================================
    # PUBLIC API
    # ==========================================================

    def reason(
        self,
        context: ReasoningContext,
        evidence_package: EvidencePackage,
        reasoning_type: Optional[ReasoningType] = None,
    ) -> ReasoningResult:
        """
        Execute the reasoning pipeline.
        """

        resolved_type = self._resolve_reasoning_type(
            reasoning_type=reasoning_type,
            context=context,
        )

        reasoning_steps = self._build_reasoning_steps(
            context=context,
            evidence_package=evidence_package,
            reasoning_type=resolved_type,
        )

        answer = self._build_answer(
            context=context,
            evidence_package=evidence_package,
            reasoning_type=resolved_type,
        )

        return self._build_result(
            answer=answer,
            reasoning_type=resolved_type,
            reasoning_steps=reasoning_steps,
            context=context
        )

    # ==========================================================
    # PIPELINE
    # ==========================================================

    def _build_reasoning_steps(
        self,
        context: ReasoningContext,
        evidence_package: EvidencePackage,
        reasoning_type: ReasoningType,
    ) -> List[str]:
        """
        Generate human-readable reasoning steps.
        """

        steps = [
            "Analyze the user's question.",
            f"Select reasoning strategy: {reasoning_type.value}.",
        ]

        evidence_items = getattr(
            evidence_package,
            "items",
            [],
        )

        if evidence_items:
            evidence_count = len(evidence_items)

            steps.append(
                f"Review {evidence_count} supporting evidence."
        )
        else:
            steps.append(
                "No supporting evidence available."
            )

        steps.append(
            "Compose the final answer."
        )

        return steps
        

    def _build_answer(
        self,
        context: ReasoningContext,
        evidence_package: EvidencePackage,
        reasoning_type: ReasoningType,
    ) -> str:
        """
        Dispatch answer generation to the appropriate builder.
        """

        builders = {
            ReasoningType.GENERAL: self._build_general_answer,
            ReasoningType.DEFINITION: self._build_definition_answer,
            ReasoningType.COMPARISON: self._build_comparison_answer,
            ReasoningType.DECISION_JUSTIFICATION: self._build_decision_answer,
            ReasoningType.RECOMMENDATION: self._build_recommendation_answer,
            ReasoningType.WORKFLOW: self._build_workflow_answer,
            ReasoningType.CAUSE_EFFECT: self._build_cause_effect_answer,
            ReasoningType.MULTI_EVIDENCE: self._build_multi_evidence_answer,
    }

        builder = builders.get(
            reasoning_type,
            self._build_general_answer,
    )

        return builder(
        context=context,
        evidence_package=evidence_package,
    )

    def _build_result(
        self,
        answer: str,
        reasoning_type: ReasoningType,
        reasoning_steps: List[str],
        context : ReasoningContext,
    ) -> ReasoningResult:
        """
        Construct the final ReasoningResult.
        """

        return ReasoningResult(
            answer=answer,
            reasoning_type=reasoning_type,
            reasoning_steps=reasoning_steps,
            confidence=context.confidence,
            recommendations=list(context.recommendations),
            risks=list(context.risks),
        )

    # ==========================================================
    # ANSWER BUILDERS
    # ==========================================================

    def _build_general_answer(
        self,
        context: ReasoningContext,
        evidence_package: EvidencePackage,
    ) -> str:
        """"
        Build a general evidence-based answer
        """
        direct_answer = self._get_direct_answer(
            context
        )

        if direct_answer:
            return self._ensure_terminal_punctuation(
                direct_answer
            )
        evidence = self._prepare_evidence(
            evidence_package
        )

        if not evidence:

            body = (
                "Belum tersedia informasi yang cukup untuk menjawab pertanyaan tersebut"
            )

            return self._build_conclusion(
                body=body,
                evidence_count=0
            )

        body = self._join_evidence(
            evidence
        )

        return self._build_conclusion(
            body=body,
            evidence_count=len(evidence),
        )

    def _build_definition_answer(
        self,
        context: ReasoningContext,
        evidence_package: EvidencePackage,
    ) -> str:
        """
        Build an answer that explains the definition of a subject.
        """

        direct_answer = self._get_direct_answer(
            context
        )

        if direct_answer:
            return self._ensure_terminal_punctuation(
                direct_answer
            )

        question = getattr(
            context,
            "question",
            "",
        )

        subject = self._extract_subject(
            question
        )

        evidence = self._prepare_evidence(
            evidence_package
        )

        if not evidence:
            body = (
                "Belum tersedia informasi yang cukup "
                "untuk memberikan definisi"
            )

            return self._build_conclusion(
                body=body,
                evidence_count=0,
            )

        definition_parts: List[str] = []

        for item in evidence:
            cleaned_item = item.strip()

            if subject:
                cleaned_item = self._remove_subject(
                    text=cleaned_item,
                    subject=subject,
            ).strip()

            if cleaned_item:
                definition_parts.append(
                    cleaned_item
                )

        if not definition_parts:
            body = (
                "Belum tersedia informasi yang cukup "
                "untuk memberikan definisi"
            )

            return self._build_conclusion(
                body=body,
                evidence_count=0,
            )

        definition = self._join_evidence(
            definition_parts
        )

        if subject:
            body = (
                f"{subject} adalah {definition}"
        )
        else:
            body = (
                f"Definisi berdasarkan informasi yang tersedia adalah "
                f"{definition}"
            )

        return self._build_conclusion(
            body=body,
            evidence_count=len(definition_parts),
    )

    def _build_comparison_answer(
        self,
        context: ReasoningContext,
        evidence_package: EvidencePackage,
    ) -> str:
        """
        Build an answer that compares multiple options or subjects.
        """
        direct_answer = self._get_direct_answer(
            context
        )

        if direct_answer:
            return self._ensure_terminal_punctuation(
                direct_answer
            )
        evidence = self._prepare_evidence(
            evidence_package
        )

        if not evidence :
            body = (
                "Belum tersedia bukti yang cukup untuk melakukan perbandingan"
            )

            return self._build_conclusion(
                body=body,
                evidence_count=0
            )
        comparison_points: List[str] = []

        for index, item in enumerate(
            evidence,
            start=1,
        ):
            cleaned_item = self._ensure_terminal_punctuation(
                item
            )

            comparison_points.append(
                f"{index}. {cleaned_item}"
            )

        comparison_body = "\n". join(
            comparison_points
        )

        body = (
            "Perbandingan berdasarkan bukti yang tersedia:\n"
            f"{comparison_body}"
        )

        return self._build_conclusion(
            body=body,
            evidence_count=len(comparison_points),
        )

    def _build_decision_answer(
        self,
        context: ReasoningContext,
        evidence_package: EvidencePackage,
    ) -> str:
         """
         Build an answer that explains why a decision was made.
         """

         direct_answer = self._get_direct_answer(context)

         if direct_answer:
             return self._ensure_terminal_punctuation(
                direct_answer
        )

         question = getattr(
             context,
             "question",
             "",
         )

         subject = self._extract_subject(
            question
         )

         if not subject:
           subject = "Pilihan tersebut"

         evidence = self._prepare_evidence(
             evidence_package
         )

         if not evidence:
             body = (
                 f"Belum tersedia bukti yang cukup untuk menjelaskan "
                 f"alasan pemilihan {subject}"
        )

             return self._build_conclusion(
                body=body,
                evidence_count=0,
            )

         decision_reasons: List[str] = []

         for item in evidence:
            cleaned_item = self._remove_subject(
                text=item,
                subject=subject,
            ).strip()

            if cleaned_item:
                decision_reasons.append(
                    cleaned_item
            )

         if not decision_reasons:
            body = (
                f"Belum tersedia bukti yang cukup untuk menjelaskan "
                f"alasan pemilihan {subject}"
            )

            return self._build_conclusion(
                body=body,
                evidence_count=0,
            )

         joined_reasons = self._join_evidence(
            decision_reasons
        )

         body = (
            f"{subject} dipilih karena "
            f"{joined_reasons}"
        )

         return self._build_conclusion(
            body=body,
            evidence_count=len(decision_reasons),
        )

    def _build_recommendation_answer(
        self,
        context: ReasoningContext,
        evidence_package: EvidencePackage,
    ) -> str:
        """
        Build an answer that provides a recommendation based on available evidence.
        """

        direct_answer = self._get_direct_answer(
            context
        )

        if direct_answer:
            return self._ensure_terminal_punctuation(
                direct_answer
            )

        evidence = self._prepare_evidence(
            evidence_package
        )

        if not evidence:

            body = (
                "Belum tersedia bukti yang cukup "
                "untuk memberikan rekomendasi"
            )

            return self._build_conclusion(
                body=body,
                evidence_count=0,
            )

        recommendation = evidence[0]

        additional_reasons = evidence[1:]

        body = (
            f"Rekomendasi yang paling sesuai adalah {recommendation}"
        )

        if additional_reasons:

            body += " karena "

            body += self._join_evidence(
                additional_reasons
        )

        return self._build_conclusion(
            body=body,
            evidence_count=len(evidence),
        )

    def _build_workflow_answer(
        self,
        context: ReasoningContext,
        evidence_package: EvidencePackage,
)   -> str:
        """
        Build an answer that explains a workflow or sequence of steps.
        """

        direct_answer = self._get_direct_answer(
            context
        )

        if direct_answer:
            return self._ensure_terminal_punctuation(
                direct_answer
        )

        evidence = self._prepare_evidence(
            evidence_package
        )

        if not evidence:
            body = (
                "Belum tersedia informasi yang cukup "
                "untuk menjelaskan alur atau tahapan proses"
            )

            return self._build_conclusion(
            body=body,
            evidence_count=0,
            )

        workflow_steps: List[str] = []

        for index, item in enumerate(
             evidence,
             start=1,
        ):  
             cleaned_item = self._ensure_terminal_punctuation(
            item
        )

             workflow_steps.append(
                f"{index}. {cleaned_item}"
             )

        workflow_body = "\n".join(
            workflow_steps
        )

        body = (
             "Tahapan proses berdasarkan informasi yang tersedia:\n"
            f"{workflow_body}"
         )

        return self._build_conclusion(
            body=body,
            evidence_count=len(workflow_steps),
    )

    def _build_cause_effect_answer(
        self,
        context: ReasoningContext,
        evidence_package: EvidencePackage,
)   -> str:
        """
        Build an answer that explains causes and effects.
        """

        direct_answer = self._get_direct_answer(
            context
         )

        if direct_answer:
            return self._ensure_terminal_punctuation(
                direct_answer
            )

        evidence = self._prepare_evidence(
            evidence_package
        )

        if not evidence:

            body = (
                 "Belum tersedia bukti yang cukup untuk menjelaskan hubungan sebab akibat"
            )

            return self._build_conclusion(
                 body=body,
                 evidence_count=0,
            )

        explanation = self._join_evidence(
            evidence
        )

        body = (
             "Berdasarkan bukti yang tersedia, "
             f"{explanation}"
        )

        return self._build_conclusion(
            body=body,
            evidence_count=len(evidence),
        )

    def _build_multi_evidence_answer(
        self,
        context: ReasoningContext,
        evidence_package: EvidencePackage,
    ) -> str:
        """
        Build an answer by combining multiple pieces of evidence.
        """

        direct_answer = self._get_direct_answer(
            context
        )

        if direct_answer:
            return self._ensure_terminal_punctuation(
                direct_answer
            )

        evidence = self._prepare_evidence(
            evidence_package
        )

        if not evidence:
            body = (
                "Belum tersedia bukti yang cukup "
                "untuk menyusun jawaban menyeluruh"
            )

            return self._build_conclusion(
                body=body,
                evidence_count=0,
            )

        if len(evidence) == 1:
            body = (
                 "Berdasarkan bukti yang tersedia, "
                f"{evidence[0]}"
        )

            return self._build_conclusion(
                 body=body,
                 evidence_count=1,
            )

        evidence_points: List[str] = []

        for index, item in enumerate(
            evidence,
            start=1,
        ):
            cleaned_item = self._ensure_terminal_punctuation(
                item
            )

            evidence_points.append(
                f"{index}. {cleaned_item}"
            )

        evidence_body = "\n".join(
            evidence_points
        )

        body = (
            "Berdasarkan beberapa bukti yang tersedia:\n"
            f"{evidence_body}"
        )

        return self._build_conclusion(
            body=body,
            evidence_count=len(evidence_points),
        )

    # ==========================================================
    # SHARED HELPERS
    # ==========================================================

    def _get_direct_answer(
        self,
        context: ReasoningContext,
    )-> Optional[str]:
        """
        Return a directly available answer from the context.

        Priority:
            1. Local answer
            2. LLM answer
        """

        local_answer = getattr(
            context,
            "local_answer",
            None,
        )

        if local_answer:
            return local_answer.strip()

        llm_answer = getattr(
             context,
             "llm_answer",
             None,
         )

        if llm_answer:
         return llm_answer.strip()

        return None

    def _prepare_evidence(
        self,
        evidence_package: EvidencePackage,
    ) -> List[str]:
        """
        Extract and clean evidence contents.
        """

        evidence_items = getattr(
            evidence_package,
             "items",
             [],
         )

        cleaned: List[str] = []
        seen = set()

        for evidence_item in evidence_items:

            content = getattr(
                 evidence_item,
                 "content",
                 "",
            )

            if not isinstance(content, str):
                continue

            content = content.strip()

            if not content:
                continue

            if content in seen:
                continue

            seen.add(content)
            cleaned.append(content)

        return cleaned

        

    def _join_evidence(
        self,
        evidence: List[str],
    ) -> str:
        """
        Join evidence into a readable sentence.
        """

        if not evidence:
            return ""

        if len(evidence) == 1:
            return evidence[0]

        return "; ".join (evidence)

    def _build_conclusion(
        self,
        body: str,
        evidence_count: int,
    ) -> str:
        """
        Append a reasoning conclusion.
        """

        body = body.strip()

        if evidence_count == 0:
            conclusion = (
                " This conclusion is generated without supporting evidence. "
                )

        elif evidence_count == 1:
            conclusion = (
                " This conclusion is supported by one piece of evidence. "
                )

        else :
            conclusion = (
                f" This conclusion is supported by "
                f"{evidence_count} pieces of evidence."
            )

        return self._ensure_terminal_punctuation(
            body
        ) + conclusion

    # ==========================================================
    # UTILITIES
    # ==========================================================

    def _resolve_reasoning_type(
        self,
        reasoning_type: Optional[ReasoningType],
        context: ReasoningContext,
    ) -> ReasoningType:
        """
        Resolve reasoning type from parameter or strategy.

        priority:
            1. Explicit reasoning_type parameter
            2. Strategy-based detection
        """
        #highest priority: explicit reasoning_type parameter
        if reasoning_type is not None:
            return reasoning_type

        decision = select_reasoning_strategy(context)

        return decision.reasoning_type

        

    def _extract_subject(
        self,
        text: str,
    ) -> Optional[str]:
        """
        Extract the discussion subject from a sentence.

        This is a lightweight heuristic and can be improved later.
        """

        if not text:
            return None

        text = text.strip()

        stop_words = {
             "mengapa",
             "kenapa",
             "apa",
             "bagaimana",
             "mengapa",
             "jelaskan",
             "mengapa",
             "kenapa",
             "apa",
             "bagaimana",
             "mengapa",
             "jelaskan",
             "mengapa",
             "mengapa sistem",
             "why",
             "how",
             "what",
        }

        words = text.split()

        for word in words:
            cleaned = word.strip(".,?!:;()[]{}").lower()

            if cleaned not in stop_words:
                return word.strip(".,?!:;()[]{}")

        return None

        

    def _remove_subject(
        self,
        text: str,
        subject: str,
    ) -> str:
        """
        Remove repeated subject from evidence.
        """

        if not text:
            return ""

        if not subject:
            return text

        lowered = text.lower()
        target = subject.lower()

        if lowered.startswith(target):

            text = text[len(subject):].strip()

            if text.startswith(("adalah", "merupakan", "ialah")):
                return text

        return text

    def _ensure_terminal_punctuation(
         self,
         text: str,
    ) -> str:
        """
        Ensure sentence ends with punctuation.
        """

        if not text:
            return ""

        text = text.strip()

        if text.endswith((".", "!", "?")):
            return text

        return text + "."

reasoning_engine = ReasoningEngine()


def generate_reasoning(
    context: ReasoningContext,
    evidence_package: EvidencePackage,
    reasoning_type: Optional[ReasoningType] = None,
) -> ReasoningResult:
    """
    Public convenience function.
    """

    return reasoning_engine.reason(
        context=context,
        evidence_package=evidence_package,
        reasoning_type=reasoning_type,
    )