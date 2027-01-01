from __future__ import annotations

import os
import tempfile
from pathlib import Path
from unittest.mock import Mock, mock_open, patch

import pytest

from pycfast.parsers import CFASTParser, parse_cfast_file

"""
Tests for the CFAST parser module.
"""


class TestCFASTParser:
    """Test class for CFASTParser."""

    def test_init(self):
        """Test parser initialization."""
        parser = CFASTParser()
        assert parser.simulation_environment.title == ""
        assert parser.material_properties == []
        assert parser.compartments == []
        assert parser.wall_vents == []
        assert parser.ceiling_floor_vents == []
        assert parser.mechanical_vents == []
        assert parser.fires == []
        assert parser.devices == []
        assert parser.surface_connections == []
        assert parser.visualizations == []
        assert parser._pending_fires == []
        assert parser._fire_chem == {}
        assert parser._fire_data_rows == {}
        assert parser._fire_labels == {}

    def test_reset(self):
        """Test parser reset functionality."""
        parser = CFASTParser()
        # Modify some parser state
        parser.simulation_environment.title = "Test"
        parser.material_properties.append(Mock())
        parser._pending_fires.append({"fire_id": "test"})
        parser._fire_chem["test"] = {"carbon": 1}
        parser._fire_labels["test"] = ["TIME", "HRR"]

        # Reset should clear everything
        parser.reset()
        assert parser.simulation_environment.title == ""
        assert parser.material_properties == []
        assert parser.compartments == []
        assert parser.wall_vents == []
        assert parser.ceiling_floor_vents == []
        assert parser.mechanical_vents == []
        assert parser.fires == []
        assert parser.devices == []
        assert parser.surface_connections == []
        assert parser.visualizations == []
        assert parser._pending_fires == []
        assert parser._fire_chem == {}
        assert parser._fire_data_rows == {}
        assert parser._fire_labels == {}

    def test_parse_file_not_found(self):
        """Test parsing a non-existent file."""
        parser = CFASTParser()
        with pytest.raises(FileNotFoundError, match="Input file not found"):
            parser.parse_file("nonexistent_file.in")

    def test_parse_file_minimal(self):
        """Test parsing a minimal CFAST file."""
        minimal_content = """&HEAD VERSION = 7600, TITLE = 'Test Simulation' /
                             &TIME SIMULATION = 900 /
                             &COMP ID = 'Room1', DEPTH = 5, HEIGHT = 3, WIDTH = 4, ORIGIN = 0, 0, 0 /
                             &TAIL /"""

        with tempfile.NamedTemporaryFile(mode="w", suffix=".in", delete=False) as f:
            f.write(minimal_content)
            temp_file = f.name

        try:
            parser = CFASTParser()
            model = parser.parse_file(temp_file)

            assert model.simulation_environment.title == "Test Simulation"
            assert model.simulation_environment.time_simulation == 900
            assert len(model.compartments) == 1
            assert model.compartments[0].id == "Room1"
            assert model.compartments[0].width == 4.0
            assert model.compartments[0].depth == 5.0
            assert model.compartments[0].height == 3.0
            assert model.file_name == Path(temp_file).stem + "_parsed" + ".in"
        finally:
            os.unlink(temp_file)

    def test_parse_file_with_float_times(self, tmp_path: Path):
        """Test that decimal times are read and written back unchanged."""
        input_file = tmp_path / "float_times.in"
        input_file.write_text(
            "&HEAD VERSION = 7700, TITLE = 'Float times' /\n"
            "&TIME SIMULATION = 60., PRINT = 0.5, SMOKEVIEW = 15., SPREADSHEET = 7.5 /\n"
            "&COMP ID = 'Room1', DEPTH = 5, HEIGHT = 3, WIDTH = 4, ORIGIN = 0, 0, 0 /\n"
            "&TAIL /\n"
        )

        model = parse_cfast_file(input_file)

        assert (
            "&TIME SIMULATION = 60.0 PRINT = 0.5 SMOKEVIEW = 15.0 SPREADSHEET = 7.5 /"
            in model.simulation_environment.to_input_string()
        )

    def test_parse_file_with_materials(self):
        """Test parsing a file with material properties."""
        content_with_materials = """&HEAD VERSION = 7600, TITLE = 'Material Test' /
                                    &TIME SIMULATION = 900 /
                                    &MATL ID = 'GYPSUM', MATERIAL = 'Gypsum Board', CONDUCTIVITY = 0.17, DENSITY = 930, SPECIFIC_HEAT = 1.09, THICKNESS = 0.016, EMISSIVITY = 0.9 /
                                    &COMP ID = 'Room1', DEPTH = 5, HEIGHT = 3, WIDTH = 4, ORIGIN = 0, 0, 0 /
                                    &TAIL /"""

        with tempfile.NamedTemporaryFile(mode="w", suffix=".in", delete=False) as f:
            f.write(content_with_materials)
            temp_file = f.name

        try:
            parser = CFASTParser()
            model = parser.parse_file(temp_file)

            assert len(model.material_properties) == 1
            mat = model.material_properties[0]
            assert mat.id == "GYPSUM"
            assert mat.material == "Gypsum Board"
            assert mat.conductivity == 0.17
            assert mat.density == 930
            assert mat.specific_heat == 1.09
            assert mat.thickness == 0.016
            assert mat.emissivity == 0.9
        finally:
            os.unlink(temp_file)

    def test_parse_file_with_fire(self):
        """Test parsing a file with fire data."""
        content_with_fire = """&HEAD VERSION = 7600, TITLE = 'Fire Test' /
                               &TIME SIMULATION = 900 /
                               &COMP ID = 'Room1', DEPTH = 5, HEIGHT = 3, WIDTH = 4, ORIGIN = 0, 0, 0 /
                               &FIRE ID = 'Fire1', COMP_ID = 'Room1', FIRE_ID = 'TestFire', LOCATION = 2.5, 2.5 /
                               &CHEM ID = 'TestFire' CARBON = 1 HYDROGEN = 4 OXYGEN = 0 NITROGEN = 0 CHLORINE = 0 HEAT_OF_COMBUSTION = 50000 RADIATIVE_FRACTION = 0.35 /
                               &TABL ID = 'TestFire' DATA = 0, 100, 0, 0.1, 0, 0, 0, 0, 0 /
                               &TAIL /"""

        with tempfile.NamedTemporaryFile(mode="w", suffix=".in", delete=False) as f:
            f.write(content_with_fire)
            temp_file = f.name

        try:
            parser = CFASTParser()
            model = parser.parse_file(temp_file)

            assert len(model.fires) == 1
            fire = model.fires[0]
            assert fire.id == "Fire1"
            assert fire.comp_id == "Room1"
            assert fire.fire_id == "TestFire"
            assert fire.location == (2.5, 2.5)
            assert fire.carbon == 1
            assert fire.hydrogen == 4
            assert fire.oxygen == 0
            assert fire.heat_of_combustion == 50000
        finally:
            os.unlink(temp_file)

    def test_parse_file_with_diag_block(self):
        """Test parsing a file with DIAG block."""
        content_with_diag = """&HEAD VERSION = 7600, TITLE = 'DIAG Test' /
                               &TIME SIMULATION = 900 /
                               &DIAG RESIDUAL_DEBUG_PRINT = 'ON' /
                               &COMP ID = 'Room1', DEPTH = 5, HEIGHT = 3, WIDTH = 4, ORIGIN = 0, 0, 0 /
                               &TAIL /"""

        with tempfile.NamedTemporaryFile(mode="w", suffix=".in", delete=False) as f:
            f.write(content_with_diag)
            temp_file = f.name

        try:
            parser = CFASTParser()
            model = parser.parse_file(temp_file)

            assert model.simulation_environment.extra_custom is not None
            assert (
                "&DIAG RESIDUAL_DEBUG_PRINT = 'ON'"
                in model.simulation_environment.extra_custom
            )
        finally:
            os.unlink(temp_file)

    def test_parse_file_with_visualizations(self):
        """Test parsing a file with SLCF and ISOF visualization blocks."""
        content_with_visualizations = """&HEAD VERSION = 7600, TITLE = 'Visualization Test' /
                                         &TIME SIMULATION = 900 /
                                         &COMP ID = 'Room1', DEPTH = 5, HEIGHT = 3, WIDTH = 4, ORIGIN = 0, 0, 0 /
                                         &SLCF DOMAIN = '2-D'  POSITION = 2.5, PLANE = 'X' /
                                         &SLCF COMP_ID = 'Room1' DOMAIN = '3-D' /
                                         &ISOF VALUE = 305 /
                                         &TAIL /"""

        with tempfile.NamedTemporaryFile(mode="w", suffix=".in", delete=False) as f:
            f.write(content_with_visualizations)
            temp_file = f.name

        try:
            parser = CFASTParser()
            model = parser.parse_file(temp_file)

            assert len(model.visualizations) == 3

            slice_2d = model.visualizations[0]
            assert slice_2d.viz_type == "2-D"
            assert slice_2d.plane == "X"
            assert slice_2d.position == 2.5
            assert slice_2d.comp_id is None

            slice_3d = model.visualizations[1]
            assert slice_3d.viz_type == "3-D"
            assert slice_3d.comp_id == "Room1"

            isosurface = model.visualizations[2]
            assert isosurface.viz_type == "ISOSURFACE"
            assert isosurface.value == 305.0
            assert isosurface.comp_id is None
        finally:
            os.unlink(temp_file)

    def test_parse_file_slcf_default_position(self):
        """Test that a 2-D SLCF block without POSITION defaults to 0.0."""
        content = """&HEAD VERSION = 7600, TITLE = 'SLCF Default Test' /
                     &TIME SIMULATION = 900 /
                     &COMP ID = 'Room1', DEPTH = 5, HEIGHT = 3, WIDTH = 4, ORIGIN = 0, 0, 0 /
                     &SLCF DOMAIN = '2-D' PLANE = 'Y' /
                     &TAIL /"""

        with tempfile.NamedTemporaryFile(mode="w", suffix=".in", delete=False) as f:
            f.write(content)
            temp_file = f.name

        try:
            parser = CFASTParser()
            model = parser.parse_file(temp_file)

            assert len(model.visualizations) == 1
            assert model.visualizations[0].plane == "Y"
            assert model.visualizations[0].position == 0.0
        finally:
            os.unlink(temp_file)

    def test_parse_slcf_block_unknown_domain(self):
        """Test that an unknown SLCF domain raises a ValueError."""
        parser = CFASTParser()
        with pytest.raises(ValueError, match="Unknown SLCF domain"):
            parser._parse_slcf_block({"DOMAIN": "4-D"})

    @pytest.mark.parametrize(
        "block,params",
        [
            ("slcf", {"DOMAIN": "3-D", "COMP_ID": "NULL"}),
            ("isof", {"VALUE": 305, "COMP_ID": "NULL"}),
        ],
    )
    def test_parse_visualization_null_comp_id(self, block, params):
        """Test that COMP_ID = 'NULL' is read as all compartments."""
        parser = CFASTParser()
        getattr(parser, f"_parse_{block}_block")(params)
        assert parser.visualizations[0].comp_id is None

    def test_parse_isof_block_missing_value(self):
        """Test that an ISOF block without VALUE raises a ValueError."""
        parser = CFASTParser()
        with pytest.raises(ValueError, match="Missing required parameter: VALUE"):
            parser._parse_isof_block({"COMP_ID": "Room1"})

    def test_parse_file_with_unknown_block(self):
        """Test parsing a file with unknown block type (should warn but not fail)."""
        content_with_unknown = """&HEAD VERSION = 7600, TITLE = 'Unknown Block Test' /
                                  &TIME SIMULATION = 900 /
                                  &UNKNOWN_BLOCK PARAM = 'value' /
                                  &COMP ID = 'Room1', DEPTH = 5, HEIGHT = 3, WIDTH = 4, ORIGIN = 0, 0, 0 /
                                  &TAIL /"""

        with tempfile.NamedTemporaryFile(mode="w", suffix=".in", delete=False) as f:
            f.write(content_with_unknown)
            temp_file = f.name

        try:
            parser = CFASTParser()
            # This should not raise an exception, just emit a warning
            with pytest.warns(UserWarning, match="Unknown block type 'unknown_block'"):
                model = parser.parse_file(temp_file)
            assert model.simulation_environment.title == "Unknown Block Test"
        finally:
            os.unlink(temp_file)

    # can be removed once CFAST 7 input files are no longer expected (after the CFAST 8 release)
    @pytest.mark.parametrize(
        "block",
        [
            "&RAMP ID = 'R1' TYPE = 'FRACTION' T = 0, 10 F = 0, 1 /",
            "&DUMP MASS_BUDGET = .TRUE. /",
        ],
        ids=["RAMP", "DUMP"],
    )
    def test_parse_file_with_block_removed_in_cfast_8(self, block: str) -> None:
        """Test that namelists dropped by CFAST 8 warn and are ignored."""
        name = block.split()[0].lstrip("&")
        content = f"""&HEAD VERSION = 7600, TITLE = 'Removed Block Test' /
                     &TIME SIMULATION = 900 /
                     &COMP ID = 'Room1', DEPTH = 5, HEIGHT = 3, WIDTH = 4, ORIGIN = 0, 0, 0 /
                     &COMP ID = 'Room2', DEPTH = 5, HEIGHT = 3, WIDTH = 4, ORIGIN = 5, 0, 0 /
                     {block}
                     &TAIL /"""

        with tempfile.NamedTemporaryFile(mode="w", suffix=".in", delete=False) as f:
            f.write(content)
            temp_file = f.name

        try:
            parser = CFASTParser()
            with pytest.warns(
                UserWarning,
                match=f"&{name} namelist is not supported by CFAST 8 and was ignored",
            ):
                model = parser.parse_file(temp_file)
            assert model.simulation_environment.title == "Removed Block Test"
            assert [c.id for c in model.compartments] == ["Room1", "Room2"]
        finally:
            os.unlink(temp_file)

    # can be removed once CFAST 7 input files are no longer expected (after the CFAST 8 release)
    def test_parse_file_with_repeated_ramp_blocks_warns_once(self) -> None:
        """Test that several &RAMP blocks in one file produce a single warning."""
        content = """&HEAD VERSION = 7600, TITLE = 'Repeated RAMP Test' /
                     &TIME SIMULATION = 900 /
                     &COMP ID = 'Room1', DEPTH = 5, HEIGHT = 3, WIDTH = 4, ORIGIN = 0, 0, 0 /
                     &COMP ID = 'Room2', DEPTH = 5, HEIGHT = 3, WIDTH = 4, ORIGIN = 0, 0, 3 /
                     &RAMP ID = 'R1' TYPE = 'FRACTION' T = 0, 10 F = 0, 1 /
                     &RAMP ID = 'R2' TYPE = 'FRACTION' T = 0, 20 F = 0, 1 /
                     &TAIL /"""

        with tempfile.NamedTemporaryFile(mode="w", suffix=".in", delete=False) as f:
            f.write(content)
            temp_file = f.name

        try:
            parser = CFASTParser()
            with pytest.warns(UserWarning, match="&RAMP namelist") as record:
                model = parser.parse_file(temp_file)
            ramp_warnings = [w for w in record if "&RAMP namelist" in str(w.message)]
            assert len(ramp_warnings) == 1
            assert len(model.compartments) == 2
        finally:
            os.unlink(temp_file)

    def test_parse_file_with_unknown_keys(self, tmp_path: Path) -> None:
        """Test that each unknown key warns once per block type, except FYI and VERSION."""
        source = tmp_path / "source.in"
        source.write_text(
            "&HEAD VERSION = 7700, TITLE = 'Test' /\n"
            "&MISC overwrite = .TRUE. /\n"
            "&COMP ID = 'R1' DEPTH = 4 HEIGHT = 3 WIDTH = 4 ORIGIN = 0, 0, 0"
            " FYI = 'comment' WIDHT = 5 /\n"
            "&COMP ID = 'R2' DEPTH = 4 HEIGHT = 3 WIDTH = 4 ORIGIN = 4, 0, 0"
            " WIDHT = 5 /\n"
            "&VENT TYPE = 'WALL' ID = 'V1' COMP_IDS = 'R1', 'R2' BOTTOM = 0"
            " HEIGHT = 2 WIDTH = 1 FACE = 'RIGHT' OFFSET = 1 WIDHT = 5 /\n"
        )
        with pytest.warns(UserWarning) as record:
            CFASTParser().parse_file(source)
        assert [str(w.message) for w in record] == [
            f"&{block}: key '{key}' is not supported by PyCFAST and is ignored."
            for block, key in [
                ("MISC", "OVERWRITE"),
                ("COMP", "WIDHT"),
                ("VENT", "WIDHT"),
            ]
        ]

    @pytest.mark.parametrize(
        "block, message",
        [
            (
                "&MATL ID = 'M1' CONDUCTIVITY = 0.16 /",
                "&MATL 'M1': Missing required parameter: DENSITY",
            ),
            (
                "&MATL ID = 'M1' CONDUCTIVITY = 'high' /",
                "&MATL 'M1': Parameter CONDUCTIVITY could not be converted",
            ),
            ("&MATL DENSITY = 800 /", "&MATL: Missing required parameter: ID"),
        ],
    )
    def test_parse_file_error_names_block(
        self, tmp_path: Path, block: str, message: str
    ) -> None:
        """Test that a missing or invalid key error names the block and its ID."""
        source = tmp_path / "source.in"
        source.write_text(f"&HEAD VERSION = 7700, TITLE = 'Test' /\n{block}\n")
        with pytest.raises(ValueError, match=f"^{message}"):
            CFASTParser().parse_file(source)

    # can be removed with SurfaceConnection in PyCFAST 0.5.0
    def test_parse_file_keeps_conn_blocks(self, tmp_path: Path) -> None:
        """Test that &CONN blocks are parsed and written back on save."""
        input_file = tmp_path / "conn.in"
        input_file.write_text(
            """&HEAD VERSION = 7600, TITLE = 'CONN Test' /
            &TIME SIMULATION = 900 /
            &COMP ID = 'Room1', DEPTH = 5, HEIGHT = 3, WIDTH = 4, ORIGIN = 0, 0, 0 /
            &COMP ID = 'Room2', DEPTH = 5, HEIGHT = 3, WIDTH = 4, ORIGIN = 0, 0, 3 /
            &CONN TYPE = 'FLOOR' COMP_ID = 'Room2' COMP_IDS = 'Room1' /
            &CONN TYPE = 'WALL' COMP_ID = 'Room1' COMP_IDS = 'Room2' F = 0.5 /
            &TAIL /"""
        )

        model = CFASTParser().parse_file(input_file)
        assert [c.conn_type for c in model.surface_connections] == ["FLOOR", "WALL"]

        written = Path(model.save(file_name=str(tmp_path / "saved.in"))).read_text()
        assert "&CONN TYPE = 'FLOOR' COMP_ID = 'Room2' COMP_IDS = 'Room1' /" in written
        assert (
            "&CONN TYPE = 'WALL' COMP_ID = 'Room1' COMP_IDS = 'Room2' F = 0.5 /"
            in written
        )

    def test_clean_content(self):
        """Test content cleaning functionality."""
        parser = CFASTParser()
        content = """!! This is a comment
                     &HEAD VERSION = 7600, TITLE = 'Test' /

                     !! Another comment
                     &TIME SIMULATION = 900 PRINT = 50 /"""

        cleaned = parser._clean_content(content)

        # Should have removed comments and joined multiline blocks
        assert "!! This is a comment" not in cleaned
        assert "&HEAD VERSION = 7600, TITLE = 'Test' /" in cleaned
        assert "&TIME SIMULATION = 900 PRINT = 50 /" in cleaned

    def test_clean_content_file_ends_in_block(self):
        """Test content cleaning when file ends inside a block."""
        parser = CFASTParser()
        content = """&HEAD VERSION = 7600,
                     TITLE = 'Test'"""  # No closing /

        cleaned = parser._clean_content(content)
        assert "&HEAD VERSION = 7600, TITLE = 'Test'" in cleaned

    def test_clean_content_complex_multiline(self):
        """Test content cleaning with complex multiline scenarios."""
        parser = CFASTParser()
        content = """&COMP ID = 'Room1',
                     WIDTH = 4.0,
                     HEIGHT = 3.0,
                     DEPTH = 5.0 /
                     !! Comment between blocks
                     &MATL ID = 'STEEL',
                     CONDUCTIVITY = 45.0 /"""

        cleaned = parser._clean_content(content)
        lines = cleaned.split("\n")

        # Should have two joined blocks
        comp_line = next(
            (line for line in lines if line.strip().startswith("&COMP")), None
        )
        matl_line = next(
            (line for line in lines if line.strip().startswith("&MATL")), None
        )

        assert comp_line is not None
        assert matl_line is not None
        assert "WIDTH = 4.0" in comp_line
        assert "CONDUCTIVITY = 45.0" in matl_line

    def test_get_param(self):
        """Test parameter retrieval helper."""
        parser = CFASTParser()
        params = {"EXISTING": "value", "NUMBER": 42}

        # Test existing parameter
        assert parser._get_param(params, "EXISTING") == "value"

        # Test default value
        assert parser._get_param(params, "MISSING", "default") == "default"

        # Test required parameter that exists
        assert parser._get_param(params, "EXISTING", required=True) == "value"

        # Test required parameter that's missing
        with pytest.raises(ValueError, match="Missing required parameter"):
            parser._get_param(params, "MISSING", required=True)

        # Test type conversion
        assert parser._get_param(params, "NUMBER", param_type=str) == "42"

    def test_get_param_type_conversion_error(self):
        """Test parameter type conversion errors."""
        parser = CFASTParser()
        params = {"INVALID": "not_a_number"}

        with pytest.raises(
            ValueError, match="Parameter INVALID could not be converted"
        ):
            parser._get_param(params, "INVALID", param_type=int)

    def test_normalize_comp_ids(self):
        """Test compartment ID normalization."""
        # Test string input
        result = CFASTParser._normalize_comp_ids("COMP1")
        assert result == ["COMP1"]

        # Test list input
        result = CFASTParser._normalize_comp_ids(["COMP1", "COMP2"])
        assert result == ["COMP1", "COMP2"]

        # Test None input
        result = CFASTParser._normalize_comp_ids(None)
        assert result == []

        # Test tuple input
        result = CFASTParser._normalize_comp_ids(("COMP1", "COMP2"))
        assert result == ["COMP1", "COMP2"]

    def test_extract_params(self):
        """Test parameter extraction with mapping."""
        parser = CFASTParser()
        params = {"ID": "test", "WIDTH": "1.5", "ACTIVE": ".TRUE."}

        param_map = {
            "id": {"source": "ID", "required": True, "type": str},
            "width": {"source": "WIDTH", "required": True, "type": float},
            "active": {"source": "ACTIVE", "default": False, "type": bool},
        }

        result = parser._extract_params(params, param_map)

        assert result["id"] == "test"
        assert result["width"] == 1.5
        assert result["active"] is True

    def test_extract_params_with_transform(self):
        """Test parameter extraction with transformation function."""
        parser = CFASTParser()
        params = {"COORDS": [1, 2, 3]}

        def transform_coords(coords):
            return tuple(coords)

        param_map = {"coordinates": {"source": "COORDS", "transform": transform_coords}}

        result = parser._extract_params(params, param_map)
        assert result["coordinates"] == (1, 2, 3)

    def test_extract_params_transform_error(self):
        """Test parameter extraction with transform function that fails."""
        parser = CFASTParser()
        params = {"VALUE": "invalid"}

        def failing_transform(value):
            raise ValueError("Transform failed")

        param_map = {"value": {"source": "VALUE", "transform": failing_transform}}

        with pytest.raises(ValueError, match="Failed to transform parameter VALUE"):
            parser._extract_params(params, param_map)

    def test_extract_params_default_source(self):
        """Test parameter extraction with default source name."""
        parser = CFASTParser()
        params = {"WIDTH": 1.5}

        param_map = {
            "width": {"type": float}  # No source specified, should default to 'WIDTH'
        }

        result = parser._extract_params(params, param_map)
        assert result["width"] == 1.5

    def test_parse_head_block(self):
        """Test HEAD block parsing."""
        parser = CFASTParser()
        params = {"TITLE": "Test Simulation"}

        parser._parse_head_block(params)

        assert parser.simulation_environment.title == "Test Simulation"

    def test_parse_head_block_no_title(self):
        """Test HEAD block parsing without TITLE."""
        parser = CFASTParser()
        params = {"VERSION": 7600}

        parser._parse_head_block(params)

        # Title should remain empty string
        assert parser.simulation_environment.title == ""

    def test_parse_time_block(self):
        """Test TIME block parsing."""
        parser = CFASTParser()
        params = {"SIMULATION": 900, "PRINT": 50, "SMOKEVIEW": 10, "SPREADSHEET": 20}

        parser._parse_time_block(params)

        assert parser.simulation_environment.time_simulation == 900
        assert parser.simulation_environment.print == 50
        assert parser.simulation_environment.smokeview == 10
        assert parser.simulation_environment.spreadsheet == 20

    def test_parse_init_block(self):
        """Test INIT block parsing."""
        parser = CFASTParser()
        params = {
            "PRESSURE": 101325,
            "RELATIVE_HUMIDITY": 50,
            "INTERIOR_TEMPERATURE": 20,
            "EXTERIOR_TEMPERATURE": 15,
        }

        parser._parse_init_block(params)

        assert parser.simulation_environment.init_pressure == 101325
        assert parser.simulation_environment.relative_humidity == 50
        assert parser.simulation_environment.interior_temperature == 20
        assert parser.simulation_environment.exterior_temperature == 15

    def test_parse_misc_block(self):
        """Test MISC block parsing."""
        parser = CFASTParser()
        params = {
            "ADIABATIC": True,
            "MAX_TIME_STEP": 0.1,
            "LOWER_OXYGEN_LIMIT": 0.15,
            "MAX_ITERATION": -1.0,
            "SPECIFIC_EXTINCTION": [8000.0, 4000.0],
        }

        parser._parse_misc_block(params)

        assert parser.simulation_environment.adiabatic is True
        assert parser.simulation_environment.max_time_step == 0.1
        assert parser.simulation_environment.lower_oxygen_limit == 0.15
        assert parser.simulation_environment.max_iteration == -1
        assert parser.simulation_environment.specific_extinction == (8000.0, 4000.0)

    def test_parse_material_block(self):
        """Test MATL block parsing."""
        parser = CFASTParser()
        params = {
            "ID": "GYPSUM",
            "MATERIAL": "Gypsum Board",
            "CONDUCTIVITY": 0.17,
            "DENSITY": 930,
            "SPECIFIC_HEAT": 1.09,
            "THICKNESS": 0.016,
            "EMISSIVITY": 0.9,
        }

        parser._parse_material_block(params)

        assert len(parser.material_properties) == 1
        mat = parser.material_properties[0]
        assert mat.id == "GYPSUM"
        assert mat.material == "Gypsum Board"
        assert mat.conductivity == 0.17
        assert mat.density == 930
        assert mat.specific_heat == 1.09
        assert mat.thickness == 0.016
        assert mat.emissivity == 0.9

    def test_parse_compartment_block(self):
        """Test COMP block parsing."""
        parser = CFASTParser()
        params = {
            "ID": "Room1",
            "WIDTH": 4.0,
            "DEPTH": 5.0,
            "HEIGHT": 3.0,
            "ORIGIN": [1.0, 2.0, 0.0],
            "CEILING_MATL_ID": "GYPSUM",
            "WALL_MATL_ID": "CONCRETE",
            "FLOOR_MATL_ID": "STEEL",
        }

        parser._parse_compartment_block(params)

        assert len(parser.compartments) == 1
        comp = parser.compartments[0]
        assert comp.id == "Room1"
        assert comp.width == 4.0
        assert comp.depth == 5.0
        assert comp.height == 3.0
        assert comp.origin_x == 1.0
        assert comp.origin_y == 2.0
        assert comp.origin_z == 0.0
        assert comp.ceiling_mat_id == "GYPSUM"
        assert comp.wall_mat_id == "CONCRETE"
        assert comp.floor_mat_id == "STEEL"
        assert comp.grid == (50, 50, 50)

    def test_parse_compartment_block_custom_grid(self):
        """Test COMP block parsing with an explicit GRID value."""
        parser = CFASTParser()
        params = {
            "ID": "Room1",
            "WIDTH": 4.0,
            "DEPTH": 5.0,
            "HEIGHT": 3.0,
            "ORIGIN": [0.0, 0.0, 0.0],
            "GRID": [20, 30, 40],
        }

        parser._parse_compartment_block(params)

        assert parser.compartments[0].grid == (20, 30, 40)

    def test_parse_compartment_block_invalid_grid(self):
        """Test COMP block parsing with too few GRID values."""
        parser = CFASTParser()
        params = {
            "ID": "Room1",
            "WIDTH": 4.0,
            "DEPTH": 5.0,
            "HEIGHT": 3.0,
            "ORIGIN": [0.0, 0.0, 0.0],
            "GRID": [20, 30],  # Missing Z value
        }

        with pytest.raises(ValueError, match="GRID must contain at least 3 values"):
            parser._parse_compartment_block(params)

    def test_parse_compartment_block_invalid_origin(self):
        """Test COMP block parsing with invalid origin coordinates."""
        parser = CFASTParser()
        params = {
            "ID": "Room1",
            "WIDTH": 4.0,
            "DEPTH": 5.0,
            "HEIGHT": 3.0,
            "ORIGIN": [1.0, 2.0],  # Missing Z coordinate
        }

        with pytest.raises(
            ValueError, match="ORIGIN must contain at least 3 coordinates"
        ):
            parser._parse_compartment_block(params)

    def test_parse_wall_vent(self):
        """Test wall vent parsing."""
        parser = CFASTParser()
        params = {
            "ID": "DOOR1",
            "COMP_IDS": ["Room1", "Room2"],
            "BOTTOM": 0.0,
            "HEIGHT": 2.0,
            "WIDTH": 0.8,
            "FACE": "FRONT",
            "OFFSET": 1.0,
        }

        parser._parse_wall_vent(params)

        assert len(parser.wall_vents) == 1
        vent = parser.wall_vents[0]
        assert vent.id == "DOOR1"
        assert vent.comps_ids == ("Room1", "Room2")
        assert vent.bottom == 0.0
        assert vent.height == 2.0
        assert vent.width == 0.8
        assert vent.face == "FRONT"
        assert vent.offset == 1.0

    @pytest.mark.parametrize(
        "bottom, extent, height",
        [
            (0.5, "TOP = 2", 1.5),
            (0.5, "TOP = -0.5", 2.0),
            (0.5, "TOP = 2 HEIGHT = 1", 1.5),
            (0.5, "TOP = 0 HEIGHT = 1", 1.0),
            (-2, "TOP = 2", 1.0),
            (-2, "TOP = -0.5", 1.5),
            (-2, "HEIGHT = 1", 1.0),
        ],
        ids=[
            "positive",
            "top-from-ceiling",
            "with-height",
            "zero-uses-height",
            "bottom-from-ceiling",
            "both-from-ceiling",
            "bottom-from-ceiling-with-height",
        ],
    )
    def test_wall_vent_top_round_trip(
        self, tmp_path: Path, bottom: float, extent: str, height: float
    ):
        """Test that TOP is converted to HEIGHT, even with &VENT before &COMP."""
        source = tmp_path / "source.in"
        source.write_text(
            "&HEAD VERSION = 7700, TITLE = 'Test' /\n"
            f"&VENT TYPE = 'WALL' ID = 'V1' COMP_IDS = 'R1', 'R2' BOTTOM = {bottom}"
            f" {extent} WIDTH = 1 FACE = 'FRONT' OFFSET = 1 /\n"
            "&COMP ID = 'R2' DEPTH = 4 HEIGHT = 5 WIDTH = 4 ORIGIN = 0, 0, 0 /\n"
            "&COMP ID = 'R1' DEPTH = 4 HEIGHT = 3 WIDTH = 4 ORIGIN = 0, 0, 0 /\n"
        )
        saved = tmp_path / "saved.in"
        parse_cfast_file(source, saved).save()

        vent = parse_cfast_file(saved).wall_vents[0]
        assert (vent.bottom, vent.height) == (bottom, height)

    def test_wall_vent_top_never_above_ceiling(self):
        """Test that rounding keeps BOTTOM + HEIGHT at or below TOP."""
        parser = CFASTParser()
        params = {
            "ID": "V1",
            "COMP_IDS": ["R1", "OUTSIDE"],
            "BOTTOM": 0.7,
            "TOP": 2.9,  # 0.7 + (2.9 - 0.7) > 2.9
            "WIDTH": 1,
            "OFFSET": 0,
        }

        parser._parse_wall_vent(params)

        height = parser.wall_vents[0].height
        assert height == pytest.approx(2.2)
        assert 0.7 + height <= 2.9

    def test_wall_vent_negative_top_unknown_compartment(self):
        """Test that a negative TOP needs the first compartment."""
        parser = CFASTParser()
        params = {
            "ID": "V1",
            "COMP_IDS": ["R1", "OUTSIDE"],
            "BOTTOM": 0,
            "TOP": -0.5,
            "WIDTH": 1,
            "OFFSET": 0,
        }

        with pytest.raises(ValueError, match="'V1': a negative TOP or BOTTOM needs"):
            parser._parse_wall_vent(params)

    def test_parse_ceiling_floor_vent(self):
        """Test ceiling/floor vent parsing."""
        parser = CFASTParser()
        params = {
            "ID": "CEILING_VENT1",
            "COMP_IDS": ["Room1", "Room2"],
            "AREA": 0.5,
            "SHAPE": "ROUND",
            "OFFSETS": [1.0, 2.0],
        }

        parser._parse_ceiling_floor_vent(params)

        assert len(parser.ceiling_floor_vents) == 1
        vent = parser.ceiling_floor_vents[0]
        assert vent.id == "CEILING_VENT1"
        assert vent.comps_ids == ("Room1", "Room2")
        assert vent.area == 0.5
        assert vent.shape == "ROUND"
        assert vent.offsets == (1.0, 2.0)

    def test_parse_mechanical_vent(self):
        """Test mechanical vent parsing."""
        parser = CFASTParser()
        params = {
            "ID": "MECH_VENT1",
            "COMP_IDS": ["Room1", "Room2"],
            "AREAS": [0.1, 0.1],
            "HEIGHTS": [2.0, 2.0],
            "ORIENTATIONS": ["VERTICAL", "VERTICAL"],
            "FLOW": 0.5,
            "CUTOFFS": [200, 300],
            "OFFSETS": [0.0, 0.0],
        }

        parser._parse_mechanical_vent(params)

        assert len(parser.mechanical_vents) == 1
        vent = parser.mechanical_vents[0]
        assert vent.id == "MECH_VENT1"
        assert vent.comps_ids == ("Room1", "Room2")
        assert vent.area == (0.1, 0.1)
        assert vent.heights == (2.0, 2.0)
        assert vent.flow == 0.5

    def test_parse_mechanical_vent_missing_areas(self):
        """Test that AREAS is required: CFAST 7.7.7 crashes with its default of 0."""
        params = {"ID": "MECH_VENT1", "COMP_IDS": ["Room1", "Room2"], "FLOW": 0.5}
        with pytest.raises(ValueError, match="Missing required parameter: AREAS"):
            CFASTParser()._parse_mechanical_vent(params)

    def test_parse_fire_block(self):
        """FIRE block parsing collects a pending instance (no Fire built yet)."""
        parser = CFASTParser()
        params = {
            "ID": "Fire1",
            "COMP_ID": "Room1",
            "FIRE_ID": "TestFire",
            "LOCATION": [2.5, 2.5],
            "SETPOINT": 480,
        }

        parser._parse_fire_block(params)

        assert len(parser._pending_fires) == 1
        instance = parser._pending_fires[0]
        assert instance["id"] == "Fire1"
        assert instance["comp_id"] == "Room1"
        assert instance["fire_id"] == "TestFire"
        assert instance["location"] == [2.5, 2.5]
        assert instance["set_point"] == 480
        assert parser._fire_data_rows["TestFire"] == []

    def test_parse_chemistry_block(self):
        """CHEM block parsing stores chemistry keyed by fire_id."""
        parser = CFASTParser()
        params = {
            "ID": "TestFire",
            "CARBON": 1,
            "HYDROGEN": 4,
            "OXYGEN": 0,
            "NITROGEN": 0,
            "CHLORINE": 0,
            "HEAT_OF_COMBUSTION": 50000,
            "RADIATIVE_FRACTION": 0.35,
        }

        parser._parse_chemistry_block(params)

        chem = parser._fire_chem["TestFire"]
        assert chem["carbon"] == 1
        assert chem["hydrogen"] == 4
        assert chem["oxygen"] == 0
        assert chem["heat_of_combustion"] == 50000

    def test_parse_table_block_labels(self):
        """Test TABL block parsing with LABELS stores them keyed by fire_id."""
        parser = CFASTParser()
        params = {"ID": "TestFire", "LABELS": ["TIME", "HRR"]}

        parser._parse_table_block(params)

        assert parser._fire_labels["TestFire"] == ["TIME", "HRR"]

    @pytest.mark.parametrize("missing", ["TIME", "HRR"])
    def test_parse_table_block_missing_label(self, missing):
        """Test TABL LABELS without a TIME or HRR column raise."""
        parser = CFASTParser()
        labels = [label for label in ("TIME", "HRR", "AREA") if label != missing]

        with pytest.raises(ValueError, match=f"must include '{missing}'"):
            parser._parse_table_block({"ID": "TestFire", "LABELS": labels})

    def test_parse_table_block_data(self):
        """Test TABL block parsing with DATA stores rows keyed by fire_id."""
        parser = CFASTParser()

        params = {"ID": "TestFire", "DATA": [0, 100]}

        parser._parse_table_block(params)

        assert parser._fire_data_rows["TestFire"] == [[0, 100]]

    def test_parse_device_block_cylinder(self):
        """Test DEVC block parsing for CYLINDER device."""
        parser = CFASTParser()
        params = {
            "TYPE": "CYLINDER",
            "ID": "Target1",
            "COMP_ID": "Room1",
            "LOCATION": [1.0, 2.0, 1.5],
            "MATL_ID": "STEEL",
            "THICKNESS": 0.01,
            "TEMPERATURE_DEPTH": 0.005,
            "SURFACE_ORIENTATION": "HORIZONTAL",
        }

        parser._parse_device_block(params)

        assert len(parser.devices) == 1
        device = parser.devices[0]
        assert device.id == "Target1"
        assert device.comp_id == "Room1"
        assert device.location == (1.0, 2.0, 1.5)

    def test_parse_device_block_heat_detector(self):
        """Test DEVC block parsing for HEAT_DETECTOR."""
        parser = CFASTParser()
        params = {
            "TYPE": "HEAT_DETECTOR",
            "ID": "HD1",
            "COMP_ID": "Room1",
            "LOCATION": [2.0, 2.0, 2.5],
            "SETPOINT": 68.0,
            "RTI": 165.0,
        }

        parser._parse_device_block(params)

        assert len(parser.devices) == 1

    def test_parse_device_block_smoke_detector(self):
        """Test DEVC block parsing for SMOKE_DETECTOR."""
        parser = CFASTParser()
        params = {
            "TYPE": "SMOKE_DETECTOR",
            "ID": "SD1",
            "COMP_ID": "Room1",
            "LOCATION": [2.0, 2.0, 2.5],
            "SETPOINT": 10.0,
        }

        parser._parse_device_block(params)

        assert len(parser.devices) == 1
        assert parser.devices[0].obscuration == 10.0

    def test_parse_device_block_smoke_detector_dual_setpoints(self):
        """Test that separate smoldering and flaming SETPOINTS warn and keep the flaming value."""
        parser = CFASTParser()
        params = {
            "TYPE": "SMOKE_DETECTOR",
            "ID": "SD1",
            "COMP_ID": "Room1",
            "LOCATION": [2.0, 2.0, 2.5],
            "SETPOINTS": [5.0, 12.0],
        }

        with pytest.warns(UserWarning, match="SETPOINTS are not supported"):
            parser._parse_device_block(params)

        assert parser.devices[0].obscuration == 12.0

    def test_parse_device_block_sprinkler(self):
        """Test DEVC block parsing for SPRINKLER."""
        parser = CFASTParser()
        params = {
            "TYPE": "SPRINKLER",
            "ID": "SPR1",
            "COMP_ID": "Room1",
            "LOCATION": [2.0, 2.0, 2.5],
            "SETPOINT": 68.0,
            "RTI": 165.0,
            "SPRAY_DENSITY": 0.05,
        }

        parser._parse_device_block(params)

        assert len(parser.devices) == 1

    def test_parse_device_block_unknown_type(self):
        """Test DEVC block parsing with unknown device type."""
        parser = CFASTParser()
        params = {
            "TYPE": "UNKNOWN_DEVICE",
            "ID": "Unknown1",
        }

        with pytest.raises(ValueError, match="Unknown device type: UNKNOWN_DEVICE"):
            parser._parse_device_block(params)

    def test_parse_connection_block_wall(self) -> None:
        """Test CONN block parsing for wall connections."""
        parser = CFASTParser()
        params = {
            "TYPE": "WALL",
            "COMP_ID": "ROOM1",
            "COMP_IDS": "ROOM2",
            "F": 0.6,
        }

        parser._parse_connection_block(params)

        assert len(parser.surface_connections) == 1
        connection = parser.surface_connections[0]
        assert connection.conn_type == "WALL"
        assert connection.comp_id == "ROOM1"
        assert connection.comp_ids == "ROOM2"
        assert connection.fraction == 0.6

    def test_parse_connection_block_floor(self) -> None:
        """Test CONN block parsing for floor connections."""
        parser = CFASTParser()
        params = {
            "TYPE": "FLOOR",
            "COMP_ID": "UPPER_ROOM",
            "COMP_IDS": "LOWER_ROOM",
        }

        parser._parse_connection_block(params)

        assert len(parser.surface_connections) == 1
        connection = parser.surface_connections[0]
        assert connection.conn_type == "FLOOR"
        assert connection.comp_id == "UPPER_ROOM"
        assert connection.comp_ids == "LOWER_ROOM"
        assert connection.fraction is None  # Floor connections don't use fraction

    def test_parse_connection_block_missing_type(self) -> None:
        """Test CONN block parsing with missing TYPE parameter."""
        parser = CFASTParser()
        params = {
            "COMP_ID": "ROOM1",
            "COMP_IDS": "ROOM2",
            "F": 0.5,
        }

        with pytest.raises(ValueError, match="Missing required parameter: TYPE"):
            parser._parse_connection_block(params)

    def test_parse_connection_block_unknown_type(self) -> None:
        """Test CONN block parsing with unknown connection type."""
        parser = CFASTParser()
        params = {
            "TYPE": "CEILING",  # Not a valid connection type
            "COMP_ID": "ROOM1",
            "COMP_IDS": "ROOM2",
        }

        with pytest.raises(
            ValueError, match="Unknown Surface Connections type: CEILING"
        ):
            parser._parse_connection_block(params)

    @pytest.mark.parametrize("vent_type", ["UNKNOWN_VENT", "wall"])
    def test_parse_vent_block_unknown_type(self, vent_type):
        """Test VENT block parsing with unknown vent type."""
        parser = CFASTParser()
        params = {
            "TYPE": vent_type,
            "ID": "Unknown1",
        }

        with pytest.raises(ValueError, match=f"Unknown vent type: {vent_type}"):
            parser._parse_vent_block(params)

    def test_parse_vent_block_missing_type(self):
        """Test VENT block parsing without a vent type."""
        with pytest.raises(ValueError, match="Missing required parameter: TYPE"):
            CFASTParser()._parse_vent_block({"ID": "V1"})

    def test_vent_block_routing(self):
        """Test that VENT blocks are routed to correct parsers."""
        parser = CFASTParser()

        # Test wall vent routing
        wall_params = {
            "TYPE": "WALL",
            "ID": "DOOR1",
            "COMP_IDS": ["R1", "R2"],
            "BOTTOM": 0.0,
            "HEIGHT": 2.0,
            "WIDTH": 0.8,
            "OFFSET": 1.0,
        }
        parser._parse_vent_block(wall_params)
        assert len(parser.wall_vents) == 1

        # Test ceiling vent routing
        ceiling_params = {
            "TYPE": "CEILING",
            "ID": "CEIL1",
            "COMP_IDS": ["R1", "R2"],
            "AREA": 0.5,
        }
        parser._parse_vent_block(ceiling_params)
        assert len(parser.ceiling_floor_vents) == 1

        # Test mechanical vent routing
        mech_params = {
            "TYPE": "MECHANICAL",
            "ID": "MECH1",
            "COMP_IDS": ["R1", "R2"],
            "AREAS": [0.1, 0.1],
        }
        parser._parse_vent_block(mech_params)
        assert len(parser.mechanical_vents) == 1

    def test_parse_file_no_diag_block(self):
        """Test parsing a file without a DIAG block."""
        # A model needs at least one &COMP block, CFAST can't run without it
        content = (
            "&HEAD TITLE='Test Model' /\n&TIME SIMULATION=300 /\n"
            "&COMP ID = 'Room1', DEPTH = 5, HEIGHT = 3, WIDTH = 4, "
            "ORIGIN = 0, 0, 0 /"
        )

        with patch("builtins.open", mock_open(read_data=content)):
            with patch("pathlib.Path.exists", return_value=True):
                parser = CFASTParser()
                model = parser.parse_file("test.in")

                assert model.simulation_environment.title == "Test Model"
                assert model.simulation_environment.time_simulation == 300

    def test_clean_content_standalone_slash(self):
        """Test content cleaning with a standalone slash line between blocks."""
        parser = CFASTParser()
        content = "&HEAD TITLE='Test' /\n/\n&TIME SIMULATION=300 /"

        result = parser._clean_content(content)

        assert len(result) > 0
        assert "&HEAD TITLE='Test'" in result
        assert "&TIME SIMULATION=300" in result

    def test_parse_time_block_empty_params(self):
        """Test TIME block parsing with empty parameters does not raise."""
        parser = CFASTParser()
        parser.simulation_environment = Mock()
        parser._parse_time_block({})

    def test_parse_init_block_partial_params(self):
        """Test INIT block parsing with a subset of parameters."""
        parser = CFASTParser()
        parser.simulation_environment = Mock()

        parser._parse_init_block({"PRESSURE": 101325})

        assert parser.simulation_environment.init_pressure == 101325

    def test_parse_misc_block_boolean_conversion(self):
        """Test MISC block converts integer ADIABATIC value to bool."""
        parser = CFASTParser()
        parser.simulation_environment = Mock()

        parser._parse_misc_block({"ADIABATIC": 1, "MAX_TIME_STEP": 0.1})

        assert parser.simulation_environment.adiabatic is True
        assert parser.simulation_environment.max_time_step == 0.1

    def test_parse_device_block_missing_type(self):
        """Test DEVC block raises ValueError when TYPE is missing."""
        parser = CFASTParser()
        with pytest.raises(ValueError):
            parser._parse_device_block({"ID": "device1", "COMP_ID": "comp1"})


class TestParseCFASTFile:
    """Test class for parse_cfast_file function."""

    @pytest.mark.parametrize(
        "name", ["Bob's room", 'Room "A"', "GYP1/2", "Wood, oak (3/4 in)"]
    )
    def test_special_characters_round_trip(self, tmp_path: Path, name: str):
        """Test that names with special characters survive parsing and saving."""
        value = name.replace("'", "''")
        source = tmp_path / "source.in"
        source.write_text(
            f"&HEAD VERSION = 7700, TITLE = '{value}' /\n"
            "&TIME SIMULATION = 60 /\n"
            f"&MATL ID = 'M {value}' MATERIAL = '{value}', CONDUCTIVITY = 0.16"
            " DENSITY = 790 SPECIFIC_HEAT = 0.9, THICKNESS = 0.016 EMISSIVITY = 0.9 /\n"
            f"&COMP ID = '{value}' DEPTH = 4 HEIGHT = 3 WIDTH = 4"
            f" WALL_MATL_ID = 'M {value}' WALL_THICKNESS = 0.016 ORIGIN = 0, 0, 0 /\n"
            f"&VENT TYPE = 'WALL' ID = 'V1' COMP_IDS = '{value}', 'OUTSIDE'"
            " BOTTOM = 0 HEIGHT = 2 WIDTH = 1 FACE = 'FRONT' OFFSET = 1 /\n"
        )
        saved = tmp_path / "saved.in"
        parse_cfast_file(source, saved).save()

        model = parse_cfast_file(saved)
        assert model.simulation_environment.title == name
        assert model.material_properties[0].id == f"M {name}"
        assert model.material_properties[0].material == name
        assert model.compartments[0].id == name
        assert model.wall_vents[0].comps_ids == (name, "OUTSIDE")

    def test_o2_and_flow_coefficient_round_trip(self, tmp_path: Path):
        """Test that oxygen fractions and FLOW_COEFFICIENT survive parsing and saving."""
        source = tmp_path / "source.in"
        source.write_text(
            "&HEAD VERSION = 7700, TITLE = 'Test' /\n"
            "&INIT PRESSURE = 101325 INTERIOR_O2_MASS_FRACTION = 0.18,"
            " EXTERIOR_O2_MASS_FRACTION = 0.21 /\n"
            "&COMP ID = 'R1' DEPTH = 4 HEIGHT = 3 WIDTH = 4 ORIGIN = 0, 0, 0"
            " FLOW_COEFFICIENT = 0.05 /\n"
            "&VENT TYPE = 'WALL' ID = 'V1' COMP_IDS = 'R1', 'OUTSIDE' BOTTOM = 0"
            " HEIGHT = 2 WIDTH = 1 FACE = 'FRONT' OFFSET = 1 FLOW_COEFFICIENT = 0.3 /\n"
        )
        saved = tmp_path / "saved.in"
        parse_cfast_file(source, saved).save()

        model = parse_cfast_file(saved)
        assert model.simulation_environment.interior_o2_mass_fraction == 0.18
        assert model.simulation_environment.exterior_o2_mass_fraction == 0.21
        assert model.compartments[0].flow_coefficient == 0.05
        assert model.wall_vents[0].flow_coefficient == 0.3

    @pytest.mark.parametrize(
        "vent",
        [
            "TYPE = 'WALL' BOTTOM = 0 HEIGHT = 2 WIDTH = 1 FACE = 'FRONT' OFFSET = 1",
            "TYPE = 'CEILING' AREA = 1 SHAPE = 'ROUND' OFFSETS = 1, 1",
            "TYPE = 'MECHANICAL' AREAS = 1, 1 HEIGHTS = 2, 2 FLOW = 1",
        ],
        ids=["wall", "ceiling", "mechanical"],
    )
    def test_vent_without_criterion_round_trip(self, tmp_path: Path, vent: str):
        """Test that T and F are kept when CRITERION is missing."""
        source = tmp_path / "source.in"
        source.write_text(
            "&HEAD VERSION = 7700, TITLE = 'Test' /\n"
            "&COMP ID = 'R1' DEPTH = 4 HEIGHT = 3 WIDTH = 4 ORIGIN = 0, 0, 0 /\n"
            f"&VENT ID = 'V1' COMP_IDS = 'R1', 'OUTSIDE' {vent} T = 0, 30 F = 1, 0 /\n"
        )
        saved = tmp_path / "saved.in"
        parse_cfast_file(source, saved).save()

        assert "CRITERION = 'TIME' T = 0, 30 F = 1, 0" in saved.read_text()

    def test_vent_single_point_round_trip(self, tmp_path: Path):
        """Test that a constant opening given by a single T and F is kept."""
        source = tmp_path / "source.in"
        source.write_text(
            "&HEAD VERSION = 7700, TITLE = 'Test' /\n"
            "&COMP ID = 'R1' DEPTH = 4 HEIGHT = 3 WIDTH = 4 ORIGIN = 0, 0, 0 /\n"
            "&VENT TYPE = 'WALL' ID = 'V1' COMP_IDS = 'R1', 'OUTSIDE' BOTTOM = 0"
            " HEIGHT = 2 WIDTH = 1 FACE = 'FRONT' OFFSET = 1 T = 0 F = 0.5 /\n"
        )
        saved = tmp_path / "saved.in"
        parse_cfast_file(source, saved).save()

        assert "T = 0 F = 0.5" in saved.read_text()

    def test_target_depth_defaults_round_trip(self, tmp_path: Path):
        """Test that a missing TEMPERATURE_DEPTH or DEPTH_UNITS gets the CFAST default."""
        source = tmp_path / "source.in"
        source.write_text(
            "&HEAD VERSION = 7700, TITLE = 'Test' /\n"
            "&MATL ID = 'M1' MATERIAL = 'M1' CONDUCTIVITY = 0.16 DENSITY = 790"
            " SPECIFIC_HEAT = 0.9 THICKNESS = 0.016 EMISSIVITY = 0.9 /\n"
            "&COMP ID = 'R1' DEPTH = 4 HEIGHT = 3 WIDTH = 4 ORIGIN = 0, 0, 0 /\n"
            "&DEVC ID = 'T1' COMP_ID = 'R1' LOCATION = 1, 1, 1 TYPE = 'PLATE'"
            " MATL_ID = 'M1' NORMAL = 0, 0, 1 TEMPERATURE_DEPTH = 0.5 /\n"
            "&DEVC ID = 'T2' COMP_ID = 'R1' LOCATION = 1, 1, 1 TYPE = 'PLATE'"
            " MATL_ID = 'M1' NORMAL = 0, 0, 1 /\n"
        )
        saved = tmp_path / "saved.in"
        parse_cfast_file(source, saved).save()

        content = saved.read_text()
        assert content.count("TEMPERATURE_DEPTH = 0.5 DEPTH_UNITS = 'FRACTION'") == 2

    # remove this test and the "DISTANCE" case in the parser once NIST fixes it
    def test_target_depth_units_distance(self, tmp_path: Path):
        """Test that DEPTH_UNITS = 'DISTANCE' is read as meters, as CFAST does."""
        source = tmp_path / "source.in"
        source.write_text(
            "&HEAD VERSION = 7700, TITLE = 'Test' /\n"
            "&MATL ID = 'M1' MATERIAL = 'M1' CONDUCTIVITY = 0.16 DENSITY = 790"
            " SPECIFIC_HEAT = 0.9 THICKNESS = 0.016 EMISSIVITY = 0.9 /\n"
            "&COMP ID = 'R1' DEPTH = 4 HEIGHT = 3 WIDTH = 4 ORIGIN = 0, 0, 0 /\n"
            "&DEVC ID = 'T1' COMP_ID = 'R1' LOCATION = 1, 1, 1 TYPE = 'PLATE'"
            " MATL_ID = 'M1' NORMAL = 0, 0, 1 TEMPERATURE_DEPTH = 0.01"
            " DEPTH_UNITS = 'DISTANCE' /\n"
        )

        assert parse_cfast_file(source).devices[0].depth_units == "M"

    def test_missing_keys_get_cfast_defaults(self, tmp_path: Path):
        """Test that the keys missing from real files get the CFAST default values."""
        source = tmp_path / "source.in"
        source.write_text(
            "&HEAD VERSION = 7700, TITLE = 'Test' /\n"
            "&MATL ID = 'M1' CONDUCTIVITY = 0.16 DENSITY = 790 SPECIFIC_HEAT = 0.9"
            " THICKNESS = 0.016 EMISSIVITY = 0.9 /\n"
            "&COMP ID = 'R1' DEPTH = 4 HEIGHT = 3 WIDTH = 4 ORIGIN = 0, 0, 0 /\n"
            "&VENT TYPE = 'WALL' ID = 'V1' COMP_IDS = 'R1', 'OUTSIDE' BOTTOM = 0"
            " HEIGHT = 2 WIDTH = 1 FACE = 'FRONT' /\n"
            "&FIRE ID = 'F1' COMP_ID = 'R1' FIRE_ID = 'WOOD' LOCATION = 1, 1 /\n"
            "&CHEM ID = 'WOOD' CARBON = 1 HYDROGEN = 4 HEAT_OF_COMBUSTION = 50000"
            " RADIATIVE_FRACTION = 0.35 /\n"
            "&TABL ID = 'WOOD' LABELS = 'TIME', 'HRR', 'HEIGHT', 'AREA', 'CO_YIELD',"
            " 'SOOT_YIELD', 'HCN_YIELD', 'HCL_YIELD', 'TRACE_YIELD' /\n"
            "&TABL ID = 'WOOD' DATA = 0, 100, 0, 0.1, 0, 0, 0, 0, 0 /\n"
        )
        saved = tmp_path / "saved.in"
        parse_cfast_file(source, saved).save()

        content = saved.read_text()
        for expected in (
            "MATERIAL = 'NULL'",
            "OFFSET = 0.0",
            "CHLORINE = 0.0",
            "NITROGEN = 0.0",
            "OXYGEN = 0.0",
        ):
            assert expected in content

    FIRE_FILE = (
        "&HEAD VERSION = 7700, TITLE = 'Test' /\n"
        "&COMP ID = 'R1' DEPTH = 4 HEIGHT = 3 WIDTH = 4 ORIGIN = 0, 0, 0 /\n"
        "&FIRE ID = 'F1' COMP_ID = 'R1' FIRE_ID = 'WOOD' LOCATION = 1, 1 /\n"
        "&CHEM ID = 'WOOD' CARBON = 1 HYDROGEN = 4 HEAT_OF_COMBUSTION = 50000"
        " RADIATIVE_FRACTION = 0.35 /\n"
        "&TABL ID = 'WOOD' LABELS = 'TIME', 'HRR' /\n"
        "&TABL ID = 'WOOD' DATA = 0, 100 /\n"
    )

    @pytest.mark.parametrize("label", ["HRR ", "hrr"])
    def test_table_unknown_label(self, tmp_path: Path, label: str):
        """Test that a misspelled label is refused, its column would be lost."""
        source = tmp_path / "source.in"
        source.write_text(self.FIRE_FILE.replace("'HRR'", f"'{label}'"))

        with pytest.raises(
            ValueError, match=f"TABL 'WOOD': unknown LABELS .*'{label}'"
        ):
            parse_cfast_file(source)

    def test_table_without_chemistry(self, tmp_path: Path):
        """Test that a &TABL row with a misspelled ID is refused, not lost."""
        source = tmp_path / "source.in"
        source.write_text(self.FIRE_FILE + "&TABL ID = 'WOOD ' DATA = 60, 200 /\n")

        with pytest.raises(ValueError, match="TABL 'WOOD ': no &CHEM"):
            parse_cfast_file(source)

    @pytest.mark.parametrize("block", ["CHEM", "TABL"])
    def test_fire_without_definition(self, tmp_path: Path, block: str):
        """Test that a fire without &CHEM or &TABL is refused, not invented."""
        source = tmp_path / "source.in"
        source.write_text(
            self.FIRE_FILE.replace(f"&{block} ID = 'WOOD'", f"&{block} ID = 'PINE'")
        )

        with pytest.raises(ValueError, match=f"Fire 'F1': no &{block} .*'WOOD'"):
            parse_cfast_file(source)

    def test_text_outside_blocks(self, tmp_path: Path):
        """Test that text between two blocks does not hide the next block."""
        source = tmp_path / "source.in"
        source.write_text(
            '&HEAD VERSION = 7700, TITLE = "Bob\'s house 1/2" /\n'
            "Room 1's door\n"
            "&COMP ID = 'R1' ! Bob's room / office\n"
            "  DEPTH = 4 HEIGHT = 3 WIDTH = 4 ORIGIN = 0, 0, 0 /\n"
            "&comp ID = 'R2' /\n"
            "\t&COMP ID = 'R3' /\n"
            "---- Vents ----\n"
            "&VENT TYPE = 'WALL' ID = 'V1' COMP_IDS = 'R1', 'OUTSIDE' BOTTOM = 0"
            " HEIGHT = 2 WIDTH = 1 FACE = 'FRONT' /\n"
        )

        model = parse_cfast_file(source)
        assert model.simulation_environment.title == "Bob's house 1/2"
        assert len(model.compartments) == 1
        assert len(model.wall_vents) == 1

    def test_truncated_file(self, tmp_path: Path):
        """Test that a file cut in its last block is refused, the block is not lost."""
        source = tmp_path / "source.in"
        source.write_text(self.FIRE_FILE + "&VENT TYPE = 'WALL' ID = 'V1'\n")

        with pytest.raises(ValueError, match="Failed to parse CFAST file"):
            parse_cfast_file(source)

    def test_target_blank_material(self, tmp_path: Path):
        """Test that MATL_ID = '' is read as the built-in material of CFAST."""
        source = tmp_path / "source.in"
        source.write_text(
            "&HEAD VERSION = 7700, TITLE = 'Test' /\n"
            "&COMP ID = 'R1' DEPTH = 4 HEIGHT = 3 WIDTH = 4 ORIGIN = 0, 0, 0 /\n"
            "&DEVC ID = 'T1' COMP_ID = 'R1' LOCATION = 1, 1, 1 TYPE = 'PLATE'"
            " MATL_ID = '' NORMAL = 0, 0, 1 /\n"
        )

        assert parse_cfast_file(source).devices[0].material_id == "DEFAULT"

    def test_windows_1252_file(self, tmp_path: Path):
        """Test that a file saved by a Windows editor with an accent can be read."""
        source = tmp_path / "source.in"
        source.write_text(
            "&HEAD VERSION = 7700, TITLE = 'Pièce' /\n"
            "&COMP ID = 'R1' DEPTH = 4 HEIGHT = 3 WIDTH = 4 ORIGIN = 0, 0, 0 /\n",
            encoding="cp1252",
        )

        assert parse_cfast_file(source).simulation_environment.title == "Pièce"

    def test_unknown_encoding(self, tmp_path: Path):
        """Test that a file that is neither UTF-8 nor Windows-1252 is refused."""
        source = tmp_path / "source.in"
        source.write_bytes(b"&HEAD VERSION = 7700, TITLE = '\x81' /\n")

        with pytest.raises(ValueError, match="Unknown encoding .* UTF-8"):
            parse_cfast_file(source)

    def test_parse_cfast_file_success(self):
        """Test successful parsing using convenience function."""
        content = """&HEAD VERSION = 7600, TITLE = 'Test Simulation' /
                     &TIME SIMULATION = 900 /
                     &COMP ID = 'Room1', DEPTH = 5, HEIGHT = 3, WIDTH = 4, ORIGIN = 0, 0, 0 /
                     &TAIL /"""

        with tempfile.NamedTemporaryFile(mode="w", suffix=".in", delete=False) as f:
            f.write(content)
            temp_file = f.name

        try:
            model = parse_cfast_file(temp_file)

            assert model.simulation_environment.title == "Test Simulation"
            assert len(model.compartments) == 1
            assert model.compartments[0].id == "Room1"
        finally:
            os.unlink(temp_file)

    def test_ceiling_leak_round_trip(self, tmp_path: Path):
        """Test that the three LEAK_AREA_RATIO values of CFAST 8 are kept."""
        source = tmp_path / "source.in"
        source.write_text(
            "&HEAD VERSION = 7700, TITLE = 'Test' /\n"
            "&COMP ID = 'R1' DEPTH = 4 HEIGHT = 3 WIDTH = 4 ORIGIN = 0, 0, 0"
            " LEAK_AREA_RATIO = 0, 0.001, 0.002 /\n"
        )
        saved = tmp_path / "saved.in"
        parse_cfast_file(source, saved).save()

        compartment = parse_cfast_file(saved).compartments[0]
        assert compartment.leak_area_ratio == (0, 0.001, 0.002)

    def test_parse_cfast_file_not_found(self):
        """Test parsing non-existent file with convenience function."""
        with pytest.raises(FileNotFoundError):
            parse_cfast_file("nonexistent.in")

    def test_parse_cfast_file_with_path_object(self):
        """Test parsing with Path object."""
        content = """&HEAD VERSION = 7600, TITLE = 'Path Test' /
                     &TIME SIMULATION = 600 /
                     &COMP ID = 'Room1', DEPTH = 3, HEIGHT = 3, WIDTH = 3, ORIGIN = 0, 0, 0 /
                     &TAIL /"""

        with tempfile.NamedTemporaryFile(mode="w", suffix=".in", delete=False) as f:
            f.write(content)
            temp_file = Path(f.name)

        try:
            model = parse_cfast_file(temp_file)

            assert model.simulation_environment.title == "Path Test"
            assert model.simulation_environment.time_simulation == 600
        finally:
            os.unlink(temp_file)


class TestSharedFireDefinitionRegression:
    """Regression test for issue #136: &FIRE records sharing a FIRE_ID."""

    def test_shared_fire_id_round_trip(self, tmp_path):
        """Fires sharing a FIRE_ID are all kept; the definition is saved once."""
        content = """\
&HEAD TITLE = 'Shared fire definition' /
&TIME SIMULATION = 300 /
&COMP ID = 'Room', DEPTH = 5, HEIGHT = 3, WIDTH = 4, ORIGIN = 0, 0, 0 /
&FIRE ID = 'burner1', COMP_ID = 'Room', FIRE_ID = 'shared', LOCATION = 5.45, 2.15 /
&FIRE ID = 'burner2', COMP_ID = 'Room', FIRE_ID = 'shared', LOCATION = 4.25, 2.15 /
&CHEM ID = 'shared' CARBON = 1 HYDROGEN = 4 OXYGEN = 0 NITROGEN = 0 CHLORINE = 0
    HEAT_OF_COMBUSTION = 50000 RADIATIVE_FRACTION = 0.25 /
&TABL ID = 'shared' LABELS = 'TIME', 'HRR', 'HEIGHT', 'AREA', 'CO_YIELD',
    'SOOT_YIELD', 'HCN_YIELD', 'HCL_YIELD', 'TRACE_YIELD' /
&TABL ID = 'shared' DATA = 0, 0, 0.5, 0.36, 0, 0.001, 0, 0, 0 /
&TABL ID = 'shared' DATA = 30, 100, 0.5, 0.36, 0, 0.001, 0, 0, 0 /
&TAIL /"""
        in_file = tmp_path / "shared_fires.in"
        in_file.write_text(content)

        model = parse_cfast_file(in_file)

        assert {fire.id for fire in model.fires} == {"burner1", "burner2"}
        burner1, burner2 = model.fires
        assert burner1.location == (5.45, 2.15)
        assert burner2.location == (4.25, 2.15)
        assert burner1.definition is burner2.definition
        assert burner1.radiative_fraction == 0.25
        assert burner1.data_table == [
            [0, 0, 0.5, 0.36, 0, 0.001, 0, 0, 0],
            [30, 100, 0.5, 0.36, 0, 0.001, 0, 0, 0],
        ]

        saved = Path(model.save(str(tmp_path / "roundtrip.in"))).read_text()
        assert saved.count("&FIRE ") == 2
        assert saved.count("&CHEM ") == 1
        assert saved.count("DATA =") == 2


class TestLabelDrivenTableParsing:
    """&TABL columns are matched by their LABELS, as CFAST does."""

    @staticmethod
    def _parser_with_fire(fire_id: str) -> CFASTParser:
        parser = CFASTParser()
        parser._parse_fire_block(
            {"ID": "f1", "COMP_ID": "R", "FIRE_ID": fire_id, "LOCATION": [1, 1]}
        )
        parser._parse_chemistry_block(
            {
                "ID": fire_id,
                "CARBON": 1,
                "HYDROGEN": 4,
                "OXYGEN": 0,
                "NITROGEN": 0,
                "CHLORINE": 0,
                "HEAT_OF_COMBUSTION": 50000,
                "RADIATIVE_FRACTION": 0.35,
            }
        )
        return parser

    def test_8_column_table_without_hcl_yield(self, tmp_path):
        """8-column tables without HCL_YIELD parse into the 9-column layout."""
        content = """\
&HEAD TITLE = '8-column table test' /
&TIME SIMULATION = 300 /
&COMP ID = 'Room', DEPTH = 5, HEIGHT = 3, WIDTH = 4, ORIGIN = 0, 0, 0 /
&FIRE ID = 'f1', COMP_ID = 'Room', FIRE_ID = 'fuel', LOCATION = 1, 1 /
&CHEM ID = 'fuel' CARBON = 1 HYDROGEN = 4 OXYGEN = 0 NITROGEN = 0 CHLORINE = 0
    HEAT_OF_COMBUSTION = 50000 RADIATIVE_FRACTION = 0.35 /
&TABL ID = 'fuel' LABELS = 'TIME', 'HRR', 'HEIGHT', 'AREA', 'CO_YIELD',
    'SOOT_YIELD', 'HCN_YIELD', 'TRACE_YIELD' /
&TABL ID = 'fuel' DATA = 0, 0, 0.5, 0.1, 0.01, 0.02, 0, 0 /
&TABL ID = 'fuel' DATA = 60, 100, 0.5, 0.5, 0.01, 0.02, 0, 0.003 /
&TAIL /"""
        in_file = tmp_path / "eight_columns.in"
        in_file.write_text(content)

        model = parse_cfast_file(in_file)

        assert model.fires[0].data_table == [
            [0, 0, 0.5, 0.1, 0.01, 0.02, 0, 0, 0],
            [60, 100, 0.5, 0.5, 0.01, 0.02, 0, 0, 0.003],
        ]

    def test_reordered_labels(self):
        """Reordered and partial labels are mapped by name."""
        parser = self._parser_with_fire("x")
        parser._parse_table_block(
            {
                "ID": "x",
                "LABELS": ["AREA", "HRR", "TIME", "CO_YIELD", "SOOT_YIELD"],
            }
        )
        parser._parse_table_block({"ID": "x", "DATA": [0.1, 500, 10, 0.01, 0.02]})
        parser._finalize_fire_parsing()

        # Missing HEIGHT, HCN_YIELD, HCL_YIELD and TRACE_YIELD are filled with 0.0
        assert parser.fires[0].data_table == [[10, 500, 0, 0.1, 0.01, 0.02, 0, 0, 0]]

    def test_no_labels_row_backward_compat(self):
        """Without a LABELS row, DATA columns are read in the 9-column order."""
        parser = self._parser_with_fire("z")
        parser._parse_table_block(
            {"ID": "z", "DATA": [0, 100, 0.5, 0.36, 0, 0, 0, 0, 0]}
        )
        parser._finalize_fire_parsing()

        assert parser.fires[0].data_table == [[0, 100, 0.5, 0.36, 0, 0, 0, 0, 0]]
