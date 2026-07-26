from __future__ import annotations

from copy import deepcopy
from typing import Any

from assistant.live_data.models import (
    LiveDataRecord,
    LiveDataSnapshot,
)
from assistant.memory.shared.serialization import (
    serialize_primitive,
)


class LiveDataContextBuilder:
    """
    Mengubah LiveDataSnapshot menjadi dictionary yang
    dapat dimasukkan ke ReasoningContext.live_data.
    """

    def build(
        self,
        snapshot: LiveDataSnapshot,
    ) -> dict[str, Any]:
        if not isinstance(
            snapshot,
            LiveDataSnapshot,
        ):
            raise TypeError(
                "snapshot must be LiveDataSnapshot."
            )

        records = [
            self._build_record(
                record
            )
            for record in sorted(
                snapshot.records,
                key=lambda item: (
                    item.observed_at,
                    item.record_id,
                ),
            )
        ]

        result = {
            "records": records,
            "metadata": {
                "provider_name": (
                    snapshot.provider_name
                ),
                "status": (
                    snapshot.status.value
                ),
                "fetched_at": (
                    snapshot.fetched_at.isoformat()
                ),
                "record_count": (
                    snapshot.record_count
                ),
                "errors": list(
                    snapshot.errors
                ),
                "query": {
                    "conversation_id": (
                        snapshot.query
                        .conversation_id
                    ),
                    "location_id": (
                        snapshot.query
                        .location_id
                    ),
                    "requested_types": [
                        data_type.value
                        for data_type
                        in (
                            snapshot.query
                            .requested_types
                        )
                    ],
                },
                "snapshot_metadata": (
                    serialize_primitive(
                        snapshot.metadata
                    )
                ),
            },
        }

        return deepcopy(
            result
        )

    def build_dict(
        self,
        snapshot: LiveDataSnapshot,
    ) -> dict[str, Any]:
        return self.build(
            snapshot
        )

    def _build_record(
        self,
        record: LiveDataRecord,
    ) -> dict[str, Any]:
        return {
            "record_id": record.record_id,
            "content": record.content,
            "source": record.source,
            "category": "live_data",
            "data_type": (
                record.data_type.value
            ),
            "score": record.confidence,
            "confidence": record.confidence,
            "observed_at": (
                record.observed_at.isoformat()
            ),
            "metadata": serialize_primitive(
                record.metadata
            ),
        }