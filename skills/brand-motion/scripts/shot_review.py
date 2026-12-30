"""Aperçus Cycles dans un processus Blender dédié, sans sauvegarder la scène."""
import argparse
import subprocess
import sys
from pathlib import Path
import bpy

p = argparse.ArgumentParser(description=__doc__)
p.add_argument("out", type=Path)
p.add_argument("--mode", choices=["clay", "look"], default="clay")
p.add_argument("--clip", action="store_true", help="Calculer toute la plage et encoder un MP4 muet")
p.add_argument("--start", type=int)
p.add_argument("--end", type=int)
p.add_argument("--percent", type=int, default=25, choices=range(1, 101), metavar="1..100")
p.add_argument("--samples", type=int, default=4)
a = p.parse_args(sys.argv[sys.argv.index("--") + 1:])
s = bpy.context.scene
r = s.render
lo = s.frame_start if a.start is None else a.start
hi = s.frame_end if a.end is None else a.end
if not bpy.app.background or not s.camera or not s.frame_start <= lo <= hi <= s.frame_end:
    p.error("Utiliser Blender en arrière-plan avec une caméra et une plage valide.")
if a.samples < 1:
    p.error("Échantillonnage invalide")
out = a.out.resolve()
out.mkdir(parents=True, exist_ok=False)
r.engine = "CYCLES"
s.cycles.samples = a.samples
s.cycles.use_denoising = False
r.resolution_percentage = a.percent
r.image_settings.file_format = "PNG"
r.image_settings.color_mode = "RGBA"
r.use_compositing = r.use_sequencer = False
r.use_multiview = False
if a.mode == "clay":
    mat = bpy.data.materials.new("Argile")
    mat.diffuse_color = (.45, .45, .45, 1)
    mat.use_nodes = True
    shader = mat.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = mat.diffuse_color
    shader.inputs["Roughness"].default_value = .85
    for layer in s.view_layers:
        layer.material_override = mat
    r.use_motion_blur = False
    r.use_freestyle = False
fps = r.fps / r.fps_base
frames = range(lo, hi + 1) if a.clip else sorted({lo, (lo + hi)//2, hi})
log = out / "REVIEW.md"
log.write_text(f"# {Path(bpy.data.filepath).name} · {a.mode} · {lo}–{hi} · {fps:g} i/s\n\n"
               "Statut initial — à examiner. Temps relatif au début de la plage.\n\n"
               "| Image / temps | Observation | Cause probable | Correction | Version vérifiée |\n"
               "|---|---|---|---|---|\n", encoding="utf-8")
for i, frame in enumerate(frames):
    s.frame_set(frame)
    r.filepath = str(out / f"view-{i:06d}.png")
    bpy.ops.render.render(write_still=True)
    if not Path(r.filepath).is_file():
        raise RuntimeError(r.filepath)
    if frame in (lo, (lo + hi)//2, hi):
        with log.open("a", encoding="utf-8") as f:
            f.write(f"| {frame} / {(frame-lo)/fps:.3f} s (view-{i:06d}) | | | | |\n")
if a.clip:
    subprocess.run(["ffmpeg", "-v", "error", "-n", "-framerate", f"{fps:.12g}",
                    "-i", str(out / "view-%06d.png"), "-vf", "pad=ceil(iw/2)*2:ceil(ih/2)*2",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", str(out / "preview.mp4")], check=True)
print(log)
