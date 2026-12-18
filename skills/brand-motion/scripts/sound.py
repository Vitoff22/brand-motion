"""Music analysis, non-destructive stems and approved remix. Times are excerpt-relative."""
from pathlib import Path
import numpy as np
from scipy import signal, ndimage
import json, argparse, subprocess as sp, re
SR=48000

def audio(file,start,seconds,sr=SR,channels=2):
    if start<0 or seconds<=0:raise ValueError("Extrait invalide")
    cmd=['ffmpeg','-v','error','-ss',str(start),'-i',str(file),'-t',str(seconds),'-vn',
         '-ac',str(channels),'-ar',str(sr),'-f','f32le','-']
    y=np.frombuffer(sp.check_output(cmd),'<f4').reshape(-1,channels)
    if len(y)<round(sr*seconds)-.01*sr: raise ValueError(f'Extrait incomplet, {len(y)/sr:.3f} s disponibles')
    return np.pad(y,((0,max(0,round(sr*seconds)-len(y))),(0,0)))[:round(sr*seconds)]

def find_beats(file,start,seconds):
    sr=24000; hop=240
    y=audio(file,start,seconds,sr,1).ravel()
    f,t,X=signal.stft(y,sr,nperseg=1536,noverlap=1536-hop)
    spec=np.log1p(150*np.abs(X))
    novelty=np.maximum(0,np.diff(spec,axis=1,prepend=spec[:,:1]))
    def peaks(envelope):
        base=ndimage.median_filter(envelope,size=41)
        gate=base+max(1e-6,np.std(envelope)*.75)
        return signal.find_peaks(envelope,height=gate,distance=14)[0]
    energy=novelty.mean(0)
    bass=novelty[(f>=30)&(f<=150)].mean(0)
    hits=peaks(energy); kicks=peaks(bass)
    centered=energy-energy.mean()
    corr=signal.correlate(centered,centered,method='fft')[len(centered)-1:]
    bpm=None; beats=[]; engine="scipy"
    if len(hits)>=4 and len(corr)>100:
        lag=33+int(np.argmax(corr[33:101]))
        if corr[lag]>.12*corr[0]:
            bpm=round(6000/lag,2)
            phase=max(range(lag),key=lambda j:energy[j::lag].sum())
            beats=list(range(phase,len(energy),lag))
        try:
            import librosa
            estimate,grid=librosa.beat.beat_track(y=y,sr=sr,hop_length=hop)
            if len(grid)>=3:
                bpm=round(float(np.ravel(estimate)[0]),2)
                beats=grid;engine="librosa"
        except (ImportError,AttributeError,RuntimeError,ValueError):pass
    def times(indices):return [round(float(t[i]),3) for i in indices if i<len(t) and t[i]<seconds]
    sections=peaks(np.abs(np.gradient(ndimage.gaussian_filter1d(spec.mean(0),35))))
    anchors=[]
    for ref in [1.62,5.96,8.17,10.64,12.7,14.63,17,19.35,21.5,23.95,25.91,27.36,29.2]:
        expected=ref*seconds/(3604/120)
        candidates=[i for i in hits if abs(t[i]-expected)<min(.19,seconds*.012) and .04<t[i]<seconds-.04]
        if candidates:
            idx=max(candidates,key=lambda i:energy[i]/(1+8*abs(t[i]-expected)))
            if not anchors or t[idx]>anchors[-1][0]:anchors.append([round(float(t[idx]),3),ref])
    return dict(engine=engine,bpm=bpm,beats=times(beats),onsets=times(hits),low_attacks=times(kicks),
                energy_changes=times(sections),suggested_sync=anchors,source_start=start,seconds=seconds)

def synth(events,n):
    buf=np.zeros((n,2))
    rng=np.random.default_rng(42)
    for e in events:
        pos=round(e['at']*SR); m=round(e['length']*SR)
        if pos<0 or pos>=n or m<2:raise ValueError(e)
        x=np.arange(m)/SR; p=np.arange(m)/(m-1)
        noise=rng.normal(size=m)
        kind=e['kind']
        if kind in ('whoosh','riser'):
            y=signal.sosfilt(signal.butter(2,[380,6600],fs=SR,btype='bandpass',output='sos'),noise)
            if kind=='riser':y=(y*.4+signal.chirp(x,160,x[-1],1050,'logarithmic'))*p**2
            else:y*=np.sin(np.pi*p)**2
        elif kind=='impact':
            y=np.sin(2*np.pi*(54*x+2.9*(1-np.exp(-65*x))))*np.exp(-5*p)+.22*noise*np.exp(-42*p)
        elif kind=='sub':y=np.sin(2*np.pi*52*x)*np.exp(-4*p)
        elif kind=='ui':y=(np.sin(2*np.pi*830*x)+.38*np.sin(2*np.pi*1245*x))*np.exp(-6*p)
        else:raise ValueError(kind)
        y*=np.clip(x/.002,0,1)*np.clip((x[-1]-x)/.014,0,1)
        y*=10**(float(e["db"])/20)/max(np.abs(y).max(),1e-8)
        pan=e.get('pan',0)
        angle=(1+np.clip(np.linspace(*pan,m) if isinstance(pan,list) else np.full(m,pan),-1,1))*np.pi/4
        size=min(m,n-pos)
        buf[pos:pos+size]+=(y[:,None]*np.column_stack([np.cos(angle),np.sin(angle)]))[:size]
    return buf

def compress(x):
    # Three complementary bands, linked stereo RMS detector with soft gain smoothing.
    def low(hz):return signal.sosfiltfilt(signal.butter(2,hz,fs=SR,output='sos'),x,axis=0)
    l,h=low(160),low(3400)
    out=np.zeros_like(x)
    for band,threshold,ratio in [(l,-18,1.8),(h-l,-17,1.5),(x-h,-22,1.45)]:
        env=ndimage.uniform_filter1d(np.mean(band**2,axis=1),int(.035*SR))
        level=10*np.log10(np.maximum(1e-10,env))
        reduction=ndimage.uniform_filter1d(np.maximum(level-threshold,0)*(1-1/ratio),int(.06*SR))
        out+=band*10**(-reduction[:,None]/20)
    return out

def write(file,y):
    sp.run(['ffmpeg','-v','error','-n','-f','f32le','-ar',str(SR),'-ac','2','-i','-',
        '-c:a','pcm_f32le',str(file)],input=y.astype('<f4').tobytes(),check=True)

def loudness(file):
    report=sp.run(['ffmpeg','-nostats','-hide_banner','-i',str(file),'-vn','-af',
        'loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json','-f','null','-'],capture_output=True,check=True)
    stats=json.loads(re.findall(r'\{[^{}]*\}',report.stderr.decode(errors='replace'))[-1])
    return {k:stats[k] for k in ('input_i','input_tp','input_lra','input_thresh')}

def mix(cfg,out):
    obj=json.loads(cfg.read_text())
    seconds=obj['duration']; n=round(SR*seconds)
    fx=synth(obj['events'],n)
    write(out/'sfx.wav',fx)
    if obj.get('music'):
        song=audio(cfg.parent/obj['music'],obj.get('start',0),seconds)
        y=song*10**(obj.get('music_db',0)/20)+fx
    else:y=fx
    if obj.get('compress'):y=compress(y)
    write(out/'premix.wav',y)
    before=loudness(out/'premix.wav')
    # Constant gain keeps transients and never chases the LUFS target above the peak ceiling.
    gain=min(-1.6-float(before['input_tp']),obj.get('lufs',-14)-float(before['input_i']),12)
    write(out/'mix.wav',y*10**(gain/20))
    return dict(before=before,gain_db=gain,after=loudness(out/'mix.wav'))

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('mode',choices=['beats','mix']);p.add_argument('file',type=Path);p.add_argument('out',type=Path)
    p.add_argument('--start',type=float,default=0);p.add_argument('--seconds',type=float,default=30)
    a=p.parse_args()
    a.out.mkdir(parents=True,exist_ok=False)
    data=find_beats(a.file,a.start,a.seconds) if a.mode=='beats' else mix(a.file,a.out)
    (a.out/(a.mode+'.json')).write_text(json.dumps(data,indent=2))
    print(a.out)
