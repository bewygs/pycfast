"""
CFAST model creation and execution module.

This module provides the main CFASTModel class for creating, configuring,
and executing CFAST fire simulations through a Python interface.
"""

from __future__ import annotations

import contextlib
import copy
import logging
import os
import re
import shutil
import subprocess
import warnings
from collections.abc import Generator, Iterator
from pathlib import Path
from typing import TYPE_CHECKING, Any, cast

import pandas as pd

from ._base_component import CFASTComponent
from .ceiling_floor_vent import CeilingFloorVent
from .compartment import Compartment
from .device import Device
from .fire import Fire, FireDefinition
from .material import Material
from .mechanical_vent import MechanicalVent
from .simulation_environment import SimulationEnvironment
from .surface_connection import SurfaceConnection
from .utils import CSV_READ_CONFIGS
from .utils.namelist import INT_TYPES
from .utils.stacklevel import user_stacklevel
from .visualization import Visualization
from .wall_vent import WallVent

logger = logging.getLogger("pycfast")

# Table used for mapping component types to their identifiers, useful for intenal method
# that update or add component to the model.
#
# Format: kind -> (cls, model_attr, display_label, id_fields)
#
# kind is the key used in public methods to identify the component type,
# cls is the corresponding class of the component,
# model_attr is the corresponding attribute of the CFASTModel class,
# display_label is used for error messages and logging
# id_fields are the fields used to identify components and update it
#
# fmt: off
_COMPONENT_SPECS: dict[str, tuple[type, str, str, tuple[str, ...]]] = {
    "fire":         (Fire,              "fires",               "Fire",               ("id", "fire_id")),
    "compartment":  (Compartment,       "compartments",        "Compartment",        ("id",)),
    "material":     (Material,          "material_properties", "Material",           ("id",)),
    "wall_vent":    (WallVent,          "wall_vents",          "Wall vent",          ("id",)),
    "cf_vent":      (CeilingFloorVent,  "ceiling_floor_vents", "Ceiling/floor vent", ("id",)),
    "mech_vent":    (MechanicalVent,    "mechanical_vents",    "Mechanical vent",    ("id",)),
    "device":       (Device,            "devices",             "Device",             ("id",)),
    "surface_conn": (SurfaceConnection, "surface_connections", "Surface connection", ()),
    "visualization": (Visualization,    "visualizations",      "Visualization",      ()),
}
# fmt: on

# Attributes of CFASTModel that hold a list
_LIST_ATTRS = {model_attr for _, model_attr, _, _ in _COMPONENT_SPECS.values()}
_LIST_ATTRS.add("extra_arguments")


def _absolute_path(path: str) -> str:
    """Return the absolute path, simplified if it still leads to the same place."""
    simplified = os.path.abspath(path)
    if os.path.realpath(simplified) != os.path.realpath(path):
        return str(Path(path).absolute())
    return simplified


def _resolve_cfast_exe(cfast_exe: str | None = None) -> str:
    """Resolve the CFAST executable path with a fallback chain.

    Resolution order:

    1. Explicit ``cfast_exe`` argument
    2. ``CFAST`` environment variable
    3. Executable of the ``cfast-bin`` package (``pycfast[cfast]`` extra)
    4. ``cfast`` found on the system ``PATH``

    Parameters
    ----------
    cfast_exe : str or None
        Explicit path to the CFAST executable.

    Returns
    -------
    str
        Resolved path to the CFAST executable.

    Raises
    ------
    FileNotFoundError
        If CFAST executable can't be found.
    """
    if cfast_exe:
        found_exe = shutil.which(cfast_exe)
        if found_exe:
            return found_exe
        raise FileNotFoundError(
            f"CFAST executable not found or not executable: {cfast_exe!r}"
        )

    env_exe = os.getenv("CFAST")
    if env_exe:
        found_exe = shutil.which(env_exe)
        if found_exe:
            return found_exe
        raise FileNotFoundError(
            f"CFAST executable from $CFAST env var not found or not executable: {env_exe!r}"
        )

    try:
        import cfast_bin
    except ImportError:
        pass
    else:
        bundled_exe: str = cfast_bin.executable()
        return bundled_exe

    system_exe = shutil.which("cfast")
    if system_exe:
        return system_exe

    msg = (
        "CFAST executable not found. Please either:\n"
        '  - Install it with: pip install "pycfast[cfast]"\n'
        "  - Add 'cfast' to your system PATH\n"
        "  - Set the CFAST environment variable\n"
        "  - Pass cfast_exe='/path/to/cfast' to CFASTModel()\n\n"
        "CFAST can also be downloaded from: https://pages.nist.gov/cfast/"
    )
    raise FileNotFoundError(msg)


def _get_stop_reason(output: str) -> str:
    """Return a sentence with the reason CFAST gives for stopping, or ``""``."""
    patterns = (
        # The reason, the input line being read (optional), then the exit line
        r"^(.+)\n(?:Error on line .*\n)?\*\*\*Error exit from",
        r"^(Maximum iteration exit)",
        # CFAST can also stop without an exit line, or crash (the message then
        # depends on the compiler, gfortran or Intel)
        r"^(\*\*\*Error.*|Fortran runtime error.*|forrtl: severe.*)",
    )
    for pattern in patterns:
        match = re.search(pattern, output, re.MULTILINE)
        if match:
            return f" CFAST reported: {match[1].strip(' *')}"
    return ""


class _CFASTRunError(subprocess.CalledProcessError):
    """CalledProcessError with the reason given by CFAST in its message."""

    def __str__(self) -> str:
        return super().__str__() + _get_stop_reason(f"{self.stdout}\n{self.stderr}")


class CFASTModel:
    """
    Main class for creating and running CFAST fire simulations.

    This class handles the creation of CFAST input files from Python objects
    and executes the CFAST simulation, returning results as pandas DataFrames.

    The CFASTModel combines all the necessary components of a fire simulation:
    scenario configuration, compartments, vents, fires, targets, and material
    properties into a single model that can be executed.

    Parameters
    ----------
    simulation_environment: SimulationEnvironment
        Basic simulation parameters and settings
    material_properties: List[Material]
        List of material property definitions
    compartments: List[Compartment]
        List of compartment/room definitions
    wall_vents: List[WallVent]
        List of wall vent connections between compartments
    ceiling_floor_vents: List[CeilingFloorVent]
        List of ceiling/floor vent connections
    mechanical_vents: List[MechanicalVent]
        List of mechanical ventilation systems
    fires: List[Fire]
        List of fire definitions
    devices: List[Device]
        List of target/sensor definitions
    surface_connections: List[SurfaceConnection]
        List of heat conduction connections between compartments
        (deprecated, ignored by CFAST 8)
    visualizations: List[Visualization]
        List of Smokeview visualization definitions
    file_name: str
        Name of the CFAST input file to generate. ``.in`` is added if the name does
        not end with it (``case.txt`` becomes ``case.txt.in``).
    cfast_exe: str
        Path to the CFAST executable
    extra_arguments: List[str]
        Additional command-line arguments for CFAST

    Examples
    --------
    Create and run a simple fire simulation:

    >>> model = CFASTModel(
    ...     simulation_environment=simulation_env,
    ...     compartments=[room1, room2],
    ...     material_properties=[concrete, gypsum],
    ...     wall_vents=[door],
    ...     fires=[fire1],
    ...     devices=[temp_sensor],
    ...     file_name="simulation.in"
    ... )
    >>> results = model.run()  # doctest: +SKIP

    Create a minimal simulation with just compartments:

    >>> model = CFASTModel(
    ...     simulation_environment=simulation_env,
    ...     compartments=[room1]
    ... )
    >>> results = model.run()  # doctest: +SKIP
    """

    def __init__(
        self,
        simulation_environment: SimulationEnvironment,
        compartments: list[Compartment],
        material_properties: list[Material] | None = None,
        wall_vents: list[WallVent] | None = None,
        ceiling_floor_vents: list[CeilingFloorVent] | None = None,
        mechanical_vents: list[MechanicalVent] | None = None,
        fires: list[Fire] | None = None,
        devices: list[Device] | None = None,
        surface_connections: list[SurfaceConnection] | None = None,
        visualizations: list[Visualization] | None = None,
        file_name: str = "cfast_input.in",
        cfast_exe: str | None = None,
        extra_arguments: list[str] | None = None,
    ):
        self.simulation_environment = simulation_environment
        self.material_properties = material_properties or []
        self.compartments = compartments
        self.wall_vents = wall_vents or []
        self.ceiling_floor_vents = ceiling_floor_vents or []
        self.mechanical_vents = mechanical_vents or []
        self.fires = fires or []
        self.devices = devices or []
        self.surface_connections = surface_connections or []
        self.visualizations = visualizations or []
        self.file_name = file_name
        self.cfast_exe = cfast_exe
        self.extra_arguments = extra_arguments or []
        self._written_content: str | None = None

        self._validate_dependencies()

    if not TYPE_CHECKING:  # type checkers would accept any attribute name

        def __setattr__(self, name: str, value: Any) -> None:
            """Set an attribute, with a list instead of None or a generator."""
            # The lists are read several times, a generator only once
            if name in _LIST_ATTRS and (value is None or isinstance(value, Iterator)):
                value = list(value or [])
            super().__setattr__(name, value)

    @property
    def file_name(self) -> str:
        """Name of the CFAST input file."""
        return self._file_name

    @file_name.setter
    def file_name(self, file_name: str) -> None:
        # CFAST 7 reads "case.in" even when we ask for "case".
        # Adding ".in" also gives "room_v1.5" and "room_v1.7" their own CSV files.
        path = Path(file_name)
        if path.suffix.lower() != ".in":
            path = path.with_name(f"{path.name}.in")
        self._file_name = str(path)

    def __repr__(self) -> str:
        """Return a detailed string representation of the CFASTModel."""
        components = [
            f"compartments={len(self.compartments)}",
            f"fires={len(self.fires)}",
            f"wall_vents={len(self.wall_vents)}",
            f"ceiling_floor_vents={len(self.ceiling_floor_vents)}",
            f"mechanical_vents={len(self.mechanical_vents)}",
            f"devices={len(self.devices)}",
            f"material_properties={len(self.material_properties)}",
            f"surface_connections={len(self.surface_connections)}",
            f"visualizations={len(self.visualizations)}",
        ]

        return f"CFASTModel(file_name='{self.file_name}', {', '.join(components)})"

    def __str__(self) -> str:
        """Return a detailed string representation of the CFASTModel."""
        lines: list[str] = []

        lines.append(f"\nModel: {self.file_name}")
        lines.append(
            f"Simulation: '{self.simulation_environment.title}' ({self.simulation_environment.time_simulation}s)"
        )
        lines.append("\nComponents:")

        if self.material_properties:
            lines.append(f"  Material Properties ({len(self.material_properties)}):")
            for mat in self.material_properties:
                lines.append(f"    {mat}")

        if self.compartments:
            lines.append(f"  Compartment ({len(self.compartments)}):")
            for comp in self.compartments:
                lines.append(f"    {comp}")

        if self.wall_vents:
            lines.append(f"  Wall Vents ({len(self.wall_vents)}):")
            for wall_vent in self.wall_vents:
                lines.append(f"    {wall_vent}")

        if self.ceiling_floor_vents:
            lines.append(f"  Ceiling/Floor Vents ({len(self.ceiling_floor_vents)}):")
            for ceiling_floor_vent in self.ceiling_floor_vents:
                lines.append(f"    {ceiling_floor_vent}")

        if self.mechanical_vents:
            lines.append(f"  Mechanical Vents ({len(self.mechanical_vents)}):")
            for mechanical_vent in self.mechanical_vents:
                lines.append(f"    {mechanical_vent}")

        if self.fires:
            lines.append(f"  Fire ({len(self.fires)}):")
            for fire in self.fires:
                lines.append(f"    {fire}")

        if self.devices:
            lines.append(f"  Device ({len(self.devices)}):")
            for device in self.devices:
                lines.append(f"    {device}")

        if self.surface_connections:
            lines.append(f"  Surface Connections ({len(self.surface_connections)}):")
            for conn in self.surface_connections:
                lines.append(f"    {conn}")

        if self.visualizations:
            lines.append(f"  Visualizations ({len(self.visualizations)}):")
            for viz in self.visualizations:
                lines.append(f"    {viz}")

        return "\n".join(lines)

    def __iter__(self) -> Generator[tuple[str, Any], None, None]:
        """Iterate over all components in the model."""
        component_types = [
            ("compartments", self.compartments),
            ("fires", self.fires),
            ("wall_vents", self.wall_vents),
            ("ceiling_floor_vents", self.ceiling_floor_vents),
            ("mechanical_vents", self.mechanical_vents),
            ("devices", self.devices),
            ("material_properties", self.material_properties),
            ("surface_connections", self.surface_connections),
            ("visualizations", self.visualizations),
        ]

        for component_type, components in component_types:
            if components:
                yield component_type, components

    def run(
        self,
        file_name: str | None = None,
        timeout: int | float | None = None,
        verbose: bool = False,
    ) -> dict[str, pd.DataFrame]:
        """
        Execute the CFAST simulation and return results.

        Writes the input file, runs CFAST, and reads the output CSV files
        into :class:`pandas.DataFrame` objects.

        Parameters
        ----------
        file_name: str, optional
            Optional filename/path for this specific run. If provided,
            temporarily overrides the model's file_name for this execution only.
            The model's original file_name remains unchanged. Useful for batch
            processing, sensitivity analysis, or saving runs with descriptive names.
        timeout: int | float, optional
            Maximum time in seconds to allow for CFAST execution. If the
            execution exceeds this time, it will be terminated. If None,
            no timeout will be applied.
        verbose: bool, optional
            If True, logs CFAST stdout and stderr at DEBUG level.

        Returns
        -------
        dict[str, :class:`pandas.DataFrame`]
            Dictionary mapping output type to simulation results.

            .. list-table::
               :header-rows: 1
               :widths: 25 75

               * - Key
                 - Description
               * - ``'compartments'``
                 - Conditions in each compartment over time.
               * - ``'devices'``
                 - Measurements from devices/targets over time.
               * - ``'masses'``
                 - Mass of each species in the layers of each compartment.
               * - ``'vents'``
                 - Flow data for each vent over time.
               * - ``'walls'``
                 - Surface temperatures of the ceiling, walls and floor over time.
               * - ``'zone'``
                 - Zone-specific data.
               * - ``'diagnostics'``
                 - Diagnostic information (``None`` unless the input file contains ``&DIAG``).

            If CFAST execution exceeds ``timeout``, the partial output CSV
            files produced so far are read and returned. Any individual value may be
            ``None`` if the corresponding CSV file is missing, empty, or could not be
            parsed.

        Raises
        ------
        subprocess.CalledProcessError:
            If CFAST execution fails. The message ends with the reason given by
            CFAST, when there is one.
        FileNotFoundError:
            If CFAST executable is not found
        pd.errors.ParserError:
            If output CSV files cannot be parsed
        ValueError:
            If the file name has more than 64 characters before ``.in``, more
            than 7 dashes, or both ``-F`` and ``-C``: CFAST 7 cannot run it.
            Also if the model is no longer valid, for example after
            ``model.fires.append(...)`` with an unknown ``comp_id``.

        Warns
        -----
        RuntimeWarning
            If CFAST execution exceeds the timeout, if CFAST does not report a
            normal exit (for example when it stops at ``max_iteration``), if an
            expected output CSV file is missing, empty, or cannot be read, or if
            CFAST 7 would read part of the file name as a command-line option.

        Warnings
        --------
        CFAST 7 reads ``-I``, ``-O`` and ``-V`` inside the input file name as
        command-line options, in upper or lower case. With a name such as
        ``my-input.in`` or ``room-v2.in``, results can be missing or different.
        Use ``_`` instead of ``-`` in file names.

        Runs executing at the same time must each use a different ``file_name``.
        CFAST names its output files after the input file, so runs sharing a
        ``file_name`` overwrite each other's files and can return the results of
        another run without raising an error.

        Output files left by an earlier run with the same ``file_name`` are
        deleted before CFAST starts.

        Examples
        --------
        Run a model with a custom filename :

        >>> results = model.run(file_name="custom_file_name.in")  # doctest: +SKIP

        Run a model and access compartment results:

        >>> results = model.run()  # doctest: +SKIP
        >>> comp_data = results['compartments'] # doctest: +SKIP
        >>> comp_data['ULT_1'].max() # doctest: +SKIP
        np.float64(345.3)

        """
        # Other threads can run the same model, so self.file_name must not change
        model = copy.copy(self)
        if file_name is not None:
            model.file_name = file_name

        # CFAST 7 looks for options in the whole command line, including the
        # file name, up to the first space or comma. Only the options that
        # change the CSV files are checked: -I (initialization only),
        # -O (choice of the CSV files) and -V (validation output).
        # Can be removed once CFAST 7 is no longer supported: CFAST 8 has no
        # command-line options (https://github.com/firemodels/cfast/pull/2521).
        input_name = Path(model.file_name).name
        option = re.match(r"[^ ,]*(-[iov])", input_name, re.IGNORECASE)
        if option:
            warnings.warn(
                f"CFAST 7 reads '{option[1]}' in the file name '{input_name}' "
                "as a command-line option, so results can be missing or "
                "different. Use '_' instead of '-' in the file name.",
                RuntimeWarning,
                stacklevel=2,
            )
        # -F (full output) and -C (compact output) together stop CFAST. It also
        # fails, or never ends, when dashes split the name in more than 8 parts.
        read_part = re.split("[ ,]", input_name)[0].lower()
        if ("-f" in read_part and "-c" in read_part) or read_part.count("-") > 7:
            raise ValueError(
                f"CFAST 7 cannot run the file name '{input_name}': it reads '-' as "
                "the start of a command-line option, and fails with both '-f' and "
                "'-c' or with more than 7 dashes. Use '_' instead of '-' in the "
                "file name."
            )
        if len(Path(model.file_name).stem.encode()) > 64:
            raise ValueError(
                f"The file name '{input_name}' is too long: CFAST 7 only reads 64 "
                "characters before '.in' (an accented letter counts for 2)."
            )

        input_file_path = model._write_input()
        self._written_content = model._written_content
        # Absolute, because CFAST does not run in the current directory (see below)
        abs_cfast_exe = _absolute_path(_resolve_cfast_exe(self.cfast_exe))
        # CFAST 7 also looks for options in directory names: with the full path
        # "/home/me/my-outputs/case.in", it reads "-o" and most CSV files are
        # missing. So it runs in the directory of the input file and only gets
        # the file name.
        cwd = os.path.dirname(input_file_path)

        # Remove outputs left by a previous run with the same file_name,
        # so they are never read as the results of this run.
        base_name = str(Path(model.file_name).with_suffix(""))
        stale_suffixes = (
            *(f"_{suffix}.csv" for suffix in CSV_READ_CONFIGS),
            *(".log", ".out", ".smv", ".plt", ".sinfo", ".status"),
        )
        for stale_suffix in stale_suffixes:
            Path(base_name + stale_suffix).unlink(missing_ok=True)

        try:
            result = subprocess.run(
                [
                    abs_cfast_exe,
                    # CFAST 8 no longer appends ".in" at the end of the input file name
                    Path(input_file_path).name,
                    *self.extra_arguments,
                ],
                check=True,
                capture_output=True,
                text=True,
                # CFAST can cut a line in the middle of a non-ASCII character
                errors="replace",
                cwd=str(cwd),
                timeout=timeout,
            )
            if verbose:
                logger.debug("CFAST stdout:\n%s", result.stdout)
                logger.debug("CFAST stderr:\n%s", result.stderr)
            # CFAST can also exit with code 0 when it stops early. With the
            # -V option, its exit message is only written in the log.
            output = f"{result.stdout}\n{result.stderr}\n"
            with contextlib.suppress(OSError):
                output += model._get_log()
            if "Normal exit from CFAST" not in output:
                warnings.warn(
                    f"CFAST did not report a normal exit for '{model.file_name}', "
                    f"so results can be truncated.{_get_stop_reason(output)}",
                    RuntimeWarning,
                    stacklevel=2,
                )
        except subprocess.CalledProcessError as e:
            error_msg = f"CFAST execution failed with return code {e.returncode}"
            # CFAST may exit before creating its log file
            try:
                log_content = model._get_log()
            except OSError:
                log_content = ""
            if log_content:
                error_msg += f"\n\nCFAST log output:\n{log_content}"
            if e.stderr:
                error_msg += f"\n\nCFAST stderr:\n{e.stderr}"
            raise _CFASTRunError(
                e.returncode, e.cmd, output=e.stdout, stderr=error_msg
            ) from e

        except subprocess.TimeoutExpired:
            warnings.warn(
                f"CFAST execution of '{model.file_name}' exceeded timeout of {timeout} seconds. Attempting to read available output files.",
                RuntimeWarning,
                stacklevel=2,
            )
        dataframes = {}

        optional_csvs = {"diagnostics"}
        # CFAST only writes _zone.csv when the Smokeview output is enabled
        if self.simulation_environment.smokeview == 0:
            optional_csvs.add("zone")
        for suffix, read_params in CSV_READ_CONFIGS.items():
            csv_file = base_name + "_" + suffix + ".csv"
            if os.path.exists(csv_file):
                try:
                    read_args = {k: v for k, v in read_params.items() if v is not None}
                    # CFAST splits longer rows over several lines
                    if len(pd.read_csv(csv_file, nrows=0).columns) > 16384:
                        raise ValueError(
                            "CFAST supports a maximum of 16384 columns, use "
                            "fewer devices or vents"
                        )
                    df = pd.read_csv(csv_file, **read_args)  # type: ignore[call-overload]
                    dataframes[suffix] = df
                except pd.errors.EmptyDataError:
                    warnings.warn(
                        f"Output CSV is empty: {csv_file}",
                        RuntimeWarning,
                        stacklevel=2,
                    )
                    dataframes[suffix] = pd.DataFrame()
                    continue
                except Exception as e:
                    warnings.warn(
                        f"Failed to read CSV file: {csv_file}. Error: {e}",
                        RuntimeWarning,
                        stacklevel=2,
                    )
                    dataframes[suffix] = None
            else:
                if suffix not in optional_csvs:
                    warnings.warn(
                        f"Expected output CSV file not found: {csv_file}",
                        RuntimeWarning,
                        stacklevel=2,
                    )
                dataframes[suffix] = None

        return dataframes

    def update_fire_params(
        self,
        fire: int | str | None = None,
        **kwargs: Any,
    ) -> CFASTModel:
        """
        Update fire parameters and return a new model instance.

        Parameters
        ----------
        fire : int | str | None, optional
            Fire identifier. Can be:

            - int: Fire index (0-based)
            - str: "fire_id" or "id" (yes it's different)
            - None: Updates first fire (index 0)
        **kwargs : Any
            Fire object attributes to update. See Fire class documentation
            for available parameters. ``data_table`` accepts list, dict,
            numpy ndarray, or pandas DataFrame — coercion is handled by Fire.

        Returns
        -------
        CFASTModel
            New model instance with updated fire parameters

        Examples
        --------
        Update model with fire id (string):

        >>> new_model = model.update_fire_params(
        ...     fire="FIRE1",
        ...     heat_of_combustion=20000,
        ...     radiative_fraction=0.1
        ... )

        Update model with fire index (integer):

        >>> new_model = model.update_fire_params(
        ...     fire=0,
        ...     heat_of_combustion=20000,
        ...     radiative_fraction=0.1
        ... )
        """
        return self._update_component("fire", fire, **kwargs)

    def update_simulation_params(self, **kwargs: Any) -> CFASTModel:
        """
        Update simulation environment parameters and return a new model instance.

        Parameters
        ----------
        **kwargs : Any
            Simulation environment attributes to update. See SimulationEnvironment
            class documentation for available parameters.

        Returns
        -------
        CFASTModel
            New model instance with updated simulation parameters

        Examples
        --------
        >>> new_model = model.update_simulation_params(
        ...     time_simulation=1800,
        ...     print=10,
        ...     interior_temperature=25.0
        ... )
        """
        new_model = copy.deepcopy(self)
        new_model._written_content = None
        if getattr(new_model, "simulation_environment", None) is None:
            raise ValueError("Model has no simulation_environment object")

        self._apply_kwargs(
            new_model.simulation_environment, "Simulation environment", kwargs
        )
        return new_model

    def update_compartment_params(
        self,
        compartment: int | str | None = None,
        **kwargs: Any,
    ) -> CFASTModel:
        """
        Update compartment parameters and return a new model instance.

        Parameters
        ----------
        compartment : int | str | None, optional
            Compartment identifier. Can be:

            - int: Compartment index (0-based)
            - str: Compartment id
            - None: Updates first compartment (index 0)
        **kwargs : Any
            Compartment attributes to update. See Compartment class documentation
            for available parameters.

        Returns
        -------
        CFASTModel
            New model instance with updated compartment parameters

        Examples
        --------
        >>> new_model = model.update_compartment_params(
        ...     width=5.0,
        ...     height=3.0,
        ...     compartment=1
        ... )

        >>> new_model = model.update_compartment_params(
        ...     compartment="ROOM1",
        ...     width=6.0
        ... )
        """
        identifier = compartment
        return self._update_component("compartment", identifier, **kwargs)

    def update_material_params(
        self,
        material: int | str | None = None,
        **kwargs: Any,
    ) -> CFASTModel:
        """
        Update material properties parameters and return a new model instance.

        Parameters
        ----------
        material : int | str | None, optional
            Material identifier. Can be:

            - int: Material index (0-based)
            - str: Material id
            - None: Updates first material (index 0)
        **kwargs : Any
            Material properties attributes to update. See Material class
            documentation for available parameters.

        Returns
        -------
        CFASTModel
            New model instance with updated material parameters

        Examples
        --------
        >>> new_model = model.update_material_params(
        ...     material="GYPSUM",
        ...     conductivity=0.20,
        ...     density=900
        ... )
        """
        identifier = material
        return self._update_component("material", identifier, **kwargs)

    def update_wall_vent_params(
        self,
        vent: int | str | None = None,
        **kwargs: Any,
    ) -> CFASTModel:
        """
        Update wall vent parameters and return a new model instance.

        Parameters
        ----------
        vent : int | str | None, optional
            Wall vent identifier. Can be:

            - int: Vent index (0-based)
            - str: Vent id
            - None: Updates first vent (index 0)
        **kwargs : Any
            Wall vent attributes to update. See WallVent class documentation
            for available parameters.

        Returns
        -------
        CFASTModel
            New model instance with updated wall vent parameters

        Examples
        --------
        >>> new_model = model.update_wall_vent_params(
        ...     vent=0,
        ...     width=1.2,
        ...     height=2.0
        ... )
        """
        return self._update_component("wall_vent", vent, **kwargs)

    def update_ceiling_floor_vent_params(
        self,
        vent: int | str | None = None,
        **kwargs: Any,
    ) -> CFASTModel:
        """
        Update ceiling/floor vent parameters and return a new model instance.

        Parameters
        ----------
        vent : int | str | None, optional
            Ceiling/floor vent identifier. Can be:

            - int: Vent index (0-based)
            - str: Vent id
            - None: Updates first vent (index 0)
        **kwargs : Any
            Ceiling/floor vent attributes to update. See CeilingFloorVent class
            documentation for available parameters.

        Returns
        -------
        CFASTModel
            New model instance with updated ceiling/floor vent parameters

        Examples
        --------
        >>> new_model = model.update_ceiling_floor_vent_params(
        ...     vent=0,
        ...     area=0.5
        ... )
        """
        return self._update_component("cf_vent", vent, **kwargs)

    def update_mechanical_vent_params(
        self,
        vent: int | str | None = None,
        **kwargs: Any,
    ) -> CFASTModel:
        """
        Update mechanical vent parameters and return a new model instance.

        Parameters
        ----------
        vent : int | str | None, optional
            Mechanical vent identifier. Can be:

            - int: Vent index (0-based)
            - str: Vent id
            - None: Updates first vent (index 0)
        **kwargs : Any
            Mechanical vent attributes to update. See MechanicalVent class
            documentation for available parameters.

        Returns
        -------
        CFASTModel
            New model instance with updated mechanical vent parameters

        Examples
        --------
        >>> new_model = model.update_mechanical_vent_params(
        ...     vent=0,
        ...     flow=0.5
        ... )
        """
        return self._update_component("mech_vent", vent, **kwargs)

    def update_device_params(
        self,
        device: int | str | None = None,
        **kwargs: Any,
    ) -> CFASTModel:
        """
        Update device/target parameters and return a new model instance.

        Parameters
        ----------
        device : int | str | None, optional
            Device identifier. Can be:

            - int: Device index (0-based)
            - str: Device id
            - None: Updates first device (index 0)
        **kwargs : Any
            Device attributes to update. See Device class documentation
            for available parameters.

        Returns
        -------
        CFASTModel
            New model instance with updated device parameters

        Examples
        --------
        >>> new_model = model.update_device_params(
        ...     device=0,
        ...     location=[2.0, 2.0, 2.4]
        ... )
        """
        return self._update_component("device", device, **kwargs)

    def update_surface_connection_params(
        self,
        connection: int | None = None,
        **kwargs: Any,
    ) -> CFASTModel:
        """
        Update surface connection parameters and return a new model instance.

        Parameters
        ----------
        connection : int | None, optional
            Surface connection identifier. Can be:

            - int: Connection index (0-based)
            - None: Updates first connection (index 0)
        **kwargs : Any
            Surface connection attributes to update. See SurfaceConnection class
            documentation for available parameters.

        Returns
        -------
        CFASTModel
            New model instance with updated surface connection parameters

        Examples
        --------
        >>> new_model = model.update_surface_connection_params(
        ...     connection=0,
        ...     fraction=0.8
        ... )
        """
        return self._update_component("surface_conn", connection, **kwargs)

    def update_visualization_params(
        self,
        visualization: int | None = None,
        **kwargs: Any,
    ) -> CFASTModel:
        """
        Update visualization parameters and return a new model instance.

        Parameters
        ----------
        visualization : int | None, optional
            Visualization identifier. Can be:

            - int: Visualization index (0-based)
            - None: Updates first visualization (index 0)
        **kwargs : Any
            Visualization attributes to update. See Visualization class
            documentation for available parameters.

        Returns
        -------
        CFASTModel
            New model instance with updated visualization parameters

        Examples
        --------
        >>> new_model = model.update_visualization_params(
        ...     visualization=0,
        ...     position=1.5
        ... )
        """
        return self._update_component("visualization", visualization, **kwargs)

    def add(self, component: CFASTComponent) -> CFASTModel:
        """
        Add a component to the model and return a new model instance with it included.

        Parameters
        ----------
        component : CFASTComponent
            One of: :class:`Fire`, :class:`Compartment`, :class:`Material`,
            :class:`WallVent`, :class:`CeilingFloorVent`, :class:`MechanicalVent`,
            :class:`Device`, :class:`SurfaceConnection`, :class:`Visualization`.

        Returns
        -------
        CFASTModel
            New model instance with ``component`` appended to its list.

        Raises
        ------
        TypeError
            If ``component`` is not a supported component type.
        ValueError
            If the resulting model fails dependency validation (e.g. a fire
            references a compartment that does not exist).

        Examples
        --------
        Add a fire:

        >>> new_fire = Fire(id="FIRE2", comp_id="ROOM1", fire_id="METHANE", location=[2.0, 2.0])
        >>> updated_model = model.add(new_fire)

        Add a compartment:

        >>> new_room = Compartment(id="ROOM3", width=5.0, depth=4.0, height=3.0)
        >>> updated_model = model.add(new_room)
        """
        for kind, (cls, *_) in _COMPONENT_SPECS.items():
            if type(component) is cls:
                return self._add_component(kind, component)
        supported = ", ".join(cls.__name__ for cls, *_ in _COMPONENT_SPECS.values())
        raise TypeError(
            f"Cannot add component of type {type(component).__name__!r}. "
            f"Expected one of: {supported}."
        )

    def _resolve_identifier(self, kind: str, identifier: int | str) -> int:
        """Resolve an identifier (index or id string) against a component list."""
        _, attr, label, id_fields = _COMPONENT_SPECS[kind]

        if isinstance(identifier, INT_TYPES):
            return identifier

        if isinstance(identifier, str):
            for idx, item in enumerate(getattr(self, attr)):
                if any(getattr(item, f, None) == identifier for f in id_fields):
                    return idx
            field_label = "/".join(id_fields) if id_fields else "id"
            raise ValueError(f"No {label} found with {field_label} '{identifier}'")

        raise TypeError(
            f"{label} identifier must be int or str, got {type(identifier)}"
        )

    def _update_component(
        self,
        kind: str,
        identifier: int | str | None = None,
        **kwargs: Any,
    ) -> CFASTModel:
        """Update a component's attributes and return a new model instance.

        Deep-copies the model, locates the target component by identifier
        (defaulting to index 0), applies the kwargs, and returns the new model.
        Backs every ``update_X_params`` public method.
        """
        _, attr, label, _ = _COMPONENT_SPECS[kind]
        new_model = copy.deepcopy(self)
        new_model._written_content = None
        coll = getattr(new_model, attr)
        if not coll:
            raise ValueError(f"Model has no {label} to update")

        idx = (
            self._resolve_identifier(kind, identifier) if identifier is not None else 0
        )
        if idx >= len(coll):
            raise IndexError(
                f"{label} index {idx} is out of range. Model has {len(coll)} {label}."
            )

        self._apply_kwargs(coll[idx], label, kwargs)
        new_model._validate_dependencies()
        return new_model

    def _add_component(self, kind: str, component: Any) -> CFASTModel:
        """Append a component to the relevant list and return a new model."""
        _, attr, _, _ = _COMPONENT_SPECS[kind]
        new_model = copy.deepcopy(self)
        new_model._written_content = None
        getattr(new_model, attr).append(component)
        new_model._validate_dependencies()
        return new_model

    def _apply_kwargs(
        self, target: CFASTComponent, label: str, kwargs: dict[str, Any]
    ) -> None:
        """Apply ``kwargs`` to ``target`` attributes with validation."""
        target._initialized = False
        try:
            for param, value in kwargs.items():
                if not hasattr(target, param):
                    available = self._get_available_attributes(target)
                    raise ValueError(
                        f"{label} has no parameter '{param}'. "
                        f"Available parameters: {', '.join(available)}"
                    )
                setattr(target, param, value)
            target._validate()
        finally:
            target._initialized = True

    def _get_available_attributes(self, obj: Any) -> list[str]:
        """Get list of available non-private, non-callable attributes."""
        return [
            attr
            for attr in dir(obj)
            if not attr.startswith("_") and not callable(getattr(obj, attr))
        ]

    def save(self, file_name: str | None = None) -> str:
        """
        Save the CFAST input file and return its absolute path.

        Parameters
        ----------
        file_name: str, optional
            filename/path for this specific save operation.
            If provided, temporarily overrides the model's file_name for this
            save only. The model's original file_name remains unchanged.
            Useful for creating backups, saving variants, or organizing
            output files.

        Returns
        -------
        str
            Absolute path to the saved input file.

        Raises
        ------
        ValueError
            If the model is no longer valid, for example after
            ``model.fires.append(...)`` with an unknown ``comp_id``.

        Examples
        --------
        >>> # Save with default filename
        >>> path = model.save()  # doctest: +SKIP

        >>> # Save backup without changing model's file_name
        >>> backup_path = model.save(file_name="backup/model_v1.in")  # doctest: +SKIP
        """
        # Same as in run()
        model = copy.copy(self)
        if file_name is not None:
            model.file_name = file_name

        abs_input_file_path = model._write_input()
        self._written_content = model._written_content
        return abs_input_file_path

    def summary(self) -> None:
        """
        Print a summary of the CFAST model configuration.

        Shows the model info and all components with their current parameter values
        using each component's string representation.

        Examples
        --------
        >>> from pycfast import CFASTModel, Compartment, SimulationEnvironment
        >>> model = CFASTModel(
        ...     simulation_environment=SimulationEnvironment(title="My Simulation"),
        ...     compartments=[Compartment(id="ROOM1")],
        ...     file_name="my_simulation.in",
        ... )
        >>> model.summary()
        <BLANKLINE>
        Model: my_simulation.in
        Simulation: 'My Simulation' (900s)
        <BLANKLINE>
        Components:
          Compartment (1):
            Compartment 'ROOM1': 3.6x2.4x2.4 m, volume: 20.74 m³
        """
        print(self)

    def view_cfast_input_file(self, pretty_print: bool = True) -> None:
        """
        Print the contents of the CFAST input file written by :meth:`save` or :meth:`run`.

        Parameters
        ----------
        pretty_print: bool, optional
            If True (default), prints line numbers and bold section headers for
            improved readability in the terminal. If False, prints the raw input
            file contents.

        Raises
        ------
        RuntimeError
            If the input file has not been written yet by save() or run().

        Examples
        --------
        >>> model.save()  # doctest: +SKIP
        >>> model.view_cfast_input_file()  # doctest: +SKIP
        >>> model.view_cfast_input_file(pretty_print=False)  # doctest: +SKIP
        """
        if self._written_content is None:
            raise RuntimeError(
                "CFAST input file has not been generated yet. "
                "Call save() or run() before viewing the input file."
            )

        if not pretty_print:
            print(self._written_content)
            return

        pretty_lines = []
        for idx, line in enumerate(self._written_content.splitlines(), 1):
            if line.strip().startswith("!!") or line.strip().startswith("&"):
                pretty_lines.append(f"\033[1m{idx:4d}: {line}\033[0m")  # bold
            else:
                pretty_lines.append(f"{idx:4d}: {line}")
        print("\n".join(pretty_lines))

    def _get_log(self) -> str:
        """
        Read and return the contents of the CFAST log file.

        The log file contains detailed information about the simulation
        execution, including any warnings or errors that occurred.

        Returns
        -------
        str
            Contents of the log file as a string.

        Raises
        ------
        FileNotFoundError:
            If log file doesn't exist
        IOError:
            If log file cannot be read
        """
        log_file_path = Path(self.file_name).with_suffix(".log").resolve()
        # log can contain a cut character
        with open(log_file_path, errors="replace") as f:
            return f.read()

    def _write_input(self) -> str:
        """
        Generate and write the CFAST input file.

        This method creates a properly formatted CFAST input file by
        combining all the model components (scenario configuration,
        compartments, vents, fires, etc.) into the required format.

        The input file follows the CFAST namelist format with sections for:
        - Header and scenario configuration
        - Material properties
        - Compartment definitions
        - Vent definitions (wall, ceiling/floor, mechanical)
        - Fire definitions
        - Target/sensor definitions

        Returns
        -------
        str
            Path to the created input file.

        Raises
        ------
        OSError
            If the file cannot be written. The concrete subclass is preserved,
            so a PermissionError (write permission denied), IsADirectoryError,
            etc. is re-raised as itself with added context.

        Notes
        -----
        The file is written to the current working directory unless
        an absolute path is specified in file_name.
        """
        # The lists of components can change after the model is created
        self._validate_dependencies()
        abs_input_file_path = _absolute_path(self.file_name)
        content_parts = []

        try:
            content_parts.append(self.simulation_environment.to_input_string())

            sections = [
                ("!! Material Properties", self.material_properties),
                ("!! Compartments", self.compartments),
                ("!! Wall Vents", self.wall_vents),
                ("!! Ceiling and Floor Vents", self.ceiling_floor_vents),
                ("!! Mechanical Vents", self.mechanical_vents),
                ("!! Fire", self.fires),
                ("!! Device", self.devices),
                ("!! Surface Connections", self.surface_connections),
                ("!! Visualizations", self.visualizations),
            ]

            for header, items in sections:
                content_parts.extend(["\n", f"{header}\n"])
                if not items:
                    continue
                if items is self.fires:
                    for fire in self.fires:
                        content_parts.append(fire.to_instance_string())
                    seen_fire_ids: set[str] = set()
                    for fire in self.fires:
                        if fire.fire_id not in seen_fire_ids:
                            seen_fire_ids.add(fire.fire_id)
                            content_parts.append(fire.definition.to_input_string())
                else:
                    # Cast items to list to help mypy understand it's iterable
                    items_list = cast(list[Any], items)
                    content_parts.extend(item.to_input_string() for item in items_list)

            content_parts.extend(["\n", "&TAIL /\n"])

            full_content = "".join(content_parts)
            with open(abs_input_file_path, "w", encoding="utf-8") as f:
                f.write(full_content)

            self._written_content = full_content

        except OSError as e:
            raise type(e)(
                f"Failed to write CFAST input file to {abs_input_file_path}: {e}"
            ) from e

        return abs_input_file_path

    def _validate_dependencies(self) -> None:
        """
        Validate all component dependencies and CFAST compatibility constraints.

        - Duplicate ``id`` among all the components (compartments, fires, devices,
          wall/ceiling-floor/mechanical vents, material properties).
        - ``id`` longer than 50 characters, or 37 for a compartment with leaks
          (materials are not checked).
        - ``material_id`` of a target longer than 16 characters.
        - Compartment named ``"Outside"`` or ``"OUTSIDE"``.
        - More than 100 compartments (hard CFAST limit).
        - ``comp_id`` of a fire, device, vent, surface connection, or visualization
          referencing an undefined compartment (``"OUTSIDE"`` is accepted as second
          compartment for wall vents).
        - ``material_id`` of a device or compartment surface (ceiling/wall/floor)
          referencing an undefined material.
        - ``device_id`` of a fire or vent referencing an undefined device.
        - Fire or device ``location`` outside the bounds of its compartment.

        Raises
        ------
        ValueError
            If any cross-component constraint is violated (would crash CFAST).

        Warns
        -----
        UserWarning
            If a fire or device position is outside its compartment's dimensions
            (suspicious but not always wrong).
        """
        if len(self.compartments) > 100 or len(self.compartments) < 1:
            raise ValueError(
                f"CFAST needs a minimum of 1 and supports a maximum of 100 compartments, got {len(self.compartments)}."
            )

        # Duplicate IDs, CFAST compares all the component types together
        check_lists: list[tuple[str, list[Any]]] = [
            ("compartments", self.compartments),
            ("fires", self.fires),
            ("devices", self.devices),
            ("wall_vents", self.wall_vents),
            ("ceiling_floor_vents", self.ceiling_floor_vents),
            ("mechanical_vents", self.mechanical_vents),
            ("material_properties", self.material_properties),
        ]
        seen: dict[str, str] = {}
        for label, items in check_lists:
            for item in items:
                if item.id in seen:
                    raise ValueError(
                        f"Duplicate id '{item.id}' found in {label}, already used in "
                        f"{seen[item.id]}. Each component needs its own id."
                    )
                seen[item.id] = label

        # CFAST cuts the names in the CSV headers at 50 bytes, then skips their values,
        # which shifts the next columns.
        for label, items in check_lists:
            if label == "material_properties":  # no column in the results
                continue
            for item in items:
                leaks = any(getattr(item, "leak_area_ratio", None) or ())
                # The longest leak name is "Ceiling Leak <id>", which leaves 37 bytes
                # for the id
                max_length = 37 if leaks else 50
                if len(str(item.id).encode()) > max_length:
                    raise ValueError(
                        f"Id '{item.id}' found in {label} is too long: the maximum is "
                        f"{max_length} characters"
                        f"{' with leak_area_ratio' if leaks else ''} "
                        "(an accented letter counts for 2). CFAST would shift the "
                        "columns of the results."
                    )

        comp_ids = {c.id for c in self.compartments}
        material_ids = {m.id for m in self.material_properties}
        device_ids = {d.id for d in self.devices}

        # "Outside" shifts the columns of the results, and vents to "OUTSIDE" go to
        # the exterior, not to the compartment
        if comp_ids & {"Outside", "OUTSIDE"}:
            raise ValueError(
                "A compartment cannot be named 'Outside' or 'OUTSIDE': CFAST uses "
                "these names for the exterior. Use another id."
            )

        # comp_id of Fire/Device must exist in compartments
        for fire in self.fires:
            if fire.comp_id not in comp_ids:
                raise ValueError(
                    f"Fire '{fire.id}': comp_id='{fire.comp_id}' does not match any defined compartment."
                )

        fire_definitions: dict[str, FireDefinition] = {}
        for fire in self.fires:
            existing = fire_definitions.get(fire.fire_id)
            if existing is None:
                fire_definitions[fire.fire_id] = fire.definition
            elif fire.definition != existing:
                raise ValueError(
                    f"Fire '{fire.id}': fire_id='{fire.fire_id}' is shared by fires "
                    "with conflicting definitions (chemistry or data_table differ). "
                    "A fire_id must map to a single fire definition."
                )

        for device in self.devices:
            if device.comp_id not in comp_ids:
                raise ValueError(
                    f"Device '{device.id}': comp_id='{device.comp_id}' does not match any defined compartment."
                )

        # comps_ids of vents must exist in compartments ("OUTSIDE" is valid as second comp for WallVent)
        for vent in self.wall_vents:
            if vent.comps_ids[0] not in comp_ids:
                raise ValueError(
                    f"WallVent '{vent.id}': comps_ids[0]='{vent.comps_ids[0]}' does not match any defined compartment."
                )
            if vent.comps_ids[1] != "OUTSIDE" and vent.comps_ids[1] not in comp_ids:
                raise ValueError(
                    f"WallVent '{vent.id}': comps_ids[1]='{vent.comps_ids[1]}' does not match any defined compartment."
                )

        for cf_vent in self.ceiling_floor_vents:
            for i, cid in enumerate(cf_vent.comps_ids):
                if cid != "OUTSIDE" and cid not in comp_ids:
                    raise ValueError(
                        f"CeilingFloorVent '{cf_vent.id}': comps_ids[{i}]='{cid}' does not match any defined compartment."
                    )

        for m_vent in self.mechanical_vents:
            for i, cid in enumerate(m_vent.comps_ids):
                if cid != "OUTSIDE" and cid not in comp_ids:
                    raise ValueError(
                        f"MechanicalVent '{m_vent.id}': comps_ids[{i}]='{cid}' does not match any defined compartment."
                    )

        # comp_id of SurfaceConnection must exist in compartments
        for sc in self.surface_connections:
            if sc.comp_id not in comp_ids:
                raise ValueError(
                    f"SurfaceConnection: comp_id='{sc.comp_id}' does not match any defined compartment."
                )
            if sc.comp_ids not in comp_ids:
                raise ValueError(
                    f"SurfaceConnection: comp_ids='{sc.comp_ids}' does not match any defined compartment."
                )

        # comp_id of Visualization must exist in compartments (None means all compartments)
        for viz in self.visualizations:
            if viz.comp_id is not None and viz.comp_id not in comp_ids:
                raise ValueError(
                    f"Visualization: comp_id='{viz.comp_id}' does not match any defined compartment."
                )

        material_map = {m.id: m for m in self.material_properties}

        # material_id of Device/Compartment must exist in material_properties
        for device in self.devices:
            m_id = getattr(device, "material_id", None)
            # ("DEFAULT" is a built-in CFAST material for targets)
            if m_id not in {None, "DEFAULT"} and m_id not in material_ids:
                raise ValueError(
                    f"Device '{device.id}': material_id='{m_id}' does not match any defined material."
                )
            if device.type in {"PLATE", "CYLINDER"} and len(str(m_id).encode()) > 16:
                raise ValueError(
                    f"Device '{device.id}': material_id='{m_id}' is too long for a "
                    "target: the maximum is 16 characters (an accented letter counts "
                    "for 2). CFAST would not find the material, or use another one."
                )
            if (
                m_id is not None
                and (device.thickness or m_id in material_map)
                and device.type in {"PLATE", "CYLINDER"}
                and getattr(device, "depth_units", None) == "M"
                and device.temperature_depth is not None
            ):
                if device.thickness:
                    thickness = device.thickness
                else:
                    thickness = material_map[m_id].thickness
                if device.temperature_depth > thickness:
                    raise ValueError(
                        f"Device '{device.id}': temperature_depth={device.temperature_depth} m must not exceed "
                        f"the target thickness={thickness} m."
                    )

        for comp in self.compartments:
            for attr in ("ceiling_mat_id", "wall_mat_id", "floor_mat_id"):
                m_id = getattr(comp, attr, None)
                ids_to_check = (
                    m_id
                    if isinstance(m_id, list)
                    else ([m_id] if m_id is not None else [])
                )
                for mid in ids_to_check:
                    if mid != "OFF" and mid not in material_ids:
                        raise ValueError(
                            f"Compartment '{comp.id}': {attr}='{mid}' does not match any defined material."
                        )

        # device_id referenced in Fire or Vent must exist in devices
        for fire in self.fires:
            if fire.device_id is not None and fire.device_id not in device_ids:
                raise ValueError(
                    f"Fire '{fire.id}': device_id='{fire.device_id}' does not match any defined device."
                )

        for vent in self.wall_vents:
            if vent.device_id is not None and vent.device_id not in device_ids:
                raise ValueError(
                    f"WallVent '{vent.id}': device_id='{vent.device_id}' does not match any defined device."
                )

        for cf_vent in self.ceiling_floor_vents:
            if cf_vent.device_id is not None and cf_vent.device_id not in device_ids:
                raise ValueError(
                    f"CeilingFloorVent '{cf_vent.id}': device_id='{cf_vent.device_id}' does not match any defined device."
                )

        for m_vent in self.mechanical_vents:
            if m_vent.device_id is not None and m_vent.device_id not in device_ids:
                raise ValueError(
                    f"MechanicalVent '{m_vent.id}': device_id='{m_vent.device_id}' does not match any defined device."
                )

        comp_map = {c.id: c for c in self.compartments}

        # Fire position outside compartment dimensions
        for fire in self.fires:
            fire_comp = comp_map.get(fire.comp_id)
            if (
                fire_comp is not None
                and fire_comp.width is not None
                and fire_comp.depth is not None
                and len(fire.location) == 2
            ):
                x, y = fire.location
                # CFAST measures negative positions from the opposite wall
                if not (-fire_comp.width <= x <= fire_comp.width) or not (
                    -fire_comp.depth <= y <= fire_comp.depth
                ):
                    warnings.warn(
                        f"Fire '{fire.id}': location={fire.location} is outside compartment "
                        f"'{fire_comp.id}' dimensions ({fire_comp.width} x {fire_comp.depth}).",
                        UserWarning,
                        stacklevel=user_stacklevel(),
                    )

        # Device position outside compartment dimensions
        for device in self.devices:
            dev_comp = comp_map.get(device.comp_id)
            if (
                dev_comp is not None
                and dev_comp.width is not None
                and dev_comp.depth is not None
                and dev_comp.height is not None
                and len(device.location) == 3
            ):
                x, y, z = device.location
                # CFAST measures negative positions from the opposite wall or the ceiling
                if (
                    not (-dev_comp.width <= x <= dev_comp.width)
                    or not (-dev_comp.depth <= y <= dev_comp.depth)
                    or not (-dev_comp.height <= z <= dev_comp.height)
                ):
                    warnings.warn(
                        f"Device '{device.id}': location={device.location} is outside compartment "
                        f"'{dev_comp.id}' dimensions ({dev_comp.width} x {dev_comp.depth} x {dev_comp.height}).",
                        UserWarning,
                        stacklevel=user_stacklevel(),
                    )

        avail_fire_ids = {fire.id for fire in self.fires}
        for device in self.devices:
            if device.type in {"PLATE", "CYLINDER"}:
                if device.normal is None and device.surface_orientation is not None:
                    if (
                        device.surface_orientation
                        not in Device.VALID_SURFACE_ORIENTATIONS
                    ):
                        if device.surface_orientation not in avail_fire_ids:
                            raise ValueError(
                                f"Device '{device.id}': surface_orientation='{device.surface_orientation}' "
                                "is not a valid orientation and does not match any defined fire id."
                            )
