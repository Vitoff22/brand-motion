"""Generate a small, self-contained vertical film using the bundled engine."""
import argparse
import json
import math
from pathlib import Path
import subprocess
import sys

import cairo

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ROOT / "skills" / "brand-motion" / "scripts"
MINT, INK, PEACH, PAPER = "A8F5D0", "111322", "FF9A72", "FFF6E8"


def color(ctx, value, alpha=1):
    ctx.set_source_rgba(*(x / 255 for x in bytes.fromhex(value)), alpha)


def text(ctx, label, y, size, ink=PAPER):
    ctx.select_font_face("DejaVu Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    ctx.set_font_size(size)
    color(ctx, ink)
    ctx.move_to(360 - ctx.text_extents(label).width / 2, y)
    ctx.show_text(label)


def build(out, rhythm):
    out.mkdir(parents=True, exist_ok=False)
    logo = cairo.ImageSurface(cairo.FORMAT_ARGB32, 600, 600)
    c = cairo.Context(logo)
    color(c, PAPER)
    c.set_line_cap(cairo.LINE_CAP_ROUND)
    c.set_line_width(56)
    for i, size in enumerate([58, 135, 211, 135, 58]):
        c.move_to(92 + i * 104, 300 - size + 22 * (i - 2))
        c.rel_line_to(0, 2 * size)
        c.stroke()
    logo.write_to_png(str(out / "mark.png"))
    for j, title in enumerate(["Écume", "Halo", "Rivage"]):
        image = cairo.ImageSurface(cairo.FORMAT_ARGB32, 720, 1560)
        c = cairo.Context(image)
        color(c, INK)
        c.paint()
        text(c, "S I L L A G E", 149, 27, MINT)
        c.save()
        c.translate(360, 610)
        for i in range(72):
            c.rotate(.046 + .012 * j)
            c.save()
            c.scale(1, .32 + .15 * math.sin(i / 18 + j))
            c.arc(62, 0, 238, 0, 2 * math.pi)
            c.restore()
            color(c, MINT if i < 38 else PEACH, .87)
            c.set_line_width(2)
            c.stroke()
        c.restore()
        text(c, title, 1030, 85)
        text(c, "PAYSAGE SONORE", 1100, 24, PEACH)
        for i in range(64):
            color(c, MINT if i < 23 + j * 10 else PAPER, .86)
            h = 16 + 54 * abs(math.sin(i * 4.1 + j) * math.cos(i / 6))
            c.rectangle(73 + i * 9, 1220 - h / 2, 4, h)
            c.fill()
        color(c, MINT)
        c.arc(360, 1390, 69, 0, 2 * math.pi)
        c.fill()
        color(c, INK)
        c.move_to(345, 1361)
        c.line_to(389, 1390)
        c.line_to(345, 1419)
        c.fill()
        image.write_to_png(str(out / f"screen{j}.png"))
    backdrop = cairo.ImageSurface(cairo.FORMAT_ARGB32, 1200, 680)
    c = cairo.Context(backdrop)
    gradient = cairo.LinearGradient(0, 680, 1100, 0)
    gradient.add_color_stop_rgb(0, .15, .41, .38)
    gradient.add_color_stop_rgb(.52, .12, .09, .18)
    gradient.add_color_stop_rgb(1, .65, .25, .16)
    c.set_source(gradient)
    c.paint()
    backdrop.write_to_png(str(out / "light.png"))
    brief = dict(name="Sillage", signature="Sillage", link="sillage.example", symbol="mark.png",
                 colors=[["Menthe", MINT], ["Encre", INK], ["Pêche", PEACH], ["Ivoire", PAPER]],
                 promise=["Un instant", "pour soi."], benefit=["Choisis", "ton ambiance."],
                 detail=["Laisse défiler", "les sons."], poster=["Retrouve", "ton calme."],
                 words=["Écume", "Halo", "Rivage", "Reflets"], profile=["Sillage", "Paysages sonores"],
                 cta="Écouter", action="Ouvrir", screens=[f"screen{i}.png" for i in range(3)],
                 art=["light.png"], rhythm=rhythm, duration=12, loop=True, music="sfx", audio_mode="effects")
    (out / "brief.json").write_text(json.dumps(brief, ensure_ascii=False, indent=2), encoding="utf-8")
    subprocess.run([sys.executable, str(TOOLS / "score.py"), str(out / "brief.json"), str(out / "edit")], check=True)
    subprocess.run([sys.executable, str(TOOLS / "studio.py"), str(out / "edit/ready.json"),
                    str(out / "preview.mp4"), "--preset", "draft"], check=True)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("output", type=Path)
    cli.add_argument("--rhythm", choices=["tranquille", "normal", "dynamique"], default="normal")
    args = cli.parse_args()
    build(args.output, args.rhythm)
