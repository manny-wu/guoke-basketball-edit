import sys
from design import cv2, np, overlay, live, transition, W, H
from audio_mix import FF, mix, sp, S, write
from pathlib import Path
import json
import datetime
import re
import shutil
import tempfile


def ff(*args):
    sp.run(
        [FF, "-nostdin", "-v", "error", "-xerror", "-y", *map(str, args)], check=True
    )


def probe(f):
    p = sp.run([FF, "-hide_banner", "-i", str(f)], capture_output=True)
    s = p.stderr.decode("utf8", "replace")
    t = re.search(r"Duration: (\d+):(\d+):([\d.]+)", s)
    if not t or "Video:" not in s:
        raise ValueError(f)
    h, m, v = map(float, t.groups())
    return h * 3600 + m * 60 + v, "Audio:" in s, "bt2020" in s


def encoder():
    import os

    if os.getenv("GUOKE_QSV") != "1":
        return ["-c:v", "libx264", "-preset", "veryfast", "-crf", "17"]
    hw = ["-c:v", "h264_qsv", "-global_quality", "17", "-preset", "veryfast"]
    try:
        ff(
            "-f",
            "lavfi",
            "-i",
            "color=s=1920x1080:r=30",
            "-frames:v",
            "2",
            *hw,
            "-f",
            "null",
            "-",
        )
    except sp.CalledProcessError:
        return ["-c:v", "libx264", "-preset", "veryfast", "-crf", "17"]
    return hw


def groups(events, info):
    people = list(dict.fromkeys(e["player"] for e in events))
    out = []
    for i, (length, _, _) in enumerate(info):
        for e in sorted((e for e in events if e["src"] == i), key=lambda e: e["t"]):
            t = e["t"]
            if not 0 <= t <= length:
                raise ValueError(e)
            left, r = max(0, t - 5), min(length, t + 2)
            if out and out[-1][0] == i and left <= out[-1][2]:
                out[-1][2] = r
                out[-1][3].append(e)
            else:
                out.append([i, left, r, [e]])
    if sum(len(g[3]) for g in out) != len(events):
        raise ValueError("检查素材编号")
    return sorted(out, key=lambda g: people.index(g[3][0]["player"]))


def extract(i, left, r, dest, pad=0, full=False):
    _, audio, hdr = info[i]
    dur = r - left
    opt = ["-ss", left, "-t", dur, "-i", sources[i]]
    if not audio:
        opt += ["-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo"]
    vf = "fps=30,"
    if hdr:
        vf += "zscale=pin=bt2020:min=bt2020nc:tin=bt709:p=bt709:m=bt709:t=bt709:r=tv,format=yuv420p,eq=contrast=1.06:brightness=-0.023:saturation=1.1,"
    vf += "scale=1920:1080:force_original_aspect_ratio=decrease:force_divisible_by=2,pad=1920:1080:(ow-iw)/2:(oh-ih)/2,setsar=1,format=yuv420p"
    af = "aresample=48000:async=1:first_pts=0,apad"
    if full:
        vf += f",tpad=start_mode=clone:start={round(pad * 30)}:stop_mode=clone:stop=210"
        af = f"adelay={round(pad * 1000)}:all=1," + af
        dur = 7
    ff(
        *opt,
        "-map",
        "0:v:0",
        "-map",
        "0:a:0" if audio else "1:a:0",
        "-map_metadata",
        "-1",
        "-vf",
        vf,
        "-af",
        af,
        "-t",
        dur,
        *enc,
        "-c:a",
        "aac",
        "-ar",
        "48000",
        "-ac",
        "2",
        "-b:a",
        "192k",
        dest,
    )


def makeplay(e, k, n):
    rank = e["rank"]
    i = e["src"]
    t = e["t"]
    clip = root / f"play{rank}.mp4"
    extract(i, max(0, t - 5), min(info[i][0], t + 2), clip, max(0, 5 - t), True)
    sound = mix(e, clip, base, k == 0, (k + 1) / n)
    write(root / "mix.wav", S, sound)
    dest = root / f"rank{rank}.mp4"
    proc = sp.Popen(
        [
            FF,
            "-y",
            "-v",
            "error",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "rgb24",
            "-s",
            "1920x1080",
            "-r",
            "30",
            "-i",
            "-",
            "-i",
            str(root / "mix.wav"),
            *enc,
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "aac",
            "-ar",
            "48000",
            "-b:a",
            "192k",
            str(dest),
        ],
        stdin=sp.PIPE,
    )

    def put(img):
        proc.stdin.write(memoryview(np.ascontiguousarray(img)))

    c = cv2.VideoCapture(str(clip))
    normal, slow = [overlay(rank, e["cn"], e["en"], mode) for mode in (False, True)]
    first = live(c.read()[1], normal, 0)
    for j, b in enumerate(
        transition(10 - rank, base / e["transition"] if e.get("transition") else None)
    ):
        if j >= 81:
            y, x = np.ogrid[:1080, :1920]
            z = x + 0.44 * y + 350 - (j - 81) * 3100 / 8
            b[z < 0] = first[z < 0]
            b[abs(z) < 144] = [14, 61, 185]
            b[abs(z) < 61] = [238, 32, 55]
        put(b)
    put(first)
    replay = []
    cx, cy, zoom = e.get("focus", [0.5, 0.5, 1.12])
    w, h = round(W / zoom), round(H / zoom)
    x = int(np.clip(cx * W - w / 2, 0, W - w))
    y = int(np.clip(cy * H - h / 2, 0, H - h))
    for j in range(1, 210):
        ok, f = c.read()
        if not ok:
            raise ValueError("片段不足 210 帧")
        if 90 <= j < 165:
            replay.append(f[y : y + h, x : x + w].copy())
        put(live(f, normal, j))
    c.release()
    for j, f in enumerate(replay):
        b = live(cv2.resize(f, (W, H)), slow, 12)
        if j < 2:
            b = cv2.addWeighted(
                b, 0.45 + j * 0.27, np.full_like(b, 255), 0.55 - j * 0.27, 0
            )
        if j > 65 and k == n - 1:
            b = cv2.convertScaleAbs(b, alpha=(74 - j) / 9)
        put(b)
        put(b)
    proc.stdin.close()
    if proc.wait():
        raise RuntimeError(dest)
    return dest


def publish(files, title, expected):
    durations = (
        [round((r - left) * 30) / 30 for i, left, r, es in blocks]
        if title == "全部进球集锦"
        else [15] * len(files)
    )
    expected = sum(durations)
    text = "".join(
        f"file '{f.name}'\nduration {d:.6f}\n" for f, d in zip(files, durations)
    )
    (root / "list.txt").write_text(text, encoding="ascii")
    tmp = root / "joined.mp4"
    ff(
        "-f",
        "concat",
        "-safe",
        "0",
        "-i",
        root / "list.txt",
        "-c:v",
        "copy",
        "-af",
        "aresample=async=1:first_pts=0,apad",
        "-c:a",
        "aac",
        "-b:a",
        "192k",
        "-t",
        round(expected, 5),
        "-movflags",
        "+faststart",
        tmp,
    )
    duration, has, _ = probe(tmp)
    if not has or abs(duration - expected) > 0.12 + 0.05 * len(files):
        raise ValueError((duration, expected))
    ff("-i", tmp, "-f", "null", "-")
    stem = "果壳篮球-" + title + "-" + date
    dest = folder / (stem + ".mp4")
    j = 1
    while dest.exists():
        j += 1
        dest = folder / (stem + f"-{j}.mp4")
    with tmp.open("rb") as src, dest.open("xb") as f:
        shutil.copyfileobj(src, f)
    print(dest, duration, flush=True)


if __name__ == "__main__":
    manifest = Path(sys.argv[1]).resolve()
    base = manifest.parent
    workspace = tempfile.TemporaryDirectory(prefix="guoke-", dir=base)
    root = Path(workspace.name)
    job = json.loads(manifest.read_text(encoding="utf-8-sig"))
    mode = sys.argv[2] if len(sys.argv) > 2 else "both"
    sources = [(base / Path(p)).resolve() for p in job["sources"]]
    info = [probe(f) for f in sources]
    folder = (base / job["output"]).resolve()
    folder.mkdir(parents=True, exist_ok=True)
    date = datetime.date.today().isoformat()
    events = job["events"]
    blocks = groups(events, info)
    if not blocks:
        raise ValueError("没有确认的进球")
    if mode not in ("all", "both", "top"):
        raise ValueError(mode)
    enc = encoder()
    if mode in ["both", "all"]:
        files = []
        for j, (i, left, r, es) in enumerate(blocks):
            print(j, i, left, r, flush=True)
            files.append(root / f"all{j}.mp4")
            extract(i, left, r, files[-1])
        publish(files, "全部进球集锦", sum(g[2] - g[1] for g in blocks))
    if mode in ["both", "top"]:
        top = sorted([e for e in events if e.get("rank")], key=lambda e: -e["rank"])
        n = len(top)
        if not 1 <= n <= 10 or [e["rank"] for e in top] != list(range(n, 0, -1)):
            raise ValueError("检查名次")
        if sum(bool(e.get("three")) for e in top) > 2:
            raise ValueError("三分球超过两个")
        files = []
        for k, e in enumerate(top):
            print(e["rank"], e["cn"], flush=True)
            files.append(makeplay(e, k, n))
        publish(files, "精选十佳球" if n == 10 else f"精选{n}球", 15 * n)
