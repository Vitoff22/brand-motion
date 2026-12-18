"""Build the common motion, image and sound timeline. All times are excerpt-relative."""
import argparse
import json
import os
from pathlib import Path
import numpy as np
from sound import find_beats, audio, mix

# Duration of a move, framing angle, music response, FX gain, minimum hold
PROFILES = {
    "tranquille": (1.08, 3, .009, -24, 1.18),
    "normal": (.54, 7, .019, -19, .94),
    "dynamique": (.29, 11, .034, -16, .73),
}

def refine(y, t):
    # STFT novelty can precede the attack. Look for its first sharp rise at 1 ms.
    lo = max(0, round(t*1000)-18)
    data = y[lo:lo+56]
    if len(data)<3:return t
    diff = np.diff(data)
    if diff.max() < max(.002, np.median(abs(diff))*3):return t
    return (lo+int(diff.argmax())+1)/1000

def analyse(cfg,root):
    music = cfg.get("music")
    if not music:raise ValueError("Attendre le choix du morceau")
    if music in ("silence","sfx"):return [],None
    file=root/music
    start,seconds=cfg.get("start",0),cfg["duration"]
    analysis=find_beats(file,start,seconds)
    y=audio(file,start,seconds,24000,1).ravel()
    env=np.sqrt(np.mean(y[:len(y)//24*24].reshape(-1,24)**2,axis=1))
    hits=[]
    for t in analysis["onsets"]:
        pos=refine(env,t)
        strength=max(env[int(pos*1000):int(pos*1000)+48],default=0)
        if strength<.001:continue
        low=any(abs(t-b)<.05 for b in analysis["low_attacks"])
        hits.append((pos,float(strength)*(1.3 if low else 1)))
    peak=max((e for t,e in hits),default=1)
    return [[t,round(e/peak,4)] for t,e in hits],analysis["bpm"]

def build(cfg,hits,bpm):
    mode=cfg.get("rhythm")
    if mode not in PROFILES:raise ValueError("Choisir tranquille, normal ou dynamique")
    span,angle,pulse,level,hold=PROFILES[mode]
    duration=cfg["duration"]
    if duration<4:raise ValueError("Pour moins de 4 s, composer un geste unique sur mesure")
    count=min(3,len(cfg["screens"]))
    if count<1:raise ValueError("Une capture est nécessaire")
    names=["phone","signature"]
    if cfg.get("loop"):names.append("loop")
    budget=max(len(names),int((duration-.45)/(span+hold)))
    for n in ("promise","swipe1","close","swipe2","gallery","icon","focus"):
        if len(names)>=budget:break
        if n.startswith("swipe") and int(n[-1])>=count:continue
        names.append(n)
    order=["icon","promise","phone","close","swipe1","focus","swipe2","gallery","signature","loop"]
    names=sorted(names,key=order.index)
    anchors=cfg.get("contacts",{})
    if "loop" in anchors or set(anchors)-set(names):raise ValueError(f"Contacts absents du montage {names}")
    end=duration-(.14 if cfg.get('loop') else min(1.55,duration*.18))
    first=min(end*.48,max(span+.15,duration/(len(names)+1)))
    marks=np.linspace(first,end,len(names))
    events=[]; last=0
    for i,(name,ideal) in enumerate(zip(names,marks)):
        radius=min(.34,.235*(end-first)/(len(names)-1))
        choices=[(abs(t-ideal)-.09*e,t) for t,e in hits if abs(t-ideal)<=radius]
        src="libre"
        if name in anchors:target=anchors[name];src="manuel"
        elif choices:target=min(choices)[1];src="musique"
        else:target=ideal
        if name=="loop":target=end;src="boucle"
        frame=round(target*60)
        contact=frame/60
        if contact>=duration or contact-last<.38:raise ValueError(f"Espacer les contacts autour de {name}")
        # Faster at the product reveal, softer on the last arrival.
        width=min(span*(1.18-.32*np.sin(np.pi*i/(len(names)-1))),.78*(contact-last))
        start=round((contact-width)*60)/60
        events.append(dict(name=name,start=start,contact=contact,frame60=frame,frame120=2*frame,
                           source=src,offset_ms=round((contact-target)*1000,3)))
        last=contact
    return dict(rhythm=mode,duration=duration,bpm=bpm,angle=angle,pulse=pulse,
                fx_db=level,hits=hits,events=events)

def effects(plan):
    events=[]
    for i,cue in enumerate(plan['events']):
        name=cue["name"];t=cue["contact"];w=t-cue["start"]
        if name=='loop':continue
        if name in ('signature','phone'):
            kind='ui' if plan["rhythm"]=='tranquille' else 'impact'
            at=t;length=.36
        elif name.startswith('swipe') or (name=='gallery' and plan["rhythm"]=="dynamique"):
            kind='whoosh';length=w*.92;at=t-w*.5-length*.5
        elif name=='icon' and plan['rhythm']=='dynamique':
            kind='ui';at=t;length=.14
        else:continue
        if plan['rhythm']=='tranquille' and kind=='whoosh':continue
        events.append(dict(kind=kind,at=at,length=min(length,plan["duration"]-at),
                           db=plan["fx_db"]-(4 if kind=='whoosh' else 0),
                           pan=[.45,-.45] if kind=='whoosh' else 0))
    return events

def prepare(file,out):
    cfg=json.loads(file.read_text())
    root=file.resolve().parent
    mode=cfg.get("audio_mode","auto")
    if mode not in ("auto","intact","remix","effects"):raise ValueError("audio_mode")
    if cfg.get('score'):raise ValueError("Utiliser le brief source avant mixage")
    if cfg.get('sync'):raise ValueError("En mode continu utiliser contacts, en mode classique utiliser sync")
    plan=build(cfg,*analyse(cfg,root))
    out.mkdir(parents=True,exist_ok=False)
    def write(name,obj):
        (out/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2))
    def rel(p):return Path(os.path.relpath(root/p,out.resolve())).as_posix()
    for key in ["art","screens"]:cfg[key]=[rel(p) for p in cfg[key]]
    if cfg['symbol']!='ondee-waves':cfg['symbol']=rel(cfg['symbol'])
    cfg['fonts']={k:rel(v) for k,v in cfg.get('fonts',{}).items()}
    for tr in cfg.get('tracks',[]):
        if tr['type']=='sequence':tr['file']=rel(tr['file'])
    cfg['score']=plan
    original=cfg["music"]
    if original not in ('silence','sfx'):cfg['music']=rel(original)
    if original=='sfx' and mode=='intact':raise ValueError("Choix audio incompatibles")
    if original!='silence' and mode!='intact':
        music=None if original=='sfx' else cfg['music']
        events=effects(plan)
        if mode=='auto' and music:
            # Leave space for existing strong transients.
            events=[e for e in events if not any(abs(t-e["at"])<.065 and v>.76 for t,v in plan['hits'])]
        if events or mode=='remix':
            job=dict(music=music,start=cfg.get('start',0),duration=cfg['duration'],
                     compress=mode=='remix',events=events,lufs=-14)
            write("mix.json",job)
            report=mix(out/'mix.json',out)
            if not music or (mode=='effects' and report['gain_db']>=0):
                # No loudness boost on isolated sound effects or an effects-only overlay.
                cfg['music']='premix.wav'
            else:
                gain=min(0,float(report['gain_db'])) if mode=='auto' else report['gain_db']
                cfg['music']='mix.wav' if gain else 'premix.wav'
            cfg['start']=0
            report["selected"]=cfg['music']
            write('audio.json',report)
            write('sans-musique.json',{**cfg,'music':'sfx.wav' if events else 'silence'})
    if not (out/'sans-musique.json').exists():
        write('sans-musique.json',{**cfg,'music':'silence','start':0})
    write('timeline.json',plan)
    write('ready.json',cfg)
    return plan

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("brief",type=Path);p.add_argument("out",type=Path)
    a=p.parse_args()
    for c in prepare(a.brief,a.out)['events']:
        print(c['name'],c['frame60'],c['frame120'],c['source'])
