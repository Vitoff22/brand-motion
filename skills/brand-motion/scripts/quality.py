"""Delivery checks, thumbnail, safe-area sheet, audio repair option. Local files only."""
from pathlib import Path
import argparse, csv, io, json, shutil, subprocess as sp
from fractions import Fraction
import numpy as np
from PIL import Image,ImageDraw
from analyse import metadata,sheet
from sound import loudness

def check(file,out,poster,ocr,expect):
    out.mkdir(parents=True,exist_ok=False)
    m=metadata(file)
    v=next(x for x in m['streams'] if x['codec_type']=='video')
    a=next((x for x in m['streams'] if x['codec_type']=='audio'),None)
    seconds=float(v.get('duration') or m['format']['duration']);fps=float(Fraction(v['avg_frame_rate']))
    keys=['codec_name','profile','width','height','pix_fmt','color_primaries','color_transfer','color_space','bit_rate','nb_frames']
    report={k:v.get(k) for k in keys}
    report.update(seconds=seconds,fps=fps)
    warnings=[];errors=[]
    hdr=v.get('color_transfer')=='smpte2084'
    if hdr:
        frame=json.loads(sp.check_output(['ffprobe','-v','error','-select_streams','v','-read_intervals','%+#1','-show_frames','-of','json',str(file)]))['frames'][0]
        report['metadata']=[q['side_data_type'] for q in frame.get('side_data_list',[])]
        if 'Mastering display metadata' not in report['metadata']:errors.append("Métadonnées de mastering manquantes")
        if v.get('color_space')!='bt2020nc' or v.get('color_primaries')!='bt2020' or v['pix_fmt']!='yuv420p10le':errors.append("Vérifier HDR10")
    elif v.get('color_transfer')!='bt709' or v.get('color_primaries')!='bt709' or v.get('color_space')!='bt709':
        warnings.append("Vérifier la colorimétrie SDR")
    if expect:
        target={'social':(1080,1920,60,'h264',False),'reels':(1080,1920,60,'h264',False),
                'shorts':(2160,3840,60,'h264',False),'hdr':(2160,3840,120,'hevc',True),'prores':(2160,3840,60,'prores',False)}[expect]
        if (v['width'],v['height'],fps,v['codec_name'],hdr)!=target:errors.append("Format différent de la cible")
        if expect=='prores' and v.get('profile')!='HQ':errors.append("Profil ProRes différent de HQ")
    if a:
        report['sound']=loudness(file)
        if float(report['sound']['input_tp'])>-1:warnings.append("Crête supérieure à −1 dBTP")
        skew=max(abs(float(v.get(k,0))-float(a.get(k,0))) for k in ['duration','start_time'])
        report['av_delta']=round(skew,4)
        if skew>max(.05,1/fps):errors.append("Durées ou débuts audio/vidéo différents")
    else:report['sound']=None
    # Native frame timestamps. Holds are candidates, never delete frames automatically.
    raw=sp.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_entries','packet=pts_time','-of','csv=p=0',str(file)])
    times=sorted(float(line.split(',')[0]) for line in raw.decode().splitlines() if line and line[0] in '-0123456789')
    jitter=np.where(np.abs(np.diff(times)*fps-1)>.05)[0]
    report['time_gaps']=[times[i] for i in jitter[:60]]
    if len(jitter):warnings.append("Cadence irrégulière à examiner")
    vf='scale=108:192:flags=area,format=gray'
    data=sp.check_output(['ffmpeg','-xerror','-v','error','-i',str(file),'-an','-vf',vf,'-fps_mode','passthrough','-pix_fmt','gray','-f','rawvideo','-'])
    frames=np.frombuffer(data,'u1').reshape(-1,108*192)
    if len(frames)!=len(times):warnings.append("Contrôler le nombre d’images décodées")
    delta=np.array([np.mean(np.abs(a.astype('i2')-b)) for a,b in zip(frames,frames[1:])])
    changes=np.diff(np.r_[0,(delta<.015).astype('i1'),0])
    report['holds']=[[round(i/fps,3),round(j/fps,3)] for i,j in zip(np.flatnonzero(changes>0),np.flatnonzero(changes<0)) if j-i>=.15*fps]
    report['high_delta']=[round(float(t+1)/fps,3) for t in np.flatnonzero(delta>47)[:80]]
    if report['holds']:warnings.append("Pauses ou répétitions à examiner")
    tone='zscale=t=linear:npl=100,format=gbrpf32le,zscale=p=bt709,tonemap=mobius,zscale=t=bt709:m=bt709:r=tv,format=yuv420p,' if hdr else ''
    def snap(t,width):
        cmd=['ffmpeg','-v','error','-ss',str(max(0,min(seconds-1.6/fps,t))),'-i',str(file),'-vf',tone+f'scale={width}:-2','-frames:v','1','-f','image2pipe','-c:v','png','-']
        data=sp.check_output(cmd)
        if not data:
            cmd[4]=str(max(0,t-.3))
            data=sp.check_output(cmd)
        return Image.open(io.BytesIO(data)).convert('RGB')
    snap(poster if poster is not None else seconds*.65,min(1080,v['width'])).save(out/'cover.png')
    boards=[];words=[];unsafe=[]
    for t in np.linspace(0,max(0,seconds-1.2/fps),min(len(frames),12)):
        pic=snap(t,540)
        w,h=pic.size
        bounds=[int(.075*w),int(.11*h),int(.84*w),int(.79*h)]
        if ocr:
            raw=sp.check_output(['tesseract','stdin','stdout','-l',ocr,'--psm','11','tsv'],input=png(pic),stderr=sp.DEVNULL)
            for box in csv.DictReader(io.StringIO(raw.decode()),delimiter='\t'):
                if not box['text'] or float(box['conf'])<60:continue
                l,u,d,e=[int(box[k]) for k in ['left','top','width','height']]
                item=[round(float(t),2),box['text']]
                words.append(item)
                if l<bounds[0] or u<bounds[1] or l+d>bounds[2] or u+e>bounds[3]:unsafe.append(item)
        ImageDraw.Draw(pic).rectangle(bounds,outline='#00e0ac',width=3)
        boards.append((f'{t:.2f} s',pic))
    sheet(out/'safe.jpg',boards,4)
    if ocr:
        report.update(ocr=words,possible_occlusion=unsafe)
        if unsafe:warnings.append("Texte potentiellement masqué")
    report.update(errors=errors,review=warnings)
    (out/'quality.json').write_text(json.dumps(report,ensure_ascii=False,indent=2))
    print(file.name,errors,warnings)
    return report

def png(im):
    stream=io.BytesIO();im.save(stream,'PNG');return stream.getvalue()

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('file',type=Path);p.add_argument('out',type=Path)
    p.add_argument('--poster',type=float);p.add_argument('--ocr')
    p.add_argument('--expect',choices=['social','hdr','shorts','reels','prores'])
    p.add_argument('--fix-peak',action='store_true',help='Only when remix approved. Preserve original.')
    args=p.parse_args()
    r=check(args.file,args.out,args.poster,args.ocr,args.expect)
    if args.fix_peak and r['sound'] and float(r['sound']['input_tp'])>-1:
        gain=-1.9-float(r['sound']['input_tp'])
        new=args.out/('corrected'+args.file.suffix)
        codec=['-c:a','pcm_s24le'] if r['codec_name']=='prores' else ['-c:a','aac','-b:a','320k']
        sp.run(['ffmpeg','-n','-v','error','-i',str(args.file),'-map','0:v:0','-map','0:a:0','-c:v','copy',
            '-af',f'volume={gain}dB',*codec,'-movflags','+faststart',str(new)],check=True)
        r=check(new,args.out/'recheck',args.poster,args.ocr,args.expect)
        if float(r['sound']['input_tp'])>-1:r['errors'].append('Reprendre le mix source')
    if r['errors']:raise SystemExit(1)
