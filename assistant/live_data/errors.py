from __future__ import annotations


class LiveDataError(Exception):
    """
    Base error untuk subsistem live data.
    """


class LiveDataValidationError(
    LiveDataError
):
    """
    Error validasi operasi live data.
    """


class LiveDataProviderError(
    LiveDataError
):
    """
    Base error untuk kegagalan provider.
    """


class UnsupportedLiveDataTypeError(
    LiveDataProviderError
):
    """
    Provider tidak mendukung tipe data yang diminta.
    """


class LiveDataUnavailableError(
    LiveDataProviderError
):
    """
    Provider tidak dapat menyediakan data.
    """