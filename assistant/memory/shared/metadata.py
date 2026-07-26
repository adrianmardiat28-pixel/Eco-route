from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from enum import Enum
from types import MappingProxyType
from typing import Any, Mapping

from assistant.memory.shared.numeric import to_decimal
from assistant.memory.shared.temporal import (
    ensure_timezone_aware,
)


SerializableMetadataValue = (
    None
    | bool
    | int
    | Decimal
    | str
    | date
    | datetime
    | Enum
    | tuple["SerializableMetadataValue", ...]
    | Mapping[str, "SerializableMetadataValue"]
)


def _freeze_value(value: Any) -> SerializableMetadataValue:
    if value is None or isinstance(
        value,
        (
            bool,
            int,
            str,
            date,
            Enum,
        ),
    ):
        if isinstance(value, datetime):
            return ensure_timezone_aware(
                value,
                "metadata datetime",
            )

        return value

    if isinstance(value, Decimal):
        return to_decimal(value)

    if isinstance(value, float):
        return to_decimal(value)

    if isinstance(value, Mapping):
        return freeze_metadata(value)

    if isinstance(value, (list, tuple, set, frozenset)):
        return tuple(
            _freeze_value(item)
            for item in value
        )

    raise TypeError(
        f"Metadata value {value!r} is not serializable."
    )


def freeze_metadata(
    metadata: Mapping[str, Any] | None,
) -> Mapping[str, SerializableMetadataValue]:
    """
    Menyalin dan membekukan metadata secara rekursif.
    """

    if metadata is None:
        return MappingProxyType({})

    frozen: dict[str, SerializableMetadataValue] = {}

    for key, value in metadata.items():
        normalized_key = str(key).strip()

        if not normalized_key:
            raise ValueError(
                "Metadata key must not be blank."
            )

        frozen[normalized_key] = _freeze_value(value)

    return MappingProxyType(frozen)