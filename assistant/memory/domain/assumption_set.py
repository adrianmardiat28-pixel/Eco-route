from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Mapping

from assistant.memory.shared.metadata import (
    SerializableMetadataValue,
    freeze_metadata,
)
from assistant.memory.shared.numeric import ConfidenceScore
from assistant.memory.shared.serialization import (
    deserialize_primitive,
    serialize_primitive,
)


class AssumptionCategory(str, Enum):
    DEMAND = "demand"
    EVENT = "event"
    SPATIAL = "spatial"
    TEMPORAL = "temporal"
    WEATHER = "weather"
    ENVIRONMENTAL = "environmental"
    WASTE = "waste"
    RESOURCE = "resource"
    CAPACITY = "capacity"
    COST = "cost"
    OPERATIONAL = "operational"
    BEHAVIOR = "behavior"
    OTHER = "other"


class AssumptionStatus(str, Enum):
    PROPOSED = "proposed"
    CONFIRMED = "confirmed"
    REJECTED = "rejected"
    SUPERSEDED = "superseded"


def _required_text(
    value: str,
    field_name: str,
) -> str:
    normalized = str(value).strip()

    if not normalized:
        raise ValueError(
            f"{field_name} must not be blank."
        )

    return normalized


def _optional_text(
    value: str | None,
    field_name: str,
) -> str | None:
    if value is None:
        return None

    normalized = str(value).strip()

    if not normalized:
        raise ValueError(
            f"{field_name} must not be blank."
        )

    return normalized


@dataclass(frozen=True, slots=True)
class AssumptionItem:
    assumption_id: str
    category: AssumptionCategory
    statement: str
    status: AssumptionStatus = AssumptionStatus.PROPOSED
    confidence: ConfidenceScore | None = None
    rationale: str | None = None
    source_turn_id: str | None = None
    metadata: Mapping[
        str,
        SerializableMetadataValue,
    ] = field(
        default_factory=dict,
        compare=True,
        repr=False,
    )

    def __post_init__(self) -> None:
        assumption_id = _required_text(
            self.assumption_id,
            "assumption_id",
        )
        statement = _required_text(
            self.statement,
            "statement",
        )
        rationale = _optional_text(
            self.rationale,
            "rationale",
        )
        source_turn_id = _optional_text(
            self.source_turn_id,
            "source_turn_id",
        )

        if not isinstance(
            self.category,
            AssumptionCategory,
        ):
            raise ValueError(
                "category must be a valid "
                "AssumptionCategory."
            )

        if not isinstance(
            self.status,
            AssumptionStatus,
        ):
            raise ValueError(
                "status must be a valid "
                "AssumptionStatus."
            )

        if (
            self.confidence is not None
            and not isinstance(
                self.confidence,
                ConfidenceScore,
            )
        ):
            raise ValueError(
                "confidence must be a ConfidenceScore."
            )

        metadata = freeze_metadata(
            self.metadata
        )

        object.__setattr__(
            self,
            "assumption_id",
            assumption_id,
        )
        object.__setattr__(
            self,
            "statement",
            statement,
        )
        object.__setattr__(
            self,
            "rationale",
            rationale,
        )
        object.__setattr__(
            self,
            "source_turn_id",
            source_turn_id,
        )
        object.__setattr__(
            self,
            "metadata",
            metadata,
        )

    @property
    def is_proposed(self) -> bool:
        return self.status is AssumptionStatus.PROPOSED

    @property
    def is_confirmed(self) -> bool:
        return self.status is AssumptionStatus.CONFIRMED

    @property
    def is_rejected(self) -> bool:
        return self.status is AssumptionStatus.REJECTED

    def to_dict(self) -> dict[str, Any]:
        serialized_metadata = serialize_primitive(
            dict(self.metadata)
        )

        if not isinstance(
            serialized_metadata,
            dict,
        ):
            raise TypeError(
                "AssumptionItem metadata must serialize "
                "to a mapping."
            )

        return {
            "assumption_id": self.assumption_id,
            "category": self.category.value,
            "statement": self.statement,
            "status": self.status.value,
            "confidence": (
                serialize_primitive(
                    self.confidence.value
                )
                if self.confidence is not None
                else None
            ),
            "rationale": self.rationale,
            "source_turn_id": self.source_turn_id,
            "metadata": serialized_metadata,
        }

    @classmethod
    def from_dict(
        cls,
        payload: Mapping[str, Any],
    ) -> AssumptionItem:
        metadata_payload = deserialize_primitive(
            payload.get("metadata", {})
        )

        if not isinstance(
            metadata_payload,
            Mapping,
        ):
            raise ValueError(
                "metadata payload must resolve "
                "to a mapping."
            )

        confidence_payload = payload.get(
            "confidence"
        )
        confidence = None

        if confidence_payload is not None:
            restored = deserialize_primitive(
                confidence_payload
            )
            confidence = ConfidenceScore(restored)

        return cls(
            assumption_id=str(
                payload["assumption_id"]
            ),
            category=AssumptionCategory(
                str(payload["category"])
            ),
            statement=str(
                payload["statement"]
            ),
            status=AssumptionStatus(
                str(
                    payload.get(
                        "status",
                        AssumptionStatus.PROPOSED.value,
                    )
                )
            ),
            confidence=confidence,
            rationale=payload.get("rationale"),
            source_turn_id=payload.get(
                "source_turn_id"
            ),
            metadata=metadata_payload,
        )


@dataclass(frozen=True, slots=True)
class AssumptionSet:
    assumptions: tuple[AssumptionItem, ...] = ()
    metadata: Mapping[
        str,
        SerializableMetadataValue,
    ] = field(
        default_factory=dict,
        compare=True,
        repr=False,
    )

    def __post_init__(self) -> None:
        assumptions = self._normalize_assumptions(
            tuple(self.assumptions)
        )

        if not assumptions:
            raise ValueError(
                "AssumptionSet requires at least one assumption."
            )

        metadata = freeze_metadata(
            self.metadata
        )

        object.__setattr__(
            self,
            "assumptions",
            assumptions,
        )
        object.__setattr__(
            self,
            "metadata",
            metadata,
        )

    @staticmethod
    def _normalize_assumptions(
        assumptions: tuple[AssumptionItem, ...],
    ) -> tuple[AssumptionItem, ...]:
        seen_ids: set[str] = set()

        for assumption in assumptions:
            if not isinstance(
                assumption,
                AssumptionItem,
            ):
                raise ValueError(
                    "Each assumption must be an "
                    "AssumptionItem."
                )

            if assumption.assumption_id in seen_ids:
                raise ValueError(
                    "Duplicate assumption_id: "
                    f"{assumption.assumption_id}."
                )

            seen_ids.add(
                assumption.assumption_id
            )

        return tuple(
            sorted(
                assumptions,
                key=lambda item: item.assumption_id,
            )
        )

    @property
    def proposed_assumptions(
        self,
    ) -> tuple[AssumptionItem, ...]:
        return tuple(
            assumption
            for assumption in self.assumptions
            if assumption.is_proposed
        )

    @property
    def confirmed_assumptions(
        self,
    ) -> tuple[AssumptionItem, ...]:
        return tuple(
            assumption
            for assumption in self.assumptions
            if assumption.is_confirmed
        )

    @property
    def rejected_assumptions(
        self,
    ) -> tuple[AssumptionItem, ...]:
        return tuple(
            assumption
            for assumption in self.assumptions
            if assumption.is_rejected
        )

    @property
    def uncertain_assumptions(
        self,
    ) -> tuple[AssumptionItem, ...]:
        def sort_key(
            item: AssumptionItem,
        ) -> tuple[int, Any, str]:
            if item.confidence is None:
                return (
                    1,
                    0,
                    item.assumption_id,
                )

            return (
                0,
                item.confidence.value,
                item.assumption_id,
            )

        return tuple(
            sorted(
                self.proposed_assumptions,
                key=sort_key,
            )
        )

    @property
    def has_proposed_assumptions(self) -> bool:
        return bool(
            self.proposed_assumptions
        )

    @property
    def has_rejected_assumptions(self) -> bool:
        return bool(
            self.rejected_assumptions
        )

    def to_dict(self) -> dict[str, Any]:
        serialized_metadata = serialize_primitive(
            dict(self.metadata)
        )

        if not isinstance(
            serialized_metadata,
            dict,
        ):
            raise TypeError(
                "AssumptionSet metadata must serialize "
                "to a mapping."
            )

        return {
            "assumptions": [
                assumption.to_dict()
                for assumption in self.assumptions
            ],
            "metadata": serialized_metadata,
        }

    @classmethod
    def from_dict(
        cls,
        payload: Mapping[str, Any],
    ) -> AssumptionSet:
        assumptions_payload = payload.get(
            "assumptions",
            [],
        )

        if not isinstance(
            assumptions_payload,
            (list, tuple),
        ):
            raise ValueError(
                "assumptions payload must be a collection."
            )

        assumptions: list[AssumptionItem] = []

        for item in assumptions_payload:
            if not isinstance(item, Mapping):
                raise ValueError(
                    "Each assumption payload must be "
                    "a mapping."
                )

            assumptions.append(
                AssumptionItem.from_dict(item)
            )

        metadata_payload = deserialize_primitive(
            payload.get("metadata", {})
        )

        if not isinstance(
            metadata_payload,
            Mapping,
        ):
            raise ValueError(
                "metadata payload must resolve "
                "to a mapping."
            )

        return cls(
            assumptions=tuple(assumptions),
            metadata=metadata_payload,
        )