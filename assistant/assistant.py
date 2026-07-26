from __future__ import annotations

from collections.abc import Callable
from copy import deepcopy
from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from assistant.expert_reasoner import ExpertReasoner
from assistant.explainability_builder import (
    build_explainability_snapshot,
)
from assistant.knowledge_sufficiency import (
    evaluate_knowledge_sufficiency,
)
from assistant.llm import generate_response
from assistant.live_data.context_builder import (
    LiveDataContextBuilder,
)
from assistant.live_data.enums import (
    LiveDataType,
)
from assistant.live_data.manager import (
    LiveDataManager,
)
from assistant.live_data.query import (
    LiveDataQuery,
)
from assistant.memory.context import (
    ConversationContextBuilder,
)
from assistant.memory.domain.conversation_turn import (
    ConversationRole,
)
from assistant.memory.manager import (
    MemoryManager,
)
from assistant.prompt import build_prompt
from assistant.reasoning_types import (
    ReasoningContext,
    ReasoningResult,
)
from assistant.recommender import build_recommendations
from assistant.retriever import retrieve



class EcoRouteAssistant:
    """
    Orchestrator utama EcoRoute AI Assistant.

    Pipeline utama:

        User Question
              │
              ▼
        Knowledge Retrieval
              │
              ▼
        Recommendation Engine
              │
              ▼
        ReasoningContext
              │
              ▼
        ExpertReasoner
              │
              ├── ReasoningStrategy
              ├── EvidenceBuilder
              └── ReasoningEngine
              │
              ▼
        ReasoningResult
              │
              ▼
        Knowledge Sufficiency
              │
              ├── Local Expert Answer
              └── LLM Fallback
    """

    def __init__(
        self,
        expert_reasoner: ExpertReasoner | None = None,
        memory_manager: MemoryManager | None = None,
        context_builder: (
            ConversationContextBuilder | None
        ) = None,
        live_data_manager: (
            LiveDataManager | None
        ) = None,
        live_data_context_builder: (
            LiveDataContextBuilder | None
        ) = None,
        clock: Callable[[], datetime] | None = None,
        turn_id_factory: Callable[[], str] | None = None,
    ) -> None:
        """
        Menginisialisasi komponen utama assistant.

        Memory bersifat optional agar pemanggilan lama tetap
        backward-compatible.
        """

        if (
            context_builder is not None
            and memory_manager is None
        ):
            raise ValueError(
                "context_builder requires memory_manager."
            )
        if (
            live_data_context_builder is not None
            and live_data_manager is None
        ):
            raise ValueError(
                "live_data_context_builder requires "
                "live_data_manager."
    )

        self._expert_reasoner = (
            expert_reasoner
            if expert_reasoner is not None
            else ExpertReasoner()
        )

        self._memory_manager = memory_manager

        self._context_builder = (
            context_builder
            if context_builder is not None
            else (
                ConversationContextBuilder()
                if memory_manager is not None
                else None
            )
        )

        self._live_data_manager = live_data_manager

        self._live_data_context_builder = (
            live_data_context_builder
            if live_data_context_builder is not None
            else (
                LiveDataContextBuilder()
                if live_data_manager is not None
                else None
    )
)

        self._clock = (
            clock
            if clock is not None
            else lambda: datetime.now(
                timezone.utc
            )
        )

        self._turn_id_factory = (
            turn_id_factory
            if turn_id_factory is not None
            else lambda: str(uuid4())
        )
    @property
    def memory_manager(
        self,
    ) -> MemoryManager | None:
        return self._memory_manager

    @property
    def context_builder(
        self,
    ) -> ConversationContextBuilder | None:
        return self._context_builder

    @property
    def memory_enabled(self) -> bool:
        return (
            self._memory_manager is not None
            and self._context_builder is not None
        )
    @property
    def live_data_manager(
         self,
    ) -> LiveDataManager | None:
        return self._live_data_manager


    @property
    def live_data_context_builder(
        self,
    ) -> LiveDataContextBuilder | None:
        return self._live_data_context_builder


    @property
    def live_data_enabled(self) -> bool:
        return (
            self._live_data_manager is not None
            and self._live_data_context_builder
            is not None
    )
    
    @property
    def expert_reasoner(
        self,
    ) -> ExpertReasoner:
        """
        Mengembalikan instance ExpertReasoner yang digunakan.
        """

        return self._expert_reasoner

    def ask(
        self,
        question: str,
        *,
        conversation_id: str | None = None,
        live_data_types: tuple[
            LiveDataType,
             ...,
        ] = (),
        location_id: str | None = None,
    ) -> dict[str, Any]:
        
        """
        Memproses satu pertanyaan pengguna.

        Tahapan:

        1. Membersihkan input.
        2. Mengambil knowledge yang relevan.
        3. Menyusun rekomendasi dan risiko.
        4. Membangun ReasoningContext.
        5. Menjalankan ExpertReasoner.
        6. Mengevaluasi kecukupan jawaban lokal.
        7. Menggunakan LLM jika jawaban lokal belum cukup.
        8. Mengembalikan response dictionary.
        """

        clean_question = str(
            question or ""
        ).strip()

        if not clean_question:
            return self._build_empty_question_response()

        if not isinstance(
            live_data_types,
            tuple,
        ):
            raise TypeError(
                "live_data_types must be a tuple."
            )

        if not all(
            isinstance(
                data_type,
                LiveDataType,
            )
            for data_type in live_data_types
        ):
            raise TypeError(
                "live_data_types must contain "
                "LiveDataType values."
            )

        if (
            len(set(live_data_types))
            != len(live_data_types)
        ):
            raise ValueError(
                "live_data_types must not "
                "contain duplicates."
            )

        if (
            live_data_types
            and not self.live_data_enabled
        ):
            raise ValueError(
                "live_data_types require "
                "live_data_manager."
            )

        try:
            conversation_context = (
                self._prepare_conversation_memory(
                    conversation_id=conversation_id,
                )
            )

            self._record_user_turn(
                conversation_id=conversation_id,
                content=clean_question,
            )
            # =====================================================
            # 1. Knowledge Retrieval
            # =====================================================

            retrieval_result = retrieve(
                clean_question
            )

            if not isinstance(
                retrieval_result,
                dict,
            ):
                retrieval_result = {}

            knowledges = retrieval_result.get(
                "knowledges",
                [],
            )

            if not isinstance(
                knowledges,
                list,
            ):
                knowledges = []

            intent = str(
                retrieval_result.get(
                    "intent",
                    "general",
                )
                or "general"
            ).strip()

            ranking = retrieval_result.get(
                "ranking",
                [],
            )

            if not isinstance(
                ranking,
                list,
            ):
                ranking = []

            # =====================================================
            # 2. Recommendation Engine
            # =====================================================

            recommendation_result = (
                build_recommendations(
                    question=clean_question,
                    intent=intent,
                    knowledges=knowledges,
                )
            )

            if not isinstance(
                recommendation_result,
                dict,
            ):
                recommendation_result = {}

            recommendations = (
                recommendation_result.get(
                    "recommendations",
                    [],
                )
            )

            if not isinstance(
                recommendations,
                list,
            ):
                recommendations = []

            recommendations = [
                str(item).strip()
                for item in recommendations
                if str(item).strip()
            ]

            risks = recommendation_result.get(
                "risks",
                [],
            )

            if not isinstance(
                risks,
                list,
            ):
                risks = []

            risks = [
                str(item).strip()
                for item in risks
                if str(item).strip()
            ]
            live_data_context = (
                self._prepare_live_data_context(
                    question=clean_question,
                    intent=intent,
                    live_data_types=live_data_types,
                    conversation_id=conversation_id,
                    location_id=location_id,
                )
            )
            # =====================================================
            # 3. Build Reasoning Context
            # =====================================================

            reasoning_context = (
                self._build_reasoning_context(
                    question=clean_question,
                    intent=intent,
                    knowledges=knowledges,
                    ranking=ranking,
                    recommendations=recommendations,
                    risks=risks,
                    conversation_context=(
                        conversation_context
                    ),
                    live_data=live_data_context,
                )
            )

            # =====================================================
            # 4. Expert Reasoning
            # =====================================================

            reasoning_result = (
                self._expert_reasoner.reason(
                    reasoning_context
                )
            )

            if not isinstance(
                reasoning_result,
                ReasoningResult,
            ):
                raise TypeError(
                    "ExpertReasoner harus mengembalikan "
                    "ReasoningResult."
                )

            local_result = (
                self._adapt_reasoning_result(
                    reasoning_result=reasoning_result,
                    knowledges=knowledges,
                )
            )

            # =====================================================
            # 5. Knowledge Sufficiency
            # =====================================================

            sufficiency_result = (
                evaluate_knowledge_sufficiency(
                    question=clean_question,
                    ranking=ranking,
                    local_result=local_result,
                )
            )

            if not isinstance(
                sufficiency_result,
                dict,
            ):
                sufficiency_result = {}

            decision = str(
                sufficiency_result.get(
                    "decision",
                    "local",
                )
                or "local"
            ).strip().lower()

            confidence = self._normalize_confidence(
                sufficiency_result.get(
                    "confidence",
                    reasoning_result.confidence,
                )
            )

            sufficiency_reasons = (
                sufficiency_result.get(
                    "reasons",
                    [],
                )
            )

            if not isinstance(
                sufficiency_reasons,
                list,
            ):
                sufficiency_reasons = []

            sufficiency_reasons = [
                str(reason).strip()
                for reason in sufficiency_reasons
                if str(reason).strip()
            ]

            explainability = self._build_explainability(
                reasoning_context=reasoning_context,
                sufficiency_result=sufficiency_result,
                confidence=confidence,
            )

            # =====================================================
            # 6. Out-of-Domain Response
            # =====================================================

            if decision == "out_of_domain":
                response = (
                    self._build_out_of_domain_response(
                        ranking=ranking,
                        sufficiency_reasons=(
                            sufficiency_reasons
                        ),
                        explainability=explainability,
                    )
                )

                return self._finalize_response(
                    response=response,
                    conversation_id=conversation_id,
                )
                

            # =====================================================
            # 7. Local Expert Response
            # =====================================================

            if decision == "local":
                response = self._build_expert_response(
                    intent=intent,
                    local_result=local_result,
                    reasoning_result=reasoning_result,
                    recommendations=recommendations,
                    risks=risks,
                    ranking=ranking,
                    confidence=confidence,
                    sufficiency_reasons=(
                        sufficiency_reasons
                    ),
                    explainability=explainability,
                )

                return self._finalize_response(
                    response=response,
                    conversation_id=conversation_id,
                )

            # =====================================================
            # 8. LLM Fallback
            # =====================================================

            llm_prompt = self._build_llm_prompt(
                question=clean_question,
                response_type=local_result.get(
                    "response_type",
                    "general",
                ),
                knowledges=knowledges,
                recommendations=recommendations,
                risks=risks,
                local_answer=local_result.get(
                    "answer",
                    "",
                ),
                live_data=live_data_context,
            )

            llm_answer = str(
                generate_response(
                    llm_prompt
                )
                or ""
            ).strip()

            if not llm_answer:
                llm_answer = local_result.get(
                    "answer",
                    (
                        "Informasi yang diminta belum "
                        "dapat disusun."
                    ),
                )

            response = self._build_llm_response(
                answer=llm_answer,
                intent=intent,
                local_result=local_result,
                reasoning_result=reasoning_result,
                recommendations=recommendations,
                risks=risks,
                ranking=ranking,
                confidence=confidence,
                sufficiency_reasons=(
                    sufficiency_reasons
                ),
                explainability=explainability,
            )

            return self._finalize_response(
                response=response,
                conversation_id=conversation_id,
            )

        except Exception as error:
            return self._build_error_response(
                error
            )
            # ==========================================================
    # Helper Methods
    # ==========================================================
    def _prepare_conversation_memory(
        self,
        *,
        conversation_id: str | None,
        ) -> dict[str, Any]:
        """
        Membuat historical conversation context.

        Pertanyaan saat ini belum dicatat ketika snapshot
        dibangun sehingga tidak terjadi duplikasi dengan
        ReasoningContext.question.
        """

        if conversation_id is None:
            return {}

        normalized_id = str(
            conversation_id
        ).strip()

        if not normalized_id:
            raise ValueError(
                "conversation_id must not be blank."
            )

        if not self.memory_enabled:
            raise ValueError(
                "conversation_id requires "
                "memory_manager."
            )

        assert self._memory_manager is not None
        assert self._context_builder is not None

        store = self._memory_manager.store

        if not store.has_session(
            normalized_id
        ):
            started_at = self._now()

            self._memory_manager.start_session(
                conversation_id=normalized_id,
                started_at=started_at,
                metadata={
                    "created_by": (
                        "EcoRouteAssistant"
                    ),
                },
            )

        snapshot = (
            self._memory_manager.get_snapshot(
                normalized_id
            )
        )

        return self._context_builder.build_dict(
            snapshot=snapshot
        )

    def _record_user_turn(
        self,
        *,
        conversation_id: str | None,
        content: str,
    ) -> None:
        if conversation_id is None:
            return

        if not self.memory_enabled:
            raise ValueError(
                "conversation_id requires "
                "memory_manager."
            )

        assert self._memory_manager is not None

        self._memory_manager.record_turn(
            conversation_id=str(
                conversation_id
            ).strip(),
            turn_id=self._new_turn_id(),
            role=ConversationRole.USER,
            content=content,
            created_at=self._now(),
            metadata={
                "source": "assistant.ask",
            },
        )

    def _record_assistant_turn(
        self,
        *,
        conversation_id: str | None,
        content: str,
        answer_mode: str,
    ) -> None:
        if conversation_id is None:
            return

        if not self.memory_enabled:
            raise ValueError(
                "conversation_id requires "
                "memory_manager."
            )

        assert self._memory_manager is not None

        self._memory_manager.record_turn(
            conversation_id=str(
                conversation_id
            ).strip(),
            turn_id=self._new_turn_id(),
            role=ConversationRole.ASSISTANT,
            content=content,
            created_at=self._now(),
            metadata={
                "source": "assistant.ask",
                "answer_mode": answer_mode,
            },
        )

    def _finalize_response(
        self,
        *,
        response: dict[str, Any],
        conversation_id: str | None,
    ) -> dict[str, Any]:
        answer = str(
            response.get(
                "answer",
                "",
            )
            or ""
        ).strip()

        if answer:
            self._record_assistant_turn(
                conversation_id=conversation_id,
                content=answer,
                answer_mode=str(
                    response.get(
                        "answer_mode",
                        "unknown",
                    )
                ),
            )

        return response

    def _now(self) -> datetime:
        value = self._clock()

        if not isinstance(
            value,
            datetime,
        ):
            raise ValueError(
                "clock must return datetime."
            )

        if (
            value.tzinfo is None
            or value.utcoffset() is None
        ):
            raise ValueError(
                "clock must return a timezone-aware "
                "datetime."
            )

        return value

    def _new_turn_id(self) -> str:
        value = str(
            self._turn_id_factory()
        ).strip()

        if not value:
            raise ValueError(
                "turn_id_factory must return "
                "non-blank text."
            )

        return value

    def _build_empty_question_response(
        self,
    ) -> dict[str, Any]:
        """
        Response ketika pengguna tidak memberikan pertanyaan.
        """

        return {
            "answer": (
                "Silakan tuliskan pertanyaan mengenai "
                "EcoRoute AI."
            ),
            "intent": "general",
            "response_type": "general",
            "faq_matched": False,
            "sources": [],
            "recommendations": [],
            "risks": [],
            "ranking": [],
            "answer_mode": "empty",
            "confidence": 0.0,
            "sufficiency_reasons": [],
            "explainability": (
                self._build_explainability_fallback()
            ),
        }
    def _prepare_live_data_context(
        self,
        *,
        question: str,
        intent: str,
        live_data_types: tuple[
        LiveDataType,
        ...,
        ],
        conversation_id: str | None,
        location_id: str | None,
    ) -> dict[str, Any]:
        """
        Mengambil dan membangun live-data context
        untuk satu pertanyaan.

        Fetch hanya dijalankan ketika pengguna
        meminta minimal satu LiveDataType.
        """

        if not isinstance(
            live_data_types,
            tuple,
        ):
            raise TypeError(
                "live_data_types must be a tuple."
            )

        if not all(
            isinstance(
                data_type,
                LiveDataType,
            )
            for data_type in live_data_types
        ):
            raise TypeError(
                "live_data_types must contain "
                "LiveDataType values."
            )

        if (
            len(set(live_data_types))
            != len(live_data_types)
        ):
            raise ValueError(
                "live_data_types must not "
                "contain duplicates."
            )

        if not live_data_types:
            return {}

        if not self.live_data_enabled:
            raise ValueError(
                "live_data_types require "
                "live_data_manager."
            )

        assert (
            self._live_data_manager
            is not None
        )
        assert (
            self._live_data_context_builder
            is not None
        )

        requested_at = self._now()

        query = LiveDataQuery(
            question=question,
            intent=intent,
            requested_types=live_data_types,
            requested_at=self._now(),
            conversation_id=conversation_id,
            location_id=location_id,
            metadata={
                "source": (
                    "EcoRouteAssistant.ask"
                ),
            },
        )
        try:
            snapshot = (
                self._live_data_manager.fetch(
                    query
                )
            )

            return (
                self._live_data_context_builder
                .build(snapshot)
            )
        except Exception as error:
            return (
                self._build_live_data_fallback_context(
                    query=query,
                    error=error,
                )
            )
    def _build_live_data_fallback_context(
        self,
        *,
        query: LiveDataQuery,
         error: Exception,
    ) -> dict[str, Any]:
        """
        Membentuk konteks unavailable ketika runtime
        live-data gagal tanpa menghentikan reasoning utama.
        """

        error_message = str(
            error
        ).strip()

        if not error_message:
            error_message = (
                error.__class__.__name__
        )

        return {
            "records": [],
            "metadata": {
                "provider_name": (
                    "live_data_fallback"
                ),
                "status": "unavailable",
                "fetched_at": (
                    query.requested_at.isoformat()
                ),
                "record_count": 0,
                "errors": [
                    error_message,
                ],
                "query": {
                    "conversation_id": (
                        query.conversation_id
                    ),
                    "location_id": (
                        query.location_id
                    ),
                    "requested_types": [
                        data_type.value
                        for data_type
                        in query.requested_types
                    ],
                },
                "snapshot_metadata": {
                    "fallback": True,
                    "error_type": (
                        error.__class__.__name__
                    ),
                },
            },
        }
    def _build_reasoning_context(
        self,
        question: str,
        intent: str,
        knowledges: list[dict],
        ranking: list,
        recommendations: list[str],
        risks: list[str],
        conversation_context: (
            dict[str, Any] | None
        ) = None,
        live_data: (
            dict[str, Any] | None
        ) = None,
    ) -> ReasoningContext:

        return ReasoningContext(
            question=question,
            intent=intent,
            response_type="general",
            answer_mode="expert_reasoning",
            knowledges=knowledges,
            ranking=ranking,
            recommendations=recommendations,
            risks=risks,
            local_answer="",
            llm_answer="",
            confidence=0.0,
            conversation_context=(
                deepcopy(conversation_context)
                if conversation_context is not None
                else {}
            ),
            live_data=(
                deepcopy(live_data)
                if live_data is not None
                else {}
            ),
            metadata={
                "assistant": "EcoRouteAssistant",
                "pipeline": "expert_reasoning",
            },
        )

    def _adapt_reasoning_result(
        self,
        reasoning_result: ReasoningResult,
        knowledges: list[dict],
    ) -> dict[str, Any]:
        """
        Mengubah ReasoningResult menjadi format
        yang dipakai oleh assistant.
        """

        reasoning_type = getattr(
            reasoning_result,
            "reasoning_type",
            None,
        )

        if hasattr(reasoning_type, "value"):
            response_type = reasoning_type.value
        elif reasoning_type is None:
            response_type = "general"
        else:
            response_type = str(reasoning_type)

        return {
            "answer": (
                reasoning_result.answer.strip()
                if reasoning_result.answer
                else (
                    "Informasi yang diminta belum "
                    "tersedia."
                )
            ),
            "response_type": response_type,
            "faq_matched": False,
            "sources": self._extract_sources(
                knowledges
            ),
        }

    def _extract_sources(
        self,
        knowledges: list[dict],
    ) -> list[str]:
        """
        Mengambil daftar sumber unik.
        """

        sources: list[str] = []

        for knowledge in knowledges:

            if not isinstance(
                knowledge,
                dict,
            ):
                continue

            title = str(
                knowledge.get(
                    "title",
                    "",
                )
            ).strip()

            if (
                title
                and title not in sources
            ):
                sources.append(title)

        return sources

    def _normalize_confidence(
        self,
        confidence: Any,
    ) -> float:
        """
        Memastikan confidence selalu
        berada pada rentang 0-1.
        """

        try:
            confidence = float(
                confidence
            )
        except (
            TypeError,
            ValueError,
        ):
            return 0.0

        confidence = max(
            0.0,
            confidence,
        )

        confidence = min(
            1.0,
            confidence,
        )

        return confidence

    def _build_explainability(
        self,
        *,
        reasoning_context: ReasoningContext,
        sufficiency_result: dict[str, Any],
        confidence: float,
    ) -> dict[str, Any]:
        """
        Build a safe explainability snapshot for the current turn.

        `confidence` is the already-resolved, sufficiency-derived
        value used for `response["confidence"]` elsewhere: passing it
        through keeps the panel's "reasoning confidence" consistent
        with what the rest of the response already shows, instead of
        `ReasoningResult.confidence`, which is always 0.0 (see
        `_build_reasoning_context`).

        Explainability must never cause the main answer to fail: any
        failure while building the snapshot (including a stale or
        mocked expert_reasoner without a usable trace) falls back to
        a minimal, safe placeholder instead of raising.
        """

        try:
            snapshot = build_explainability_snapshot(
                self._expert_reasoner.last_trace,
                context=reasoning_context,
                sufficiency=sufficiency_result,
                confidence=confidence,
            )

            return snapshot.to_dict()

        except Exception:
            return self._build_explainability_fallback()

    def _build_explainability_fallback(self) -> dict[str, Any]:
        """
        Safe placeholder used whenever a real explainability
        snapshot isn't available. Deliberately contains no error
        text or internal detail.
        """

        return {"status": "unavailable"}

    def _build_out_of_domain_response(
        self,
        ranking: list,
        sufficiency_reasons: list[str],
        explainability: dict[str, Any],
    ) -> dict[str, Any]:
        """
        Response ketika pertanyaan
        berada di luar domain EcoRoute.
        """

        return {
            "answer": (
                "Maaf, EcoRoute AI Assistant hanya "
                "membahas topik mengenai "
                "EcoRoute AI, pengelolaan sampah, "
                "optimasi armada, routing, "
                "dashboard, simulator, "
                "dan machine learning."
            ),
            "intent": "out_of_domain",
            "response_type": "general",
            "faq_matched": False,
            "sources": [],
            "recommendations": [],
            "risks": [],
            "ranking": ranking,
            "answer_mode": "out_of_domain",
            "confidence": 0.0,
            "sufficiency_reasons": (
                sufficiency_reasons
            ),
            "explainability": explainability,
        }

    def _build_expert_response(
        self,
        intent: str,
        local_result: dict[str, Any],
        reasoning_result: ReasoningResult,
        recommendations: list[str],
        risks: list[str],
        ranking: list,
        confidence: float,
        sufficiency_reasons: list[str],
        explainability: dict[str, Any],
    ) -> dict[str, Any]:
        """
        Response ketika jawaban
        ExpertReasoner sudah cukup.
        """

        return {
            "answer": local_result["answer"],
            "intent": intent,
            "response_type": (
                local_result["response_type"]
            ),
            "faq_matched": (
                local_result["faq_matched"]
            ),
            "sources": (
                local_result["sources"]
            ),
            "recommendations": (
                recommendations
            ),
            "risks": risks,
            "ranking": ranking,
            "answer_mode": "expert_reasoning",
            "confidence": confidence,
            "reasoning_type": (
                reasoning_result.reasoning_type.value
            ),
            "reasoning_steps": (
                reasoning_result.reasoning_steps
            ),
            "sufficiency_reasons": (
                sufficiency_reasons
            ),
            "explainability": explainability,
        }

    def _build_llm_response(
        self,
        answer: str,
        intent: str,
        local_result: dict[str, Any],
        reasoning_result: ReasoningResult,
        recommendations: list[str],
        risks: list[str],
        ranking: list,
        confidence: float,
        sufficiency_reasons: list[str],
        explainability: dict[str, Any],
    ) -> dict[str, Any]:
        """
        Response ketika menggunakan
        fallback LLM.
        """

        return {
            "answer": answer,
            "intent": intent,
            "response_type": (
                local_result["response_type"]
            ),
            "faq_matched": (
                local_result["faq_matched"]
            ),
            "sources": (
                local_result["sources"]
            ),
            "recommendations": (
                recommendations
            ),
            "risks": risks,
            "ranking": ranking,
            "answer_mode": "llm_fallback",
            "confidence": confidence,
            "reasoning_type": (
                reasoning_result.reasoning_type.value
            ),
            "reasoning_steps": (
                reasoning_result.reasoning_steps
            ),
            "sufficiency_reasons": (
                sufficiency_reasons
            ),
            "explainability": explainability,
        }

    def _build_error_response(
        self,
        error: Exception,
    ) -> dict[str, Any]:
        """
        Response standar apabila
        terjadi exception.
        """

        return {
            "answer": (
                "Maaf, terjadi kesalahan ketika "
                "memproses pertanyaan.\n\n"
                f"{error}"
            ),
            "intent": "error",
            "response_type": "general",
            "faq_matched": False,
            "sources": [],
            "recommendations": [],
            "risks": [],
            "ranking": [],
            "answer_mode": "error",
            "confidence": 0.0,
            "sufficiency_reasons": [],
            "explainability": (
                self._build_explainability_fallback()
            ),
        }
        # ==========================================================
    # LLM Prompt Builder
    # ==========================================================

    def _build_llm_prompt(
        self,
        question: str,
        response_type: str,
        knowledges: list[dict],
        recommendations: list[str],
        risks: list[str],
        local_answer: str,
        live_data: dict[str, Any],
    ) -> str:
        """
        Menyusun prompt untuk LLM fallback.

        LLM tidak digunakan untuk menggantikan proses retrieval
        atau expert reasoning.

        LLM hanya melakukan sintesis berdasarkan:

        - pertanyaan pengguna,
        - hasil ExpertReasoner,
        - knowledge hasil retrieval,
        - data live operasional,
        - rekomendasi operasional,
        - risiko,
        - sumber knowledge.
        """

        knowledge_context = (
            self._build_knowledge_context(
                knowledges
            )
        )

        recommendation_context = (
            self._build_list_context(
                items=recommendations,
                empty_message=(
                    "Tidak ada rekomendasi "
                    "operasional khusus."
                ),
            )
        )

        risk_context = (
            self._build_list_context(
                items=risks,
                empty_message=(
                    "Tidak ada kondisi risiko "
                    "khusus yang terdeteksi."
                ),
            )
        )

        source_context = (
            self._build_list_context(
                items=self._extract_sources(
                    knowledges
                ),
                empty_message=(
                    "Sumber knowledge belum tersedia."
                ),
            )
        )

        normalized_local_answer = str(
            local_answer or ""
        ).strip()

        if not normalized_local_answer:
            normalized_local_answer = (
                "Jawaban hasil expert reasoning "
                "belum tersedia."
            )

        live_data_context = (
            self._build_live_data_context(
                live_data
            )
        )

        return build_prompt(
            user_question=question,
            response_type=(
                response_type
                or "general"
            ),
            local_answer=(
                normalized_local_answer
            ),
            retrieved_context=(
                knowledge_context
            ),
            recommendations=(
                recommendation_context
            ),
            risks=risk_context,
            sources=source_context,
            live_data=live_data_context,
        )

    def _build_live_data_context(
        self,
        live_data: dict[str, Any],
    ) -> str:
        """
        Mengubah live-data records menjadi teks terstruktur.

        Method ini sengaja tidak melalui evidence relevance
        scoring: live data harus selalu sampai ke LLM apa adanya,
        karena pertanyaan yang menanyakannya (mis. "ada event apa
        bulan ini") sering tidak berbagi kata kunci dengan isi
        record itu sendiri.
        """

        if not isinstance(live_data, dict):
            return ""

        records = live_data.get("records", [])

        if not isinstance(records, list):
            return ""

        lines: list[str] = []

        for record in records:
            if not isinstance(record, dict):
                continue

            content = str(
                record.get("content", "")
            ).strip()

            if content:
                lines.append(f"- {content}")

        return "\n".join(lines)

    def _build_knowledge_context(
        self,
        knowledges: list[dict],
    ) -> str:
        """
        Mengubah retrieved knowledge menjadi teks terstruktur
        yang dapat digunakan sebagai konteks LLM.

        Method ini tidak melakukan reasoning atau retrieval baru.
        Method ini hanya melakukan serialisasi knowledge.
        """

        if not isinstance(
            knowledges,
            list,
        ):
            return (
                "Knowledge lokal yang relevan "
                "belum tersedia."
            )

        knowledge_sections: list[str] = []

        for knowledge in knowledges:
            if not isinstance(
                knowledge,
                dict,
            ):
                continue

            section = (
                self._build_single_knowledge_section(
                    knowledge
                )
            )

            if section:
                knowledge_sections.append(
                    section
                )

        if not knowledge_sections:
            return (
                "Knowledge lokal yang relevan "
                "belum tersedia."
            )

        return "\n\n---\n\n".join(
            knowledge_sections
        )

    def _build_single_knowledge_section(
        self,
        knowledge: dict,
    ) -> str:
        """
        Menyusun satu item knowledge menjadi section teks.
        """

        section_parts: list[str] = []

        title = str(
            knowledge.get(
                "title",
                "Knowledge EcoRoute AI",
            )
            or "Knowledge EcoRoute AI"
        ).strip()

        description = str(
            knowledge.get(
                "description",
                "",
            )
            or ""
        ).strip()

        if title:
            section_parts.append(
                f"## {title}"
            )

        if description:
            section_parts.append(
                description
            )

        concepts_section = (
            self._format_mapping_section(
                heading="Konsep",
                value=knowledge.get(
                    "concepts",
                    {},
                ),
            )
        )

        if concepts_section:
            section_parts.append(
                concepts_section
            )

        feature_section = (
            self._format_sequence_section(
                heading="Fitur",
                value=knowledge.get(
                    "features",
                    [],
                ),
            )
        )

        if feature_section:
            section_parts.append(
                feature_section
            )

        workflow_section = (
            self._format_numbered_section(
                heading="Alur Kerja",
                value=knowledge.get(
                    "workflow",
                    [],
                ),
            )
        )

        if workflow_section:
            section_parts.append(
                workflow_section
            )

        metric_section = (
            self._format_mapping_section(
                heading="Metrik",
                value=knowledge.get(
                    "metrics",
                    {},
                ),
            )
        )

        if metric_section:
            section_parts.append(
                metric_section
            )

        comparison_section = (
            self._format_mapping_section(
                heading="Perbandingan Model",
                value=knowledge.get(
                    "model_comparison",
                    {},
                ),
            )
        )

        if comparison_section:
            section_parts.append(
                comparison_section
            )

        faq_section = (
            self._format_faq_section(
                knowledge.get(
                    "faq",
                    {},
                )
            )
        )

        if faq_section:
            section_parts.append(
                faq_section
            )

        return "\n\n".join(
            section_parts
        )

    def _format_mapping_section(
        self,
        heading: str,
        value: Any,
    ) -> str:
        """
        Memformat dictionary sebagai daftar bullet.
        """

        if not isinstance(
            value,
            dict,
        ):
            return ""

        lines: list[str] = []

        for key, item in value.items():
            clean_key = str(
                key
            ).strip()

            clean_item = str(
                item
            ).strip()

            if not clean_key:
                continue

            if clean_item:
                lines.append(
                    f"- {clean_key}: {clean_item}"
                )
            else:
                lines.append(
                    f"- {clean_key}"
                )

        if not lines:
            return ""

        return (
            f"### {heading}\n"
            + "\n".join(lines)
        )

    def _format_sequence_section(
        self,
        heading: str,
        value: Any,
    ) -> str:
        """
        Memformat list atau tuple sebagai daftar bullet.
        """

        if not isinstance(
            value,
            (list, tuple, set),
        ):
            return ""

        lines = [
            f"- {str(item).strip()}"
            for item in value
            if str(item).strip()
        ]

        if not lines:
            return ""

        return (
            f"### {heading}\n"
            + "\n".join(lines)
        )

    def _format_numbered_section(
        self,
        heading: str,
        value: Any,
    ) -> str:
        """
        Memformat list atau tuple sebagai daftar bernomor.
        """

        if not isinstance(
            value,
            (list, tuple),
        ):
            return ""

        cleaned_items = [
            str(item).strip()
            for item in value
            if str(item).strip()
        ]

        if not cleaned_items:
            return ""

        lines = [
            f"{index}. {item}"
            for index, item in enumerate(
                cleaned_items,
                start=1,
            )
        ]

        return (
            f"### {heading}\n"
            + "\n".join(lines)
        )

    def _format_faq_section(
        self,
        value: Any,
    ) -> str:
        """
        Memformat dictionary FAQ menjadi konteks teks.
        """

        if not isinstance(
            value,
            dict,
        ):
            return ""

        faq_lines: list[str] = []

        for faq_question, faq_answer in value.items():
            clean_question = str(
                faq_question
            ).strip()

            clean_answer = str(
                faq_answer
            ).strip()

            if not clean_question:
                continue

            faq_lines.append(
                (
                    f"- Pertanyaan: {clean_question}\n"
                    f"  Jawaban: {clean_answer}"
                )
            )

        if not faq_lines:
            return ""

        return (
            "### FAQ\n"
            + "\n".join(faq_lines)
        )

    def _build_list_context(
        self,
        items: list[str],
        empty_message: str,
    ) -> str:
        """
        Mengubah daftar string menjadi bullet context.
        """

        if not isinstance(
            items,
            list,
        ):
            return empty_message

        cleaned_items: list[str] = []

        for item in items:
            clean_item = str(
                item
            ).strip()

            if (
                clean_item
                and clean_item not in cleaned_items
            ):
                cleaned_items.append(
                    clean_item
                )

        if not cleaned_items:
            return empty_message

        return "\n".join(
            f"- {item}"
            for item in cleaned_items
        )