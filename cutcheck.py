"""muse-cutcheck: local portrait editing and review, Python 3.10+ and FFmpeg."""
import argparse, hashlib, html, json, re, shutil, subprocess, sys
from fractions import Fraction
from pathlib import Path


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def digest(p):
    h = hashlib.sha256()
    with p.open("rb") as f:
        for block in iter(lambda: f.read(262144), b""):
            h.update(block)
    return h.hexdigest()


def write(p, data):
    with p.open("x", encoding="utf8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2, allow_nan=False)


def read(p):
    return json.loads(p.read_text("utf-8-sig"))


def run(*args, cwd=None):
    p = subprocess.run(list(map(str, args)), cwd=cwd, stdin=subprocess.DEVNULL,
                       capture_output=True, encoding="utf8", errors="replace")
    require(not p.returncode, p.stderr[-1000:] or "Command failed")
    return p.stdout, p.stderr


def tools():
    for name in ("ffmpeg", "ffprobe"):
        require(shutil.which(name), name + " missing")
        print(run(name, "-version")[0].splitlines()[0])
    require("libx264" in run("ffmpeg", "-hide_banner", "-encoders")[0], "libx264 missing")
    filters = run("ffmpeg", "-hide_banner", "-filters")[0]
    for name in ("freezedetect", "silencedetect", "ebur128", "blackdetect"):
        require(name in filters, name + " missing")
    print("Subtitles:", "subtitles" in filters)


FF = ["ffmpeg", "-nostdin", "-n", "-hide_banner", "-nostats", "-filter_threads", "1",
      "-filter_complex_threads", "1"]


def probe(path):
    data = json.loads(run("ffprobe", "-v", "error", "-protocol_whitelist", "file,pipe",
                          "-show_streams", "-show_format", "-of", "json", path)[0])
    streams = data["streams"]
    return {t: next((s for s in streams if s["codec_type"] == t), None)
            for t in ["video", "audio"]} | {"seconds": float(data["format"]["duration"])}


def clock(t):
    s, ms = divmod(round(t * 1000), 1000)
    m, s = divmod(s, 60)
    return f"{m//60:02d}:{m%60:02d}:{s:02d},{ms:03d}"


STILLS = {".jpg", ".jpeg", ".png", ".webp"}


def faststart(path):
    size = path.stat().st_size
    with path.open("rb") as f:
        while f.tell()+8 <= size:
            pos = f.tell()
            length = int.from_bytes(f.read(4),"big")
            atom = f.read(4)
            if length == 1:
                length = int.from_bytes(f.read(8),"big")
            if length < 8 or pos+length > size:
                return False
            if atom in (b"moov",b"mdat"):
                return atom == b"moov"
            f.seek(pos+length)
    return False


def preflight(path):
    root = path.parent.resolve()
    data = read(path)
    shots = data["shots"]
    require(1 <= len(shots) <= 150, "Expected 1..150 shots")
    fps = int(data["fps"])
    require(fps in (24, 25, 30, 50, 60), "Unsupported fps")
    files = {}
    frames = 0
    cues, cuts = [], []

    def source(name):
        p = (root / name).resolve()
        require(not Path(name).is_absolute() and ".." not in Path(name).parts and
                p.is_relative_to(root) and p.is_file() and
                p.suffix.lower() in STILLS | {".mp4", ".mov", ".mkv", ".wav", ".m4a", ".mp3"},
                "Use local media copies from the project")
        if name not in files:
            files[name] = digest(p)
        return p

    for i, s in enumerate(shots):
        p = source(s["video"])
        still = p.suffix.lower() in STILLS
        v = None if still else probe(p)
        require(still or (v["video"] and Fraction(v["video"]["avg_frame_rate"]) == fps),
                f"Shot {i+1}: source fps mismatch")
        n, start = s["frames"], s.get("start", 0)
        require(type(n) is int and type(start) is int and n > 0 and start >= 0 and
                ((still and start == 0) or (not still and (start+n) <= float(v["video"].get("duration", v["seconds"]))*fps+.1)),
                f"Shot {i+1}: invalid source range")
        if s.get("voice"):
            a = probe(source(s["voice"]))
            require(a["audio"] and 0 < a["seconds"] <= n/fps + .001, "Voice would be cut")
        else:
            require(not still and v["audio"], "Provide voice or embedded audio")
        if frames:
            cuts.append(frames / fps)
        end = 0
        for x, y, t in s.get("captions", []):
            require(type(x) is int and type(y) is int and end <= x < y <= n,
                    "Caption overlap or out of range")
            require(isinstance(t, str) and t.strip() and len(t.splitlines()) <= 2 and
                    not re.search(r"[{}<>\\\r\x00]|\n\n", t), "Use plain captions only")
            cues.append(((frames+x)/fps, (frames+y)/fps, t.strip()))
            end = y
        frames += n
    require(frames <= fps * 600, "Max 10 minutes")
    return data, files, frames, cues, cuts


def audit(path, out, expected=None):
    info = probe(path)
    v, a = info["video"], info["audio"]
    require(v and a, "Video and audio required")
    fps = Fraction(v["avg_frame_rate"])
    issues, notes = [], []
    if (v["width"], v["height"]) not in [(540,960),(1080,1920)]:
        issues.append("portrait size")
    if v["codec_name"] != "h264" or a["codec_name"] != "aac" or v["pix_fmt"] != "yuv420p":
        issues.append("codec")
    encoding=dict(profile=v.get("profile"),pix_fmt=v["pix_fmt"],audio=a.get("profile"),sample_rate=a.get("sample_rate"),faststart=faststart(path))
    if (encoding["profile"]!="High" or encoding["audio"]!="LC" or encoding["sample_rate"]!="48000" or not encoding["faststart"]):
        issues.append("profile, sample rate or faststart")
    if expected and (int(v.get("nb_frames", -1)) != expected[0] or fps != expected[1]
                     or v["width"] != expected[2]):
        issues.append("frame count, rate or scale")
    if abs(float(v.get("duration",0)) - float(a.get("duration",0))) > .08:
        issues.append("A/V duration")
    _, log = run(*FF, "-xerror", "-threads", 2, "-protocol_whitelist", "file,pipe",
                 "-i", path, "-vf", "blackdetect=d=0.25:pix_th=0.06,freezedetect=n=-48dB:d=1",
                 "-af", "silencedetect=n=-50dB:d=1,ebur128=peak=true:framelog=verbose",
                 "-f", "null", "-")
    for label in ("black_start", "freeze_start", "silence_start"):
        for t in re.findall(label + r"[:=]\s*([0-9.]+)", log):
            notes.append(f"{label} {t}s")
    levels = {}
    for name, key in [("LUFS","I"), ("dBTP","Peak")]:
        matches = re.findall(r"\b" + key + r":\s*(-?[\d.]+|-inf)\s+", log)
        require(matches, "Unable to measure " + name)
        levels[name] = None if matches[-1] == "-inf" else float(matches[-1])
    if levels["dBTP"] is None or levels["dBTP"] > -1:
        issues.append("true peak or silent audio")
    if levels["LUFS"] is None or levels["LUFS"] < -40:
        issues.append("very low audio")
    r = dict(sha256=digest(path), size=[v["width"],v["height"]], fps=str(fps),
             seconds=info["seconds"], encoding=encoding, levels=levels, errors=issues, review=notes,
             status="HOLD" if issues else "REVIEW", publish=False)
    write(out/"audit.json", r)
    print(json.dumps(r, ensure_ascii=False))
    return r


def build(project, out, approved=None):
    d, files, frames, cues, cuts = preflight(project)
    fps = d["fps"]
    lock = {"project": digest(project), "files":files}
    if approved:
        require(read(approved/"lock.json") == lock, "Project or media changed")
        r = read(approved/"audit.json")
        require(not r["errors"] and r["size"] == [540,960] and
                r["sha256"] == digest(approved/"master.mp4"), "Preview blocked or changed")
    out.mkdir(parents=True)
    write(out/"lock.json",lock)
    w = 1080 if approved else 540
    h = w*16//9
    paths = []
    for i,s in enumerate(d["shots"]):
        args = [*FF,"-loglevel","error","-threads",2,"-protocol_whitelist","file,pipe",
                "-ss", s.get("start",0)/fps,"-i",project.parent/s["video"]]
        scale=f"scale={w}:{h}:force_original_aspect_ratio=decrease:force_divisible_by=2,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2,setsar=1"
        if Path(s["video"]).suffix.lower() in STILLS:
            args = [*args[:-4],"-i",project.parent/s["video"]]
            scale=(f"scale={2*w}:{2*h}:force_original_aspect_ratio=decrease:force_divisible_by=2,"
                   f"pad={2*w}:{2*h}:(ow-iw)/2:(oh-ih)/2,setsar=1,"
                   f"zoompan=z='1+0.045*on/{s['frames']}':x='iw/2-iw/zoom/2':"
                   f"y='ih/2-ih/zoom/2':d={s['frames']}:s={w}x{h}:fps={fps}")
        if s.get("voice"):
            args += ["-protocol_whitelist","file,pipe","-i",project.parent/s["voice"]]
        name = f"part{i:03}.mkv"
        paths.append("file " + name)
        run(*args, "-map","0:v:0","-map","1:a:0" if s.get("voice") else "0:a:0",
            "-vf",scale,
            "-af","aresample=48000,apad","-t",s["frames"]/fps,"-r",fps,
            "-c:v","libx264","-threads",2,"-pix_fmt","yuv420p","-crf",14,"-preset","veryfast",
            "-ac",2,"-c:a","pcm_s16le",name,cwd=out)
    (out/"parts.txt").write_text("\n".join(paths)+"\n","ascii")
    (out/"master.srt").write_text("".join(
        f"{i}\n{clock(x)} --> {clock(y)}\n{t}\n\n" for i,(x,y,t) in enumerate(cues,1)), "utf8")
    vf=[]
    if cues and d.get("burn",False):
        font = d["font"]
        require(re.fullmatch(r"[\w -]{1,60}",font),"Invalid font")
        vf=["-vf",f"subtitles=master.srt:force_style='FontName={font},FontSize=14,MarginV=45,Outline=1,Alignment=2'"]
    gain=float(d.get("gain_db",0))
    require(-30 <= gain <= 12, "Gain outside -30..12")
    run(*FF,"-loglevel","error","-f","concat","-safe",1,"-i","parts.txt",*vf,
        "-af",f"volume={gain}dB","-c:v","libx264","-threads",2,"-preset","veryfast",
        "-profile:v","high","-ar",48000,"-profile:a","aac_low","-crf",16 if approved else 20,"-pix_fmt","yuv420p","-c:a","aac","-b:a","192k",
        "-movflags","+faststart","master.mp4",cwd=out)
    require(preflight(project)[1] == files and digest(project)==lock["project"], "Inputs changed")
    r = audit(out/"master.mp4",out,(frames,fps,w))
    review(out,cuts,fps,r)
    return r


def review(out,cuts,fps,r):
    cards = []
    for i,t in enumerate(cuts):
        images = []
        for j,sec in enumerate([max(0,t-1/fps),t]):
            name=f"cut{i:03}_{j}.jpg"
            run(*FF,"-loglevel","error","-ss",f"{sec:.8f}","-i","master.mp4","-frames:v",1,
                "-vf","scale=216:-2",name,cwd=out)
            require((out/name).exists(),"Missing cut frame")
            images.append(f'<img src="{name}" alt="{sec:.3f}s">')
        cards.append(f'<section><button data-at="{max(0,t-.7):.3f}">{t:.3f}s ▶</button><br>'+''.join(images)+'</section>')
    page = """<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1">
<title>muse-cutcheck</title><style>body{background:#12191d;color:#e1f4ed;font:16px system-ui;margin:4vw}
video{max-height:62vh;max-width:96%}section{display:inline-block;margin:10px 12px 0 0}
img{max-width:44vw}button{padding:10px;background:#adf4cd;border:0;border-radius:6px}
pre{white-space:pre-wrap;overflow-wrap:anywhere}</style><h1>muse-cutcheck · Review</h1>
<video controls src="master.mp4" id="movie"></video><pre>""" + html.escape(json.dumps(r,indent=2)) + "</pre>"
    page += ''.join(cards) + """<script>const v=document.querySelector('video');
document.querySelectorAll('button').forEach(b=>b.onclick=()=>{v.currentTime=+b.dataset.at;v.play()})</script>"""
    (out/"review.html").write_text(page,"utf8")


def main():
    p=argparse.ArgumentParser()
    p.add_argument("mode",choices=["check","preview","final","audit"])
    p.add_argument("source",nargs="?",type=Path)
    p.add_argument("out",nargs="?",type=Path)
    p.add_argument("--reviewed",type=Path)
    a=p.parse_args()
    if a.mode=="check":
        tools()
        return 0
    require(a.source and a.out, "Source and fresh output directory required")
    path=a.source.resolve(strict=True)
    out=a.out.resolve()
    require(not out.exists(),"Output already exists")
    if a.mode=="audit":
        out.mkdir(parents=True)
        r=audit(path,out)
    else:
        require(bool(a.reviewed)==(a.mode=="final"),"Use --reviewed PREVIEW only for final")
        r=build(path,out,a.reviewed)
    return 2 if r["errors"] else 0


if __name__=="__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError, KeyError, TypeError, IndexError, ZeroDivisionError) as exc:
        print("HOLD:",exc,file=sys.stderr)
        sys.exit(2)
