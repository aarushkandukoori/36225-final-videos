"""Turn a problem script (JSON) into a chalkboard video: board image per scene + Samantha voice.
Usage: python3 make_video.py scripts/p01.json [--check]   (--check = render frames only, no audio/video)
"""
import json, sys, os, subprocess, shutil
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

W, H, DPI = 12.8, 7.2, 100           # 1280x720
BG = "#ffffff"; OLD = "#222222"; NEW = "#1f5fbf"; ANS = "#1b7f3b"; TITLE = "#0b3d91"; NOTE = "#c2410c"
FS = 22; LINE_H = 0.085              # font size, line height (fraction of figure)
TOP = 0.86; BOTTOM = 0.04
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

def line_height(item):
    if isinstance(item, dict) and "matrix" in item:
        return LINE_H * 0.82 * (len(item["matrix"]) + (1 if item.get("cols") else 0)) + 0.02
    if isinstance(item, dict) and item.get("big"):
        return LINE_H * 1.35
    return LINE_H

def draw_item(fig, item, y, color):
    """Draw one board line with its top at y. Returns height used."""
    h = line_height(item)
    if isinstance(item, dict) and "matrix" in item:
        rows, cols, rlab = item["matrix"], item.get("cols"), item.get("rows")
        x0 = 0.08 + (0.0 if not item.get("label") else 0.0)
        if item.get("label"):
            fig.text(0.05, y - h / 2, item["label"], color=color, fontsize=FS, va="center")
            x0 = 0.05 + 0.012 * len(item["label"]) + 0.04
        cw = 0.085; rh = LINE_H * 0.82
        yy = y - rh / 2
        if cols:
            for j, c in enumerate(cols):
                fig.text(x0 + cw * (j + 1) + cw / 2, yy, c, color=TITLE, fontsize=FS - 4, ha="center", va="center")
            yy -= rh
        for i, r in enumerate(rows):
            if rlab:
                fig.text(x0 + cw / 2, yy, rlab[i], color=TITLE, fontsize=FS - 4, ha="center", va="center")
            for j, v in enumerate(r):
                fig.text(x0 + cw * (j + 1) + cw / 2, yy, v, color=color, fontsize=FS, ha="center", va="center")
            yy -= rh
        top = y - (rh if cols else 0) - 0.005; bot = yy + rh / 2 + 0.005
        xl = x0 + cw + 0.008; xr = x0 + cw * (len(rows[0]) + 1) - 0.008
        for xb, d in ((xl, 1), (xr, -1)):
            fig.add_artist(plt.Line2D([xb, xb], [bot, top], color=color, lw=2))
            fig.add_artist(plt.Line2D([xb, xb + d * 0.01], [top, top], color=color, lw=2))
            fig.add_artist(plt.Line2D([xb, xb + d * 0.01], [bot, bot], color=color, lw=2))
        return h
    kind = None
    if isinstance(item, dict):
        kind = item.get("kind"); text = item["text"]
    else:
        text = item
    size = FS + 6 if isinstance(item, dict) and item.get("big") else FS
    if kind == "answer":
        color = ANS
    elif kind == "note":
        color = NOTE
    t = fig.text(0.05, y - h / 2, text, color=color, fontsize=size, va="center", ha="left")
    if kind == "answer":
        t.set_bbox(dict(boxstyle="round,pad=0.35", fc="none", ec=ANS, lw=2))
    return h

def render(script, frames_dir):
    os.makedirs(frames_dir, exist_ok=True)
    board = []          # list of items on board
    paths = []
    for k, sc in enumerate(script["scenes"]):
        if sc.get("clear"):
            board = []
        new = sc.get("add", [])
        start = len(board)
        board = board + new
        # scroll: keep the latest lines that fit
        avail = TOP - BOTTOM
        first = len(board)
        used = 0.0
        while first > 0 and used + line_height(board[first - 1]) <= avail:
            first -= 1; used += line_height(board[first])
        fig = plt.figure(figsize=(W, H), dpi=DPI, facecolor=BG)
        fig.text(0.05, 0.935, script["title"], color=TITLE, fontsize=20, va="center", weight="bold")
        if sc.get("part"):
            fig.text(0.95, 0.935, sc["part"], color=TITLE, fontsize=18, va="center", ha="right")
        fig.add_artist(plt.Line2D([0.05, 0.95], [0.895, 0.895], color="#c8c8c8", lw=1.5))
        y = TOP
        for i in range(first, len(board)):
            y -= draw_item(fig, board[i], y, NEW if i >= start else OLD) + 0.004
        p = os.path.join(frames_dir, f"f{k:03d}.png")
        try:
            fig.savefig(p, facecolor=BG)
        except Exception as e:
            raise SystemExit(f"Scene {k+1}: math could not be drawn ({e}). Lines: {new}")
        r = fig.canvas.get_renderer()
        for t in fig.texts:
            bb = t.get_window_extent(r)
            if bb.x1 > W * DPI * 0.97:
                print(f"WARNING scene {k+1}: line too wide, split it: {t.get_text()[:70]}")
        if y < BOTTOM - 0.01:
            print(f"WARNING scene {k+1}: one scene adds more than fits on the board; split it")
        plt.close(fig)
        paths.append(p)
    return paths

def duration(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
                         capture_output=True, text=True).stdout.strip()
    return float(out)

def parse(txt):
    """Plain-text script format (no escaping needed):
    TITLE: Problem 1 - ...
    ## Part (a)            -> starts a new scene, sets the part label shown top-right
    ---                    -> starts a new scene (same part label)
    CLEAR                  -> wipe the board at the start of this scene
    SAY: words to speak (can continue on following lines that start with spaces)
    + a board line (text, math inside $...$)
    +ANS answer line (green box)     +NOTE warning line (orange)     +BIG bigger line
    +MATRIX label=$P =$ | rows=O,I | cols=O,I | 0 ; 1 // 1/2 ; 1/2   (cells ; rows //)
    """
    script = {"title": "", "scenes": []}
    cur = None; part = None; pending_clear = False
    def new():
        nonlocal cur
        cur = {"say": "", "add": [], "part": part}
        script["scenes"].append(cur)
    for raw in txt.splitlines():
        line = raw.rstrip()
        if not line.strip() or line.lstrip().startswith("#!"):
            continue
        if line.startswith("TITLE:"):
            script["title"] = line[6:].strip(); continue
        if line.startswith("## "):
            part = line[3:].strip(); new(); continue
        if line.strip() == "---":
            new(); continue
        if cur is None:
            new()
        if line.strip() == "CLEAR":
            if cur["add"]:
                pending_clear = True      # scene already has lines: wipe at the start of the NEXT scene
            else:
                cur["clear"] = True
        elif line.startswith("SAY:"):
            if cur["say"]:
                new()
            if pending_clear:
                cur["clear"] = True; pending_clear = False
            cur["say"] = line[4:].strip()
        elif line.startswith((" ", "\t")) and cur["say"] and not line.lstrip().startswith("+"):
            cur["say"] += " " + line.strip()
        elif line.startswith("+MATRIX"):
            opts = {}; body = None
            for part_ in line[7:].split("|"):
                part_ = part_.strip()
                if "=" in part_.split(" ")[0] and part_.split("=")[0] in ("label", "rows", "cols"):
                    k, v = part_.split("=", 1); opts[k] = v.strip()
                elif part_:
                    body = part_
            cells = [[c.strip() for c in r.split(";")] for r in body.split("//")]
            cells = [[c if c.startswith("$") else f"${c}$" for c in r] for r in cells]
            item = {"matrix": cells}
            if "label" in opts: item["label"] = opts["label"]
            if "rows" in opts: item["rows"] = [x.strip() for x in opts["rows"].split(",")]
            if "cols" in opts: item["cols"] = [x.strip() for x in opts["cols"].split(",")]
            cur["add"].append(item)
        elif line.startswith("+ANS"):
            cur["add"].append({"text": line[4:].strip(), "kind": "answer"})
        elif line.startswith("+NOTE"):
            cur["add"].append({"text": line[5:].strip(), "kind": "note"})
        elif line.startswith("+BIG"):
            cur["add"].append({"text": line[4:].strip(), "big": True})
        elif line.startswith("+"):
            cur["add"].append(line[1:].strip())
        else:
            raise SystemExit(f"Cannot read line: {raw!r}")
    for i, sc in enumerate(script["scenes"]):
        if not sc["say"]:
            raise SystemExit(f"Scene {i+1} has no SAY line")
    return script

def main():
    src = sys.argv[1]; check = "--check" in sys.argv
    script = parse(open(src).read())
    name = os.path.splitext(os.path.basename(src))[0]
    work = os.path.join(ROOT, "work", name)
    if os.path.isdir(work):
        shutil.rmtree(work)
    frames = render(script, os.path.join(work, "frames"))
    if check:
        print(f"OK {name}: {len(frames)} frames in {work}/frames"); return
    segs = []
    args = []
    for k, sc in enumerate(script["scenes"]):
        args += [os.path.join(work, f"a{k:03d}.wav"), sc["say"]]
    subprocess.run([os.path.join(HERE, "tts-venv", "bin", "python"), os.path.join(HERE, "tts.py")] + args, check=True)
    for k, sc in enumerate(script["scenes"]):
        aiff = os.path.join(work, f"a{k:03d}.wav")
        d = duration(aiff) + 0.6
        seg = os.path.join(work, f"s{k:03d}.mp4")
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-loop", "1", "-framerate", "2", "-i", frames[k], "-i", aiff,
                        "-af", "apad=pad_dur=0.6", "-t", f"{d:.2f}",
                        "-c:v", "libx264", "-tune", "stillimage", "-pix_fmt", "yuv420p", "-r", "2",
                        "-c:a", "aac", "-b:a", "96k", "-ar", "44100", seg], check=True)
        segs.append(seg)
    # captions: split each scene's words into short pieces, timed by length
    import re
    def ts(t):
        h, r = divmod(t, 3600); m, sec = divmod(r, 60)
        return f"{int(h):02d}:{int(m):02d}:{sec:06.3f}"
    cues = []; t0 = 0.0
    for k, sc in enumerate(script["scenes"]):
        segd = duration(segs[k]); speak = max(segd - 0.6, 0.5)
        parts = [x.strip() for x in re.split(r"(?<=[.!?])\s+", sc["say"]) if x.strip()]
        pieces = []
        for ptxt in parts:
            words = ptxt.split()
            while len(words) > 16:
                cut = 12
                pieces.append(" ".join(words[:cut])); words = words[cut:]
            pieces.append(" ".join(words))
        total = sum(len(x) for x in pieces) or 1
        t = t0
        for x in pieces:
            d = speak * len(x) / total
            cues.append((t, t + d, x)); t += d
        t0 += segd
    vtt = os.path.join(ROOT, "out", f"{name}.vtt")
    with open(vtt, "w") as fh:
        fh.write("WEBVTT\n\n")
        for i, (a, b, x) in enumerate(cues):
            fh.write(f"{i+1}\n{ts(a)} --> {ts(b)}\n{x}\n\n")
    lst = os.path.join(work, "list.txt")
    open(lst, "w").write("".join(f"file '{s}'\n" for s in segs))
    out = os.path.join(ROOT, "out", f"{name}.mp4")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", lst, "-i", vtt,
                    "-map", "0", "-map", "1", "-c", "copy", "-c:s", "mov_text", "-metadata:s:s:0", "language=eng",
                    "-disposition:s:0", "default", "-movflags", "+faststart", out], check=True)
    shutil.rmtree(work)
    print(f"DONE {out} {duration(out)/60:.1f} min")

if __name__ == "__main__":
    main()
