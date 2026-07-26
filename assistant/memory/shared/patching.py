from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Generic, TypeVar, cast


T = TypeVar("T")


class PatchState(str, Enum):
    UNSET = "unset"
    SET = "set"
    CLEAR = "clear"

class PatchOperation(str, Enum):
    SET = "set"
    ADD = "add"
    UPDATE = "update"
    REMOVE = "remove"
    CLEAR = "clear"
    REPLACE = "replace"

@dataclass(frozen=True, slots=True)
class PatchValue(Generic[T]):
    """
    Nilai patch yang membedakan:
    - field tidak diubah;
    - field di-set;
    - field dihapus.
    """

    _state: PatchState
    _value: T | None = None

    @classmethod
    def unset(cls) -> "PatchValue[T]":
        return cls(
            _state=PatchState.UNSET,
        )

    @classmethod
    def set(cls, value: T) -> "PatchValue[T]":
        return cls(
            _state=PatchState.SET,
            _value=value,
        )

    @classmethod
    def clear(cls) -> "PatchValue[T]":
        return cls(
            _state=PatchState.CLEAR,
        )

    @property
    def is_unset(self) -> bool:
        return self._state is PatchState.UNSET

    @property
    def is_set(self) -> bool:
        return self._state is PatchState.SET

    @property
    def is_clear(self) -> bool:
        return self._state is PatchState.CLEAR

    @property
    def value(self) -> T:
        if not self.is_set:
            raise ValueError(
                "PatchValue does not contain a set value."
            )

        return cast(T, self._value)


UNSET: PatchValue[object] = PatchValue.unset()
CLEAR: PatchValue[object] = PatchValue.clear()

