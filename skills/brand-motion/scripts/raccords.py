"""Inspect rendered joins, transient offsets and the optional loop. Never change the source."""
import argparse, json, subprocess as sp
from pathlib import Path
from fractions import Fraction
import numpy as np
from PIL import Image,ImageDraw
from analyse import metadata
from sound import find_beats
from score import refine, audio

def check(brief,video,out):
    cfg=json.loads(brief.read_text())
    plan=cfg['score']
    meta=metadata(video)
    v=next(x for x in meta['streams'] if x['codec_type']=='video')
    fps=float(Fraction(v['avg_frame_rate']))
    seconds=float(v['duration'])
    if abs(seconds-plan['duration'])>1/fps:raise ValueError("Vérifier la durée du montage")
    tone=''
    if v.get('color_transfer')=='smpte2084':
        tone=',zscale=t=linear:npl=100,format=gbrpf32le,zscale=p=bt709,tonemap=mobius,zscale=t=bt709:m=bt709:r=tv,format=yuv420p'
    w,h=144,256
    frames={}
    marks=[(e,[round(t*fps) for t in (e['start'],(e['start']+e['contact'])/2,e['contact']-1/fps,e['contact'],e['contact']+1/fps)]) for e in plan['events']]
    need={i for _,ids in marks for i in ids}
    cmd=['ffmpeg','-v','error','-i',str(video),'-an','-vf',f'scale={w}:{h}:flags=area'+tone,
         '-fps_mode','passthrough','-pix_fmt','rgb24','-f','rawvideo','-']
    def diff(a,b):return round(float(np.abs(a.astype('i2')-b).mean()),3)
    deltas=[]
    with sp.Popen(cmd,stdout=sp.PIPE) as p:
        i=0
        while True:
            data=p.stdout.read(w*h*3)
            if not data:break
            frame=np.frombuffer(data,'u1').reshape(h,w,3)
            if i in need or not i:frames[i]=frame
            if i:deltas.append(diff(frame,previous))
            previous=frame
            i+=1
        if p.wait() or not i:raise RuntimeError('Décodage impossible')
    frames[i-1]=previous
    seam=diff(frames[0],previous) if cfg.get('loop') else None
    attacks=[]
    if any(x['codec_type']=='audio' for x in meta['streams']) and cfg.get('music')!='sfx':
        n=max(.1,seconds-.04)
        y=audio(video,0,n,24000,1).ravel()
        env=np.sqrt(np.mean(y[:len(y)//24*24].reshape(-1,24)**2,axis=1))
        attacks=[refine(env,t) for t in find_beats(video,0,n)['onsets']]
    out.mkdir(parents=True,exist_ok=False)
    report={'fps':fps,'loop_mae':seam,'markers':[],'review':[]}
    if seam is not None and seam>max(3.,np.median(deltas)*2):report['review'].append('loop')
    page=Image.new('RGB',(5*w,len(marks)*(h+28)),'#10151a')
    draw=ImageDraw.Draw(page)
    for row,(e,ids) in enumerate(marks):
        idx=ids[3]
        offset=None
        if e['source']=='musique' and attacks:
            offset=round(1000*(min(attacks,key=lambda t:abs(t-idx/fps))-idx/fps),1)
        if e['source']=='musique' and cfg['music']!='silence' and (offset is None or abs(offset)>1000/fps+6):
            report['review'].append('son '+e['name'])
        window=deltas[max(0,ids[0]-1):idx+1]
        peak=max(window,default=0)
        if peak>max(18,5*np.median(window)):report['review'].append('image '+e['name'])
        report['markers'].append(dict(name=e['name'],frame=idx,peak_delta=peak,attack_ms=offset))
        y=row*(h+28)
        draw.text((8,y+6),f"{e['name']}   {idx}   {idx/fps:.3f}s   audio {offset} ms",fill='white')
        for col,j in enumerate(ids):
            page.paste(Image.fromarray(frames[min(i-1,max(j,0))]),(w*col,y+28))
    page.save(out/'joins.jpg',quality=94)
    (out/'joins.json').write_text(json.dumps(report,indent=2))
    print(report['loop_mae'],report['review'])

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for key in ['brief','video','out']:p.add_argument(key,type=Path)
    a=p.parse_args()
    check(a.brief,a.video,a.out)
