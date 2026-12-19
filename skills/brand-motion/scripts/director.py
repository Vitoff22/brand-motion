"""Brand Motion 4.2. Run --help or read references/director.md."""
import argparse
import hashlib
import itertools
import json
from pathlib import Path
import re
import shutil
import subprocess as sp
import tempfile
import sys
import os
from concept import concepts,inspect,timeline,STYLES
from pulse import scan,stems
from critique import report
from delivery import PROFILES,RATIOS,spec,encode,assemble,review,edit_list
from stage import PATHS

HERE=Path(__file__).resolve().parent
MEMORY=Path(os.environ.get("BRAND_MOTION_HOME",Path.home()/".brand-motion"))/"preferences.json"

def read(p):
    return json.loads(p.read_text(encoding="utf-8"))

def dump(p,value):
    p.write_text(json.dumps(value,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")

def key(*vals):
    return hashlib.sha256(json.dumps(vals,sort_keys=True,default=str).encode()).hexdigest()[:24]

def checksum(p):
    h=hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda:f.read(1024**2),b""):
            h.update(chunk)
    return h.hexdigest()

def files(p):
    return {f.name:checksum(f) for f in p.iterdir() if f.is_file() and f.name!="manifest.json"}

class Cache:
    def __init__(self,root,fresh):
        self.root=root/".motion"
        self.root.mkdir(exist_ok=True)
        self.salt=os.urandom(8).hex() if fresh else ""
        self.log=[]
    def use(self,group,deps,fn):
        ident=key(deps,self.salt)
        folder=self.root/(group+"-"+ident)
        manifest=folder/"manifest.json"
        if manifest.is_file() and files(folder)==read(manifest):
            self.log.append((group,"hit"))
            return folder
        self.log.append((group,"new"))
        with tempfile.TemporaryDirectory(dir=self.root) as temp:
            path=Path(temp)
            fn(path)
            dump(path/"manifest.json",files(path))
            if folder.exists():
                raise ValueError(f"Cache altéré. Déplacer {folder} ou utiliser --fresh")
            path.rename(folder)
        return folder

def validate(c):
    if not c.get("music") or c.get("rhythm") not in ("tranquille","normal","dynamique"):
        raise ValueError("Préciser le rythme et le morceau, sfx ou silence")
    if c["audio_mode"] not in ("intact","effects","auto","remix"):
        raise ValueError("Mode sonore invalide")
    if c.get("audio_loop") and (c["audio_mode"]!="remix" or not c.get("loop")):
        raise ValueError("Le raccord musical exige loop et remix autorisés")
    if c["duration"]<1 or c["duration"]>600:
        raise ValueError("Durée attendue entre 1 et 600 secondes")
    if c["start"]!="auto" and c["start"]<0:
        raise ValueError("Début invalide")
    if type(c.get("samples",2)) is not int or c.get("samples",2) not in range(1,9):
        raise ValueError("Choisir 1 à 8 échantillons")
    if c.get("mode") not in ("eco","studio","signature"):
        raise ValueError("Choisir eco, studio ou signature")
    if c.get("style") not in (*STYLES,"auto") or (c.get("secondary") and c["secondary"] not in STYLES):
        raise ValueError("Style inconnu")
    if c.get("variant",0) not in range(3) or c.get("concept",0) not in range(3):
        raise ValueError("Indice entre 0 et 2")
    if c.get("scenes") and c["scenes"][0]["id"]=="loop":
        raise ValueError("La boucle doit suivre une scène")
    if c.get("scenes") and len(set(r["id"] for r in c["scenes"]))!=len(c["scenes"]):
        raise ValueError("Chaque scène doit avoir un identifiant unique")
    if c.get("loop") and c.get("scenes") and c["scenes"][0].get("media","").find("{frame")>=0:
        raise ValueError("Commencer la boucle par une pose fixe")
    for lang in c["languages"]:
        if not re.fullmatch("[a-zA-Z0-9_-]+",lang) or len(c["copy"][lang]["hooks"])!=3:
            raise ValueError("Prévoir trois accroches pour chaque langue")
    for r in c["ratios"]:
        if r not in RATIOS:
            raise ValueError("Ratio inconnu")
    if not c["languages"] or not c["ratios"]:
        raise ValueError("Préciser langue et cadrage")
    if "palette" in c and (len(c["palette"])!=3 or not all(re.fullmatch("#?[0-9A-Fa-f]{6}",s) for s in c["palette"])):
        raise ValueError("Trois couleurs RVB attendues")

def build(c,root,idea,lang,score):
    plan=timeline(c,score,idea,lang)
    for i,r in enumerate(plan):
        if r["id"]=="loop":
            if i!=len(plan)-1 or not c.get("loop"):
                raise ValueError("Boucle à placer en fin de film")
            r.update({k:v for k,v in plan[0].items() if k not in ("id","start","contact","end","fx","source","move")})
            continue
        r.setdefault("shape",PATHS[i%len(PATHS)])
        if isinstance(r["text"],dict):
            r["text"]=r["text"][lang]
        if isinstance(r.get("caption"),dict):
            r["caption"]=r["caption"][lang]
        if r["id"]=="hook" and c.get("scenes") and "text" in c["scenes"][i]:
            raise ValueError("Utiliser copy[langue].hooks pour l'accroche")
        if r["id"]=="brand":
            r.setdefault("caption",c["copy"][lang].get("cta",""))
            if c.get("logo"):
                r.setdefault("media",c["logo"])
        if r["id"]=="action" and c.get("screen"):
            r.setdefault("media",c["screen"])
        if r["move"] not in ("liquid","zoom","slide","mask","morph"):
            raise ValueError("Transition inconnue")
    return plan

def visuals(root,row):
    result={k:v for k,v in row.items() if k not in ("fx","source")}
    if row.get("media"):
        name=row["media"]
        if "{frame" in name:
            result["hash"]=[checksum(root/name.format(frame=i+1)) for i in range(row["frames"])]
        else:
            result["hash"]=checksum(root/name)
    return result

def render(c,root,plan,score,cache,folder,profile,ratio,simulate,mute):
    soundfile=c["music"] not in ("silence","sfx")
    cfgkeys=["brand","duration","audio_mode","music","effects","fx_db","audio_loop"]
    audio_inputs=[{k:c.get(k) for k in cfgkeys},score["start"],c.get("song_id"),
                  [[r[k] for k in ("contact","start","fx")] for r in plan],checksum(HERE/"pulse.py"),checksum(HERE/"sound.py")]
    audio=cache.use("audio",audio_inputs,lambda d:stems(c,root/c["music"],plan,score,d))
    w,h,fps=spec(profile,ratio)
    counts=[]
    clips=[]
    visual_cfg={k:c.get(k) for k in ("style","secondary","brand","font","duration","palette","samples","rhythm")}
    if c.get("font"):
        visual_cfg["font_hash"]=checksum(root/c["font"])
    code=[checksum(HERE/(p+".py")) for p in ("stage","motion","concept","delivery")]
    if profile=="hdr":
        code.append(checksum(HERE/"linear.cpp"))
    for i,b in enumerate(plan):
        a=plan[max(0,i-1)]
        first,last=[round(b[k]*fps) for k in ("start","end")]
        ext=".mov" if profile=="prores" else ".mp4"
        clip="segment"+ext
        deps=[profile,ratio,visual_cfg,visuals(root,a),visuals(root,b),code,score]
        piece=cache.use("scene",deps,lambda d:encode(d/clip,c,root,a,b,score,profile,ratio,first,last))
        clips.append(piece/clip)
        counts.append(last-first)
    mix=None
    if c["music"]!="silence":
        mix=folder/"mix.wav"
        shutil.copyfile(audio/("sfx.wav" if mute else "mix.wav"),mix)
    out=folder/("film"+ext)
    assemble(out,clips,mix,profile,fps,counts)
    if soundfile and not mute and profile=="social" and c["audio_mode"]!="intact":
        assemble(folder/"effects.mp4",clips,audio/"sfx.wav",profile,fps,counts)
    edit_list(out,plan,counts,(w,h,fps),mix)
    warnings=review(out,plan,counts,(w,h,fps),c,score,profile,simulate)
    report(folder/"review.json")
    print(out.relative_to(root),len(warnings),"alerte(s)",warnings[:2],flush=True)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action",choices=["init","plan","preview","export","remember","inspect"])
    parser.add_argument("path",type=Path)
    parser.add_argument("--site",type=Path)
    parser.add_argument("--logo",type=Path)
    parser.add_argument("--only",nargs="+",choices=["social","hdr","prores","shorts","sans-musique"])
    parser.add_argument("--ab",action="store_true")
    parser.add_argument("--fresh",action="store_true")
    parser.add_argument("--simulate",action="store_true")
    args=parser.parse_args()
    file=args.path.resolve()
    if args.action=="init":
        file.mkdir(parents=True,exist_ok=False)
        (file/"media").mkdir()
        for source in [*HERE.glob("*.py"),*HERE.glob("*.cpp")]:
            (file/"scripts").mkdir(exist_ok=True)
            shutil.copy(source,file/"scripts")
        template=HERE.parent/"assets"/"campaign.json"
        if not template.exists():
            template=HERE.parent/"template.json"
        for name in ("campaign.json","template.json"):
            shutil.copyfile(template,file/name)
        (file/".gitignore").write_text(".motion/\nrenders/\nmedia/\n__pycache__/\n")
        print(file/"campaign.json")
        return
    if args.action=="inspect":
        info=inspect(args.site,args.logo)
        with file.open("x",encoding="utf8") as f:
            json.dump(info,f,ensure_ascii=False,indent=2)
        print(file)
        return
    root=file.parent
    c=read(file)
    validate(c)
    if c.get("identity_file"):
        c["identity"]=read(root/c["identity_file"])
    memory=read(MEMORY) if MEMORY.is_file() and c.get("memory",True) else {}
    c["hooks"]=c["copy"][c["languages"][0]]["hooks"]
    ideas=concepts(c,memory)
    idx=c.get("concept",ideas["selected"])
    idea=ideas["ideas"][idx]
    c["style"]=idea["style"]
    c["active"]=idx
    c.setdefault("samples",dict(eco=2,studio=3,signature=4)[c["mode"]])
    if c.get("identity",{}).get("colors") and c.get("use_accent") and not c.get("palette"):
        c["palette"]=[*STYLES[c["style"]][:2],c["identity"]["colors"][0]]
    if args.action=="remember":
        MEMORY.parent.mkdir(parents=True,exist_ok=True)
        memory["history"]=(memory.get("history",[])+[idea["fingerprint"]])[-20:]
        memory["style"]=c["style"]
        dump(MEMORY,memory)
        print("Préférences enregistrées")
        return
    cache=Cache(root,args.fresh)
    duration=c["duration"]
    if c["music"] in ("silence","sfx"):
        score=dict(start=0,candidates=[],bpm=None,sections=[],hits=[],energy=[],bass=[])
    else:
        song=root/c["music"]
        c["song_id"]=checksum(song)
        analysis=cache.use("analysis",[c["song_id"],duration,c["start"],c["rhythm"],checksum(HERE/"pulse.py")],
                           lambda d:dump(d/"score.json",scan(song,duration,c["start"],c["rhythm"])))
        score=read(analysis/"score.json")
    if c.get("bpm"):
        score["bpm"]=c["bpm"]
    print(c["style"],"BPM",score["bpm"],"extrait",score["start"],"options",[p["start"] for p in score["candidates"]])
    work=root/"renders"
    work.mkdir(exist_ok=True)
    job=Path(tempfile.mkdtemp(prefix=args.action+"-",dir=work))
    print(job,flush=True)
    dump(job/"ideas.json",dict(ideas,active=idx))
    dump(job/"song.json",score)
    variants=range(3) if args.ab or (args.action=="preview" and c["mode"]=="signature") else [c.get("variant",idx)]
    profiles=["draft"] if args.action=="preview" else args.only or ["social","shorts","hdr","prores"]
    for lang,var in itertools.product(c["languages"],variants):
        c["variant"]=var
        plan=build(c,root,idea,lang,score)
        base=job/f"{lang}-{var+1}"
        base.mkdir()
        dump(base/"timeline.json",plan)
        copy=c["copy"][lang]
        message=copy.get("description") or " · ".join([c["brand"],plan[0]["text"].replace("\n"," "),copy.get("cta","")])
        (base/"caption.txt").write_text(message+"\n",encoding="utf8")
        if args.action=="plan":
            continue
        for profile,ratio in itertools.product(dict.fromkeys(profiles),dict.fromkeys(c["ratios"])):
            folder=base/(profile+"-"+ratio.replace(":","x"))
            folder.mkdir()
            mute=profile=="sans-musique"
            render(c,root,plan,score,cache,folder,"social" if mute else profile,ratio,args.simulate,mute)
    dump(job/"cache.json",cache.log)
    print("Cache",sum(v=="hit" for g,v in cache.log),"/",len(cache.log))

if __name__=="__main__":
    main()
