from __future__ import annotations

from typing import Protocol, runtime_checkable

from assistant.live_data.enums import (
    LiveDataType,
)
from assistant.live_data.models import (
    LiveDataSnapshot,
)
from assistant.live_data.query import (
    LiveDataQuery,
)


@runtime_checkable
class LiveDataProvider(Protocol):
    """
    Kontrak provider untuk mengambil live data.

    Provider hanya bertanggung jawab mengambil data
    dan mengembalikan LiveDataSnapshot.
    """

    @property
    def provider_name(self) -> str:
        """
        Nama unik provider.
        """

        ...

    @property
    def supported_types(
        self,
    ) -> tuple[LiveDataType, ...]:
        """
        Jenis live data yang didukung provider.
        """

        ...

    def fetch(
        self,
        query: LiveDataQuery,
    ) -> LiveDataSnapshot:
        """
        Mengambil live data berdasarkan query.
        """

        ...