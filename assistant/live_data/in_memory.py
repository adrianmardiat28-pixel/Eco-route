from __future__ import annotations

from typing import Any

from assistant.live_data.enums import (
    LiveDataStatus,
    LiveDataType,
)
from assistant.live_data.errors import (
    UnsupportedLiveDataTypeError,
)
from assistant.live_data.models import (
    LiveDataRecord,
    LiveDataSnapshot,
)
from assistant.live_data.query import (
    LiveDataQuery,
)


def _required_text(
    value: Any,
    field_name: str,
) -> str:
    normalized = str(
        value or ""
    ).strip()

    if not normalized:
        raise ValueError(
            f"{field_name} must not be blank."
        )

    return normalized


class InMemoryLiveDataProvider:
    """
    Provider live data deterministik berbasis memory proses.
    """

    def __init__(
        self,
        *,
        provider_name: str,
        supported_types: tuple[
            LiveDataType,
            ...,
        ],
        records: tuple[
            LiveDataRecord,
            ...,
        ] = (),
    ) -> None:
        normalized_name = _required_text(
            provider_name,
            "provider_name",
        )

        if not isinstance(
            supported_types,
            tuple,
        ):
            raise TypeError(
                "supported_types must be a tuple."
            )

        if not supported_types:
            raise ValueError(
                "supported_types must not be empty."
            )

        if not all(
            isinstance(
                data_type,
                LiveDataType,
            )
            for data_type in supported_types
        ):
            raise TypeError(
                "supported_types must contain "
                "LiveDataType values."
            )

        if (
            len(set(supported_types))
            != len(supported_types)
        ):
            raise ValueError(
                "supported_types must not "
                "contain duplicates."
            )

        if not isinstance(
            records,
            tuple,
        ):
            raise TypeError(
                "records must be a tuple."
            )

        if not all(
            isinstance(
                record,
                LiveDataRecord,
            )
            for record in records
        ):
            raise TypeError(
                "records must contain "
                "LiveDataRecord values."
            )

        record_ids = [
            record.record_id
            for record in records
        ]

        if (
            len(set(record_ids))
            != len(record_ids)
        ):
            raise ValueError(
                "record_id values must be unique."
            )

        self._provider_name = normalized_name
        self._supported_types = (
            supported_types
        )
        self._records: dict[
            str,
            LiveDataRecord,
        ] = {}

        for record in records:
            self._validate_record(
                record
            )

            self._records[
                record.record_id
            ] = record

    @property
    def provider_name(self) -> str:
        return self._provider_name

    @property
    def supported_types(
        self,
    ) -> tuple[LiveDataType, ...]:
        return self._supported_types

    @property
    def record_count(self) -> int:
        return len(self._records)

    def add_record(
        self,
        record: LiveDataRecord,
    ) -> None:
        self._validate_record(
            record
        )

        if record.record_id in self._records:
            raise ValueError(
                "record_id already exists."
            )

        self._records[
            record.record_id
        ] = record

    def remove_record(
        self,
        record_id: str,
    ) -> None:
        normalized_id = _required_text(
            record_id,
            "record_id",
        )

        self._records.pop(
            normalized_id,
            None,
        )

    def has_record(
        self,
        record_id: str,
    ) -> bool:
        normalized_id = _required_text(
            record_id,
            "record_id",
        )

        return (
            normalized_id
            in self._records
        )

    def get_records(
        self,
    ) -> tuple[LiveDataRecord, ...]:
        return tuple(
            sorted(
                self._records.values(),
                key=lambda record: (
                    record.observed_at,
                    record.record_id,
                ),
            )
        )

    def clear(self) -> None:
        self._records.clear()

    def fetch(
        self,
        query: LiveDataQuery,
    ) -> LiveDataSnapshot:
        if not isinstance(
            query,
            LiveDataQuery,
        ):
            raise TypeError(
                "query must be LiveDataQuery."
            )

        requested_types = (
            query.requested_types
            if query.requested_types
            else self._supported_types
        )

        unsupported_types = tuple(
            data_type
            for data_type in requested_types
            if (
                data_type
                not in self._supported_types
            )
        )

        if unsupported_types:
            unsupported_values = ", ".join(
                data_type.value
                for data_type
                in unsupported_types
            )

            raise UnsupportedLiveDataTypeError(
                "Unsupported live data type: "
                f"{unsupported_values}."
            )

        matching_records = tuple(
            record
            for record in self.get_records()
            if (
                record.data_type
                in requested_types
            )
        )

        available_types = {
            record.data_type
            for record in matching_records
        }

        missing_types = tuple(
            data_type
            for data_type in requested_types
            if data_type not in available_types
        )

        errors = tuple(
            (
                "No records available for "
                f"{data_type.value}."
            )
            for data_type in missing_types
        )

        if not matching_records:
            status = (
                LiveDataStatus.UNAVAILABLE
            )

        elif missing_types:
            status = (
                LiveDataStatus.PARTIAL
            )

        else:
            status = (
                LiveDataStatus.AVAILABLE
            )

        return LiveDataSnapshot(
            query=query,
            records=matching_records,
            fetched_at=query.requested_at,
            provider_name=self.provider_name,
            status=status,
            errors=errors,
            metadata={
                "requested_types": tuple(
                    data_type.value
                    for data_type
                    in requested_types
                ),
                "supported_types": tuple(
                    data_type.value
                    for data_type
                    in self.supported_types
                ),
            },
        )

    def _validate_record(
        self,
        record: LiveDataRecord,
    ) -> None:
        if not isinstance(
            record,
            LiveDataRecord,
        ):
            raise TypeError(
                "record must be LiveDataRecord."
            )

        if (
            record.source
            != self.provider_name
        ):
            raise ValueError(
                "record source must match "
                "provider_name."
            )

        if (
            record.data_type
            not in self.supported_types
        ):
            raise ValueError(
                "record data_type must be "
                "supported by provider."
            )