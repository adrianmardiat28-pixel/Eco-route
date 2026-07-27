from __future__ import annotations

import math
from typing import Any


class FleetRequirementCalculator:
    """
    Menghitung kebutuhan armada secara deterministik
    berdasarkan volume prediksi, kapasitas per truk,
    armada siap, dan jumlah ritase per truk.
    """

    def calculate(
        self,
        *,
        predicted_volume_tons: float,
        capacity_per_truck_tons: float,
        ready_trucks: int,
        trips_per_truck: int = 1,
    ) -> dict[str, Any]:
        predicted_volume_tons = self._validate_non_negative_number(
            predicted_volume_tons,
            "predicted_volume_tons",
        )

        capacity_per_truck_tons = self._validate_positive_number(
            capacity_per_truck_tons,
            "capacity_per_truck_tons",
        )

        ready_trucks = self._validate_non_negative_integer(
            ready_trucks,
            "ready_trucks",
        )

        trips_per_truck = self._validate_positive_integer(
            trips_per_truck,
            "trips_per_truck",
        )

        effective_capacity = (
            capacity_per_truck_tons
            * trips_per_truck
        )

        required_trucks = math.ceil(
            predicted_volume_tons
            / effective_capacity
        )

        shortage = max(
            0,
            required_trucks - ready_trucks,
        )

        surplus = max(
            0,
            ready_trucks - required_trucks,
        )

        return {
            "predicted_volume_tons": (
                predicted_volume_tons
            ),
            "capacity_per_truck_tons": (
                capacity_per_truck_tons
            ),
            "trips_per_truck": trips_per_truck,
            "effective_capacity_per_truck_tons": (
                effective_capacity
            ),
            "required_trucks": required_trucks,
            "ready_trucks": ready_trucks,
            "shortage": shortage,
            "surplus": surplus,
            "is_sufficient": shortage == 0,
        }

    def _validate_non_negative_number(
        self,
        value: Any,
        field_name: str,
    ) -> float:
        if isinstance(value, bool):
            raise TypeError(
                f"{field_name} must be a number."
            )

        if not isinstance(
            value,
            (int, float),
        ):
            raise TypeError(
                f"{field_name} must be a number."
            )

        normalized = float(value)

        if normalized < 0:
            raise ValueError(
                f"{field_name} must be greater than "
                "or equal to 0."
            )

        return normalized

    def _validate_positive_number(
        self,
        value: Any,
        field_name: str,
    ) -> float:
        normalized = self._validate_non_negative_number(
            value,
            field_name,
        )

        if normalized <= 0:
            raise ValueError(
                f"{field_name} must be greater than 0."
            )

        return normalized

    def _validate_non_negative_integer(
        self,
        value: Any,
        field_name: str,
    ) -> int:
        if isinstance(value, bool):
            raise TypeError(
                f"{field_name} must be an integer."
            )

        if not isinstance(value, int):
            raise TypeError(
                f"{field_name} must be an integer."
            )

        if value < 0:
            raise ValueError(
                f"{field_name} must be greater than "
                "or equal to 0."
            )

        return value

    def _validate_positive_integer(
        self,
        value: Any,
        field_name: str,
    ) -> int:
        normalized = self._validate_non_negative_integer(
            value,
            field_name,
        )

        if normalized <= 0:
            raise ValueError(
                f"{field_name} must be greater than 0."
            )

        return normalized