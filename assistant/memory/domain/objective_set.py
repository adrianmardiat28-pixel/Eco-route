from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum, IntEnum
from typing import Any, Mapping

from assistant.memory.shared.metadata import (
    SerializableMetadataValue,
    freeze_metadata,
)
from assistant.memory.shared.numeric import (
    ConfidenceScore,
)
from assistant.memory.shared.serialization import (
    deserialize_primitive,
    serialize_primitive,
)


class ObjectiveCategory(str, Enum):
    EFFICIENCY = "efficiency"
    COST = "cost"
    TIME = "time"
    CAPACITY = "capacity"
    SAFETY = "safety"
    ENVIRONMENTAL = "environmental"
    RECYCLING = "recycling"
    SERVICE_LEVEL = "service_level"
    RELIABILITY = "reliability"
    EQUITY = "equity"
    COMPLIANCE = "compliance"
    OPERATIONAL = "operational"
    OTHER = "other"


class ObjectiveDirection(str, Enum):
    MINIMIZE = "minimize"
    MAXIMIZE = "maximize"
    TARGET = "target"
    MAINTAIN = "maintain"


class ObjectivePriority(IntEnum):
    LOW = 1
    MEDIUM = 2
    HIGH = 3
    CRITICAL = 4


class ObjectiveStatus(str, Enum):
    ACTIVE = "active"
    ACHIEVED = "achieved"
    UNMET = "unmet"
    CANCELLED = "cancelled"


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
class ObjectiveItem:
    """
    Satu tujuan yang ingin dicapai atau dioptimalkan.

    ObjectiveItem menyimpan intent terstruktur, tetapi tidak
    menghitung skor atau menentukan solusi secara langsung.
    """

    objective_id: str
    category: ObjectiveCategory
    description: str
    direction: ObjectiveDirection = (
        ObjectiveDirection.MINIMIZE
    )
    priority: ObjectivePriority = ObjectivePriority.MEDIUM
    status: ObjectiveStatus = ObjectiveStatus.ACTIVE
    weight: ConfidenceScore | None = None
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
        objective_id = _required_text(
            self.objective_id,
            "objective_id",
        )
        description = _required_text(
            self.description,
            "description",
        )
        source_turn_id = _optional_text(
            self.source_turn_id,
            "source_turn_id",
        )

        if not isinstance(
            self.category,
            ObjectiveCategory,
        ):
            raise ValueError(
                "category must be a valid "
                "ObjectiveCategory."
            )

        if not isinstance(
            self.direction,
            ObjectiveDirection,
        ):
            raise ValueError(
                "direction must be a valid "
                "ObjectiveDirection."
            )

        if not isinstance(
            self.priority,
            ObjectivePriority,
        ):
            raise ValueError(
                "priority must be a valid "
                "ObjectivePriority."
            )

        if not isinstance(
            self.status,
            ObjectiveStatus,
        ):
            raise ValueError(
                "status must be a valid ObjectiveStatus."
            )

        if (
            self.weight is not None
            and not isinstance(
                self.weight,
                ConfidenceScore,
            )
        ):
            raise ValueError(
                "weight must be a ConfidenceScore."
            )

        metadata = freeze_metadata(
            self.metadata
        )

        object.__setattr__(
            self,
            "objective_id",
            objective_id,
        )
        object.__setattr__(
            self,
            "description",
            description,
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
    def is_active(self) -> bool:
        return self.status is ObjectiveStatus.ACTIVE

    @property
    def is_unmet(self) -> bool:
        return self.status is ObjectiveStatus.UNMET

    @property
    def is_high_priority(self) -> bool:
        return self.priority in {
            ObjectivePriority.HIGH,
            ObjectivePriority.CRITICAL,
        }

    def to_dict(self) -> dict[str, Any]:
        serialized_metadata = serialize_primitive(
            dict(self.metadata)
        )

        if not isinstance(
            serialized_metadata,
            dict,
        ):
            raise TypeError(
                "ObjectiveItem metadata must serialize "
                "to a mapping."
            )

        return {
            "objective_id": self.objective_id,
            "category": self.category.value,
            "description": self.description,
            "direction": self.direction.value,
            "priority": int(self.priority),
            "status": self.status.value,
            "weight": (
                serialize_primitive(
                    self.weight.value
                )
                if self.weight is not None
                else None
            ),
            "source_turn_id": self.source_turn_id,
            "metadata": serialized_metadata,
        }

    @classmethod
    def from_dict(
        cls,
        payload: Mapping[str, Any],
    ) -> ObjectiveItem:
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

        weight_payload = payload.get("weight")
        weight = None

        if weight_payload is not None:
            restored_weight = deserialize_primitive(
                weight_payload
            )

            weight = ConfidenceScore(
                restored_weight
            )

        return cls(
            objective_id=str(
                payload["objective_id"]
            ),
            category=ObjectiveCategory(
                str(payload["category"])
            ),
            description=str(
                payload["description"]
            ),
            direction=ObjectiveDirection(
                str(
                    payload.get(
                        "direction",
                        ObjectiveDirection.MINIMIZE.value,
                    )
                )
            ),
            priority=ObjectivePriority(
                int(
                    payload.get(
                        "priority",
                        int(ObjectivePriority.MEDIUM),
                    )
                )
            ),
            status=ObjectiveStatus(
                str(
                    payload.get(
                        "status",
                        ObjectiveStatus.ACTIVE.value,
                    )
                )
            ),
            weight=weight,
            source_turn_id=payload.get(
                "source_turn_id"
            ),
            metadata=metadata_payload,
        )


@dataclass(frozen=True, slots=True)
class ObjectiveSet:
    """
    Immutable collection tujuan scenario.

    Objective disortir berdasarkan objective_id agar representasi
    dan serialisasi selalu deterministik.
    """

    objectives: tuple[ObjectiveItem, ...] = ()
    metadata: Mapping[
        str,
        SerializableMetadataValue,
    ] = field(
        default_factory=dict,
        compare=True,
        repr=False,
    )

    def __post_init__(self) -> None:
        objectives = self._normalize_objectives(
            tuple(self.objectives)
        )

        if not objectives:
            raise ValueError(
                "ObjectiveSet requires at least one objective."
            )

        metadata = freeze_metadata(
            self.metadata
        )

        object.__setattr__(
            self,
            "objectives",
            objectives,
        )
        object.__setattr__(
            self,
            "metadata",
            metadata,
        )

    @staticmethod
    def _normalize_objectives(
        objectives: tuple[ObjectiveItem, ...],
    ) -> tuple[ObjectiveItem, ...]:
        seen_ids: set[str] = set()

        for objective in objectives:
            if not isinstance(
                objective,
                ObjectiveItem,
            ):
                raise ValueError(
                    "Each objective must be an "
                    "ObjectiveItem."
                )

            if objective.objective_id in seen_ids:
                raise ValueError(
                    "Duplicate objective_id: "
                    f"{objective.objective_id}."
                )

            seen_ids.add(
                objective.objective_id
            )

        return tuple(
            sorted(
                objectives,
                key=lambda item: item.objective_id,
            )
        )

    @property
    def active_objectives(
        self,
    ) -> tuple[ObjectiveItem, ...]:
        return tuple(
            objective
            for objective in self.objectives
            if objective.is_active
        )

    @property
    def high_priority_objectives(
        self,
    ) -> tuple[ObjectiveItem, ...]:
        return tuple(
            objective
            for objective in self.objectives
            if objective.is_high_priority
        )

    @property
    def unmet_objectives(
        self,
    ) -> tuple[ObjectiveItem, ...]:
        return tuple(
            objective
            for objective in self.objectives
            if objective.is_unmet
        )

    @property
    def weighted_objectives(
        self,
    ) -> tuple[ObjectiveItem, ...]:
        values = tuple(
            objective
            for objective in self.objectives
            if objective.weight is not None
        )

        return tuple(
            sorted(
                values,
                key=lambda item: (
                    -item.weight.value,
                    item.objective_id,
                ),
            )
        )

    @property
    def has_active_objectives(self) -> bool:
        return bool(
            self.active_objectives
        )

    @property
    def has_unmet_objectives(self) -> bool:
        return bool(
            self.unmet_objectives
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
                "ObjectiveSet metadata must serialize "
                "to a mapping."
            )

        return {
            "objectives": [
                objective.to_dict()
                for objective in self.objectives
            ],
            "metadata": serialized_metadata,
        }

    @classmethod
    def from_dict(
        cls,
        payload: Mapping[str, Any],
    ) -> ObjectiveSet:
        objectives_payload = payload.get(
            "objectives",
            [],
        )

        if not isinstance(
            objectives_payload,
            (list, tuple),
        ):
            raise ValueError(
                "objectives payload must be a collection."
            )

        objectives: list[ObjectiveItem] = []

        for item in objectives_payload:
            if not isinstance(
                item,
                Mapping,
            ):
                raise ValueError(
                    "Each objective payload must be "
                    "a mapping."
                )

            objectives.append(
                ObjectiveItem.from_dict(item)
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
            objectives=tuple(objectives),
            metadata=metadata_payload,
        )