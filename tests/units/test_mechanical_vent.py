from __future__ import annotations

import pytest

from pycfast.mechanical_vent import MechanicalVent

"""
Tests for the MechanicalVent class.
"""


@pytest.fixture()
def make_mechanical_vent():
    """Create a MechanicalVent instance with sensible defaults."""

    def _make(**kwargs: object) -> MechanicalVent:
        defaults: dict[str, object] = {
            "id": "FAN1",
            "comps_ids": ["OUTSIDE", "ROOM1"],
            "area": [0.1, 0.1],
            "heights": [3.0, 2.8],
            "orientations": ["HORIZONTAL", "HORIZONTAL"],
            "flow": 0.5,
            "cutoffs": [100, 150],
            "offsets": [0.0, 1.0],
            "filter_time": 0.0,
            "filter_efficiency": 0.0,
        }
        defaults.update(kwargs)
        return MechanicalVent(**defaults)  # type: ignore[arg-type]

    return _make


class TestMechanicalVent:
    """Test class for MechanicalVent."""

    def test_init_basic(self):
        """Test basic initialization with minimal parameters."""
        vent = MechanicalVent(
            id="VENT_1",
            comps_ids=["ROOM1", "ROOM2"],
            area=[0.5, 0.5],
            heights=[2.0, 2.0],
            orientations=["VERTICAL", "VERTICAL"],
            offsets=[0.0, 0.0],
        )
        assert vent.id == "VENT_1"
        assert vent.comps_ids == ("ROOM1", "ROOM2")
        assert vent.area == (0.5, 0.5)
        assert vent.heights == (2.0, 2.0)
        assert vent.orientations == ("VERTICAL", "VERTICAL")
        assert vent.flow == 0
        assert vent.cutoffs == (200, 300)
        assert vent.offsets == (0.0, 0.0)
        assert vent.filter_time == 0
        assert vent.filter_efficiency == 0

    def test_init_with_all_parameters(self):
        """Test initialization with all parameters."""
        vent = MechanicalVent(
            id="SUPPLY_1",
            comps_ids=["OUTSIDE", "ROOM1"],
            area=[0.1, 0.1],
            heights=[3.0, 2.8],
            orientations=["HORIZONTAL", "HORIZONTAL"],
            flow=0.5,
            cutoffs=[100, 150],
            offsets=[0.0, 1.0],
            filter_time=0.0,
            filter_efficiency=0.0,
            open_close_criterion="TEMPERATURE",
            time=[0.0, 100.0, 200.0],
            fraction=[1.0, 0.5, 0.0],
            set_point=150.0,
            device_id="TEMP_SENSOR",
            pre_fraction=0.8,
            post_fraction=0.2,
        )
        assert vent.id == "SUPPLY_1"
        assert vent.comps_ids == ("OUTSIDE", "ROOM1")
        assert vent.area == (0.1, 0.1)
        assert vent.heights == (3.0, 2.8)
        assert vent.orientations == ("HORIZONTAL", "HORIZONTAL")
        assert vent.flow == 0.5
        assert vent.cutoffs == (100, 150)
        assert vent.offsets == (0.0, 1.0)
        assert vent.filter_time == 0.0
        assert vent.filter_efficiency == 0.0
        assert vent.open_close_criterion == "TEMPERATURE"
        assert vent.time == [0.0, 100.0, 200.0]
        assert vent.fraction == [1.0, 0.5, 0.0]
        assert vent.set_point == 150.0
        assert vent.device_id == "TEMP_SENSOR"
        assert vent.pre_fraction == 0.8
        assert vent.post_fraction == 0.2

    @pytest.mark.parametrize(
        "comps_ids",
        [
            pytest.param(["ROOM1"], id="too-few"),
            pytest.param(["ROOM1", "ROOM2", "ROOM3"], id="too-many"),
        ],
    )
    def test_init_invalid_comps_ids_length(self, comps_ids: list[str]):
        """Test that initialization fails with wrong number of compartments."""
        with pytest.raises(ValueError, match="exactly 2 compartment IDs"):
            MechanicalVent(id="FAN1", comps_ids=comps_ids)

    @pytest.mark.parametrize(
        ("field", "bad_value", "match"),
        [
            pytest.param("area", [0.1], "area must have exactly 2 elements", id="area"),
            pytest.param(
                "heights", [3.0], "heights must have exactly 2 elements", id="heights"
            ),
            pytest.param(
                "orientations",
                ["HORIZONTAL"],
                "orientations must have exactly 2 elements",
                id="orientations",
            ),
            pytest.param(
                "cutoffs",
                [100.0],
                "cutoffs must have exactly 2 elements",
                id="cutoffs",
            ),
            pytest.param(
                "offsets",
                [0.0],
                "offsets must have exactly 2 elements",
                id="offsets",
            ),
        ],
    )
    def test_init_invalid_list_length(self, field: str, bad_value: list, match: str):
        """Test that initialization fails with wrong list length."""
        with pytest.raises(ValueError, match=match):
            MechanicalVent(
                id="FAN1",
                comps_ids=["OUTSIDE", "ROOM1"],
                **{field: bad_value},
            )

    def test_sequence_params_accept_list_and_tuple(self):
        """Test that all pair parameters accept lists and tuples, stored as tuples."""
        from_list = MechanicalVent(
            id="FAN1",
            comps_ids=["OUTSIDE", "ROOM1"],
            area=[0.1, 0.2],
            heights=[3.0, 2.8],
            orientations=["HORIZONTAL", "VERTICAL"],
            cutoffs=[100, 150],
            offsets=[0.5, 1.0],
        )
        from_tuple = MechanicalVent(
            id="FAN1",
            comps_ids=("OUTSIDE", "ROOM1"),
            area=(0.1, 0.2),
            heights=(3.0, 2.8),
            orientations=("HORIZONTAL", "VERTICAL"),
            cutoffs=(100, 150),
            offsets=(0.5, 1.0),
        )
        for vent in (from_list, from_tuple):
            assert vent.comps_ids == ("OUTSIDE", "ROOM1")
            assert vent.area == (0.1, 0.2)
            assert vent.heights == (3.0, 2.8)
            assert vent.orientations == ("HORIZONTAL", "VERTICAL")
            assert vent.cutoffs == (100, 150)
            assert vent.offsets == (0.5, 1.0)
            assert isinstance(vent.comps_ids, tuple)
            assert isinstance(vent.area, tuple)
            assert isinstance(vent.heights, tuple)
            assert isinstance(vent.orientations, tuple)
            assert isinstance(vent.cutoffs, tuple)
            assert isinstance(vent.offsets, tuple)

    @pytest.mark.parametrize(
        "cutoffs",
        [
            pytest.param([-10.0, 100.0], id="negative-first"),
            pytest.param([100.0, -10.0], id="negative-second"),
        ],
    )
    def test_init_negative_cutoffs(self, cutoffs: list[float]):
        """Test that initialization fails with negative cutoff values."""
        with pytest.raises(ValueError, match="cutoffs must be non-negative"):
            MechanicalVent(
                id="FAN1",
                comps_ids=["OUTSIDE", "ROOM1"],
                cutoffs=cutoffs,
            )

    @pytest.mark.parametrize(
        "cutoffs",
        [
            pytest.param([150.0, 100.0], id="wrong-order"),
            pytest.param([200.0, 200.0], id="equal"),
        ],
    )
    def test_init_invalid_cutoffs_order(self, cutoffs: list[float]):
        """Test that initialization fails unless the second cutoff is greater."""
        with pytest.raises(ValueError, match="Zero flow pressure must be greater"):
            MechanicalVent(
                id="FAN1",
                comps_ids=["OUTSIDE", "ROOM1"],
                cutoffs=cutoffs,
            )

    @pytest.mark.parametrize(
        "area",
        [
            pytest.param([-0.1, 0.1], id="negative-first"),
            pytest.param([0.1, -0.1], id="negative-second"),
        ],
    )
    def test_init_negative_area(self, make_mechanical_vent, area: list[float]):
        """Test that initialization fails with negative area values."""
        with pytest.raises(ValueError, match="must be non-negative"):
            make_mechanical_vent(area=area)

    def test_init_invalid_filter_efficiency(self, make_mechanical_vent):
        """Test that initialization fails with filter_efficiency outside [0, 100]."""
        with pytest.raises(ValueError, match=r"must be in \[0, 100\]"):
            make_mechanical_vent(filter_efficiency=150.0)

    def test_init_invalid_fraction_values(self, make_mechanical_vent):
        """Test that initialization fails with fraction values outside [0, 1]."""
        with pytest.raises(ValueError, match=r"must be in \[0, 1\]"):
            make_mechanical_vent(time=[0, 60], fraction=[-0.5, 1.0])

    def test_init_invalid_criterion(self, make_mechanical_vent):
        """Test that an unknown criterion is rejected."""
        with pytest.raises(ValueError, match="must be one of"):
            make_mechanical_vent(open_close_criterion="INVALID")

    def test_init_missing_set_point(self, make_mechanical_vent):
        """Test that a condition-based criterion without set_point is rejected."""
        with pytest.raises(ValueError, match="set_point must be provided"):
            make_mechanical_vent(open_close_criterion="TEMPERATURE", device_id="T1")

    def test_init_invalid_orientations(self, make_mechanical_vent):
        """Test that lowercase is rejected: CFAST runs "vertical" as HORIZONTAL."""
        with pytest.raises(ValueError, match="must be 'VERTICAL' or 'HORIZONTAL'"):
            make_mechanical_vent(orientations=["VERTICAL", "vertical"])

    def test_init_negative_flow(self, make_mechanical_vent):
        """Test that a negative flow is rejected."""
        with pytest.raises(ValueError, match=r"flow=-0\.3 must be non-negative"):
            make_mechanical_vent(flow=-0.3)

    def test_init_negative_time(self, make_mechanical_vent):
        """Test that negative time values are rejected."""
        with pytest.raises(ValueError, match="time values must be non-negative"):
            make_mechanical_vent(time=[-10, 60], fraction=[0, 1])

    def test_init_unsorted_time(self, make_mechanical_vent):
        """Test that unsorted time values are rejected."""
        with pytest.raises(ValueError, match="monotonically increasing"):
            make_mechanical_vent(time=[60, 30, 0], fraction=[1, 0, 0])

    @pytest.mark.parametrize("param", ["time", "fraction"])
    def test_init_time_fraction_wrong_type(self, make_mechanical_vent, param):
        """Test that time and fraction must be lists."""
        kwargs = {"time": [0, 60], "fraction": [0, 1], param: (0, 1)}
        with pytest.raises(TypeError, match=f"{param} must be a list, got tuple"):
            make_mechanical_vent(**kwargs)

    @pytest.mark.parametrize("param", ["time", "fraction"])
    def test_init_time_or_fraction_alone(self, make_mechanical_vent, param):
        """Test that time without fraction, or the reverse, is rejected."""
        with pytest.raises(ValueError, match="must be given together"):
            make_mechanical_vent(**{param: [0, 1]})

    @pytest.mark.parametrize(
        ("param", "value"),
        [
            ("set_point", 100),
            ("device_id", "T1"),
            ("pre_fraction", 0),
            ("post_fraction", 0),
        ],
    )
    def test_init_missing_criterion(self, make_mechanical_vent, param, value):
        """Test that parameters ignored without a criterion are rejected."""
        with pytest.raises(ValueError, match="require open_close_criterion"):
            make_mechanical_vent(**{param: value})

    def test_init_negative_filter_time_warning(self, make_mechanical_vent):
        """Test that a warning is raised for negative filter_time."""
        with pytest.warns(UserWarning, match="filter_time.*is negative"):
            make_mechanical_vent(filter_time=-1.0)

    def test_to_input_string_basic(self):
        """Test basic input string generation."""
        vent = MechanicalVent(
            id="FAN1",
            comps_ids=["OUTSIDE", "ROOM1"],
            area=[0.1, 0.1],
            heights=[3.0, 2.8],
            orientations=["HORIZONTAL", "HORIZONTAL"],
            flow=0.5,
            cutoffs=[100, 150],
            offsets=[0.0, 1.0],
            filter_time=0.0,
            filter_efficiency=0.0,
        )
        result = vent.to_input_string()

        # Check basic components
        assert "&VENT TYPE = 'MECHANICAL'" in result
        assert "ID = 'FAN1'" in result
        assert "COMP_IDS = 'OUTSIDE', 'ROOM1'" in result
        assert "AREAS = 0.1, 0.1" in result
        assert "HEIGHTS = 3.0, 2.8" in result
        assert "ORIENTATIONS = 'HORIZONTAL', 'HORIZONTAL'" in result
        assert "FLOW = 0.5" in result
        assert "CUTOFFS = 100, 150" in result
        assert "OFFSETS = 0.0, 1.0" in result
        assert "FILTER_TIME = 0.0" in result
        assert "FILTER_EFFICIENCY = 0.0" in result
        assert result.endswith("/\n")

    def test_to_input_string_with_criterion(self, make_mechanical_vent):
        """Test input string generation with open/close criterion."""
        vent = make_mechanical_vent(
            open_close_criterion="TEMPERATURE",
            set_point=150.0,
            device_id="TEMP_SENSOR",
            pre_fraction=0.8,
            post_fraction=0.2,
        )
        result = vent.to_input_string()

        assert "CRITERION = 'TEMPERATURE'" in result
        assert "SETPOINT = 150.0" in result
        assert "DEVC_ID = 'TEMP_SENSOR'" in result
        assert "PRE_FRACTION = 0.8" in result
        assert "POST_FRACTION = 0.2" in result

    def test_to_input_string_with_time_fraction(self, make_mechanical_vent):
        """Test input string generation with time and fraction data."""
        vent = make_mechanical_vent(
            open_close_criterion="TIME",
            time=[0.0, 100.0, 200.0],
            fraction=[1.0, 0.5, 0.0],
        )
        result = vent.to_input_string()

        assert "T = 0.0, 100.0, 200.0" in result
        assert "F = 1.0, 0.5, 0.0" in result

    def test_to_input_string_with_filtration(self):
        """Test input string generation with filtration parameters."""
        vent = MechanicalVent(
            id="FILTERED_SUPPLY",
            comps_ids=["OUTSIDE", "ROOM1"],
            area=[0.2, 0.2],
            heights=[3.0, 2.8],
            orientations=["HORIZONTAL", "HORIZONTAL"],
            flow=1.0,
            cutoffs=[100, 150],
            offsets=[0.0, 1.0],
            filter_time=300.0,  # 5 minute time constant
            filter_efficiency=95.0,  # 95% efficient
        )
        result = vent.to_input_string()

        assert "FILTER_TIME = 300.0" in result
        assert "FILTER_EFFICIENCY = 95.0" in result

    def test_to_input_string_criterion_without_optional_params(
        self, make_mechanical_vent
    ):
        """Test that PRE_FRACTION and POST_FRACTION default to 1."""
        vent = make_mechanical_vent(
            open_close_criterion="FLUX",
            set_point=2.5,
            device_id="FLUX_SENSOR",
        )
        result = vent.to_input_string()

        assert "CRITERION = 'FLUX'" in result
        assert "SETPOINT = 2.5" in result
        assert "DEVC_ID = 'FLUX_SENSOR'" in result
        assert "PRE_FRACTION = 1" in result
        assert "POST_FRACTION = 1" in result

    def test_to_input_string_multiple_orientations(self):
        """Test input string generation with different orientations."""
        vent = MechanicalVent(
            id="MIXED_VENT",
            comps_ids=["ROOM1", "ROOM2"],
            area=[0.1, 0.2],
            heights=[2.5, 3.0],
            orientations=["HORIZONTAL", "VERTICAL"],
            flow=0.4,
            cutoffs=[150, 200],
            offsets=[0.5, 1.5],
            filter_time=0.0,
            filter_efficiency=0.0,
        )
        result = vent.to_input_string()

        assert "ORIENTATIONS = 'HORIZONTAL', 'VERTICAL'" in result
        assert "AREAS = 0.1, 0.2" in result
        assert "HEIGHTS = 2.5, 3.0" in result

    def test_to_input_string_none_filter_params(self):
        """Test input string generation with None filter parameters."""
        vent = MechanicalVent(
            id="FAN1",
            comps_ids=["OUTSIDE", "ROOM1"],
            area=[0.1, 0.1],
            heights=[3.0, 2.8],
            orientations=["HORIZONTAL", "HORIZONTAL"],
            flow=0.5,
            cutoffs=[100, 150],
            offsets=[0.0, 1.0],
            filter_time=0,
            filter_efficiency=0,
        )
        result = vent.to_input_string()

        assert "FILTER_TIME = 0" in result
        assert "FILTER_EFFICIENCY = 0" in result

    def test_default_values_initialization(self):
        """Test that default values are properly set during initialization."""
        vent = MechanicalVent(
            id="FAN1",
            comps_ids=["OUTSIDE", "ROOM1"],
            offsets=[0.0, 1.0],  # Required parameter
        )

        # Check defaults are applied
        assert vent.area == (0, 0)
        assert vent.heights == (0, 0)
        assert vent.orientations == ("VERTICAL", "VERTICAL")
        assert vent.cutoffs == (200, 300)
        assert vent.flow == 0

    def test_repr(self) -> None:
        """Test __repr__ method."""
        vent = MechanicalVent(
            id="SUPPLY_FAN",
            comps_ids=["OUTSIDE", "LOBBY"],
            area=[0.2, 0.2],
            heights=[3.5, 2.5],
            orientations=["HORIZONTAL", "HORIZONTAL"],
            flow=1.2,
            cutoffs=[120, 180],
            offsets=[0.5, 1.0],
        )

        repr_str = repr(vent)
        assert "MechanicalVent(" in repr_str
        assert "id='SUPPLY_FAN'" in repr_str
        assert "comps_ids=('OUTSIDE', 'LOBBY')" in repr_str
        assert "flow=1.2" in repr_str
        assert "area=(0.2, 0.2)" in repr_str
        assert "heights=(3.5, 2.5)" in repr_str

    def test_str(self) -> None:
        """Test __str__ method."""
        vent = MechanicalVent(
            id="EXHAUST_01",
            comps_ids=["KITCHEN", "OUTSIDE"],
            area=[0.15, 0.15],
            heights=[2.8, 3.0],
            orientations=["VERTICAL", "VERTICAL"],
            flow=0.8,
            cutoffs=[150, 200],
            offsets=[1.5, 0.0],
        )

        str_repr = str(vent)
        assert "Mechanical Vent 'EXHAUST_01'" in str_repr
        assert "KITCHEN -> OUTSIDE" in str_repr
        assert "flow: 0.8 m³/s" in str_repr

    def test_str_with_supply_flow(self) -> None:
        """Test __str__ method with positive supply flow."""
        vent = MechanicalVent(
            id="SUPPLY_02",
            comps_ids=["OUTSIDE", "BEDROOM"],
            area=[0.1, 0.1],
            heights=[3.0, 2.5],
            flow=0.6,
            offsets=[0.0, 2.0],
        )

        str_repr = str(vent)
        assert "Mechanical Vent 'SUPPLY_02'" in str_repr
        assert "OUTSIDE -> BEDROOM" in str_repr
        assert "flow: 0.6 m³/s" in str_repr

    def test_setattr_updates_attributes(self) -> None:
        """Test that attribute assignment updates the instance."""
        vent = MechanicalVent(
            id="MODIFIABLE_VENT",
            comps_ids=["HALL", "OFFICE"],
            area=[0.12, 0.12],
            heights=[2.5, 2.5],
            flow=0.3,
            offsets=[0.0, 1.0],
        )

        vent.id = "NEW_VENT_ID"
        vent.comps_ids = ["OUTSIDE", "MEETING_ROOM"]
        vent.flow = 0.75
        vent.area = [0.2, 0.2]
        vent.heights = [3.0, 3.0]
        vent.orientations = ["VERTICAL", "VERTICAL"]
        vent.cutoffs = [80, 120]
        vent.offsets = [1.5, 2.0]

        assert vent.id == "NEW_VENT_ID"
        assert vent.comps_ids == ("OUTSIDE", "MEETING_ROOM")
        assert vent.flow == 0.75
        assert vent.area == (0.2, 0.2)
        assert vent.heights == (3.0, 3.0)
        assert vent.orientations == ("VERTICAL", "VERTICAL")
        assert vent.cutoffs == (80, 120)
        assert vent.offsets == (1.5, 2.0)


class TestMechanicalVentSetattrValidation:
    """Test validation triggered on attribute mutation."""

    @pytest.mark.parametrize(
        ("key", "value", "match"),
        [
            pytest.param(
                "comps_ids",
                ["ONLY_ONE"],
                "comps_ids must contain exactly 2",
                id="comps_ids",
            ),
            pytest.param(
                "area",
                [0.1],
                "area must have exactly 2 elements",
                id="area",
            ),
            pytest.param(
                "heights",
                [1.0, 2.0, 3.0],
                "heights must have exactly 2 elements",
                id="heights",
            ),
            pytest.param(
                "orientations",
                ["VERTICAL"],
                "orientations must have exactly 2 elements",
                id="orientations",
            ),
            pytest.param(
                "cutoffs",
                [100],
                "cutoffs must have exactly 2 elements",
                id="cutoffs",
            ),
            pytest.param(
                "offsets",
                [0.0, 0.0, 0.0],
                "offsets must have exactly 2 elements",
                id="offsets",
            ),
        ],
    )
    def test_setattr_invalid_list_length(self, make_mechanical_vent, key, value, match):
        """Setting a list with wrong length raises."""
        vent = make_mechanical_vent()
        with pytest.raises(ValueError, match=match):
            setattr(vent, key, value)

    @pytest.mark.parametrize(
        "invalid_cutoffs",
        [
            pytest.param([-1, 300], id="negative-first"),
            pytest.param([200, -1], id="negative-second"),
        ],
    )
    def test_setattr_negative_cutoffs(self, make_mechanical_vent, invalid_cutoffs):
        """Setting negative cutoffs raises."""
        vent = make_mechanical_vent()
        with pytest.raises(ValueError, match="cutoffs must be non-negative"):
            vent.cutoffs = invalid_cutoffs

    def test_setattr_cutoffs_wrong_order(self, make_mechanical_vent):
        """Setting cutoffs where second < first raises."""
        vent = make_mechanical_vent()
        with pytest.raises(ValueError, match="Zero flow pressure must be greater"):
            vent.cutoffs = [300, 100]

    @pytest.mark.parametrize("criterion", ["TIME", None])
    @pytest.mark.parametrize(
        ("key", "value"),
        [
            pytest.param("time", [0.0, 100.0, 200.0], id="time-longer-than-fraction"),
            pytest.param("fraction", [1.0], id="fraction-shorter-than-time"),
        ],
    )
    def test_setattr_mismatched_time_fraction(
        self, make_mechanical_vent, criterion, key, value
    ):
        """Setting mismatched time/fraction list lengths raises."""
        vent = make_mechanical_vent(
            open_close_criterion=criterion,
            time=[0.0, 100.0],
            fraction=[1.0, 0.5],
        )
        with pytest.raises(
            ValueError, match="time and fraction lists must have the same length"
        ):
            setattr(vent, key, value)

    def test_setattr_valid_flow_change(self, make_mechanical_vent):
        """Valid property changes are accepted."""
        vent = make_mechanical_vent()
        vent.flow = 2.5
        assert vent.flow == 2.5
