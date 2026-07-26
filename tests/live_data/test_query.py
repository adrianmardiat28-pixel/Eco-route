from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest

from assistant.live_data.enums import (
    LiveDataType,
)
from assistant.live_data.query import (
    LiveDataQuery,
)


UTC_PLUS_7 = timezone(
    timedelta(hours=7)
)


def aware_datetime() -> datetime:
    return datetime(
        2026,
        7,
        26,
        10,
        0,
        tzinfo=UTC_PLUS_7,
    )


def test_valid_live_data_query() -> None:
    query = LiveDataQuery(
        question="  Bagaimana kondisi armada?  ",
        intent="  fleet_status  ",
        requested_types=(
            LiveDataType.FLEET_STATUS,
            LiveDataType.VEHICLE_STATUS,
        ),
        requested_at=aware_datetime(),
        conversation_id="  CONVERSATION-001  ",
        location_id="  LOCATION-001  ",
        metadata={
            "requested_by": "assistant",
        },
    )

    assert (
        query.question
        == "Bagaimana kondisi armada?"
    )
    assert query.intent == "fleet_status"
    assert query.conversation_id == "CONVERSATION-001"
    assert query.location_id == "LOCATION-001"
    assert query.requested_types == (
        LiveDataType.FLEET_STATUS,
        LiveDataType.VEHICLE_STATUS,
    )
    assert query.metadata["requested_by"] == "assistant"


@pytest.mark.parametrize(
    "question",
    [
        "",
        "   ",
        None,
    ],
)
def test_query_rejects_blank_question(
    question,
) -> None:
    with pytest.raises(
        ValueError,
        match="question must not be blank",
    ):
        LiveDataQuery(
            question=question,
            intent="general",
            requested_types=(),
            requested_at=aware_datetime(),
        )


@pytest.mark.parametrize(
    "intent",
    [
        "",
        "   ",
        None,
    ],
)
def test_query_rejects_blank_intent(
    intent,
) -> None:
    with pytest.raises(
        ValueError,
        match="intent must not be blank",
    ):
        LiveDataQuery(
            question="Pertanyaan.",
            intent=intent,
            requested_types=(),
            requested_at=aware_datetime(),
        )


def test_query_rejects_naive_requested_at() -> None:
    with pytest.raises(
        ValueError,
        match="requested_at must be timezone-aware",
    ):
        LiveDataQuery(
            question="Pertanyaan.",
            intent="general",
            requested_types=(),
            requested_at=datetime(
                2026,
                7,
                26,
                10,
                0,
            ),
        )


def test_query_requires_requested_types_tuple() -> None:
    with pytest.raises(
        TypeError,
        match="requested_types must be a tuple",
    ):
        LiveDataQuery(
            question="Pertanyaan.",
            intent="general",
            requested_types=[
                LiveDataType.FLEET_STATUS
            ],
            requested_at=aware_datetime(),
        )


def test_query_rejects_invalid_requested_type() -> None:
    with pytest.raises(
        TypeError,
        match=(
            "requested_types must contain "
            "LiveDataType values"
        ),
    ):
        LiveDataQuery(
            question="Pertanyaan.",
            intent="general",
            requested_types=(
                "fleet_status",
            ),
            requested_at=aware_datetime(),
        )


def test_query_rejects_duplicate_requested_types() -> None:
    with pytest.raises(
        ValueError,
        match=(
            "requested_types must not "
            "contain duplicates"
        ),
    ):
        LiveDataQuery(
            question="Pertanyaan.",
            intent="general",
            requested_types=(
                LiveDataType.FLEET_STATUS,
                LiveDataType.FLEET_STATUS,
            ),
            requested_at=aware_datetime(),
        )


@pytest.mark.parametrize(
    "field_name",
    [
        "conversation_id",
        "location_id",
    ],
)
def test_optional_identifier_rejects_blank_text(
    field_name: str,
) -> None:
    values = {
        "question": "Pertanyaan.",
        "intent": "general",
        "requested_types": (),
        "requested_at": aware_datetime(),
        field_name: "   ",
    }

    with pytest.raises(
        ValueError,
        match=f"{field_name} must not be blank",
    ):
        LiveDataQuery(**values)


def test_query_metadata_is_defensively_frozen() -> None:
    metadata = {
        "filters": [
            "active",
        ],
    }

    query = LiveDataQuery(
        question="Pertanyaan.",
        intent="general",
        requested_types=(),
        requested_at=aware_datetime(),
        metadata=metadata,
    )

    metadata["filters"].append(
        "maintenance"
    )

    assert query.metadata["filters"] == (
        "active",
    )

    with pytest.raises(TypeError):
        query.metadata["new_key"] = "value"


def test_query_to_dict_is_serializable() -> None:
    query = LiveDataQuery(
        question="Pertanyaan.",
        intent="general",
        requested_types=(
            LiveDataType.ROUTE_STATUS,
        ),
        requested_at=aware_datetime(),
        conversation_id="CONVERSATION-001",
        metadata={
            "priority": 1,
        },
    )

    result = query.to_dict()

    assert result == {
        "question": "Pertanyaan.",
        "intent": "general",
        "requested_types": [
            "route_status",
        ],
        "requested_at": (
            "2026-07-26T10:00:00+07:00"
        ),
        "conversation_id": "CONVERSATION-001",
        "location_id": None,
        "metadata": {
            "priority": 1,
        },
    }