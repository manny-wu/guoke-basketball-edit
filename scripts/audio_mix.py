"""Local commentary tracks are optional. Each event owns its audio."""

import subprocess as sp
import wave
import imageio_ffmpeg
import numpy as np

FF = imageio_ffmpeg.get_ffmpeg_exe()
S = 48000


def write(path, rate, data):
    with wave.open(str(path), "wb") as stream:
        stream.setparams((2, 2, rate, 0, "NONE", ""))
        stream.writeframes(data.astype("<i2").tobytes())


def samples(path, seconds):
    buf = sp.check_output(
        [
            FF,
            "-nostdin",
            "-v",
            "error",
            "-i",
            str(path),
            "-vn",
            "-t",
            str(seconds),
            "-ar",
            str(S),
            "-ac",
            "2",
            "-f",
            "f32le",
            "-",
        ]
    )
    return np.frombuffer(buf, "<f4").reshape(-1, 2)


def mix(event, clip, base, first, progress):
    out = np.zeros((15 * S, 2))
    court = samples(clip, 7)
    out[3 * S : 3 * S + len(court)] = court * 0.82
    slow = court[3 * S : round(5.5 * S)].repeat(2, axis=0)
    out[10 * S : 10 * S + len(slow)] = slow * 0.32
    for key, start, length, gain in [
        ("music", 0, 15, 0.05 + 0.025 * progress),
        ("opening", 0, 3, 0.16),
        ("voice", 3, 7, 0.18),
        ("replay", 10, 5, 0.18),
    ]:
        if not event.get(key) or (key == "opening" and not first):
            continue
        x = samples(base / event[key], length).copy()
        if not len(x):
            raise ValueError(key)
        x *= min(8, gain / (np.mean(x * x) ** 0.5 + 1e-6))
        fade = min(len(x) // 2, S // 25)
        if fade:
            x[:fade] *= np.linspace(0, 1, fade)[:, None]
            x[-fade:] *= np.linspace(1, 0, fade)[:, None]
        part = out[start * S : start * S + len(x)]
        if key != "music":
            part *= 0.52
        part += x
    return (np.tanh(out) * 31600).astype("<i2")
