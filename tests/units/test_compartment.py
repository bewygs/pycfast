from __future__ import annotations

import numpy as np
import pytest

from pycfast.compartment import Compartment

"""
Tests for the Compartment class.
"""


class TestCompartment:
    """Test class for Compartment."""

    def test_init_default(self):
        """Test default initialization."""
        comp = Compartment()
        assert comp.id == "Comp 1"
        assert comp.width == 3.6
        assert comp.depth == 2.4
        assert comp.height == 2.4
        assert comp.origin_x == 0
        assert comp.origin_y == 0
        assert comp.origin_z == 0
        assert comp.ceiling_mat_id is None
        assert comp.wall_mat_id is None
        assert comp.floor_mat_id is None
        assert comp.shaft is None
        assert comp.hall is None
        assert comp.leak_area_ratio is None
        assert comp.cross_sect_areas is None
        assert comp.cross_sect_heights is None
        assert comp.grid == (50, 50, 50)

    def test_init_with_all_parameters(self):
        """Test initialization with all parameters."""
        comp = Compartment(
            id="BEDROOM",
            width=3.5,
            depth=4.0,
            height=2.4,
            ceiling_mat_id="GYPSUM",
            ceiling_thickness=0.016,
            wall_mat_id="GYPSUM",
            wall_thickness=0.016,
            floor_mat_id="CONCRETE",
            floor_thickness=0.10,
            origin_x=0.0,
            origin_y=0.0,
            origin_z=0.0,
            shaft=False,
            hall=True,
            leak_area_ratio=[0.0001, 0.0002],
            cross_sect_areas=[10.0, 15.0],
            cross_sect_heights=[1.0, 2.0],
            grid=(20, 30, 40),
        )
        assert comp.id == "BEDROOM"
        assert comp.width == 3.5
        assert comp.depth == 4.0
        assert comp.height == 2.4
        assert comp.ceiling_mat_id == "GYPSUM"
        assert comp.ceiling_thickness == 0.016
        assert comp.wall_mat_id == "GYPSUM"
        assert comp.wall_thickness == 0.016
        assert comp.floor_mat_id == "CONCRETE"
        assert comp.floor_thickness == 0.10
        assert comp.origin_x == 0.0
        assert comp.origin_y == 0.0
        assert comp.origin_z == 0.0
        assert comp.shaft is False
        assert comp.hall is True
        assert comp.leak_area_ratio == (0.0001, 0.0002)
        assert comp.cross_sect_areas == [10.0, 15.0]
        assert comp.cross_sect_heights == [1.0, 2.0]
        assert comp.grid == (20, 30, 40)

    @pytest.mark.parametrize("param", ["shaft", "hall"])
    def test_init_shaft_or_hall_not_bool(self, param: str):
        """Test that a shaft or hall that is not a bool raises TypeError."""
        with pytest.raises(TypeError, match=f"{param} must be a bool"):
            Compartment(id="ROOM1", **{param: 1})  # type: ignore[arg-type]

    def test_numpy_bool(self):
        """Test that NumPy booleans are accepted for shaft and hall."""
        comp = Compartment(id="ROOM1", shaft=np.True_, hall=np.False_)  # type: ignore[arg-type]
        assert "SHAFT = .TRUE. " in comp.to_input_string()

    def test_cross_sect_heights_not_ascending(self):
        """Test that section heights given from top to bottom are rejected."""
        with pytest.raises(ValueError, match="must be in ascending order"):
            Compartment(id="ROOM1", cross_sect_areas=[4, 16], cross_sect_heights=[3, 0])

    def test_init_shaft_and_hall_both_true(self):
        """Test that initialization fails when both shaft and hall are True."""
        with pytest.raises(ValueError, match="shaft and hall cannot both be True"):
            Compartment(id="ROOM1", shaft=True, hall=True)

    def test_init_mismatched_cross_sect_arrays(self):
        """Test that initialization fails with mismatched cross-section arrays."""
        with pytest.raises(ValueError, match="must have the same length"):
            Compartment(
                id="ROOM1",
                cross_sect_areas=[10.0, 15.0],
                cross_sect_heights=[1.0],
            )

    @pytest.mark.parametrize(
        "leak_area_ratio",
        [
            pytest.param([0.1], id="too-few"),
            pytest.param([0.1, 0.2, 0.3, 0.4], id="too-many"),
        ],
    )
    def test_init_invalid_leak_area_ratio_length(self, leak_area_ratio: list[float]):
        """Test that initialization fails with wrong leak area ratio length."""
        with pytest.raises(ValueError, match="must contain 2 or 3 values"):
            Compartment(id="ROOM1", leak_area_ratio=leak_area_ratio)

    @pytest.mark.parametrize(
        "grid",
        [
            pytest.param((50, 50), id="too-few"),
            pytest.param((50, 50, 50, 50), id="too-many"),
        ],
    )
    def test_init_invalid_grid_length(self, grid: tuple[int, ...]):
        """Test that initialization fails with wrong grid length."""
        with pytest.raises(ValueError, match="grid must be a 3-element sequence"):
            Compartment(id="ROOM1", grid=grid)

    @pytest.mark.parametrize("grid", ["50x50x50", 50, None])
    def test_init_grid_not_tuple(self, grid: object):
        """Test that a non-tuple grid raises TypeError."""
        with pytest.raises(TypeError, match="grid must be a tuple"):
            Compartment(id="ROOM1", grid=grid)  # type: ignore[arg-type]

    @pytest.mark.parametrize(
        "grid",
        [
            pytest.param((0, 50, 50), id="zero"),
            pytest.param((-1, 50, 50), id="negative"),
        ],
    )
    def test_init_invalid_grid_values(self, grid: tuple):
        """Test that initialization fails with non-positive grid values."""
        with pytest.raises(ValueError, match="must be a positive integer"):
            Compartment(id="ROOM1", grid=grid)

    def test_init_non_integer_grid_value(self):
        """Test that a non-integer grid value raises TypeError."""
        with pytest.raises(TypeError, match="grid_x must be an int"):
            Compartment(id="ROOM1", grid=(50.0, 50, 50))  # type: ignore[arg-type]

    def test_numpy_arrays(self):
        """Test that NumPy arrays are written as lists of numbers."""
        comp = Compartment(
            id="ROOM1",
            ceiling_mat_id=["GYPSUM", "CONCRETE"],
            ceiling_thickness=np.array([0.016, 0.1]),  # type: ignore[arg-type]
            cross_sect_areas=np.array([10.0, 15.0]),  # type: ignore[arg-type]
            cross_sect_heights=np.array([0.0, 2.0]),  # type: ignore[arg-type]
            leak_area_ratio=np.array([0.5, 0.25]),  # type: ignore[arg-type]
            grid=np.array([10, 20, 30]),  # type: ignore[arg-type]
        )
        result = comp.to_input_string()
        assert "CEILING_THICKNESS = 0.016, 0.1 " in result
        assert "CROSS_SECT_AREAS = 10.0, 15.0 " in result
        assert "CROSS_SECT_HEIGHTS = 0.0, 2.0 " in result
        assert "LEAK_AREA_RATIO = 0.5, 0.25 " in result
        assert "GRID = 10, 20, 30 " in result

    @pytest.mark.parametrize("value", [[0.5], np.array([0.5, 0.7])])
    def test_array_for_single_value(self, value):
        """Test that a list or array is rejected where a single value is expected."""
        with pytest.raises(TypeError, match="flow_coefficient must be a single value"):
            Compartment(id="ROOM1", flow_coefficient=value)

    @pytest.mark.parametrize("param", ["width", "depth", "height"])
    def test_negative_dimension(self, param: str):
        """Test that initialization fails with negative dimensions."""
        with pytest.raises(ValueError, match="must be positive"):
            Compartment(id="ROOM1", **{param: -1.0})  # type: ignore[arg-type]

    @pytest.mark.parametrize("param", ["origin_x", "origin_y", "origin_z"])
    def test_negative_location(self, param: str):
        """Test that initialization fails with negative origin coordinates."""
        with pytest.raises(ValueError, match=r"must be >= 0"):
            Compartment(id="ROOM1", width=3.0, depth=4.0, height=2.4, **{param: -1.0})  # type: ignore[arg-type]

    def test_to_input_string_basic(self):
        """Test basic input string generation."""
        comp = Compartment(id="ROOM1", width=3.0, depth=4.0, height=2.4)
        result = comp.to_input_string()
        assert result.startswith("&COMP")
        assert result.endswith("/\n")
        assert "ID = 'ROOM1'" in result
        assert "DEPTH = 4.0" in result
        assert "HEIGHT = 2.4" in result
        assert "WIDTH = 3.0" in result
        assert "ORIGIN = 0, 0, 0" in result
        assert "None" not in result

    def test_to_input_string_with_materials(self):
        """Test input string generation with materials."""
        comp = Compartment(
            id="ROOM1",
            width=3.0,
            depth=4.0,
            height=2.4,
            ceiling_mat_id="GYPSUM",
            ceiling_thickness=0.016,
            wall_mat_id="GYPSUM",
            wall_thickness=0.016,
            floor_mat_id="CONCRETE",
            floor_thickness=0.10,
        )
        result = comp.to_input_string()
        assert "CEILING_MATL_ID = 'GYPSUM'" in result
        assert "CEILING_THICKNESS = 0.016" in result
        assert "WALL_MATL_ID = 'GYPSUM'" in result
        assert "WALL_THICKNESS = 0.016" in result
        assert "FLOOR_MATL_ID = 'CONCRETE'" in result
        assert "FLOOR_THICKNESS = 0.1" in result

    @pytest.mark.parametrize(
        ("prop", "kwargs", "expected", "unexpected"),
        [
            pytest.param(
                "shaft",
                {
                    "id": "SHAFT1",
                    "width": 2.0,
                    "depth": 2.0,
                    "height": 10.0,
                    "shaft": True,
                },
                "SHAFT = .TRUE.",
                "HALL",
                id="shaft",
            ),
            pytest.param(
                "hall",
                {
                    "id": "HALL1",
                    "width": 10.0,
                    "depth": 2.0,
                    "height": 2.4,
                    "hall": True,
                },
                "HALL = .TRUE.",
                "SHAFT",
                id="hall",
            ),
        ],
    )
    def test_to_input_string_with_shaft_or_hall(
        self, prop: str, kwargs: dict, expected: str, unexpected: str
    ):
        """Test input string generation with shaft or hall option."""
        comp = Compartment(**kwargs)  # type: ignore[arg-type]
        result = comp.to_input_string()
        assert expected in result
        assert unexpected not in result

    def test_to_input_string_with_cross_sections(self):
        """Test input string generation with variable cross-sections."""
        comp = Compartment(
            id="ROOM1",
            width=3.0,
            depth=4.0,
            height=2.4,
            cross_sect_areas=[10.0, 15.0, 12.0],
            cross_sect_heights=[0.5, 1.0, 2.0],
        )
        result = comp.to_input_string()
        assert "CROSS_SECT_AREAS = 10.0, 15.0, 12.0" in result
        assert "CROSS_SECT_HEIGHTS = 0.5, 1.0, 2.0" in result

    def test_to_input_string_with_leak_area_ratio(self):
        """Test input string generation with leak area ratios."""
        comp = Compartment(
            id="ROOM1",
            width=3.0,
            depth=4.0,
            height=2.4,
            leak_area_ratio=[0.0001, 0.0002],
        )
        result = comp.to_input_string()
        assert "LEAK_AREA_RATIO = 0.0001, 0.0002" in result

    def test_to_input_string_flow_coefficient(self):
        """Test that FLOW_COEFFICIENT is written only when set."""
        comp = Compartment(id="ROOM1", flow_coefficient=0.05)
        assert "FLOW_COEFFICIENT = 0.05" in comp.to_input_string()
        assert "FLOW_COEFFICIENT" not in Compartment(id="ROOM1").to_input_string()

    def test_to_input_string_custom_grid(self):
        """Test input string generation with a custom grid."""
        comp = Compartment(
            id="ROOM1", width=3.0, depth=4.0, height=2.4, grid=(20, 30, 40)
        )
        result = comp.to_input_string()
        assert "GRID = 20, 30, 40" in result

    def test_to_input_string_custom_origin(self):
        """Test input string generation with custom origin."""
        comp = Compartment(
            id="ROOM2",
            width=3.0,
            depth=4.0,
            height=2.4,
            origin_x=5.0,
            origin_y=10.0,
            origin_z=3.0,
        )
        result = comp.to_input_string()
        assert "ORIGIN = 5.0, 10.0, 3.0" in result

    def test_to_input_string_partial_origin(self):
        """Test input string generation with partial origin specification."""
        comp = Compartment(
            id="ROOM2",
            width=3.0,
            depth=4.0,
            height=2.4,
            origin_x=5.0,
            origin_y=None,
            origin_z=3.0,
        )
        result = comp.to_input_string()
        assert "ORIGIN = 5.0, 0, 3.0" in result

    def test_to_input_string_materials_without_thickness(self):
        """Test input string generation with materials but without thickness."""
        comp = Compartment(
            id="ROOM1",
            width=3.0,
            depth=4.0,
            height=2.4,
            ceiling_mat_id="GYPSUM",
            wall_mat_id="GYPSUM",
            floor_mat_id="CONCRETE",
        )
        result = comp.to_input_string()
        assert "CEILING_MATL_ID = 'GYPSUM'" in result
        assert "CEILING_THICKNESS" not in result
        assert "WALL_MATL_ID = 'GYPSUM'" in result
        assert "WALL_THICKNESS" not in result
        assert "FLOOR_MATL_ID = 'CONCRETE'" in result
        assert "FLOOR_THICKNESS" not in result

    def test_init_multi_material_all_surfaces(self):
        """Three-layer materials are accepted for all surfaces."""
        comp = Compartment(
            id="ROOM1",
            ceiling_mat_id=["FiberCem", "Gypsum", "Concrete"],
            ceiling_thickness=[0.013, 0.03, 0.61],
            wall_mat_id=["FiberCem", "Gypsum", "Concrete"],
            wall_thickness=[0.013, 0.03, 0.61],
            floor_mat_id=["FiberCem", "Gypsum", "Concrete"],
            floor_thickness=[0.013, 0.03, 0.61],
        )
        assert comp.ceiling_mat_id == ["FiberCem", "Gypsum", "Concrete"]
        assert comp.ceiling_thickness == [0.013, 0.03, 0.61]
        assert comp.wall_mat_id == ["FiberCem", "Gypsum", "Concrete"]
        assert comp.floor_mat_id == ["FiberCem", "Gypsum", "Concrete"]

    def test_init_multi_material_without_thickness(self):
        """Multi-layer mat_id without thickness uses CFAST material defaults."""
        comp = Compartment(id="ROOM1", wall_mat_id=["FiberCem", "Gypsum", "Concrete"])
        assert comp.wall_mat_id == ["FiberCem", "Gypsum", "Concrete"]
        assert comp.wall_thickness is None

    def test_to_input_string_multi_material(self):
        """Multi-layer materials are serialised as comma-separated lists."""
        comp = Compartment(
            id="ROOM1",
            ceiling_mat_id=["FiberCem", "Gypsum", "Concrete"],
            ceiling_thickness=[0.013, 0.03, 0.61],
            wall_mat_id=["FiberCem", "Gypsum"],
            wall_thickness=[0.013, 0.03],
            floor_mat_id="Concrete",
            floor_thickness=0.61,
        )
        result = comp.to_input_string()
        assert "CEILING_MATL_ID = 'FiberCem', 'Gypsum', 'Concrete'" in result
        assert "CEILING_THICKNESS = 0.013, 0.03, 0.61" in result
        assert "WALL_MATL_ID = 'FiberCem', 'Gypsum'" in result
        assert "WALL_THICKNESS = 0.013, 0.03" in result
        assert "FLOOR_MATL_ID = 'Concrete'" in result
        assert "FLOOR_THICKNESS = 0.61" in result

    def test_to_input_string_multi_material_without_thickness(self):
        """Multi-layer mat_id without thickness omits the THICKNESS key."""
        comp = Compartment(id="ROOM1", wall_mat_id=["FiberCem", "Gypsum", "Concrete"])
        result = comp.to_input_string()
        assert "WALL_MATL_ID = 'FiberCem', 'Gypsum', 'Concrete'" in result
        assert "WALL_THICKNESS" not in result

    @pytest.mark.parametrize("surface", ["ceiling", "wall", "floor"])
    def test_init_too_many_materials_raises(self, surface: str):
        """Four materials exceeds the CFAST limit of 3 and must raise ValueError."""
        with pytest.raises(ValueError, match="at most 3 materials"):
            Compartment(
                id="ROOM1",
                **{
                    f"{surface}_mat_id": ["A", "B", "C", "D"],
                    f"{surface}_thickness": [0.1, 0.1, 0.1, 0.1],
                },
            )

    @pytest.mark.parametrize("surface", ["ceiling", "wall", "floor"])
    def test_init_mismatched_material_thickness_lengths_raises(self, surface: str):
        """Different number of mat_ids and thicknesses must raise ValueError."""
        with pytest.raises(ValueError, match="must have the same length"):
            Compartment(
                id="ROOM1",
                **{
                    f"{surface}_mat_id": ["A", "B"],
                    f"{surface}_thickness": [0.1, 0.2, 0.3],
                },
            )

    def test_to_input_string_none_dimensions(self):
        """Test input string generation with None dimensions."""
        comp = Compartment(id="ROOM1", width=None, depth=None, height=None)
        result = comp.to_input_string()
        assert "WIDTH" not in result
        assert "DEPTH" not in result
        assert "HEIGHT" not in result

    @pytest.mark.parametrize(
        "kwargs",
        [
            pytest.param({"cross_sect_areas": [10.0, 15.0]}, id="areas-only"),
            pytest.param({"cross_sect_heights": [1.0, 2.0]}, id="heights-only"),
        ],
    )
    def test_init_cross_sect_one_sided(self, kwargs):
        """Test that providing only one of cross_sect_areas/heights raises ValueError."""
        with pytest.raises(
            ValueError,
            match="cross_sect_areas and cross_sect_heights must both be provided or both be None",
        ):
            Compartment(id="ROOM1", **kwargs)

    @pytest.mark.parametrize(
        ("param", "value"),
        [
            pytest.param("cross_sect_areas", (10.0, 15.0), id="cross_sect_areas-tuple"),
            pytest.param(
                "cross_sect_heights", (1.0, 2.0), id="cross_sect_heights-tuple"
            ),
        ],
    )
    def test_init_type_error_list_params(self, param: str, value):
        """Test that non-list values for list parameters raise TypeError."""
        kwargs: dict = {"id": "ROOM1"}
        if param == "cross_sect_areas":
            kwargs["cross_sect_heights"] = [1.0, 2.0]
        if param == "cross_sect_heights":
            kwargs["cross_sect_areas"] = [10.0, 15.0]
        with pytest.raises(TypeError, match=f"{param} must be a list"):
            Compartment(**kwargs, **{param: value})

    # Tests for dunder methods
    def test_repr(self) -> None:
        """Test __repr__ method."""
        comp = Compartment(
            id="BEDROOM",
            width=3.5,
            depth=4.0,
            height=2.4,
            ceiling_mat_id="GYPSUM",
            wall_mat_id="CONCRETE",
        )

        repr_str = repr(comp)
        assert "Compartment(" in repr_str
        assert "id='BEDROOM'" in repr_str
        assert "width=3.5" in repr_str
        assert "depth=4.0" in repr_str
        assert "height=2.4" in repr_str

    def test_str(self) -> None:
        """Test __str__ method."""
        comp = Compartment(
            id="LIVING_ROOM",
            width=5.0,
            depth=4.0,
            height=2.8,
            ceiling_mat_id="GYPSUM",
            wall_mat_id="BRICK",
        )

        str_repr = str(comp)
        assert "Compartment 'LIVING_ROOM'" in str_repr
        assert "5.0x4.0x2.8 m" in str_repr
        assert "volume: 56.00 m³" in str_repr
        assert "ceiling: GYPSUM" in str_repr
        assert "wall: BRICK" in str_repr

    def test_str_multi_material(self) -> None:
        """Test __str__ method with multi-layer materials."""
        comp = Compartment(
            id="ROOM1",
            width=3.0,
            depth=4.0,
            height=2.4,
            ceiling_mat_id=["FiberCem", "Gypsum", "Concrete"],
            wall_mat_id=["FiberCem", "Gypsum"],
            floor_mat_id="Concrete",
        )

        str_repr = str(comp)
        assert "ceiling: FiberCem, Gypsum, Concrete" in str_repr
        assert "wall: FiberCem, Gypsum" in str_repr
        assert "floor: Concrete" in str_repr

    def test_str_with_shaft_and_hall(self) -> None:
        """Test __str__ method with shaft property only."""
        comp = Compartment(
            id="CORRIDOR",
            width=2.0,
            depth=10.0,
            height=2.4,
            shaft=True,
            hall=False,  # Only shaft, not both
        )

        str_repr = str(comp)
        assert "Compartment 'CORRIDOR'" in str_repr
        assert "2.0x10.0x2.4 m" in str_repr

    def test_setattr_updates_attributes(self) -> None:
        """Test that attribute assignment updates the instance."""
        comp = Compartment(id="ROOM1")

        comp.id = "NEW_ROOM"
        assert comp.id == "NEW_ROOM"

        comp.width = 5.0
        assert comp.width == 5.0

        comp.depth = 6.0
        assert comp.depth == 6.0

        comp.height = 3.0
        assert comp.height == 3.0

        comp.ceiling_mat_id = "STEEL"
        assert comp.ceiling_mat_id == "STEEL"

        comp.wall_mat_id = "CONCRETE"
        assert comp.wall_mat_id == "CONCRETE"

        comp.floor_mat_id = "WOOD"
        assert comp.floor_mat_id == "WOOD"

        comp.origin_x = 2.5
        assert comp.origin_x == 2.5

        comp.shaft = True
        assert comp.shaft is True

        comp.hall = False
        assert comp.hall is False

    def test_sequence_params_accept_list_and_tuple(self) -> None:
        """Test that leak_area_ratio/grid accept lists and tuples, stored as tuples."""
        from_list = Compartment(
            id="ROOM1", leak_area_ratio=[0.001, 0.002], grid=[20, 30, 40]
        )
        from_tuple = Compartment(
            id="ROOM1", leak_area_ratio=(0.001, 0.002), grid=(20, 30, 40)
        )
        for comp in (from_list, from_tuple):
            assert comp.leak_area_ratio == (0.001, 0.002)
            assert comp.grid == (20, 30, 40)
            assert isinstance(comp.leak_area_ratio, tuple)
            assert isinstance(comp.grid, tuple)

    def test_leak_area_ratio_invalid_type(self) -> None:
        """Test that a non-sequence leak_area_ratio raises TypeError."""
        with pytest.raises(TypeError, match="leak_area_ratio must be a sequence"):
            Compartment(id="ROOM1", leak_area_ratio="0.001,0.002")  # type: ignore[arg-type]

    def test_setattr_cross_sect_requires_both_set(self) -> None:
        """cross_sect_areas/heights cannot be set individually via attribute access.

        Both fields must be provided together at construction time. Setting one while
        the other is None violates the constraint set by _validate().
        """
        comp = Compartment(id="ROOM1")
        with pytest.raises(ValueError, match="must both be provided or both be None"):
            comp.cross_sect_areas = [10.0, 15.0, 20.0]

    def test_setattr_cross_sect_update_when_both_set(self) -> None:
        """Updating cross_sect_areas when both lists are pre-set and lengths match."""
        comp = Compartment(
            id="ROOM1",
            cross_sect_areas=[10.0, 15.0],
            cross_sect_heights=[1.0, 2.0],
        )
        comp.cross_sect_areas = [12.0, 18.0]
        assert comp.cross_sect_areas == [12.0, 18.0]


class TestCompartmentSetattrValidation:
    """Test validation triggered on attribute mutation."""

    def test_setattr_shaft_and_hall_both_true(self):
        """Setting hall=True when shaft=True raises."""
        comp = Compartment(id="ROOM1", shaft=True)
        with pytest.raises(ValueError, match="shaft and hall cannot both be True"):
            comp.hall = True

    @pytest.mark.parametrize(
        "invalid_ratio",
        [
            pytest.param([0.01], id="too-few"),
            pytest.param([0.01, 0.02, 0.03, 0.04], id="too-many"),
        ],
    )
    def test_setattr_invalid_leak_area_ratio_length(self, invalid_ratio):
        """Setting a leak_area_ratio with wrong length raises."""
        comp = Compartment(id="ROOM1")
        with pytest.raises(
            ValueError, match="leak_area_ratio must contain 2 or 3 values"
        ):
            comp.leak_area_ratio = invalid_ratio

    def test_setattr_invalid_grid_length(self):
        """Setting a grid with wrong length raises."""
        comp = Compartment(id="ROOM1")
        with pytest.raises(ValueError, match="grid must be a 3-element sequence"):
            comp.grid = (50, 50)

    def test_setattr_mismatched_cross_sect_lengths(self):
        """Setting mismatched cross section list lengths raises."""
        comp = Compartment(
            id="ROOM1",
            cross_sect_areas=[1.0, 2.0],
            cross_sect_heights=[0.0, 1.0],
        )
        with pytest.raises(
            ValueError,
            match="cross_sect_areas and cross_sect_heights must have the same length",
        ):
            comp.cross_sect_areas = [1.0, 2.0, 3.0]

    def test_setattr_valid_dimension_changes(self):
        """Valid dimension changes are accepted."""
        comp = Compartment(id="ROOM1")
        comp.width = 5.0
        comp.height = 3.0
        assert comp.width == 5.0
        assert comp.height == 3.0

    def test_setattr_multi_material(self):
        """Multi-layer materials can be assigned after construction."""
        comp = Compartment(id="ROOM1")
        comp.wall_mat_id = ["FiberCem", "Gypsum"]
        comp.wall_thickness = [0.013, 0.03]
        assert comp.wall_mat_id == ["FiberCem", "Gypsum"]
        assert comp.wall_thickness == [0.013, 0.03]

    @pytest.mark.parametrize("surface", ["ceiling", "wall", "floor"])
    def test_setattr_too_many_materials_raises(self, surface: str):
        """Assigning 4 materials after construction raises ValueError."""
        comp = Compartment(id="ROOM1")
        with pytest.raises(ValueError, match="at most 3 materials"):
            setattr(comp, f"{surface}_mat_id", ["A", "B", "C", "D"])
