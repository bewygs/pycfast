"""Tests for the warehouse alarms dataset loader."""

from __future__ import annotations

from pycfast.datasets import load_warehouse_alarms

RANGES = {
    "fire_x": (1, 29),
    "fire_y": (1, 19),
    "growth_time": (100, 400),
    "radiative_fraction": (0.2, 0.5),
}
ALARMS = ["alarm_1", "alarm_2", "alarm_3", "alarm_4"]


class TestLoadWarehouseAlarms:
    """Test suite for load_warehouse_alarms function."""

    def test_shape_and_columns(self) -> None:
        """The DataFrame has one row per simulation and the documented columns."""
        df = load_warehouse_alarms()

        assert df.shape == (1024, 8)
        assert list(df.columns) == [*RANGES, *ALARMS]

    def test_inputs_in_documented_ranges(self) -> None:
        """The inputs stay inside the ranges given in the docstring."""
        df = load_warehouse_alarms()

        for column, (low, high) in RANGES.items():
            assert df[column].between(low, high).all()

    def test_every_detector_is_activated(self) -> None:
        """There is no missing or zero activation time."""
        df = load_warehouse_alarms()

        assert (df[ALARMS] > 0).all(axis=None)
