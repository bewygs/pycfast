"""
Surface connections module for CFAST simulations.

This module provides the SurfaceConnection class for defining heat transfer
between compartments through solid boundaries (walls, ceilings, and floors)
by means of conduction.
"""

from __future__ import annotations

import os
import sys
import warnings

from ._base_component import CFASTComponent
from .utils.namelist import NUMBER_TYPES, NamelistRecord

_PACKAGE_DIR = os.path.dirname(os.path.abspath(__file__)) + os.sep


def _user_stacklevel() -> int:
    """Return the ``stacklevel`` that points at the first caller outside PyCFAST."""
    # Start at the function that calls warnings.warn (the caller of this helper)
    frame = sys._getframe(1)
    level = 1
    while frame.f_back is not None and frame.f_code.co_filename.startswith(
        _PACKAGE_DIR
    ):
        frame = frame.f_back
        level += 1
    return level


class SurfaceConnection(CFASTComponent):
    """
    Represents surface connections for heat transfer between compartments in CFAST.

    .. deprecated:: 0.3.0
        ``SurfaceConnection`` will be removed after the CFAST 8 release with PyCFAST
        0.4.0 because CFAST 8 ignores the ``&CONN`` namelist.

    The Surface Connections functionality allows the user to define heat transfer
    between compartments in a simulation. Energy can be transferred from compartment
    to compartment through solid boundaries (walls, ceilings and floors) by means
    of conduction. The heat transfer between connected compartments is modeled by
    setting the boundary condition for the outside surface of a compartment to the
    temperature of the outside surface of the connected compartment. Temperatures
    are determined by the solver so that the heat flux striking the wall surface
    (both interior and exterior) is consistent with the temperature gradient at
    that surface.

    There are two types of surface connections:

    - **Horizontal Heat Transfer (Wall Connections)**: Heat transfer through
      vertical surfaces (walls) between adjacent compartments. The fraction
      parameter specifies what portion of the vertical surface area connects
      the two compartments.

    - **Vertical Heat Transfer (Floor/Ceiling Connections)**: Heat transfer
      through horizontal surfaces between compartments stacked vertically.
      The connection is through the floor of the top compartment and the
      ceiling of the bottom compartment.

    Important considerations:

    - For horizontal heat transfer, you must include a connection for each
      compartment (bidirectional: compartment 1→2 AND compartment 2→1)
    - For consistency, the fraction for each compartment needs to specify
      equal areas in the two compartments
    - Fractions for connections should add to unity
    - An error is generated if fractions for a compartment add to >1
    - If fractions add to <1, remaining surface area connects to outdoors

    Parameters
    ----------
    conn_type : str
        Type of surface connection. Options: "WALL" for horizontal heat transfer
        through vertical surfaces, "FLOOR" for vertical heat transfer through
        horizontal surfaces.
    comp_id : str
        First compartment ID. For wall connections, this is the first of the
        compartments whose walls are connected for horizontal heat transfer.
        For floor connections, this is the top compartment (connection through
        its floor).
    comp_ids : str
        Second compartment ID. For wall connections, this is the second of the
        compartments whose walls are connected for horizontal heat transfer.
        For floor connections, this is the bottom compartment (connection through
        its ceiling).
    fraction : float | None
        Fraction of vertical surface areas connected (0-1). Only used for wall
        connections. Specifies the fraction of the vertical surface area of the
        first compartment that connects the first and second compartment pair.
        Must be None for floor/ceiling connections.

    Raises
    ------
    TypeError
        If conn_type is not a str, if comp_id or comp_ids are not strings,
        or if fraction is not numeric when provided.
    ValueError
        If conn_type is not "WALL" or "FLOOR", if comp_id or comp_ids are
        empty strings, if comp_id equals comp_ids, if fraction is missing
        for wall connections, or if fraction is outside [0, 1].

    Notes
    -----
    For wall connections between compartments of different sizes, the fraction
    values must be calculated to ensure equal contact areas:
    - Connection 1→2: fraction = contact_area / total_wall_area_comp1
    - Connection 2→1: fraction = contact_area / total_wall_area_comp2

    For floor/ceiling connections, the entire horizontal interface is assumed
    to participate in heat transfer, so no fraction is needed.

    Examples
    --------
    Create a wall connection between two rooms:

    >>> # For 1mx1mx1m compartments sharing 1m² wall out of 4m² total wall area
    >>> wall_conn_1to2 = SurfaceConnection.wall_connection(
    ...     comp_id="ROOM1",
    ...     comp_ids="ROOM2",
    ...     fraction=0.25
    ... )
    >>> wall_conn_2to1 = SurfaceConnection.wall_connection(
    ...     comp_id="ROOM2",
    ...     comp_ids="ROOM1",
    ...     fraction=0.25
    ... )

    Create a floor/ceiling connection between stacked compartments:

    >>> floor_conn = SurfaceConnection.ceiling_floor_connection(
    ...     comp_id="UPPER_ROOM",
    ...     comp_ids="LOWER_ROOM"
    ... )

    Different sized compartments example:

    >>> # Compartment 1: 1x1x1m, Compartment 2: 2x2x2m
    >>> # Connection 1→2: 1m²/4m² = 0.25
    >>> # Connection 2→1: 1m²/16m² = 0.125 (same 1m² area, different base)
    >>> conn_1to2 = SurfaceConnection.wall_connection("COMP1", "COMP2", 0.25)
    >>> conn_2to1 = SurfaceConnection.wall_connection("COMP2", "COMP1", 0.125)
    """

    def __init__(
        self,
        conn_type: str,
        comp_id: str,
        comp_ids: str,
        fraction: float | None = None,
    ):
        warnings.warn(
            "SurfaceConnection is deprecated and will be removed in PyCFAST 0.4.0: "
            "CFAST 8 ignores the &CONN namelist.",
            FutureWarning,
            stacklevel=_user_stacklevel(),
        )
        self.conn_type = conn_type  # "FLOOR" or "WALL"
        self.comp_id = comp_id  # id of the first compartment, to be validate in _validate_dependencies in CFASTModel
        self.comp_ids = comp_ids  # id of the second compartment
        self.fraction = fraction

        self._validate()
        self._initialized = True

    def _validate(self) -> None:
        """Validate the current state of the surface connection attributes.

        Raises
        ------
        TypeError
            If conn_type, comp_id, or comp_ids are not strings, or if fraction
            is not numeric when provided.
        ValueError
            If any attribute violates the constraints.

        Warns
        -----
        UserWarning
            If fraction is provided for a FLOOR connection (should be None).
        """
        if not isinstance(self.conn_type, str):
            raise TypeError(
                f"SurfaceConnection: conn_type must be a str, got {type(self.conn_type).__name__}."
            )
        if not isinstance(self.comp_id, str):
            raise TypeError(
                f"SurfaceConnection: comp_id must be a str, got {type(self.comp_id).__name__}."
            )
        if not self.comp_id:
            raise ValueError("SurfaceConnection: comp_id must be a non-empty string.")
        if not isinstance(self.comp_ids, str):
            raise TypeError(
                f"SurfaceConnection: comp_ids must be a str, got {type(self.comp_ids).__name__}."
            )
        if not self.comp_ids:
            raise ValueError("SurfaceConnection: comp_ids must be a non-empty string.")
        if self.comp_id == self.comp_ids:
            raise ValueError(
                f"SurfaceConnection: comp_id and comp_ids must differ, got '{self.comp_id}' for both."
            )

        valid_types = {"WALL", "FLOOR"}
        if self.conn_type not in valid_types:
            raise ValueError(
                f"SurfaceConnection: conn_type='{self.conn_type}' must be one of {valid_types}."
            )

        if self.conn_type == "WALL":
            if self.fraction is None:
                raise ValueError(
                    "SurfaceConnection: WALL connection requires a fraction value."
                )
            if not isinstance(self.fraction, NUMBER_TYPES):
                raise TypeError(
                    f"SurfaceConnection: fraction must be a float, got {type(self.fraction).__name__}."
                )
            if not 0.0 <= self.fraction <= 1.0:
                raise ValueError(
                    f"SurfaceConnection: fraction={self.fraction} must be in [0, 1] for WALL connections."
                )
        else:  # FLOOR
            if self.fraction is not None:
                warnings.warn(
                    "SurfaceConnection: fraction should be None for FLOOR connections.",
                    UserWarning,
                    stacklevel=2,
                )

    def __repr__(self) -> str:
        """Return a detailed string representation of the SurfaceConnection."""
        return (
            f"SurfaceConnection("
            f"conn_type='{self.conn_type}', "
            f"comp_id='{self.comp_id}', "
            f"comp_ids='{self.comp_ids}', "
            f"fraction={self.fraction}"
            ")"
        )

    def __str__(self) -> str:
        """Return a user-friendly string representation of the SurfaceConnection."""
        connection = f"{self.comp_id} -> {self.comp_ids}"
        return f"Surface Connection ({self.conn_type}): {connection}"

    def to_input_string(self) -> str:
        """
        Convert the surface connection to a formatted string for CFAST input file.

        Returns
        -------
        str
            Formatted string ready for inclusion in CFAST input file.

        Examples
        --------
        >>> wall_conn = SurfaceConnection.wall_connection("ROOM1", "ROOM2", 0.25)
        >>> print(wall_conn.to_input_string())
        &CONN TYPE = 'WALL' COMP_ID = 'ROOM1' COMP_IDS = 'ROOM2' F = 0.25 /

        >>> floor_conn = SurfaceConnection.ceiling_floor_connection("UPPER", "LOWER")
        >>> print(floor_conn.to_input_string())
        &CONN TYPE = 'FLOOR' COMP_ID = 'UPPER' COMP_IDS = 'LOWER' /
        """
        rec = NamelistRecord("CONN")
        rec.add_field("TYPE", self.conn_type)
        rec.add_field("COMP_ID", self.comp_id)
        rec.add_field("COMP_IDS", self.comp_ids)

        if self.conn_type == "WALL":
            rec.add_field("F", self.fraction)

        return rec.build()

    @classmethod
    def wall_connection(
        cls, comp_id: str, comp_ids: str, fraction: float
    ) -> SurfaceConnection:
        """
        Create a surface connection for horizontal heat transfer through walls.

        Parameters
        ----------
        comp_id : str
            First compartment identifier (source compartment for this connection).
        comp_ids : str
            Second compartment identifier (target compartment for this connection).
        fraction : float
            Fraction of the vertical surface area of the first compartment that
            connects to the second compartment. Valid range: 0.0 to 1.0.
            This represents the contact area divided by the total wall area
            of the source compartment.

        Returns
        -------
        SurfaceConnection
            Configured surface connection instance for wall heat transfer.

        Examples
        --------
        >>> wall_conn = SurfaceConnection.wall_connection("ROOM1", "ROOM2", 0.25)
        """
        return cls(
            conn_type="WALL", comp_id=comp_id, comp_ids=comp_ids, fraction=fraction
        )

    @classmethod
    def ceiling_floor_connection(cls, comp_id: str, comp_ids: str) -> SurfaceConnection:
        """
        Create a surface connection for vertical heat transfer through floors/ceilings.

        Parameters
        ----------
        comp_id : str
            Top compartment identifier. Heat transfer occurs through the floor
            of this compartment.
        comp_ids : str
            Bottom compartment identifier. Heat transfer occurs through the
            ceiling of this compartment.

        Returns
        -------
        SurfaceConnection
            Configured surface connection instance for floor/ceiling heat transfer.

        Examples
        --------
        >>> floor_conn = SurfaceConnection.ceiling_floor_connection("UPPER_ROOM", "LOWER_ROOM")
        """
        return cls(conn_type="FLOOR", comp_id=comp_id, comp_ids=comp_ids, fraction=None)
