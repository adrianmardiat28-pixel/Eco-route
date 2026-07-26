from __future__ import annotations

from typing import Any

from assistant.live_data.enums import (
    LiveDataStatus,
    LiveDataType,
)
from assistant.live_data.freshness import (
    FreshnessPolicy,
)
from assistant.live_data.models import (
    LiveDataRecord,
    LiveDataSnapshot,
)
from assistant.live_data.protocol import (
    LiveDataProvider,
)
from assistant.live_data.query import (
    LiveDataQuery,
)


class LiveDataManager:
    """
    Mengorkestrasi beberapa LiveDataProvider.
    """

    def __init__(
        self,
        *,
        providers: tuple[
            LiveDataProvider,
            ...,
        ],
        freshness_policy: FreshnessPolicy,
    ) -> None:
        if not isinstance(
            providers,
            tuple,
        ):
            raise TypeError(
                "providers must be a tuple."
            )

        if not providers:
            raise ValueError(
                "providers must not be empty."
            )

        if not all(
            isinstance(
                provider,
                LiveDataProvider,
            )
            for provider in providers
        ):
            raise TypeError(
                "providers must contain "
                "LiveDataProvider values."
            )

        if not isinstance(
            freshness_policy,
            FreshnessPolicy,
        ):
            raise TypeError(
                "freshness_policy must be "
                "FreshnessPolicy."
            )

        names = tuple(
            provider.provider_name
            for provider in providers
        )

        if len(set(names)) != len(names):
            raise ValueError(
                "provider names must be unique."
            )

        providers_by_type: dict[
            LiveDataType,
            LiveDataProvider,
        ] = {}

        for provider in providers:
            for data_type in (
                provider.supported_types
            ):
                if (
                    data_type
                    in providers_by_type
                ):
                    raise ValueError(
                        "live data type must be "
                        "owned by only one provider."
                    )

                providers_by_type[
                    data_type
                ] = provider

        self._providers = providers
        self._providers_by_type = (
            providers_by_type
        )
        self._freshness_policy = (
            freshness_policy
        )

    @property
    def provider_count(self) -> int:
        return len(self._providers)

    @property
    def provider_names(
        self,
    ) -> tuple[str, ...]:
        return tuple(
            provider.provider_name
            for provider in self._providers
        )

    @property
    def freshness_policy(
        self,
    ) -> FreshnessPolicy:
        return self._freshness_policy

    def get_provider_for_type(
        self,
        data_type: LiveDataType,
    ) -> LiveDataProvider | None:
        if not isinstance(
            data_type,
            LiveDataType,
        ):
            raise TypeError(
                "data_type must be LiveDataType."
            )

        return self._providers_by_type.get(
            data_type
        )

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

        if not query.requested_types:
            raise ValueError(
                "LiveDataManager requires "
                "requested_types."
            )

        providers_to_types: dict[
            LiveDataProvider,
            list[LiveDataType],
        ] = {}

        for data_type in query.requested_types:
            provider = (
                self.get_provider_for_type(
                    data_type
                )
            )

            if provider is None:
                raise ValueError(
                    "No provider registered for "
                    f"{data_type.value}."
                )

            providers_to_types.setdefault(
                provider,
                [],
            ).append(
                data_type
            )

        collected_records: list[
            LiveDataRecord
        ] = []
        collected_errors: list[str] = []
        providers_used: list[str] = []
        successful_providers: list[str] = []
        failed_providers: list[str] = []

        for provider, requested_types in (
            providers_to_types.items()
        ):
            providers_used.append(
                provider.provider_name
            )

            provider_query = LiveDataQuery(
                question=query.question,
                intent=query.intent,
                requested_types=tuple(
                    requested_types
                ),
                requested_at=query.requested_at,
                conversation_id=(
                    query.conversation_id
                ),
                location_id=query.location_id,
                metadata=query.metadata,
            )

            try:
                provider_snapshot = (
                    provider.fetch(
                        provider_query
                    )
                )

            except Exception as error:
                failed_providers.append(
                    provider.provider_name
                )

                error_message = str(
                    error
                ).strip()

                if not error_message:
                    error_message = (
                        error.__class__.__name__
                    )

                collected_errors.append(
                    f"{provider.provider_name}: "
                    f"{error_message}"
                )

                continue

            successful_providers.append(
                provider.provider_name
            )

            collected_errors.extend(
                (
                    f"{provider.provider_name}: "
                    f"{error}"
                )
                for error
                in provider_snapshot.errors
            )

            for record in provider_snapshot.records:
                collected_records.append(
                    self._with_freshness(
                        record=record,
                        reference_at=(
                            query.requested_at
                        ),
                        provider_name=(
                            provider.provider_name
                        ),
                    )
                )

        ordered_records = tuple(
            sorted(
                collected_records,
                key=lambda record: (
                    record.observed_at,
                    record.record_id,
                ),
            )
        )

        if not ordered_records:
            status = (
                LiveDataStatus.UNAVAILABLE
            )

            if not collected_errors:
                collected_errors.append(
                    "No live data records available."
                )

        elif collected_errors:
            status = LiveDataStatus.PARTIAL

        else:
            status = (
                LiveDataStatus.AVAILABLE
            )

        return LiveDataSnapshot(
            query=query,
            records=ordered_records,
            fetched_at=query.requested_at,
            provider_name="live_data_manager",
            status=status,
            errors=tuple(
                collected_errors
            ),
            metadata={
                "providers_used": tuple(
                    providers_used
                ),
                "successful_providers": tuple(
                    successful_providers
                ),
                "failed_providers": tuple(
                    failed_providers
                ),
                "requested_types": tuple(
                    data_type.value
                    for data_type
                    in query.requested_types
                ),
                "fresh_record_count": sum(
                    1
                    for record
                    in ordered_records
                    if (
                        record.metadata.get(
                            "freshness"
                        )
                        == "fresh"
                        or record.metadata.get(
                            "freshness"
                        ).value
                        == "fresh"
                    )
                ),
                "stale_record_count": sum(
                    1
                    for record
                    in ordered_records
                    if (
                        record.metadata.get(
                            "freshness"
                        )
                        == "stale"
                        or record.metadata.get(
                            "freshness"
                        ).value
                        == "stale"
                    )
                ),
            },
        )

    def _with_freshness(
        self,
        *,
        record: LiveDataRecord,
        reference_at,
        provider_name: str,
    ) -> LiveDataRecord:
        freshness = (
            self._freshness_policy.classify(
                data_type=record.data_type,
                observed_at=record.observed_at,
                reference_at=reference_at,
            )
        )

        age_seconds = int(
            (
                reference_at
                - record.observed_at
            ).total_seconds()
        )

        metadata: dict[str, Any] = dict(
            record.metadata
        )

        metadata.update(
            {
                "freshness": freshness,
                "age_seconds": age_seconds,
                "provider_name": (
                    provider_name
                ),
            }
        )

        return LiveDataRecord(
            record_id=record.record_id,
            data_type=record.data_type,
            content=record.content,
            source=record.source,
            observed_at=record.observed_at,
            confidence=record.confidence,
            metadata=metadata,
        )