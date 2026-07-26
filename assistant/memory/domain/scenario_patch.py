from __future__ import annotations

from dataclasses import dataclass, field, replace
from datetime import datetime
from typing import Any, Mapping, TypeVar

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
from assistant.memory.domain.scenario_state import (
    ScenarioState,
    ScenarioStatus,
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
from assistant.memory.shared.patching import (
    CLEAR,
    UNSET,
    PatchValue,
)
from assistant.memory.shared.serialization import (
    deserialize_primitive,
    serialize_primitive,
)
from assistant.memory.shared.temporal import (
    ensure_timezone_aware,
)


T = TypeVar("T")


class ScenarioVersionConflictError(RuntimeError):
    """Patch dibuat terhadap versi scenario yang berbeda."""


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


def _validate_patch_value(
    *,
    field_name: str,
    patch_value: Any,
    expected_type: type[Any],
    allow_clear: bool = True,
) -> None:
    if not isinstance(
        patch_value,
        PatchValue,
    ):
        raise ValueError(
            f"{field_name} must be a PatchValue."
        )

    if patch_value.is_clear:
        if not allow_clear:
            raise ValueError(
                f"{field_name} cannot be cleared."
            )

        return

    if patch_value.is_set and not isinstance(
        patch_value.value,
        expected_type,
    ):
        raise ValueError(
            f"{field_name} SET value must be a "
            f"{expected_type.__name__}."
        )


def _apply_optional_patch(
    current: T | None,
    patch_value: PatchValue[T],
) -> T | None:
    if patch_value.is_unset:
        return current

    if patch_value.is_clear:
        return None

    return patch_value.value


def _serialize_patch(
    patch_value: PatchValue[Any],
    serializer: Any,
) -> dict[str, Any]:
    if patch_value.is_unset:
        return {
            "operation": "unset",
        }

    if patch_value.is_clear:
        return {
            "operation": "clear",
        }

    return {
        "operation": "set",
        "value": serializer(
            patch_value.value
        ),
    }


def _deserialize_patch(
    payload: Mapping[str, Any],
    deserializer: Any,
) -> PatchValue[Any]:
    operation = str(
        payload["operation"]
    )

    if operation == "unset":
        return UNSET

    if operation == "clear":
        return CLEAR

    if operation == "set":
        return PatchValue.set(
            deserializer(
                payload["value"]
            )
        )

    raise ValueError(
        f"Unknown patch operation: {operation}."
    )


@dataclass(frozen=True, slots=True)
class ScenarioPatch:
    expected_version: int
    applied_at: datetime
    source_turn_id: str

    event_context: PatchValue[EventContext] = UNSET
    spatial_context: PatchValue[SpatialContext] = UNSET
    temporal_context: PatchValue[TemporalContext] = UNSET
    environmental_context: PatchValue[
        EnvironmentalContext
    ] = UNSET
    waste_context: PatchValue[WasteContext] = UNSET
    resource_context: PatchValue[ResourceContext] = UNSET
    constraints: PatchValue[ConstraintSet] = UNSET
    objectives: PatchValue[ObjectiveSet] = UNSET
    assumptions: PatchValue[AssumptionSet] = UNSET
    status: PatchValue[ScenarioStatus] = UNSET
    metadata: PatchValue[
        Mapping[str, SerializableMetadataValue]
    ] = UNSET

    def __post_init__(self) -> None:
        if (
            isinstance(self.expected_version, bool)
            or not isinstance(self.expected_version, int)
            or self.expected_version < 1
        ):
            raise ValueError(
                "expected_version must be an integer >= 1."
            )

        applied_at = ensure_timezone_aware(
            self.applied_at,
            "applied_at",
        )
        source_turn_id = _required_text(
            self.source_turn_id,
            "source_turn_id",
        )

        patch_types = (
            (
                "event_context",
                self.event_context,
                EventContext,
                True,
            ),
            (
                "spatial_context",
                self.spatial_context,
                SpatialContext,
                True,
            ),
            (
                "temporal_context",
                self.temporal_context,
                TemporalContext,
                True,
            ),
            (
                "environmental_context",
                self.environmental_context,
                EnvironmentalContext,
                True,
            ),
            (
                "waste_context",
                self.waste_context,
                WasteContext,
                True,
            ),
            (
                "resource_context",
                self.resource_context,
                ResourceContext,
                True,
            ),
            (
                "constraints",
                self.constraints,
                ConstraintSet,
                True,
            ),
            (
                "objectives",
                self.objectives,
                ObjectiveSet,
                True,
            ),
            (
                "assumptions",
                self.assumptions,
                AssumptionSet,
                True,
            ),
            (
                "status",
                self.status,
                ScenarioStatus,
                False,
            ),
        )

        for (
            field_name,
            patch_value,
            expected_type,
            allow_clear,
        ) in patch_types:
            _validate_patch_value(
                field_name=field_name,
                patch_value=patch_value,
                expected_type=expected_type,
                allow_clear=allow_clear,
            )

        if not isinstance(
            self.metadata,
            PatchValue,
        ):
            raise ValueError(
                "metadata must be a PatchValue."
            )

        metadata_patch = self.metadata

        if metadata_patch.is_set:
            if not isinstance(
                metadata_patch.value,
                Mapping,
            ):
                raise ValueError(
                    "metadata SET value must be a mapping."
                )

            metadata_patch = PatchValue.set(
                freeze_metadata(
                    metadata_patch.value
                )
            )

        operations = (
            self.event_context,
            self.spatial_context,
            self.temporal_context,
            self.environmental_context,
            self.waste_context,
            self.resource_context,
            self.constraints,
            self.objectives,
            self.assumptions,
            self.status,
            metadata_patch,
        )

        if all(
            operation.is_unset
            for operation in operations
        ):
            raise ValueError(
                "ScenarioPatch requires at least one operation."
            )

        object.__setattr__(
            self,
            "applied_at",
            applied_at,
        )
        object.__setattr__(
            self,
            "source_turn_id",
            source_turn_id,
        )
        object.__setattr__(
            self,
            "metadata",
            metadata_patch,
        )

    def to_dict(self) -> dict[str, Any]:
        def model_serializer(
            value: Any,
        ) -> dict[str, Any]:
            return value.to_dict()

        return {
            "expected_version": self.expected_version,
            "applied_at": serialize_primitive(
                self.applied_at
            ),
            "source_turn_id": self.source_turn_id,
            "event_context": _serialize_patch(
                self.event_context,
                model_serializer,
            ),
            "spatial_context": _serialize_patch(
                self.spatial_context,
                model_serializer,
            ),
            "temporal_context": _serialize_patch(
                self.temporal_context,
                model_serializer,
            ),
            "environmental_context": _serialize_patch(
                self.environmental_context,
                model_serializer,
            ),
            "waste_context": _serialize_patch(
                self.waste_context,
                model_serializer,
            ),
            "resource_context": _serialize_patch(
                self.resource_context,
                model_serializer,
            ),
            "constraints": _serialize_patch(
                self.constraints,
                model_serializer,
            ),
            "objectives": _serialize_patch(
                self.objectives,
                model_serializer,
            ),
            "assumptions": _serialize_patch(
                self.assumptions,
                model_serializer,
            ),
            "status": _serialize_patch(
                self.status,
                lambda value: value.value,
            ),
            "metadata": _serialize_patch(
                self.metadata,
                lambda value: serialize_primitive(
                    dict(value)
                ),
            ),
        }

    @classmethod
    def from_dict(
        cls,
        payload: Mapping[str, Any],
    ) -> ScenarioPatch:
        applied_at = deserialize_primitive(
            payload["applied_at"]
        )

        if not isinstance(
            applied_at,
            datetime,
        ):
            raise ValueError(
                "applied_at payload must resolve "
                "to datetime."
            )

        def patch_payload(
            key: str,
        ) -> Mapping[str, Any]:
            value = payload.get(
                key,
                {
                    "operation": "unset",
                },
            )

            if not isinstance(
                value,
                Mapping,
            ):
                raise ValueError(
                    f"{key} patch payload must be "
                    "a mapping."
                )

            return value

        def metadata_deserializer(
            value: Any,
        ) -> Mapping[str, Any]:
            restored = deserialize_primitive(
                value
            )

            if not isinstance(
                restored,
                Mapping,
            ):
                raise ValueError(
                    "metadata must resolve to a mapping."
                )

            return restored

        return cls(
            expected_version=int(
                payload["expected_version"]
            ),
            applied_at=applied_at,
            source_turn_id=str(
                payload["source_turn_id"]
            ),
            event_context=_deserialize_patch(
                patch_payload("event_context"),
                EventContext.from_dict,
            ),
            spatial_context=_deserialize_patch(
                patch_payload("spatial_context"),
                SpatialContext.from_dict,
            ),
            temporal_context=_deserialize_patch(
                patch_payload("temporal_context"),
                TemporalContext.from_dict,
            ),
            environmental_context=_deserialize_patch(
                patch_payload(
                    "environmental_context"
                ),
                EnvironmentalContext.from_dict,
            ),
            waste_context=_deserialize_patch(
                patch_payload("waste_context"),
                WasteContext.from_dict,
            ),
            resource_context=_deserialize_patch(
                patch_payload("resource_context"),
                ResourceContext.from_dict,
            ),
            constraints=_deserialize_patch(
                patch_payload("constraints"),
                ConstraintSet.from_dict,
            ),
            objectives=_deserialize_patch(
                patch_payload("objectives"),
                ObjectiveSet.from_dict,
            ),
            assumptions=_deserialize_patch(
                patch_payload("assumptions"),
                AssumptionSet.from_dict,
            ),
            status=_deserialize_patch(
                patch_payload("status"),
                lambda value: ScenarioStatus(
                    str(value)
                ),
            ),
            metadata=_deserialize_patch(
                patch_payload("metadata"),
                metadata_deserializer,
            ),
        )


class ScenarioUpdater:
    @staticmethod
    def apply(
        current_state: ScenarioState,
        patch: ScenarioPatch,
    ) -> ScenarioState:
        if not isinstance(
            current_state,
            ScenarioState,
        ):
            raise ValueError(
                "current_state must be a ScenarioState."
            )

        if not isinstance(
            patch,
            ScenarioPatch,
        ):
            raise ValueError(
                "patch must be a ScenarioPatch."
            )

        if (
            current_state.status
            is ScenarioStatus.CLOSED
        ):
            raise RuntimeError(
                "Cannot update a closed scenario."
            )

        if (
            patch.expected_version
            != current_state.version
        ):
            raise ScenarioVersionConflictError(
                "Expected version "
                f"{patch.expected_version}, but current "
                f"version is {current_state.version}."
            )

        if patch.applied_at < current_state.updated_at:
            raise ValueError(
                "applied_at must not be before the "
                "current state updated_at."
            )

        if patch.status.is_unset:
            status = current_state.status
        else:
            status = patch.status.value

        if patch.metadata.is_unset:
            metadata = current_state.metadata
        elif patch.metadata.is_clear:
            metadata = {}
        else:
            metadata = patch.metadata.value

        return replace(
            current_state,
            version=current_state.version + 1,
            status=status,
            event_context=_apply_optional_patch(
                current_state.event_context,
                patch.event_context,
            ),
            spatial_context=_apply_optional_patch(
                current_state.spatial_context,
                patch.spatial_context,
            ),
            temporal_context=_apply_optional_patch(
                current_state.temporal_context,
                patch.temporal_context,
            ),
            environmental_context=_apply_optional_patch(
                current_state.environmental_context,
                patch.environmental_context,
            ),
            waste_context=_apply_optional_patch(
                current_state.waste_context,
                patch.waste_context,
            ),
            resource_context=_apply_optional_patch(
                current_state.resource_context,
                patch.resource_context,
            ),
            constraints=_apply_optional_patch(
                current_state.constraints,
                patch.constraints,
            ),
            objectives=_apply_optional_patch(
                current_state.objectives,
                patch.objectives,
            ),
            assumptions=_apply_optional_patch(
                current_state.assumptions,
                patch.assumptions,
            ),
            updated_at=patch.applied_at,
            last_updated_by_turn_id=(
                patch.source_turn_id
            ),
            metadata=metadata,
        )