"""
Simulation Environment module for CFAST simulations.

This module provides the SimulationEnvironment class for defining the initial
conditions and simulation time for the CFAST input file.
"""

from __future__ import annotations

import math
import warnings

from ._base_component import CFASTComponent
from .utils.namelist import INT_TYPES, NUMBER_TYPES, NamelistRecord


class SimulationEnvironment(CFASTComponent):
    """
    Defines the initial conditions and simulation time for the CFAST input file.

    The Environment page defines the simulation environment, including version and title
    information, simulation times, ambient conditions, and miscellaneous global parameters.
    Ambient conditions define the environment at which the scenario begins. Initial pressures
    in a structure are calculated based on NOAA/NASA tables. It is convenient to choose the
    base of a structure to be at zero height and then reference the height of the structure
    with respect to that height.

    Parameters
    ----------
    title : str
        The first thing to do when setting up an input file is to give the simulation
        a title. The title is optional and may consist of letters, numbers, and/or
        symbols and may be up to 128 characters. All output files will be tagged with
        this character string.
    time_simulation : float, optional
        The length of time over which the simulation takes place. CFAST truncates it
        to whole seconds. Default units: s, default value: 900 s.
    print : float, optional
        The time interval between each printing of the output data. If equal to zero,
        no output values will appear. Default units: s, default value: 60 s.
    smokeview : float, optional
        CFAST can output a subset of the results in a format compatible with the
        visualization program Smokeview. This input defines the time interval between
        outputs of the model results in a Smokeview-compatible format. A value greater
        than zero must be used if the Smokeview output is desired. Default units: s,
        default value: 15 s.
    spreadsheet : float, optional
        CFAST can output the results of the simulation in a set of comma-delimited
        spreadsheet files. This parameter defines the time interval between these outputs.
        A value greater than zero must be used if the spreadsheet files are desired.
        Default units: s, default value: 15 s.
    init_pressure : float, optional
        Initial values for ambient atmospheric pressure inside and outside the structure
        at the station elevation. The default value is standard atmospheric pressure at
        sea level. Default units: Pa, default value: 101325 Pa.
    relative_humidity : float, optional
        The initial relative humidity in the system, only specified for the interior.
        This is converted to kilograms of water per cubic meter as an initial condition
        for both the interior and exterior of the structure. Default units: % RH,
        default value: 50 %.
    interior_temperature : float, optional
        Initial ambient temperature inside the structure at the station elevation.
        Default units: °C, default value: 20 °C.
    exterior_temperature : float, optional
        Initial ambient temperature outside the structure at the station elevation.
        Default units: °C, default value: 20 °C.
    adiabatic : bool, optional
        When this option is enabled, all of the compartment surfaces are assumed to be
        perfect insulators and the materials section of the compartments tab becomes
        grayed out. This feature is useful when designing an experiment in which it is
        safe to assume that there is no heat transfer to the walls of the compartments.
    max_time_step : float, optional
        CFAST will automatically adjust the time interval for the solution of the
        differential equation set up or down so that the simulation is as efficient as
        possible within the pre-defined error tolerances. This parameter places a maximum
        value for the equation solver and can normally be left at the default value. In
        cases (which are hopefully rare) where the model fails to converge on a solution,
        this value can be reduced which often will allow the simulation to successfully
        complete. Default units: s, default value: 2 s.
    lower_oxygen_limit : float, optional
        In the CFAST model, a limit is incorporated by limiting the burning rate as the
        oxygen level decreases until a "lower oxygen limit" (LOL) is reached. The lower
        oxygen limit is incorporated through a smooth decrease in the burning rate near
        the limit. Normally, this value would not be changed by the user. Mass fraction
        between 0 and 0.23 (ambient air), default value: 0.15.
    max_iteration : int, optional
        Maximum number of iterations for the equation solver. Once it is exceeded, CFAST
        stops the simulation without error, so the results end before
        ``time_simulation``. A negative value means no limit. Default value: -1
        (unlimited).
    specific_extinction : tuple[float, float], optional
        Specific-extinction coefficients for flaming and smoldering combustion. They
        convert the soot concentration into the optical density used for smoke
        obscuration and smoke detector activation. Format: (Flaming, Smoldering).
        Default units: m²/kg, default value: (8700, 4400) m²/kg.
    interior_o2_mass_fraction : float, optional
        Initial ambient oxygen mass fraction inside the structure, between 0 and 1.
        Requires CFAST 7.7.6 or later, older versions stop with an error when it is
        set. Default units: kg/kg, default value: 0.23 kg/kg.
    exterior_o2_mass_fraction : float, optional
        Initial ambient oxygen mass fraction outside the structure, between 0 and 1.
        Requires CFAST 7.7.6 or later, older versions stop with an error when it is
        set. Default units: kg/kg, default value: 0.23 kg/kg.

    Notes
    -----
    The equations implemented in the model are not designed to handle negative elevations
    and altitudes. Usually, the station elevation is set to zero and the pressure to
    ambient. The effect of changing these values is minor.

    Examples
    --------
    Create a simulation environment following CFAST conventions:

    >>> simulation_env = SimulationEnvironment(
    ...     title="Office Fire Simulation",
    ...     time_simulation=1800,
    ...     print=10,
    ...     smokeview=1,
    ...     spreadsheet=1
    ... )
    """

    _TUPLE_FIELDS = frozenset({"specific_extinction"})

    def __init__(
        self,
        title: str,
        time_simulation: float | None = 900,
        print: float | None = 60,
        smokeview: float | None = 15,
        spreadsheet: float | None = 15,
        init_pressure: float | None = 101325,
        relative_humidity: float | None = 50,
        interior_temperature: float | None = 20,
        exterior_temperature: float | None = 20,
        adiabatic: bool | None = None,
        max_time_step: float | None = None,  # =2 in CFAST if None
        lower_oxygen_limit: float | None = None,
        max_iteration: int | None = None,
        specific_extinction: tuple[float, float] | None = None,
        extra_custom: str | None = None,  # mainly use for DIAG section
        interior_o2_mass_fraction: float | None = None,
        exterior_o2_mass_fraction: float | None = None,
    ):
        self.title = title
        self.time_simulation = time_simulation
        self.print = print
        self.smokeview = smokeview
        self.spreadsheet = spreadsheet
        self.init_pressure = init_pressure
        self.relative_humidity = relative_humidity
        self.interior_temperature = interior_temperature
        self.exterior_temperature = exterior_temperature
        self.adiabatic = adiabatic
        self.max_time_step = max_time_step
        self.lower_oxygen_limit = lower_oxygen_limit
        self.max_iteration = max_iteration
        self.specific_extinction = specific_extinction
        self.extra_custom = extra_custom
        self.interior_o2_mass_fraction = interior_o2_mass_fraction
        self.exterior_o2_mass_fraction = exterior_o2_mass_fraction

        self._validate()
        self._initialized = True

    def _validate(self) -> None:
        """Validate the current state of the simulation environment attributes.

        Raises
        ------
        TypeError
            If any attribute has an incorrect type.
        ValueError
            If any attribute violates the constraints.

        Warns
        -----
        UserWarning
            If title exceeds 128 characters (will be truncated by CFAST),
            time_simulation is not a whole number (will be truncated by CFAST),
            relative_humidity is outside [0, 100] %,
            or an ambient temperature is below 0 °C.
        """
        if not isinstance(self.title, str):
            raise TypeError(f"title must be a str, got {type(self.title).__name__}.")

        for param, val in (
            ("time_simulation", self.time_simulation),
            ("print", self.print),
            ("smokeview", self.smokeview),
            ("spreadsheet", self.spreadsheet),
        ):
            if val is not None and (
                not isinstance(val, NUMBER_TYPES) or isinstance(val, bool)
            ):
                raise TypeError(f"{param} must be a number, got {type(val).__name__}.")

        if self.max_iteration is not None and (
            not isinstance(self.max_iteration, INT_TYPES)
            or isinstance(self.max_iteration, bool)
        ):
            raise TypeError(
                "max_iteration must be an int, "
                f"got {type(self.max_iteration).__name__}."
            )

        for param, fval in (
            ("init_pressure", self.init_pressure),
            ("relative_humidity", self.relative_humidity),
            ("interior_temperature", self.interior_temperature),
            ("exterior_temperature", self.exterior_temperature),
            ("interior_o2_mass_fraction", self.interior_o2_mass_fraction),
            ("exterior_o2_mass_fraction", self.exterior_o2_mass_fraction),
            ("max_time_step", self.max_time_step),
            ("lower_oxygen_limit", self.lower_oxygen_limit),
        ):
            if fval is not None and not isinstance(fval, NUMBER_TYPES):
                raise TypeError(f"{param} must be a number, got {type(fval).__name__}.")

        if self.adiabatic is not None and not isinstance(self.adiabatic, bool):
            raise TypeError(
                f"adiabatic must be a bool, got {type(self.adiabatic).__name__}."
            )

        if self.specific_extinction is not None and (
            not isinstance(self.specific_extinction, tuple)
            or not all(isinstance(v, NUMBER_TYPES) for v in self.specific_extinction)
        ):
            raise TypeError(
                "specific_extinction must be a sequence of numbers, "
                f"got {self.specific_extinction!r}."
            )

        if len(self.title) > 128:
            warnings.warn(
                f"title has {len(self.title)} characters; CFAST truncates titles to 128 characters.",
                UserWarning,
                stacklevel=2,
            )

        if self.time_simulation is not None:
            if not 0 < self.time_simulation < math.inf:
                raise ValueError(
                    "time_simulation must be positive and finite, "
                    f"got {self.time_simulation}."
                )
            if self.time_simulation % 1 != 0:
                warnings.warn(
                    f"time_simulation={self.time_simulation} is not a whole number; "
                    f"CFAST truncates it to {int(self.time_simulation)} s.",
                    UserWarning,
                    stacklevel=2,
                )

        for param, val in (
            ("print", self.print),
            ("smokeview", self.smokeview),
            ("spreadsheet", self.spreadsheet),
        ):
            if val is not None and not 0 <= val < math.inf:
                raise ValueError(f"{param} must be >= 0 and finite, got {val}.")

        if self.init_pressure is not None and self.init_pressure <= 0:
            raise ValueError(
                f"init_pressure must be positive, got {self.init_pressure}."
            )

        if (
            self.relative_humidity is not None
            and not 0.0 <= self.relative_humidity <= 100.0
        ):
            warnings.warn(
                f"relative_humidity={self.relative_humidity} is outside [0, 100] %.",
                UserWarning,
                stacklevel=2,
            )

        for label, temp in (
            ("interior_temperature", self.interior_temperature),
            ("exterior_temperature", self.exterior_temperature),
        ):
            if temp is not None and temp < 0:
                warnings.warn(
                    f"{label}={temp} °C is below 0 °C.",
                    UserWarning,
                    stacklevel=2,
                )

        for label, o2 in (
            ("interior_o2_mass_fraction", self.interior_o2_mass_fraction),
            ("exterior_o2_mass_fraction", self.exterior_o2_mass_fraction),
        ):
            if o2 is not None and not 0.0 <= o2 <= 1.0:
                raise ValueError(f"{label} must be between 0 and 1, got {o2}.")

        if self.max_time_step is not None and self.max_time_step <= 0:
            raise ValueError(
                f"max_time_step must be positive, got {self.max_time_step}."
            )

        if (
            self.lower_oxygen_limit is not None
            and not 0.0 <= self.lower_oxygen_limit <= 0.23
        ):
            raise ValueError(
                "lower_oxygen_limit must be a mass fraction between 0 and 0.23, "
                f"got {self.lower_oxygen_limit}."
            )

        if self.specific_extinction is not None and len(self.specific_extinction) != 2:
            raise ValueError(
                "specific_extinction must contain exactly 2 values "
                f"(flaming, smoldering), got {len(self.specific_extinction)}."
            )

    def __repr__(self) -> str:
        """Return a detailed string representation of the SimulationEnvironment."""
        return (
            f"SimulationEnvironment("
            f"title='{self.title}', time_simulation={self.time_simulation}, "
            f"print={self.print}, smokeview={self.smokeview}, "
            f"spreadsheet={self.spreadsheet}, "
            f"init_pressure={self.init_pressure}, "
            f"relative_humidity={self.relative_humidity}, "
            f"interior_temperature={self.interior_temperature}, "
            f"exterior_temperature={self.exterior_temperature}"
            ")"
        )

    def __str__(self) -> str:
        """Return a user-friendly string representation of the SimulationEnvironment."""
        return (
            f"Simulation Environment '{self.title}': "
            f"duration={self.time_simulation}s, "
            f"temp_in={self.interior_temperature}°C, "
            f"temp_out={self.exterior_temperature}°C"
        )

    def to_input_string(self) -> str:
        """
        Generate CFAST input file string for the simulation environment.

        Returns
        -------
        str
            Formatted string ready for inclusion in CFAST input file.

        Examples
        --------
        >>> config = SimulationEnvironment("Test", 300, print=10)
        >>> print(config.to_input_string())
        &HEAD VERSION = 7700 TITLE = 'Test' /
        !! Scenario Configuration
        &TIME SIMULATION = 300 PRINT = 10 SMOKEVIEW = 15 SPREADSHEET = 15 /
        &INIT PRESSURE = 101325 RELATIVE_HUMIDITY = 50 INTERIOR_TEMPERATURE = 20 EXTERIOR_TEMPERATURE = 20 /
        """
        head = (
            NamelistRecord("HEAD")
            .add_field("VERSION", 7700)
            .add_field("TITLE", self.title)
            .build()
        )

        time_rec = (
            NamelistRecord("TIME")
            .add_field("SIMULATION", self.time_simulation)
            .add_field("PRINT", self.print)
            .add_field("SMOKEVIEW", self.smokeview)
            .add_field("SPREADSHEET", self.spreadsheet)
            .build()
        )

        init_rec = (
            NamelistRecord("INIT")
            .add_field("PRESSURE", self.init_pressure)
            .add_field("RELATIVE_HUMIDITY", self.relative_humidity)
            .add_field("INTERIOR_TEMPERATURE", self.interior_temperature)
            .add_field("EXTERIOR_TEMPERATURE", self.exterior_temperature)
            .add_field("INTERIOR_O2_MASS_FRACTION", self.interior_o2_mass_fraction)
            .add_field("EXTERIOR_O2_MASS_FRACTION", self.exterior_o2_mass_fraction)
            .build()
        )

        input_str = head + "\n!! Scenario Configuration \n" + time_rec + init_rec

        if (
            self.adiabatic is not None
            or self.max_time_step
            or self.lower_oxygen_limit is not None
            or self.max_iteration is not None
            or self.specific_extinction is not None
        ):
            misc = NamelistRecord("MISC")
            if self.adiabatic is not None:
                misc.add_field("ADIABATIC", self.adiabatic)
            misc.add_field("MAX_TIME_STEP", self.max_time_step)
            misc.add_field("LOWER_OXYGEN_LIMIT", self.lower_oxygen_limit)
            misc.add_field("MAX_ITERATION", self.max_iteration)
            misc.add_list_field("SPECIFIC_EXTINCTION", self.specific_extinction)
            input_str += misc.build()

        if self.extra_custom:
            input_str += f"{self.extra_custom}\n"

        return input_str
