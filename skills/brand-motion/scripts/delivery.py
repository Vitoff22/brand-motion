"""Scene encoder, edit decisions, phone compression review and measurable checks."""
import ctypes as C
import os
import json
from pathlib import Path
import subprocess as sp
import xml.etree.ElementTree as ET
import numpy as np
from PIL import Image,ImageDraw
from stage import frame,state,STYLES,rgb
from sound import loudness

PROFILES=dict(draft=(360,24),social=(1080,60),shorts=(2160,60),hdr=(2160,120),prores=(2160,60))
RATIOS={"9:16":(9,16),"16:9":(16,9),"1:1":(1,1),"4:5":(4,5)}
FF=["ffmpeg","-v","error","-nostdin","-y","-filter_threads","2"]

def spec(preset,ratio):
    size,fps=PROFILES[preset]
    x,y=RATIOS[ratio]
    return (round(size*x/min(x,y)),round(size*y/min(x,y)),fps)

def shader(directory):
    src=Path(__file__).with_name("linear.cpp")
    lib=directory/"linear.so"
    sp.run(["g++","-std=c++17","-fPIC","-O3","-shared",str(src),"-o",str(lib)],check=True)
    obj=C.CDLL(str(lib))
    obj.prime()
    obj.compose.argtypes=[C.c_void_p,C.c_void_p,C.c_int,C.c_int,C.c_int,C.c_float,C.c_void_p]
    obj.compose.restype=None
    return obj

def encode(path,cfg,root,a,b,score,profile,ratio,first,last):
    w,h,fps=spec(profile,ratio)
    hdr=profile=="hdr"
    args=FF+["-f","rawvideo","-pix_fmt","rgb48le" if hdr else "bgra","-s",f"{w}x{h}",
             "-r",str(fps),"-i","pipe:0","-an","-threads","4"]
    if hdr:
        lib=shader(path.parent)
        base,_,accent=map(rgb,cfg.get("palette",STYLES[cfg["style"]][:3]))
        colors=np.array(base+accent,dtype=np.float32)**2.2
        out=np.empty((h,w,3),dtype=np.uint16)
        vf="format=gbrp16le,zscale=pin=709:tin=linear:min=gbr:rin=full:p=2020:t=smpte2084:m=2020_ncl:r=limited:npl=500:dither=error_diffusion,format=yuv420p10le"
        params="pools=3:frame-threads=2:hdr10=1:repeat-headers=1:colorprim=bt2020:transfer=smpte2084:colormatrix=bt2020nc:master-display=G(8500,39850)B(6550,2300)R(35400,14600)WP(15635,16450)L(5000000,1)"
        args+=["-vf",vf,"-c:v","libx265","-preset","ultrafast","-crf","11","-tag:v","hvc1",
               "-x265-params",params,"-color_primaries","bt2020","-colorspace","bt2020nc","-color_trc","smpte2084"]
    else:
        args+=["-vf","scale=out_color_matrix=bt709:out_range=tv","-colorspace","bt709",
               "-color_primaries","bt709","-color_trc","bt709"]
        if profile=="prores":
            args+=["-c:v","prores_ks","-profile:v","3","-pix_fmt","yuv422p10le"]
        else:
            args+=["-c:v","libx264","-crf","16" if profile=="draft" else "13","-preset","veryfast","-pix_fmt","yuv420p"]
    with sp.Popen(args+[str(path)],stdin=sp.PIPE,stderr=(path.parent/"ffmpeg.log").open("wb")) as proc:
        for i in range(first,last):
            t=i/fps
            count=cfg.get("samples",2) if b["start"]<t<b["contact"] else 1
            offsets=np.linspace(-.24,.24,count)/fps if count>1 else [0]
            layers=np.stack([frame(dict(cfg,_hdr=hdr),root,a,b,t+d,score,w,h) for d in offsets])
            if hdr:
                lib.compose(layers.ctypes.data,out.ctypes.data,w,h,count,2*np.pi*t/cfg["duration"],colors.ctypes.data)
                pixels=out
            else:
                pixels=layers[0] if count==1 else np.rint(layers.mean(axis=0,dtype=np.float32)).astype("uint8")
            proc.stdin.write(memoryview(pixels))
    if proc.returncode:
        raise RuntimeError((path.parent/"ffmpeg.log").read_text()[-600:])

def assemble(out,clips,audio,profile,fps,frames):
    lines=[]
    for path,count in zip(clips,frames):
        # Paths relative to generated output. Force exact durations, even for B-frames.
        file=Path(os.path.relpath(path,out.parent)).as_posix().replace("'","'\\''")
        lines.extend([f"file '{file}'",f"duration {count/fps:.9f}"])
    manifest=out.with_suffix(".txt")
    manifest.write_text("\n".join(lines)+"\n")
    args=FF+["-f","concat","-safe","0","-i",str(manifest)]
    if audio:
        args+=["-i",str(audio),"-map","0:v","-map","1:a"]
        args+=["-c:a","pcm_s24le"] if profile=="prores" else ["-c:a","aac","-b:a","320k"]
    args+=["-c:v","copy","-movflags","+faststart"]
    if profile=="hdr":
        args+=["-tag:v","hvc1"]
    sp.run(args+[str(out)],check=True)

def edit_list(out,plan,counts,specs,audio):
    # FCP 7 XML. Source ranges reference the assembled master, including handles.
    w,h,fps=specs
    def add(parent,key,value=None,**attrs):
        x=ET.SubElement(parent,key,**attrs)
        if value is not None:
            x.text=str(value)
        return x
    def timing(node):
        add(node,"duration",sum(counts))
        rate=add(node,"rate")
        add(rate,"timebase",fps)
        add(rate,"ntsc","FALSE")
    def video(node):
        add(node,"width",w)
        add(node,"height",h)
        add(node,"pixelaspectratio","square")
    doc=ET.Element("xmeml",version="5")
    seq=add(doc,"sequence",id="seq-1")
    add(seq,"name",out.stem)
    timing(seq)
    media=add(seq,"media")
    vid=add(media,"video")
    video(add(add(vid,"format"),"samplecharacteristics"))
    track=add(vid,"track")
    pos=0
    for i,(row,count) in enumerate(zip(plan,counts)):
        clip=add(track,"clipitem",id=f"v{i}")
        add(clip,"name",row["id"])
        timing(clip)
        for k,v in zip(["start","end","in","out"],[pos,pos+count]*2):
            add(clip,k,v)
        f=add(clip,"file",id="master")
        if not i:
            add(f,"name",out.name)
            add(f,"pathurl",out.resolve().as_uri())
            timing(f)
            video(add(add(add(f,"media"),"video"),"samplecharacteristics"))
        pos+=count
    if audio:
        aud=add(media,"audio")
        for ch in (1,2):
            clip=add(add(aud,"track"),"clipitem",id=f"a{ch}")
            add(clip,"name",audio.name)
            timing(clip)
            for k,v in zip(["start","end","in","out"],[0,pos]*2):
                add(clip,k,v)
            f=add(clip,"file",id="mix")
            if ch==1:
                add(f,"name",audio.name)
                add(f,"pathurl",audio.resolve().as_uri())
                timing(f)
                add(add(add(f,"media"),"audio"),"channelcount",2)
            source=add(clip,"sourcetrack")
            add(source,"mediatype","audio")
            add(source,"trackindex",ch)
    ET.indent(doc)
    ET.ElementTree(doc).write(out.with_suffix(".xml"),encoding="utf-8",xml_declaration=True)


def review(out,plan,counts,specs,cfg,score,profile,simulate):
    w,h,fps=specs
    def probe(*args):
        return json.loads(sp.check_output(["ffprobe","-v","error","-of","json",*args,str(out)]))
    streams=probe("-show_streams")["streams"]
    v=streams[0]
    errors=[]
    warnings=[]
    if (v["width"],v["height"],int(v["nb_frames"]))!=(w,h,sum(counts)):
        errors.append("Dimensions ou durée")
    if profile=="hdr" and (v["pix_fmt"],v["color_transfer"],v["color_primaries"])!=("yuv420p10le","smpte2084","bt2020"):
        errors.append("HDR10")
    if profile=="prores" and v["profile"]!="HQ":
        errors.append("Profil ProRes")
    times=sorted(float(p["pts_time"]) for p in probe("-select_streams","v","-show_entries","packet=pts_time")["packets"])
    if abs(times[0])>.002 or np.any(abs(np.diff(times)*fps-1)>.05):
        errors.append("Cadence")
    if profile=="hdr":
        tags=probe("-read_intervals","%+#1","-show_frames","-select_streams","v")["frames"][0]
        if not any("Mastering display" in k["side_data_type"] for k in tags.get("side_data_list",[])):
            errors.append("Métadonnées de mastering")
    audio=None
    if len(streams)>1:
        audio=loudness(out)
        if abs(float(streams[1]["duration"])-sum(counts)/fps)>.05:
            errors.append("Durée audio")
        if float(audio["input_tp"])>-1:
            warnings.append("Crête audio")
    elif cfg["music"]!="silence":
        errors.append("Piste manquante")
    tone="zscale=t=linear:npl=203,format=gbrpf32le,zscale=p=bt709,tonemap=mobius,zscale=t=bt709:m=bt709:r=tv,format=yuv420p," if profile=="hdr" else ""
    sw,sh=round(w/min(w,h)*90),round(h/min(w,h)*90)
    def decode(file,filter):
        data=sp.check_output(FF+["-xerror","-i",str(file),"-an","-vf",filter+f"scale={sw}:{sh}:flags=area,format=gray",
                                   "-fps_mode","passthrough","-f","rawvideo","-"])
        return np.frombuffer(data,"u1").reshape(-1,sh,sw)
    arr=decode(out,tone)
    if len(arr)!=sum(counts):
        errors.append("Décodage")
    def diff(a,b):
        return float(np.mean(abs(a.astype(float)-b)))
    seam=diff(arr[0],arr[-1])
    if cfg.get("loop") and seam>2:
        warnings.append("Boucle visuelle")
    loss=None
    if simulate:
        proxy=out.with_name(out.stem+"-mobile.mp4")
        sp.run(FF+["-i",str(out),"-an","-vf",tone+"scale=540:-2","-c:v","libx264","-crf","32",
                   "-pix_fmt","yuv420p",str(proxy)],check=True)
        mobile=decode(proxy,"")
        loss=diff(arr,mobile)
        if loss>3:
            warnings.append("Inspecter le proxy mobile")
    markers=[]
    poses=[]
    for i,b in enumerate(plan):
        a=plan[max(i-1,0)]
        sec=b["contact"]
        idx=round(sec*fps)
        start=round(b["start"]*fps)
        xyz=np.array([np.r_[pos,zoom*100,angle] for _,_,pos,zoom,angle in
                      [state(a,b,k/fps) for k in range(start,idx+2)]])
        derivatives=[float(np.max(np.linalg.norm(np.diff(xyz,n=d,axis=0),axis=1),initial=0)) for d in (1,2,3)]
        if any(m>lim for m,lim in zip(derivatives,[100,50,35])):
            warnings.append("Trajectoire "+b["id"])
        hold=b["end"]-sec
        if hold<max(.42,len(b["text"].split())*.22):
            warnings.append("Lecture "+b["id"])
        if any(len(line)>22 for line in b["text"].splitlines()) or len(b["text"].splitlines())>3:
            warnings.append("Typographie "+b["id"])
        if start>0 and start<len(arr) and diff(arr[start],arr[start-1])>20:
            warnings.append("Raccord "+b["id"])
        markers.append(dict(id=b["id"],frame=idx,source=b["source"],grid_ms=round(1000*(idx/fps-sec),2),
                            delta=derivatives,read_s=round(hold,3)))
        poses.extend([max(0,start-1),start,min(idx,len(arr)-1)])
    directory=out.parent
    selected=sorted(set(poses))
    expr="select="+"+".join(f"eq(n\\,{i})" for i in selected)
    raw=sp.check_output(FF+["-i",str(out),"-an","-vf",expr+","+tone+"scale=270:-2,format=rgb24",
                           "-fps_mode","passthrough","-f","rawvideo","-"])
    hh=round(h/w*135)*2
    frames=dict(zip(selected,np.frombuffer(raw,"u1").reshape(-1,hh,270,3)))
    board=Image.new("RGB",(810,len(plan)*hh))
    for j,k in enumerate(poses):
        pic=Image.fromarray(frames[k])
        if j%3==2:
            ImageDraw.Draw(pic).rectangle((20,.11*hh,227,.79*hh),outline="#32f4cf")
        board.paste(pic,(270*(j%3),hh*(j//3)))
    board.save(directory/"joins.jpg",quality=90)
    poster=next((m["frame"] for m in markers if m["id"]=="brand"),markers[0]["frame"])
    sp.run(FF+["-i",str(out),"-vf",f"select=eq(n\\,{min(len(arr)-1,poster)}),"+tone+"scale=1080:-2",
               "-frames:v","1",str(directory/"cover.png")],check=True)
    if audio and cfg.get("audio_loop"):
        from sound import audio as extract
        signal=extract(out,0,sum(counts)/fps)
        if abs(signal[0]-signal[-1]).max()>.09:
            warnings.append("Raccord sonore")
    data=dict(format=[w,h,fps],audio=audio,frames=len(arr),markers=markers,loop_mae=seam,
              mobile_mae=loss,errors=errors,warnings=warnings,
              human=["Compréhension sans son","Identité et originalité","Intention du geste",
                     "Contraste et texte après compression","Synchronisation et écoute mono"])
    (directory/"review.json").write_text(json.dumps(data,ensure_ascii=False,indent=2))
    if errors:
        raise ValueError(errors)
    return warnings
