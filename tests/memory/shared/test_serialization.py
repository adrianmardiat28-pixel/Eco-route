from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from enum import Enum

import pytest

from assistant.memory.shared.serialization import (
    SchemaEnvelope,
    SerializationError,
    deserialize_primitive,
    serialize_primitive,
)


UTC_PLUS_7 = timezone(timedelta(hours=7))


class ExampleStatus(str, Enum):
    ACTIVE = "active"
    CLOSED = "closed"


def test_decimal_round_trip() -> None:
    value = Decimal("1000.250")

    serialized = serialize_primitive(value)
    restored = deserialize_primitive(serialized)

    assert restored == value
    assert isinstance(restored, Decimal)


def test_datetime_round_trip_preserves_timezone() -> None:
    value = datetime(
        2026,
        7,
        25,
        15,
        30,
        tzinfo=UTC_PLUS_7,
    )

    serialized = serialize_primitive(value)
    restored = deserialize_primitive(serialized)

    assert restored == value
    assert restored.utcoffset() == timedelta(hours=7)


def test_naive_datetime_serialization_is_rejected() -> None:
    value = datetime(2026, 7, 25, 15, 30)

    with pytest.raises(
        SerializationError,
        match="timezone-aware",
    ):
        serialize_primitive(value)


def test_date_round_trip() -> None:
    value = date(2026, 7, 25)

    restored = deserialize_primitive(
        serialize_primitive(value)
    )

    assert restored == value
    assert isinstance(restored, date)
    assert not isinstance(restored, datetime)


def test_enum_round_trip_returns_serialized_enum_value() -> None:
    serialized = serialize_primitive(
        ExampleStatus.ACTIVE
    )

    assert serialized == {
        "__type__": "enum",
        "enum_type": "ExampleStatus",
        "value": "active",
    }


def test_tuple_round_trip() -> None:
    value = (
        "vehicle",
        Decimal("3"),
        True,
    )

    restored = deserialize_primitive(
        serialize_primitive(value)
    )

    assert restored == value
    assert isinstance(restored, tuple)


def test_frozenset_round_trip() -> None:
    value = frozenset(
        {
            "organic",
            "plastic",
        }
    )

    restored = deserialize_primitive(
        serialize_primitive(value)
    )

    assert restored == value
    assert isinstance(restored, frozenset)


def test_mapping_round_trip() -> None:
    value = {
        "quantity": Decimal("100"),
        "active": True,
        "tags": ("critical", "night"),
    }

    restored = deserialize_primitive(
        serialize_primitive(value)
    )

    assert restored == value


def test_unsupported_object_is_rejected() -> None:
    class Unsupported:
        pass

    with pytest.raises(
        SerializationError,
        match="Unsupported",
    ):
        serialize_primitive(Unsupported())


def test_schema_envelope_accepts_supported_version() -> None:
    envelope = SchemaEnvelope(
        schema_name="scenario-state",
        schema_version=1,
        payload={
            "scenario_id": "SCN-001",
        },
    )

    assert envelope.schema_version == 1


def test_schema_envelope_rejects_invalid_version() -> None:
    with pytest.raises(
        ValueError,
        match="schema_version",
    ):
        SchemaEnvelope(
            schema_name="scenario-state",
            schema_version=0,
            payload={},
        )