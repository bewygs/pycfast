"""
Compartment definition module for CFAST simulations.

This module provides the Compartment class for defining the size, position,
materials of construction, and flow characteristics for the compartments in
the CFAST simulation.
"""

from __future__ import annotations

from ._base_component import CFASTComponent
from .utils.namelist import INT_TYPES, NamelistRecord


def _as_list(val: str | float | list | None) -> list:
    if val is None:
        return []
    return val if isinstance(val, list) else [val]


class Compartment(CFASTComponent):
    """
    Defines the size, position, materials of construction, and flow characteristics for compartments.

    The Compartment page defines the size, position, materials of construction, and flow
    characteristics for the compartments in the simulation. In order to model a fire scenario,
    the size and position of each compartment relevant to the scenario must be specified. For a
    compartment, the width, depth, compartment height and height of the floor of the compartment
    provide this specification. The maximum number of compartments for version 7 is 100. The usual
    assumption is that compartments are rectangular parallelepipeds. However, the CFAST model can
    accommodate odd shapes as equivalent floor area parallelepipeds or with a cross-sectional area
    that varies with height.

    Parameters
    ----------
    id : str
        Compartments are identified by a unique alphanumeric name. This may be as simple as
        a single character or number, or a description of the compartment.
    width : float, optional
        Specifies the width of the compartment as measured on the X axis from the origin
        (0,0,0) of the compartment. Default units: m, default value: 3.6 m.
    depth : float, optional
        Specifies the depth of the compartment as measured on the Y axis from the origin
        (0,0,0) of the compartment. Default units: m, default value: 2.4 m.
    height : float, optional
        Specifies the height of the compartment as measured on the Z axis from the origin
        (0,0,0) of the compartment. Default units: m, default value: 2.4 m.
    origin_x : float, optional
        Specifies the absolute x coordinate of the lower, left, front corner of the room.
        All absolute positions for all compartments must be greater than or equal to zero,
        i.e., negative numbers are not allowed for these inputs. Important in positioning
        the compartments for visualization in Smokeview. Default units: m, default value: 0.0 m.
    origin_y : float, optional
        Specifies the absolute y coordinate of the lower, left, front corner of the room.
        All absolute positions for all compartments must be greater than or equal to zero,
        i.e., negative numbers are not allowed for these inputs. Important in positioning
        the compartments for visualization in Smokeview. Default units: m, default value: 0.0 m.
    origin_z : float, optional
        Specifies the height of the floor of each compartment with respect to station elevation
        specified by the internal ambient conditions reference height parameter. The reference
        point must be the same for all elevations in the input data. All absolute positions
        for all compartments must be greater than or equal to zero, i.e., negative numbers are
        not allowed for these inputs. Default units: m, default value: 0.0 m.
    ceiling_mat_id : str or list[str], optional
        Material ID(s) from the thermal properties from the Materials tab to define the ceiling
        surface of the compartment. Up to three materials can be used to define the layer(s)
        of the ceiling surface. The innermost layer is specified first. Default value: Off.
    ceiling_thickness : float or list[float], optional
        Thickness of each of the layers of the ceiling surface. Must match the number of
        materials in ``ceiling_mat_id``. Default units: m, default value: thickness of
        material specified on the Materials tab.
    wall_mat_id : str or list[str], optional
        Material ID(s) from the thermal properties from the Materials tab to define the wall
        surface of the compartment. Up to three materials can be used to define the layer(s)
        of the wall surface. The innermost layer is specified first. Default value: Off.
    wall_thickness : float or list[float], optional
        Thickness of each of the layers of the wall surface. Must match the number of
        materials in ``wall_mat_id``. Default units: m, default value: thickness of
        material specified on the Materials tab.
    floor_mat_id : str or list[str], optional
        Material ID(s) from the thermal properties from the Materials tab to define the floor
        surface of the compartment. Up to three materials can be used to define the layer(s)
        of the floor surface. The innermost layer is specified first. Default value: Off.
    floor_thickness : float or list[float], optional
        Thickness of each of the layers of the floor surface. Must match the number of
        materials in ``floor_mat_id``. Default units: m, default value: thickness of
        material specified on the Materials tab.
    shaft : bool, optional
        For tall compartments or those removed from the room of fire origin, the compartment
        may be modeled as a single, well-mixed zone rather than the default two-zone assumption.
        A single zone approximation is appropriate for smoke flow far from a fire source. Examples
        are elevators, shafts, complex stairwells, or compartments far from the fire.
    hall : bool, optional
        By specifying the compartment as a corridor, the ceiling jet temperature is calculated
        with a different empirical correlation that results in a somewhat higher temperature near
        the ceiling. This will impact, for example, detectors, sprinkler, and targets near the
        ceiling in corridors.
    leak_area_ratio : tuple[float, float] or tuple[float, float, float], optional
        CFAST can automatically calculate leakage between one or more compartments and the outdoors.
        Leakage is specified as a leakage area per unit wall, floor and ceiling area.
        Format: (Wall Leakage, Floor Leakage) or (Wall Leakage, Floor Leakage, Ceiling
        Leakage). The ceiling value requires CFAST 8, CFAST 7 does not support it.
        Default units: m²/m².
    cross_sect_areas : list[float], optional
        Cross-sectional area at the corresponding height for variable cross-sectional area
        compartments. Used for defining compartment properties for spaces which are not
        rectangular in area. Default units: m².
    cross_sect_heights : list[float], optional
        Height off the floor of the compartment for variable cross-sectional area definition.
        Cross-sectional area values should be input in order by ascending height. Default units: m.
    grid : tuple[int, int, int], optional
        Number of Smokeview slice-file data points along the compartment's X, Y and
        Z axes: (grid_x, grid_y, grid_z). Increasing these values can dramatically
        slow simulation execution, since the gas temperature and velocity are
        evaluated at each grid location whenever a Smokeview output is written.
        The default is appropriate for most simulations. Default units: n/a,
        default value: (50, 50, 50).
    flow_coefficient : float, optional
        Flow coefficient derived from a blower door test. It is not a dimensionless
        orifice coefficient. If the value is greater than zero, it overrides
        ``leak_area_ratio``. Only used by CFAST 8, CFAST 7 ignores it.
        Default units: (m³/s)/Pa^(1/2), default value: None.

    Notes
    -----
    If the thermophysical properties of the enclosing surfaces are not included, CFAST will
    treat them as adiabatic (no heat transfer). If a name is used which is not in the input
    file, the model should stop with an error message. The back surfaces of compartments are
    assumed to be exposed to ambient conditions unless specifically specified.

    All surfaces (ceiling, walls and floor) are turned off by default. The fully mixed
    (single zone) and corridor models are turned off by default.

    Examples
    --------
    Create a compartment following CFAST conventions:

    >>> room = Compartment(
    ...     id="BEDROOM",
    ...     width=3.5,
    ...     depth=4.0,
    ...     height=2.4,
    ...     ceiling_mat_id="GYPSUM",
    ...     ceiling_thickness=0.016,
    ...     wall_mat_id="GYPSUM",
    ...     wall_thickness=0.016,
    ...     floor_mat_id="CONCRETE",
    ...     floor_thickness=0.10,
    ...     origin_x=0.0,
    ...     origin_y=0.0,
    ...     origin_z=0.0
    ... )
    """

    _TUPLE_FIELDS = frozenset({"leak_area_ratio", "grid"})

    def __init__(
        self,
        id: str = "Comp 1",
        width: float | None = 3.6,
        depth: float | None = 2.4,
        height: float | None = 2.4,
        ceiling_mat_id: str | list[str] | None = None,
        ceiling_thickness: float | list[float] | None = None,
        wall_mat_id: str | list[str] | None = None,
        wall_thickness: float | list[float] | None = None,
        floor_mat_id: str | list[str] | None = None,
        floor_thickness: float | list[float] | None = None,
        origin_x: float | None = 0,
        origin_y: float | None = 0,
        origin_z: float | None = 0,
        shaft: bool | None = None,
        hall: bool | None = None,
        leak_area_ratio: tuple[float, float] | tuple[float, float, float] | None = None,
        cross_sect_areas: list[float] | None = None,
        cross_sect_heights: list[float] | None = None,
        grid: tuple[int, int, int] = (50, 50, 50),
        flow_coefficient: float | None = None,
    ):
        self.id = id
        self.width = width
        self.depth = depth
        self.height = height
        self.ceiling_mat_id = ceiling_mat_id
        self.ceiling_thickness = ceiling_thickness
        self.wall_mat_id = wall_mat_id
        self.wall_thickness = wall_thickness
        self.floor_mat_id = floor_mat_id
        self.floor_thickness = floor_thickness
        self.origin_x = origin_x
        self.origin_y = origin_y
        self.origin_z = origin_z
        self.shaft = shaft
        self.hall = hall
        self.leak_area_ratio = leak_area_ratio
        self.cross_sect_areas = cross_sect_areas
        self.cross_sect_heights = cross_sect_heights
        self.grid = grid
        self.flow_coefficient = flow_coefficient

        self._validate()
        self._initialized = True

    def _validate(self) -> None:
        """Validate the current state of the compartment attributes.

        Raises
        ------
        TypeError
            If leak_area_ratio, cross_sect_areas, cross_sect_heights or grid
            are not of the expected sequence type, if a grid value is not
            an int, or if shaft or hall is not a bool.
        ValueError
            If any attribute violates the constraints.
        """
        for param, flag in (("shaft", self.shaft), ("hall", self.hall)):
            if flag is not None and not isinstance(flag, bool):
                raise TypeError(
                    f"Compartment '{self.id}': {param} must be a bool, "
                    f"got {type(flag).__name__}."
                )

        if self.shaft is True and self.hall is True:
            raise ValueError(
                f"Compartment '{self.id}': shaft and hall cannot both be True."
            )

        if self.leak_area_ratio is not None and not isinstance(
            self.leak_area_ratio, tuple
        ):
            raise TypeError(
                f"Compartment '{self.id}': leak_area_ratio must be a sequence of "
                f"two or three values, got {type(self.leak_area_ratio).__name__}."
            )

        for param, list_val in (
            ("cross_sect_areas", self.cross_sect_areas),
            ("cross_sect_heights", self.cross_sect_heights),
        ):
            if list_val is not None and not isinstance(list_val, list):
                raise TypeError(
                    f"Compartment '{self.id}': {param} must be a list, got {type(list_val).__name__}."
                )

        for surface in ("ceiling", "wall", "floor"):
            mat_id = getattr(self, f"{surface}_mat_id")
            thickness = getattr(self, f"{surface}_thickness")
            n_mats = (
                len(mat_id)
                if isinstance(mat_id, list)
                else (1 if mat_id is not None else 0)
            )
            if n_mats > 3:
                raise ValueError(
                    f"Compartment '{self.id}': {surface}_mat_id accepts at most "
                    f"3 materials, got {n_mats}."
                )
            if mat_id is not None and thickness is not None:
                n_thick = len(thickness) if isinstance(thickness, list) else 1
                if n_mats != n_thick:
                    raise ValueError(
                        f"Compartment '{self.id}': {surface}_mat_id has {n_mats} "
                        f"material(s) but {surface}_thickness has {n_thick} value(s). "
                        "They must have the same length."
                    )

        if self.leak_area_ratio is not None and len(self.leak_area_ratio) not in (2, 3):
            raise ValueError(
                f"Compartment '{self.id}': leak_area_ratio must contain 2 or 3 values "
                "(wall_leak, floor_leak[, ceiling_leak])"
            )

        if (self.cross_sect_areas is None) != (self.cross_sect_heights is None):
            raise ValueError(
                f"Compartment '{self.id}': cross_sect_areas and cross_sect_heights "
                "must both be provided or both be None."
            )

        if self.cross_sect_areas is not None and self.cross_sect_heights is not None:
            if len(self.cross_sect_areas) != len(self.cross_sect_heights):
                raise ValueError(
                    f"Compartment '{self.id}': cross_sect_areas and cross_sect_heights "
                    "must have the same length"
                )
            if self.cross_sect_heights != sorted(self.cross_sect_heights):
                raise ValueError(
                    f"Compartment '{self.id}': cross_sect_heights must be in "
                    f"ascending order, got {self.cross_sect_heights}."
                )

        for dim, val in (
            ("width", self.width),
            ("depth", self.depth),
            ("height", self.height),
        ):
            if val is not None and val <= 0:
                raise ValueError(
                    f"Compartment '{self.id}': {dim} must be positive, got {val}."
                )

        for coord, val in (
            ("origin_x", self.origin_x),
            ("origin_y", self.origin_y),
            ("origin_z", self.origin_z),
        ):
            if val is not None and val < 0:
                raise ValueError(
                    f"Compartment '{self.id}': {coord} must be >= 0, got {val}. "
                    "Negative positions are not allowed by CFAST."
                )

        if not isinstance(self.grid, tuple):
            raise TypeError(
                f"Compartment '{self.id}': grid must be a tuple, "
                f"got {type(self.grid).__name__}."
            )
        if len(self.grid) != 3:
            raise ValueError(
                f"Compartment '{self.id}': grid must be a 3-element sequence "
                f"(grid_x, grid_y, grid_z), got {self.grid!r}."
            )

        for g, val in (
            ("grid_x", self.grid[0]),
            ("grid_y", self.grid[1]),
            ("grid_z", self.grid[2]),
        ):
            if not isinstance(val, INT_TYPES):
                raise TypeError(
                    f"Compartment '{self.id}': {g} must be an int, "
                    f"got {type(val).__name__}."
                )
            if val <= 0:
                raise ValueError(
                    f"Compartment '{self.id}': {g} must be a positive integer, got {val}."
                )

    def __repr__(self) -> str:
        """Return a detailed string representation of the Compartment."""
        return (
            f"Compartment("
            f"id='{self.id}', "
            f"width={self.width}, depth={self.depth}, height={self.height}, "
            f"ceiling_mat_id={self.ceiling_mat_id!r}, wall_mat_id={self.wall_mat_id!r}, "
            f"floor_mat_id={self.floor_mat_id!r}, "
            f"origin=({self.origin_x}, {self.origin_y}, {self.origin_z})"
            ")"
        )

    def __str__(self) -> str:
        """Return a user-friendly string representation of the Compartment."""
        volume = None
        if (
            self.width is not None
            and self.depth is not None
            and self.height is not None
        ):
            volume = self.width * self.depth * self.height

        materials = []
        if self.ceiling_mat_id:
            val = self.ceiling_mat_id
            materials.append(
                f"ceiling: {', '.join(val) if isinstance(val, list) else val}"
            )
        if self.wall_mat_id:
            val = self.wall_mat_id
            materials.append(
                f"wall: {', '.join(val) if isinstance(val, list) else val}"
            )
        if self.floor_mat_id:
            val = self.floor_mat_id
            materials.append(
                f"floor: {', '.join(val) if isinstance(val, list) else val}"
            )

        material_str = f" ({', '.join(materials)})" if materials else ""

        volume_str = f", volume: {volume:.2f} m³" if volume else ""

        return (
            f"Compartment '{self.id}': "
            f"{self.width}x{self.depth}x{self.height} m{volume_str}{material_str}"
        )

    def to_input_string(self) -> str:
        """
        Generate CFAST input file string for this compartment.

        Returns
        -------
        str
            Formatted string ready for inclusion in CFAST input file.

        Examples
        --------
        >>> comp = Compartment(
        ...     id="ROOM1",
        ...     width=3.0,
        ...     depth=4.0,
        ...     height=2.4,
        ...     ceiling_mat_id="GYPSUM",
        ...     ceiling_thickness=0.016,
        ...     wall_mat_id="GYPSUM",
        ...     wall_thickness=0.016,
        ...     floor_mat_id="CONCRETE",
        ...     floor_thickness=0.10,
        ...     origin_x=0.0,
        ...     origin_y=0.0,
        ...     origin_z=0.0
        ... )
        >>> print(comp.to_input_string())
        &COMP ID = 'ROOM1' DEPTH = 4.0 HEIGHT = 2.4 WIDTH = 3.0 ...
        """
        rec = NamelistRecord("COMP")
        rec.add_field("ID", self.id)
        rec.add_field("DEPTH", self.depth)
        rec.add_field("HEIGHT", self.height)
        rec.add_field("WIDTH", self.width)

        if self.shaft is True:
            rec.add_field("SHAFT", True)
        elif self.hall is True:
            rec.add_field("HALL", True)

        if self.ceiling_mat_id is not None:
            rec.add_list_field("CEILING_MATL_ID", _as_list(self.ceiling_mat_id))
            if self.ceiling_thickness is not None:
                rec.add_list_field(
                    "CEILING_THICKNESS", _as_list(self.ceiling_thickness)
                )

        if self.wall_mat_id is not None:
            rec.add_list_field("WALL_MATL_ID", _as_list(self.wall_mat_id))
            if self.wall_thickness is not None:
                rec.add_list_field("WALL_THICKNESS", _as_list(self.wall_thickness))

        if self.floor_mat_id is not None:
            rec.add_list_field("FLOOR_MATL_ID", _as_list(self.floor_mat_id))
            if self.floor_thickness is not None:
                rec.add_list_field("FLOOR_THICKNESS", _as_list(self.floor_thickness))

        rec.add_list_field("CROSS_SECT_AREAS", self.cross_sect_areas)
        rec.add_list_field("CROSS_SECT_HEIGHTS", self.cross_sect_heights)

        origin_values = [self.origin_x, self.origin_y, self.origin_z]
        if any(val is not None for val in origin_values):
            sanitized = [v if v is not None else 0 for v in origin_values]
            rec.add_list_field("ORIGIN", sanitized)

        rec.add_list_field("GRID", self.grid)
        rec.add_list_field("LEAK_AREA_RATIO", self.leak_area_ratio)
        rec.add_field("FLOW_COEFFICIENT", self.flow_coefficient)

        return rec.build()
