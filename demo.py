"""Create two original motion studies and compare two real preview audits."""
import json
import math
from pathlib import Path
import random
import subprocess
import sys

from PIL import Image, ImageDraw


def landscape(n, night):
    sky, sun, far, near = (("#142253", "#a3ffda", "#31639a", "#163857")
                           if night else ("#fd8156", "#fff1ac", "#bd4351", "#642450"))
    image = Image.new("RGB", (540, 960), sky)
    pen = ImageDraw.Draw(image)
    if night:
        stars = random.Random(9)
        for _ in range(70):
            x, y = stars.randrange(540), stars.randrange(490)
            pen.ellipse((x, y, x+3, y+3), fill="#d1f5ff")
    x = 270 + (1 if night else -1) * (n-24)*2
    y = 306 + (48-n if night else n)*2
    pen.ellipse((x-155, y-155, x+155, y+155), fill=sun)
    if night:
        pen.ellipse((x-75, y-193, x+185, y+67), fill=sky)
    for layer, color in enumerate((far, near)):
        ridge = [(i, 514 + layer*94 + 86*math.sin((i+n*(layer+1)*2)/105+layer*4)
                  + 15*math.sin((i+n*(layer+1)*2)/29)) for i in range(0, 541, 3)]
        pen.polygon([(0, 960), *ridge, (540, 960)], fill=color)
    pen.rectangle((0, 700, 540, 960), fill=far)
    for i in range(18):
        z = 704 + (i*15+n*2) % 270
        w = 12 + (z-700)*.35
        cx = x + 29*math.sin(i*12+n/5)
        pen.rounded_rectangle((cx-w, z, cx+w, z+5), 2, fill=sun)
    return image


def source(path, night):
    # Non-musical noise keeps the audio meter active during the picture dropout.
    cmd = ["ffmpeg", "-v", "error", "-n", "-f", "rawvideo", "-pix_fmt", "rgb24",
           "-s", "540x960", "-r", "24", "-i", "pipe:0", "-f", "lavfi", "-i",
           "anoisesrc=color=pink:sample_rate=48000:amplitude=0.16:seed=42",
           "-shortest", "-c:a", "aac", "-c:v", "libx264", "-threads", "2",
           "-pix_fmt", "yuv420p", str(path)]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as proc:
        for n in range(-12 if night else 0, 48):
            frame = Image.new("RGB", (540, 960)) if n < 0 else landscape(n, night)
            proc.stdin.write(frame.tobytes())
        proc.stdin.close()
    if proc.returncode:
        raise SystemExit("Source generation failed")


def main(root):
    root.mkdir()
    source(root / "day.mp4", False)
    source(root / "night.mp4", True)
    for label, start in (("before", 0), ("after", 12)):
        manifest = root / (label + ".json")
        manifest.write_text(json.dumps({"fps": 24, "shots": [
            {"video": "day.mp4", "start": 0, "frames": 48},
            {"video": "night.mp4", "start": start, "frames": 48}
        ]}, indent=2), encoding="utf8")
        out = root / label
        subprocess.run([sys.executable, "-I", "-B", str(Path(__file__).with_name("cutcheck.py")),
                        "preview", manifest, out], check=True)
        report = json.loads((out / "audit.json").read_text(encoding="utf8"))
        flags = report["review"]
        if (start == 0 and not any(float(f.split()[1][:-1]) == 2 for f in flags
                                   if f.startswith("black_start "))) or (start and flags):
            raise SystemExit(f"Unexpected {label} audit: {flags}")
        print(label, flags, out / "review.html")


if __name__ == "__main__":
    main(Path(sys.argv[1] if len(sys.argv) > 1 else "demo-run"))
