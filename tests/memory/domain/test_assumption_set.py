from dataclasses import FrozenInstanceError
from decimal import Decimal

import pytest

from assistant.memory.domain.assumption_set import (
    AssumptionCategory,
    AssumptionItem,
    AssumptionSet,
    AssumptionStatus,
)
from assistant.memory.shared.numeric import ConfidenceScore


def make_assumption(
    assumption_id: str = "ASSUMPTION-001",
) -> AssumptionItem:
    return AssumptionItem(
        assumption_id=assumption_id,
        category=AssumptionCategory.DEMAND,
        statement=(
            "Jumlah pengunjung diperkirakan "
            "sekitar 5.000 orang."
        ),
    )


def test_minimal_assumption_item_is_valid() -> None:
    assumption = make_assumption()

    assert assumption.assumption_id == "ASSUMPTION-001"
    assert assumption.category is AssumptionCategory.DEMAND
    assert assumption.status is AssumptionStatus.PROPOSED
    assert assumption.confidence is None
    assert assumption.rationale is None
    assert assumption.source_turn_id is None
    assert assumption.metadata == {}


def test_complete_assumption_item_is_valid() -> None:
    assumption = AssumptionItem(
        assumption_id="ASSUMPTION-001",
        category=AssumptionCategory.RESOURCE,
        statement="Seluruh truk tersedia pada malam acara.",
        status=AssumptionStatus.CONFIRMED,
        confidence=ConfidenceScore(
            Decimal("0.85")
        ),
        rationale=(
            "Berdasarkan jadwal armada yang tersedia."
        ),
        source_turn_id="TURN-006",
        metadata={
            "source": "user",
        },
    )

    assert assumption.status is AssumptionStatus.CONFIRMED
    assert assumption.confidence == ConfidenceScore(
        Decimal("0.85")
    )
    assert (
        assumption.rationale
        == "Berdasarkan jadwal armada yang tersedia."
    )
    assert assumption.source_turn_id == "TURN-006"


def test_assumption_set_with_single_item_is_valid() -> None:
    assumption = make_assumption()

    assumption_set = AssumptionSet(
        assumptions=(assumption,),
    )

    assert assumption_set.assumptions == (assumption,)
    assert assumption_set.has_proposed_assumptions is True
    assert assumption_set.has_rejected_assumptions is False


def test_empty_assumption_set_is_rejected() -> None:
    with pytest.raises(
        ValueError,
        match="at least one assumption",
    ):
        AssumptionSet()


@pytest.mark.parametrize(
    "assumption_id",
    ["", " ", "\n", "\t"],
)
def test_blank_assumption_id_is_rejected(
    assumption_id: str,
) -> None:
    with pytest.raises(
        ValueError,
        match="assumption_id",
    ):
        AssumptionItem(
            assumption_id=assumption_id,
            category=AssumptionCategory.DEMAND,
            statement="Asumsi sementara.",
        )


@pytest.mark.parametrize(
    "statement",
    ["", " ", "\n", "\t"],
)
def test_blank_statement_is_rejected(
    statement: str,
) -> None:
    with pytest.raises(
        ValueError,
        match="statement",
    ):
        AssumptionItem(
            assumption_id="ASSUMPTION-001",
            category=AssumptionCategory.DEMAND,
            statement=statement,
        )


@pytest.mark.parametrize(
    "rationale",
    ["", " ", "\n", "\t"],
)
def test_blank_optional_rationale_is_rejected(
    rationale: str,
) -> None:
    with pytest.raises(
        ValueError,
        match="rationale",
    ):
        AssumptionItem(
            assumption_id="ASSUMPTION-001",
            category=AssumptionCategory.DEMAND,
            statement="Asumsi sementara.",
            rationale=rationale,
        )


@pytest.mark.parametrize(
    "source_turn_id",
    ["", " ", "\n", "\t"],
)
def test_blank_source_turn_id_is_rejected(
    source_turn_id: str,
) -> None:
    with pytest.raises(
        ValueError,
        match="source_turn_id",
    ):
        AssumptionItem(
            assumption_id="ASSUMPTION-001",
            category=AssumptionCategory.DEMAND,
            statement="Asumsi sementara.",
            source_turn_id=source_turn_id,
        )


def test_text_fields_are_trimmed() -> None:
    assumption = AssumptionItem(
        assumption_id="  ASSUMPTION-001  ",
        category=AssumptionCategory.DEMAND,
        statement="  Jumlah pengunjung sekitar 5.000.  ",
        rationale="  Berdasarkan tiket yang terjual.  ",
        source_turn_id="  TURN-006  ",
    )

    assert assumption.assumption_id == "ASSUMPTION-001"
    assert assumption.statement == (
        "Jumlah pengunjung sekitar 5.000."
    )
    assert assumption.rationale == (
        "Berdasarkan tiket yang terjual."
    )
    assert assumption.source_turn_id == "TURN-006"


def test_invalid_assumption_category_is_rejected() -> None:
    with pytest.raises(
        ValueError,
        match="category",
    ):
        AssumptionItem(
            assumption_id="ASSUMPTION-001",
            category="demand",  # type: ignore[arg-type]
            statement="Asumsi sementara.",
        )


def test_invalid_assumption_status_is_rejected() -> None:
    with pytest.raises(
        ValueError,
        match="status",
    ):
        AssumptionItem(
            assumption_id="ASSUMPTION-001",
            category=AssumptionCategory.DEMAND,
            statement="Asumsi sementara.",
            status="proposed",  # type: ignore[arg-type]
        )


def test_invalid_confidence_type_is_rejected() -> None:
    with pytest.raises(
        ValueError,
        match="confidence",
    ):
        AssumptionItem(
            assumption_id="ASSUMPTION-001",
            category=AssumptionCategory.DEMAND,
            statement="Asumsi sementara.",
            confidence=Decimal("0.8"),  # type: ignore[arg-type]
        )


def test_duplicate_assumption_id_is_rejected() -> None:
    first = make_assumption("ASSUMPTION-001")
    second = AssumptionItem(
        assumption_id="ASSUMPTION-001",
        category=AssumptionCategory.WEATHER,
        statement="Hujan diperkirakan berlangsung singkat.",
    )

    with pytest.raises(
        ValueError,
        match="Duplicate assumption_id",
    ):
        AssumptionSet(
            assumptions=(
                first,
                second,
            ),
        )


def test_assumptions_are_sorted_by_id() -> None:
    second = make_assumption(
        "ASSUMPTION-002"
    )
    first = make_assumption(
        "ASSUMPTION-001"
    )

    assumption_set = AssumptionSet(
        assumptions=(
            second,
            first,
        ),
    )

    assert assumption_set.assumptions == (
        first,
        second,
    )


def test_invalid_assumption_item_is_rejected() -> None:
    with pytest.raises(
        ValueError,
        match="AssumptionItem",
    ):
        AssumptionSet(
            assumptions=(
                "invalid",  # type: ignore[arg-type]
            ),
        )


def test_proposed_assumptions_returns_only_proposed_items() -> None:
    proposed = make_assumption(
        "ASSUMPTION-001"
    )
    confirmed = AssumptionItem(
        assumption_id="ASSUMPTION-002",
        category=AssumptionCategory.RESOURCE,
        statement="Seluruh kendaraan tersedia.",
        status=AssumptionStatus.CONFIRMED,
    )

    assumption_set = AssumptionSet(
        assumptions=(
            confirmed,
            proposed,
        ),
    )

    assert assumption_set.proposed_assumptions == (
        proposed,
    )


def test_confirmed_assumptions_returns_only_confirmed_items() -> None:
    confirmed = AssumptionItem(
        assumption_id="ASSUMPTION-001",
        category=AssumptionCategory.RESOURCE,
        statement="Seluruh kendaraan tersedia.",
        status=AssumptionStatus.CONFIRMED,
    )
    proposed = make_assumption(
        "ASSUMPTION-002"
    )

    assumption_set = AssumptionSet(
        assumptions=(
            proposed,
            confirmed,
        ),
    )

    assert assumption_set.confirmed_assumptions == (
        confirmed,
    )


def test_rejected_assumptions_returns_only_rejected_items() -> None:
    rejected = AssumptionItem(
        assumption_id="ASSUMPTION-001",
        category=AssumptionCategory.WEATHER,
        statement="Tidak akan turun hujan.",
        status=AssumptionStatus.REJECTED,
    )
    proposed = make_assumption(
        "ASSUMPTION-002"
    )

    assumption_set = AssumptionSet(
        assumptions=(
            proposed,
            rejected,
        ),
    )

    assert assumption_set.rejected_assumptions == (
        rejected,
    )
    assert assumption_set.has_rejected_assumptions is True


def test_set_without_proposed_assumptions_reports_false() -> None:
    confirmed = AssumptionItem(
        assumption_id="ASSUMPTION-001",
        category=AssumptionCategory.RESOURCE,
        statement="Seluruh kendaraan tersedia.",
        status=AssumptionStatus.CONFIRMED,
    )

    assumption_set = AssumptionSet(
        assumptions=(confirmed,),
    )

    assert assumption_set.has_proposed_assumptions is False


def test_superseded_assumption_is_not_proposed() -> None:
    superseded = AssumptionItem(
        assumption_id="ASSUMPTION-001",
        category=AssumptionCategory.DEMAND,
        statement="Pengunjung sekitar 3.000 orang.",
        status=AssumptionStatus.SUPERSEDED,
    )

    assumption_set = AssumptionSet(
        assumptions=(superseded,),
    )

    assert assumption_set.proposed_assumptions == ()
    assert assumption_set.has_proposed_assumptions is False


def test_uncertain_assumptions_are_sorted_by_confidence() -> None:
    lowest = AssumptionItem(
        assumption_id="ASSUMPTION-001",
        category=AssumptionCategory.WEATHER,
        statement="Hujan akan berhenti sebelum acara.",
        confidence=ConfidenceScore(
            Decimal("0.3")
        ),
    )
    higher = AssumptionItem(
        assumption_id="ASSUMPTION-002",
        category=AssumptionCategory.DEMAND,
        statement="Pengunjung sekitar 5.000 orang.",
        confidence=ConfidenceScore(
            Decimal("0.7")
        ),
    )
    no_confidence = AssumptionItem(
        assumption_id="ASSUMPTION-003",
        category=AssumptionCategory.RESOURCE,
        statement="Seluruh kendaraan tersedia.",
    )

    assumption_set = AssumptionSet(
        assumptions=(
            higher,
            no_confidence,
            lowest,
        ),
    )

    assert assumption_set.uncertain_assumptions == (
        lowest,
        higher,
        no_confidence,
    )


def test_metadata_is_frozen_defensively_on_item() -> None:
    source_metadata = {
        "labels": [
            "weather",
            "forecast",
        ],
        "details": {
            "source": "user",
        },
    }

    assumption = AssumptionItem(
        assumption_id="ASSUMPTION-001",
        category=AssumptionCategory.WEATHER,
        statement="Hujan akan berhenti sebelum acara.",
        metadata=source_metadata,
    )

    source_metadata["labels"].append("changed")
    source_metadata["details"]["source"] = "system"

    assert assumption.metadata["labels"] == (
        "weather",
        "forecast",
    )
    assert assumption.metadata["details"]["source"] == "user"


def test_metadata_is_frozen_defensively_on_set() -> None:
    source_metadata = {
        "source": "memory-manager",
        "flags": [
            "requires-confirmation",
        ],
    }

    assumption_set = AssumptionSet(
        assumptions=(
            make_assumption(),
        ),
        metadata=source_metadata,
    )

    source_metadata["flags"].append("changed")

    assert assumption_set.metadata["flags"] == (
        "requires-confirmation",
    )


def test_assumption_item_is_immutable() -> None:
    assumption = make_assumption()

    with pytest.raises(FrozenInstanceError):
        assumption.status = (  # type: ignore[misc]
            AssumptionStatus.CONFIRMED
        )


def test_assumption_set_is_immutable() -> None:
    assumption_set = AssumptionSet(
        assumptions=(
            make_assumption(),
        ),
    )

    with pytest.raises(FrozenInstanceError):
        assumption_set.assumptions = ()  # type: ignore[misc]


def test_assumption_item_serialization_round_trip() -> None:
    original = AssumptionItem(
        assumption_id="ASSUMPTION-001",
        category=AssumptionCategory.WEATHER,
        statement="Hujan akan berhenti sebelum acara.",
        status=AssumptionStatus.CONFIRMED,
        confidence=ConfidenceScore(
            Decimal("0.75")
        ),
        rationale="Berdasarkan prakiraan cuaca terbaru.",
        source_turn_id="TURN-006",
        metadata={
            "source": "user",
            "confidence_source": "forecast",
        },
    )

    restored = AssumptionItem.from_dict(
        original.to_dict()
    )

    assert restored == original


def test_assumption_set_serialization_round_trip() -> None:
    original = AssumptionSet(
        assumptions=(
            AssumptionItem(
                assumption_id="ASSUMPTION-001",
                category=AssumptionCategory.DEMAND,
                statement="Pengunjung sekitar 5.000 orang.",
                confidence=ConfidenceScore(
                    Decimal("0.7")
                ),
                source_turn_id="TURN-003",
            ),
            AssumptionItem(
                assumption_id="ASSUMPTION-002",
                category=AssumptionCategory.RESOURCE,
                statement="Seluruh kendaraan tersedia.",
                status=AssumptionStatus.CONFIRMED,
                confidence=ConfidenceScore(
                    Decimal("0.9")
                ),
            ),
            AssumptionItem(
                assumption_id="ASSUMPTION-003",
                category=AssumptionCategory.WEATHER,
                statement="Tidak akan turun hujan.",
                status=AssumptionStatus.REJECTED,
                confidence=ConfidenceScore(
                    Decimal("0.4")
                ),
            ),
        ),
        metadata={
            "source": "memory-manager",
            "version": 1,
        },
    )

    restored = AssumptionSet.from_dict(
        original.to_dict()
    )

    assert restored == original
    assert restored.has_rejected_assumptions is True