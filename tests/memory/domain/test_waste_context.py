from dataclasses import FrozenInstanceError
from decimal import Decimal

import pytest

from assistant.memory.domain.waste_context import (
    ContaminationEstimate,
    GenerationRate,
    WasteCategory,
    WasteCollectionPattern,
    WasteComposition,
    WasteContext,
    WasteHandlingCharacteristic,
    WasteQuantity,
    WasteStream,
)
from assistant.memory.shared.numeric import ConfidenceScore
from assistant.memory.shared.units import (
    DurationUnit,
    MassUnit,
    VolumeUnit,
)


def test_waste_context_with_single_stream_is_valid() -> None:
    stream = WasteStream(
        stream_id="STREAM-001",
        category=WasteCategory.ORGANIC,
    )

    context = WasteContext(
        waste_streams=(stream,),
    )

    assert context.waste_streams == (stream,)
    assert context.total_generation is None
    assert context.generation_rate is None
    assert context.composition is None
    assert context.contamination is None
    assert (
        context.collection_pattern
        is WasteCollectionPattern.UNKNOWN
    )
    assert context.handling_characteristics == frozenset()


def test_waste_context_with_total_generation_only_is_valid() -> None:
    quantity = WasteQuantity(
        expected=Decimal("1250"),
        unit=MassUnit.KILOGRAM,
    )

    context = WasteContext(
        total_generation=quantity,
    )

    assert context.total_generation == quantity


def test_empty_waste_context_is_rejected() -> None:
    with pytest.raises(
        ValueError,
        match="at least one meaningful waste value",
    ):
        WasteContext()


def test_mass_waste_quantity_is_valid() -> None:
    quantity = WasteQuantity(
        minimum=Decimal("100"),
        expected=Decimal("150"),
        maximum=Decimal("200"),
        unit=MassUnit.KILOGRAM,
    )

    assert quantity.minimum == Decimal("100")
    assert quantity.expected == Decimal("150")
    assert quantity.maximum == Decimal("200")
    assert quantity.unit is MassUnit.KILOGRAM


def test_volume_waste_quantity_is_valid() -> None:
    quantity = WasteQuantity(
        expected=Decimal("5"),
        unit=VolumeUnit.CUBIC_METER,
    )

    assert quantity.expected == Decimal("5")
    assert quantity.unit is VolumeUnit.CUBIC_METER


def test_empty_waste_quantity_is_rejected() -> None:
    with pytest.raises(
        ValueError,
        match="at least one",
    ):
        WasteQuantity(
            unit=MassUnit.KILOGRAM,
        )


@pytest.mark.parametrize(
    "value",
    [
        Decimal("-1"),
        Decimal("-0.1"),
    ],
)
def test_negative_waste_quantity_is_rejected(
    value: Decimal,
) -> None:
    with pytest.raises(
        ValueError,
        match="non-negative",
    ):
        WasteQuantity(
            expected=value,
            unit=MassUnit.KILOGRAM,
        )


def test_invalid_waste_quantity_order_is_rejected() -> None:
    with pytest.raises(
        ValueError,
        match="ordered",
    ):
        WasteQuantity(
            minimum=Decimal("200"),
            expected=Decimal("100"),
            unit=MassUnit.KILOGRAM,
        )


@pytest.mark.parametrize(
    "value",
    [
        Decimal("NaN"),
        Decimal("Infinity"),
        Decimal("-Infinity"),
    ],
)
def test_non_finite_waste_quantity_is_rejected(
    value: Decimal,
) -> None:
    with pytest.raises(
        ValueError,
        match="finite",
    ):
        WasteQuantity(
            expected=value,
            unit=MassUnit.KILOGRAM,
        )


def test_invalid_waste_quantity_unit_is_rejected() -> None:
    with pytest.raises(
        ValueError,
        match="unit",
    ):
        WasteQuantity(
            expected=Decimal("100"),
            unit=DurationUnit.HOUR,  # type: ignore[arg-type]
        )


def test_generation_rate_is_valid() -> None:
    rate = GenerationRate(
        quantity=WasteQuantity(
            expected=Decimal("500"),
            unit=MassUnit.KILOGRAM,
        ),
        per=DurationUnit.DAY
        if hasattr(DurationUnit, "DAY")
        else DurationUnit.HOUR,
    )

    assert rate.quantity.expected == Decimal("500")


def test_generation_rate_requires_waste_quantity() -> None:
    with pytest.raises(
        ValueError,
        match="quantity",
    ):
        GenerationRate(
            quantity="500 kg",  # type: ignore[arg-type]
            per=DurationUnit.HOUR,
        )


def test_generation_rate_requires_duration_unit() -> None:
    with pytest.raises(
        ValueError,
        match="per",
    ):
        GenerationRate(
            quantity=WasteQuantity(
                expected=Decimal("500"),
                unit=MassUnit.KILOGRAM,
            ),
            per=MassUnit.KILOGRAM,  # type: ignore[arg-type]
        )


@pytest.mark.parametrize(
    "stream_id",
    [
        "",
        " ",
        "\n",
        "\t",
    ],
)
def test_blank_waste_stream_id_is_rejected(
    stream_id: str,
) -> None:
    with pytest.raises(
        ValueError,
        match="stream_id",
    ):
        WasteStream(
            stream_id=stream_id,
            category=WasteCategory.ORGANIC,
        )


def test_waste_stream_text_is_trimmed() -> None:
    stream = WasteStream(
        stream_id="  STREAM-001  ",
        category=WasteCategory.ORGANIC,
        name="  Sampah makanan  ",
    )

    assert stream.stream_id == "STREAM-001"
    assert stream.name == "Sampah makanan"


def test_blank_optional_waste_stream_name_is_rejected() -> None:
    with pytest.raises(
        ValueError,
        match="name",
    ):
        WasteStream(
            stream_id="STREAM-001",
            category=WasteCategory.ORGANIC,
            name=" ",
        )


def test_invalid_waste_category_is_rejected() -> None:
    with pytest.raises(
        ValueError,
        match="category",
    ):
        WasteStream(
            stream_id="STREAM-001",
            category="organic",  # type: ignore[arg-type]
        )


def test_duplicate_waste_stream_id_is_rejected() -> None:
    first = WasteStream(
        stream_id="STREAM-001",
        category=WasteCategory.ORGANIC,
    )
    second = WasteStream(
        stream_id="STREAM-001",
        category=WasteCategory.PLASTIC,
    )

    with pytest.raises(
        ValueError,
        match="Duplicate waste stream_id",
    ):
        WasteContext(
            waste_streams=(
                first,
                second,
            ),
        )


def test_waste_composition_is_valid() -> None:
    composition = WasteComposition(
        percentages={
            WasteCategory.ORGANIC: Decimal("60"),
            WasteCategory.PLASTIC: Decimal("25"),
            WasteCategory.PAPER: Decimal("15"),
        }
    )

    assert composition.total_percentage == Decimal("100")


def test_partial_waste_composition_is_valid() -> None:
    composition = WasteComposition(
        percentages={
            WasteCategory.ORGANIC: Decimal("55"),
            WasteCategory.PLASTIC: Decimal("20"),
        }
    )

    assert composition.total_percentage == Decimal("75")


def test_empty_waste_composition_is_rejected() -> None:
    with pytest.raises(
        ValueError,
        match="at least one",
    ):
        WasteComposition(
            percentages={}
        )


@pytest.mark.parametrize(
    "value",
    [
        Decimal("-1"),
        Decimal("100.1"),
    ],
)
def test_invalid_composition_percentage_is_rejected(
    value: Decimal,
) -> None:
    with pytest.raises(
        ValueError,
        match="between 0 and 100",
    ):
        WasteComposition(
            percentages={
                WasteCategory.ORGANIC: value,
            }
        )


def test_composition_total_above_one_hundred_is_rejected() -> None:
    with pytest.raises(
        ValueError,
        match="must not exceed 100",
    ):
        WasteComposition(
            percentages={
                WasteCategory.ORGANIC: Decimal("70"),
                WasteCategory.PLASTIC: Decimal("40"),
            }
        )


def test_invalid_composition_category_is_rejected() -> None:
    with pytest.raises(
        ValueError,
        match="WasteCategory",
    ):
        WasteComposition(
            percentages={
                "organic": Decimal("50"),  # type: ignore[dict-item]
            }
        )


def test_contamination_estimate_is_valid() -> None:
    estimate = ContaminationEstimate(
        ratio=ConfidenceScore(
            Decimal("0.25")
        )
    )

    assert estimate.ratio.value == Decimal("0.25")


def test_contamination_requires_confidence_score() -> None:
    with pytest.raises(
        ValueError,
        match="ratio",
    ):
        ContaminationEstimate(
            ratio=Decimal("0.25"),  # type: ignore[arg-type]
        )


def test_invalid_collection_pattern_is_rejected() -> None:
    with pytest.raises(
        ValueError,
        match="collection_pattern",
    ):
        WasteContext(
            total_generation=WasteQuantity(
                expected=Decimal("100"),
                unit=MassUnit.KILOGRAM,
            ),
            collection_pattern="daily",  # type: ignore[arg-type]
        )


def test_invalid_handling_characteristic_is_rejected() -> None:
    with pytest.raises(
        ValueError,
        match="characteristic",
    ):
        WasteContext(
            handling_characteristics={
                "requires_separation",  # type: ignore[arg-type]
            },
        )


def test_duplicate_handling_characteristics_are_normalized() -> None:
    context = WasteContext(
        handling_characteristics=(
            WasteHandlingCharacteristic.REQUIRES_SEPARATION,
            WasteHandlingCharacteristic.REQUIRES_SEPARATION,
        ),
    )

    assert context.handling_characteristics == frozenset(
        {
            WasteHandlingCharacteristic.REQUIRES_SEPARATION,
        }
    )


def test_metadata_is_frozen_defensively() -> None:
    source_metadata = {
        "labels": [
            "festival",
            "waste",
        ],
        "details": {
            "source": "user",
        },
    }

    context = WasteContext(
        total_generation=WasteQuantity(
            expected=Decimal("100"),
            unit=MassUnit.KILOGRAM,
        ),
        metadata=source_metadata,
    )

    source_metadata["labels"].append("changed")
    source_metadata["details"]["source"] = "system"

    assert context.metadata["labels"] == (
        "festival",
        "waste",
    )
    assert context.metadata["details"]["source"] == "user"


def test_waste_quantity_is_immutable() -> None:
    quantity = WasteQuantity(
        expected=Decimal("100"),
        unit=MassUnit.KILOGRAM,
    )

    with pytest.raises(FrozenInstanceError):
        quantity.expected = Decimal("200")  # type: ignore[misc]


def test_generation_rate_is_immutable() -> None:
    rate = GenerationRate(
        quantity=WasteQuantity(
            expected=Decimal("100"),
            unit=MassUnit.KILOGRAM,
        ),
        per=DurationUnit.HOUR,
    )

    with pytest.raises(FrozenInstanceError):
        rate.per = DurationUnit.MINUTE  # type: ignore[misc]


def test_waste_stream_is_immutable() -> None:
    stream = WasteStream(
        stream_id="STREAM-001",
        category=WasteCategory.ORGANIC,
    )

    with pytest.raises(FrozenInstanceError):
        stream.name = "Changed"  # type: ignore[misc]


def test_waste_composition_is_immutable() -> None:
    composition = WasteComposition(
        percentages={
            WasteCategory.ORGANIC: Decimal("100"),
        }
    )

    with pytest.raises(TypeError):
        composition.percentages[
            WasteCategory.ORGANIC
        ] = Decimal("50")  # type: ignore[index]


def test_waste_context_is_immutable() -> None:
    context = WasteContext(
        total_generation=WasteQuantity(
            expected=Decimal("100"),
            unit=MassUnit.KILOGRAM,
        )
    )

    with pytest.raises(FrozenInstanceError):
        context.total_generation = None  # type: ignore[misc]


def test_waste_quantity_serialization_round_trip() -> None:
    original = WasteQuantity(
        minimum=Decimal("100"),
        expected=Decimal("150"),
        maximum=Decimal("200"),
        unit=MassUnit.KILOGRAM,
    )

    restored = WasteQuantity.from_dict(
        original.to_dict()
    )

    assert restored == original


def test_generation_rate_serialization_round_trip() -> None:
    original = GenerationRate(
        quantity=WasteQuantity(
            expected=Decimal("500"),
            unit=MassUnit.KILOGRAM,
        ),
        per=DurationUnit.HOUR,
    )

    restored = GenerationRate.from_dict(
        original.to_dict()
    )

    assert restored == original


def test_waste_stream_serialization_round_trip() -> None:
    original = WasteStream(
        stream_id="STREAM-001",
        category=WasteCategory.ORGANIC,
        name="Sampah makanan",
        quantity=WasteQuantity(
            expected=Decimal("500"),
            unit=MassUnit.KILOGRAM,
        ),
    )

    restored = WasteStream.from_dict(
        original.to_dict()
    )

    assert restored == original


def test_waste_composition_serialization_round_trip() -> None:
    original = WasteComposition(
        percentages={
            WasteCategory.ORGANIC: Decimal("60"),
            WasteCategory.PLASTIC: Decimal("25"),
            WasteCategory.PAPER: Decimal("15"),
        }
    )

    restored = WasteComposition.from_dict(
        original.to_dict()
    )

    assert restored == original


def test_waste_context_serialization_round_trip() -> None:
    original = WasteContext(
        waste_streams=(
            WasteStream(
                stream_id="STREAM-001",
                category=WasteCategory.ORGANIC,
                name="Sampah makanan",
                quantity=WasteQuantity(
                    expected=Decimal("800"),
                    unit=MassUnit.KILOGRAM,
                ),
            ),
            WasteStream(
                stream_id="STREAM-002",
                category=WasteCategory.PLASTIC,
                quantity=WasteQuantity(
                    expected=Decimal("250"),
                    unit=MassUnit.KILOGRAM,
                ),
            ),
        ),
        total_generation=WasteQuantity(
            expected=Decimal("1050"),
            unit=MassUnit.KILOGRAM,
        ),
        generation_rate=GenerationRate(
            quantity=WasteQuantity(
                expected=Decimal("150"),
                unit=MassUnit.KILOGRAM,
            ),
            per=DurationUnit.HOUR,
        ),
        composition=WasteComposition(
            percentages={
                WasteCategory.ORGANIC: Decimal("70"),
                WasteCategory.PLASTIC: Decimal("20"),
                WasteCategory.PAPER: Decimal("10"),
            }
        ),
        contamination=ContaminationEstimate(
            ratio=ConfidenceScore(
                Decimal("0.15")
            )
        ),
        collection_pattern=(
            WasteCollectionPattern.CONTINUOUS
        ),
        handling_characteristics={
            WasteHandlingCharacteristic.REQUIRES_SEPARATION,
            WasteHandlingCharacteristic.ODOR_SENSITIVE,
        },
        metadata={
            "source": "user",
            "version": 1,
        },
    )

    restored = WasteContext.from_dict(
        original.to_dict()
    )

    assert restored == original