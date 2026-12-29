"""
CFAST input file parser module.

This module provides functionality to parse CFAST input files (.in) and convert them
back to CFASTModel objects using the various PyCFAST object.
"""

from __future__ import annotations

import math
import warnings
from pathlib import Path
from typing import Any

import f90nml  # type: ignore

from ..ceiling_floor_vent import CeilingFloorVent
from ..compartment import Compartment
from ..device import Device
from ..fire import Fire, FireDefinition
from ..material import Material
from ..mechanical_vent import MechanicalVent
from ..model import CFASTModel
from ..simulation_environment import SimulationEnvironment
from ..surface_connection import SurfaceConnection
from ..visualization import Visualization
from ..wall_vent import WallVent

# CFAST namelist block type constants
BLOCK_TYPE_HEAD = "HEAD"
BLOCK_TYPE_TIME = "TIME"
BLOCK_TYPE_INIT = "INIT"
BLOCK_TYPE_MISC = "MISC"
BLOCK_TYPE_DIAG = "DIAG"
BLOCK_TYPE_MATL = "MATL"
BLOCK_TYPE_COMP = "COMP"
BLOCK_TYPE_VENT = "VENT"
BLOCK_TYPE_FIRE = "FIRE"
BLOCK_TYPE_CHEM = "CHEM"
BLOCK_TYPE_TABL = "TABL"
BLOCK_TYPE_DEVC = "DEVC"
BLOCK_TYPE_CONN = "CONN"
BLOCK_TYPE_ISOF = "ISOF"
BLOCK_TYPE_SLCF = "SLCF"
BLOCK_TYPE_TAIL = "TAIL"

# Namelist groups that CFAST 8 no longer reads (silently ignored by CFAST 8)
# can be removed once CFAST 7 input files are no longer expected (after the CFAST 8 release)
REMOVED_IN_CFAST_8 = ("RAMP", "DUMP")

# VENT type constants
VENT_TYPE_WALL = "WALL"
VENT_TYPE_FLOOR = "FLOOR"
VENT_TYPE_CEILING = "CEILING"
VENT_TYPE_MECHANICAL = "MECHANICAL"


def _namelist_text(content: str) -> str:
    """Keep namelist groups, skipping free text before and between them.

    f90nml tokenizes headings too. An unmatched apostrophe there can swallow
    the next group. Only look for boundaries here, leaving values to f90nml.
    """
    lines = []
    in_group = False
    quote = None
    for line in content.removeprefix("\ufeff").splitlines():
        for i, char in enumerate(line):
            if quote:
                # A doubled delimiter closes and immediately reopens the quote.
                if char == quote:
                    quote = None
            elif char == "!":
                break
            elif char in "&$":
                if in_group and line[i + 1 : i + 4].upper() == "END":
                    in_group = False
                    break
                in_group = True
            elif not in_group:
                if not char.isspace():
                    line = line[:i]
                    break
            elif char in "'\"":
                quote = char
            elif char == "/":
                in_group = False
        lines.append(line)
    return "\n".join(lines)


class _NamelistParams(dict[str, Any]):
    """Parameters of a namelist block that remember which keys were read."""

    def __init__(self, params: dict[str, Any]) -> None:
        super().__init__(params)
        self.read_keys: set[str] = set()

    def __getitem__(self, key: str) -> Any:
        self.read_keys.add(key)
        return super().__getitem__(key)

    def get(self, key: str, default: Any = None) -> Any:
        self.read_keys.add(key)
        return super().get(key, default)


class CFASTParser:
    """Parser for CFAST input files (.in format).

    This class can read CFAST input files and convert them back to CFASTModel objects
    with all the component classes properly instantiated. The parser handles various
    CFAST namelist blocks including simulation environment, materials, compartments,
    vents, fires, and devices.

    Parameters
    ----------
    simulation_environment: SimulationEnvironment
        object containing simulation settings.
    material_properties: List[Material]
        List of Material objects.
    compartments: List[Compartment]
        List of Compartment objects.
    wall_vents: List[WallVent]
        List of WallVent objects.
    ceiling_floor_vents: List[CeilingFloorVent]
        List of CeilingFloorVent objects.
    mechanical_vents: List[MechanicalVent]
        List of MechanicalVent objects.
    fires: List[Fire]
        List of Fire objects.
    devices: List[Device]
        List of Device objects.
    surface_connections: List[SurfaceConnection]
        List of SurfaceConnection objects.
    visualizations: List[Visualization]
        List of Visualization objects.
    """

    def __init__(self) -> None:
        self.reset()

    def reset(self) -> None:
        """
        Reset parser state for parsing a new file.

        Clears all component lists and reinitializes the simulation environment.
        This method is called automatically when parsing a new file.
        """
        self.simulation_environment: SimulationEnvironment = SimulationEnvironment(
            title=""
        )
        self.material_properties: list[Material] = []
        self.compartments: list[Compartment] = []
        self.wall_vents: list[WallVent] = []
        self.ceiling_floor_vents: list[CeilingFloorVent] = []
        self.mechanical_vents: list[MechanicalVent] = []
        self.fires: list[Fire] = []
        self.devices: list[Device] = []
        self.surface_connections: list[SurfaceConnection] = []
        self.visualizations: list[Visualization] = []

        # &FIRE records are collected as pending instances while &CHEM / &TABL
        # records are collected per fire_id. They are joined into
        # Fire + FireDefinition objects in _finalize_fire_parsing().
        self._pending_fires: list[dict[str, Any]] = []
        self._fire_chem: dict[str, dict[str, Any]] = {}
        self._fire_data_rows: dict[str, list[list[float]]] = {}
        self._fire_labels: dict[str, list[str]] = {}

    def parse_file(
        self, file_path: str | Path, output_path: str | Path | None = None
    ) -> CFASTModel:
        """
        Parse a CFAST input file and return a CFASTModel object.

        Reads and parses a CFAST input file (.in format), extracting all namelist
        blocks and converting them to appropriate PyCFAST component objects.

        Parameters
        ----------
        file_path: str | Path
            Path to the CFAST input file (.in). Can be a string or Path object.
        output_path: str | Path | None, optional
            File name of the returned model, used by ``save()`` and ``run()``.
            Defaults to the input file name with ``_parsed`` before the extension
            (``PRS_D1.in`` gives ``PRS_D1_parsed.in``).


        Returns
        -------
        CFASTModel
            CFASTModel object with all components parsed from the file, including:
            - Simulation environment settings
            - Material properties
            - Compartment definitions
            - Vent configurations
            - Fire definitions
            - Device specifications

        Raises
        ------
        FileNotFoundError:
            If the input file doesn't exist at the specified path.
        ValueError:
            If the file format is invalid or required parameters are missing.
        """
        file_path = Path(file_path)
        if not file_path.exists():
            raise FileNotFoundError(f"Input file not found: {file_path}")

        self.reset()

        try:
            with open(file_path, encoding="utf-8") as f:
                content = f.read()
        except UnicodeDecodeError:
            try:
                with open(file_path, encoding="cp1252") as f:
                    content = f.read()
            except UnicodeDecodeError as e:
                raise ValueError(
                    f"Unknown encoding in {file_path}, save the file in UTF-8."
                ) from e

        content = _namelist_text(content)
        try:
            nml_data = f90nml.reads(content)
        except Exception as e:
            raise ValueError(f"Failed to parse CFAST file: {e}") from e

        self._parse_namelist_data(nml_data, content)

        if output_path is None:
            file_name = f"{file_path.stem}_parsed{file_path.suffix}"
        else:
            file_name = str(output_path)

        return CFASTModel(
            simulation_environment=self.simulation_environment,
            material_properties=self.material_properties,
            compartments=self.compartments,
            wall_vents=self.wall_vents,
            ceiling_floor_vents=self.ceiling_floor_vents,
            mechanical_vents=self.mechanical_vents,
            fires=self.fires,
            devices=self.devices,
            surface_connections=self.surface_connections,
            visualizations=self.visualizations,
            file_name=file_name,
        )

    def _parse_namelist_data(self, nml_data: dict, content: str) -> None:
        """
        Parse the namelist data dictionary from f90nml.

        Parameters
        ----------
        nml_data: dict
            Dictionary from f90nml.read() containing all namelist blocks.
        content: str
            String content of the CFAST input file.

        Raises
        ------
        ValueError:
            If an unknown block type is encountered or required data is missing.
        """
        clean_content = self._clean_content(content)
        # Create a dispatch table for block type handlers
        block_handlers = {
            BLOCK_TYPE_HEAD.lower(): self._parse_head_block,
            BLOCK_TYPE_TIME.lower(): self._parse_time_block,
            BLOCK_TYPE_INIT.lower(): self._parse_init_block,
            BLOCK_TYPE_MISC.lower(): self._parse_misc_block,
            BLOCK_TYPE_MATL.lower(): self._parse_material_block,
            BLOCK_TYPE_COMP.lower(): self._parse_compartment_block,
            BLOCK_TYPE_VENT.lower(): self._parse_vent_block,
            BLOCK_TYPE_FIRE.lower(): self._parse_fire_block,
            BLOCK_TYPE_CHEM.lower(): self._parse_chemistry_block,
            BLOCK_TYPE_TABL.lower(): self._parse_table_block,
            BLOCK_TYPE_DEVC.lower(): self._parse_device_block,
            BLOCK_TYPE_CONN.lower(): self._parse_connection_block,
            BLOCK_TYPE_ISOF.lower(): self._parse_isof_block,
            BLOCK_TYPE_SLCF.lower(): self._parse_slcf_block,
        }
        # can be removed once CFAST 7 input files are no longer expected (after the CFAST 8 release)
        removed_blocks = {name.lower() for name in REMOVED_IN_CFAST_8}
        warned_removed_blocks: set[str] = set()
        warned_keys: set[tuple[str, str]] = set()

        # Vents come last but we may need the height of a compartment, and CFAST
        # accepts the namelists in any order
        blocks = sorted(
            nml_data.items(), key=lambda block: block[0].upper() == BLOCK_TYPE_VENT
        )

        # f90nml returns a dictionary with namelist names as keys (lowercase)
        for block_name, block_data in blocks:
            block_name_lower = block_name.lower()

            if block_name_lower == BLOCK_TYPE_DIAG.lower():
                self._parse_diag_block(clean_content)
            elif block_name_lower == BLOCK_TYPE_TAIL.lower():
                continue  # TAIL block marks the end of the file
            elif block_name_lower in block_handlers:
                # Convert keys to uppercase for existing parsing methods
                params = _NamelistParams({k.upper(): v for k, v in block_data.items()})
                block_handlers[block_name_lower](params)
                self._warn_unread_keys(block_name.upper(), params, warned_keys)
            elif block_name_lower in removed_blocks:
                # Warn once per group name, even if the file repeats it
                if block_name_lower not in warned_removed_blocks:
                    warned_removed_blocks.add(block_name_lower)
                    warnings.warn(
                        f"&{block_name_lower.upper()} namelist is not supported "
                        "by CFAST 8 and was ignored.",
                        UserWarning,
                        stacklevel=2,
                    )
            else:
                warnings.warn(
                    f"Unknown block type '{block_name}' encountered, skipping.",
                    UserWarning,
                    stacklevel=2,
                )
        # Process fire hash map after all blocks are parsed
        self._finalize_fire_parsing()

    @staticmethod
    def _warn_unread_keys(
        block_name: str, params: _NamelistParams, warned_keys: set[tuple[str, str]]
    ) -> None:
        """Warn once per file about each key of a block that no handler has read."""
        for key in params:
            # FYI is a free comment, and PyCFAST always writes VERSION = 7700
            if key == "FYI" or (block_name, key) == (BLOCK_TYPE_HEAD, "VERSION"):
                continue
            if key in params.read_keys or (block_name, key) in warned_keys:
                continue
            warned_keys.add((block_name, key))
            warnings.warn(
                f"&{block_name}: key '{key}' is not supported by PyCFAST "
                "and is ignored.",
                UserWarning,
                stacklevel=3,
            )

    def _parse_diag_block(self, content: str) -> None:
        """Parse DIAG namelist block."""
        try:
            diag_lines = next(
                line
                for line in content.splitlines()
                if line.strip().startswith("&DIAG")
            )
            self.simulation_environment.extra_custom = diag_lines
        except StopIteration:
            # No DIAG block found
            pass

    def _remap_data_rows(
        self, fire_id: str, rows: list[list[float]]
    ) -> list[list[float]]:
        """Remap data rows from label order to the 9-column layout."""
        labels = self._fire_labels.get(fire_id)
        if labels is None:
            return rows

        # Unknown labels are ignored and absent columns get 0.0, the &CHEM default
        canonical = FireDefinition.LABELS
        label_to_src = {label: i for i, label in enumerate(labels)}

        remapped = []
        for row in rows:
            new_row = [0.0] * len(canonical)
            for canon_i, canon_label in enumerate(canonical):
                src_i = label_to_src.get(canon_label)
                if src_i is not None and src_i < len(row):
                    new_row[canon_i] = row[src_i]
            remapped.append(new_row)
        return remapped

    def _finalize_fire_parsing(self) -> None:
        """
        Join &FIRE instances with their &CHEM / &TABL definitions.

        This method is called after all blocks are parsed. A :class:`FireDefinition`
        is built per unique ``fire_id`` (from its CHEM chemistry and TABL data rows)
        and shared by every :class:`Fire` instance that references it.
        """
        definitions: dict[str, FireDefinition] = {}

        def _definition_for(fire_id: str) -> FireDefinition:
            if fire_id not in definitions:
                if fire_id not in self._fire_chem:
                    raise ValueError(f"Fire '{fire_id}' has no matching &CHEM block.")
                rows = self._fire_data_rows.get(fire_id)
                if not rows:
                    raise ValueError(f"Fire '{fire_id}' has no matching &TABL data.")
                definitions[fire_id] = FireDefinition(
                    fire_id=fire_id,
                    data_table=self._remap_data_rows(fire_id, rows),
                    _from_namelist=True,
                    **self._fire_chem[fire_id],
                )
                table = definitions[fire_id].data_table
                if len({row[0] for row in table}) < len(table):
                    warnings.warn(
                        f"Fire '{fire_id}' has repeated TIME values. All rows are "
                        "preserved in input order. Check the curve before interpolation.",
                        UserWarning,
                        stacklevel=3,
                    )
            return definitions[fire_id]

        for instance in self._pending_fires:
            fire = Fire(
                id=instance["id"],
                comp_id=instance["comp_id"],
                location=instance["location"],
                ignition_criterion=instance.get("ignition_criterion"),
                set_point=instance.get("set_point"),
                device_id=instance.get("device_id"),
                definition=_definition_for(instance["fire_id"]),
            )
            self.fires.append(fire)

    def _clean_content(self, content: str) -> str:
        """
        Clean content by removing comments and extra whitespace, joining lines inside blocks.

        Processes the raw input file content by:
        - Removing comment lines (starting with !!)
        - Removing empty lines
        - Joining continuation lines within namelist blocks
        - Preserving block structure

        Parameters
        ----------
        content: str
            Raw content from the CFAST input file.

        Returns
        -------
        str
            Cleaned content string ready for block extraction.
        """
        cleaned_lines = []
        in_block = False
        block_lines: list[str] = []
        for line in content.splitlines():
            stripped = line.strip()
            if not stripped or stripped.startswith("!!"):
                continue
            if stripped.startswith("&"):
                in_block = True
                if block_lines:
                    # Should not happen, but flush if needed
                    cleaned_lines.append(" ".join(block_lines))
                    block_lines = []
                block_lines.append(stripped)
            elif stripped == "/":
                if in_block:
                    block_lines.append(stripped)
                    cleaned_lines.append(" ".join(block_lines))
                    block_lines = []
                    in_block = False
                else:
                    cleaned_lines.append(stripped)
            else:
                if in_block:
                    block_lines.append(stripped)
                else:
                    cleaned_lines.append(stripped)
        if block_lines:
            cleaned_lines.append(" ".join(block_lines))
        return "\n".join(cleaned_lines)

    def _get_param(
        self,
        params: dict,
        key: str,
        default: Any = None,
        required: bool = False,
        param_type: type | None = None,
    ) -> Any:
        """
        Extract and validate parameter from parsed namelist parameters.

        Parameters
        ----------
        params: dict
            Dictionary of parsed parameters from a namelist block.
        key: str
            Parameter name to retrieve (case-sensitive).
        default: Any
            Default value to return if parameter is not found.
        required: bool
            If True, raises ValueError if parameter is missing.
        param_type: type | None
            Optional type to convert the parameter value to.

        Returns
        -------
        Any
            Parameter value, optionally converted to specified type.

        Raises
        ------
        ValueError:
            If required parameter is missing or type conversion fails.
        """
        value = params.get(key, default)
        # Fortran character comparisons ignore trailing blanks, including
        # those in each entry of an array of compartment or material IDs.
        if key == "ID" or key.endswith(("_ID", "_IDS")):
            if isinstance(value, str):
                value = value.rstrip(" ")
            elif isinstance(value, list):
                value = [v.rstrip(" ") if isinstance(v, str) else v for v in value]
        if required and value is None:
            raise ValueError(f"Missing required parameter: {key}")
        if param_type is list and isinstance(value, str | int | float):
            value = [value]
        if param_type and value is not None:
            try:
                value = param_type(value)
            except Exception as err:
                raise ValueError(
                    f"Parameter {key} could not be converted to {param_type}: {value}"
                ) from err
        return value

    @staticmethod
    def _normalize_comp_ids(comp_ids: Any) -> list[str]:
        """
        Normalize compartment IDs to ensure they are always returned as a list of strings.

        Parameters
        ----------
        comp_ids: Any
            Compartment IDs in various formats (str, list, None, etc.).

        Returns
        -------
        list[str]
            List of compartment ID strings. Empty list if input is None.
        """
        if isinstance(comp_ids, str):
            return [comp_ids]
        elif comp_ids is None:
            return []
        elif not isinstance(comp_ids, list):
            return list(comp_ids)
        return comp_ids

    @staticmethod
    def _visualization_comp_id(comp_id: str | None) -> str | None:
        """Map ``COMP_ID = 'NULL'``, which CFAST reads as all compartments, to None."""
        return None if comp_id == "NULL" else comp_id

    def _extract_params(
        self, params: dict, param_map: dict[str, dict[str, Any]]
    ) -> dict[str, Any]:
        """
        Extract and validate multiple parameters using a parameter mapping.

        This method provides a way to extract multiple parameters
        from a namelist block using a declarative parameter mapping approach.

        Parameters
        ----------
        params: dict
            Dictionary of parsed parameters from a namelist block.
        param_map: dict[str, dict[str, Any]]
            Dictionary mapping target parameter names to their extraction config.
            Each config dict can contain:
            - 'source': Source parameter name (defaults to target name if not provided)
            - 'required': Whether parameter is required (default: False)
            - 'default': Default value if parameter is missing
            - 'type': Type to convert parameter to
            - 'transform': Optional function to transform the value

        Returns
        -------
        dict[str, Any]
            Dictionary of extracted and validated parameters ready for object construction.

        Raises
        ------
        ValueError:
            If required parameter is missing or type conversion fails.
        """
        extracted = {}

        for target_name, config in param_map.items():
            source_name = config.get("source", target_name.upper())
            required = config.get("required", False)
            default = config.get("default")
            param_type = config.get("type")
            transform = config.get("transform")

            value = self._get_param(
                params,
                source_name,
                default=default,
                required=required,
                param_type=param_type,
            )

            if transform and value is not None:
                try:
                    value = transform(value)
                except Exception as err:
                    raise ValueError(
                        f"Failed to transform parameter {source_name}: {err}"
                    ) from err

            extracted[target_name] = value

        return extracted

    def _parse_head_block(self, params: dict[str, Any]) -> None:
        """Parse HEAD namelist block."""
        if "TITLE" in params:
            self.simulation_environment.title = params.get("TITLE", "")

    def _parse_time_block(self, params: dict[str, Any]) -> None:
        """Parse TIME namelist block."""
        if "SIMULATION" in params:
            self.simulation_environment.time_simulation = params["SIMULATION"]
        if "PRINT" in params:
            self.simulation_environment.print = params["PRINT"]
        if "SMOKEVIEW" in params:
            self.simulation_environment.smokeview = params["SMOKEVIEW"]
        if "SPREADSHEET" in params:
            self.simulation_environment.spreadsheet = params["SPREADSHEET"]

    def _parse_init_block(self, params: dict[str, Any]) -> None:
        """Parse INIT namelist block."""
        if "PRESSURE" in params:
            self.simulation_environment.init_pressure = params["PRESSURE"]
        if "RELATIVE_HUMIDITY" in params:
            self.simulation_environment.relative_humidity = params["RELATIVE_HUMIDITY"]
        if "INTERIOR_TEMPERATURE" in params:
            self.simulation_environment.interior_temperature = params[
                "INTERIOR_TEMPERATURE"
            ]
        if "EXTERIOR_TEMPERATURE" in params:
            self.simulation_environment.exterior_temperature = params[
                "EXTERIOR_TEMPERATURE"
            ]
        if "INTERIOR_O2_MASS_FRACTION" in params:
            self.simulation_environment.interior_o2_mass_fraction = params[
                "INTERIOR_O2_MASS_FRACTION"
            ]
        if "EXTERIOR_O2_MASS_FRACTION" in params:
            self.simulation_environment.exterior_o2_mass_fraction = params[
                "EXTERIOR_O2_MASS_FRACTION"
            ]

    def _parse_misc_block(self, params: dict[str, Any]) -> None:
        """Parse MISC namelist block."""
        if "ADIABATIC" in params:
            self.simulation_environment.adiabatic = bool(params["ADIABATIC"])
        if "MAX_TIME_STEP" in params:
            self.simulation_environment.max_time_step = params["MAX_TIME_STEP"]
        if "LOWER_OXYGEN_LIMIT" in params:
            self.simulation_environment.lower_oxygen_limit = params[
                "LOWER_OXYGEN_LIMIT"
            ]
        if "MAX_ITERATION" in params:
            self.simulation_environment.max_iteration = int(params["MAX_ITERATION"])
        if "SPECIFIC_EXTINCTION" in params:
            self.simulation_environment.specific_extinction = params[
                "SPECIFIC_EXTINCTION"
            ]

    def _parse_material_block(self, params: dict[str, Any]) -> None:
        """Parse MATL namelist block."""
        param_map = {
            "id": {"source": "ID", "required": True, "type": str},
            "material": {"source": "MATERIAL", "default": "NULL", "type": str},
            "conductivity": {"source": "CONDUCTIVITY", "required": True, "type": float},
            "density": {"source": "DENSITY", "required": True, "type": float},
            "specific_heat": {
                "source": "SPECIFIC_HEAT",
                "required": True,
                "type": float,
            },
            "thickness": {"source": "THICKNESS", "required": True, "type": float},
            "emissivity": {"source": "EMISSIVITY", "required": True, "type": float},
        }
        material_params = self._extract_params(params, param_map)
        material = Material(**material_params)
        self.material_properties.append(material)

    def _parse_compartment_block(self, params: dict[str, Any]) -> None:
        """Parse COMP namelist block."""

        def extract_origin_coords(
            origin_list: list[float],
        ) -> tuple[float, float, float]:
            if not origin_list or len(origin_list) < 3:
                raise ValueError("ORIGIN must contain at least 3 coordinates [x, y, z]")
            return origin_list[0], origin_list[1], origin_list[2]

        def extract_grid(grid_list: list[int]) -> tuple[int, int, int]:
            if not grid_list or len(grid_list) < 3:
                raise ValueError("GRID must contain at least 3 values [x, y, z]")
            return int(grid_list[0]), int(grid_list[1]), int(grid_list[2])

        param_map: dict[str, dict[str, Any]] = {
            "id": {"source": "ID", "required": True, "type": str},
            "width": {"source": "WIDTH", "required": True, "type": float},
            "depth": {"source": "DEPTH", "required": True, "type": float},
            "height": {"source": "HEIGHT", "required": True, "type": float},
            "ceiling_mat_id": {"source": "CEILING_MATL_ID", "default": "OFF"},
            "ceiling_thickness": {"source": "CEILING_THICKNESS"},
            "wall_mat_id": {"source": "WALL_MATL_ID", "default": "OFF"},
            "wall_thickness": {"source": "WALL_THICKNESS"},
            "floor_mat_id": {"source": "FLOOR_MATL_ID", "default": "OFF"},
            "floor_thickness": {"source": "FLOOR_THICKNESS"},
            "shaft": {"source": "SHAFT", "type": bool},
            "hall": {"source": "HALL", "type": bool},
            "leak_area_ratio": {"source": "LEAK_AREA_RATIO", "type": list},
            "flow_coefficient": {"source": "FLOW_COEFFICIENT", "type": float},
            "cross_sect_areas": {"source": "CROSS_SECT_AREAS", "type": list},
            "cross_sect_heights": {"source": "CROSS_SECT_HEIGHTS", "type": list},
            "grid": {
                "source": "GRID",
                "default": (50, 50, 50),
                "type": list,
                "transform": extract_grid,
            },
            "_origin": {
                "source": "ORIGIN",
                "required": True,
                "type": list,
                "transform": extract_origin_coords,
            },
        }

        compartment_params = self._extract_params(params, param_map)

        origin_x, origin_y, origin_z = compartment_params.pop("_origin")
        compartment_params.update(
            {"origin_x": origin_x, "origin_y": origin_y, "origin_z": origin_z}
        )

        compartment = Compartment(**compartment_params)
        self.compartments.append(compartment)

    def _parse_vent_block(self, params: dict[str, Any]) -> None:
        """Parse VENT namelist block."""
        vent_type = params.get("TYPE", "").upper()

        if vent_type == VENT_TYPE_WALL:
            self._parse_wall_vent(params)
        elif vent_type in (VENT_TYPE_FLOOR, VENT_TYPE_CEILING):
            self._parse_ceiling_floor_vent(params)
        elif vent_type == VENT_TYPE_MECHANICAL:
            self._parse_mechanical_vent(params)
        else:
            raise ValueError(f"Unknown vent type: {vent_type}")

    def _parse_wall_vent(self, params: dict[str, Any]) -> None:
        """Parse wall vent parameters and create WallVent object."""
        param_map = {
            "id": {"source": "ID", "required": True, "type": str},
            "comps_ids": {
                "source": "COMP_IDS",
                "default": [],
                "type": list,
                "transform": self._normalize_comp_ids,
            },
            "bottom": {"source": "BOTTOM", "required": True, "type": float},
            "height": {"source": "HEIGHT", "default": 0, "type": float},
            "width": {"source": "WIDTH", "required": True, "type": float},
            "face": {"source": "FACE", "default": "", "type": str},
            "offset": {"source": "OFFSET", "default": 0, "type": float},
            "open_close_criterion": {"source": "CRITERION", "type": str},
            "time": {"source": "T", "type": list},
            "fraction": {"source": "F", "type": list},
            "set_point": {"source": "SETPOINT", "type": float},
            "device_id": {"source": "DEVC_ID", "type": str},
            "pre_fraction": {"source": "PRE_FRACTION", "type": float},
            "post_fraction": {"source": "POST_FRACTION", "type": float},
            "flow_coefficient": {"source": "FLOW_COEFFICIENT", "type": float},
        }

        vent_params = self._extract_params(params, param_map)

        top = self._get_param(params, "TOP", param_type=float) or 0.0
        # CFAST ignores HEIGHT when TOP is not 0
        if top != 0:
            bottom = vent_params["bottom"]
            if top < 0 or bottom < 0:
                # Negative values are relative to the ceiling of the vent's first
                # compartment
                comps_ids = vent_params["comps_ids"]
                ceiling = next(
                    (c.height for c in self.compartments if c.id in comps_ids[:1]),
                    None,
                )
                if ceiling is None:
                    raise ValueError(
                        f"Wall vent '{vent_params['id']}': a negative TOP or BOTTOM "
                        "needs the height of the first compartment, which is not "
                        f"defined: {comps_ids}."
                    )
                if top < 0:
                    top += ceiling
                if bottom < 0:
                    bottom += ceiling
            height = top - bottom
            # Rounding can put BOTTOM + HEIGHT just above the ceiling, which makes
            # CFAST stop
            if bottom + height > top:
                height = math.nextafter(height, 0)
            vent_params["height"] = height

        vent = WallVent(**vent_params)
        self.wall_vents.append(vent)

    def _parse_ceiling_floor_vent(self, params: dict[str, Any]) -> None:
        """Parse ceiling/floor vent parameters and create CeilingFloorVent object."""
        param_map = {
            "id": {"source": "ID", "required": True, "type": str},
            "comps_ids": {
                "source": "COMP_IDS",
                "default": [],
                "type": list,
                "transform": self._normalize_comp_ids,
            },
            "area": {"source": "AREA", "default": 0.0, "type": float},
            "shape": {"source": "SHAPE", "default": "ROUND", "type": str},
            "offsets": {"source": "OFFSETS", "default": [0, 0], "type": list},
            "open_close_criterion": {"source": "CRITERION", "type": str},
            "time": {"source": "T", "type": list},
            "fraction": {"source": "F", "type": list},
            "set_point": {"source": "SETPOINT", "type": float},
            "device_id": {"source": "DEVC_ID", "type": str},
            "pre_fraction": {"source": "PRE_FRACTION", "type": float},
            "post_fraction": {"source": "POST_FRACTION", "type": float},
        }

        vent_params = self._extract_params(params, param_map)
        vent = CeilingFloorVent(**vent_params)
        self.ceiling_floor_vents.append(vent)

    def _parse_mechanical_vent(self, params: dict[str, Any]) -> None:
        """Parse mechanical vent parameters and create MechanicalVent object."""
        param_map = {
            "id": {"source": "ID", "required": True, "type": str},
            "comps_ids": {
                "source": "COMP_IDS",
                "default": [],
                "type": list,
                "transform": self._normalize_comp_ids,
            },
            "area": {"source": "AREAS", "default": [0, 0], "type": list},
            "heights": {"source": "HEIGHTS", "default": [0, 0], "type": list},
            "orientations": {
                "source": "ORIENTATIONS",
                "default": ["VERTICAL", "VERTICAL"],
                "type": list,
            },
            "flow": {"source": "FLOW", "default": 0.0, "type": float},
            "cutoffs": {"source": "CUTOFFS", "default": [200, 300], "type": list},
            "offsets": {"source": "OFFSETS", "default": [0, 0], "type": list},
            "filter_time": {"source": "FILTER_TIME", "type": float},
            "filter_efficiency": {"source": "FILTER_EFFICIENCY", "type": float},
            "open_close_criterion": {"source": "CRITERION", "type": str},
            "time": {"source": "T", "type": list},
            "fraction": {"source": "F", "type": list},
            "set_point": {"source": "SETPOINT", "type": float},
            "device_id": {"source": "DEVC_ID", "type": str},
            "pre_fraction": {"source": "PRE_FRACTION", "type": float},
            "post_fraction": {"source": "POST_FRACTION", "type": float},
        }

        vent_params = self._extract_params(params, param_map)
        vent = MechanicalVent(**vent_params)
        self.mechanical_vents.append(vent)

    def _parse_fire_block(self, params: dict[str, Any]) -> None:
        """Parse FIRE namelist block."""
        param_map = {
            "id": {"source": "ID", "required": True, "type": str},
            "comp_id": {"source": "COMP_ID", "required": True, "type": str},
            "fire_id": {"source": "FIRE_ID", "required": True, "type": str},
            "location": {"source": "LOCATION", "required": True, "type": list},
            "ignition_criterion": {"source": "IGNITION_CRITERION", "type": str},
            "set_point": {"source": "SETPOINT", "type": str},
            "device_id": {"source": "DEVC_ID", "type": str},
        }

        fire_params = self._extract_params(params, param_map)
        self._pending_fires.append(fire_params)
        self._fire_data_rows.setdefault(fire_params["fire_id"], [])

    def _parse_chemistry_block(self, params: dict[str, Any]) -> None:
        """Parse CHEM namelist block for fire chemistry."""
        fire_id = self._get_param(params, "ID", required=True, param_type=str)

        param_map = {
            "carbon": {"source": "CARBON", "required": True, "type": float},
            "chlorine": {"source": "CHLORINE", "default": 0, "type": float},
            "hydrogen": {"source": "HYDROGEN", "required": True, "type": float},
            "nitrogen": {"source": "NITROGEN", "default": 0, "type": float},
            "oxygen": {"source": "OXYGEN", "default": 0, "type": float},
            "heat_of_combustion": {
                "source": "HEAT_OF_COMBUSTION",
                "required": True,
                "type": float,
            },
            "radiative_fraction": {
                "source": "RADIATIVE_FRACTION",
                "required": True,
                "type": float,
            },
        }

        self._fire_chem[fire_id] = self._extract_params(params, param_map)

    def _parse_table_block(self, params: dict[str, Any]) -> None:
        """Parse TABL namelist block for fire data tables."""
        if "LABELS" in params:
            fire_id = self._get_param(params, "ID", required=True, param_type=str)
            labels = params["LABELS"]
            if isinstance(labels, str):
                labels = [labels]
            labels = [label.rstrip(" ").upper() for label in labels]
            if "TIME" not in labels:
                raise ValueError(f"TABL '{fire_id}': LABELS must include 'TIME'.")
            self._fire_labels[fire_id] = labels
            return

        if "DATA" in params:
            param_map = {
                "fire_id": {
                    "source": "ID",
                    "required": True,
                    "type": str,
                },  # same as FIRE_ID
                "data_row": {"source": "DATA", "required": True, "type": list},
            }

            table_params = self._extract_params(params, param_map)
            fire_id = table_params["fire_id"]
            current_row = table_params["data_row"]

            self._fire_data_rows.setdefault(fire_id, []).append(current_row)

    def _parse_device_block(self, params: dict[str, Any]) -> None:
        """Parse DEVC namelist block."""
        device_type = self._get_param(params, "TYPE", required=True, param_type=str)

        if device_type in {"CYLINDER", "PLATE"}:
            param_map = {
                "id": {"source": "ID", "required": True, "type": str},
                "comp_id": {"source": "COMP_ID", "required": True, "type": str},
                "location": {"source": "LOCATION", "required": True, "type": list},
                "type": {"default": device_type},
                "material_id": {"source": "MATL_ID", "required": True, "type": str},
                "surface_orientation": {"source": "SURFACE_ORIENTATION", "type": str},
                "normal": {"source": "NORMAL", "type": list},
                "thickness": {"source": "THICKNESS", "type": float},
                "temperature_depth": {
                    "source": "TEMPERATURE_DEPTH",
                    "default": 0.5,
                    "type": float,
                },
                "depth_units": {
                    "source": "DEPTH_UNITS",
                    "default": "FRACTION",
                    "type": str,
                },
                "adiabatic": {"source": "ADIABATIC_TARGET", "type": bool},
                "convection_coefficients": {
                    "source": "CONVECTION_COEFFICIENTS",
                    "type": list,
                },
            }
            device_params = self._extract_params(params, param_map)
            # CFAST initialize_targets uses its built-in material for a blank ID.
            if device_params["material_id"] == "":
                device_params["material_id"] = "DEFAULT"
            # Used by a NIST verification file, CFAST reads it as meters
            if device_params["depth_units"] == "DISTANCE":
                device_params["depth_units"] = "M"
            device = Device(**device_params)

        elif device_type == "HEAT_DETECTOR":
            param_map = {
                "id": {"source": "ID", "required": True, "type": str},
                "comp_id": {"source": "COMP_ID", "required": True, "type": str},
                "location": {"source": "LOCATION", "required": True, "type": list},
                "setpoint": {"source": "SETPOINT", "required": True, "type": float},
                "rti": {"source": "RTI", "required": True, "type": float},
            }
            device_params = self._extract_params(params, param_map)
            device = Device.create_heat_detector(**device_params)

        elif device_type == "SMOKE_DETECTOR":
            param_map = {
                "id": {"source": "ID", "required": True, "type": str},
                "comp_id": {"source": "COMP_ID", "required": True, "type": str},
                "location": {"source": "LOCATION", "required": True, "type": list},
                "obscuration": {
                    "source": "SETPOINT",
                    "default": 23.9334605082804,
                    "type": float,
                },
            }
            device_params = self._extract_params(params, param_map)
            if "SETPOINT" not in params and "SETPOINTS" in params:
                smoldering, flaming = (float(v) for v in params["SETPOINTS"])
                if smoldering != flaming:
                    warnings.warn(
                        f"SMOKE_DETECTOR '{device_params['id']}': separate smoldering "
                        f"and flaming SETPOINTS are not supported, using the flaming "
                        f"value {flaming} %/m.",
                        UserWarning,
                        stacklevel=2,
                    )
                device_params["obscuration"] = flaming
            device = Device.create_smoke_detector(**device_params)

        elif device_type == "SPRINKLER":
            param_map = {
                "id": {"source": "ID", "required": True, "type": str},
                "comp_id": {"source": "COMP_ID", "required": True, "type": str},
                "location": {"source": "LOCATION", "required": True, "type": list},
                "setpoint": {"source": "SETPOINT", "required": True, "type": float},
                "rti": {"source": "RTI", "required": True, "type": float},
                "spray_density": {
                    "source": "SPRAY_DENSITY",
                    "required": True,
                    "type": float,
                },
            }
            device_params = self._extract_params(params, param_map)
            device = Device.create_sprinkler(**device_params)

        else:
            raise ValueError(f"Unknown device type: {device_type}")

        self.devices.append(device)

    def _parse_connection_block(self, params: dict[str, Any]) -> None:
        """Parse a CONNECTION namelist block."""
        conn_type = self._get_param(params, "TYPE", required=True, param_type=str)

        if conn_type == "WALL":
            param_map = {
                "comp_id": {"source": "COMP_ID", "required": True, "type": str},
                "comp_ids": {"source": "COMP_IDS", "required": True, "type": str},
                "fraction": {"source": "F", "required": True, "type": float},
            }
            conn_params = self._extract_params(params, param_map)
            surface_connection = SurfaceConnection.wall_connection(**conn_params)

        elif conn_type == "FLOOR":
            param_map = {
                "comp_id": {"source": "COMP_ID", "required": True, "type": str},
                "comp_ids": {"source": "COMP_IDS", "required": True, "type": str},
            }
            conn_params = self._extract_params(params, param_map)
            surface_connection = SurfaceConnection.ceiling_floor_connection(
                **conn_params
            )

        else:
            raise ValueError(f"Unknown Surface Connections type: {conn_type}")

        self.surface_connections.append(surface_connection)

    def _parse_isof_block(self, params: dict[str, Any]) -> None:
        """Parse an ISOF (isosurface visualization) namelist block."""
        param_map = {
            "value": {"source": "VALUE", "required": True, "type": float},
            "comp_id": {
                "source": "COMP_ID",
                "type": str,
                "transform": self._visualization_comp_id,
            },
        }
        isof_params = self._extract_params(params, param_map)
        self.visualizations.append(Visualization.isosurface(**isof_params))

    def _parse_slcf_block(self, params: dict[str, Any]) -> None:
        """Parse a SLCF (slice file visualization) namelist block."""
        domain = self._get_param(params, "DOMAIN", required=True, param_type=str)

        if domain == "2-D":
            param_map = {
                "plane": {"source": "PLANE", "required": True, "type": str},
                "position": {"source": "POSITION", "default": 0.0, "type": float},
                "comp_id": {
                    "source": "COMP_ID",
                    "type": str,
                    "transform": self._visualization_comp_id,
                },
            }
            slcf_params = self._extract_params(params, param_map)
            visualization = Visualization.slice_2d(**slcf_params)

        elif domain == "3-D":
            comp_id = self._get_param(params, "COMP_ID", param_type=str)
            visualization = Visualization.slice_3d(
                comp_id=self._visualization_comp_id(comp_id)
            )

        else:
            raise ValueError(f"Unknown SLCF domain: {domain}")

        self.visualizations.append(visualization)


def parse_cfast_file(
    file_path: str | Path, output_path: str | Path | None = None
) -> CFASTModel:
    """
    Parse a CFAST input file and return a CFASTModel object.

    Convenience function that creates a CFASTParser instance and parses
    the specified file in one call. This is the recommended way to parse
    CFAST input files for most use cases.

    Parameters
    ----------
    file_path: str | Path
        Path to the CFAST input file (.in). Can be string or Path object.
    output_path: str | Path | None
        File name of the returned model, used by ``save()`` and ``run()``.
        Defaults to the input file name with ``_parsed`` before the extension
        (``PRS_D1.in`` gives ``PRS_D1_parsed.in``).

    Returns
    -------
    CFASTModel
        CFASTModel object with all components parsed from the file, including
        simulation environment, materials, compartments, vents, fires, and devices.

    Raises
    ------
    FileNotFoundError:
        If the input file doesn't exist.
    ValueError:
        If the file format is invalid or required parameters are missing.

    Examples
    --------
    >>> parse_cfast_file("examples/data/PRS_D1.in")
    CFASTModel(file_name='PRS_D1_parsed.in', compartments=2, fires=1, wall_vents=3, ...
    """
    parser = CFASTParser()
    return parser.parse_file(file_path, output_path)
