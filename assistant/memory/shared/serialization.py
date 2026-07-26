from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal
from enum import Enum
from typing import Any, Mapping

from assistant.memory.shared.temporal import (
    ensure_timezone_aware,
)


class SerializationError(ValueError):
    """Nilai tidak dapat diserialisasi sesuai kontrak."""


SerializedPrimitive = (
    None
    | bool
    | int
    | float
    | str
    | list["SerializedPrimitive"]
    | dict[str, "SerializedPrimitive"]
)


def serialize_primitive(
    value: Any,
) -> SerializedPrimitive:
    """
    Mengubah nilai Python yang didukung menjadi primitive
    yang aman untuk disimpan sebagai JSON.
    """

    # Enum harus diperiksa sebelum str/int karena beberapa enum
    # dapat mewarisi str atau int.
    if isinstance(value, Enum):
        return {
            "__type__": "enum",
            "enum_type": value.__class__.__name__,
            "value": serialize_primitive(value.value),
        }

    if isinstance(value, Decimal):
        if not value.is_finite():
            raise SerializationError(
                "Decimal value must be finite."
            )

        return {
            "__type__": "decimal",
            "value": str(value),
        }

    # datetime harus diperiksa sebelum date karena datetime
    # merupakan subclass dari date.
    if isinstance(value, datetime):
        try:
            aware = ensure_timezone_aware(
                value,
                "serialized datetime",
            )
        except ValueError as error:
            raise SerializationError(str(error)) from error

        return {
            "__type__": "datetime",
            "value": aware.isoformat(),
        }

    if isinstance(value, date):
        return {
            "__type__": "date",
            "value": value.isoformat(),
        }

    if value is None or isinstance(
        value,
        (
            bool,
            int,
            float,
            str,
        ),
    ):
        return value

    if isinstance(value, tuple):
        return {
            "__type__": "tuple",
            "items": [
                serialize_primitive(item)
                for item in value
            ],
        }

    if isinstance(value, frozenset):
        serialized_items = [
            serialize_primitive(item)
            for item in value
        ]

        # Membuat hasil serialisasi deterministik.
        serialized_items.sort(key=repr)

        return {
            "__type__": "frozenset",
            "items": serialized_items,
        }

    if isinstance(value, list):
        return [
            serialize_primitive(item)
            for item in value
        ]

    if isinstance(value, Mapping):
        serialized_mapping: dict[str, SerializedPrimitive] = {}

        for key, item in value.items():
            if not isinstance(key, str):
                raise SerializationError(
                    "Mapping keys must be strings."
                )

            serialized_mapping[key] = serialize_primitive(item)

        return serialized_mapping

    raise SerializationError(
        f"Unsupported serialization type: "
        f"{type(value).__name__}."
    )


def deserialize_primitive(
    value: SerializedPrimitive,
) -> Any:
    """
    Memulihkan primitive hasil serialize_primitive().
    """

    if value is None or isinstance(
        value,
        (
            bool,
            int,
            float,
            str,
        ),
    ):
        return value

    if isinstance(value, list):
        return [
            deserialize_primitive(item)
            for item in value
        ]

    if not isinstance(value, dict):
        raise SerializationError(
            f"Unsupported serialized value: {value!r}."
        )

    type_marker = value.get("__type__")

    if type_marker is None:
        return {
            key: deserialize_primitive(item)
            for key, item in value.items()
        }

    if type_marker == "decimal":
        restored = Decimal(str(value["value"]))

        if not restored.is_finite():
            raise SerializationError(
                "Deserialized Decimal value must be finite."
            )

        return restored

    if type_marker == "datetime":
        restored = datetime.fromisoformat(
            str(value["value"])
        )

        try:
            return ensure_timezone_aware(
                restored,
                "deserialized datetime",
            )
        except ValueError as error:
            raise SerializationError(str(error)) from error

    if type_marker == "date":
        return date.fromisoformat(
            str(value["value"])
        )

    if type_marker == "tuple":
        items = value.get("items")

        if not isinstance(items, list):
            raise SerializationError(
                "Serialized tuple items must be a list."
            )

        return tuple(
            deserialize_primitive(item)
            for item in items
        )

    if type_marker == "frozenset":
        items = value.get("items")

        if not isinstance(items, list):
            raise SerializationError(
                "Serialized frozenset items must be a list."
            )

        return frozenset(
            deserialize_primitive(item)
            for item in items
        )

    if type_marker == "enum":
        enum_type = value.get("enum_type")

        if not isinstance(enum_type, str) or not enum_type.strip():
            raise SerializationError(
                "Serialized enum must contain enum_type."
            )

        # Shared primitive layer belum mengetahui class enum domain.
        # Karena itu enum dipulihkan sebagai representasi terstruktur.
        return {
            "__type__": "enum",
            "enum_type": enum_type,
            "value": deserialize_primitive(
                value.get("value")
            ),
        }

    raise SerializationError(
        f"Unknown serialized type marker: {type_marker!r}."
    )


@dataclass(frozen=True, slots=True)
class SchemaEnvelope:
    schema_name: str
    schema_version: int
    payload: Mapping[str, Any]

    def __post_init__(self) -> None:
        normalized_name = str(self.schema_name).strip()

        if not normalized_name:
            raise ValueError(
                "schema_name must not be blank."
            )

        if (
            isinstance(self.schema_version, bool)
            or not isinstance(self.schema_version, int)
            or self.schema_version < 1
        ):
            raise ValueError(
                "schema_version must be an integer >= 1."
            )

        serialized_payload = serialize_primitive(
            dict(self.payload)
        )

        if not isinstance(serialized_payload, dict):
            raise SerializationError(
                "SchemaEnvelope payload must serialize "
                "to a mapping."
            )

        object.__setattr__(
            self,
            "schema_name",
            normalized_name,
        )
        object.__setattr__(
            self,
            "payload",
            serialized_payload,
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_name": self.schema_name,
            "schema_version": self.schema_version,
            "payload": dict(self.payload),
        }