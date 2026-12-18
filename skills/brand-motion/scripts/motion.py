"""Composable motion tracks in a 900 x 1600 artboard. Times in output seconds."""
from math import sin,cos,pi,exp,radians
from functools import lru_cache
import numpy as np
import cairo
import scene as s

def curve(t,bezier):
    if bezier=='linear':return t
    if bezier=='spring':
        def wave(x):return 1-exp(-6*x)*(cos(10*x)+.6*sin(10*x))
        return wave(t)/wave(1)
    x1,y1,x2,y2=bezier
    def cubic(u,a,b):return 3*(1-u)**2*u*a+3*(1-u)*u*u*b+u**3
    lo,hi=0.,1.
    for _ in range(18):
        mid=(lo+hi)/2
        if cubic(mid,x1,x2)<t:lo=mid
        else:hi=mid
    return cubic((lo+hi)/2,y1,y2)

@lru_cache(128)
def points(d,closed):
    from fontTools.svgLib.path import parse_path
    from fontTools.pens.basePen import BasePen
    c=cairo.Context(cairo.RecordingSurface(cairo.CONTENT_ALPHA,None))
    class Pen(BasePen):
        def _moveTo(self,p):c.move_to(*p)
        def _lineTo(self,p):c.line_to(*p)
        def _curveToOne(self,p,q,r):c.curve_to(*p,*q,*r)
        def _closePath(self):c.close_path()
    parse_path(d,Pen(None))
    pts=[]
    for op,xy in c.copy_path_flat():
        if op==cairo.PATH_CLOSE_PATH:pts.append(pts[0])
        elif op==cairo.PATH_MOVE_TO and pts:
            if xy!=pts[0]:raise ValueError("Un seul contour par tracé.")
        else:pts.append(xy)
    if closed:pts.append(pts[0])
    line=np.array(pts)
    arc=np.r_[0,np.cumsum(np.linalg.norm(np.diff(line,axis=0),axis=1))]
    if arc[-1]<.01:raise ValueError("Contour vide")
    return np.array([np.interp(np.linspace(0,arc[-1],256,endpoint=not closed),arc,col) for col in line.T]).T

@lru_cache(64)
def matched(d1,d2,closed):
    a=points(d1,closed);b=points(d2,closed)
    def score(p):return ((p-a)**2).sum()
    target=min((np.roll(row,k,axis=0) for row in (b,b[::-1]) for k in range(256 if closed else 1)),key=score)
    return a,target

def lens(surface,x,y,r,strength):
    # Radial refraction through a moving circular lens in device pixels.
    surface.flush()
    w,h=surface.get_width(),surface.get_height()
    pixels=np.frombuffer(surface.get_data(),dtype=np.uint8).reshape(h,w,4)
    if x-r>=w or y-r>=h or x+r<=0 or y+r<=0:return
    bx,by=max(0,int(x-r)),max(0,int(y-r))
    yy,xx=np.mgrid[by:min(h,int(y+r+1)),bx:min(w,int(x+r+1))]
    q=((xx-x)**2+(yy-y)**2)/max(r*r,.01)
    f=1-strength*np.maximum(0,1-q)**1.5
    ix=np.clip(x+(xx-x)*f,0,w-1.0001);iy=np.clip(y+(yy-y)*f,0,h-1.0001)
    u=ix.astype(int);v=iy.astype(int);dx=ix-u;dy=iy-v
    for ch in range(3):
        data=pixels[:,:,ch]
        col=(1-dy)*((1-dx)*data[v,u]+dx*data[v,u+1])+dy*((1-dx)*data[v+1,u]+dx*data[v+1,u+1])
        data[yy,xx]=np.clip(col+95*np.exp(-((q-.976)/.018)**2)*(.6-.35*(yy-y)/r),0,255)
    surface.mark_dirty()

@lru_cache(3)
def png(path):return cairo.ImageSurface.create_from_png(str(path))

def apply(surface,t):
    scale=surface.get_width()/900
    for tr in s.cfg.get("tracks",[]):
        if not tr['in']<=t<tr['out']:continue
        s.context(surface);c=s.ct;c.scale(scale,scale)
        dt=t-tr['in'];span=tr['out']-tr['in'];p=dt/span
        k=curve(max(0,min(1,(dt-tr.get('delay',0))/tr.get('span',span))),tr.get('ease',[.22,.68,.19,1]))
        def val(key,default):
            v=tr.get(key,default)
            return v[0]+(v[1]-v[0])*k if isinstance(v,list) else v
        x=val('x',450);y=val('y',800)
        z=max(.001,val('scale',1))
        color=tr.get('color',s.S).lstrip('#')
        alpha=min(1,max(0,val('opacity',1)))
        mode=tr['type']
        if mode=='lens':
            lens(surface,x*scale,y*scale,max(1,val('r',220)*scale),val('strength',.32)*alpha)
            continue
        if mode=='liquid':
            edge=2000*k-200
            s.poly([(0,-240)]+[(i,edge+78*sin(i/142+6*p)+38*sin(i/82-7*p)) for i in range(0,911,10)]+[(910,-240)],color,alpha)
            continue
        c.translate(x,y);c.rotate(radians(val('rotation',0)));c.scale(z,z)
        if mode=='morph':
            closed=tr.get('closed',False)
            a,b=matched(tr['from'],tr['to'],closed)
            pts=a*(1-k)+b*k
            s.poly(pts,color,alpha,val('stroke',16),closed)
        elif mode=='type':
            c.rectangle(-450,-tr.get("size",95)*1.3,900,tr.get("size",95)*1.65);c.clip()
            s.txt(tr['text'],0,val('offset',0),tr.get('size',95),color,tr.get('font','b'),mw=tr.get('width',740),a=alpha)
        elif mode=='sequence':
            idx=tr.get('first',1)+int(dt*tr.get('fps',60)+1e-6)
            path=s.root/tr['file'].format(frame=idx)
            img=png(path)
            width=val('width',900);height=width*img.get_height()/img.get_width()
            s.paste(img,-width/2,-height/2,width,height,alpha)
        elif mode=='solid':s.rect(-900,-1600,1800,3200,color,a=alpha)
        else:raise ValueError(mode)
    return surface

def shutter(fn,t,fps,total):
    # Accumulate actual sub-frame positions in approximately linear light.
    opt=s.cfg.get('shutter',{})
    count=int(opt.get("samples",1))
    if count<2 or not opt.get('in',0)<=t<opt.get('out',total):return fn(t)
    span=opt.get('angle',144)/(360*fps)
    lo=max([0]+[v for v in opt.get('cuts',[]) if v<=t])
    hi=min([total]+[v for v in opt.get('cuts',[]) if v>t])
    accum=None
    for j in range(count):
        surface=fn(np.clip(t+span*((j+.5)/count-.5),lo,hi-1e-7))
        surface.flush()
        raw=np.frombuffer(surface.get_data(),dtype=np.uint8)
        if accum is None:accum=np.zeros(raw.shape,dtype='f')
        accum+=np.square(raw,dtype='f')
    raw[:]=np.sqrt(accum/count).round().astype('u1')
    surface.mark_dirty()
    return surface
