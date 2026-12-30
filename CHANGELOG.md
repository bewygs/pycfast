# Changelog
All notable changes to PyCFAST are documented in this file.

## [0.3.0] - 2026-12-30

This release fixes many cases where PyCFAST or CFAST gave wrong results without any error. Some inputs accepted by 0.2.2 now raise an error: read "Breaking changes" before upgrading.

### Breaking changes
- `Device`: `depth_units` now defaults to `"FRACTION"`, like CFAST, instead of `"M"`. A `temperature_depth` in meters now needs `depth_units="M"` (#321)
- `SimulationEnvironment`: `lower_oxygen_limit` is a mass fraction between 0 and 0.23, not a percentage: use `0.15` instead of `15` (#293)
- `Fire`: the columns of a `data_table` DataFrame are read by name, not by position. Unknown names raise an error (#305)
- `Fire`, `WallVent`, `CeilingFloorVent`, `MechanicalVent`: `set_point` of a fire, or `time` and `fraction` of a vent, are now used when no criterion is given (`TIME`, like CFAST). They were ignored before (#321)
- `CFASTModel.summary()` and `view_cfast_input_file()` print their output and return `None`. Use `str(model)` to get the summary as text (#236)
- `CFASTModel`: `file_name` always ends with `.in` (`case.txt` becomes `case.txt.in`) (#226, #329)
- `load_sp_ast_diesel_1p1` and its dataset are removed, use `load_warehouse_alarms` for the new examples (#346)
- `sanitize_cfast_title_and_material` is removed from `pycfast.parsers` (#294)
- Drop Python 3.10 (#266) and CFAST 7.7.0 to 7.7.3 (#224)

These values now raise an error:
- `Fire`: more than 200 points in `data_table` (#322), or `device_id` without `ignition_criterion` (#340)
- `MechanicalVent`: negative `flow`, invalid `orientations`, equal `cutoffs`, missing `set_point`, negative or unsorted `time` (#327), `time` or `fraction` that is not a list or a 1-D NumPy array (#331)
- Vents: `set_point`, `device_id`, `pre_fraction` or `post_fraction` without a criterion, and lowercase `face` (#340)
- `Device`: `depth_units` other than `"FRACTION"` or `"M"` (#329), `setpoint` on a smoke detector (use `obscuration`) (#340)
- All components: missing values (`NaN`) (#340), and a list or an array given for a single value (#333). With `Device(**row)`, use `row.dropna()`
- Names: the same `id` for two components of different types, a compartment named `"Outside"` or `"OUTSIDE"`, a target `material_id` longer than 16 characters (#341), an `id` longer than 50 characters, or 37 for a compartment with leaks (#329)
- `CFASTModel.run()`: file names CFAST 7 cannot run (more than 64 characters, more than 7 dashes, or both `-f` and `-c`) (#341)
- `parse_cfast_file`: a fire without `&CHEM` or `&TABL`, a `&TABL` without `&CHEM` or `HRR`, or with an unknown label (#337)

### Deprecations
- `SurfaceConnection` is deprecated and will be removed in 0.5.0, because CFAST 8 ignores `&CONN` (#267, #338)
- Components will become read-only in 0.4.0. Use the `update_*` methods of `CFASTModel` instead of changing attributes such as `model.fires[0].location` (#332)

### New features
- Install CFAST with `pip install "pycfast[cfast]"` (#280)
- `SimulationEnvironment`: add `max_iteration`, `specific_extinction` (#247), `interior_o2_mass_fraction` and `exterior_o2_mass_fraction` (#304)
- `WallVent`: add `flow_coefficient` (#309)
- `Compartment`: add `flow_coefficient` (#304) and a ceiling value in `leak_area_ratio` (#308), both for CFAST 8 only
- Accept NumPy values, and floats for the times of `SimulationEnvironment` (#314, #333)
- `parse_cfast_file`: warn about keys PyCFAST does not support (#312)
- Add the `load_warehouse_alarms` dataset (#346)
- Add Python 3.15 support (#313)

### Fixes
- `CFASTModel.run()`:
  - Give the reason when CFAST stops, and warn when results can be truncated (#307)
  - Delete the output files of an earlier run, so that they are never read as new results (#264)
  - Run the same model in several threads, with a different `file_name` for each (#345)
  - Warn when CFAST 7 reads part of the file name as an option, as in `room-v2.in` (#297)
  - Read the first row of the `diagnostics` file correctly (#301)
- `run()` and `save()` check the model again, and a refused value no longer stays in a component. Linked attributes must be changed together, with `update_*` or a new component (#344)
- `parse_cfast_file`:
  - Read `&TABL` columns by their labels (#238)
  - Read valid files that were rejected, and stop misreading others (#334, #337, with ideas from @maozhuoshushu in [#336](https://github.com/bewygs/pycfast/pull/336))
  - Keep keys and quotes that were lost when saving a file again (#294, #304)
  - Name the block when a key is missing or invalid (#342)
- `Device`: read and write the smoke detector `SETPOINT` (#241)
- `Fire`: show the peak HRR in the right unit (#292), and accept two equal `TIME` values with a warning (#337)
- `Fire`, `Device`: no more false warning for negative positions, which CFAST measures from the opposite wall or the ceiling (#315)
- `Material`, `SimulationEnvironment`: allow 64 characters for a material `id` and 128 for a title, and more than 86400 s of simulation (#237)

### Other changes
- Rework the examples (#346)
- NumPy is now a declared dependency. The `examples` extra no longer installs Jupyter, seaborn, Bokeh and PyTorch
- Test on macOS (#207)
- Documentation and dependency updates

## [0.2.2] - 2026-07-19

### New features
- Add `Visualization` component for Smokeview outputs (2-D/3-D slices, isosurfaces) (#129, #194)
- `Compartment`: add `grid` parameter to control Smokeview slice-file resolution (#197)
- Add CFAST 7.7.7 support (#163)

### API changes
- `Device.location`, `Device.normal`, `Device.convection_coefficients` and other sequence parameters across `Compartment`, `Fire`, `CeilingFloorVent`, `MechanicalVent`, `WallVent` now expect `tuple` instead of `list` (#198)

### Fixes
- `CFASTModel`: raise `ValueError` for models with zero compartments (#165, #166)
- `Fire`: preserve multiple fire instances sharing a `FIRE_ID` (#136, #190)
- Raise `TypeError` instead of `ValueError` for wrong parameter types across `Compartment`, `Device`, `SurfaceConnection`, and `CFASTModel.save()` (#199)

### Other changes
- Update Docker workflows for the `hatch-vcs` migration; version is now derived automatically from git tags (#200)
- Documentation and dependency updates

## [0.2.1] - 2026-05-18

### New features
- `Compartment`: support multiple materials for wall, floor and ceiling (#132)
- Add CFAST 7.7.6 support (#128)
- Add validation suite (#135)

### Fixes
- `Device`: allow zero value for `spray_density` (#131)
- `CFASTModel.save()`: restore `_written_content` when using alternate `file_name` (#120)

### Other changes
- Add JOSS paper and bibliography (#141, #142)

## [0.2.0] - 2026-04-27

First Beta release.

### New features
- `Fire`: support dict format for `data_table` with named columns (#94)
- `CFASTModel.add()`: now accepts any component type, replacing specific `add_*()` methods (#112)

### API changes
- `Material`: `thickness`, `conductivity`, `density`, `specific_heat` are now required
- `Device`: `setpoint` and `rti` required for `HEAT_DETECTOR`/`SPRINKLER`; `spray_density` required for `SPRINKLER`
- `Fire`: `set_point` required when `ignition_criterion` is set
- `CFASTModel`: removed dict-like access (`model['compartments']`); use `model.compartments` directly

### Fixes
- `CFASTModel.run()`: CFAST executable resolution raises `FileNotFoundError` with a clear message for each failed path (explicit, `$CFAST` env var, PATH) (#111)
- Enhanced validation across all components with stricter rules and clearer error messages (#109)
- All components now validate on attribute assignment after initialization (#109)

### Internal refactoring
- Removed `__repr_html__` and `build_card` HTML methods from `CFASTModel` (#96)
- Doctests added for all public components; `make test` and `make test-doctest` now include them (#109)
- Documentation and dependency updates

## [0.1.4] - 2026-04-17
- Implement base component class for all CFAST components (#85)
- Add input validation for all components (#59)
- Rename component classes from plural to singular (#83)
- Replace logger with warnings for error handling (#88)
- Use Path for handling file paths and remove deprecated parameters (#87)
- Refactor CFASTModel methods to avoid repetition (#86)
- Add Windows CI for latest CFAST commit (#76)
- Update Python version to 3.14
- Fix missing `_validate()` in `__setitem__` for some components (#65)
- Documentation and dependency updates

## [0.1.3] - 2026-02-28
- Remove CFAST binary distribution due to complexity (#34)
- Add testing for multiple CFAST versions on Windows and Linux from version 7.7.0 to 7.7.5 (#33)
- Refactor Dockerfile
- Add CODE_OF_CONDUCT.md
- Improve documentation and installation instructions (#35, #36)

## [0.1.2] - 2026-02-25
- Add wheels with CFAST precompiled binaries for Linux (#21)
- Add bug report and feature request issue templates
- Add CITATION.cff file with Zenodo DOI
- Update documentation and example improvements
- Improve CI/CD workflows (Windows testing, workflow dispatch)

## [0.1.1] - 2026-02-19
- Release made for Zenodo archived (10.5281/zenodo.18703351)

## [0.1.0] - 2026-02-19
- Initial release, compatible with CFAST 7.7.5