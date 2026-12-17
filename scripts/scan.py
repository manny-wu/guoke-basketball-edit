"""Inspect a fixed-camera window. Rim center and width are fractions of the visible frame."""

import sys
import cv2
import numpy as np
from pathlib import Path
from audio_mix import FF, sp


import json


def scan(src, out, x, y, w, start, length):
    out.mkdir(exist_ok=False, parents=True)
    c = cv2.VideoCapture(str(src))
    width, height = int(c.get(3)), int(c.get(4))
    c.release()
    side = max(16, round(width * w * 3.8 / 2) * 2)
    left = max(0, min(width - side, round((width * x - side * 0.5) / 2) * 2))
    top = max(0, min(height - side, round((height * y - side * 0.42) / 2) * 2))
    args = [
        FF,
        "-v",
        "error",
        "-ss",
        str(start),
        "-t",
        str(length),
        "-i",
        str(src),
        "-an",
        "-vf",
        f"fps=30,crop={side}:{side}:{left}:{top},scale=120:120",
        "-pix_fmt",
        "gray",
        "-f",
        "rawvideo",
        "-",
    ]
    store = out / "rim.raw"
    with store.open("wb") as f:
        sp.run(args, stdout=f, check=True)
    a = np.memmap(store, dtype="uint8", mode="r").reshape(-1, 120, 120)
    boxes = []
    for v in [23, 39, 53, 66, 80]:
        for u in [40, 52, 64]:
            boxes.append(a[:, v : v + 16 : 2, u : u + 16 : 2].mean((1, 2)))
    feat = np.array(boxes).T
    if len(a) < 14:
        raise ValueError("Use at least half a second")
    ref = np.pad(feat, ((32, 32), (0, 0)), mode="edge")
    delta = abs(
        feat
        - np.median(np.lib.stride_tricks.sliding_window_view(ref, 65, axis=0), axis=-1)
    )
    score = np.convolve(delta.max(1), np.ones(3) / 3, "same")
    chosen = []
    blocked = np.zeros(len(a), bool)
    threshold = max(6, np.percentile(score, 45) * 1.4)
    for i in np.argsort(-score):
        if score[i] < threshold:
            break
        if not blocked[i]:
            chosen.append(int(i))
            blocked[max(0, i - 13) : i + 14] = True
    peaks = sorted(chosen)
    np.save(out / "motion.npy", score)
    (out / "candidates.json").write_text(
        json.dumps([round(start + i / 30, 3) for i in peaks])
    )
    for j in range(0, len(peaks), 14):
        rows = []
        for i in peaks[j : j + 14]:
            strip = np.hstack(
                [a[np.clip(i + d, 0, len(a) - 1)] for d in [-9, -6, -3, 0, 3, 6, 9, 12]]
            )
            cv2.putText(strip, "%.2f" % (start + i / 30), (1, 18), 0, 0.53, 255, 2)
            rows.append(strip)
        cv2.imwrite(str(out / f"page{j // 14:04}.jpg"), np.vstack(rows))
    print(len(a), "frames", len(peaks), "candidates")


if __name__ == "__main__":
    scan(Path(sys.argv[1]), Path(sys.argv[2]), *map(float, sys.argv[3:]))
