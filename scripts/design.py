import os
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H = 1920, 1080
cv2.setNumThreads(3)
ink = "#061632"
red = "#f42b43"
blue = "#144cdc"
ice = "#85edff"


def font(f, z):
    paths = (
        [
            os.environ.get("GUOKE_FONT", ""),
            "C:/Windows/Fonts/msyhbd.ttc",
            "/System/Library/Fonts/PingFang.ttc",
            "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
        ]
        if f.endswith("ttc")
        else [
            "C:/Windows/Fonts/" + f,
            "DejaVuSans-Bold.ttf",
            "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
            os.environ.get("GUOKE_FONT", ""),
        ]
    )
    for path in paths:
        if not path:
            continue
        try:
            return ImageFont.truetype(path, int(z))
        except OSError:
            pass
    raise RuntimeError("Install CJK/DejaVu fonts or set GUOKE_FONT")


def tx(d, p, t, z, c="white", f="arialbi.ttf", anchor="mm"):
    d.text(p, t, font=font(f, z), fill=c, anchor=anchor)


def poly(d, x, y, w, h, c, s=20):
    d.polygon([(x + s, y), (x + w + s, y), (x + w, y + h), (x, y + h)], c)


def rounded(im, layer, x, y, r):
    w, h = layer.size
    m = Image.new("L", (w * 6, h * 6))
    ImageDraw.Draw(m).rounded_rectangle(
        (0, 0, w * 6 - 1, h * 6 - 1), radius=r * 6, fill=255
    )
    layer.putalpha(m.resize((w, h), Image.Resampling.LANCZOS))
    im.paste(layer, (x, y))


def bug(im, x, y):
    p = Image.new("RGBA", (260, 72), ink)
    d = ImageDraw.Draw(p)
    d.rectangle((0, 0, 128, 71), "white")
    tx(d, (64, 36), "GK", 34, blue)
    tx(d, (191, 26), "TOP 10", 24)
    tx(d, (191, 51), "P L A Y S", 14, ice)
    d.rounded_rectangle((248, 17, 253, 54), 3, red)
    rounded(im, p, x, y, 16)


def overlay(rank, cn, en, replay=False):
    im = Image.new("RGBA", (W, H))
    d = ImageDraw.Draw(im)
    bug(im, 1600, 50)
    if replay:
        badge = Image.new("RGBA", (264, 57), ink)
        ImageDraw.Draw(badge).rectangle((0, 0, 15, 56), red)
        rounded(im, badge, 66, 52, 14)
        tx(d, (150, 80), "REPLAY", 25)
        tx(d, (269, 80), "0.5×", 24, ice)
    p = Image.new("RGBA", (520, 124), blue)
    tx(ImageDraw.Draw(p), (260, 62), "GUOKE  /  HOOPS", 43)
    rounded(im, p, 52, 878, 23)
    p = Image.new("RGBA", (696, 104), ink)
    d = ImageDraw.Draw(p)
    d.rectangle((0, 0, 173, 103), red)
    tx(d, (87, 51), str(rank).zfill(2), 68)
    tx(d, (435, 49), cn, 44, "white", "msyhbd.ttc")
    rounded(im, p, 658, 888, 19)
    p = Image.new("RGBA", (500, 104), ink)
    tx(ImageDraw.Draw(p), (250, 52), en, 32, ice, "arialbi.ttf")
    rounded(im, p, 1368, 888, 19)
    return np.array(im)


def blend(a, b, x=0, y=0):
    h, w = b.shape[:2]
    v = a[y : y + h, x : x + w]
    m = b[:, :, 3:4].astype(np.float32) / 255
    v[:] = v + (b[:, :, :3] - v.astype(np.float32)) * m


def live(a, ov, t):
    a = cv2.cvtColor(a, cv2.COLOR_BGR2RGB)
    blend(a, ov[:144])
    x = int(-1870 * (1 - min(1, t / 10)) ** 3)
    blend(a, ov[840:1020, -x:1880], 0, 840)
    return a


def plate(rank, base):
    z = np.zeros((489, 600, 3), np.uint8)
    y, x = np.mgrid[:489, :600].astype("f")
    q = Image.new("L", (720, 640))
    tx(ImageDraw.Draw(q), (360, 300), str(rank), 565, 255, "impact.ttf")
    a = np.array(q)
    yy, xx = np.where(a > 45)
    a = a[yy.min() : yy.max() + 1, xx.min() : xx.max() + 1]
    w = 414 if rank == 10 else 242
    d = cv2.resize(a, (w, 408), interpolation=cv2.INTER_AREA)
    mask = cv2.warpAffine(
        d, np.float32([[1, -0.146, 300 - w / 2 + 30], [0, 1, 17]]), (600, 489)
    )
    rim = cv2.dilate(mask, np.ones((9, 9), np.uint8))
    for j in range(17, -1, -2):
        m = np.roll(rim, j, axis=0) > 90
        z[m] = [14, 125 - j * 3, 220 - j * 2]
    z[rim > 90] = [111, 188, 250]
    h = np.interp(
        y + x * 0.09,
        [22, 172, 236, 255, 307, 374, 466],
        [245, 213, 185, 135, 166, 244, 222],
    ) + np.clip(50 - abs(x + y - 610) * 0.47, 0, 50)
    z[mask > 90] = np.clip(h[mask > 90, None] + [-22, 0, 27], 0, 255)
    return cv2.resize(z, (444, 362), interpolation=cv2.INTER_AREA)


def transition(k, custom=None):
    rank = 10 - k
    if custom:
        tr = cv2.VideoCapture(str(custom))
        try:
            if not tr.isOpened() or tr.get(7) < 90 or abs(tr.get(5) - 30) > 0.05:
                raise ValueError("Expected 90 frames at 30fps")
            for _ in range(90):
                ok, b = tr.read()
                if not ok:
                    raise ValueError(custom)
                yield cv2.cvtColor(cv2.resize(b, (W, H)), cv2.COLOR_BGR2RGB)
        finally:
            tr.release()
        return
    bg = Image.new("RGB", (W, H), ink)
    draw = ImageDraw.Draw(bg)
    for i in range(5):
        draw.ellipse(
            (320 - i * 85, -100 - i * 85, 1600 + i * 85, 1180 + i * 85),
            outline=(19, 46, 89),
            width=3,
        )
    tx(draw, (960, 206), "GUOKE   /   TOP PLAYS", 54)
    tx(draw, (960, 875), "B A S K E T B A L L", 30, ice)
    p = plate(rank, None)
    for j in range(90):
        b = np.array(bg)
        span = min(350, j * 18)
        b[279:288, 960 - span : 960 + span] = [242, 46, 60]
        z = 1 + 0.42 * max(0, 1 - j / 17) ** 2
        w, h = int(444 * z), int(362 * z)
        left, t = 960 - w // 2, 555 - h // 2
        mark = cv2.resize(p, (w, h))
        m = mark.max(2) > 0
        b[t : t + h, left : left + w][m] = mark[m]
        yield b
