"""
Device definition module for CFAST simulations.

This module provides the Device class for defining measurement devices
and sensors in a fire simulation, including both targets and detectors.
"""

from __future__ import annotations

import warnings

from ._base_component import CFASTComponent
from .utils.namelist import NUMBER_TYPES, NamelistRecord


class Device(CFASTComponent):
    """
    Represents measurement and fire protection devices in a CFAST simulation.

    This class encompasses both targets and detection/suppression devices. Targets are
    any objects in the simulation that can heat up via radiative and convective heat
    transfer. The heat conduction into the target is performed via a one-dimensional
    calculation in either cartesian or cylindrical coordinates.

    Sprinklers and detectors are both considered detection devices by the CFAST model
    and are handled using the same inputs. Detection is based upon heat transfer to
    the detector. Fire suppression by a user-specified water spray begins once the
    associated detection device is activated.

    For targets, if the target is only needed to report the local gas temperature,
    which may include the plume or ceiling jet, then you may specify arbitrary
    properties and normal vector. The output spreadsheet file includes the local
    gas temperature in addition to the target temperature.

    Care should be taken when specifying detectors to activate based on smoke
    obscuration since the only calculation included in CFAST is a simple two-zone
    calculation of soot concentration that does not include the impact of an initial
    ceiling layer as is done for temperature-based calculations.

    Parameters
    ----------
    id : str
        The selected name must be unique (i.e., not the same as another target or
        detector in the same simulation).
    comp_id : str
        The compartment in which the target or detector is located.
    location : tuple[float, float, float]
        Position of the device as distances from the compartment walls and floor.
        Format: (x, y, z) where x is distance from left wall, y is distance from
        front wall, z is height above floor. Negative values are distances from the
        right wall, the rear wall and the ceiling. Default units: m.
    type : str
        Type of device. Options: "PLATE", "CYLINDER" (targets), "HEAT_DETECTOR",
        "SMOKE_DETECTOR", "SPRINKLER" (detectors).
    material_id : str
        What the target is made of. Any existing material in the list of thermal
        properties may be used here. There can be only one material per target.
        Required for target types only.
    surface_orientation : str, optional
        Direction the target faces, instead of ``normal``.

        .. list-table::
           :header-rows: 1
           :widths: 30 30 40

           * - Value
             - Normal vector
             - Faces
           * - ``"CEILING"``
             - (0, 0, 1)
             - Ceiling
           * - ``"FLOOR"``
             - (0, 0, -1)
             - Floor
           * - ``"FRONT WALL"``
             - (1, 0, 0)
             - Right wall
           * - ``"BACK WALL"``
             - (-1, 0, 0)
             - Left wall
           * - ``"LEFT WALL"``
             - (0, -1, 0)
             - Front wall
           * - ``"RIGHT WALL"``
             - (0, 1, 0)
             - Rear wall

        CFAST 7 turns the four walls by 90°, use ``normal`` to face one of them.
        In CFAST 8, each value faces the wall it names.

        The ``id`` of a :class:`Fire` is also accepted, the target then faces the base
        of the fire.
    normal : tuple[float, float, float], optional
        Specifies a vector of unit length perpendicular to the exposed surface of
        the target. Format: (nx, ny, nz). For example, the vector (-1,0,0) indicates
        that the target is facing the left wall. The vector (0,0,1) is facing the ceiling.
        Required for targets when surface_orientation is not specified.
    thickness : float, optional
        Thickness of the target material. If not specified, will use value from
        the material definition.
        For a cylinder, this is the diameter (the radius in CFAST 8).
    temperature_depth : float
        For each target, CFAST calculates the internal temperature at a number of
        node points within the target. By default, the reported internal temperature
        is the temperature at the center of the target. This input allows the user
        to override this default position. The input represents the position as a
        fraction of the thickness from the front surface to the back surface of the
        material (default, unitless, default value: 0.5), or an absolute depth in
        meters from the front surface when ``depth_units='M'``.
    depth_units : str
        Units for depth measurement. Must be "FRACTION" or "M" (meters), in upper
        case. Default value: "FRACTION".
    setpoint : float, optional
        Temperature at or above which the detector link activates.
        Required for HEAT_DETECTOR and SPRINKLER. Default units: °C.
        Not allowed for SMOKE_DETECTOR, use ``obscuration`` instead.
    rti : float, optional
        The Response Time Index (RTI) for the sprinkler or detection device.
        Required for HEAT_DETECTOR and SPRINKLER. Default units: (m·s)^(1/2).
    obscuration : float
        The obscuration at or above which the smoke detector activates.
        Only used for SMOKE_DETECTOR. Default units: %/m, default value: 23.93 %/m (8 %/ft).
    spray_density : float, optional
        The amount of water dispersed by a sprinkler. The units for spray density
        are length/time, derived by dividing the volumetric flow rate by the spray
        area. The suppression calculation is based upon an experimental correlation
        by Evans. Required for SPRINKLER. Default units: m/s.
    adiabatic : bool
        Usually should never be used, only when DIAG. Default: False.
    convection_coefficients : tuple[float, float], optional
        Usually should never be used, only when DIAG.

    Raises
    ------
    TypeError
        If location, normal, or convection_coefficients is not a sequence.
        If location or normal contain non-numeric values.
    ValueError
        If location does not contain exactly 3 values.
        If convection_coefficients does not contain exactly 2 values.
        If target type is specified but required target parameters are missing.
        If detector type is specified but required detector parameters are missing.
        If spray_density is negative.
        If both normal and surface_orientation are specified or both are None.
        If normal vector does not contain exactly 3 values.
        If depth_units of a target is not "FRACTION" or "M".
        If unknown device type is specified.

    Examples
    --------
    Create a plate target:

    >>> target = Device(
    ...     id="WALL_TARGET",
    ...     comp_id="ROOM1",
    ...     location=[2.0, 3.0, 1.5],
    ...     type="PLATE",
    ...     material_id="GYPSUM",
    ...     normal=[-1, 0, 0],
    ...     temperature_depth=0.5
    ... )

    Create a heat detector:

    >>> detector = Device(
    ...     id="HEAT_DET_1",
    ...     comp_id="KITCHEN",
    ...     location=[2.5, 2.5, 2.4],
    ...     type="HEAT_DETECTOR",
    ...     material_id="STEEL",
    ...     setpoint=68,
    ...     rti=50
    ... )

    Create a sprinkler:

    >>> sprinkler = Device(
    ...     id="SPRINKLER_1",
    ...     comp_id="OFFICE",
    ...     location=[3.0, 3.0, 2.4],
    ...     type="SPRINKLER",
    ...     material_id="STEEL",
    ...     setpoint=74,
    ...     rti=100,
    ...     spray_density=0.002
    ... )

    Create a smoke detector:

    >>> smoke_det = Device(
    ...     id="SMOKE_DET_1",
    ...     comp_id="CORRIDOR",
    ...     location=[5.0, 1.0, 2.4],
    ...     type="SMOKE_DETECTOR",
    ...     material_id="PLASTIC",
    ...     obscuration=23.93
    ... )

    Notes
    -----
    For sprinkler suppression, several cautions should be observed:

    1) The first sprinkler activated controls the effect on the fire heat release rate.
       Subsequent sprinklers have no additional effect.
    2) The fire suppression algorithm assumes the effect is solely to reduce the heat
       release rate. Effects on gas temperatures or mixing are ignored.
    3) The sprinkler always reduces the heat release rate. The ability of a fire to
       overwhelm an under-designed sprinkler is not modeled.
    4) Since sprinkler dynamics and spray effects on gas temperatures are not modeled,
       calculated activation times of secondary devices after the first sprinkler
       should not be relied upon.

    Often, smoke alarm activation is simulated with a temperature-based criterion
    (as a heat alarm), typically 5°C to 10°C above ambient, rather than using
    obscuration due to limitations in the two-zone soot calculation.
    """

    # FLOOR option is not available in CEdit but is used in verification file
    VALID_SURFACE_ORIENTATIONS: frozenset[str] = frozenset(
        {"CEILING", "FRONT WALL", "BACK WALL", "LEFT WALL", "RIGHT WALL", "FLOOR"}
    )

    _TUPLE_FIELDS = frozenset({"location", "normal", "convection_coefficients"})

    def __init__(
        self,
        id: str,
        comp_id: str,
        location: tuple[float, float, float],
        type: str,
        material_id: str | None = None,
        surface_orientation: str
        | None = None,  # can be a VALID_SURFACE_ORIENTATIONS value or a fire id
        # we allow every string because device can't be linked to fire.id (not fire.fire_id) until CFASTModel is built
        normal: tuple[float, float, float] | None = None,
        thickness: float | None = None,
        temperature_depth: float = 0.5,
        depth_units: str = "FRACTION",
        setpoint: float | None = None,
        rti: float | None = None,
        obscuration: float = 23.93,
        spray_density: float | None = None,
        adiabatic: bool = False,
        convection_coefficients: tuple[float, float] | None = None,
    ):
        self.id = id
        self.comp_id = comp_id
        self.location = location
        self.type = type
        self.material_id = material_id
        self.surface_orientation = surface_orientation
        self.normal = normal
        self.thickness = thickness
        self.temperature_depth = temperature_depth
        self.depth_units = depth_units
        self.setpoint = setpoint
        self.rti = rti
        self.obscuration = obscuration
        self.spray_density = spray_density
        self.adiabatic = adiabatic
        self.convection_coefficients = convection_coefficients

        self._validate()
        self._initialized = True

    def __repr__(self) -> str:
        """Return a detailed string representation of the Device."""
        if self.type in {"PLATE", "CYLINDER"}:
            return (
                f"Device("
                f"id='{self.id}', type='{self.type}', comp_id='{self.comp_id}', "
                f"location={self.location}, material_id='{self.material_id}', "
                f"thickness={self.thickness}, temperature_depth={self.temperature_depth}"
                ")"
            )
        else:  # Detectors
            detector_params = []
            if self.setpoint is not None:
                detector_params.append(f"setpoint={self.setpoint}")
            if self.rti is not None:
                detector_params.append(f"rti={self.rti}")
            if self.spray_density is not None:
                detector_params.append(f"spray_density={self.spray_density}")

            detector_str = f", {', '.join(detector_params)}" if detector_params else ""

            return (
                f"Device("
                f"id='{self.id}', type='{self.type}', comp_id='{self.comp_id}', "
                f"location={self.location}{detector_str}"
                ")"
            )

    def __str__(self) -> str:
        """Return a user-friendly string representation of the Device."""
        location_str = f"({self.location[0]}, {self.location[1]}, {self.location[2]})"

        if self.type in {"PLATE", "CYLINDER"}:
            device_info = f"Target '{self.id}' ({self.type})"
            unit = " (fraction)" if self.depth_units == "FRACTION" else "m"
            details = (
                f"material: {self.material_id}, depth: {self.temperature_depth}{unit}"
            )
            if self.thickness:
                details += f", thickness: {self.thickness}m"
        else:  # Detectors
            device_info = (
                f"Detector '{self.id}' ({self.type.replace('_', ' ').title()})"
            )
            details_list = []
            if self.setpoint is not None:
                if self.type == "HEAT_DETECTOR":
                    details_list.append(f"setpoint: {self.setpoint}°C")
                else:
                    details_list.append(f"setpoint: {self.setpoint}")
            if self.rti is not None:
                details_list.append(f"RTI: {self.rti}")
            if self.spray_density is not None:
                details_list.append(f"spray: {self.spray_density}")

            details = ", ".join(details_list) if details_list else "configured"

        return f"{device_info} in '{self.comp_id}' at {location_str} ({details})"

    def _validate(self) -> None:
        """Validate the current state of the device attributes.

        Raises
        ------
        TypeError
            If location, normal or convection_coefficients are not sequences,
            or if location or normal contain non-numeric values.
        ValueError
            If any attribute violates the constraints.

        Warns
        -----
        UserWarning
            For SMOKE_DETECTOR devices, if obscuration is outside [0, 100] %/m.
        """
        if not isinstance(self.location, tuple):
            raise TypeError(
                f"Device '{self.id}': location must be a sequence, "
                f"got {type(self.location).__name__}."
            )
        if self.convection_coefficients is not None:
            if not isinstance(self.convection_coefficients, tuple):
                raise TypeError(
                    f"Device '{self.id}': convection_coefficients must be a sequence, "
                    f"got {type(self.convection_coefficients).__name__}."
                )
            if len(self.convection_coefficients) != 2:
                raise ValueError(
                    f"Device '{self.id}': convection_coefficients must contain "
                    f"exactly 2 values (front, back), got {self.convection_coefficients}."
                )

        if len(self.location) != 3:
            raise ValueError(
                "location must be a sequence of 3 numbers representing (x, y, z) position."
            )
        if not all(isinstance(coord, NUMBER_TYPES) for coord in self.location):
            raise TypeError(
                f"Device '{self.id}': location coordinates must be numbers "
                "(int or float)."
            )

        target_types = {"PLATE", "CYLINDER"}
        detector_types = {"HEAT_DETECTOR", "SMOKE_DETECTOR", "SPRINKLER"}

        if self.type in target_types:
            if not self.material_id:
                raise ValueError(f"Target type '{self.type}' requires material_id")

            if (self.normal is None and self.surface_orientation is None) or (
                self.normal is not None and self.surface_orientation is not None
            ):
                raise ValueError(
                    f"Target type '{self.type}' requires either normal or "
                    "surface_orientation (but not both)"
                )
            if self.normal is not None and self.surface_orientation is None:
                if not isinstance(self.normal, tuple):
                    raise TypeError(
                        f"Device '{self.id}': normal must be a sequence, "
                        f"got {type(self.normal).__name__}."
                    )
                if len(self.normal) != 3:
                    raise ValueError(
                        "normal must be a sequence of 3 numbers representing (nx, ny, nz)."
                    )
                if not all(isinstance(n, NUMBER_TYPES) for n in self.normal):
                    raise TypeError(
                        f"Device '{self.id}': normal components must be numbers "
                        "(int or float)."
                    )
                if not any(self.normal):
                    raise ValueError(f"Device '{self.id}': normal can't be (0, 0, 0).")

            # CFAST reads any other value as meters but we enforce explicit units for clarity
            if self.depth_units not in {"FRACTION", "M"}:
                raise ValueError(
                    f"Target '{self.id}': depth_units must be 'FRACTION' or 'M', "
                    f"got {self.depth_units!r}."
                )

            if self.temperature_depth is not None:
                if self.depth_units == "M":
                    if self.temperature_depth < 0.0:
                        raise ValueError(
                            f"Target '{self.id}': temperature_depth={self.temperature_depth} must be >= 0 when depth_units='M'."
                        )
                elif not 0.0 <= self.temperature_depth <= 1.0:
                    raise ValueError(
                        f"Target '{self.id}': temperature_depth={self.temperature_depth} must be in [0, 1] when depth_units is not 'M'."
                    )
                # upper bound (target thickness) is checked in CFASTModel._validate_dependencies

        elif self.type in detector_types:
            if self.type == "HEAT_DETECTOR":
                if self.setpoint is None or self.rti is None:
                    raise ValueError(
                        "HEAT_DETECTOR requires setpoint and rti parameters"
                    )
                if self.rti <= 0:
                    raise ValueError(
                        f"HEAT_DETECTOR '{self.id}': rti must be positive, got {self.rti}."
                    )
                if self.setpoint <= 0:
                    raise ValueError(
                        f"HEAT_DETECTOR '{self.id}': setpoint must be positive, got {self.setpoint}."
                    )
            elif self.type == "SPRINKLER":
                if (
                    self.setpoint is None
                    or self.rti is None
                    or self.spray_density is None
                ):
                    raise ValueError(
                        "SPRINKLER requires setpoint, rti, and spray_density parameters"
                    )
                if self.rti <= 0:
                    raise ValueError(
                        f"SPRINKLER '{self.id}': rti must be positive, got {self.rti}."
                    )
                if self.setpoint <= 0:
                    raise ValueError(
                        f"SPRINKLER '{self.id}': setpoint must be positive, got {self.setpoint}."
                    )
                if self.spray_density < 0:
                    raise ValueError(
                        f"SPRINKLER '{self.id}': spray_density must be >= 0, got {self.spray_density}."
                    )
            elif self.type == "SMOKE_DETECTOR":
                if self.setpoint is not None:
                    raise ValueError(
                        f"SMOKE_DETECTOR '{self.id}': setpoint is not used, "
                        "set obscuration instead."
                    )
                if not 0.0 <= self.obscuration <= 100.0:
                    warnings.warn(
                        f"SMOKE_DETECTOR '{self.id}': obscuration={self.obscuration} is outside [0, 100] %/m. "
                        "This may cause inaccurate results.",
                        UserWarning,
                        stacklevel=2,
                    )

        else:
            raise ValueError(
                f"Unknown device type '{self.type}'. "
                f"Must be one of: {target_types | detector_types}"
            )

    def to_input_string(self) -> str:
        """
        Generate CFAST input file string for this device.

        Returns
        -------
            Formatted string ready for inclusion in CFAST input file.

        Examples
        --------
        >>> target = Device.create_target(
        ...     id="WALL_TARGET",
        ...     comp_id="ROOM1",
        ...     location=[2.0, 3.0, 1.5],
        ...     type="PLATE",
        ...     material_id="GYPSUM",
        ...     normal=[-1, 0, 0],
        ...     temperature_depth=0.5
        ... )
        >>> print(target.to_input_string())
        &DEVC ID = 'WALL_TARGET' COMP_ID = 'ROOM1' LOCATION = 2.0, 3.0, 1.5 ...

        """
        rec = NamelistRecord("DEVC")
        rec.add_field("ID", self.id)
        rec.add_field("COMP_ID", self.comp_id)
        rec.add_list_field("LOCATION", self.location)
        rec.add_field("TYPE", self.type)

        if self.type in {"PLATE", "CYLINDER"}:
            rec.add_field("MATL_ID", self.material_id)
            if self.normal is None and self.surface_orientation is not None:
                rec.add_field("SURFACE_ORIENTATION", self.surface_orientation)
            if self.normal is not None and self.surface_orientation is None:
                rec.add_list_field("NORMAL", self.normal)
            rec.add_field("THICKNESS", self.thickness)
            rec.add_field("TEMPERATURE_DEPTH", self.temperature_depth)
            rec.add_field("DEPTH_UNITS", self.depth_units)

        elif self.type == "HEAT_DETECTOR":
            rec.add_field("SETPOINT", self.setpoint)
            rec.add_field("RTI", self.rti)

        elif self.type == "SMOKE_DETECTOR":
            rec.add_field("SETPOINT", self.obscuration)

        elif self.type == "SPRINKLER":
            rec.add_field("SETPOINT", self.setpoint)
            rec.add_field("RTI", self.rti)
            rec.add_field("SPRAY_DENSITY", self.spray_density)

        # Usually should never be used, only when DIAG is specified
        if self.adiabatic:
            rec.add_field("ADIABATIC_TARGET", True)
        if self.convection_coefficients:
            rec.add_list_field("CONVECTION_COEFFICIENTS", self.convection_coefficients)

        return rec.build()

    @classmethod
    def create_target(
        cls,
        id: str,
        comp_id: str,
        location: tuple[float, float, float],
        type: str,
        material_id: str,
        temperature_depth: float = 0.5,
        thickness: float | None = None,
        surface_orientation: str | None = None,
        normal: tuple[float, float, float] | None = None,
        depth_units: str = "FRACTION",
        adiabatic: bool = False,
        convection_coefficients: tuple[float, float] | None = None,
    ) -> Device:
        """
        Create a target device.

        Parameters
        ----------
        id: str
            Unique identifier
        comp_id: str
            Compartment ID
        location: tuple[float, float, float]
            (x, y, z) position
        type: str
            "PLATE" or "CYLINDER"
        material_id: str
            Material identifier
        surface_orientation: str | None
            Surface orientation string (mutually exclusive with normal)
        normal: tuple[float, float, float] | None
            (nx, ny, nz) normal vector (mutually exclusive with surface_orientation)
        thickness: float | None
            Target thickness in meters
        temperature_depth: float
            Temperature measurement depth, defaults to 0.5 (center of the target)
        depth_units: str
            "FRACTION" or "M", defaults to "FRACTION"

        Returns
        -------
        Device
            Device instance configured as a target

        Raises
        ------
        ValueError
            If both surface_orientation and normal are provided,
            or if neither is provided

        Examples
        --------
        >>> target = Device.create_target(
        ...     id="TARGET",
        ...     comp_id="ROOM1",
        ...     location=[2.0, 3.0, 1.5],
        ...     type="PLATE",
        ...     material_id="GYPSUM",
        ...     normal=[-1, 0, 0],
        ...     temperature_depth=0.5
        ... )
        """
        return cls(
            id=id,
            comp_id=comp_id,
            location=location,
            type=type,
            material_id=material_id,
            surface_orientation=surface_orientation,
            normal=normal,
            thickness=thickness,
            temperature_depth=temperature_depth,
            depth_units=depth_units,
            adiabatic=adiabatic,
            convection_coefficients=convection_coefficients,
        )

    @classmethod
    def create_heat_detector(
        cls,
        id: str,
        comp_id: str,
        location: tuple[float, float, float],
        setpoint: float,
        rti: float,
    ) -> Device:
        """
        Create a heat detector.

        Parameters
        ----------
        id: str
            Unique identifier
        comp_id: str
            Compartment ID
        location: tuple[float, float, float]
            (x, y, z) position
        setpoint: float
            Activation temperature
        rti: float
            Response Time Index

        Returns
        -------
        Device
            Device instance configured as a heat detector

        Examples
        --------
        >>> heat_det = Device.create_heat_detector(
        ...     id="HEAT_DET_1",
        ...     comp_id="ROOM1",
        ...     location=[2.5, 2.5, 2.4],
        ...     setpoint=68,
        ...     rti=50
        ... )
        """
        return cls(
            id=id,
            comp_id=comp_id,
            location=location,
            type="HEAT_DETECTOR",
            setpoint=setpoint,
            rti=rti,
        )

    @classmethod
    def create_smoke_detector(
        cls,
        id: str,
        comp_id: str,
        location: tuple[float, float, float],
        obscuration: float = 23.93,
    ) -> Device:
        """
        Create a smoke detector.

        Parameters
        ----------
        id: str
            Unique identifier
        comp_id: str
            Compartment ID
        location: tuple[float, float, float]
            (x, y, z) position
        obscuration: float
            Obscuration threshold in %/m, default: 23.93 %/m (8 %/ft)

        Returns
        -------
        Device
            Device instance configured as a smoke detector

        Examples
        --------
        >>> smoke_det = Device.create_smoke_detector(
        ...     id="SMOKE_DET_1",
        ...     comp_id="ROOM1",
        ...     location=[5.0, 1.0, 2.4],
        ...     obscuration=23.93
        ... )
        """
        return cls(
            id=id,
            comp_id=comp_id,
            location=location,
            type="SMOKE_DETECTOR",
            obscuration=obscuration,
        )

    @classmethod
    def create_sprinkler(
        cls,
        id: str,
        comp_id: str,
        location: tuple[float, float, float],
        setpoint: float,
        rti: float,
        spray_density: float,
    ) -> Device:
        """
        Create a sprinkler.

        Parameters
        ----------
        id: str
            Unique identifier
        comp_id: str
            Compartment ID
        location: tuple[float, float, float]
            (x, y, z) position
        setpoint: float
            Activation temperature
        rti: float
            Response Time Index
        spray_density: float
            Spray density in m/s

        Returns
        -------
        Device
            Device instance configured as a sprinkler

        Examples
        --------
        >>> sprinkler = Device.create_sprinkler(
        ...     id="SPRINKLER_1",
        ...     comp_id="ROOM1",
        ...     location=[3.0, 3.0, 2.4],
        ...     setpoint=74,
        ...     rti=100,
        ...     spray_density=0.002
        ... )
        """
        return cls(
            id=id,
            comp_id=comp_id,
            location=location,
            type="SPRINKLER",
            setpoint=setpoint,
            rti=rti,
            spray_density=spray_density,
        )
