"""A single persistent mark, device, background and camera, driven by score.py."""
from math import sin, cos, pi, exp
import scene as s

def smooth(x):
    x=max(0.,min(1.,x))
    return x*x*x*(10+x*(6*x-15))

def draw(t):
    cfg=s.cfg
    plan=cfg['score']
    events={e['name']:e for e in plan['events']}
    def phase(name):
        e=events.get(name)
        return smooth((t-e['start'])/(e['contact']-e['start'])) if e else 0
    back=phase("loop")
    end=phase("signature")
    opened=phase("phone")
    promise=phase("promise")
    icon=phase("icon")
    first=phase("swipe1");second=phase("swipe2")
    gallery=phase('gallery')
    focus=phase('focus')
    close=phase('close')
    sign=end*(1-back)
    entry=max(icon,promise,opened)
    bridge=max(promise,opened)-opened
    screen=opened-end
    strength=max([v*exp(-((t-at)/.087)**2) for at,v in plan['hits'] if abs(at-t)<.34]+[0])
    beat=strength*plan["pulse"]*min(smooth(t/.25),smooth((plan['duration']-t)/.25))
    drift=sin(2*pi*t/plan['duration'])
    angle=plan['angle']
    surface=s.surface(s.WIDTH,s.HEIGHT)
    s.context(surface)
    c=s.ct
    c.scale(s.WIDTH/900,s.WIDTH/900)
    # Continuous parallax across the fixed artboard.
    s.bg(s.rad(420+105*drift,660-240*screen,1150,s.I,s.N,s.D))
    s.glow(200+500*screen,740+190*drift,800,s.S,.115+beat)
    s.glow(840-650*screen,1210,590,s.P,.10*screen)
    art=screen*(.3+.7*gallery)
    if art>0:
        s.paste('forest',-1180+110*drift,-40,3000,1700,.72*art)
        s.bg(s.lin(0,0,0,1500,(s.N,.8*art),(s.N,0),(s.D,.52*art)))
    # Subtle orbit, shrinks into the app icon then returns behind the signature.
    cx=450+22*drift
    cy=770-275*bridge-160*sign
    ring=1-opened+end
    for j in range(3):
        s.disk(cx,cy,310+100*j+drift*28+beat*420,s.M,.118*ring/(1+j*.5),1.6)
    if bridge>0:
        for i,line in enumerate(cfg["promise"]):
            s.txt(line,438,930+i*131+82*(1-bridge),119,s.C if i==0 else s.P,a=smooth((bridge-.42)/.58),mw=706)
    # Device outline is the same rounded square at each end of the move.
    # A single cropped window contains all captures, with no switch of scene.
    tilt=angle*(.38*(icon-max(promise,opened)) if 'icon' in events else 0)
    tilt+=angle*(-.76*screen+.8*(close-end)+.48*(first-end) if 'close' in events and 'swipe1' in events else -.48*screen)
    zoom=(1+.024*drift+beat)
    closeup=close-max(first,focus,gallery,end) if 'close' in events else 0
    closeup=max(0,closeup)
    focus_amt=max(0,focus-max(second,gallery,end))
    zoom*=1+.31*closeup+.18*focus_amt-.19*max(0,gallery-end)
    intro_size=550-188*entry
    icon_size=intro_size*(1-end)+(258+292*back)*end
    width=s.ler(icon_size,508,screen)
    height=s.ler(icon_size,1070,screen)
    radius=s.ler(icon_size*.25,76,screen)
    # Keep the branding fully visible when the device is alongside the headline.
    center_y=s.ler(cy,907+135*closeup-85*focus_amt+32*drift,screen)
    s.transform(cx,center_y,zoom,tilt)
    x=-width/2;y=-height/2
    body=max(0,entry-back)
    if body>0:
        for j in range(10,0,-1):
            s.rect(x-j*4,y+12-j*2,width+j*8,height+j*7,s.D,radius+j*3,.036*body)
        s.rect(x-4,y-4,width+8,height+8,s.blend(s.S,s.C,.48),radius+4,body)
        s.rect(x,y,width,height,s.B,radius,body)
    if screen>0:
        c.save()
        m=14*screen
        s.rect(x+m,y+m,width-2*m,height-2*m,None,max(1,radius-m))
        w=width-2*m;h=height-2*m
        slide=first+second
        c.push_group()
        for index,key in enumerate(['alarm','sounds','journal'][:len(cfg['screens'])]):
            left=x+m+w*(index-slide)
            if left>x+width or left+w<x:continue
            s.paste(key,left-.65,y+m,w+1.3,h)
        c.pop_group_to_source()
        c.paint_with_alpha(smooth((screen-.32)/.68))
        c.restore()
        c.save()
        s.rect(x,y,width,height,None,radius)
        shine=-640+1100*(opened-first*.45+second*.55-end)
        s.bg(s.lin(shine,-300,235,100,(s.F,0),(s.F,.1*screen),(s.F,0)))
        c.restore()
    # The symbol rides the same shell until the image is legible underneath.
    a=1-smooth((screen-.24)/.54)
    if a>0:s.waves(0,0,icon_size*(.92-.29*body),s.M,a)
    s.pop()
    if screen>0:
        labels=[cfg['benefit'],cfg['detail'],cfg['poster']]
        shift=first+second
        for i,pair in enumerate(labels):
            alpha=smooth((screen-.42)/.58)*max(0,1-abs(i-shift)**2)
            if alpha<=0:continue
            for j,label in enumerate(pair):
                s.txt(label,424+910*(i-shift),183+88*j+52*(1-screen),83,
                      s.C if j==0 else s.P,a=alpha,mw=702)
    sign=smooth((sign-.38)/.62)
    if sign>0:
        s.txt(cfg['signature'],434,942+58*(1-sign),136,s.C,a=sign,mw=699)
        s.rect(157,1023+44*(1-sign),550,106,s.S,53,sign)
        s.txt(cfg['cta'],432,1091+44*(1-sign),42,s.N,a=sign,mw=477)
        s.txt(cfg['link'],432,1215,38,s.C,'r',a=sign,mw=655)
    return surface
