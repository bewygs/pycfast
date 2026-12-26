from __future__ import annotations

import numpy as np
import pytest

from pycfast.simulation_environment import SimulationEnvironment

"""
Tests for the SimulationEnvironment class.
"""


class TestSimulationEnvironment:
    """Test class for SimulationEnvironment."""

    def test_init_basic(self):
        """Test basic initialization with required parameters."""
        sim_env = SimulationEnvironment(title="Test Simulation")
        assert sim_env.title == "Test Simulation"
        assert sim_env.time_simulation == 900
        assert sim_env.print == 60
        assert sim_env.smokeview == 15
        assert sim_env.spreadsheet == 15
        assert sim_env.init_pressure == 101325
        assert sim_env.relative_humidity == 50
        assert sim_env.interior_temperature == 20
        assert sim_env.exterior_temperature == 20
        assert sim_env.adiabatic is None
        assert sim_env.max_time_step is None
        assert sim_env.lower_oxygen_limit is None
        assert sim_env.extra_custom is None

    def test_init_with_all_parameters(self):
        """Test initialization with all parameters."""
        sim_env = SimulationEnvironment(
            title="Complete Simulation",
            time_simulation=1800,
            print=10,
            smokeview=5,
            spreadsheet=5,
            init_pressure=101000,
            relative_humidity=60,
            interior_temperature=25,
            exterior_temperature=15,
            adiabatic=True,
            max_time_step=1.0,
            lower_oxygen_limit=0.12,
            extra_custom="&DIAG RADIATIVE_INCIDENT_FLUX = 1 /",
        )
        assert sim_env.title == "Complete Simulation"
        assert sim_env.time_simulation == 1800
        assert sim_env.print == 10
        assert sim_env.smokeview == 5
        assert sim_env.spreadsheet == 5
        assert sim_env.init_pressure == 101000
        assert sim_env.relative_humidity == 60
        assert sim_env.interior_temperature == 25
        assert sim_env.exterior_temperature == 15
        assert sim_env.adiabatic is True
        assert sim_env.max_time_step == 1.0
        assert sim_env.lower_oxygen_limit == 0.12
        assert sim_env.extra_custom == "&DIAG RADIATIVE_INCIDENT_FLUX = 1 /"

    def test_to_input_string_basic(self):
        """Test basic input string generation."""
        sim_env = SimulationEnvironment(
            title="Test Simulation",
            time_simulation=1800,
            print=30,
            smokeview=10,
            spreadsheet=10,
        )
        result = sim_env.to_input_string()

        assert "&HEAD VERSION = 7700 TITLE = 'Test Simulation' /\n" in result
        assert (
            "&TIME SIMULATION = 1800 PRINT = 30 SMOKEVIEW = 10 SPREADSHEET = 10 /\n"
            in result
        )
        assert (
            "&INIT PRESSURE = 101325 RELATIVE_HUMIDITY = 50 INTERIOR_TEMPERATURE = 20 EXTERIOR_TEMPERATURE = 20 /\n"
            in result
        )
        assert "!! Scenario Configuration" in result

    def test_to_input_string_with_custom_init_conditions(self):
        """Test input string generation with custom initial conditions."""
        sim_env = SimulationEnvironment(
            title="Custom Conditions",
            time_simulation=600,
            print=5,
            smokeview=1,
            spreadsheet=1,
            init_pressure=102000,
            relative_humidity=70,
            interior_temperature=30,
            exterior_temperature=10,
        )
        result = sim_env.to_input_string()

        assert (
            "&INIT PRESSURE = 102000 RELATIVE_HUMIDITY = 70 INTERIOR_TEMPERATURE = 30 EXTERIOR_TEMPERATURE = 10 /\n"
            in result
        )

    def test_to_input_string_structure(self):
        """Test the overall structure of the input string."""
        sim_env = SimulationEnvironment(title="Structure Test", time_simulation=300)
        lines = sim_env.to_input_string().strip().split("\n")

        assert lines[0].startswith("&HEAD")
        assert "!! Scenario Configuration" in lines[2]
        assert lines[3].startswith("&TIME")
        assert lines[4].startswith("&INIT")

    def test_to_input_string_version_number(self):
        """Test that the correct CFAST version is specified."""
        sim_env = SimulationEnvironment(title="Version Test", time_simulation=300)
        assert "VERSION = 7700" in sim_env.to_input_string()

    def test_to_input_string_title_with_special_characters(self):
        """Test input string generation with special characters in title."""
        sim_env = SimulationEnvironment(
            title="Test-123 (Version A)", time_simulation=300
        )
        assert "TITLE = 'Test-123 (Version A)'" in sim_env.to_input_string()

    def test_to_input_string_zero_output_intervals(self):
        """Test that zero output intervals are written (disable output)."""
        sim_env = SimulationEnvironment(
            title="Zero Outputs",
            time_simulation=300,
            print=0,
            smokeview=0,
            spreadsheet=0,
        )
        result = sim_env.to_input_string()

        assert "PRINT = 0" in result
        assert "SMOKEVIEW = 0" in result
        assert "SPREADSHEET = 0" in result

    @pytest.mark.parametrize(
        ("misc_kwargs", "expected_token"),
        [
            pytest.param(
                {"adiabatic": True}, "ADIABATIC = .TRUE.", id="adiabatic-true"
            ),
            pytest.param(
                {"adiabatic": False}, "ADIABATIC = .FALSE.", id="adiabatic-false"
            ),
            pytest.param(
                {"max_time_step": 0.5}, "MAX_TIME_STEP = 0.5", id="max-time-step"
            ),
            pytest.param(
                {"lower_oxygen_limit": 0.1},
                "LOWER_OXYGEN_LIMIT = 0.1",
                id="lower-oxygen-limit",
            ),
            pytest.param(
                {"lower_oxygen_limit": 0.0},
                "LOWER_OXYGEN_LIMIT = 0.0",
                id="lower-oxygen-limit-zero",
            ),
            pytest.param(
                {"max_iteration": 500}, "MAX_ITERATION = 500", id="max-iteration"
            ),
            pytest.param(
                {"specific_extinction": (8000, 4000)},
                "SPECIFIC_EXTINCTION = 8000, 4000",
                id="specific-extinction",
            ),
        ],
    )
    def test_to_input_string_misc_single_option(
        self, misc_kwargs: dict, expected_token: str
    ):
        """Test input string generation with individual MISC parameters."""
        sim_env = SimulationEnvironment(
            title="MISC Test",
            time_simulation=300,
            **misc_kwargs,  # type: ignore[arg-type]
        )
        result = sim_env.to_input_string()
        assert "&MISC" in result
        assert expected_token in result

    def test_to_input_string_misc_all_options(self):
        """Test input string generation with all MISC parameters."""
        sim_env = SimulationEnvironment(
            title="All MISC Options",
            time_simulation=300,
            adiabatic=True,
            max_time_step=1.0,
            lower_oxygen_limit=0.125,
        )
        assert (
            "&MISC ADIABATIC = .TRUE. MAX_TIME_STEP = 1.0 LOWER_OXYGEN_LIMIT = 0.125 /\n"
            in sim_env.to_input_string()
        )

    def test_to_input_string_no_misc_when_not_needed(self):
        """Test that the MISC section is absent when no MISC params are set."""
        sim_env = SimulationEnvironment(title="No MISC Test", time_simulation=300)
        assert "&MISC" not in sim_env.to_input_string()

    def test_to_input_string_with_extra_custom(self):
        """Test input string generation with extra custom parameters."""
        sim_env = SimulationEnvironment(
            title="Custom Extra",
            time_simulation=300,
            extra_custom="&DIAG RADIATIVE_INCIDENT_FLUX = 1 /\n&DIAG ADIABATIC_TARGET_VERIFICATION = 'ON' /",
        )
        assert (
            "&DIAG RADIATIVE_INCIDENT_FLUX = 1 /\n&DIAG ADIABATIC_TARGET_VERIFICATION = 'ON' /"
            in sim_env.to_input_string()
        )

    @pytest.mark.parametrize(
        ("kwargs", "match"),
        [
            pytest.param({"title": 123}, "title must be a str", id="title-not-str"),
            pytest.param(
                {"time_simulation": "900"},
                "time_simulation must be a number",
                id="time-str",
            ),
            pytest.param(
                {"smokeview": True}, "smokeview must be a number", id="smokeview-bool"
            ),
            pytest.param(
                {"print": np.True_}, "print must be a number", id="print-numpy-bool"
            ),
            pytest.param(
                {"max_iteration": True},
                "max_iteration must be an int",
                id="max-iteration-bool",
            ),
            pytest.param(
                {"spreadsheet": "10"},
                "spreadsheet must be a number",
                id="spreadsheet-str",
            ),
            pytest.param(
                {"init_pressure": "101325"},
                "init_pressure must be a number",
                id="pressure-str",
            ),
            pytest.param(
                {"interior_temperature": "20"},
                "interior_temperature must be a number",
                id="temp-str",
            ),
            pytest.param(
                {"max_time_step": "0.1"},
                "max_time_step must be a number",
                id="max-step-str",
            ),
            pytest.param(
                {"adiabatic": 1}, "adiabatic must be a bool", id="adiabatic-int"
            ),
            pytest.param(
                {"max_iteration": 100.0},
                "max_iteration must be an int",
                id="max-iteration-float",
            ),
            pytest.param(
                {"specific_extinction": 8700},
                "specific_extinction must be a sequence of numbers",
                id="extinction-scalar",
            ),
            pytest.param(
                {"specific_extinction": ("8700", "4400")},
                "specific_extinction must be a sequence of numbers",
                id="extinction-str",
            ),
        ],
    )
    def test_init_type_errors(self, kwargs: dict, match: str):
        """Test that incorrect types raise TypeError."""
        base = {"title": "Test"} if "title" not in kwargs else {}
        with pytest.raises(TypeError, match=match):
            SimulationEnvironment(**base, **kwargs)  # type: ignore[arg-type]

    @pytest.mark.parametrize(
        ("kwargs", "expected"),
        [
            ({"time_simulation": np.int64(60)}, "SIMULATION = 60"),
            ({"print": np.float32(0.1)}, "PRINT = 0.1"),
            ({"spreadsheet": 7.5}, "SPREADSHEET = 7.5"),
            ({"max_iteration": np.int64(100)}, "MAX_ITERATION = 100"),
            ({"init_pressure": np.float32(1e5)}, "PRESSURE = 100000.0"),
            (
                {"specific_extinction": np.array([8700.0, 4400.0], dtype=np.float32)},
                "SPECIFIC_EXTINCTION = 8700.0, 4400.0",
            ),
        ],
    )
    def test_float_and_numpy_values(self, kwargs: dict, expected: str):
        """Test that float and NumPy values are accepted and written unchanged."""
        sim_env = SimulationEnvironment(title="Test", **kwargs)
        assert f"{expected} " in sim_env.to_input_string()

    def test_init_time_simulation_truncated_by_cfast(self):
        """Test that a time_simulation that CFAST truncates raises a warning."""
        with pytest.warns(UserWarning, match="CFAST truncates it to 60 s"):
            sim_env = SimulationEnvironment(title="Test", time_simulation=60.7)
        assert "SIMULATION = 60.7 " in sim_env.to_input_string()

    @pytest.mark.parametrize("value", [float("nan"), float("inf")])
    @pytest.mark.parametrize("param", ["time_simulation", "print"])
    def test_init_time_not_finite(self, param: str, value: float):
        """Test that NaN and infinite times raise ValueError."""
        with pytest.raises(ValueError, match=f"{param} must be .* finite"):
            SimulationEnvironment(title="Test", **{param: value})  # type: ignore[arg-type]

    @pytest.mark.parametrize(
        "value", [0, -1, -100], ids=["zero", "minus-one", "large-negative"]
    )
    def test_init_time_simulation_non_positive(self, value: int):
        """Test that non-positive time_simulation raises ValueError."""
        with pytest.raises(ValueError, match="time_simulation must be positive"):
            SimulationEnvironment(title="Test", time_simulation=value)

    @pytest.mark.parametrize("param", ["print", "smokeview", "spreadsheet"])
    def test_init_output_interval_negative(self, param: str):
        """Test that negative output intervals raise ValueError."""
        with pytest.raises(ValueError, match=f"{param} must be >= 0"):
            SimulationEnvironment(title="Test", **{param: -1})  # type: ignore[arg-type]

    @pytest.mark.parametrize("value", [0, -1.0])
    def test_init_init_pressure_non_positive(self, value: float):
        """Test that non-positive init_pressure raises ValueError."""
        with pytest.raises(ValueError, match="init_pressure must be positive"):
            SimulationEnvironment(title="Test", init_pressure=value)

    @pytest.mark.parametrize("value", [0.0, -0.001])
    def test_init_max_time_step_non_positive(self, value: float):
        """Test that non-positive max_time_step raises ValueError."""
        with pytest.raises(ValueError, match="max_time_step must be positive"):
            SimulationEnvironment(title="Test", max_time_step=value)

    def test_init_specific_extinction_wrong_length(self):
        """Test that specific_extinction without exactly 2 values raises ValueError."""
        with pytest.raises(ValueError, match="must contain exactly 2 values"):
            SimulationEnvironment(title="Test", specific_extinction=(8700.0,))

    def test_init_long_title_warning(self):
        """Test that a warning is raised for titles over 128 characters."""
        with pytest.warns(
            UserWarning, match="CFAST truncates titles to 128 characters"
        ):
            sim_env = SimulationEnvironment(title="A" * 129, time_simulation=300)
        assert len(sim_env.title) == 129

    def test_init_title_at_limit_no_warning(self):
        """Test that a 128-character title does not trigger a warning."""
        sim_env = SimulationEnvironment(title="A" * 128, time_simulation=300)
        assert len(sim_env.title) == 128

    def test_init_relative_humidity_out_of_range_warning(self):
        """Test that a warning is raised for relative_humidity outside [0, 100]."""
        with pytest.warns(UserWarning, match="relative_humidity.*is outside"):
            SimulationEnvironment(title="Test", relative_humidity=110)

    @pytest.mark.parametrize(
        "param", ["interior_o2_mass_fraction", "exterior_o2_mass_fraction"]
    )
    def test_o2_mass_fraction(self, param: str):
        """Test that an O2 mass fraction is written only when set, within [0, 1]."""
        sim_env = SimulationEnvironment(title="Test")
        assert "O2_MASS_FRACTION" not in sim_env.to_input_string()

        setattr(sim_env, param, 0.18)
        assert f" {param.upper()} = 0.18 /" in sim_env.to_input_string()

        for value in (-0.01, 23):
            with pytest.raises(ValueError, match=f"{param} must be between 0 and 1"):
                SimulationEnvironment(title="Test", **{param: value})

    @pytest.mark.parametrize("value", [-0.01, 0.24, 15.0])
    def test_init_lower_oxygen_limit_out_of_range(self, value: float):
        """Test that lower_oxygen_limit outside [0, 0.23] raises ValueError."""
        with pytest.raises(ValueError, match="lower_oxygen_limit must be"):
            SimulationEnvironment(title="Test", lower_oxygen_limit=value)

    @pytest.mark.parametrize("param", ["interior_temperature", "exterior_temperature"])
    def test_init_temperature_below_zero_warning(self, param: str):
        """Test that a warning is raised for temperatures below 0 °C."""
        with pytest.warns(UserWarning, match="is below 0 °C"):
            SimulationEnvironment(title="Test", **{param: -1.0})  # type: ignore[arg-type]

    def test_repr(self):
        """Test __repr__ method."""
        sim_env = SimulationEnvironment(
            title="Fire Test Simulation",
            time_simulation=1800,
            print=30,
            smokeview=10,
            init_pressure=101000,
            relative_humidity=65,
            interior_temperature=22,
            exterior_temperature=18,
        )
        repr_str = repr(sim_env)
        assert "SimulationEnvironment(" in repr_str
        assert "title='Fire Test Simulation'" in repr_str
        assert "time_simulation=1800" in repr_str
        assert "print=30" in repr_str
        assert "smokeview=10" in repr_str

    def test_str(self):
        """Test __str__ method."""
        sim_env = SimulationEnvironment(
            title="Building Fire Simulation",
            time_simulation=2400,
            interior_temperature=20,
            exterior_temperature=15,
        )
        str_repr = str(sim_env)
        assert "Simulation Environment 'Building Fire Simulation'" in str_repr
        assert "duration=2400s" in str_repr
        assert "temp_in=20°C" in str_repr
        assert "temp_out=15°C" in str_repr

    def test_setattr_updates_attributes(self):
        """Test that attribute assignment updates the instance."""
        sim_env = SimulationEnvironment(title="Test")
        sim_env.title = "New Title"
        assert sim_env.title == "New Title"
        sim_env.time_simulation = 2400
        assert sim_env.time_simulation == 2400
        sim_env.print = 30
        assert sim_env.print == 30
        sim_env.smokeview = 5
        assert sim_env.smokeview == 5
        sim_env.spreadsheet = 10
        assert sim_env.spreadsheet == 10
        sim_env.init_pressure = 102000
        assert sim_env.init_pressure == 102000
        sim_env.relative_humidity = 70
        assert sim_env.relative_humidity == 70
        sim_env.interior_temperature = 30
        assert sim_env.interior_temperature == 30
        sim_env.exterior_temperature = 5
        assert sim_env.exterior_temperature == 5
        sim_env.adiabatic = True
        assert sim_env.adiabatic is True
        sim_env.max_time_step = 0.5
        assert sim_env.max_time_step == 0.5
        sim_env.lower_oxygen_limit = 0.16
        assert sim_env.lower_oxygen_limit == 0.16
        sim_env.extra_custom = "&DIAG ADIABATIC_TARGET_VERIFICATION = 'ON' /"
        assert sim_env.extra_custom == "&DIAG ADIABATIC_TARGET_VERIFICATION = 'ON' /"
