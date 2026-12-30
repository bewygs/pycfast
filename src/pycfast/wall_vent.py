"""
Wall vent definition module for CFAST simulations.

This module provides the WallVent class for defining openings in walls
that connect compartments horizontally, such as doors, windows, and openings.
"""

from __future__ import annotations

import warnings

from ._base_component import CFASTComponent
from .utils.namelist import NamelistRecord


class WallVent(CFASTComponent):
    """
    Represents wall openings connecting two compartments that physically overlap in elevation.

    Wall vents are doors or windows that connect compartments that physically overlap in
    elevation, or that connect to the outside. Horizontal flow connections may also be used
    to account for leakage between compartments or to the outdoors. Natural ventilation can
    occur when two compartments are connected via open doorways or windows (Wall Vents).
    If no vents are specified between two compartments, they are assumed to be isolated from
    each other.

    Parameters
    ----------
    id : str
        The selected name must be unique (i.e., not the same as another vent in the same
        simulation).
    comps_ids : tuple[str, str]
        Pair of compartment IDs connected by this vent. The first compartment is the
        reference for all vent specifications. All specifications of the vent are made
        relative to the floor of the first compartment.
    bottom : float, optional
        Position of the bottom of the opening relative to the floor of the first compartment.
        A negative value is relative to its ceiling. Default units: m, default value: 0 m.
    height : float, optional
        Height of the opening relative to the bottom of the opening. Default units: m,
        default value: 0 m.
    width : float, optional
        The width of the opening. Default units: m, default value: 0 m.
    face : str
        The wall on which the vent is positioned. Choices are "FRONT",
        "REAR", "RIGHT", "LEFT" and are relative to the X-Z plane (Front and Rear faces
        are parallel to the X-axis; left and right are parallel to the Y-axis).
    offset : float, optional
        For visualization only, the horizontal distance between the near edge of the vent
        and the origin of the axis defined by the selected face in the first compartment.
        Default units: m, default value: 0 m.
    open_close_criterion : str, optional
        The opening/closing can be controlled by a user-specified time, or by a user-specified
        target's surface temperature or incident heat flux. Options: "TIME", "TEMPERATURE", "FLUX".
        Default value: "TIME".
    time : list[float], optional
        Time during the simulation at which to begin or end a change in the open fraction.
        For time-based opening changes, this is a series of time points associated with
        opening fractions. Default units: s, default value: 0 s.
    fraction : list[float], optional
        Fraction between 0 and 1 of the vent width to indicate the vent is closed,
        partially-open, or fully-open at the associated time point. Default value: 1 (fully open).
    set_point : float, optional
        The critical value at which the vent opening change will occur. Required when
        ``open_close_criterion`` is "TEMPERATURE" or "FLUX". Can be temperature (°C)
        or flux (kW/m²) depending on criterion.
    device_id : str, optional
        User-specified target ID used to calculate surface temperature or incident heat flux
        to trigger a vent opening change. Target placement is specified by the user as part
        of the associated target definition.
    pre_fraction : float, optional
        Fraction between 0 and 1 of the vent width to indicate the vent is partially open
        at the start of the simulation. Default value: 1 (fully open).
    post_fraction : float, optional
        Opening fraction at the end of the simulation. The transition from the pre-activation
        fraction to the post-activation value is assumed to occur over one second beginning
        when the specified set point value is reached. Default value: 1 (fully open).
    flow_coefficient : float, optional
        Orifice coefficient of the vent, between 0 and 1. Default units: dimensionless,
        default value: 0.7.

    Notes
    -----
    CFAST assumes a linear transition between time points. If the initial time specified
    for a time-changing opening fraction is non-zero, the vent is assumed to be open at
    the initial value of the open fraction from the beginning of the simulation up to and
    including the time associated with the initial value of the opening fraction. If the
    final value of the opening fraction is less than the total simulation time, the vent
    is assumed to be open at the final value of the opening fraction from and including
    the time associated with the final value of the opening fraction until the end of
    the simulation.

    Examples
    --------
    Create a door between two rooms following CFAST conventions:

    >>> door = WallVent(
    ...     id="DOOR_1_2",
    ...     comps_ids=["ROOM1", "ROOM2"],
    ...     bottom=0,
    ...     height=2.0,
    ...     width=0.9,
    ...     face="RIGHT",
    ...     offset=1.0
    ... )
    """

    _TUPLE_FIELDS = frozenset({"comps_ids"})

    def __init__(
        self,
        id: str,
        comps_ids: tuple[str, str],
        bottom: float | None = 0,
        height: float | None = 0,
        width: float | None = 0,
        face: str = "",  # can be "FRONT","REAR","RIGHT","LEFT"
        offset: float | None = 0,
        open_close_criterion: str | None = None,  # can be "TIME","FLUX","TEMPERATURE"
        time: list[float] | None = None,
        fraction: list[float] | None = None,
        set_point: float
        | None = None,  # depends on criterion can be temperature (°C) or flux (kW/m²)
        device_id: str | None = None,  # trigger target ID for open/close criterion
        pre_fraction: float | None = 1,
        post_fraction: float | None = 1,
        flow_coefficient: float | None = None,
    ):
        self.id = id
        self.comps_ids = comps_ids
        self.bottom = bottom
        self.height = height
        self.width = width
        self.face = face
        self.offset = offset
        self.open_close_criterion = open_close_criterion
        self.time = time
        self.fraction = fraction
        self.set_point = set_point
        self.device_id = device_id
        self.pre_fraction = pre_fraction
        self.post_fraction = post_fraction
        self.flow_coefficient = flow_coefficient

        self._validate()
        self._initialized = True

    @property
    def _criterion(self) -> str | None:
        """Use TIME, like CFAST, when time and fraction are given without a criterion."""
        if self.open_close_criterion is None and self.time and self.fraction:
            return "TIME"
        return self.open_close_criterion

    def _validate(self) -> None:
        """Validate the current state of the wall vent attributes.

        Raises
        ------
        TypeError
            If comps_ids is not a sequence, or time/fraction are not lists.
        ValueError
            If any attribute violates the constraints.

        Warns
        -----
        UserWarning
            If height or width is 0 (no flow will occur through this vent).
        """
        if not isinstance(self.comps_ids, tuple):
            raise TypeError(
                f"WallVent '{self.id}': comps_ids must be a sequence of two "
                f"compartment IDs, got {type(self.comps_ids).__name__}."
            )
        for param, opt_list_val in (
            ("time", self.time),
            ("fraction", self.fraction),
        ):
            if opt_list_val is not None and not isinstance(opt_list_val, list):
                raise TypeError(
                    f"WallVent '{self.id}': {param} must be a list, got {type(opt_list_val).__name__}."
                )

        if len(self.comps_ids) != 2:
            raise ValueError("Wall vent must connect exactly 2 compartments")

        if self.comps_ids[0] == "OUTSIDE":
            raise ValueError(
                "Compartment order is incorrect. "
                "Outside must always be second compartment."
            )

        for dim, val in (
            ("height", self.height),
            ("width", self.width),
        ):
            if val is not None and val < 0:
                raise ValueError(
                    f"WallVent '{self.id}': {dim} must be non-negative, got {val}."
                )

        for label, val in (
            ("pre_fraction", self.pre_fraction),
            ("post_fraction", self.post_fraction),
            ("flow_coefficient", self.flow_coefficient),
        ):
            if val is not None and not 0.0 <= val <= 1.0:
                raise ValueError(
                    f"WallVent '{self.id}': {label}={val} must be in [0, 1]."
                )

        if self.fraction is not None:
            for i, f in enumerate(self.fraction):
                if not 0.0 <= f <= 1.0:
                    raise ValueError(
                        f"WallVent '{self.id}': fraction[{i}]={f} must be in [0, 1]."
                    )

        if self.face and self.face not in {"FRONT", "REAR", "RIGHT", "LEFT"}:
            raise ValueError(
                f"WallVent '{self.id}': face must be one of {{'FRONT', 'REAR', 'RIGHT', 'LEFT'}}, got '{self.face}'."
            )

        if self._criterion is not None:
            valid_criteria = {"TIME", "TEMPERATURE", "FLUX"}
            if self._criterion not in valid_criteria:
                raise ValueError(
                    f"WallVent '{self.id}': open_close_criterion must be one of {valid_criteria}, got '{self.open_close_criterion}'."
                )
            if self.open_close_criterion in {"TEMPERATURE", "FLUX"}:
                if self.set_point is None:
                    raise ValueError(
                        f"WallVent '{self.id}': set_point must be specified when open_close_criterion is '{self.open_close_criterion}'."
                    )
                if self.device_id is None:
                    raise ValueError(
                        f"WallVent '{self.id}': device_id must be specified when open_close_criterion is '{self.open_close_criterion}'."
                    )
            if self._criterion == "TIME":
                if self.time is None or self.fraction is None:
                    raise ValueError(
                        f"WallVent '{self.id}': time and fraction must be specified when open_close_criterion is 'TIME'."
                    )
                if len(self.time) != len(self.fraction):
                    raise ValueError(
                        f"WallVent '{self.id}': time and fraction lists must be of equal length, got {len(self.time)} and {len(self.fraction)}."
                    )
                if any(t < 0 for t in self.time):
                    raise ValueError(
                        f"WallVent '{self.id}': all time values must be non-negative, got {self.time}."
                    )
                if self.time != sorted(self.time):
                    raise ValueError(
                        f"WallVent '{self.id}': time values must be monotonically increasing, got {self.time}."
                    )
        elif self.time or self.fraction:
            raise ValueError(
                f"WallVent '{self.id}': time and fraction must be given together."
            )
        elif (
            self.set_point is not None
            or self.device_id is not None
            or self.pre_fraction not in (None, 1)
            or self.post_fraction not in (None, 1)
        ):
            raise ValueError(
                f"WallVent '{self.id}': set_point, device_id, pre_fraction and "
                "post_fraction require open_close_criterion 'TEMPERATURE' or 'FLUX'."
            )

        if (self.height is not None and self.height == 0) or (
            self.width is not None and self.width == 0
        ):
            warnings.warn(
                f"WallVent '{self.id}': height or width is 0, meaning no flow will occur "
                "through this vent.",
                UserWarning,
                stacklevel=2,
            )

    def __repr__(self) -> str:
        """Return a detailed string representation of the WallVent."""
        return (
            f"WallVent("
            f"id='{self.id}', "
            f"comps_ids={self.comps_ids}, "
            f"bottom={self.bottom}, height={self.height}, width={self.width}, "
            f"face='{self.face}', offset={self.offset}"
            ")"
        )

    def __str__(self) -> str:
        """Return a user-friendly string representation of the WallVent."""
        connection = f"{self.comps_ids[0]} <-> {self.comps_ids[1]}"
        size_info = f"{self.width}x{self.height} m"
        position_info = f"bottom: {self.bottom} m"

        return f"Wall Vent '{self.id}': {connection}, {size_info}, {position_info}"

    def to_input_string(self) -> str:
        """
        Generate CFAST input file string for this wall vent.

        Returns
        -------
        str
            Formatted string ready for inclusion in CFAST input file.

        Examples
        --------
        >>> vent = WallVent("DOOR1", ["RM1", "RM2"], 0.0, 2.0, 0.9, "RIGHT", 1.0)
        >>> print(vent.to_input_string())
        &VENT TYPE = 'WALL' ID = 'DOOR1' COMP_IDS = 'RM1', 'RM2' BOTTOM = 0.0 ...
        """
        rec = NamelistRecord("VENT")
        rec.add_field("TYPE", "WALL")
        rec.add_field("ID", self.id)
        rec.add_list_field("COMP_IDS", self.comps_ids)
        rec.add_field("BOTTOM", self.bottom)
        rec.add_field("HEIGHT", self.height)
        rec.add_field("WIDTH", self.width)

        if self._criterion is not None:
            rec.add_field("CRITERION", self._criterion)
            if self.open_close_criterion in {"TEMPERATURE", "FLUX"}:
                rec.add_numeric_field("SETPOINT", self.set_point)
                rec.add_field("DEVC_ID", self.device_id)
                rec.add_field("PRE_FRACTION", self.pre_fraction)
                rec.add_field("POST_FRACTION", self.post_fraction)
            if self._criterion == "TIME":
                rec.add_list_field("T", self.time)
                rec.add_list_field("F", self.fraction)

        rec.add_field("FACE", self.face)
        rec.add_field("OFFSET", self.offset)
        rec.add_field("FLOW_COEFFICIENT", self.flow_coefficient)

        return rec.build()
