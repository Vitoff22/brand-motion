"""Spectral cues, excerpt ranking and stereo design. No model or network."""
import hashlib
import subprocess as sp
import numpy as np
from scipy import ndimage, signal
from sound import SR, audio, synth, write, compress, loudness

KINDS = "kick snare hat".split()

def scan(path, duration, start, rhythm):
    # 10ms grid. Inspect the entire song only when selection is delegated.
    rate = 16000
    cmd = ["ffmpeg", "-v", "error"]
    if start != "auto":
        cmd += ["-ss", str(start)]
    cmd += ["-i", str(path)]
    if start != "auto":
        cmd += ["-t", str(duration)]
    cmd += ["-vn","-ac","1","-ar",str(rate),"-f","f32le","-"]
    samples = np.frombuffer(sp.check_output(cmd), "<f4")
    size = round(duration*100)
    if len(samples) < round(duration*rate)-160:
        raise ValueError("Morceau trop court pour cet extrait")
    # Chunk the spectrum to keep memory bounded.
    groups = []
    for pos in range(0,len(samples),rate*20):
        block = samples[pos:pos+rate*20]
        n = len(block)//160
        if n == 0:
            continue
        f, _, x = signal.stft(np.pad(block,(0,640)),rate,nperseg=640,noverlap=480)
        mag = np.abs(x[:,:n])
        groups.append(np.stack([np.sqrt((mag[(f>=lo)&(f<hi)]**2).sum(0))
                                for lo,hi in [(25,160),(160,3800),(3800,7900)]]))
    bands = np.concatenate(groups,axis=1)
    level = np.linalg.norm(bands,axis=0)
    def unit(v):
        return np.clip(v/max(1e-6,np.percentile(v,98)),0.,1.)
    power = unit(ndimage.gaussian_filter1d(level,12))
    delta = np.maximum(0,np.diff(bands,axis=1,prepend=bands[:,:1]))
    strength = unit(delta.sum(0))
    locs = signal.find_peaks(strength,height=.22,distance=11,prominence=.18)[0]
    smooth = ndimage.gaussian_filter1d(power,42)
    change = np.gradient(smooth)*100
    cuts = signal.find_peaks(abs(change),distance=100,prominence=.075)[0]
    choices = []
    def mean(v):
        x = np.r_[0,np.cumsum(v,dtype=float)]
        return (x[size:]-x[:-size])/size
    if start=="auto" and len(power)>=size:
        energy = mean(power)
        target = dict(tranquille=.35,normal=.61,dynamique=.85)[rhythm]
        rank = (1-abs(energy-target) + .32*mean(abs(change)) +
                .22*mean(strength) + .12*strength[:len(energy)] -
                .5*mean((power<.04).astype(float)) - .08*power[size-1:])
        for i in np.argsort(-rank):
            if all(abs(float(i)/100-u["start"])>=duration*.55 for u in choices):
                choices.append(dict(start=float(i)/100,energy=round(float(energy[i]),3),
                                    score=round(float(rank[i]),3)))
                if len(choices)==3:
                    break
    offset = round(choices[0]["start"]*100) if choices else 0
    span = slice(offset,offset+size)
    e = strength[span]
    c = signal.correlate(e-e.mean(),e-e.mean(),method="fft")[len(e)-1:]
    lag = int(33+np.argmax(c[33:101]))
    bpm = round(6000/lag,2) if c[lag]>.12*max(c[0],1e-6) else None
    if bpm and bpm<82 and rhythm=="dynamique" and np.count_nonzero((locs>=offset)&(locs<offset+size))>duration*1.65:
        bpm*=2  # Resolve half-time ambiguity for dense cuts.
    events = []
    for i in locs:
        if offset<=i<offset+size:
            k = int(np.argmax(delta[:,i]*[1,1.05,1.8]))
            events.append([float(i-offset)/100,KINDS[k],round(float(strength[i]),3)])
    sections = []
    for i in sorted(set([offset,*cuts])):
        if offset<=i<offset+size:
            kind = ("silence" if power[i]<.055 else "drop" if change[i]>.27
                    else "break" if change[i]<-.19 else "rise" if change[i]>.04 else "hold")
            sections.append([float(i-offset)/100,kind])
    return dict(start=offset/100 if start=="auto" else start,candidates=choices,bpm=bpm,
                sections=sections,hits=events,energy=np.round(power[span][::10],3).tolist(),
                bass=np.round(unit(ndimage.gaussian_filter1d(bands[0],5))[span][::5],3).tolist())

# Additive and modal synthesis. Frequencies are ratios, not samples.
TONES = dict(glass=(1220,1.48,2.52),metal=(330,2.66,4.13),tap=(480,1.8),
             ping=(880,1.5),sonar=(720,1.01),confirm=(660,1.5),click=(1820,2),
             soft=(110,1.49),boom=(48,1.3),drone=(73,1.004,1.5),pulse=(240,2,4))
def design(events, n, seed):
    buf = np.zeros((n,2))
    rng = np.random.default_rng(seed)
    for e in events:
        kind, length = e["kind"],e["length"]
        if kind in ("impact","whoosh","riser","sub","ui"):
            buf += synth([e],n)
            continue
        pos = round(e["at"]*SR)
        m = min(n-pos,round(length*SR))
        if pos<0 or m<2:
            raise ValueError(e)
        x = np.arange(m)/SR
        p = np.linspace(0,1,m)
        noise = rng.normal(size=m)
        if kind in TONES:
            f,*ratios = TONES[kind]
            y = sum(np.sin(2*np.pi*f*r*x)/(j+1) for j,r in enumerate([1]+ratios))
            y *= np.exp(-p*(1 if kind=="drone" else 6))
            if kind in ("metal","click","boom"):
                y += .28*noise*np.exp(-42*p)
        elif kind=="signature":
            y = np.zeros(m)
            for i,ratio in enumerate([1,1.5,1.25+(seed%3)/12]):
                z = x-i*length*.19
                y += np.sin(2*np.pi*z*(300+seed%180)*ratio)*np.exp(-8*np.maximum(z,0))*(z>=0)
        elif kind=="water":
            y = sum(np.sin(2*np.pi*(f*x+420*x*x))*np.exp(-7*p) for f in (650,661,980))
        elif kind=="glitch":
            y = np.sign(np.sin(2*np.pi*x*(280+140*np.floor(p*7))))*(np.sin(90*x)>0)
        elif kind in ("paper","reverse","swoosh","sweep","suction"):
            hz = dict(paper=3000,reverse=560,swoosh=1100,sweep=1450,suction=300)[kind]
            y = signal.sosfilt(signal.butter(2,[hz*.45,hz*2],fs=SR,btype="bandpass",output="sos"),noise)
            if kind=="paper":
                y *= np.abs(np.sin(130*x))**6
            elif kind in ("reverse","suction"):
                y *= p**3
            else:
                y *= np.sin(np.pi*p)**2
            if kind in ("suction","sweep"):
                y += signal.chirp(x,800,length,95 if kind=="suction" else 2950)*p
        else:
            raise ValueError("Effet inconnu "+kind)
        y *= np.minimum(1,x/.002)*np.minimum(1,(x[-1]-x)/.012)
        y *= 10**(e["db"]/20)/max(1e-7,abs(y).max())
        pan = e.get("pan",0)
        angle = (1+np.clip(np.linspace(*pan,m) if isinstance(pan,list) else x*0+pan,-1,1))*np.pi/4
        buf[pos:pos+m] += y[:,None]*np.column_stack([np.cos(angle),np.sin(angle)])
    return buf

def stems(cfg, path, plan, score, folder):
    n = round(cfg["duration"]*SR)
    mode = cfg["audio_mode"]
    music = cfg["music"] not in ("silence","sfx")
    song = audio(path,score["start"],cfg["duration"]) if music else np.zeros((n,2))
    events = []
    if mode!="intact" and cfg["music"]!="silence":
        for i,step in enumerate(plan):
            kind = step["fx"]
            if kind in ("none",None):
                continue
            at = step["contact"]
            length = .58 if kind=="signature" else .28
            if kind in ("suction","swoosh","riser","reverse","whoosh","sweep"):
                length = max(.08,at-step["start"])
                at = step["start"]
            events.append(dict(kind=kind,at=at,length=length,db=cfg.get("fx_db",-18),
                               pan=[-.55,.55] if kind in ("swoosh","whoosh","sweep") else 0))
        events += cfg.get("effects",[])
    seed = int(hashlib.sha256(cfg["brand"].encode()).hexdigest()[:8],16)
    fx = design(events,n,seed)
    if music and events:
        # Protect busy speech frequencies with a linked, smoothed sidechain.
        mid = signal.sosfilt(signal.butter(2,[250,3600],fs=SR,btype="bandpass",output="sos"),song.mean(1))
        rms = np.sqrt(np.maximum(0,ndimage.uniform_filter1d(mid**2,4800)))
        fx *= np.clip(.95-2.8*rms,.28,1)[:,None]
    fx /= max(1,abs(fx).max()/.80)
    write(folder/"sfx.wav",fx)
    mix = song+fx
    if cfg.get("audio_loop") and music:
        # Match the end to the lead-in to frame zero. At song start, use a short
        # two-sided fade instead of inventing or reversing missing material.
        length=min(.12,float(score["start"]))
        if length>.01:
            lead=audio(path,score["start"]-length,length)
            fade=np.linspace(0,1,len(lead))[:,None]
            mix[-len(lead):]=mix[-len(lead):]*(1-fade)+fade*lead
        else:
            fade=np.linspace(0,1,960)[:,None]
            mix[:960]*=fade
            mix[-960:]*=1-fade
    if mode=="remix":
        if cfg.get("audio_loop"):
            # Wrap compressor lookahead and damp encoder boundary transients.
            pad=SR//4
            mix=compress(np.concatenate([mix[-pad:],mix,mix[:pad]]))[pad:-pad]
            edge=np.sin(np.linspace(0,np.pi/2,192))[:,None]**2
            mix[:len(edge)]*=edge
            mix[-len(edge):]*=edge[::-1]
        else:
            mix = compress(mix)
    if mode!="intact" and np.any(mix):
        write(folder/"meter.wav",mix)
        stats = loudness(folder/"meter.wav")
        gain = min(9,-14-float(stats["input_i"]),-1.8-float(stats["input_tp"]))
        mix *= 10**(gain/20)
        (folder/"meter.wav").unlink()
    write(folder/"mix.wav",mix)
