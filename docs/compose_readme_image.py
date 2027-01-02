"""Compose the README animation: Python code above the two simulations of example 02.

Run this script again when example 02 or `APARTMENT_VIEW` changes:

    uv run python docs/compose_readme_image.py path/to/smokeview

A Smokeview window opens for a few seconds each time.
"""

import os
import runpy
import sys
import tempfile
from pathlib import Path

import matplotlib
from matplotlib import font_manager
from PIL import Image, ImageDraw, ImageFont
from render_smokeview_images import APARTMENT_VIEW, EXAMPLES, IMAGES, render

WIDTH, HEIGHT = 1640, 704
PANEL_WIDTH = 780
SCENE = (165, 365, 1160, 748)  # the three rooms and their names
COLOR_BAR = (1246, 116, 1275, 740)
BAR_BOX = (560, 636, 1340, 658)  # the color bar in the README image
CODE_FONT = ImageFont.truetype(font_manager.findfont("DejaVu Sans Mono"), 24)
LABEL_FONT = ImageFont.truetype(font_manager.findfont("DejaVu Sans"), 22)

TEXT, NAME, STRING, KEYWORD = "#E6EDF3", "#D2A8FF", "#A5D6FF", "#FF7B72"
NUMBER, DARK = "#79C0FF", "#1F2328"

STEP, LAST_TIME = 10, 420  # s
# The last time comes first: this is what readers see when animations are turned off
TIMES = [LAST_TIME, *range(0, LAST_TIME, STEP)]
DURATIONS = [2500] + [120] * (len(TIMES) - 1)  # ms

PANELS = [
    {
        "x": 30,
        "model": "model",
        "code": [
            [
                ("from ", KEYWORD),
                ("pycfast ", TEXT),
                ("import ", KEYWORD),
                ("Device", TEXT),
            ],
            [
                ("from ", KEYWORD),
                ("pycfast.parsers ", TEXT),
                ("import ", KEYWORD),
                ("parse_cfast_file", TEXT),
            ],
            [],
            [
                ("model ", TEXT),
                ("= ", KEYWORD),
                ("parse_cfast_file", NAME),
                ("(", TEXT),
                ('"apartment.in"', STRING),
                (")", TEXT),
            ],
            [("model.", TEXT), ("run", NAME), ("()", TEXT)],
        ],
    },
    {
        "x": 830,
        "model": "sprinkler_model",
        "code": [
            [
                ("sprinkler ", TEXT),
                ("= ", KEYWORD),
                ("Device.", TEXT),
                ("create_sprinkler", NAME),
                ("(", TEXT),
            ],
            [
                ("    id=", TEXT),
                ('"Sprinkler"', STRING),
                (", comp_id=", TEXT),
                ('"Kitchen"', STRING),
                (",", TEXT),
            ],
            [
                ("    location=(", TEXT),
                ("2.7", NUMBER),
                (", ", TEXT),
                ("1.2", NUMBER),
                (", ", TEXT),
                ("2.375", NUMBER),
                ("),", TEXT),
            ],
            [
                ("    setpoint=", TEXT),
                ("68", NUMBER),
                (", rti=", TEXT),
                ("55", NUMBER),
                (", spray_density=", TEXT),
                ("7e-5", NUMBER),
                (",", TEXT),
            ],
            [(")", TEXT)],
            [
                ("model.", TEXT),
                ("add", NAME),
                ("(sprinkler).", TEXT),
                ("run", NAME),
                ("()", TEXT),
            ],
        ],
    },
]


def draw_code(canvas, x, code):
    """Draw the code and the arrow below it."""
    draw = ImageDraw.Draw(canvas)
    draw.rounded_rectangle((x, 20, x + PANEL_WIDTH, 246), 14, fill="#161B22")
    for row, line in enumerate(code):
        text_x = x + 22
        for text, color in line:
            draw.text((text_x, 32 + 34 * row), text, font=CODE_FONT, fill=color)
            text_x += draw.textlength(text, font=CODE_FONT)

    center = x + PANEL_WIDTH // 2
    draw.line((center, 258, center, 288), fill="#EA580C", width=7)
    draw.polygon(
        [(center - 16, 284), (center + 16, 284), (center, 310)], fill="#EA580C"
    )


def draw_color_bar(canvas, scene):
    """Draw the color bar of a Smokeview image, which is the same for both panels."""
    left, top, right, bottom = BAR_BOX
    bar = scene.crop(COLOR_BAR).transpose(Image.Transpose.ROTATE_270)
    canvas.paste(bar.resize((right - left, bottom - top)), (left, top))

    draw = ImageDraw.Draw(canvas)
    draw.text(
        (left - 20, (top + bottom) // 2),
        "Gas temperature (°C)",
        font=LABEL_FONT,
        fill=DARK,
        anchor="rm",
    )
    low, high = 20, APARTMENT_VIEW["max_temperature"]
    for value in (low, 50, 100, high):
        x = left + (right - left) * (value - low) / (high - low)
        label = f"{value}+" if value == high else str(value)
        draw.text((x, bottom + 18), label, font=LABEL_FONT, fill=DARK, anchor="mm")


def save_gif(images, path):
    """Save the images as a GIF, with one palette of 256 colors for all of them."""
    samples = images[::10]
    sheet = Image.new("RGB", (WIDTH, HEIGHT * len(samples)))
    for row, image in enumerate(samples):
        sheet.paste(image, (0, HEIGHT * row))
    palette = sheet.quantize(256, method=Image.Quantize.MAXCOVERAGE, kmeans=3)

    # Dithering makes the file larger, so it is only used for the color bar
    bar = images[0].crop(BAR_BOX).quantize(palette=palette)
    frames = []
    for image in images:
        frame = image.quantize(palette=palette, dither=Image.Dither.NONE)
        frame.paste(bar, BAR_BOX)
        frames.append(frame)
    frames[0].save(
        path, save_all=True, append_images=frames[1:], duration=DURATIONS, loop=0
    )


def compose(smokeview):
    """Run example 02, render its two models and save the animation."""
    os.chdir(EXAMPLES)
    example = runpy.run_path("plot_02_parsing_cfast_input_files.py")

    images = [Image.new("RGB", (WIDTH, HEIGHT), "white") for _ in TIMES]
    for panel in PANELS:
        with tempfile.TemporaryDirectory() as frames_dir:
            render(
                smokeview,
                example[panel["model"]],
                panel["model"],
                time_shown=LAST_TIME,
                video_step=STEP,
                frames_dir=frames_dir,
                **APARTMENT_VIEW,
            )
            for image, time in zip(images, TIMES, strict=True):
                path = Path(frames_dir) / f"frame_{time // STEP:04d}.png"
                scene = Image.open(path).convert("RGB")
                rooms = scene.crop(SCENE)
                height = round(rooms.height * PANEL_WIDTH / rooms.width)
                rooms = rooms.resize((PANEL_WIDTH, height), Image.Resampling.LANCZOS)
                image.paste(rooms, (panel["x"], 314))
                draw_code(image, panel["x"], panel["code"])
                draw_color_bar(image, scene)

    for image, time in zip(images, TIMES, strict=True):
        label = f"Time: {time // 60} min {time % 60:02d} s"
        draw = ImageDraw.Draw(image)
        draw.text((1420, 647), label, font=LABEL_FONT, fill=DARK, anchor="lm")

    save_gif(images, IMAGES / "pycfast-smokeview.gif")


if __name__ == "__main__":
    matplotlib.use("Agg")
    compose(str(Path(sys.argv[1]).resolve()))
