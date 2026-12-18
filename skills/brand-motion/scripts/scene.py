"""Plan animé de référence. Initialiser avec load() une fois par processus."""
from pathlib import Path
import json
from math import *
from PIL import Image,ImageFont,ImageDraw,ImageFilter
import cairo as ca
import numpy as np
from functools import lru_cache as cache
W,H=1184,960
X,Y=W/2,H/2
def blend(x,y,f):
 return ''.join(f'{round((1-f)*a+f*b):02X}' for a,b in zip(bytes.fromhex(x),bytes.fromhex(y)))

def load(path,width):
 global cfg,root,N,D,I,C,S,P,M,B,F,WIDTH,HEIGHT,wave,media,fonts
 WIDTH,HEIGHT=width,width*16//9
 root=Path(path).resolve().parent
 cfg=json.loads(Path(path).read_text())
 wave=cfg['symbol']=='ondee-waves'
 if wave and cfg['name'].casefold()!='ondée':
  raise ValueError("Fournir le signe de cette application en PNG transparent")
 S,N,P,C=(v.lstrip('#').upper() for _,v in cfg['colors'])
 F='FFFFFF'
 D,I,B,M=blend(N,'000000',.48),blend(N,S,.07),blend(N,C,.09),blend(S,C,.33)
 if wave:D,I,B,M='000D15','072630','1B282A','B9D2C2'
 for k,n in [('words',4),('promise',2),('benefit',2),('detail',2),('poster',2),('profile',2)]:
  if len(cfg[k])!=n or not all(cfg[k]):raise ValueError(k)
 media={}
 for k,names in [('screens',['alarm','sounds','journal']),('art',['forest','ocean','rain','night-landscape'])]:
  files=cfg[k]
  if not files:raise ValueError(k)
  for i,key in enumerate(names):media[key]=root/files[i%len(files)]
 for p in set(media.values()):
  if not p.is_file():raise FileNotFoundError(p)
 if not wave:logo()
 for key in fonts:
  p=Path('/usr/share/fonts/truetype/'+fonts[key]+'.ttf')
  if key in cfg.get('fonts',{}):p=root/cfg['fonts'][key]
  elif not p.is_file():p='DejaVuSans'+('-Bold' if key in 'bsx' else '')+'.ttf'
  fonts[key]=str(p)

@cache(None)
def logo():
 im=Image.open(root/cfg['symbol']).convert('RGBA').getchannel('A')
 if not im.getbbox() or im.getextrema()[0]>0:raise ValueError("Le signe doit être détouré sur fond transparent")
 im=im.crop(im.getbbox())
 im.thumbnail((1800,1800))
 w,h=im.size
 a=Image.new('L',(4*ceil((w+16)/4),h+16))
 a.paste(im,(8,8))
 edge=Image.fromarray(np.asarray(a.filter(ImageFilter.MaxFilter(9)))-np.asarray(a.filter(ImageFilter.MinFilter(9))))
 def mask(x):return ca.ImageSurface.create_for_data(np.array(x).copy(),ca.FORMAT_A8,*x.size)
 return mask(a),mask(edge),max(w,h)

def symbol(x,y,w,color,alpha=1,edge=False):
 if hypot(*ct.user_to_device_distance(w,0)) < 1:return
 full,stroke,size=logo()
 transform(x,y,w/size)
 src(color,alpha)
 ct.mask_surface(stroke if edge else full,-full.get_width()/2,-full.get_height()/2)
 pop()

@cache(None)
def path_samples():
 # Lisser les ruptures entre deux contours avant le déplacement de la caméra.
 full,_,size=logo()
 arr=np.frombuffer(full.get_data(),dtype=np.uint8).reshape(full.get_height(),-1)
 pixels=arr>90
 cols=np.where(pixels.any(axis=0))[0]
 if not len(cols):raise ValueError("Signe trop transparent")
 samples=np.linspace(cols.min(),cols.max(),256)
 rows=np.interp(samples,cols,np.argmax(pixels[:,cols],axis=0))
 kernel=np.exp(-np.linspace(-3,3,33)**2/2)
 rows=np.convolve(np.pad(rows,16,mode='edge'),kernel/kernel.sum(),'valid')
 return (samples-full.get_width()/2)/size,(rows-full.get_height()/2)/size

def build_symbol(t):
 xs,ys=path_samples()
 q=sm(t,1.93,4.17)
 z=ease(t,3.8,4.53)
 w=ler(2080,613,z)
 x=ler(xs[0],xs[-1],.18+.64*q)
 y=np.interp(x,xs,ys)
 transform(X-x*w*(1-z),Y-y*w*(1-z))
 g=1-sm(t,5.25,6.6)
 for j in range(-2,3):
  b=w*j/4
  line(b,-1350,b,1350,S,1,g*.32);line(-1350,b,1350,b,S,1,g*.32)
  for k in range(-2,3):rect(b-3,k*w/4-3,6,6,P,a=g*.7)
 symbol(0,0,w,M,g,True)
 ct.save();rect(-w,-w,w*(.48+1.04*sm(t,4.45,6.72)),2*w,None)
 symbol(0,0,w,M);pop();pop()

def limit(a):return min(1,max(0,a))
def u(t,a,b):return limit((t-a)/(b-a))
def sm(t,a,b):
 k=u(t,a,b);return k*k*(3-2*k)
def ease(t,a,b):
 k=u(t,a,b);return k**3/(k**3+(1-k)**3)
def out(t,a,b):return 1-(1-u(t,a,b))**4
def ler(a,b,q):return a+(b-a)*q
@cache(None)
def rgb(s):return tuple(v/255 for v in bytes.fromhex(s))
def src(col,a=1):
 if isinstance(col,str):ct.set_source_rgba(*rgb(col),limit(a))
 else:ct.set_source(col)
def grad(g,arr):
 for i,cl in enumerate(arr):
  p=i/(len(arr)-1);alpha=1
  if type(cl)==tuple:
   if type(cl[0])==str:cl,alpha=cl
   else:p,cl,*al=cl;alpha=al[0] if al else 1
  g.add_color_stop_rgba(p,*rgb(cl),limit(alpha))
 return g
def lin(x,y,l,h,*cs):return grad(ca.LinearGradient(x,y,x+l,y+h),cs)
def rad(x,y,r,*cs):return grad(ca.RadialGradient(x,y,0,x,y,r),cs)
def glow(x,y,r,color,v):rect(x-r,y-r,2*r,2*r,rad(x,y,r,(color,v),(color,v*.36),(color,0)))
def transform(x=0,y=0,z=1,angle=0,zy=None):
 ct.save();ct.translate(x,y);ct.rotate(radians(angle));ct.scale(z,z if zy==None else zy)
def pop():ct.restore()
def finish(col,width=0,a=1):
 if col==None:ct.clip();return
 src(col,a)
 if width:ct.set_line_width(width);ct.stroke()
 else:ct.fill()
def rect(x,y,w,h,col,r=0,a=1,line=0):
 ct.new_path()
 if r:
  r=min(w/2,h/2,r)
  for i,(l,k) in enumerate([(x+w-r,y+r),(x+w-r,y+h-r),(x+r,y+h-r),(x+r,y+r)]):ct.arc(l,k,r,(i-1)*pi/2,i*pi/2)
  ct.close_path()
 else:ct.rectangle(x,y,w,h)
 finish(col,line,a)
def disk(x,y,r,col,a=1,line=0):
 ct.new_path();ct.arc(x,y,r,0,2*pi);finish(col,line,a)
def poly(ps,col,a=1,line=0,closed=True):
 ct.new_path();ct.move_to(*ps[0])
 for p in ps[1:]:ct.line_to(*p)
 if closed:ct.close_path()
 finish(col,line,a)
def line(x,y,l,k,col,w=1,a=1):poly([(x,y),(l,k)],col,a,w,False)
def bg(col):src(col);ct.paint()
@cache(None)
def nightplate():
 global ct
 old=ct;s=surface(2160,3840);context(s);bg(rad(1080,1710,2230,('0B252C' if wave else I),('04171F' if wave else N),('010C12' if wave else D)));ct=old;return s
def dark():
 if ct.get_target().get_width()==2160:
  ct.save();ct.identity_matrix();ct.set_source_surface(nightplate());ct.paint();ct.restore()
 else:bg(rad(550,445,1000,('0B252C' if wave else I),('04171F' if wave else N),('010C12' if wave else D)))
def surface(w=W,h=H):return ca.ImageSurface(ca.FORMAT_ARGB32,int(w),int(h))
def context(s):
 global ct
 ct=ca.Context(s);ct.set_line_cap(ca.LINE_CAP_ROUND);ct.set_line_join(ca.LINE_JOIN_ROUND)
def fromim(im):
 ar=np.array(im.convert('RGBX'),dtype=np.uint8)[:,:,[2,1,0,3]].copy()
 return ca.ImageSurface.create_for_data(ar,ca.FORMAT_RGB24,*im.size)
@cache(None)
def asset(name):
 return fromim(Image.open(media[name]))
def paste(s,x,y,w=None,h=None,alpha=1):
 if isinstance(s,str):
  s=asset(s)
  if w and h:
   factor=max(w/s.get_width(),h/s.get_height())
   dw,dh=s.get_width()*factor,s.get_height()*factor
   ct.save();rect(x,y,w,h,None)
   paste(s,x+(w-dw)/2,y+(h-dh)/2,dw,dh,alpha);pop();return
 sw,sh=s.get_width(),s.get_height()
 if w==None:w=sw
 if h==None:h=w*sh/sw
 transform(x,y,w/sw,0,h/sh);ct.rectangle(0,0,sw,sh);ct.clip();ct.set_source_surface(s);ct.get_source().set_extend(ca.EXTEND_PAD);ct.paint_with_alpha(limit(alpha));pop()
fonts={'r':'artifacts/inter/Inter_400Regular','b':'artifacts/inter/Inter_700Bold','l':'open-sans/OpenSans-Light','x':'open-sans/OpenSans-ExtraBold','m':'artifacts/dm-mono/DMMono_400Regular','s':'open-sans/OpenSans-Semibold'}
@cache(None)
def txtmask(s,font,size,sp):
 fs=round(size*3.1)
 fo=ImageFont.truetype(fonts[font],fs)
 lengths=[fo.getlength(c)+fs*sp for c in s]
 w=sum(lengths)-fs*sp
 im=Image.new('L',(4*ceil((w+fs*.6)/4),fs*2))
 dr=ImageDraw.Draw(im);x=fs*.3
 for c,d in zip(s,lengths):
  dr.text((x,fs*1.25),c,255,font=fo,anchor='ls');x+=d
 a=np.array(im).copy()
 return ca.ImageSurface.create_for_data(a,ca.FORMAT_A8,*im.size),w/fs,fs
def txt(s,x,y,size,color=None,f='b',align='c',sp=None,a=1,mw=None):
 if color is None:color=C
 if a<=0:return 0
 if sp==None:sp={'b':-.059,'r':-.038,'m':.02,'l':-.055,'x':-.055,'s':-.04}[f]
 mask,w,fs=txtmask(s,f,min(200,round(size)),sp)
 if mw:size=min(mw/w,size)
 transform(x-w*size*{'c':.5,'l':0,'r':1}[align],y,size/fs);src(color,a);ct.mask_surface(mask,-fs*.3,-fs*1.25);pop();return size*w
def wavepath(i):
 y=31.55*i
 ct.new_path();ct.move_to(53.8,101.4+y)
 ct.curve_to(59,90.5+y,64.7,85.6+y,71.1,85.6+y)
 ct.curve_to(83.3,85.6+y,101.6,116.3+y,114.3,116.3+y)
 ct.curve_to(130.4,116.3+y,140.5,71.55+y,159.9,71.55+y)
 ct.curve_to(170.5,71.55+y,177.7,81.9+y,187.55,83.45+y)
def waves(x,y,w,color=None,a=1):
 if color is None:color=M
 if not wave:return symbol(x,y,w,color,a)
 transform(x,y,w/145.4);ct.translate(-120.65,-125.5)
 for i in range(3):wavepath(i);finish(color,11.65,a)
 pop()
def word(x,y,z=1,inverse=False):
 transform(x,y,z)
 ink=I if inverse else C;acc=I if inverse else S
 if not wave or cfg['signature']!='ondée.':
  waves(-157,-4,82,acc)
  txt(cfg['signature'],-96,25,90,ink,'b','l',mw=292);pop();return
 waves(-152,-4,88,acc);w=txt('ondée',-89,31,100,ink,'b','l',-.076)
 txt('.',-89+w-3,31,100,acc,'b','l');pop()
def icon(x,y,d):
 transform(x,y,d/224)
 rect(-112,-112,224,224,lin(-80,-112,67,220,('243537' if wave else I),B,('182628' if wave else N)),57)
 rect(-111,-111,222,222,lin(0,-112,0,224,('D9F8E5',.39),(M,.04),('B4F1DB',.11)),56,line=1.6)
 waves(0,0,145.5,lin(-20,-64,40,130,('C5DECA' if wave else blend(M,F,.17)),M,('B3CBBB' if wave else M)));pop()
def reveal(t):
 dark()
 if t<1.934:
  q=sm(t,-.12,.46)*(1-sm(t,1.56,1.94))
  glow(X,Y,410,S,q*.14)
  for j in range(4):
   f=u(t,j*.41,j*.41+1.6);r=12+430*f
   disk(X,Y,r,M,.25*q*sin(pi*f)**2,1.4)
  for i in range(3):
   k=sin((t-i*.138)*pi*2);x=X+38*(i-1);y=Y-13*k
   glow(x,y,60,M,q*.24);disk(x,y,9+2*k,M,q*(.72+.28*k))
  return
 if t>=7.08:
  p=ease(t,7.08,7.57);k=ease(t,8.48,9.33);d=ler(945,434,p)*(1-.028*sm(t,7.56,8.5))*(1-.38*k)
  transform(X-40*k,Y-17*k,1,-37*k)
  if p>0:
   ct.save();rect(-d*.5,-d*.5,d,d,None,d*.255)
   rect(-d/2,-d/2,d,d,lin(0,-d/2,0,d/2,(('243537' if wave else I),sm(t,7.08,7.31)),(B,sm(t,7.08,7.31))))
   pop();rect(-d/2,-d/2,d,d,lin(0,-d/2,0,d,(M,.48*p),(S,.09*p),(M,.17*p)),d*.255,line=3)
  waves(0,0,d*.649,M)
  if 7.52<t<8.5:
   ct.save();rect(-d/2,-d/2,d,d,None,d*.255);v=ler(-d*1.2,d*.8,u(t,7.52,8.5));bg(lin(v,-200,240,100,(F,0),(F,.08),(F,0)));pop()
  pop();return
 if not wave:return build_symbol(t)
 f=sm(t,1.93,4.14);zoom=ease(t,3.8,4.53)
 scale=ler(20.8,4.42,zoom)-.21*sm(t,4.4,7.1)
 px=ler(53+127*u(t,1.9,4.16),120.65,zoom)
 py=ler(np.interp(px,[53,70,90,114,130,160,187],[101,85,98,116,100,72,83])+4,125.5,zoom)
 transform(X,Y,scale);ct.translate(-px,-py)
 g=sm(t,3.94,4.54)*(1-sm(t,5.25,6.6))
 if g>0:
  for x in [47.9,71,114.4,160,193.4]:line(x,-175,x,385,S,.21,g*.34)
  for y in [65.7,85.5,116.3,147.85,179.4,185.2]:line(-190,y,390,y,S,.18,g*.32)
  for x,y in [(71,85.6),(114.3,116.3),(160,71.55)]:
   line(x-12,y,x+12,y,P,.27,g);disk(x-12,y,.62,P,g);disk(x+12,y,.62,P,g)
 for i in range(3):
  ct.save()
  if t<4.2:rect(-40,-20,93+178*u(t,1.93,4.12)+29*out(t,1.93,2.38),290,None)
  v=(1-.33*zoom)*(1-sm(t,5,7.05))
  for width,a in [(14,.04),(13.1,.11),(12.3,.32),(11.85,.94)]:
   wavepath(i);finish(M,width,a*v if width>12 else max(.67,v))
   wavepath(i);finish('061920',23.3-width)
  k=sm(t,5.02+i*.41,6.18+i*.41)
  if k:
   x=44+154*k;ct.save();rect(-10,0,x+10,250,None)
   wavepath(i);finish(lin(x-16,0,16,0,M,'EDF9E6' if k<1 else M),11.68);pop()
  pop()
  for x,y in [(53.8,101.4),(71.1,85.6),(114.3,116.3),(159.9,71.55),(187.55,83.45)]:
   y+=i*31.55
   if x>53+160*u(t,1.93,4.12):continue
   a=max(g,.76*(1-zoom));rect(x-1,y-1,2,2,N,a=a);rect(x-1,y-1,2,2,P,a=a,line=.28)
 pop()
def phone(w,h,r=100,depth=28):
 # origin at the upper left of the glass
 for i in range(depth,0,-2):
  f=i/depth
  rect(-i-5,i*.48-4,w+10,h+10,lin(0,-15,0,h+25,'6D7B84','BDCFD1','6C797F','435059','E9F1F1','49575E'),r+5)
 rect(-depth-1,depth*.48,w,h,lin(0,0,0,400,'18232C','DFECEA','839997','36414D','BACCCE'),r,line=3)
 for y in (144,368,h-173):
  poly([(-depth-5,y+depth*.48),(-5,y),(-5,y+9),(-depth-5,y+9+depth*.48)],'48585D')
 for y,l in [(212,74),(430,131),(585,131)]:
  rect(-depth-7,y,depth*.73,l,'182227',depth*.32)
  rect(-depth-8,y+2,depth*.57,l-4,lin(-depth-8,0,depth*.57,0,'758489','EAF5F8','86979D'),depth*.27)
 rect(-6,-6,w+12,h+12,lin(0,0,w*.5,h*.25,'D2DDE2','37434B','D8E5E8','435258','171D25','BCC8CB'),r+6)
 rect(-2,-2,w+4,h+4,lin(0,-40,130,570,'787C81','0C1115','060909','292D30'),r+2)
 rect(1,1,w-2,h-2,'020405',r-1)
 rect(6,6,w-12,h-12,lin(0,0,w,0,('EBFFFF',.5),(F,.02),(F,.16),('BED6E3',.52)),r-6,line=2)
def glass(w,h):
 ct.save();rect(1,1,w-2,h-2,None,119)
 bg(lin(0,0,w*.67,h*.15,(F,.14),(F,.012),(F,0),(F,.065),(F,.008)));pop()
def app(x,y,j):
 transform(x,y)
 if j==0:icon(0,0,210)
 elif j==1:
  rect(-105,-105,210,210,C,51);txt('MAR.',0,-42,31,'D24538');txt('1',0,78,144,N,'l')
 elif j==2:
  rect(-105,-105,210,210,F,50)
  for col in ['F3BB20','F78E17','E84233','C32579','5A57AD','17ADE3','2BC379','9BD027']:
   rect(-34,-91,68,93,col,34,.78);ct.rotate(pi/4)
 elif j==4:
  rect(-105,-105,210,210,lin(0,-105,0,210,'1366EA','48C7FA'),50);rect(-79,-51,158,105,C,13)
  poly([(-78,-46),(0,15),(78,-46)],'3599F8',line=6,closed=False)
  for k in (-1,1):line(k*23,0,k*76,48,'3599F8',4)
 elif j==5:
  rect(-105,-105,210,210,F,48);ct.save();rect(-105,-105,210,210,None,48);rect(-110,-110,220,68,'FFCB2B');pop()
  for k in range(4):line(-105,-16+31*k,105,-16+31*k,'CDD2D8',2)
 else:
  rect(-105,-105,210,210,'252933',51);disk(0,0,94,F)
  for i in range(12):line(0,-82,0,-75,I,3);ct.rotate(pi/6)
  line(0,0,0,61,N,8);line(0,0,-24,42,N,8);line(-58,-46,13,11,'EE7024',3)
 txt([cfg['name'],'Calendrier','Photos','Horloge','Mail','Notes','Horloge'][j],0,160,40,F,'s',sp=-.035,mw=245);pop()
@cache(None)
def home():
 global ct
 save=ct;s=surface(3750,4050);context(s);ct.scale(2.5,2.5);ct.translate(120,50);phone(1370,2670,182,76)
 rect(32,32,1306,2606,lin(0,0,320,1440,('07151D' if wave else D),('132F34' if wave else I),('314843' if wave else blend(S,N,.74))),151)
 txt('7:30',226,158,63,F,sp=-.04)
 rect(495,81,378,108,'020304',56);disk(816,135,22,'0A111A');disk(812,130,9,'13203C')
 for j in range(4):rect(1050+16*j,148-j*11,12,16+j*11,F,4)
 rect(1175,120,77,39,F,10,line=3);rect(1179,124,64,31,F,7)
 for j in range(7):app(227+(j%4)*304,414+(j//4)*354,j)
 glass(1370,2670);ct=save;return s
def mobile(t):
 p=u(t,9.3,10.82);q=ease(t,10.49,10.95);a=-37+5*p
 bg(lin(0,0,770,970,'E2EEE0',S,'76A288'))
 z=1.25+.13*p
 transform(527+41*p,Y-13+27*p+1800*q,z,a,z*.965)
 paste(home(),-347,-464,1500,1620);pop()
def chrome(t):
 dark()
 q=out(t,10.71,11.19);z=.744+.05*sm(t,11,11.7);transform(X-24,Y-1020*(1-q),z)
 rect(-483,-166,966,332,C,54)
 for i,c in enumerate([P,'80978F',S]):disk(-418+i*50,-96,15,c)
 rect(-263,-143,447,108,'E4E4DB',28);icon(-209,-90,57)
 txt(cfg['name'],-162,-76,39,N,'s','l',mw=246)
 for j in (-1,1):line(109-10*j,-100,109+10*j,-80,I,3)
 line(224,-90,257,-90,N,4);line(240,-106,240,-74,N,4)
 rect(-482,-45,964,151,'E4E4DB')
 for i in range(2):
  transform(-412+i*90,55,1,180*i);poly([(0,-20),(-21,0),(0,20)],I,.42 if i else 1,4,False);line(-21,0,25,0,I,4,.42 if i else 1);pop()
 ct.arc(-235,54,22,-.48,pi*1.9);finish(I,4)
 rect(-164,3,595,102,'FBF9F4',40);rect(-99,44,37,35,I,5);rect(-92,28,23,37,I,12,line=4)
 txt(cfg['link'],-34,73,53,N,'s','l',mw=425)
 pop()
def profile(t):
 bg(lin(120,0,620,960,('D8E7D7' if wave else blend(S,C,.52)),S,('80AC97' if wave else blend(S,N,.24))))
 q=out(t,11.74,12.25);z=(.72+.28*q)*(1+.075*u(t,12.25,13.95));transform(X-26,Y+1450*(1-q),z)
 for i in range(20,0,-1):rect(-307-i*2,-399,614+i*4,825+i*3,N,67+i*2,.011)
 rect(-307,-411,614,822,C,60)
 ct.save();rect(-307,-411,614,822,None,60)
 k=out(t,12.01,12.68);ct.save();rect(-310,-412,620,400*k,None)
 rect(-310,-412,620,400,N);waves(33-68*k,-199,775,S);pop()
 f=out(t,11.91,12.3);disk(-170,-6,89*f,C);disk(-170,-6,80*f,B);waves(-170,-6,104*f+.01)
 f=out(t,12.15,12.52)
 rect(85,33,178,65,N,35,f);txt(cfg['action'],174,76,30,C,'b',a=f,mw=148)
 for j,(s,y,sz,font,c) in enumerate([(cfg['name'],157,67,'b',N),(cfg['profile'][0],216,37,'r',I),(cfg['profile'][1],289,30,'r',I),(cfg['link'],351,31,'b',I)]):
  a=out(t,12.15+.105*j,12.57+.105*j);txt(s,-253,y+26*(1-a),sz,c,font,'l',a=a,mw=505)
 pop();pop()
def wipe(t,t0,d,col):
 k=sm(t,t0,t0+d)
 x=-660+2420*k;poly([(-520,-650),(x+596,-650),(x-290,1650),(-520,1650)],col)
def title(t):
 dark()
 for i,(s,c) in enumerate([(cfg['promise'][0],C),(cfg['promise'][1],P)]):
  k=out(t,13.83+i*.082,14.23+i*.082)
  ct.save();rect(0,280+172*i,W,175,None);txt(s,X-30,433+172*i+179*(1-k),128,c,mw=735);pop()
 if t>14.45:
  x=-745+2760*sm(t,14.45,15.01);poly([(x+150,-360),(x+545,-360),(x-245,1450),(x-640,1450)],S)
def colors(t):
 bg(S)
 for j,(c,name,ink) in enumerate([(S,cfg['colors'][0][0],N),(N,cfg['colors'][1][0],C),(P,cfg['colors'][2][0],N),(C,cfg['colors'][3][0],N)]):
  a=out(t,15.77+.063*j,16.33+.063*j)
  y=76+268*j+(j-1.5)*12*sm(t,15.8,17.92)
  if j:poly([(-260,y-18),(1500,y-211),(1500,1500),(-260,1500)],c)
  txt(name,229,y+61+32*(1-a),78,ink,'b','l',a=a,mw=400)
  txt('#'+c,868,y+55+32*(1-a),36,ink,'m','r',a=a)
 if t>17.61:wipe(t,17.61,.52,C)
def typepage(t):
 bg(C)
 for j,(s,f) in enumerate([(cfg['words'][0],'l'),(cfg['words'][1],'r'),(cfg['words'][2],'b'),(cfg['words'][3],'x')]):
  a=out(t,18.05+j*.095,18.58+j*.095);b=sm(t,19.5+j*.03,19.88+j*.03)
  ct.save();rect(145,25+j*218,886,218,None)
  y=167+j*218+220*(1-a)-214*b-14*sm(t,18.34,19.65)
  txt(s,211,y,83,N,f,'l',mw=695);pop()
def frame(t,thumb=False):
 # Temps interne de la composition. Les secondes musicales sont mappées dans studio.py.
 s=surface() if thumb else surface(WIDTH,HEIGHT)
 context(s)
 if not thumb:
  ct.scale(WIDTH/900,WIDTH/900);ct.translate(-142,245)
  if t<7:
   z=1+.065*(1-sm(t,6.42,6.99));ct.translate(X,Y);ct.scale(z,z);ct.translate(-X,-Y)
 if not thumb and 13.83<=t<15.75:
  v=1+.046*sm(t,13.83,15.72);ct.translate(X,Y);ct.scale(v,v);ct.translate(-X,-Y)
 if t<9.3:reveal(t)
 elif t<10.77:mobile(t)
 elif t<11.77:chrome(t)
 elif t<13.83:profile(t)
 elif t<15.75:title(t)
 elif t<18.08:colors(t)
 elif t<19.85:typepage(t)
 else:late(t)
 if 22.62<=t<22.98:
  ct.save();x=-665+2200*sm(t,22.62,22.98);poly([(x+550,-420),(1880,-420),(1880,1530),(x-197,1530)],S);pop()
 if 10.77<=t<11.01:
  ct.save();rect(-280,-257+1620*sm(t,10.77,10.98),W+560,1700,None);mobile(t);pop()
 if 11.45<t<11.77:wipe(t,11.45,.32,S)
 if 13.48<t<13.83:wipe(t,13.48,.35,N)
 if 15.40<t<15.75:
  ct.save();x=-690+2200*sm(t,15.4,15.75);poly([(-520,-410),(x+546,-410),(x-281,1510),(-520,1510)],None);ct.translate((x-1510)*.43,0);colors(t);pop()
 return s
def device(name,w=660):
 h=(w-44)*2.174+44
 phone(w,h,w*.148,23)
 ct.save();rect(22,22,w-44,h-44,None,w*.122)
 paste(name,22,22,w-44,h-44);pop()
 glass(w,h)
def wake(t):
 a=out(t,19.82,20.18)
 b=ease(t,20.2,20.76)
 k=sm(t,20.65,21.36)
 z=(.685+.104*b)
 bg(C)
 if t>20.16:wipe(t,20.16,.58,N)
 base=ct.get_matrix();transform(X-24,Y-(1-a)*1000-60*b,z,-4*b)
 ct.transform(ca.Matrix(1,-.025*b,0,1,0,0))
 if k>0:
  y=-684+136*(1-k);ct.push_group();ct.save()
  rect(-450,y-58,900,2300,None)
  ct.translate(-375,y);phone(750,1590,110,24)
  rect(21,21,708,1548,N,91)
  rect(277,42,196,54,'000508',32);txt('7:30',141,88,37,C)
  for j in range(4):rect(557+11*j,82-8*j,8,7+8*j,C,4)
  rect(619,56,59,32,C,8,line=2);rect(624,61,44,22,C,5)
  pop();ct.pop_group_to_source();ct.paint_with_alpha(sm(t,20.65,21.04))
 ct.save()
 if k>0:rect(-352,-662+136*(1-k),704,1545,None,94)
 offset=109*sm(t,21.34,22.69)
 ct.translate(0,-offset)
 if k>.12:word(0,-349+30*(1-k),.81*max(.001,out(t,20.78,21.12)))
 for i,(s,c) in enumerate([(cfg['benefit'][0],C),(cfg['benefit'][1],P)]):
  y=-6+165*i-42*b
  txt(s,0,y,168,N,sp=-.07,mw=1020-405*b)
  ct.save()
  x=-680+2570*sm(t,20.16,20.74)
  poly([ct.device_to_user(*base.transform_point(dx,dy)) for dx,dy in [(-520,-650),(x+596,-650),(x-290,1650),(-520,1650)]],None)
  txt(s,0,y,168,c,sp=-.07,mw=1020-405*b);pop()
 if k>0:
  f=out(t,20.92,21.55)
  txt(cfg['detail'][0],0,272+63*(1-f),53,C,'r',a=f,mw=600)
  txt(cfg['detail'][1],0,335+63*(1-f),53,C,'r',a=f,mw=600)
  rect(-265,416,530,115,P,65,f);txt(cfg['cta'],0,488,43,N,a=f,mw=455)
  ct.save();rect(-321,605,642,380,None,42);paste('forest',-321,605,642,380,sm(t,20.8,21.33));pop()
 pop()
 if k>0:
  ct.save();ct.translate(-375,-684+136*(1-k));ct.push_group();glass(750,1590);ct.pop_group_to_source();ct.paint_with_alpha(sm(t,20.65,21.04));pop()
 pop()
 if t>=22.32:wipe(t,22.32,.30,S)
def stack(t):
 bg(lin(0,0,W,H,('132D30' if wave else I),('03131A' if wave else N),('000A12' if wave else D)))
 k=out(t,22.67,23.28);z=.955+.074*u(t,23.13,25.15)
 transform(X,Y+1030*(1-k),z);ct.rotate(radians(-34))
 rect(-1030,-138,2250,1770,lin(0,-150,0,920,'FFFBF2','DFDCD5','BBBEBC'),280)
 pop()
 q=ease(t,24.45,25.02)
 transform(X+65*(1-q),Y+18*(1-q)+1050*(1-k),z*(1+.25*q),-35*(1-q))
 for j in range(23,0,-1):
  rect(-259-146-j*2.7,-142+126-j*1.3,526+5.4*j,308+3.4*j,N,8+j*1.65,.042*(1-q))
 ct.transform(ca.Matrix(1,0,.24*(1-q),.84+.16*q,0,0))
 for j in range(round(107*(1-q)),0,-1):
  x=-259-j*1.11;y=-159+j*1.37
  c=['315353','294644','244043','2B4545','223C3C','2F514E'][j%6]
  rect(x,y,518,318,c,4)
  poly([(x,y),(x+1,y-1.6),(x+1,y+316.4),(x,y+318)],N,.48)
  if j%4==0:line(x+4,y+318,x+513,y+318,M,.46,.21)
 for j in range(15,0,-1):
  rect(-259-18*q-j*1.3,-158+26*q-j,518+2.6*j,316+2*j,D,j+3,.03)
 transform(0,0,1+.077*q)
 rect(-259,-159,518,318,lin(-220,-160,369,338,('C2DBBB' if wave else blend(S,C,.32)),S,('95BAA0' if wave else blend(S,N,.1))),4)
 rect(-258,-158,516,316,C,3,.43,1.3)
 word(0,0,.87,True);pop();pop()
def earbud(x,y,angle,z):
 transform(x,y,z,angle)
 for i in range(18,0,-1):
  rect(-47-i,12-i,104+2*i,365+2*i,N,56+i,.03);disk(40,24,112+i*2,N,.029)
 rect(-64,16,101,365,lin(-64,0,101,0,'619295','B7CECB','F5F7F1','DDEAE6','749894'),50)
 rect(-64,113,101,224,lin(-60,105,6,200,('182E31',.65),(I,0)))
 rect(-30,349,51,17,'536769',9);rect(-24,351,36,9,N,6)
 disk(3,29,116,rad(-56,75,182,N,'8CA3A0','ECF7ED','BCDDDA'))
 transform(20,0,1,-29,.77);disk(0,0,153,rad(-18,-92,225,'FFFFFF','D5E2E0','809996','E9EEEA'))
 rect(16,-41,120,59,N,32);rect(23,-36,101,44,('03131A' if wave else N),29)
 for i in range(18):
  for j in range(6):
   if ((i-9)/9)**2+((j-2.5)/3)**2<1:disk(30+i*5,-31+j*6,1.3,'648080')
 pop();disk(-36,88,14,'425555');disk(-36,88,10,N);pop()
@cache(None)
def device_s(name):
 global ct
 save=ct;s=surface(1600,3100);context(s);ct.scale(2,2);ct.translate(80,40);device(name);ct=save;return s
def sounds(t):
 k=out(t,24.96,25.4);v=u(t,25,26.8)
 bg(lin(120,0,625,850,('214348' if wave else blend(N,S,.25)),('112428' if wave else I),('021219' if wave else D)))
 transform(526-25*v,795,1,-13);rect(-1220,-466,2430,1420,lin(0,-466,0,855,('607B79' if wave else blend(N,S,.55)),('2E4949' if wave else blend(N,S,.22)),('04191F' if wave else N)),110);pop()
 if cfg.get('earbud',False):earbud(974+25*v,430-39*v,15,.71)
 transform(544,Y+1450*(1-k),.889+.028*v,7)
 ct.translate(-330,-554-100*v)
 for j in range(18,0,-1):rect(-48-3*j,44-2*j,700+6*j,1490+4*j,N,102+3*j,.045)
 paste(device_s('alarm'),-80,-40,800,1550)
 l=ease(t,25.79,26.15)
 if l>0:
  ct.save();rect(22,22,616,1339,None,80)
  paste('alarm',22-616*l,22,616,1339)
  paste('sounds',638-616*l,22,616,1339);pop()
 pop()
 if t>26.47:wipe(t,26.47,.26,D)
def billboard(t):
 bg(lin(0,0,0,H,'07171E','122528','020D14'))
 q=out(t,26.89,27.45);z=1+.11*u(t,27,28.27)+1.55*ease(t,28.07,28.67)
 for j in range(-2,14):
  x=j*133-88
  rect(x,380-17*j,70,630,lin(x,0,70,0,('07151D' if wave else D),'162B2C','061920'))
  rect(x,392-17*j,3,595,'829F93',a=.21)
 rect(-280,822,W+560,750,lin(0,822,0,137,'385052','162931','081319'))
 for j in range(72):
  y=825+j**1.5;line(-280,y,W+280,y,C,1,.065)
 transform(X+82-82*q,Y+1270*(1-q),z*.748)
 ct.transform(ca.Matrix(1,-.14,.005,1,0,0))
 for j in range(7):
  x=-472+j*162;rect(x,235,29,130,lin(x,0,29,0,'1E292C','516269','081416'));rect(x-25,356,86,10,D)
 rect(-525,-280,1050,560,'01070B',5);rect(-522,-277,1044,554,'667976',5,line=2)
 ct.save();rect(-510,-265,1020,530,None)
 paste('forest',-510,-294,1020,595)
 bg(lin(-510,0,765,0,(N,.97),(N,.76),(N,0)))
 txt(cfg['poster'][0],-447,-107,65,C,'b','l',mw=888)
 txt(cfg['poster'][1],-447,-36,65,P,'b','l',mw=888)
 word(-332,174,.59)
 for j in range(-264,264,4):line(-510,j,510,j,D,.8,.092)
 pop();pop()
 if t>28.22:wipe(t,28.22,.31,S)
def pattern(t):
 bg(N)
 ct.save();rect(-280,-340,W+560,H/2+340,None)
 rect(-280,-340,W+560,H/2+340,S)
 for j in range(10):waves((j-4)*765+940-490*(t-28.68),109,710,N)
 pop()
 ct.save();rect(-280,H/2,W+560,H/2+470,None)
 for j in range(10):waves((j-4)*765+50+490*(t-28.68),873,710,S)
 pop()
 if t<29.22:
  x=-810+2860*sm(t,28.76,29.24)
  poly([(x+164,-380),(x+664,-380),(x-65,1450),(x-565,1450)],S)
def late(t):
 if t<22.62:wake(t)
 elif t<25.08:stack(t)
 elif t<26.73:sounds(t)
 elif t<27.02:bg(D)
 elif t<28.48:billboard(t)
 elif t<30.18:pattern(t)
 else:montage(t)
@cache(None)
def tile(id):
 global ct
 save=ct
 if isinstance(id,float):
  s=frame(id,True)
 else:
  s=surface();context(s)
  if id=='mark':
   bg(C);word(X,Y-66,2.18,True);txt(cfg['link'],X,Y+180,84,I,'r',mw=1000)
  elif id=='devices':
   bg(P)
   for i,n in enumerate(['sounds','alarm','journal']):
    transform(70+360*i,160-94*(i%2),.49);paste(device_s(n),-80,-40,800,1550);pop()
  elif id=='art':
   for j,name in enumerate(['forest','ocean','rain','night-landscape']):paste(name,592*(j%2),480*(j//2),592,480)
  else:
   paste(id,-235,0,1650,960);bg(lin(0,0,0,860,(N,.08),(N,.41)));word(X,Y,1.3)
 ct=save
 return s
def montage(t):
 dark()
 k=out(t,30.18,30.93)
 z=1-.618*k-.010*sm(t,30.88,31.14)
 transform(X-.0-1215*k*z,Y,z,-7*k)
 ct.transform(ca.Matrix(1,0,.03*k,1,0,0))
 ts=[[12.95,27.8,'devices',16.81,'ocean'],[9.9,30.18-.001,'mark',23.91,25.63],['night-landscape',21.98,14.4,'art',5.96]]
 for r in range(-3,4):
  for j in range(-2,5):
   x=j*1215-X;y=r*986-Y
   if (x-1215*k)*z>1140 or (x+1215-1215*k)*z< -1140 or y*z>1130 or (y+986)*z < -1100:continue
   n=ts[(r+1)%3][(j+1)%5]
   if r==0 and j==0:
    ct.save();ct.translate(x,y);margin=420*(1-sm(k,0,.7));rect(0,-margin,W,H+margin*2,None);pattern(t);pop()
   else:paste(tile(n),x,y,W,H)
 pop()
