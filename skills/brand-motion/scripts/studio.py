"""Planche, rendu et contrôle vidéo du film vertical. Python 3.10+."""
import argparse
import ctypes as ct
import json
import subprocess as sp
import sys
import tempfile
from pathlib import Path
from PIL import Image, ImageDraw
import numpy as np
import scene, motion, continuous

PRESETS = {"draft": (270, 24), "social": (1080, 60), "hdr": (2160, 120), "shorts": (2160, 60), "reels": (1080, 60), "prores": (2160, 60)}
END = 3604/120
KEYS = [.64, 2.26, 3.62, 5.84, 6.96, 8.86, 10.23, 12, 13.23, 15.58,
        17.87, 19.03, 20.86, 22.72, 25.22, 26.77, 28.36, 29.92]


def probe(file):
    return json.loads(sp.check_output(["ffprobe", "-v", "error", "-show_format",
                  "-show_streams", "-of", "json", str(file)]))


def prepare(args):
    cfg = json.loads(args.brief.read_text())
    seconds = float(cfg["duration"])
    if seconds < 1:
        raise ValueError("Durée attendue en secondes")
    audio = cfg.get("music")
    if not audio:
        raise ValueError("Demander le morceau et son passage avant de commencer.")
    sound = []
    if audio != "silence":
        path = args.brief.resolve().parent / audio
        meta = probe(path)
        stream = next((v for v in meta["streams"] if v["codec_type"] == "audio"), None)
        if not stream:
            raise ValueError("Aucune piste audio")
        length = float(stream.get("duration") or meta["format"]["duration"])
        start = float(cfg.get("start", 0))
        if start < 0 or start + seconds > length + .01:
            raise ValueError(f"Extrait trop court ou départ invalide. Durée disponible {length:.3f} s")
        sound = ["-ss", str(start), "-i", str(path)]
    # [seconde du nouveau montage, seconde du film de référence]
    pairs = np.array([[0, 0], *cfg.get("sync", []), [seconds, END]], dtype=float)
    if pairs.shape[1] != 2 or not np.all(np.diff(pairs, axis=0) > 0):
        raise ValueError("Repères sync strictement croissants entre début et fin")
    return seconds, sound, pairs.T


def render(t, sync):
    if scene.cfg.get("score"):
        return motion.apply(continuous.draw(t), t)
    ref = np.interp(t, *sync)
    clock = ref*1.1965 if ref < 5.7 else min(31.13, ref+1.1285)
    return motion.apply(scene.frame(clock),t)


def contact(out, sync):
    page = Image.new("RGB", (1080, 1032), "#101114")
    draw = ImageDraw.Draw(page)
    for n, ref in enumerate(KEYS):
        t = np.interp(ref, sync[1], sync[0])
        frame = render(t, sync)
        rgb = Image.frombytes("RGB", (540,960), bytes(frame.get_data()), "raw", "BGRX")
        x, y = 180*(n%6), 344*(n//6)
        page.paste(rgb.resize((180,320), Image.Resampling.LANCZOS), (x,y))
        draw.text((x+7,y+325), f"{t:05.2f} s", fill="white")
    page.save(out, quality=94)


def make_pq(folder, w, h):
    src = Path(__file__).with_name("pq.cpp")
    lib = Path(folder)/"pq.so"
    sp.run(["g++","-std=c++17","-O3","-shared","-fPIC",str(src),"-o",str(lib)],check=True)
    obj = ct.CDLL(str(lib))
    obj.init.restype = obj.convert.restype = None
    obj.init()
    obj.convert.argtypes = [ct.c_void_p,ct.c_void_p,ct.c_int,ct.c_int]
    buf = bytearray(w*h*3)
    def pq(data):
        obj.convert(ct.addressof(ct.c_char.from_buffer(data)),
                    ct.addressof(ct.c_char.from_buffer(buf)), w, h)
        return buf
    return pq


def movie(args, folder, seconds, sound, sync):
    w, fps = PRESETS[args.preset]
    h = w*16//9
    hdr = args.preset == "hdr"
    pro = args.preset == "prores"
    n = round(seconds*fps)
    if args.test_frames:
        n = min(args.test_frames, n)
    dst = args.output.resolve()
    process = make_pq(folder,w,h) if hdr else lambda buffer: buffer
    cmd = ["ffmpeg", "-nostdin", "-v", "error", "-n", "-f", "rawvideo", "-s", f"{w}x{h}",
           "-framerate", str(fps), "-pix_fmt", "yuv420p10le" if hdr else "bgra", "-i", "pipe:0",
           *sound, "-map", "0:v:0"]
    if pro and sound:
        cmd += ["-map","1:a:0","-c:a","pcm_s24le","-ac","2","-ar","48000"]
    elif sound:
        cmd += ["-map","1:a:0","-c:a","aac","-ac","2","-ar","48000","-b:a","320k"]
    if hdr:
        params = ("pools=6:frame-threads=3:rc-lookahead=7:bframes=3:keyint=240:hdr10=1:"
                  "colorprim=bt2020:transfer=smpte2084:colormatrix=bt2020nc:range=limited:"
                  "repeat-headers=1:master-display=G(8500,39850)B(6550,2300)R(35400,14600)"
                  "WP(15635,16450)L(10000000,1):vbv-maxrate=200000:vbv-bufsize=200000:"
                  "level-idc=5.2:high-tier=1:aq-mode=0:cutree=0:log-level=error")
        cmd += ["-c:v","libx265","-preset","ultrafast","-crf","5","-x265-params",params,
                "-tag:v","hvc1","-colorspace","bt2020nc","-color_primaries","bt2020",
                "-color_trc","smpte2084"]
    elif pro:
        cmd += ["-vf","scale=out_color_matrix=bt709:out_range=tv,format=yuv422p10le,setparams=range=limited:color_primaries=bt709:color_trc=bt709:colorspace=bt709",
                "-c:v","prores_ks","-profile:v","3","-pix_fmt","yuv422p10le","-vendor","apl0","-threads","4",
                "-colorspace","bt709","-color_primaries","bt709","-color_trc","bt709"]
    else:
        cmd += ["-vf","scale=out_color_matrix=bt709:out_range=tv,format=yuv420p,setparams=range=limited:color_primaries=bt709:color_trc=bt709:colorspace=bt709",
                "-c:v","libx264","-preset","veryfast","-crf","14","-g",str(fps*2),
                "-colorspace","bt709","-color_primaries","bt709","-color_trc","bt709"]
    cmd += ["-t",str(n/fps),"-movflags","+faststart","-video_track_timescale","120000",str(dst)]
    with sp.Popen(cmd, stdin=sp.PIPE) as encoder:
        for i in range(n):
            surface = motion.shutter(lambda t:render(t,sync),i/fps,fps,seconds)
            encoder.stdin.write(process(surface.get_data()))
            if i%fps == 0:
                print(f"{i}/{n}", flush=True)
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError("Échec du rendu FFmpeg")
    tracks = probe(dst)["streams"]
    v = tracks[0]
    checks = {"width":w,"height":h,"avg_frame_rate":f"{fps}/1","nb_frames":str(n),
              "codec_name":"hevc" if hdr else "h264","pix_fmt":"yuv420p10le" if hdr else "yuv420p",
              "color_transfer":"smpte2084" if hdr else "bt709",
              "color_primaries":"bt2020" if hdr else "bt709",
              "color_space":"bt2020nc" if hdr else "bt709"}
    if pro: checks.update(codec_name="prores",pix_fmt="yuv422p10le")
    for k,value in checks.items():
        if v.get(k) != value:
            raise ValueError(f"{k} attendu {value}, obtenu {v.get(k)}")
    if sound:
        a = next(s for s in tracks if s["codec_type"] == "audio")
        if abs(float(a["duration"])-n/fps) > .05:
            raise ValueError("Vérifier la durée de la piste audio")
    print(dst.name, checks)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("brief",type=Path)
    p.add_argument("output",type=Path)
    p.add_argument("--preset",choices=[*PRESETS,"board"],default="board")
    p.add_argument("--test-frames",type=int,help="Limiter un encodage de contrôle aux N premières images")
    p.add_argument("--mute",action="store_true",help="Exporter sans piste après le choix musical")
    args = p.parse_args()
    if args.preset=="prores" and args.output.suffix.lower()!=".mov":p.error("Choisir .mov pour ProRes")
    if args.output.exists() or (args.test_frames is not None and args.test_frames < 1):
        p.error("Utiliser une nouvelle destination et un nombre d’images positif")
    if sys.byteorder != "little":
        p.error("Le moteur requiert une architecture little-endian")
    seconds, sound, sync = prepare(args)
    cfg=json.loads(args.brief.read_text())
    if cfg.get("rhythm") and not cfg.get("score"):
        raise ValueError("Préparer le brief avec score.py puis rendre ready.json")
    if cfg.get("score") and (cfg["score"]["rhythm"]!=cfg["rhythm"] or cfg["score"]["duration"]!=seconds):
        raise ValueError("Recalculer la partition après changement de rythme ou de durée")
    if args.mute:sound=[]
    scene.load(args.brief, 540 if args.preset=="board" else PRESETS[args.preset][0])
    args.output.parent.mkdir(exist_ok=True,parents=True)
    if args.preset == "board":
        contact(args.output,sync)
    else:
        with tempfile.TemporaryDirectory() as folder:
            movie(args, folder, seconds, sound, sync)
