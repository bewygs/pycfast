"""Render the Smokeview images and the video shown in the examples.

The files are committed, so the documentation build does not need Smokeview. Run this
script again when the model of an example changes:

    uv run python docs/render_smokeview_images.py path/to/smokeview

A Smokeview window opens for a few seconds each time. The video also needs ffmpeg.
"""

import os
import re
import runpy
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import matplotlib

from pycfast import Visualization
from pycfast.parsers import parse_cfast_file

DOCS = Path(__file__).resolve().parent
EXAMPLES = DOCS.parent / "examples"
IMAGES = DOCS / "source" / "_static" / "images"
TIMEOUT = 90  # s
APARTMENT_VIEW = {
    "temperature_slice": ("Y", 1.8),
    "max_temperature": 150,
    "labels": {
        "Kitchen": (1.3, 0.6, -0.3),
        "Hallway": (5, 1.2, -0.3),
        "Bedroom": (9.6, 0, -0.3),
    },
    "elevation": 15.0,
    "eye_y": -1.35,
    "center_z": 0.2,
    "detector_size": 6.0,
    "simple_vents": True,
}
PNG_END = b"IEND\xaeB`\x82"

# Zone data are only used for the flows through the vents: planes and fires are hidden
SETTINGS = """\
WINDOWWIDTH
 1280
WINDOWHEIGHT
 800
SHOWTITLE
 0 0 0
SHOWFRAMELABEL
 0
SHOWLABELS
 1
SHOWTICKS
 1
FONTSIZE
 1
LINEWIDTH
 3.0
VENTLINEWIDTH
 7.0
SENSORRELSIZE
 {detector_size}
V_SLICE
 1 20.0 1 {max_temperature} TEMP : 0.0 1.0 1
V_ZONE
 1 20.0 1 {max_temperature}
SHOWZONEPLANE
 0 0
SHOWZONEFIRE
 0
LABELSTARTUPVIEW
 example
VIEWPOINT5
 0 0 1
 0.5 {eye_y} {center_z} 1.0 2
 0.0 0.0 0.0 0
 0.5 0.4 {center_z}
 {azimuth} {elevation}
 1.0 0.0 0.0 0.0
 0.0 1.0 0.0 0.0
 0.0 0.0 1.0 0.0
 0.0 0.0 0.0 1.0
 0 0 0 0 0 0 0
 0.0 0.0 0.0 1.0 1.0 1.0
 example
"""


def vent_frames(model):
    """Return the settings that draw a grey frame around each wall vent.

    Smokeview always draws the vents of CFAST in magenta.
    """
    rooms = {room.id: room for room in model.compartments}
    settings = ""
    for vent in model.wall_vents:
        room = rooms[vent.comps_ids[0]]
        x, y, z = room.origin_x, room.origin_y, room.origin_z + vent.bottom
        if vent.face in ("LEFT", "RIGHT"):
            direction = 2
            x += room.width if vent.face == "RIGHT" else 0
            y += vent.offset
            far_corner = (x, y + vent.width, z)
        else:
            direction = 1
            x += vent.offset
            y += room.depth if vent.face == "REAR" else 0
            far_corner = (x + vent.width, y, z)

        for corner, length, side in [
            ((x, y, z), vent.width, direction),
            ((x, y, z + vent.height), vent.width, direction),
            ((x, y, z), vent.height, 3),
            (far_corner, vent.height, 3),
        ]:
            position = " ".join(str(value) for value in corner)
            settings += f"TICKS\n {position} {position} 1\n"
            settings += f" {length} {side} 0.35 0.35 0.35 3.0\n"
    return settings


def render(
    smokeview,
    model,
    name,
    time_shown,
    temperature_slice,
    max_temperature,
    labels=None,
    line=None,
    azimuth=20.0,
    elevation=12.0,
    eye_y=-1.6,
    center_z=0.3,
    detector_size=0.0,
    simple_vents=False,
    video_step=None,
    frames_dir=None,
):
    """Run the model and save a Smokeview image of the gas temperature.

    ``temperature_slice`` is a plane and a position in m, and ``time_shown`` is in s.
    ``labels`` gives the position of each text, and ``line`` the x, z and length
    of a black line that starts at the front wall. With ``simple_vents``, the vents are thin
    grey frames, without their flows.
    With ``video_step``, in s, the whole simulation is also saved as a video, or only as
    images in ``frames_dir`` when it is given.
    """
    plane, position = temperature_slice
    # Smokeview can only show the times written by CFAST
    model = model.update_simulation_params(smokeview=video_step or 1).add(
        Visualization.slice_2d(plane=plane, position=position)
    )

    settings = SETTINGS.format(
        detector_size=detector_size,
        max_temperature=max_temperature,
        eye_y=eye_y,
        center_z=center_z,
        azimuth=azimuth,
        elevation=elevation,
    )
    for text, (x, y, z) in (labels or {}).items():
        # Position, start and end times, color, then two display options
        settings += f"LABEL\n {x} {y} {z} 0.0 99999.0 0 0 0 1 1\n {text}\n"
    if line:
        x, z, length = line
        # One tick from the front wall, then its length, direction (y), color and width
        settings += f"TICKS\n {x} 0.0 {z} {x} {length} {z} 1\n {length} 2 0 0 0 9.0\n"

    if simple_vents:
        settings += "SHOWVENTS\n 0\n" + vent_frames(model)

    with tempfile.TemporaryDirectory() as tmp:
        run_dir = Path(tmp)
        model.run(file_name=str(run_dir / "case.in"))
        smv = (run_dir / "case.smv").read_text()
        slices = re.findall(r"^ (\S+\.sf)\n Temperature", smv, re.MULTILINE)
        files = slices if simple_vents else ["case_zone.csv", *slices]
        load = "".join(f"LOADFILE\n {file}\n" for file in files)
        view = "SETVIEWPOINT\n example\n"
        script = f"RENDERDIR\n .\n{view}{load}SETTIMEVAL\n {time_shown}\n{view}"
        script += "RENDERONCE\n image\n"
        last_image = run_dir / "image.png"
        if video_step:
            n_frames = int(model.simulation_environment.time_simulation / video_step)
            script += "RENDERALL\n 1\n frame\n"
            last_image = run_dir / f"frame_{n_frames - 1:04d}.png"
        (run_dir / "case.ini").write_text(settings)
        (run_dir / "case.ssf").write_text(script)

        # Smokeview stays open at the end of the script, so we stop it ourselves
        process = subprocess.Popen(
            [smokeview, "-bindir", str(Path(smokeview).parent), "-runscript", "case"],
            cwd=run_dir,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        deadline = time.monotonic() + TIMEOUT
        try:
            while not (
                last_image.exists() and last_image.read_bytes().endswith(PNG_END)
            ):
                if time.monotonic() > deadline or process.poll() is not None:
                    found = sorted(path.name for path in run_dir.glob("*.png"))
                    raise RuntimeError(f"Smokeview did not render {name}: {found[-3:]}")
                time.sleep(0.2)
        finally:
            process.kill()
            process.wait()

        if frames_dir:
            for frame in run_dir.glob("frame_*.png"):
                shutil.copy(frame, frames_dir)
            return

        (IMAGES / f"{name}.png").write_bytes((run_dir / "image.png").read_bytes())
        print(f"{name}.png written")
        if video_step:
            subprocess.run(
                ["ffmpeg", "-y", "-loglevel", "error", "-framerate", "12"]
                + ["-i", str(run_dir / "frame_%04d.png"), "-c:v", "libx264"]
                + ["-pix_fmt", "yuv420p", "-crf", "26", "-movflags", "+faststart"]
                + [str(IMAGES / f"{name}.mp4")],
                check=True,
            )
            print(f"{name}.mp4 written")


def render_all(smokeview):
    """Render the images of all the examples."""
    render(
        smokeview,
        runpy.run_path("plot_01_basic_usage.py")["model"],
        "smokeview-basic-usage",
        time_shown=600,
        temperature_slice=("Y", 2),
        max_temperature=300,
        labels={"Ground floor": (3.2, 0, 0.3), "Upper floor": (3.2, 0, 4.75)},
        eye_y=-2.4,
        center_z=0.5,
        video_step=10,
    )
    apartment = runpy.run_path("plot_02_parsing_cfast_input_files.py")
    for model, name in [
        (apartment["model"], "smokeview-apartment"),
        (apartment["sprinkler_model"], "smokeview-apartment-sprinkler"),
    ]:
        render(smokeview, model, name, time_shown=420, **APARTMENT_VIEW)
    render(
        smokeview,
        parse_cfast_file("data/cabinet_room.in"),
        "smokeview-cabinet-room",
        time_shown=1200,
        temperature_slice=("X", 0.5),
        max_temperature=400,
        labels={
            "Fire": (0.7, 1.35, 1.75),
            "Cable": (2, 1.7, 2.42),
            "Supply": (0.7, 1.75, 0.15),
            "Exhaust": (5, 1.75, 2.2),
        },
        line=(2, 2.6, 4),
        azimuth=-70.0,
        elevation=10.0,
    )
    render(
        smokeview,
        parse_cfast_file("data/window_room.in"),
        "smokeview-window-room",
        time_shown=600,
        temperature_slice=("X", 2),
        max_temperature=1200,
        labels={"Window": (1.35, 0, 1.0), "Beam": (1, 0, 2.55)},
        line=(1, 2.8, 6),
        azimuth=45.0,
        elevation=15.0,
        eye_y=-1.75,
    )
    render(
        smokeview,
        parse_cfast_file("data/warehouse.in"),
        "smokeview-warehouse",
        time_shown=157,
        temperature_slice=("Z", 5.9),
        max_temperature=100,
        labels={
            "Detector 1": (7.5, 5, 6.3),
            "Detector 2": (22.5, 5, 6.3),
            "Detector 3": (7.5, 15, 6.3),
            "Detector 4": (22.5, 15, 6.3),
        },
        elevation=35.0,
        eye_y=-1.5,
        center_z=0.1,
        detector_size=4.0,
    )


if __name__ == "__main__":
    matplotlib.use("Agg")
    os.chdir(EXAMPLES)
    render_all(str(Path(sys.argv[1]).resolve()))
