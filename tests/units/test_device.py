from __future__ import annotations

import numpy as np
import pytest

from pycfast.device import Device

"""
Tests for the Device class.
"""


class TestDevice:
    """Test class for Device."""

    def test_init_plate_target(self):
        """Test initialization of a PLATE target device."""
        device = Device(
            id="TARGET1",
            comp_id="ROOM1",
            location=[1.0, 2.0, 1.5],
            type="PLATE",
            material_id="STEEL",
            normal=[0, 0, -1],
            thickness=0.001,
            temperature_depth=0.0005,
            depth_units="M",
        )
        assert device.id == "TARGET1"
        assert device.comp_id == "ROOM1"
        assert device.location == (1.0, 2.0, 1.5)
        assert device.type == "PLATE"
        assert device.material_id == "STEEL"
        assert device.normal == (0, 0, -1)
        assert device.surface_orientation is None
        assert device.thickness == 0.001
        assert device.temperature_depth == 0.0005
        assert device.depth_units == "M"

    def test_init_cylinder_target(self):
        """Test initialization of a CYLINDER target device."""
        device = Device(
            id="TARGET2",
            comp_id="ROOM1",
            location=[2.0, 3.0, 2.0],
            type="CYLINDER",
            material_id="ALUMINUM",
            surface_orientation="CEILING",
            temperature_depth=0.001,
        )
        assert device.id == "TARGET2"
        assert device.type == "CYLINDER"
        assert device.material_id == "ALUMINUM"
        assert device.surface_orientation == "CEILING"
        assert device.normal is None
        assert device.temperature_depth == 0.001

    def test_init_heat_detector(self):
        """Test initialization of a HEAT_DETECTOR device."""
        device = Device(
            id="HD1",
            comp_id="ROOM1",
            location=[1.5, 1.5, 2.3],
            type="HEAT_DETECTOR",
            setpoint=70.0,
            rti=50.0,
        )
        assert device.id == "HD1"
        assert device.type == "HEAT_DETECTOR"
        assert device.setpoint == 70.0
        assert device.rti == 50.0

    def test_init_smoke_detector(self):
        """Test initialization of a SMOKE_DETECTOR device."""
        device = Device(
            id="SD1",
            comp_id="ROOM1",
            location=[2.0, 2.0, 2.3],
            type="SMOKE_DETECTOR",
            obscuration=25.0,
        )
        assert device.id == "SD1"
        assert device.type == "SMOKE_DETECTOR"
        assert device.obscuration == 25.0

    def test_init_sprinkler(self):
        """Test initialization of a SPRINKLER device."""
        device = Device(
            id="SPR1",
            comp_id="ROOM1",
            location=[3.0, 3.0, 2.4],
            type="SPRINKLER",
            setpoint=68.0,
            rti=165.0,
            spray_density=0.003,
        )
        assert device.id == "SPR1"
        assert device.type == "SPRINKLER"
        assert device.setpoint == 68.0
        assert device.rti == 165.0
        assert device.spray_density == 0.003

    def test_init_invalid_location_length(self):
        """Test that initialization fails with wrong location dimensions."""
        with pytest.raises(
            ValueError, match="location must be a sequence of 3 numbers"
        ):
            Device(
                id="DEV1",
                comp_id="ROOM1",
                location=[1.0, 2.0],  # Only 2 coordinates
                type="PLATE",
                material_id="STEEL",
                normal=[0, 0, -1],
                temperature_depth=0.0005,
            )

    def test_init_location_not_a_sequence(self):
        """Test that initialization fails with TypeError when location is a string."""
        with pytest.raises(TypeError, match="location must be a sequence"):
            Device(
                id="DEV1",
                comp_id="ROOM1",
                location="1.0,2.0,1.5",  # type: ignore[arg-type]
                type="PLATE",
                material_id="STEEL",
                normal=[0, 0, -1],
                temperature_depth=0.0005,
            )

    def test_init_normal_not_a_sequence(self):
        """Test that initialization fails with TypeError when normal is a string."""
        with pytest.raises(TypeError, match="normal must be a sequence"):
            Device(
                id="DEV1",
                comp_id="ROOM1",
                location=[1.0, 2.0, 1.5],
                type="PLATE",
                material_id="STEEL",
                normal="0,0,-1",  # type: ignore[arg-type]
                temperature_depth=0.0005,
            )

    def test_init_convection_coefficients_not_a_sequence(self):
        """Test that initialization fails when convection_coefficients is a float."""
        with pytest.raises(
            TypeError, match="convection_coefficients must be a sequence"
        ):
            Device(
                id="DEV1",
                comp_id="ROOM1",
                location=[1.0, 2.0, 1.5],
                type="PLATE",
                material_id="STEEL",
                normal=[0, 0, -1],
                convection_coefficients=10.0,  # type: ignore[arg-type]
            )

    def test_sequence_params_accept_list_and_tuple(self):
        """Test that location/normal/convection_coefficients accept both forms."""
        from_list = Device(
            id="DEV1",
            comp_id="ROOM1",
            location=[1.0, 2.0, 1.5],
            type="PLATE",
            material_id="STEEL",
            normal=[0, 0, -1],
            convection_coefficients=[10.0, 20.0],
        )
        from_tuple = Device(
            id="DEV1",
            comp_id="ROOM1",
            location=(1.0, 2.0, 1.5),
            type="PLATE",
            material_id="STEEL",
            normal=(0, 0, -1),
            convection_coefficients=(10.0, 20.0),
        )
        for device in (from_list, from_tuple):
            assert device.location == (1.0, 2.0, 1.5)
            assert device.normal == (0, 0, -1)
            assert device.convection_coefficients == (10.0, 20.0)
            assert isinstance(device.location, tuple)
            assert isinstance(device.normal, tuple)
            assert isinstance(device.convection_coefficients, tuple)

    def test_convection_coefficients_invalid_length(self):
        """Test that convection_coefficients rejects sequences of length != 2."""
        with pytest.raises(ValueError, match="convection_coefficients must contain"):
            Device(
                id="DEV1",
                comp_id="ROOM1",
                location=[1.0, 2.0, 1.5],
                type="PLATE",
                material_id="STEEL",
                normal=[0, 0, -1],
                convection_coefficients=[10.0, 20.0, 30.0],
            )

    def test_valid_surface_orientations_constant(self):
        """Test that VALID_SURFACE_ORIENTATIONS contains the expected values."""
        expected = {
            "CEILING",
            "FRONT WALL",
            "BACK WALL",
            "LEFT WALL",
            "RIGHT WALL",
            "FLOOR",
        }
        assert Device.VALID_SURFACE_ORIENTATIONS == expected

    def test_numpy_location_and_normal(self):
        """Test that NumPy locations and normals are written as plain numbers."""
        vector = np.array([0.1, 0.0, 1.0], dtype=np.float32)
        device = Device(
            id="DEV1",
            comp_id="ROOM1",
            location=vector,  # type: ignore[arg-type]
            type="PLATE",
            material_id="STEEL",
            normal=vector,  # type: ignore[arg-type]
        )
        result = device.to_input_string()
        assert "LOCATION = 0.1, 0.0, 1.0 " in result
        assert "NORMAL = 0.1, 0.0, 1.0 " in result

    def test_init_invalid_location_type(self):
        """Test that non-numeric location values raise TypeError."""
        with pytest.raises(TypeError, match="location coordinates must be numbers"):
            invalid_location = [1.0, "invalid", 1.5]  # type: ignore
            Device(
                id="DEV1",
                comp_id="ROOM1",
                location=invalid_location,
                type="PLATE",
                material_id="STEEL",
                normal=[0, 0, -1],
                temperature_depth=0.0005,
            )

    def test_init_target_missing_material_id(self):
        """Test that target initialization fails without material_id."""
        with pytest.raises(ValueError, match="requires material_id"):
            Device(
                id="TARGET1",
                comp_id="ROOM1",
                location=[1.0, 2.0, 1.5],
                type="PLATE",
                material_id="",  # Empty material ID
                normal=[0, 0, -1],
                temperature_depth=0.0005,
            )

    def test_init_target_with_default_temperature_depth(self):
        """Test that target initialization uses default temperature_depth when not specified."""
        device = Device(
            id="TARGET1",
            comp_id="ROOM1",
            location=[1.0, 2.0, 1.5],
            type="PLATE",
            material_id="STEEL",
            normal=[0, 0, -1],
            # temperature_depth not specified, should use default
        )
        # Same defaults as CFAST
        assert "TEMPERATURE_DEPTH = 0.5 DEPTH_UNITS = 'FRACTION'" in (
            device.to_input_string()
        )

    def test_init_target_both_normal_and_orientation(self):
        """Test that target initialization fails with both normal and surface_orientation."""
        with pytest.raises(ValueError, match="either normal or surface_orientation"):
            Device(
                id="TARGET1",
                comp_id="ROOM1",
                location=[1.0, 2.0, 1.5],
                type="PLATE",
                material_id="STEEL",
                normal=[0, 0, -1],
                surface_orientation="CEILING",  # Both provided
                temperature_depth=0.0005,
            )

    def test_init_target_neither_normal_nor_orientation(self):
        """Test that target initialization fails without normal or surface_orientation."""
        with pytest.raises(ValueError, match="either normal or surface_orientation"):
            Device(
                id="TARGET1",
                comp_id="ROOM1",
                location=[1.0, 2.0, 1.5],
                type="PLATE",
                material_id="STEEL",
                temperature_depth=0.0005,
                # Neither normal nor surface_orientation provided
            )

    def test_init_target_invalid_normal(self):
        """Test that target initialization fails with invalid vector length."""
        with pytest.raises(ValueError, match="normal must be a sequence of 3 numbers"):
            Device(
                id="TARGET1",
                comp_id="ROOM1",
                location=[1.0, 2.0, 1.5],
                type="PLATE",
                material_id="STEEL",
                normal=[0, 0],  # Only 2 components
                temperature_depth=0.0005,
            )

    def test_init_target_zero_normal(self):
        """Test that a null normal vector is rejected."""
        with pytest.raises(ValueError, match="normal can't be"):
            Device.create_target(
                id="T1",
                comp_id="ROOM1",
                location=[1, 1, 0],
                type="PLATE",
                material_id="STEEL",
                normal=[0, 0, 0],
            )

    def test_init_target_non_numeric_normal(self):
        """Test that a non-numeric normal component raises TypeError."""
        with pytest.raises(TypeError, match="normal components must be numbers"):
            Device(
                id="TARGET1",
                comp_id="ROOM1",
                location=[1.0, 2.0, 1.5],
                type="PLATE",
                material_id="STEEL",
                normal=[0, "x", -1],  # type: ignore[list-item]
                temperature_depth=0.0005,
            )

    def test_init_invalid_temperature_depth_fraction(self):
        """Test that temperature_depth outside [0, 1] fails when depth_units is not 'M'."""
        with pytest.raises(ValueError, match=r"must be in \[0, 1\]"):
            Device(
                id="TARGET1",
                comp_id="ROOM1",
                location=[1.0, 2.0, 1.5],
                type="PLATE",
                material_id="STEEL",
                normal=[0, 0, -1],
                depth_units="FRACTION",
                temperature_depth=1.5,
            )

    def test_invalid_depth_units(self):
        """Test that a unit CFAST would read as meters fails."""
        with pytest.raises(ValueError, match="must be 'FRACTION' or 'M'"):
            Device(
                id="TARGET1",
                comp_id="ROOM1",
                location=[1.0, 2.0, 1.5],
                type="PLATE",
                material_id="STEEL",
                normal=[0, 0, -1],
                depth_units="fraction",
            )

    def test_init_invalid_temperature_depth_meters(self):
        """Test that temperature_depth < 0 fails when depth_units='M'."""
        with pytest.raises(ValueError, match=r"must be >= 0 when depth_units='M'"):
            Device(
                id="TARGET1",
                comp_id="ROOM1",
                location=[1.0, 2.0, 1.5],
                type="PLATE",
                material_id="STEEL",
                normal=[0, 0, -1],
                depth_units="M",
                temperature_depth=-0.1,
            )

    @pytest.mark.parametrize("depth", [0, 1.5])
    def test_init_valid_temperature_depth_meters(self, depth: float):
        """Test that 0 (front surface) and more than 1 are valid in meters."""
        device = Device(
            id="TARGET1",
            comp_id="ROOM1",
            location=[1.0, 2.0, 1.5],
            type="PLATE",
            material_id="STEEL",
            normal=[0, 0, -1],
            depth_units="M",
            temperature_depth=depth,
        )
        assert device.temperature_depth == depth

    @pytest.mark.parametrize(
        ("device_type", "extra_kwargs"),
        [
            pytest.param("HEAT_DETECTOR", {"setpoint": 70.0}, id="heat-detector"),
            pytest.param(
                "SPRINKLER", {"setpoint": 70.0, "spray_density": 0.003}, id="sprinkler"
            ),
        ],
    )
    def test_init_rti_zero_or_negative(self, device_type: str, extra_kwargs: dict):
        """Test that detector/sprinkler initialization fails with zero or negative RTI."""
        with pytest.raises(ValueError, match="rti must be positive"):
            Device(
                id="D1",
                comp_id="ROOM1",
                location=[1.5, 1.5, 2.3],
                type=device_type,
                rti=0.0,
                **extra_kwargs,
            )

    @pytest.mark.parametrize(
        ("device_type", "extra_kwargs"),
        [
            pytest.param("HEAT_DETECTOR", {"rti": 1.0}, id="heat-detector"),
            pytest.param(
                "SPRINKLER", {"rti": 1.0, "spray_density": 0.003}, id="sprinkler"
            ),
        ],
    )
    def test_init_setpoint_zero_or_negative(self, device_type: str, extra_kwargs: dict):
        """Test that detector/sprinkler initialization fails with zero or negative setpoint."""
        with pytest.raises(ValueError, match="setpoint must be positive"):
            Device(
                id="D1",
                comp_id="ROOM1",
                location=[1.5, 1.5, 2.3],
                type=device_type,
                setpoint=0.0,
                **extra_kwargs,
            )

    def test_init_sprinkler_spray_density_zero_is_valid(self):
        """Test that spray_density=0.0 is valid (sprinkler activates but applies no suppression)."""
        device = Device(
            id="HD1",
            comp_id="ROOM1",
            location=[1.5, 1.5, 2.3],
            type="SPRINKLER",
            setpoint=70.0,
            rti=1.0,
            spray_density=0.0,
        )
        assert device.spray_density == 0.0

    def test_init_sprinkler_spray_density_negative(self):
        """Test that sprinkler initialization fails with negative spray density."""
        with pytest.raises(ValueError, match="spray_density must be >= 0"):
            Device(
                id="HD1",
                comp_id="ROOM1",
                location=[1.5, 1.5, 2.3],
                type="SPRINKLER",
                setpoint=70.0,
                rti=1.0,
                spray_density=-0.001,
            )

    def test_init_smoke_detector_invalid_obscuration_value(self):
        """Test that smoke detector initialization fails with invalid obscuration value (out of [0, 100])."""
        with pytest.warns(UserWarning, match="This may cause inaccurate results"):
            Device(
                id="SD1",
                comp_id="ROOM1",
                location=[2.0, 2.0, 2.3],
                type="SMOKE_DETECTOR",
                obscuration=-5.0,  # Invalid obscuration
            )

    def test_init_smoke_detector_with_setpoint(self):
        """Test that a setpoint is rejected for a smoke detector."""
        with pytest.raises(ValueError, match="set obscuration instead"):
            Device(
                id="SD1",
                comp_id="ROOM1",
                location=[2.0, 2.0, 2.3],
                type="SMOKE_DETECTOR",
                setpoint=3,
            )

    def test_init_heat_detector_missing_parameters(self):
        """Test that heat detector initialization fails without required parameters."""
        with pytest.raises(ValueError, match="HEAT_DETECTOR requires setpoint and rti"):
            Device(
                id="HD1",
                comp_id="ROOM1",
                location=[1.5, 1.5, 2.3],
                type="HEAT_DETECTOR",
                setpoint=70.0,
                # Missing rti
            )

    def test_init_smoke_detector_with_default_obscuration(self):
        """Test that smoke detector initialization uses default obscuration when not specified."""
        device = Device(
            id="SD1",
            comp_id="ROOM1",
            location=[2.0, 2.0, 2.3],
            type="SMOKE_DETECTOR",
            # obscuration not specified, should use default
        )
        # Should use default value of 23.93
        assert device.obscuration == 23.93

    def test_init_sprinkler_missing_parameters(self):
        """Test that sprinkler initialization fails without required parameters."""
        with pytest.raises(
            ValueError, match="SPRINKLER requires setpoint, rti, and spray_density"
        ):
            Device(
                id="SPR1",
                comp_id="ROOM1",
                location=[3.0, 3.0, 2.4],
                type="SPRINKLER",
                setpoint=68.0,
                rti=165.0,
                # Missing spray_density
            )

    def test_init_unknown_device_type(self):
        """Test that initialization fails with unknown device type."""
        with pytest.raises(ValueError, match="Unknown device type"):
            Device(
                id="DEV1",
                comp_id="ROOM1",
                location=[1.0, 2.0, 1.5],
                type="UNKNOWN_TYPE",
                material_id="STEEL",
            )

    def test_to_input_string_plate_target_with_normal(self):
        """Test input string generation for plate target with normal vector."""
        device = Device(
            id="TARGET1",
            comp_id="ROOM1",
            location=[1.0, 2.0, 1.5],
            type="PLATE",
            material_id="STEEL",
            normal=[0, 0, -1],
            thickness=0.001,
            temperature_depth=0.0005,
            depth_units="M",
        )
        result = device.to_input_string()
        expected_parts = [
            "ID = 'TARGET1'",
            "COMP_ID = 'ROOM1'",
            "LOCATION = 1.0, 2.0, 1.5",
            "TYPE = 'PLATE'",
            "MATL_ID = 'STEEL'",
            "NORMAL = 0, 0, -1",
            "THICKNESS = 0.001",
            "TEMPERATURE_DEPTH = 0.0005",
            "DEPTH_UNITS = 'M'",
        ]
        for part in expected_parts:
            assert part in result
        assert result.startswith("&DEVC")
        assert result.endswith("/\n")

    def test_to_input_string_plate_target_with_surface_orientation(self):
        """Test input string generation for plate target with surface orientation."""
        device = Device(
            id="TARGET2",
            comp_id="ROOM1",
            location=[2.0, 3.0, 2.0],
            type="PLATE",
            material_id="ALUMINUM",
            surface_orientation="CEILING",
            temperature_depth=0.001,
        )
        result = device.to_input_string()
        assert "SURFACE_ORIENTATION = 'CEILING'" in result
        assert "NORMAL" not in result

    def test_to_input_string_heat_detector(self):
        """Test input string generation for heat detector."""
        device = Device(
            id="HD1",
            comp_id="ROOM1",
            location=[1.5, 1.5, 2.3],
            type="HEAT_DETECTOR",
            setpoint=70.0,
            rti=50.0,
        )
        result = device.to_input_string()
        expected_parts = [
            "ID = 'HD1'",
            "TYPE = 'HEAT_DETECTOR'",
            "SETPOINT = 70.0",
            "RTI = 50.0",
        ]
        for part in expected_parts:
            assert part in result
        assert "MATL_ID" not in result  # Shouldn't include material for detectors

    def test_to_input_string_smoke_detector(self):
        """Test input string generation for smoke detector."""
        device = Device(
            id="SD1",
            comp_id="ROOM1",
            location=[2.0, 2.0, 2.3],
            type="SMOKE_DETECTOR",
            obscuration=25.0,
        )
        result = device.to_input_string()
        assert "TYPE = 'SMOKE_DETECTOR'" in result
        assert "SETPOINT = 25.0" in result

    def test_to_input_string_sprinkler(self):
        """Test input string generation for sprinkler."""
        device = Device(
            id="SPR1",
            comp_id="ROOM1",
            location=[3.0, 3.0, 2.4],
            type="SPRINKLER",
            setpoint=68.0,
            rti=165.0,
            spray_density=0.003,
        )
        result = device.to_input_string()
        expected_parts = [
            "TYPE = 'SPRINKLER'",
            "SETPOINT = 68.0",
            "RTI = 165.0",
            "SPRAY_DENSITY = 0.003",
        ]
        for part in expected_parts:
            assert part in result

    def test_to_input_string_with_adiabatic(self):
        """Test input string generation with adiabatic flag."""
        device = Device(
            id="DEV1",
            comp_id="ROOM1",
            location=[1.0, 2.0, 1.5],
            type="PLATE",
            material_id="STEEL",
            normal=[0, 0, -1],
            thickness=0.001,
            temperature_depth=0.0005,
            adiabatic=True,
        )
        result = device.to_input_string()
        assert "ADIABATIC_TARGET = .TRUE." in result

    def test_to_input_string_with_convection_coefficients(self):
        """Test input string generation with convection coefficients."""
        device = Device(
            id="DEV2",
            comp_id="ROOM1",
            location=[1.0, 2.0, 1.5],
            type="PLATE",
            material_id="STEEL",
            normal=[0, 0, -1],
            thickness=0.001,
            temperature_depth=0.0005,
            convection_coefficients=[10.0, 20.0],
        )
        result = device.to_input_string()
        assert "CONVECTION_COEFFICIENTS = 10.0, 20.0" in result

    # Test class methods
    def test_create_target_classmethod(self):
        """Test the create_target class method."""
        device = Device.create_target(
            id="TARGET1",
            comp_id="ROOM1",
            location=[1.0, 2.0, 1.5],
            type="PLATE",
            material_id="STEEL",
            normal=[0, 0, -1],
            temperature_depth=0.0005,
            thickness=0.001,
        )
        assert isinstance(device, Device)
        assert device.type == "PLATE"
        assert device.material_id == "STEEL"
        assert device.normal == (0, 0, -1)

    def test_create_target_classmethod_validation(self):
        """Test that create_target class method validates inputs."""
        with pytest.raises(ValueError, match="either normal or surface_orientation"):
            Device.create_target(
                id="TARGET1",
                comp_id="ROOM1",
                location=[1.0, 2.0, 1.5],
                type="PLATE",
                material_id="STEEL",
                temperature_depth=0.0005,
                # Neither normal nor surface_orientation provided
            )

    @pytest.mark.parametrize(
        ("factory_method", "factory_kwargs", "expected_type", "extra_checks"),
        [
            pytest.param(
                "create_heat_detector",
                {
                    "id": "HD1",
                    "comp_id": "ROOM1",
                    "location": [1.5, 1.5, 2.3],
                    "setpoint": 70.0,
                    "rti": 50.0,
                },
                "HEAT_DETECTOR",
                {"setpoint": 70.0, "rti": 50.0},
                id="heat-detector",
            ),
            pytest.param(
                "create_smoke_detector",
                {
                    "id": "SD1",
                    "comp_id": "ROOM1",
                    "location": [2.0, 2.0, 2.3],
                    "obscuration": 25.0,
                },
                "SMOKE_DETECTOR",
                {"obscuration": 25.0},
                id="smoke-detector",
            ),
            pytest.param(
                "create_sprinkler",
                {
                    "id": "SPR1",
                    "comp_id": "ROOM1",
                    "location": [3.0, 3.0, 2.4],
                    "setpoint": 68.0,
                    "rti": 165.0,
                    "spray_density": 0.003,
                },
                "SPRINKLER",
                {"setpoint": 68.0, "rti": 165.0, "spray_density": 0.003},
                id="sprinkler",
            ),
        ],
    )
    def test_create_device_classmethod(
        self,
        factory_method: str,
        factory_kwargs: dict,
        expected_type: str,
        extra_checks: dict,
    ):
        """Test device creation class methods."""
        method = getattr(Device, factory_method)
        device = method(**factory_kwargs)
        assert isinstance(device, Device)
        assert device.type == expected_type
        for attr, value in extra_checks.items():
            assert getattr(device, attr) == value

    def test_repr_target(self):
        """Test __repr__ method for target device."""
        device = Device(
            id="TEMP_01",
            comp_id="ROOM1",
            location=[1.0, 2.0, 1.5],
            type="PLATE",
            material_id="STEEL",
            normal=[0, 0, -1],
            thickness=0.001,
            temperature_depth=0.0005,
        )

        repr_str = repr(device)
        assert "Device(" in repr_str
        assert "id='TEMP_01'" in repr_str
        assert "type='PLATE'" in repr_str
        assert "comp_id='ROOM1'" in repr_str
        assert "location=(1.0, 2.0, 1.5)" in repr_str
        assert "material_id='STEEL'" in repr_str
        assert "thickness=0.001" in repr_str
        assert "temperature_depth=0.0005" in repr_str

    def test_repr_detector(self):
        """Test __repr__ method for detector device."""
        device = Device.create_heat_detector(
            id="HD_01",
            comp_id="ROOM1",
            location=[2.0, 2.0, 2.4],
            setpoint=74.0,
            rti=50.0,
        )

        repr_str = repr(device)
        assert "Device(" in repr_str
        assert "id='HD_01'" in repr_str
        assert "type='HEAT_DETECTOR'" in repr_str
        assert "setpoint=74.0" in repr_str
        assert "rti=50.0" in repr_str

    def test_str_target(self):
        """Test __str__ method for target device."""
        device = Device(
            id="TEMP_01",
            comp_id="LIVING_ROOM",
            location=[1.0, 2.0, 1.5],
            type="PLATE",
            material_id="STEEL",
            normal=[0, 0, -1],
            thickness=0.002,
            temperature_depth=0.001,
        )

        str_repr = str(device)
        assert "Target 'TEMP_01' (PLATE)" in str_repr
        assert "in 'LIVING_ROOM'" in str_repr
        assert "at (1.0, 2.0, 1.5)" in str_repr
        assert "material: STEEL" in str_repr
        assert "depth: 0.001 (fraction)" in str_repr
        assert "thickness: 0.002m" in str_repr

    def test_str_heat_detector(self):
        """Test __str__ method for heat detector."""
        device = Device.create_heat_detector(
            id="HD_01",
            comp_id="BEDROOM",
            location=[2.0, 2.0, 2.4],
            setpoint=74.0,
            rti=50.0,
        )

        str_repr = str(device)
        assert "Detector 'HD_01' (Heat Detector)" in str_repr
        assert "in 'BEDROOM'" in str_repr
        assert "at (2.0, 2.0, 2.4)" in str_repr
        assert "setpoint: 74.0°C" in str_repr
        assert "RTI: 50.0" in str_repr

    def test_str_smoke_detector(self):
        """Test __str__ method for smoke detector."""
        device = Device.create_smoke_detector(
            id="SD_01",
            comp_id="HALLWAY",
            location=[3.0, 1.0, 2.4],
            obscuration=20.0,
        )

        str_repr = str(device)
        assert "Detector 'SD_01' (Smoke Detector)" in str_repr
        assert "in 'HALLWAY'" in str_repr

    def test_str_sprinkler(self):
        """Test __str__ method for sprinkler."""
        device = Device.create_sprinkler(
            id="SPR_01",
            comp_id="KITCHEN",
            location=[2.5, 2.5, 2.4],
            setpoint=68.0,
            rti=165.0,
            spray_density=0.003,
        )

        str_repr = str(device)
        assert "Detector 'SPR_01' (Sprinkler)" in str_repr
        assert "in 'KITCHEN'" in str_repr
        assert "setpoint: 68.0" in str_repr
        assert "RTI: 165.0" in str_repr
        assert "spray: 0.003" in str_repr

    # Note: __eq__ and __hash__ methods not implemented in current version
    # These tests are removed to match actual implementation

    def test_setattr_common_properties(self) -> None:
        """Test attribute assignment on common properties."""
        device = Device.create_heat_detector("HD1", "ROOM1", [1, 2, 3], 70.0, 50.0)

        device.id = "NEW_HD"
        assert device.id == "NEW_HD"

        device.comp_id = "NEW_ROOM"
        assert device.comp_id == "NEW_ROOM"

        device.location = [4.0, 5.0, 6.0]
        assert device.location == (4.0, 5.0, 6.0)
        assert isinstance(device.location, tuple)


class TestDeviceSetattrValidation:
    """Test validation triggered on attribute mutation."""

    @pytest.mark.parametrize(
        "invalid_location",
        [
            pytest.param([1.0, 2.0], id="too-few"),
            pytest.param([1.0, 2.0, 3.0, 4.0], id="too-many"),
        ],
    )
    def test_setattr_invalid_location_length(self, invalid_location):
        """Setting a location with the wrong length raises ValueError."""
        device = Device(
            id="T1",
            comp_id="ROOM1",
            location=[1.0, 2.0, 3.0],
            type="PLATE",
            material_id="CONCRETE",
            surface_orientation="CEILING",
        )
        with pytest.raises(
            ValueError, match="location must be a sequence of 3 numbers"
        ):
            device.location = invalid_location

    def test_setattr_non_numeric_location(self):
        """Setting a location with non-numeric values raises TypeError."""
        device = Device(
            id="T1",
            comp_id="ROOM1",
            location=[1.0, 2.0, 3.0],
            type="PLATE",
            material_id="CONCRETE",
            surface_orientation="CEILING",
        )
        with pytest.raises(TypeError, match="location coordinates must be numbers"):
            device.location = [1.0, "a", 3.0]

    def test_setattr_target_empty_material_id(self):
        """Setting an empty material_id on a target type raises."""
        device = Device(
            id="T1",
            comp_id="ROOM1",
            location=[1.0, 2.0, 3.0],
            type="PLATE",
            material_id="CONCRETE",
            surface_orientation="CEILING",
        )
        with pytest.raises(ValueError, match="requires material_id"):
            device.material_id = ""

    def test_setattr_target_both_normal_and_orientation(self):
        """Setting both normal and surface_orientation raises on validation."""
        device = Device(
            id="T1",
            comp_id="ROOM1",
            location=[1.0, 2.0, 3.0],
            type="PLATE",
            material_id="CONCRETE",
            normal=[0.0, 0.0, 1.0],
        )
        # Adding surface_orientation when normal is already set triggers validation
        with pytest.raises(ValueError, match="requires either normal or"):
            device.surface_orientation = "CEILING"

    def test_setattr_heat_detector_removes_setpoint(self):
        """Setting setpoint=None on a heat detector raises."""
        device = Device.create_heat_detector(
            id="HD1",
            comp_id="ROOM1",
            location=[1.0, 2.0, 3.0],
            setpoint=57.0,
            rti=100.0,
        )
        with pytest.raises(ValueError, match="HEAT_DETECTOR requires setpoint and rti"):
            device.setpoint = None

    def test_setattr_sprinkler_removes_spray_density(self):
        """Setting spray_density=None on a sprinkler raises."""
        device = Device.create_sprinkler(
            id="SP1",
            comp_id="ROOM1",
            location=[1.0, 2.0, 3.0],
            setpoint=68.0,
            rti=50.0,
            spray_density=0.07,
        )
        with pytest.raises(
            ValueError, match="SPRINKLER requires setpoint, rti, and spray_density"
        ):
            device.spray_density = None

    def test_setattr_valid_location_change(self):
        """Valid location change is accepted."""
        device = Device.create_smoke_detector(
            id="SD1",
            comp_id="ROOM1",
            location=[1.0, 2.0, 3.0],
        )
        device.location = [4.0, 5.0, 6.0]
        assert device.location == (4.0, 5.0, 6.0)
        assert isinstance(device.location, tuple)
