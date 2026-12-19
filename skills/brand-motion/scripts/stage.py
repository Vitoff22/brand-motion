"""Responsive vector stage. Each segment interpolates the same persistent subject."""
import io
from functools import lru_cache
from math import sin, cos, exp, pi, sqrt
import cairo
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from concept import STYLES
from motion import matched,lens

PATHS = [
    "M0 -126 A126 126 0 1 1 0 126 A126 126 0 1 1 0 -126Z",
    "M-292 0 Q-226 -180 -125 -65 T50 -80 T292 0 Q230 160 110 64 T-55 74 T-292 0Z",
    "M0 -190 Q18 -30 245 0 Q20 23 0 190 Q-18 25 -245 0 Q-24 -20 0 -190Z",
    "M-210 56 C-103 -256 246 -205 209 -37 C152 164 -245 245 -210 56Z"
]
def rgb(s):
    return tuple(i/255 for i in bytes.fromhex(s.lstrip("#")))

def clamp(x):
    return max(0.,min(x,1.))

def smooth(x):
    x=clamp(x)
    return x*x*x*(10+x*(6*x-15))

def ease(x,body):
    # Damped oscillator plus a smooth final lock. Zero speed at both contacts.
    x=clamp(x)
    mass=max(.05,body.get("mass",1))
    damping=max(.05,body.get("damping",.78))
    w=sqrt(max(1,body.get("stiffness",96))/mass)
    spring=1-exp(-w*damping*x)*(cos(w*x)+damping*sin(w*x))
    p=smooth(x)+(spring-smooth(x))*body.get("elasticity",.23)*smooth(x*5)*(1-smooth((x-.64)/.36))
    return p-body.get("anticipation",.035)*sin(pi*clamp(x*3))**2

def state(a,b,t):
    u=clamp((t-b["start"])/(b["contact"]-b["start"]))
    p=ease(u,b.get("physics",{}))
    def mix(k,d):
        return (1-p)*np.asarray(a.get(k,d))+p*np.asarray(b.get(k,d))
    return u,p,mix("position",[0,0]),mix("scale",1),mix("rotation",0)

@lru_cache(60)
def lettering(text,font):
    f=ImageFont.truetype(font or "DejaVuSans-Bold.ttf",240)
    l,t,r,b=f.getbbox(text)
    img=Image.new("L",(max(4,r-l+8),max(4,b-t+8)))
    ImageDraw.Draw(img).text((4-l,4-t),text,font=f,fill=255)
    w,h=img.size
    stride=cairo.ImageSurface.format_stride_for_width(cairo.FORMAT_A8,w)
    data=np.zeros((h,stride),dtype="uint8")
    data[:,:w]=np.asarray(img)
    return cairo.ImageSurface.create_for_data(data,cairo.FORMAT_A8,w,h,stride)

def label(g,text,x,y,size,limit,color,alpha,font):
    if alpha<.002 or not text.strip():
        return
    mask=lettering(text,font)
    w,h=mask.get_width(),mask.get_height()
    scale=min(size/240,limit/w)
    g.save()
    g.translate(x,y)
    g.scale(scale,scale)
    g.set_source_rgba(*color,clamp(alpha))
    g.mask_surface(mask,-w/2,-h/2)
    g.restore()

@lru_cache(6)
def image(file):
    if file.lower().endswith(".png"):
        return cairo.ImageSurface.create_from_png(file)
    mem=io.BytesIO()
    Image.open(file).convert("RGBA").save(mem,"PNG")
    mem.seek(0)
    return cairo.ImageSurface.create_from_png(mem)

def screen(g,file,a,height,gesture,phase):
    if a<.002:
        return
    pic=image(file)
    w,h=pic.get_width(),pic.get_height()
    scale=min(610/w,height/h)
    g.save()
    g.scale(scale,scale)
    g.translate(-w/2,-h/2)
    g.rectangle(0,0,w,h)
    g.clip()
    g.set_source_surface(pic,0,0)
    g.paint_with_alpha(a)
    if gesture and 0<phase<1:
        x,y=gesture[:2]
        if len(gesture)==4:
            x+=(gesture[2]-x)*smooth(phase)
            y+=(gesture[3]-y)*smooth(phase)
        g.arc(x*w,y*h,w*(.03+.09*phase),0,2*pi)
        g.set_source_rgba(1,1,1,.62*sin(phase*pi)*a)
        g.set_line_width(w*.007)
        g.stroke()
    g.restore()

def frame(cfg,root,a,b,t,score,w,h):
    scale=min(w,h)/900
    W,H=w/scale,h/scale
    landscape=W>H
    style=STYLES[cfg["style"]]
    effects={style[4]}
    if cfg.get("secondary"):
        effects.add(STYLES[cfg["secondary"]][4])
    bg,ink,accent=map(rgb,cfg.get("palette",style[:3]))
    u,p,pos,zoom,rot=state(a,b,t)
    q=1 if a is b else smooth(u)
    beat=0
    hat=0
    snare=0
    for at,k,v in score["hits"]:
        if abs(at-t)>.27:
            continue
        v*=exp(-((t-at)/.071)**2)
        if k=="kick":
            beat=max(v,beat)
        elif k=="hat":
            hat=max(v,hat)
        else:
            snare=max(v,snare)
    duration=cfg["duration"]
    theta=2*pi*t/duration
    guard=smooth(min(t,duration-t)/.18)
    bass=score["bass"]
    bass=bass[min(int(t*20),len(bass)-1)] if bass else 0
    env=score["energy"]
    intensity=(.1+.9*env[min(int(t*10),len(env)-1)]) if env else 1
    amp=style[3]*dict(tranquille=.55,normal=.78,dynamique=1)[cfg["rhythm"]]
    beat,hat,snare,bass=[v*guard*amp for v in (beat,hat,snare,bass)]
    s=cairo.ImageSurface(cairo.FORMAT_ARGB32,w,h)
    g=cairo.Context(s)
    g.scale(scale,scale)
    g.translate(W/2,H/2)
    if not cfg.get("_hdr"):
        g.set_source_rgb(*bg)
        g.paint()
        cx=-W*.27*cos(theta)
        glow=cairo.RadialGradient(cx,-H*.15,0,cx,-H*.15,W*.81)
        glow.add_color_stop_rgba(0,*accent,.115+.06*beat)
        glow.add_color_stop_rgba(1,*bg,0)
        g.set_source(glow)
        g.paint()
    if "grid" in effects:
        for i in range(-5,6):
            g.rectangle(i*W/10,-H/2,1,H)
        g.set_source_rgba(*ink,.085)
        g.fill()
    if "block" in effects:
        g.set_source_rgba(*accent,.11)
        g.rectangle(-W/2,-H*.34+24*sin(theta),W,100)
        g.fill()
    if "film" in effects:
        for side in (-1,1):
            g.rectangle(-W/2,side*H*.5-(H*.065 if side>0 else 0),W,H*.065)
        g.set_source_rgba(0,0,0,.7)
        g.fill()
    if effects.intersection({"field","dots","film","lens"}):
        for j in range(90):
            d=(j%11+2)/12
            x=(j*.618%1-.5)*W+40*sin(theta+j)*d*amp
            y=(j*.323%1-.5)*H+30*cos(theta+j)*d
            g.arc(x,y,(1+hat*2)*d*2.3,0,2*pi)
            g.set_source_rgba(*accent,.35*d)
            g.fill()
    gx,gy=(-W*.222,0) if landscape else (0,-H*.121)
    tx,ty=(W*.20,0) if landscape else (0,H*.164)
    limit=min(690,W*.412) if landscape else W*.736
    font=str(root/cfg["font"]) if cfg.get("font") else None
    label(g,cfg["brand"],0,-H*.341,30,W*.6,ink,.91,font)
    g.save()
    g.translate(gx+pos[0]+sin(theta)*amp*12*intensity,gy+pos[1]+cos(theta)*8*amp*intensity)
    g.rotate(rot*pi/180+sin(theta)*.041*amp)
    cross=0 if a is b else sin(pi*u)**2
    z=(1+.043*beat+(b.get("zoom_gain",2.5)*cross if b["move"]=="zoom" else 0))*zoom
    z*=min(1,H/1370) if not landscape else .91
    if b["move"]=="zoom" and cross:
        center=b.get("focus",[0,0])
        g.translate(-center[0]*(z-zoom),-center[1]*(z-zoom))
    g.scale(max(.025,z),max(.025,z))
    if b["move"]=="slide":
        g.translate(-110*cross,0)
    paths=lambda row: row["shape"] if isinstance(row["shape"],list) else [row["shape"]]
    left,right=paths(a),paths(b)
    def contour(j):
        if j<len(left) and j<len(right):
            x,y=matched(left[j],right[j],True)
        else:
            d=(left if j<len(left) else right)[j]
            x,y=matched(d,d,True)
            if j>=len(left):
                x=x.mean(0)
            else:
                y=y.mean(0)
        xy=x*(1-p)+y*p
        if b["move"]=="liquid":
            xy[:,1]+=cross*36*np.sin(xy[:,0]/60+u*5)
        return xy
    matte=(1-q)*bool(a.get("media"))+q*bool(b.get("media"))
    paths_xy=[contour(j) for j in range(max(len(left),len(right)))]
    for j in range(0 if "clean" in effects else 14,-1,-1):
        g.save()
        if j:
            size=1+j*(.075+.013*bass)
            g.scale(size,size)
            g.rotate(j*(.055+.009*sin(theta))*(1+.1*hat))
            g.translate(sin(theta+j*.16)*j*1.6,j*1.5)
            if "wave" in effects:
                g.scale(1.65,.57)
        for xy in paths_xy:
            g.move_to(*xy[0])
            for point in xy[1:]:
                g.line_to(*point)
            g.close_path()
        g.set_fill_rule(cairo.FILL_RULE_EVEN_ODD)
        if j:
            g.set_source_rgba(*accent,(.49-j*.031)*(1-matte*.8))
            g.set_line_width(1.8/size)
            g.stroke()
        else:
            grad=cairo.LinearGradient(-110,-130,130,140)
            grad.add_color_stop_rgba(0,*ink,1-matte)
            grad.add_color_stop_rgba(.38+.17*sin(theta),*accent,1-matte)
            if effects.intersection({"gold","metal"}):
                grad.add_color_stop_rgba(.62,*ink,1-matte)
            grad.add_color_stop_rgba(1,*[.55*v for v in accent],1-matte)
            g.set_source(grad)
            g.fill()
        g.restore()
    def media(row,opacity):
        if row.get("media") and opacity>.001:
            start=row["contact"]
            phase=clamp((t-start)/max(.001,row["end"]-start))
            file=row["media"]
            if "{frame" in file:
                idx=min(row["frames"],1+int(max(0,t-row["start"])*row["fps"]))
                file=file.format(frame=idx)
            g.save()
            if b["move"]=="mask" and row is b:
                g.arc(0,0,max(.01,640*q),0,2*pi)
                g.clip()
            if b["move"]=="slide":
                g.translate(360*((1-q) if row is b else -q),0)
            screen(g,str(root/file),opacity,530,row.get("gesture"),phase)
            g.restore()
    media(a,1-q)
    media(b,q)
    g.restore()
    for row,v,side in ((a,1-q,-1),(b,q,1)):
        if v<.001:
            continue
        lines=row["text"].splitlines()
        for idx,line in enumerate(lines):
            size=min(118 if "type" in effects else 98,limit*.29,H*.178/max(1,len(lines)))
            y=ty+(idx-(len(lines)-1)/2)*size+side*(1-v)*(72+idx*24)
            x=tx+side*(1-v)*(110 if b["move"]=="slide" else 0)
            g.save()
            if b["move"]=="mask":
                g.rectangle(tx-limit/2-2,ty-H*.2,(limit+4)*v,H*.4)
                g.clip()
            label(g,line,x,y,size*(1+.032*snare),limit,accent if idx%2 else ink,v,font)
            g.restore()
        if row.get("caption"):
            label(g,row["caption"],tx,ty+min(H*.10,130),32,limit,accent,v,font)
    if "lens" in effects and matte<.05:
        lens(s,int((W/2+gx+130*sin(theta))*scale),int((H/2+gy)*scale),max(2,int(124*scale*(1-matte/.05))),.17)
    s.flush()
    return np.frombuffer(s.get_data(),dtype=np.uint8).reshape(h,w,4).copy()
