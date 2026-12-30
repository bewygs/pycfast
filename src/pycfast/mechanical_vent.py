"""
Mechanical ventilation system definition module for CFAST simulations.

This module provides the MechanicalVent class for defining HVAC systems,
fans, and forced ventilation that actively move air between compartments
or to/from the exterior.
"""

from __future__ import annotations

import warnings

from ._base_component import CFASTComponent
from .utils.namelist import NamelistRecord


class MechanicalVent(CFASTComponent):
    """
    Represents a mechanical ventilation system in a CFAST simulation.

    Fan-duct systems are commonly used in buildings for heating, ventilation, air
    conditioning, pressurization, and exhaust. CFAST models mechanical ventilation
    in terms of user-specified volume flows at various points in the compartment.
    The model does not include duct work or fan curves, and thus mechanical
    ventilation connections are simply described by the connections to the two
    compartments and a fan whose throughput is a constant volumetric flow up to a
    user-specified pressure drop across the fan, dropping to zero at high backwards
    pressure on the fan.

    CFAST does not include provisions for reverse flow through a fan, or a fan curve.
    Rather, you may specify a pressure above which the flow linearly decreases to zero.
    A hyperbolic tangent function is used to ensure a smooth transition from full flow
    at the "Begin Drop Off Pressure" to zero flow at the "Zero Flow Pressure".

    For mechanical vents, there are two species that can be filtered out of the gas
    flow: soot and the user-defined trace species. Filters are applied only to fan
    openings. By default, there is no filtering applied; that is, all of the soot
    and trace species mass in the vent flow is passed through the vent.

    Vents in CFAST can be opened or closed at user-specified times or by a
    user-specified target's surface temperature or incident heat flux. CFAST assumes
    a linear transition between time points for time-based opening changes. For
    condition-based opening changes, the transition from the pre-activation fraction
    to the post-activation fraction is assumed to occur over one second beginning
    when the specified set point value is reached.

    Parameters
    ----------
    id : str
        The selected name must be unique (i.e., not the same as another mechanical
        ventilation system in the same simulation).
    comps_ids : tuple[str, str]
        Pair containing the compartment from which the fan flow originates (first)
        and the compartment to which the fan flow terminates (second).
    area : tuple[float, float]
        Cross-sectional area of the opening for each compartment connection.
        Default units: m², default value: (0, 0) m².
    heights : tuple[float, float]
        Height of the midpoint of the duct opening above the floor for each
        compartment connection. Default units: m, default value: (0, 0) m.
    orientations : tuple[str, str]
        Flow orientation for each connection. A horizontal diffuser implies vertical
        flow through the ceiling or floor of the compartment. A vertical diffuser
        implies horizontal flow through a wall of the compartment.
        Default value: ("VERTICAL", "VERTICAL").
    flow : float
        Constant flow rate of the fan. Default units: m³/s, default value: 0 m³/s.
        Must be non-negative, as the fan flow always originates from the first
        compartment and terminates in the second.
    cutoffs : tuple[float, float]
        Pressure control values: (Begin Drop Off Pressure, Zero Flow Pressure).
        Above Begin Drop Off Pressure, the flow begins a drop-off to zero. The
        pressure above which the flow is zero is the Zero Flow Pressure.
        Default units: Pa, default values: (200, 300) Pa.
    offsets : tuple[float, float]
        For visualization only, the horizontal distances between the center of the
        vent and the origin of the X and Y axes in the first compartment. Format:
        (x_offset, y_offset). Default units: m, default value: (0, 0) m.
    filter_time : float
        Time during the simulation at which the mechanical vent filtering begins.
        Default units: s, default value: 0 s.
    filter_efficiency : float
        Flow through mechanical vents may include filtering that removes a
        user-specified portion of soot and trace species mass from the flow through
        the vent. Specified as a percentage (0-100). Default value: 0 (no filtering).
    open_close_criterion : str, optional
        The opening/closing can be controlled by a user-specified time, or by a
        user-specified target's surface temperature or incident heat flux.
        Options: "TIME", "TEMPERATURE", "FLUX". Default value: "TIME".
    time : list[float], optional
        Time during the simulation at which to begin or end a change in the open
        fraction. For time-based opening changes, this is a series of time points
        associated with opening fractions. Default units: s, default value: 0 s.
    fraction : list[float], optional
        Fraction between 0 and 1 of the vent width to indicate the vent is closed,
        partially-open, or fully-open at the associated time point.
        Default value: 1 (fully open).
    set_point : float, optional
        The critical value at which the vent opening change will occur. Required when
        ``open_close_criterion`` is "TEMPERATURE" or "FLUX". Can be temperature (°C)
        or flux (kW/m²) depending on criterion.
    device_id : str, optional
        User-specified target used to calculate surface temperature or incident
        heat flux to trigger a vent opening change. Target placement is specified
        by the user as part of the associated target definition.
    pre_fraction : float, optional
        Fraction between 0 and 1 of the vent width to indicate the vent is
        partially open at the start of the simulation. Default value: 1 (fully open).
    post_fraction : float, optional
        Opening fraction at the end of the simulation. The transition from the
        pre-activation fraction to the post-activation fraction is assumed to occur
        over one second beginning when the specified set point value is reached.
        Default value: 1 (fully open).

    Examples
    --------
    Create a supply air system:

    >>> supply_fan = MechanicalVent(
    ...     id="SUPPLY_1",
    ...     comps_ids=["OUTSIDE", "ROOM1"],
    ...     area=[0.1, 0.1],
    ...     heights=[3.0, 2.8],
    ...     orientations=["HORIZONTAL", "HORIZONTAL"],
    ...     flow=0.5,
    ...     cutoffs=[200, 300],
    ...     offsets=[0, 1.0],
    ...     filter_time=0,
    ...     filter_efficiency=0.0,
    ... )

    Create an exhaust fan with time-based control:

    >>> exhaust_fan = MechanicalVent(
    ...     id="EXHAUST_1",
    ...     comps_ids=["KITCHEN", "OUTSIDE"],
    ...     area=[0.05, 0.05],
    ...     heights=[2.5, 0],
    ...     flow=0.3,
    ...     open_close_criterion="TIME",
    ...     time=[0, 300, 600],
    ...     fraction=[0, 1, 0],
    ... )
    """

    _TUPLE_FIELDS = frozenset(
        {"comps_ids", "area", "heights", "orientations", "cutoffs", "offsets"}
    )

    def __init__(
        self,
        id: str,
        comps_ids: tuple[str, str],  # (compartment_from, compartment_to) or "OUTSIDE"
        area: tuple[float, float] | None = None,  # (area_from, area_to) in m²
        heights: tuple[float, float] | None = None,  # (height_from, height_to) in m
        orientations: tuple[str, str]
        | None = None,  # ("HORIZONTAL" or "VERTICAL", "HORIZONTAL" or "VERTICAL")
        flow: float = 0,
        cutoffs: tuple[float, float]
        | None = None,  # (begin_drop_off_pressure, zero_flow_pressure) in Pa
        offsets: tuple[float, float]
        | None = None,  # (x_offset, y_offset) in m for visualization
        filter_time: float = 0,
        filter_efficiency: float = 0,
        open_close_criterion: str | None = None,
        time: list[float] | None = None,
        fraction: list[float] | None = None,
        set_point: float | None = None,
        device_id: str | None = None,
        pre_fraction: float | None = 1,
        post_fraction: float | None = 1,
    ):
        if area is None:
            area = (0, 0)
        if heights is None:
            heights = (0, 0)
        if orientations is None:
            orientations = ("VERTICAL", "VERTICAL")
        if cutoffs is None:
            cutoffs = (200, 300)
        if offsets is None:
            offsets = (0, 0)

        self.id = id
        self.comps_ids = comps_ids
        self.area = area
        self.heights = heights
        self.orientations = orientations
        self.flow = flow
        self.cutoffs = cutoffs
        self.offsets = offsets
        self.filter_time = filter_time
        self.filter_efficiency = filter_efficiency
        self.open_close_criterion = open_close_criterion
        self.time = time
        self.fraction = fraction
        self.set_point = set_point
        self.device_id = device_id
        self.pre_fraction = pre_fraction
        self.post_fraction = post_fraction

        self._validate()
        self._initialized = True

    @property
    def _criterion(self) -> str | None:
        """Use TIME, like CFAST, when time and fraction are given without a criterion."""
        if self.open_close_criterion is None and self.time and self.fraction:
            return "TIME"
        return self.open_close_criterion

    def _validate(self) -> None:
        """Validate the current state of the mechanical vent attributes.

        Raises
        ------
        TypeError
            If time/fraction are not lists.
        ValueError
            If any attribute violates the constraints.

        Warns
        -----
        UserWarning
            If filter_time is negative.
        """
        for param, opt_list_val in (
            ("time", self.time),
            ("fraction", self.fraction),
        ):
            if opt_list_val is not None and not isinstance(opt_list_val, list):
                raise TypeError(
                    f"MechanicalVent '{self.id}': {param} must be a list, got {type(opt_list_val).__name__}."
                )

        if len(self.comps_ids) != 2:
            raise ValueError("comps_ids must contain exactly 2 compartment IDs.")
        if len(self.area) != 2:
            raise ValueError("area must have exactly 2 elements for each compartment.")
        if len(self.heights) != 2:
            raise ValueError(
                "heights must have exactly 2 elements for each compartment."
            )
        if len(self.orientations) != 2:
            raise ValueError(
                "orientations must have exactly 2 elements for each compartment."
            )
        if any(o not in {"VERTICAL", "HORIZONTAL"} for o in self.orientations):
            raise ValueError(
                f"MechanicalVent '{self.id}': orientations must be 'VERTICAL' or "
                f"'HORIZONTAL', got {self.orientations}."
            )
        if self.flow is not None and self.flow < 0:
            raise ValueError(
                f"MechanicalVent '{self.id}': flow={self.flow} must be non-negative. "
                "Air flows from the first compartment of comps_ids to the second. To "
                "extract air from a room, use a positive flow with "
                "comps_ids=['ROOM', 'OUTSIDE']."
            )
        if len(self.cutoffs) != 2:
            raise ValueError(
                "cutoffs must have exactly 2 elements for each compartment."
            )
        if self.cutoffs[0] < 0 or self.cutoffs[1] < 0:
            raise ValueError("cutoffs must be non-negative.")
        if self.cutoffs[1] <= self.cutoffs[0]:
            raise ValueError(
                "Zero flow pressure must be greater than begin drop off pressure."
            )
        if len(self.offsets) != 2:
            raise ValueError("offsets must have exactly 2 elements for x, y location.")
        if self._criterion is not None:
            valid_criteria = {"TIME", "TEMPERATURE", "FLUX"}
            if self._criterion not in valid_criteria:
                raise ValueError(
                    f"MechanicalVent '{self.id}': open_close_criterion="
                    f"'{self.open_close_criterion}' must be one of {valid_criteria}."
                )
            if self._criterion == "TIME":
                if self.time is None or self.fraction is None:
                    raise ValueError(
                        f"MechanicalVent '{self.id}': time and fraction must be "
                        "provided when open_close_criterion='TIME'."
                    )
                if len(self.time) != len(self.fraction):
                    raise ValueError(
                        f"MechanicalVent '{self.id}': time and fraction lists must "
                        "have the same length."
                    )
                if any(t < 0 for t in self.time):
                    raise ValueError(
                        f"MechanicalVent '{self.id}': time values must be "
                        f"non-negative, got {self.time}."
                    )
                if self.time != sorted(self.time):
                    raise ValueError(
                        f"MechanicalVent '{self.id}': time values must be "
                        f"monotonically increasing, got {self.time}."
                    )
            elif self.open_close_criterion in {"TEMPERATURE", "FLUX"}:
                if self.set_point is None:
                    raise ValueError(
                        f"MechanicalVent '{self.id}': set_point must be provided "
                        f"when open_close_criterion='{self.open_close_criterion}'."
                    )
                if self.device_id is None:
                    raise ValueError(
                        f"MechanicalVent '{self.id}': device_id must be provided "
                        f"when open_close_criterion='{self.open_close_criterion}'."
                    )
        elif self.time or self.fraction:
            raise ValueError(
                f"MechanicalVent '{self.id}': time and fraction must be given together."
            )
        elif (
            self.set_point is not None
            or self.device_id is not None
            or self.pre_fraction not in (None, 1)
            or self.post_fraction not in (None, 1)
        ):
            raise ValueError(
                f"MechanicalVent '{self.id}': set_point, device_id, pre_fraction and "
                "post_fraction require open_close_criterion 'TEMPERATURE' or 'FLUX'."
            )

        for i, a in enumerate(self.area):
            if a < 0:
                raise ValueError(
                    f"MechanicalVent '{self.id}': area[{i}]={a} must be non-negative."
                )

        if (
            self.filter_efficiency is not None
            and not 0.0 <= self.filter_efficiency <= 100.0
        ):
            raise ValueError(
                f"MechanicalVent '{self.id}': filter_efficiency={self.filter_efficiency} "
                "must be in [0, 100] (percentage)."
            )

        if self.fraction is not None:
            for i, f in enumerate(self.fraction):
                if not 0.0 <= f <= 1.0:
                    raise ValueError(
                        f"MechanicalVent '{self.id}': fraction[{i}]={f} must be in [0, 1]."
                    )

        for name, val in (
            ("pre_fraction", self.pre_fraction),
            ("post_fraction", self.post_fraction),
        ):
            if val is not None and not 0.0 <= val <= 1.0:
                raise ValueError(
                    f"MechanicalVent '{self.id}': {name}={val} must be in [0, 1]."
                )

        if self.filter_time is not None and self.filter_time < 0:
            warnings.warn(
                f"MechanicalVent '{self.id}': filter_time={self.filter_time} is negative.",
                UserWarning,
                stacklevel=2,
            )

    def __repr__(self) -> str:
        """Return a detailed string representation of the MechanicalVent."""
        return (
            f"MechanicalVent("
            f"id='{self.id}', "
            f"comps_ids={self.comps_ids}, "
            f"flow={self.flow}, "
            f"area={self.area}, "
            f"heights={self.heights}"
            ")"
        )

    def __str__(self) -> str:
        """Return a user-friendly string representation of the MechanicalVent."""
        connection = f"{self.comps_ids[0]} -> {self.comps_ids[1]}"
        flow_str = f"flow: {self.flow} m³/s"
        return f"Mechanical Vent '{self.id}': {connection}, {flow_str}"

    def to_input_string(self) -> str:
        """
        Generate CFAST input file string for this mechanical vent.

        Returns
        -------
        str
            Formatted string ready for inclusion in CFAST input file.

        Examples
        --------
        >>> vent = MechanicalVent(
        ...     id="VENT1",
        ...     comps_ids=["ROOM1", "OUTSIDE"],
        ...     area=[0.1, 0.1],
        ...     heights=[2.5, 0],
        ...     flow=0.5,
        ...     cutoffs=[200, 300],
        ...     offsets=[0, 0],
        ...     filter_time=0,
        ...     filter_efficiency=0,
        ...     open_close_criterion="TIME",
        ...     time=[0, 300, 600],
        ...     fraction=[0, 1, 0],
        ... )
        >>> print(vent.to_input_string())
        &VENT TYPE = 'MECHANICAL' ID = 'VENT1' COMP_IDS = 'ROOM1', 'OUTSIDE' AREAS = 0.1, 0.1 ...
        """
        rec = NamelistRecord("VENT")
        rec.add_field("TYPE", "MECHANICAL")
        rec.add_field("ID", self.id)
        rec.add_list_field("COMP_IDS", self.comps_ids)
        rec.add_list_field("AREAS", self.area)
        rec.add_list_field("HEIGHTS", self.heights)
        rec.add_list_field("ORIENTATIONS", self.orientations)
        rec.add_field("FLOW", self.flow)
        rec.add_list_field("CUTOFFS", self.cutoffs)
        rec.add_list_field("OFFSETS", self.offsets)

        if self._criterion is not None:
            rec.add_field("CRITERION", self._criterion)
            if self._criterion == "TIME":
                rec.add_list_field("T", self.time)
                rec.add_list_field("F", self.fraction)
            elif self.open_close_criterion in {"TEMPERATURE", "FLUX"}:
                rec.add_numeric_field("SETPOINT", self.set_point)
                rec.add_field("DEVC_ID", self.device_id)
                rec.add_field("PRE_FRACTION", self.pre_fraction)
                rec.add_field("POST_FRACTION", self.post_fraction)

        rec.add_field("FILTER_TIME", self.filter_time)
        rec.add_field("FILTER_EFFICIENCY", self.filter_efficiency)

        return rec.build()
