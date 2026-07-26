from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Mapping

from assistant.memory.domain.assumption_set import (
    AssumptionSet,
)
from assistant.memory.domain.constraint_set import (
    ConstraintSet,
)
from assistant.memory.domain.environmental_context import (
    EnvironmentalContext,
)
from assistant.memory.domain.event_context import (
    EventContext,
)
from assistant.memory.domain.objective_set import (
    ObjectiveSet,
)
from assistant.memory.domain.resource_context import (
    ResourceContext,
)
from assistant.memory.domain.spatial_context import (
    SpatialContext,
)
from assistant.memory.domain.temporal_context import (
    TemporalContext,
)
from assistant.memory.domain.waste_context import (
    WasteContext,
)
from assistant.memory.shared.metadata import (
    SerializableMetadataValue,
    freeze_metadata,
)
from assistant.memory.shared.serialization import (
    deserialize_primitive,
    serialize_primitive,
)
from assistant.memory.shared.temporal import (
    ensure_timezone_aware,
)


class ScenarioStatus(str, Enum):
    ACTIVE = "active"
    CLOSED = "closed"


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
class ScenarioState:
    scenario_id: str
    conversation_id: str
    version: int
    created_at: datetime
    updated_at: datetime

    status: ScenarioStatus = ScenarioStatus.ACTIVE

    event_context: EventContext | None = None
    spatial_context: SpatialContext | None = None
    temporal_context: TemporalContext | None = None
    environmental_context: EnvironmentalContext | None = None
    waste_context: WasteContext | None = None
    resource_context: ResourceContext | None = None

    constraints: ConstraintSet | None = None
    objectives: ObjectiveSet | None = None
    assumptions: AssumptionSet | None = None

    last_updated_by_turn_id: str | None = None

    metadata: Mapping[
        str,
        SerializableMetadataValue,
    ] = field(
        default_factory=dict,
        compare=True,
        repr=False,
    )

    def __post_init__(self) -> None:
        scenario_id = _required_text(
            self.scenario_id,
            "scenario_id",
        )
        conversation_id = _required_text(
            self.conversation_id,
            "conversation_id",
        )
        last_updated_by_turn_id = _optional_text(
            self.last_updated_by_turn_id,
            "last_updated_by_turn_id",
        )

        if (
            isinstance(self.version, bool)
            or not isinstance(self.version, int)
            or self.version < 1
        ):
            raise ValueError(
                "version must be an integer >= 1."
            )

        if not isinstance(
            self.status,
            ScenarioStatus,
        ):
            raise ValueError(
                "status must be a valid ScenarioStatus."
            )

        created_at = ensure_timezone_aware(
            self.created_at,
            "created_at",
        )
        updated_at = ensure_timezone_aware(
            self.updated_at,
            "updated_at",
        )

        if updated_at < created_at:
            raise ValueError(
                "updated_at must not be before created_at."
            )

        self._validate_optional_contexts()

        metadata = freeze_metadata(
            self.metadata
        )

        object.__setattr__(
            self,
            "scenario_id",
            scenario_id,
        )
        object.__setattr__(
            self,
            "conversation_id",
            conversation_id,
        )
        object.__setattr__(
            self,
            "created_at",
            created_at,
        )
        object.__setattr__(
            self,
            "updated_at",
            updated_at,
        )
        object.__setattr__(
            self,
            "last_updated_by_turn_id",
            last_updated_by_turn_id,
        )
        object.__setattr__(
            self,
            "metadata",
            metadata,
        )

    def _validate_optional_contexts(self) -> None:
        expected_types = (
            (
                "event_context",
                self.event_context,
                EventContext,
            ),
            (
                "spatial_context",
                self.spatial_context,
                SpatialContext,
            ),
            (
                "temporal_context",
                self.temporal_context,
                TemporalContext,
            ),
            (
                "environmental_context",
                self.environmental_context,
                EnvironmentalContext,
            ),
            (
                "waste_context",
                self.waste_context,
                WasteContext,
            ),
            (
                "resource_context",
                self.resource_context,
                ResourceContext,
            ),
            (
                "constraints",
                self.constraints,
                ConstraintSet,
            ),
            (
                "objectives",
                self.objectives,
                ObjectiveSet,
            ),
            (
                "assumptions",
                self.assumptions,
                AssumptionSet,
            ),
        )

        for field_name, value, expected_type in expected_types:
            if (
                value is not None
                and not isinstance(
                    value,
                    expected_type,
                )
            ):
                raise ValueError(
                    f"{field_name} must be a "
                    f"{expected_type.__name__}."
                )

    @property
    def is_active(self) -> bool:
        return self.status is ScenarioStatus.ACTIVE

    @property
    def context_count(self) -> int:
        values = (
            self.event_context,
            self.spatial_context,
            self.temporal_context,
            self.environmental_context,
            self.waste_context,
            self.resource_context,
            self.constraints,
            self.objectives,
            self.assumptions,
        )

        return sum(
            value is not None
            for value in values
        )

    @property
    def has_context(self) -> bool:
        return self.context_count > 0

    def to_dict(self) -> dict[str, Any]:
        serialized_metadata = serialize_primitive(
            dict(self.metadata)
        )

        if not isinstance(
            serialized_metadata,
            dict,
        ):
            raise TypeError(
                "ScenarioState metadata must serialize "
                "to a mapping."
            )

        return {
            "scenario_id": self.scenario_id,
            "conversation_id": self.conversation_id,
            "version": self.version,
            "status": self.status.value,
            "event_context": (
                self.event_context.to_dict()
                if self.event_context is not None
                else None
            ),
            "spatial_context": (
                self.spatial_context.to_dict()
                if self.spatial_context is not None
                else None
            ),
            "temporal_context": (
                self.temporal_context.to_dict()
                if self.temporal_context is not None
                else None
            ),
            "environmental_context": (
                self.environmental_context.to_dict()
                if self.environmental_context is not None
                else None
            ),
            "waste_context": (
                self.waste_context.to_dict()
                if self.waste_context is not None
                else None
            ),
            "resource_context": (
                self.resource_context.to_dict()
                if self.resource_context is not None
                else None
            ),
            "constraints": (
                self.constraints.to_dict()
                if self.constraints is not None
                else None
            ),
            "objectives": (
                self.objectives.to_dict()
                if self.objectives is not None
                else None
            ),
            "assumptions": (
                self.assumptions.to_dict()
                if self.assumptions is not None
                else None
            ),
            "created_at": serialize_primitive(
                self.created_at
            ),
            "updated_at": serialize_primitive(
                self.updated_at
            ),
            "last_updated_by_turn_id": (
                self.last_updated_by_turn_id
            ),
            "metadata": serialized_metadata,
        }

    @classmethod
    def from_dict(
        cls,
        payload: Mapping[str, Any],
    ) -> ScenarioState:
        def optional_mapping(
            key: str,
        ) -> Mapping[str, Any] | None:
            value = payload.get(key)

            if (
                value is not None
                and not isinstance(value, Mapping)
            ):
                raise ValueError(
                    f"{key} payload must be a mapping."
                )

            return value

        event_payload = optional_mapping(
            "event_context"
        )
        spatial_payload = optional_mapping(
            "spatial_context"
        )
        temporal_payload = optional_mapping(
            "temporal_context"
        )
        environmental_payload = optional_mapping(
            "environmental_context"
        )
        waste_payload = optional_mapping(
            "waste_context"
        )
        resource_payload = optional_mapping(
            "resource_context"
        )
        constraints_payload = optional_mapping(
            "constraints"
        )
        objectives_payload = optional_mapping(
            "objectives"
        )
        assumptions_payload = optional_mapping(
            "assumptions"
        )

        created_at = deserialize_primitive(
            payload["created_at"]
        )
        updated_at = deserialize_primitive(
            payload["updated_at"]
        )

        if not isinstance(created_at, datetime):
            raise ValueError(
                "created_at payload must resolve "
                "to datetime."
            )

        if not isinstance(updated_at, datetime):
            raise ValueError(
                "updated_at payload must resolve "
                "to datetime."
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
            scenario_id=str(
                payload["scenario_id"]
            ),
            conversation_id=str(
                payload["conversation_id"]
            ),
            version=int(
                payload["version"]
            ),
            status=ScenarioStatus(
                str(
                    payload.get(
                        "status",
                        ScenarioStatus.ACTIVE.value,
                    )
                )
            ),
            event_context=(
                EventContext.from_dict(event_payload)
                if event_payload is not None
                else None
            ),
            spatial_context=(
                SpatialContext.from_dict(
                    spatial_payload
                )
                if spatial_payload is not None
                else None
            ),
            temporal_context=(
                TemporalContext.from_dict(
                    temporal_payload
                )
                if temporal_payload is not None
                else None
            ),
            environmental_context=(
                EnvironmentalContext.from_dict(
                    environmental_payload
                )
                if environmental_payload is not None
                else None
            ),
            waste_context=(
                WasteContext.from_dict(waste_payload)
                if waste_payload is not None
                else None
            ),
            resource_context=(
                ResourceContext.from_dict(
                    resource_payload
                )
                if resource_payload is not None
                else None
            ),
            constraints=(
                ConstraintSet.from_dict(
                    constraints_payload
                )
                if constraints_payload is not None
                else None
            ),
            objectives=(
                ObjectiveSet.from_dict(
                    objectives_payload
                )
                if objectives_payload is not None
                else None
            ),
            assumptions=(
                AssumptionSet.from_dict(
                    assumptions_payload
                )
                if assumptions_payload is not None
                else None
            ),
            created_at=created_at,
            updated_at=updated_at,
            last_updated_by_turn_id=payload.get(
                "last_updated_by_turn_id"
            ),
            metadata=metadata_payload,
        )