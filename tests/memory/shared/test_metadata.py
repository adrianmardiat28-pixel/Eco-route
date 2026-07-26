from decimal import Decimal

import pytest

from assistant.memory.shared.metadata import freeze_metadata


def test_empty_metadata_is_valid() -> None:
    metadata = freeze_metadata({})

    assert dict(metadata) == {}


def test_nested_serializable_metadata_is_valid() -> None:
    metadata = freeze_metadata(
        {
            "source": "user",
            "confidence": Decimal("0.8"),
            "flags": ["important", "temporary"],
            "details": {
                "version": 1,
                "active": True,
            },
        }
    )

    assert metadata["source"] == "user"
    assert metadata["confidence"] == Decimal("0.8")
    assert metadata["flags"] == (
        "important",
        "temporary",
    )


def test_arbitrary_metadata_object_is_rejected() -> None:
    class Unsupported:
        pass

    with pytest.raises(
        TypeError,
        match="serializable",
    ):
        freeze_metadata(
            {
                "value": Unsupported(),
            }
        )


def test_original_mapping_mutation_does_not_change_metadata() -> None:
    source = {
        "details": {
            "version": 1,
        }
    }

    metadata = freeze_metadata(source)

    source["details"]["version"] = 2

    assert metadata["details"]["version"] == 1


def test_original_list_mutation_does_not_change_metadata() -> None:
    flags = ["a", "b"]

    metadata = freeze_metadata(
        {
            "flags": flags,
        }
    )

    flags.append("c")

    assert metadata["flags"] == ("a", "b")