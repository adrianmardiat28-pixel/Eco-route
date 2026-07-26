from dataclasses import replace
from datetime import datetime, timedelta, timezone

import pytest

from assistant.memory.context import (
    ConversationContext,
)
from assistant.memory.domain.assumption_set import (
    AssumptionCategory,
    AssumptionItem,
    AssumptionSet,
    AssumptionStatus,
)
from assistant.memory.domain.constraint_set import (
    ConstraintCategory,
    ConstraintItem,
    ConstraintSet,
    ConstraintStatus,
)
from assistant.memory.domain.conversation_session import (
    ConversationSession,
)
from assistant.memory.domain.conversation_turn import (
    ConversationRole,
    ConversationTurn,
)
from assistant.memory.domain.objective_set import (
    ObjectiveCategory,
    ObjectiveItem,
    ObjectiveSet,
    ObjectiveStatus,
)
from assistant.memory.domain.scenario_state import (
    ScenarioState,
)


UTC_PLUS_7 = timezone(
    timedelta(hours=7)
)


def make_datetime(
    minute: int = 0,
) -> datetime:
    return datetime(
        2026,
        7,
        25,
        10,
        minute,
        tzinfo=UTC_PLUS_7,
    )


def make_turn(
    *,
    turn_id: str,
    sequence_number: int,
) -> ConversationTurn:
    return ConversationTurn(
        turn_id=turn_id,
        conversation_id="CONVERSATION-001",
        sequence_number=sequence_number,
        role=ConversationRole.USER,
        content=f"Pesan {sequence_number}",
        created_at=make_datetime(
            sequence_number
        ),
    )


def make_scenario() -> ScenarioState:
    constraints = ConstraintSet(
        constraints=(
            ConstraintItem(
                constraint_id="CONSTRAINT-ACTIVE",
                category=ConstraintCategory.CAPACITY,
                description="Kapasitas terbatas.",
                status=ConstraintStatus.ACTIVE,
            ),
            ConstraintItem(
                constraint_id="CONSTRAINT-VIOLATED",
                category=ConstraintCategory.TIME,
                description="Jadwal terlambat.",
                status=ConstraintStatus.VIOLATED,
            ),
            ConstraintItem(
                constraint_id="CONSTRAINT-SATISFIED",
                category=ConstraintCategory.ACCESS,
                description="Akses tersedia.",
                status=ConstraintStatus.SATISFIED,
            ),
        )
    )

    objectives = ObjectiveSet(
        objectives=(
            ObjectiveItem(
                objective_id="OBJECTIVE-ACTIVE",
                category=ObjectiveCategory.EFFICIENCY,
                description="Meningkatkan efisiensi.",
                status=ObjectiveStatus.ACTIVE,
            ),
            ObjectiveItem(
                objective_id="OBJECTIVE-UNMET",
                category=ObjectiveCategory.RECYCLING,
                description="Target daur ulang belum tercapai.",
                status=ObjectiveStatus.UNMET,
            ),
            ObjectiveItem(
                objective_id="OBJECTIVE-ACHIEVED",
                category=ObjectiveCategory.SAFETY,
                description="Target keselamatan tercapai.",
                status=ObjectiveStatus.ACHIEVED,
            ),
        )
    )

    assumptions = AssumptionSet(
        assumptions=(
            AssumptionItem(
                assumption_id="ASSUMPTION-PROPOSED",
                category=AssumptionCategory.DEMAND,
                statement="Volume akan meningkat.",
                status=AssumptionStatus.PROPOSED,
            ),
            AssumptionItem(
                assumption_id="ASSUMPTION-CONFIRMED",
                category=AssumptionCategory.EVENT,
                statement="Acara berlangsung dua hari.",
                status=AssumptionStatus.CONFIRMED,
            ),
            AssumptionItem(
                assumption_id="ASSUMPTION-REJECTED",
                category=AssumptionCategory.WEATHER,
                statement="Tidak akan hujan.",
                status=AssumptionStatus.REJECTED,
            ),
        )
    )

    return ScenarioState(
        scenario_id="SCENARIO-001",
        conversation_id="CONVERSATION-001",
        version=2,
        created_at=make_datetime(),
        updated_at=make_datetime(3),
        constraints=constraints,
        objectives=objectives,
        assumptions=assumptions,
    )


def make_session() -> ConversationSession:
    return ConversationSession(
        conversation_id="CONVERSATION-001",
        created_at=make_datetime(),
        updated_at=make_datetime(3),
        active_scenario_id="SCENARIO-001",
        state_version=2,
    )


def test_context_sorts_recent_turns() -> None:
    first = make_turn(
        turn_id="TURN-001",
        sequence_number=1,
    )
    second = make_turn(
        turn_id="TURN-002",
        sequence_number=2,
    )

    context = ConversationContext(
        session=make_session(),
        recent_turns=(
            second,
            first,
        ),
        scenario=make_scenario(),
    )

    assert context.recent_turns == (
        first,
        second,
    )


def test_context_rejects_turn_from_other_conversation() -> None:
    invalid_turn = replace(
        make_turn(
            turn_id="TURN-001",
            sequence_number=1,
        ),
        conversation_id="CONVERSATION-002",
    )

    with pytest.raises(
        ValueError,
        match="Turn conversation_id",
    ):
        ConversationContext(
            session=make_session(),
            recent_turns=(invalid_turn,),
            scenario=make_scenario(),
        )


def test_context_rejects_scenario_from_other_conversation() -> None:
    invalid_scenario = replace(
        make_scenario(),
        conversation_id="CONVERSATION-002",
    )

    with pytest.raises(
        ValueError,
        match="Scenario conversation_id",
    ):
        ConversationContext(
            session=make_session(),
            scenario=invalid_scenario,
        )


def test_context_rejects_scenario_identity_mismatch() -> None:
    invalid_scenario = replace(
        make_scenario(),
        scenario_id="SCENARIO-002",
    )

    with pytest.raises(
        ValueError,
        match="active_scenario_id",
    ):
        ConversationContext(
            session=make_session(),
            scenario=invalid_scenario,
        )


def test_context_rejects_scenario_version_mismatch() -> None:
    invalid_scenario = replace(
        make_scenario(),
        version=3,
    )

    with pytest.raises(
        ValueError,
        match="state_version",
    ):
        ConversationContext(
            session=make_session(),
            scenario=invalid_scenario,
        )


def test_to_dict_marks_memory_as_non_evidence() -> None:
    context = ConversationContext(
        session=make_session(),
        scenario=make_scenario(),
    )

    payload = context.to_dict()

    assert (
        payload["metadata"]["memory_is_evidence"]
        is False
    )
    assert (
        payload["metadata"]["context_type"]
        == "conversation_memory"
    )


def test_to_dict_serializes_turns() -> None:
    context = ConversationContext(
        session=make_session(),
        recent_turns=(
            make_turn(
                turn_id="TURN-001",
                sequence_number=1,
            ),
        ),
        scenario=make_scenario(),
    )

    payload = context.to_dict()
    turn_payload = payload["recent_turns"][0]

    assert turn_payload["turn_id"] == "TURN-001"
    assert turn_payload["sequence_number"] == 1
    assert turn_payload["role"] == "user"
    assert turn_payload["content"] == "Pesan 1"


def test_to_dict_includes_only_relevant_constraints() -> None:
    context = ConversationContext(
        session=make_session(),
        scenario=make_scenario(),
    )

    constraints = (
        context.to_dict()["scenario"]["constraints"]
    )

    assert [
        item["constraint_id"]
        for item in constraints["active"]
    ] == [
        "CONSTRAINT-ACTIVE"
    ]

    assert [
        item["constraint_id"]
        for item in constraints["violated"]
    ] == [
        "CONSTRAINT-VIOLATED"
    ]


def test_to_dict_includes_only_relevant_objectives() -> None:
    context = ConversationContext(
        session=make_session(),
        scenario=make_scenario(),
    )

    objectives = (
        context.to_dict()["scenario"]["objectives"]
    )

    assert [
        item["objective_id"]
        for item in objectives["active"]
    ] == [
        "OBJECTIVE-ACTIVE"
    ]

    assert [
        item["objective_id"]
        for item in objectives["unmet"]
    ] == [
        "OBJECTIVE-UNMET"
    ]


def test_to_dict_excludes_rejected_assumptions() -> None:
    context = ConversationContext(
        session=make_session(),
        scenario=make_scenario(),
    )

    assumptions = (
        context.to_dict()["scenario"]["assumptions"]
    )

    assert [
        item["assumption_id"]
        for item in assumptions["proposed"]
    ] == [
        "ASSUMPTION-PROPOSED"
    ]

    assert [
        item["assumption_id"]
        for item in assumptions["confirmed"]
    ] == [
        "ASSUMPTION-CONFIRMED"
    ]

    all_ids = {
        item["assumption_id"]
        for group in assumptions.values()
        for item in group
    }

    assert (
        "ASSUMPTION-REJECTED"
        not in all_ids
    )