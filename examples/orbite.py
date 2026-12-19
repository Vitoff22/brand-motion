"""Rebuild the public portfolio from an original, offline fictional campaign."""
import argparse
import json
from pathlib import Path
import subprocess as sp
import sys

repo=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument("project",type=Path)
args=parser.parse_args()
root=args.project.resolve()
root.parent.mkdir(parents=True,exist_ok=True)
sp.run([sys.executable,str(repo/"skills/brand-motion/scripts/director.py"),"init",str(root)],check=True)
paths=[]
for style in ("swiss","tech","brutal"):
    cfg=json.loads((root/"campaign.json").read_text(encoding="utf-8"))
    cfg.update(style=style,duration=8,concept=0,variant=0,secondary="type",
               scenes=[dict(id="hook"),dict(id="proof",move="liquid",fx="water"),
                       dict(id="action",move="morph",fx="tap"),dict(id="brand",move="mask")])
    file=root/(style+".json")
    file.write_text(json.dumps(cfg,ensure_ascii=False,indent=2),encoding="utf-8")
    before=set(root.glob("renders/preview-*"))
    sp.run([sys.executable,"scripts/director.py","preview",file.name],cwd=root,check=True)
    job,=set(root.glob("renders/preview-*"))-before
    paths+=["-i",str(job/"fr-1/draft-9x16/film.mp4")]
vf=";".join(f"[{i}:v]fps=12,scale=198:352[v{i}]" for i in range(3))
vf+=";[v0][v1][v2]hstack=inputs=3"
sp.run(["ffmpeg","-v","error","-n",*paths,"-filter_complex",vf,"-an","-c:v","libwebp_anim",
        "-quality","72","-loop","0",str(root/"orbite.webp")],check=True)
print(root/"orbite.webp")
