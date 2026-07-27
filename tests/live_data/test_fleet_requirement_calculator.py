import pytest

from assistant.live_data.fleet_requirement import (
    FleetRequirementCalculator,
)


def test_calculator_rounds_required_trucks_up():
    calculator = FleetRequirementCalculator()

    result = calculator.calculate(
        predicted_volume_tons=100.0,
        capacity_per_truck_tons=8.0,
        ready_trucks=20,
    )

    assert result["required_trucks"] == 13


def test_calculator_reports_surplus_when_fleet_is_sufficient():
    calculator = FleetRequirementCalculator()

    result = calculator.calculate(
        predicted_volume_tons=80.0,
        capacity_per_truck_tons=8.0,
        ready_trucks=15,
    )

    assert result["required_trucks"] == 10
    assert result["shortage"] == 0
    assert result["surplus"] == 5
    assert result["is_sufficient"] is True


def test_calculator_reports_shortage_when_fleet_is_insufficient():
    calculator = FleetRequirementCalculator()

    result = calculator.calculate(
        predicted_volume_tons=120.0,
        capacity_per_truck_tons=8.0,
        ready_trucks=10,
    )

    assert result["required_trucks"] == 15
    assert result["shortage"] == 5
    assert result["surplus"] == 0
    assert result["is_sufficient"] is False


def test_calculator_handles_zero_volume():
    calculator = FleetRequirementCalculator()

    result = calculator.calculate(
        predicted_volume_tons=0.0,
        capacity_per_truck_tons=8.0,
        ready_trucks=10,
    )

    assert result["required_trucks"] == 0
    assert result["shortage"] == 0
    assert result["surplus"] == 10
    assert result["is_sufficient"] is True


@pytest.mark.parametrize(
    "predicted_volume_tons",
    [-1.0, -100.0],
)
def test_calculator_rejects_negative_volume(
    predicted_volume_tons,
):
    calculator = FleetRequirementCalculator()

    with pytest.raises(
        ValueError,
        match="predicted_volume_tons",
    ):
        calculator.calculate(
            predicted_volume_tons=(
                predicted_volume_tons
            ),
            capacity_per_truck_tons=8.0,
            ready_trucks=10,
        )


@pytest.mark.parametrize(
    "capacity_per_truck_tons",
    [0.0, -1.0],
)
def test_calculator_rejects_invalid_capacity(
    capacity_per_truck_tons,
):
    calculator = FleetRequirementCalculator()

    with pytest.raises(
        ValueError,
        match="capacity_per_truck_tons",
    ):
        calculator.calculate(
            predicted_volume_tons=100.0,
            capacity_per_truck_tons=(
                capacity_per_truck_tons
            ),
            ready_trucks=10,
        )


def test_calculator_rejects_negative_ready_trucks():
    calculator = FleetRequirementCalculator()

    with pytest.raises(
        ValueError,
        match="ready_trucks",
    ):
        calculator.calculate(
            predicted_volume_tons=100.0,
            capacity_per_truck_tons=8.0,
            ready_trucks=-1,
        )


def test_calculator_supports_multiple_trips():
    calculator = FleetRequirementCalculator()

    result = calculator.calculate(
        predicted_volume_tons=120.0,
        capacity_per_truck_tons=8.0,
        ready_trucks=10,
        trips_per_truck=2,
    )

    assert result["required_trucks"] == 8


def test_calculator_rejects_invalid_trip_count():
    calculator = FleetRequirementCalculator()

    with pytest.raises(
        ValueError,
        match="trips_per_truck",
    ):
        calculator.calculate(
            predicted_volume_tons=100.0,
            capacity_per_truck_tons=8.0,
            ready_trucks=10,
            trips_per_truck=0,
        )