"""Read local captures, CSS/HTML or reference footage. Never executes website code."""
import argparse, io, json, re, subprocess as sp
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageOps

def metadata(path):
    return json.loads(sp.check_output(['ffprobe','-v','error','-show_format','-show_streams','-of','json',str(path)]))

def sheet(path, images, cols=5):
    canvas=Image.new("RGB",(cols*240,((len(images)+cols-1)//cols)*316),"#191921")
    draw=ImageDraw.Draw(canvas)
    for i,(tag,img) in enumerate(images):
        x,y=i%cols*240,i//cols*316
        pic=ImageOps.contain(img.convert("RGB"),(228,280))
        canvas.paste(pic,(x+(240-pic.width)//2,y+5))
        draw.text((x+10,y+289),tag.encode("latin-1","replace").decode("latin-1")[:34],fill="white")
    canvas.save(path,quality=95)

def brand(files,out):
    info,imgs,css=[],[],[]
    for file in files:
        if file.suffix.lower() in (".html",".htm",".css",".svg"):
            css.append(file.read_text(errors="ignore"))
            continue
        im=ImageOps.exif_transpose(Image.open(file)).convert("RGBA")
        im.thumbnail((720,1000))
        data=np.asarray(im)
        opaque=data[data[:,:,3]>180,:3]
        if len(opaque)==0: continue
        p=Image.fromarray(opaque[None,::max(len(opaque)//50000,1)]).quantize(colors=6)
        pal=p.getpalette()
        colors=[("#"+bytes(pal[k*3:k*3+3]).hex().upper(),round(n/p.width,3)) for n,k in sorted(p.getcolors(),reverse=True)]
        info.append(dict(file=file.name,dominant=colors))
        back=Image.new('RGB',im.size,'#333339')
        back.paste(im,mask=im.getchannel("A"))
        imgs.append((file.name,back))
        swatch=Image.new('RGB',(222,264))
        pen=ImageDraw.Draw(swatch)
        for i,(hexcode,pc) in enumerate(colors):
            pen.rectangle((0,i*44,221,i*44+43),fill=hexcode)
            pen.text((14,i*44+13),f"{hexcode}   {pc:.0%}",fill="white",stroke_width=2,stroke_fill="black")
        imgs.append(("Palette",swatch))
    if imgs: sheet(out/'moodboard.jpg',imgs,4)
    source="\n".join(css)
    def unique(pattern):
        return list(dict.fromkeys(x.strip() for x in re.findall(pattern,source,re.I)))[:100]
    return dict(captures=info,css_colors=unique(r"#[a-f0-9]{3,8}\b|(?:oklch|oklab|hsla?|rgba?)\([^)]{1,60}\)"),
                fonts=unique(r"font-family\s*:\s*([^;}<]+)"),
                artwork=unique(r'(?:src|href)=["\x27]([^"\x27?]*\.(?:svg|png|woff2?|webp|jpg))'),
                copy=unique(r"<(?:h1|h2|title)\b[^>]*>([^<]+)<"))

def flow(a,b):
    # Median displacement in three zones. Fallback to FFT phase correlation.
    try:
        import cv2
        f=cv2.calcOpticalFlowFarneback(a,b,None,.5,3,15,3,5,1.1,0)
        h,w=a.shape
        y,x=np.mgrid[:h,:w]; r=np.stack([x-w/2,y-h/2],-1)
        zoom=np.median((f*r).sum(-1)/(1+(r*r).sum(-1)))
        return *np.median(f.reshape(-1,2),axis=0),zoom
    except ImportError:
        cross=np.fft.fft2(b.astype(float)-b.mean())*np.fft.fft2(a.astype(float)-a.mean()).conj()
        corr=np.fft.ifft2(cross/(np.abs(cross)+1e-8)).real
        y,x=np.unravel_index(corr.argmax(),corr.shape)
        h,w=a.shape
        return (x+w//2)%w-w//2,(y+h//2)%h-h//2,None

def reference(path,out,hz):
    meta=metadata(path)
    v=next(s for s in meta['streams'] if s['codec_type']=='video')
    duration=float(meta['format']['duration'])
    w,h=(108,192) if v["height"]>v["width"] else (192,108)
    vf=f"fps={hz},scale={w}:{h}:flags=area"
    if v.get("color_transfer") in ("smpte2084","arib-std-b67"):
        vf+=",zscale=t=linear:npl=100,format=gbrpf32le,zscale=p=bt709,tonemap=mobius,zscale=t=bt709:m=bt709:r=tv,format=yuv420p"
    cmd=['ffmpeg','-v','error','-i',str(path),'-an','-vf',vf,'-pix_fmt','rgb24','-f','rawvideo','-']
    prev=None; stills=[]; rows=[]
    with sp.Popen(cmd,stdout=sp.PIPE) as p:
        i=0
        while True:
            data=p.stdout.read(w*h*3)
            if not data:break
            frame=np.frombuffer(data,'u1').reshape(h,w,3)
            gray=np.mean(frame,axis=2).astype('u1')
            hist=np.histogram(gray,32,(0,256))[0]/gray.size
            t=round(i/hz,4)
            if prev is not None:
                delta=float(np.abs(gray.astype(float)-prev).mean()/255)
                change=float(np.abs(hist-last_hist).sum()/2)
                dx,dy,z=flow(prev,gray)
                rows.append(dict(t=t,delta=round(delta,4),hist=round(change,4),
                    dx=round(float(dx)/w,4),dy=round(float(dy)/h,4),
                    scale=None if z is None else round(float(z),4)))
            if i%max(1,round(duration*hz/25))==0:stills.append((f'{t:.2f} s',Image.fromarray(frame)))
            prev,last_hist=gray,hist
            i+=1
        if p.wait() or not rows:raise RuntimeError('Décodage de la référence impossible')
    sheet(out/'contact.jpg',stills)
    cuts=[]; scores=[r['delta']+.25*r['hist'] for r in rows]
    for i,s in enumerate(scores):
        if s>.18 and s==max(scores[max(0,i-hz//4):i+hz//4+1]) and (not cuts or rows[i]['t']-cuts[-1]>.22):
            cuts.append(rows[i]['t'])
    shots=[]
    for a,b in zip([0]+cuts,cuts+[duration]):
        seq=[r for r in rows if a<r['t']<b and r['delta']>.005]
        if not seq: shots.append(dict(start=a,end=b,motion='hold?'));continue
        vel=np.array([[r['dx'],r['dy']] for r in seq])*hz
        speed=np.linalg.norm(vel,axis=1)
        shots.append(dict(start=a,end=b,pan_xy=np.median(vel,0).round(3).tolist(),
            peak=seq[int(speed.argmax())]['t'],speed_p90=round(float(np.percentile(speed,90)),3),
            zoom_per_s=None if seq[0]['scale'] is None else round(float(np.median([r['scale'] for r in seq])*hz),4)))
    return dict(seconds=duration,hz=hz,dimensions=[v['width'],v['height']],fps=v['avg_frame_rate'],
                transfer=v.get('color_transfer'),possible_boundaries=cuts,shots=shots,samples=rows)

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('mode',choices=['brand','reference'])
    p.add_argument('out',type=Path);p.add_argument('files',type=Path,nargs='+')
    p.add_argument('--hz',type=int,choices=range(3,31),default=10)
    a=p.parse_args()
    a.out.mkdir(parents=True,exist_ok=False)
    result=brand(a.files,a.out) if a.mode=='brand' else reference(a.files[0],a.out,a.hz)
    (a.out/(a.mode+'.json')).write_text(json.dumps(result,ensure_ascii=False,indent=2))
    print(a.out)
