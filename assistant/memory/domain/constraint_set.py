from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Mapping

from assistant.memory.shared.metadata import (
    SerializableMetadataValue,
    freeze_metadata,
)
from assistant.memory.shared.serialization import (
    deserialize_primitive,
    serialize_primitive,
)


class ConstraintCategory(str, Enum):
    TIME = "time"
    BUDGET = "budget"
    CAPACITY = "capacity"
    ACCESS = "access"
    RESOURCE = "resource"
    ENVIRONMENTAL = "environmental"
    REGULATORY = "regulatory"
    SAFETY = "safety"
    SERVICE_LEVEL = "service_level"
    OPERATIONAL = "operational"
    TECHNICAL = "technical"
    SOCIAL = "social"
    OTHER = "other"


class ConstraintType(str, Enum):
    HARD = "hard"
    SOFT = "soft"


class ConstraintStatus(str, Enum):
    ACTIVE = "active"
    SATISFIED = "satisfied"
    VIOLATED = "violated"
    WAIVED = "waived"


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
class ConstraintItem:
    """
    Satu batasan yang diketahui dalam scenario.

    ConstraintItem tidak menentukan tindakan atau solusi.
    Object ini hanya menyimpan kondisi yang harus dihormati
    oleh reasoning dan recommendation layer.
    """

    constraint_id: str
    category: ConstraintCategory
    description: str
    constraint_type: ConstraintType = ConstraintType.HARD
    status: ConstraintStatus = ConstraintStatus.ACTIVE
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
        constraint_id = _required_text(
            self.constraint_id,
            "constraint_id",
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
            ConstraintCategory,
        ):
            raise ValueError(
                "category must be a valid "
                "ConstraintCategory."
            )

        if not isinstance(
            self.constraint_type,
            ConstraintType,
        ):
            raise ValueError(
                "constraint_type must be a valid "
                "ConstraintType."
            )

        if not isinstance(
            self.status,
            ConstraintStatus,
        ):
            raise ValueError(
                "status must be a valid "
                "ConstraintStatus."
            )

        metadata = freeze_metadata(
            self.metadata
        )

        object.__setattr__(
            self,
            "constraint_id",
            constraint_id,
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
        return self.status is ConstraintStatus.ACTIVE

    @property
    def is_hard(self) -> bool:
        return self.constraint_type is ConstraintType.HARD

    @property
    def is_violated(self) -> bool:
        return self.status is ConstraintStatus.VIOLATED

    def to_dict(self) -> dict[str, Any]:
        serialized_metadata = serialize_primitive(
            dict(self.metadata)
        )

        if not isinstance(
            serialized_metadata,
            dict,
        ):
            raise TypeError(
                "ConstraintItem metadata must serialize "
                "to a mapping."
            )

        return {
            "constraint_id": self.constraint_id,
            "category": self.category.value,
            "description": self.description,
            "constraint_type": (
                self.constraint_type.value
            ),
            "status": self.status.value,
            "source_turn_id": self.source_turn_id,
            "metadata": serialized_metadata,
        }

    @classmethod
    def from_dict(
        cls,
        payload: Mapping[str, Any],
    ) -> ConstraintItem:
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
            constraint_id=str(
                payload["constraint_id"]
            ),
            category=ConstraintCategory(
                str(payload["category"])
            ),
            description=str(
                payload["description"]
            ),
            constraint_type=ConstraintType(
                str(
                    payload.get(
                        "constraint_type",
                        ConstraintType.HARD.value,
                    )
                )
            ),
            status=ConstraintStatus(
                str(
                    payload.get(
                        "status",
                        ConstraintStatus.ACTIVE.value,
                    )
                )
            ),
            source_turn_id=payload.get(
                "source_turn_id"
            ),
            metadata=metadata_payload,
        )


@dataclass(frozen=True, slots=True)
class ConstraintSet:
    """
    Immutable collection seluruh constraint scenario.

    Collection disortir berdasarkan constraint_id agar hasil
    perbandingan dan serialisasi selalu deterministik.
    """

    constraints: tuple[ConstraintItem, ...] = ()
    metadata: Mapping[
        str,
        SerializableMetadataValue,
    ] = field(
        default_factory=dict,
        compare=True,
        repr=False,
    )

    def __post_init__(self) -> None:
        constraints = self._normalize_constraints(
            tuple(self.constraints)
        )

        if not constraints:
            raise ValueError(
                "ConstraintSet requires at least one constraint."
            )

        metadata = freeze_metadata(
            self.metadata
        )

        object.__setattr__(
            self,
            "constraints",
            constraints,
        )
        object.__setattr__(
            self,
            "metadata",
            metadata,
        )

    @staticmethod
    def _normalize_constraints(
        constraints: tuple[ConstraintItem, ...],
    ) -> tuple[ConstraintItem, ...]:
        seen_ids: set[str] = set()

        for constraint in constraints:
            if not isinstance(
                constraint,
                ConstraintItem,
            ):
                raise ValueError(
                    "Each constraint must be a "
                    "ConstraintItem."
                )

            if constraint.constraint_id in seen_ids:
                raise ValueError(
                    "Duplicate constraint_id: "
                    f"{constraint.constraint_id}."
                )

            seen_ids.add(
                constraint.constraint_id
            )

        return tuple(
            sorted(
                constraints,
                key=lambda item: item.constraint_id,
            )
        )

    @property
    def active_constraints(
        self,
    ) -> tuple[ConstraintItem, ...]:
        return tuple(
            constraint
            for constraint in self.constraints
            if constraint.is_active
        )

    @property
    def hard_constraints(
        self,
    ) -> tuple[ConstraintItem, ...]:
        return tuple(
            constraint
            for constraint in self.constraints
            if constraint.is_hard
        )

    @property
    def violated_constraints(
        self,
    ) -> tuple[ConstraintItem, ...]:
        return tuple(
            constraint
            for constraint in self.constraints
            if constraint.is_violated
        )

    @property
    def has_active_constraints(self) -> bool:
        return bool(
            self.active_constraints
        )

    @property
    def has_violations(self) -> bool:
        return bool(
            self.violated_constraints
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
                "ConstraintSet metadata must serialize "
                "to a mapping."
            )

        return {
            "constraints": [
                constraint.to_dict()
                for constraint in self.constraints
            ],
            "metadata": serialized_metadata,
        }

    @classmethod
    def from_dict(
        cls,
        payload: Mapping[str, Any],
    ) -> ConstraintSet:
        constraints_payload = payload.get(
            "constraints",
            [],
        )

        if not isinstance(
            constraints_payload,
            (list, tuple),
        ):
            raise ValueError(
                "constraints payload must be a collection."
            )

        constraints: list[ConstraintItem] = []

        for item in constraints_payload:
            if not isinstance(
                item,
                Mapping,
            ):
                raise ValueError(
                    "Each constraint payload must be "
                    "a mapping."
                )

            constraints.append(
                ConstraintItem.from_dict(item)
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
            constraints=tuple(constraints),
            metadata=metadata_payload,
        )