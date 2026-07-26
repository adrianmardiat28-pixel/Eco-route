import pytest

from assistant.memory.shared.patching import (
    CLEAR,
    UNSET,
    PatchValue,
    PatchOperation,
)


def test_unset_and_clear_are_distinct() -> None:
    assert UNSET is not CLEAR


def test_patch_value_set_stores_value() -> None:
    patch = PatchValue.set("Zona A")

    assert patch.is_set
    assert patch.value == "Zona A"
    assert not patch.is_unset
    assert not patch.is_clear


def test_patch_value_unset_preserves_existing_value() -> None:
    patch = PatchValue.unset()

    assert patch.is_unset
    assert not patch.is_set
    assert not patch.is_clear


def test_patch_value_clear_represents_explicit_removal() -> None:
    patch = PatchValue.clear()

    assert patch.is_clear
    assert not patch.is_set
    assert not patch.is_unset


def test_reading_value_from_non_set_patch_is_rejected() -> None:
    patch = PatchValue.clear()

    with pytest.raises(
        ValueError,
        match="does not contain",
    ):
        _ = patch.value

def test_core_patch_operations_are_available() -> None:
    assert PatchOperation.SET.value == "set"
    assert PatchOperation.ADD.value == "add"
    assert PatchOperation.UPDATE.value == "update"
    assert PatchOperation.REMOVE.value == "remove"
    assert PatchOperation.CLEAR.value == "clear"
    assert PatchOperation.REPLACE.value == "replace"