"""The pictures that hang in rooms and museums: oil, ink, water colours, a woodcut, a map and old photographs, all invented.

prints.py puts them on its sheet. The middle third of the ink pictures (2, 6, 10) must stand for itself, a scroll shows only that.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

BRUSH = Path("C:/Windows/Fonts/kaiu.ttf")
PAPER, SEAL = (228, 219, 196), (168, 40, 32)


def _waves(x, turn, *sizes) -> np.ndarray:
    """A ragged line: waves of falling height, sizes as (height, waves over the width)."""
    return sum(a * np.sin(x * n * 6.283 * turn.uniform(0.8, 1.2) + turn.uniform(0, 6.3)) for a, n in sizes)


def _cloud(turn, w: int, h: int, *cells) -> np.ndarray:
    """Soft noise between -1 and 1 with spots of the given sizes."""
    out = np.zeros((h, w))
    for c in cells:
        few = turn.uniform(-1, 1, (h // c + 3, w // c + 3)).astype(np.float32)
        out += np.asarray(Image.fromarray(few).resize((w + 2 * c, h + 2 * c), Image.BICUBIC))[c:c + h, c:c + w]
    return out / len(cells)


def _dabs(target: Image.Image, turn, sizes=(13, 7, 4), wild: float = 14) -> Image.Image:
    """The target painted with a brush: broad strokes first, small ones over them, each along the edges of what it paints."""
    w, h = target.size
    rgb = np.asarray(target.filter(ImageFilter.GaussianBlur(1.2)), float)
    grey = np.asarray(target.convert("L").filter(ImageFilter.GaussianBlur(3)), float)
    dy, dx = np.gradient(grey)
    im = Image.fromarray(np.clip(rgb * 0.9, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(6))
    d = ImageDraw.Draw(im)
    for size in sizes:
        for _ in range(int(w * h / size ** 2 * 1.5)):
            x, y = int(turn.integers(w)), int(turn.integers(h))
            a = np.arctan2(dx[y, x], -dy[y, x]) if abs(dx[y, x]) + abs(dy[y, x]) > 0.7 else 0.3 * np.sin(x * 0.02 + y * 0.03)
            a += turn.normal(0, 0.25)
            s = size * turn.uniform(0.8, 1.9)
            tone = rgb[y, x] + turn.normal(0, wild) + turn.normal(0, wild * 0.35, 3)
            for off, light in ((0, 0), (0.28, 13), (-0.28, -13)):  # the ridges that the hairs leave
                u, v = x - np.sin(a) * size * off, y + np.cos(a) * size * off
                d.line((u - np.cos(a) * s, v - np.sin(a) * s, u + np.cos(a) * s, v + np.sin(a) * s), fill=tuple(int(np.clip(c + light, 0, 255)) for c in tone), width=max(1, int(size * (0.55 if off == 0 else 0.22))))
    return im


def _canvas(im: Image.Image, turn, much: float = 5) -> Image.Image:
    a = np.asarray(im, float)
    h, w = a.shape[:2]
    y, x = np.mgrid[0:h, 0:w]
    return Image.fromarray(np.clip(a + ((x + y) % 2 * 2 - 1)[..., None] * much * 0.4 + turn.normal(0, much, (h, w, 1)), 0, 255).astype(np.uint8))


def _photograph(im: Image.Image, turn, tone) -> Image.Image:
    """Grey or brown, soft, with grain, pale edges and a white border."""
    w, h = im.size
    g = np.asarray(im.convert("L").filter(ImageFilter.GaussianBlur(0.8)), float) / 255
    y, x = np.mgrid[0:h, 0:w]
    g = 0.07 + 0.86 * g ** 1.1 + turn.normal(0, 0.035, (h, w)) - 0.12 * (np.hypot(x / w - 0.5, y / h - 0.5) * 1.4) ** 3
    a = np.clip(g, 0, 1)[..., None] * np.array(tone, float)
    a[(x < 9) | (x >= w - 9) | (y < 9) | (y >= h - 9)] = (226, 220, 206)
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def _sky(w: int, h: int, top, low, turn, cloud: float = 0.0, light=(255, 250, 240)) -> np.ndarray:
    y = np.mgrid[0:h, 0:w][0] / h
    a = np.array(top, float) * (1 - y[..., None]) + np.array(low, float) * y[..., None]
    if cloud:
        m = np.clip(_cloud(turn, w, h, 90, 45, 22) * 1.9 - 0.25 + 0.4 * (0.5 - np.abs(y - 0.3)), 0, 1)[..., None] * cloud
        a = a * (1 - m) + np.array(light, float) * m
    return a


def _hills(a: np.ndarray, turn, lines) -> None:
    """Ridges from far to near, as (height, waves, upper colour, lower colour)."""
    h, w = a.shape[:2]
    y, x = np.mgrid[0:h, 0:w]
    for base, tall, top, low in lines:
        line = base - tall * (0.5 + _waves(x[0] / w, turn, (0.30, 1.3), (0.16, 3.1), (0.06, 8), (0.025, 21)))
        t = np.clip((y / h - line) / 0.22, 0, 1)[..., None]
        tone = (np.array(top, float) * (1 - t) + np.array(low, float) * t) * (1 + 0.13 * _cloud(turn, w, h, 26, 11)[..., None])
        a[:] = np.where((y / h > line)[..., None], tone, a)


def _image(a: np.ndarray) -> Image.Image:
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def _tree(d, x: float, y: float, r: float, turn, tones, stem=(70, 50, 38)) -> None:
    d.line((x, y, x + r * 0.05, y - r * 1.5), fill=stem, width=max(2, int(r * 0.16)))
    for k in range(46):
        a, s = turn.uniform(0, 6.283), turn.uniform(0, 1) ** 0.6
        u, v, q = x + np.cos(a) * s * r, y - r * 1.75 + np.sin(a) * s * r * 0.85, r * turn.uniform(0.14, 0.3)
        lit = np.clip(0.5 - (v - (y - r * 1.75)) / r * 0.55 - (u - x) / r * 0.2 + turn.normal(0, 0.15), 0, 0.999)
        d.ellipse((u - q, v - q * 0.8, u + q, v + q * 0.8), fill=tones[int(lit * len(tones))])


def _oil_fields(w, h, turn):
    a = _sky(w, h, (96, 146, 196), (236, 214, 176), turn, 0.9)
    _hills(a, turn, [(0.44, 0.18, (120, 142, 168), (164, 172, 176)), (0.50, 0.13, (84, 112, 118), (128, 146, 120)), (0.56, 0.06, (52, 84, 52), (74, 104, 56))])
    y, x = np.mgrid[0:h, 0:w]
    t = np.clip((y / h - 0.56) / 0.44, 1e-3, 1)
    rows = np.sin(((x / w - 0.62) / (t + 0.12)) * 26)
    field = np.where(((x / w - 0.62) / (t + 0.12) + 0.2 * np.sin(t * 9))[..., None] > 0.3, (188, 168, 74), (132, 160, 62)) * (0.86 + 0.14 * rows[..., None]) * (0.8 + 0.3 * t[..., None])
    im = _image(np.where((y / h > 0.56)[..., None], field, a))
    d = ImageDraw.Draw(im)
    p = lambda u, v: (u * w, v * h)
    d.polygon([p(0.58, 0.56), p(0.66, 0.56), p(0.46, 1), p(0.20, 1)], fill=(206, 186, 146))
    d.rectangle((*p(0.24, 0.515), *p(0.40, 0.60)), fill=(214, 196, 168))
    d.polygon([p(0.22, 0.52), p(0.26, 0.465), p(0.38, 0.465), p(0.42, 0.52)], fill=(168, 72, 48))
    d.rectangle((*p(0.31, 0.545), *p(0.335, 0.60)), fill=(70, 50, 44))
    for u, r in ((0.18, 0.055), (0.45, 0.045), (0.86, 0.10)):
        _tree(d, u * w, h * (0.60 + r * 0.6), r * w, turn, [(34, 58, 34), (54, 86, 40), (84, 118, 46), (150, 166, 70)])
    return _canvas(_dabs(im, turn, (12, 6, 3)), turn)


def _shapes(w, h, turn):
    """Discs, bars and a few thin lines in five colours, laid over one another like tinted paper."""
    a = np.empty((h, w, 3))
    a[:] = (232, 224, 206)
    y, x = np.mgrid[0:h, 0:w] / h
    c, s = np.cos(0.5), np.sin(0.5)
    u, v = (x - 0.62) * c + (y - 0.5) * s, -(x - 0.62) * s + (y - 0.5) * c
    for m, tone in ((np.hypot(x - 0.46, y - 0.42) < 0.29, (206, 66, 48)), ((abs(u) < 0.10) & (abs(v) < 0.62), (236, 186, 74)), (np.hypot(x - 0.86, y - 0.66) < 0.21, (42, 92, 140)),
                    ((abs(u + 0.32) < 0.035) & (abs(v) < 0.5), (30, 34, 44)), ((np.hypot(x - 0.86, y - 0.66) < 0.13) & (x < 0.86), (232, 224, 206)), ((abs(y - 0.78) < 0.012) & (x > 0.12) & (x < 1.1), (30, 34, 44)),
                    ((np.hypot(x - 0.24, y - 0.80) < 0.09) & (np.hypot(x - 0.24, y - 0.80) > 0.06), (42, 92, 140))):
        a[m] = a[m] * np.array(tone, float) / 236
    return _canvas(_image(a * (1 + 0.05 * _cloud(turn, w, h, 60, 9, 5)[..., None])), turn, 4)


def _ink_paper(w, h, turn):
    a = np.empty((h, w, 3))
    a[:] = PAPER
    return a * (1 + 0.035 * _cloud(turn, w, h, 80, 20, 7)[..., None])


def _seal(d, x: float, y: float, s: float) -> None:
    d.rectangle((x, y, x + s, y + s), fill=SEAL)
    d.text((x + s / 2, y + s / 2), "山", font=ImageFont.truetype(str(BRUSH), int(s * 0.9)), fill=PAPER, anchor="mm")


def _ink_hills(w, h, turn):
    """Peaks that come out of the mist, a stand of pines, a man's boat and much empty paper."""
    a = _ink_paper(w, h, turn)
    y, x = np.mgrid[0:h, 0:w].astype(float)
    x, y = x / w, y / h
    grain = _cloud(turn, w, h, 24, 10, 5)
    for middle, wide, top, foot, dark in ((0.80, 0.16, 0.30, 0.62, 0.30), (0.24, 0.20, 0.24, 0.66, 0.38), (0.52, 0.12, 0.10, 0.70, 0.72), (0.64, 0.10, 0.30, 0.74, 0.62), (0.40, 0.09, 0.40, 0.78, 0.66)):
        rise = np.exp(-np.abs((x - middle) / wide) ** 2.4)
        line = foot - (foot - top) * rise * (1 + 0.6 * _waves(x, turn, (0.05, 9), (0.03, 23), (0.02, 47)))
        t = np.clip((y - line) / (foot - top), 0, 1)
        side = 0.5 + 0.5 * np.sin((x - middle) / wide * 9 + grain * 5 + y * 6)  # folds that run down the rock
        ink = dark * (y > line) * np.clip(rise * 3, 0, 1) * (1 - t) ** 1.1 * (0.45 + 0.75 * side * (0.6 + 0.6 * grain))
        ink = np.maximum(ink, dark * 0.95 * np.exp(-((y - line) * h / 1.5) ** 2) * np.clip(rise * 2 - 0.5, 0, 1) * (0.5 + 0.5 * np.clip(grain * 3 + 0.6, 0, 1)))
        a = a * (1 - np.clip(ink, 0, 0.95)[..., None]) + np.array((34, 36, 40)) * np.clip(ink, 0, 0.95)[..., None]
    im = _image(a)
    d = ImageDraw.Draw(im)
    d.polygon([(w * u, h * v) for u, v in ((0.30, 1.0), (0.33, 0.90), (0.40, 0.86), (0.50, 0.885), (0.57, 0.95), (0.60, 1.0))], fill=(92, 90, 84))
    for u, s in ((0.375, 1.0), (0.42, 1.25), (0.465, 0.85)):  # pines
        foot, tall = h * 0.89, h * 0.17 * s
        d.line([(w * u, foot), (w * u + 3 * s, foot - tall * 0.5), (w * u - 1, foot - tall)], fill=(40, 40, 42), width=3)
        for k in range(5):
            v, r = foot - tall * (0.45 + 0.13 * k), (13 - 1.9 * k) * s
            for q in range(26):
                o = turn.uniform(-r, r)
                d.line((w * u + o, v, w * u + o + turn.uniform(-2, 2), v - turn.uniform(2, 5)), fill=(44, 46, 48), width=1)
    d.line([(w * 0.60, h * 0.855), (w * 0.615, h * 0.866), (w * 0.655, h * 0.866), (w * 0.67, h * 0.853)], fill=(40, 40, 42), width=2)
    d.arc((w * 0.622, h * 0.838, w * 0.648, h * 0.88), 180, 360, fill=(40, 40, 42), width=2)
    for v in (0.90, 0.925):
        d.line((w * 0.60, h * v, w * 0.72, h * v), fill=(170, 164, 150), width=1)
    font = ImageFont.truetype(str(BRUSH), 13)
    for k, c in enumerate("雲深不知處"):
        d.text((w * 0.635, h * 0.05 + 14 * k), c, font=font, fill=(40, 40, 42))
    _seal(d, w * 0.636, h * 0.05 + 73, 11)
    return im.filter(ImageFilter.GaussianBlur(0.4))


def _bamboo(w, h, turn):
    im = _image(_ink_paper(w, h, turn))
    for grey, few in (((178, 174, 160), 3), ((38, 40, 42), 4)):  # pale stems behind, dark ones before
        d = ImageDraw.Draw(im)
        for k in range(few):
            x = w * ((0.12, 0.47, 0.80)[k] if few == 3 else (0.20, 0.40, 0.56, 0.90)[k]) + turn.uniform(-6, 6)
            lean, wide = turn.uniform(-0.10, 0.14), turn.uniform(4, 7) if few == 4 else 8
            y = h + 10.0
            while y > -10:
                step = turn.uniform(38, 58)
                u = x + lean * (h - y)
                d.line((u, y - 3, u + lean * step, y - step + 3), fill=grey, width=int(wide))
                d.line((u - wide * 0.7, y, u + wide * 0.7, y), fill=grey, width=2)
                if turn.random() < 0.85 and y < h * 0.9:
                    side = turn.choice([-1, 1])
                    q = (u + side * turn.uniform(18, 34), y - turn.uniform(8, 26))
                    d.line((u, y, *q), fill=grey, width=2)
                    for _ in range(int(turn.integers(4, 8))):  # leaves hang in fans
                        a, s = turn.uniform(0.5, 2.6), turn.uniform(20, 42)
                        e, n = np.array([np.cos(a), np.sin(a)]), np.array([-np.sin(a), np.cos(a)])
                        c = np.array(q) + turn.uniform(-6, 6, 2)
                        d.polygon([tuple(c), tuple(c + e * s * 0.4 + n * 3.6), tuple(c + e * s), tuple(c + e * s * 0.4 - n * 3.6)], fill=grey)
                y -= step
        im = im.filter(ImageFilter.GaussianBlur(1.3 if few == 3 else 0.4))
    d = ImageDraw.Draw(im)
    _seal(d, w * 0.625, h * 0.90, 12)
    return im


def _writing(w, h, turn):
    """Two lines of Wang Wei, from the right to the left."""
    im = _image(_ink_paper(w, h, turn))
    d = ImageDraw.Draw(im)
    font = ImageFont.truetype(str(BRUSH), 46)
    for col, line in ((0.835, "行到水窮處"), (0.50, "坐看雲起時")):
        for k, c in enumerate(line):
            d.text((w * col + turn.uniform(-3, 3), h * (0.13 + 0.185 * k) + turn.uniform(-2, 2)), c, font=font, fill=(26, 26, 28), anchor="mm", stroke_width=1, stroke_fill=(26, 26, 28))
    font = ImageFont.truetype(str(BRUSH), 20)
    for k, c in enumerate("王摩詰句甲辰秋書"):
        d.text((w * 0.19, h * 0.12 + 22 * k), c, font=font, fill=(34, 34, 36), anchor="mm")
    _seal(d, w * 0.16, h * 0.12 + 176, 20)
    dry = np.clip(_cloud(turn, w, h, 7, 3) * 2.2 - 0.9, 0, 0.6)[..., None]  # the brush runs dry
    a = np.asarray(im, float)
    return _image(a * (1 - dry) + np.array(PAPER) * dry).filter(ImageFilter.GaussianBlur(0.5))


def _brick_house(w, h, turn):
    """Water colours: a hall of red brick behind trees."""
    im = _image(_sky(w, h, (176, 206, 226), (246, 240, 226), turn, 0.8, (252, 252, 250)))
    d = ImageDraw.Draw(im)
    p = lambda u, v: (u * w, v * h)
    d.polygon([p(0, 0.76), p(1, 0.70), p(1, 1), p(0, 1)], fill=(176, 196, 124))
    d.polygon([p(0.40, 0.735), p(0.56, 0.725), p(0.86, 1), p(0.34, 1)], fill=(226, 212, 186))
    d.polygon([p(0.12, 0.36), p(0.70, 0.30), p(0.70, 0.725), p(0.12, 0.755)], fill=(190, 92, 70))
    d.polygon([p(0.70, 0.30), p(0.92, 0.38), p(0.92, 0.712), p(0.70, 0.725)], fill=(140, 66, 58))
    d.polygon([p(0.10, 0.365), p(0.20, 0.27), p(0.66, 0.20), p(0.72, 0.30)], fill=(108, 92, 92))
    d.polygon([p(0.66, 0.20), p(0.72, 0.30), p(0.94, 0.385), p(0.86, 0.29)], fill=(84, 72, 76))
    for row in range(2):
        for k in range(7):
            u, slope = 0.16 + 0.075 * k, -0.052 * (0.075 * k) / 0.58
            top = 0.415 + 0.165 * row + slope * 2
            d.polygon([p(u, top), p(u + 0.042, top - 0.004), p(u + 0.042, top + 0.098), p(u, top + 0.10)], fill=(238, 232, 216))
            d.polygon([p(u + 0.006, top + 0.008), p(u + 0.036, top + 0.004), p(u + 0.036, top + 0.09), p(u + 0.006, top + 0.092)], fill=(84, 108, 124))
    d.rectangle((*p(0.445, 0.60), *p(0.505, 0.735)), fill=(70, 50, 46))
    for u, v, r in ((0.05, 0.84, 0.13), (0.95, 0.80, 0.15), (0.74, 0.76, 0.06), (0.27, 0.78, 0.045)):
        _tree(d, u * w, v * h, r * w, turn, [(62, 96, 66), (96, 132, 72), (140, 168, 88), (190, 204, 120)])
    a = np.asarray(im.filter(ImageFilter.GaussianBlur(1.4)), float)
    wash = 1 + 0.16 * _cloud(turn, w, h, 50, 18, 6)[..., None]
    edge = np.asarray(im.convert("L").filter(ImageFilter.FIND_EDGES).filter(ImageFilter.GaussianBlur(0.7)), float)[..., None]
    a = a * wash * (1 - 0.35 * np.clip(edge / 120, 0, 1)) * 0.86 + 0.14 * 246
    y, x = np.mgrid[0:h, 0:w]
    rag = 13 + 6 * _cloud(turn, w, h, 30, 9)
    out = (np.minimum(np.minimum(x, w - 1 - x), np.minimum(y, h - 1 - y)) < rag)[..., None]
    return _canvas(_image(np.where(out, (244, 240, 230), a)), turn, 3)


def _flowers(w, h, turn):
    y, x = np.mgrid[0:h, 0:w] / h
    a = np.where((y > 0.74)[..., None], np.array((120, 84, 56.0)), np.array((72, 84, 78.0))) * (0.75 + 0.5 * np.clip(1 - np.hypot(x - 0.4, y - 0.35), 0, 1))[..., None]
    im = _image(a)
    d = ImageDraw.Draw(im)
    p = lambda u, v: (u * h, v * h)
    d.ellipse((*p(0.50, 0.83), *p(1.02, 0.92)), fill=(74, 50, 36))
    d.polygon([p(0.50, 0.55), p(0.74, 0.55), p(0.80, 0.70), p(0.74, 0.88), p(0.50, 0.88), p(0.44, 0.70)], fill=(70, 108, 140))
    d.polygon([p(0.50, 0.55), p(0.56, 0.55), p(0.53, 0.70), p(0.56, 0.88), p(0.50, 0.88), p(0.44, 0.70)], fill=(140, 176, 196))
    for _ in range(40):
        a, s = turn.uniform(3.3, 6.1), turn.uniform(0.18, 0.44)
        d.line((*p(0.62, 0.56), *p(0.62 + np.cos(a) * s, 0.52 + np.sin(a) * s)), fill=[(50, 80, 48), (92, 116, 60)][int(turn.integers(2))], width=3)
    for u, v, r, tone in ((0.42, 0.34, 0.10, (222, 96, 84)), (0.62, 0.20, 0.11, (240, 226, 206)), (0.82, 0.32, 0.105, (230, 158, 60)), (0.58, 0.40, 0.095, (236, 188, 190)), (0.74, 0.47, 0.075, (206, 70, 74)), (0.46, 0.50, 0.07, (238, 214, 120)), (0.80, 0.16, 0.06, (178, 130, 178)), (0.34, 0.21, 0.055, (244, 236, 220))):
        for ring, shade in ((1.0, 0.72), (0.72, 0.92), (0.42, 1.08)):
            for t in np.arange(9) * 0.698 + ring * 3:
                q = r * ring * 0.42
                c = p(u + np.cos(t) * r * ring * 0.62, v + np.sin(t) * r * ring * 0.55)
                d.ellipse((c[0] - q * h, c[1] - q * h, c[0] + q * h, c[1] + q * h), fill=tuple(int(min(255, k * shade * turn.uniform(0.9, 1.08))) for k in tone))
        c, q = p(u, v), r * 0.22 * h
        d.ellipse((c[0] - q, c[1] - q, c[0] + q, c[1] + q), fill=(150, 104, 40))
    for u, v in ((0.28, 0.84), (0.95, 0.80), (1.02, 0.86)):  # fruit on the table
        c = p(u, v)
        d.ellipse((c[0] - 14, c[1] - 13, c[0] + 14, c[1] + 13), fill=(196, 116, 44))
        d.ellipse((c[0] - 9, c[1] - 10, c[0] + 2, c[1]), fill=(236, 176, 92))
    return _canvas(_dabs(im, turn, (10, 5, 3), 11), turn)


def _old_street(w, h, turn):
    """A street with arcades and rickshaws, as on glass plates of the thirties."""
    im = _image(_sky(w, h, (178, 178, 178), (236, 236, 236), turn, 0.5))
    d = ImageDraw.Draw(im)
    p = lambda u, v: (u * w, v * h)
    eye, far = 0.60, 0.55
    d.polygon([p(0, 1), p(1, 1), p(1, 0.80), p(far + 0.02, eye + 0.01), p(far - 0.02, eye + 0.01), p(0, 0.86)], fill=(166, 160, 150))
    for side in (0, 1):
        at = lambda t: (far - 0.02) * (1 - t) if side == 0 else (far + 0.02) + (1 - far - 0.02) * t
        edges = [0.12, 0.20, 0.31, 0.46, 0.68, 1.0]
        for k, (s, t) in enumerate(zip(edges, edges[1:])):
            u, v = at(s), at(t)
            tall = 0.50 + 0.09 * ((k * 7 + side * 3) % 4) / 3
            top = lambda q: eye - tall * q
            low = lambda q: eye + 0.24 * q
            tone = 150 + 22 * ((k * 5 + side) % 3) - (46 if side else 0)
            d.polygon([p(u, top(s)), p(v, top(t)), p(v, low(t)), p(u, low(s))], fill=(tone,) * 3)
            d.polygon([p(u, eye - 0.01 * s), p(v, eye - 0.01 * t), p(v, low(t)), p(u, low(s))], fill=(44, 44, 44))
            for f in (0.02, 0.98):
                q = s + (t - s) * f
                d.line((*p(at(q), eye - 0.03 * q), *p(at(q), low(q))), fill=(tone + 16,) * 3, width=max(2, int(9 * q)))
            for f in (0.22, 0.50, 0.78):
                a, b = s + (t - s) * (f - 0.08), s + (t - s) * (f + 0.08)
                d.polygon([p(at(a), eye - tall * 0.72 * a), p(at(b), eye - tall * 0.72 * b), p(at(b), eye - tall * 0.30 * b), p(at(a), eye - tall * 0.30 * a)], fill=(58, 58, 58))
            d.line((*p(u, top(s)), *p(v, top(t))), fill=(210,) * 3, width=3)
            q = s + (t - s) * 0.5  # a sign that stands out into the street
            d.rectangle((*p(at(q) + (0.0 if side == 0 else -0.05 * q), eye - tall * 0.66 * q), *p(at(q) + (0.05 * q if side == 0 else 0), eye - tall * 0.22 * q)), fill=(228,) * 3 if k % 2 else (70,) * 3)
    for u, v, s in ((0.47, 0.74, 0.7), (0.62, 0.69, 0.5), (0.36, 0.84, 1.0), (0.70, 0.80, 0.85), (0.54, 0.66, 0.35)):  # people from behind
        x, y = p(u, v)
        d.polygon([(x - 7 * s, y), (x - 9 * s, y - 34 * s), (x + 9 * s, y - 34 * s), (x + 7 * s, y)], fill=(48,) * 3 if s != 0.7 else (190,) * 3)
        d.ellipse((x - 5 * s, y - 45 * s, x + 5 * s, y - 34 * s), fill=(60,) * 3)
        d.polygon([(x - 11 * s, y - 41 * s), (x, y - 49 * s), (x + 11 * s, y - 41 * s)], fill=(206,) * 3)
        d.line((x + 6, y + 1, x + 40 * s, y + 5 * s), fill=(120,) * 3, width=int(4 * s) + 1)
    return _photograph(im, turn, (244, 240, 232))


def _harbour(w, h, turn):
    a = _sky(w, h, (70, 92, 142), (250, 186, 120), turn, 0.85, (250, 160, 116))
    y, x = np.mgrid[0:h, 0:w]
    y, x = y / h, x / w
    a[y > 0.52] = 0
    _hills(a[: int(h * 0.55)], turn, [(0.96, 0.28, (110, 96, 128), (150, 118, 130))])
    sea = np.array((52, 76, 110.0)) * (1 - 0.25 * y[..., None]) + np.array((236, 170, 110.0)) * (np.exp(-((x - 0.60) / (0.05 + 0.32 * np.clip(y - 0.5, 0, 1))) ** 2) * 0.8 * (np.sin(y * 210 + 5 * np.sin(x * 23)) > -0.2))[..., None]
    im = _image(np.where((y > 0.52)[..., None], sea, a))
    d = ImageDraw.Draw(im)
    d.ellipse((w * 0.57, h * 0.375, w * 0.63, h * 0.45), fill=(255, 236, 180))
    for u, v, s, tone in ((0.24, 0.80, 1.5, (170, 60, 48)), (0.46, 0.66, 0.8, (60, 104, 110)), (0.82, 0.70, 1.05, (214, 206, 190))):
        X, Y = w * u, h * v
        d.polygon([(X - 44 * s, Y - 12 * s), (X + 48 * s, Y - 18 * s), (X + 34 * s, Y + 5 * s), (X - 36 * s, Y + 5 * s)], fill=tone)
        d.line((X - 44 * s, Y - 12 * s, X + 48 * s, Y - 18 * s), fill=(240, 226, 196), width=2)
        d.rectangle((X - 18 * s, Y - 32 * s, X + 6 * s, Y - 14 * s), fill=(226, 214, 190))
        d.rectangle((X - 14 * s, Y - 28 * s, X - 1 * s, Y - 21 * s), fill=(46, 56, 74))
        d.line((X + 12 * s, Y - 14 * s, X + 12 * s, Y - 66 * s), fill=(60, 44, 40), width=2)
        d.line((X + 12 * s, Y - 64 * s, X + 44 * s, Y - 18 * s), fill=(90, 74, 66), width=1)
        for k in range(5):  # what the water gives back
            d.line((X - (34 - k * 3) * s, Y + (9 + 5 * k) * s, X + (30 - k * 4) * s, Y + (9 + 5 * k) * s), fill=tuple(int(c * (0.55 - 0.05 * k)) + 20 for c in tone), width=2)
    return _canvas(_dabs(im, turn, (11, 6, 3)), turn)


def _bridge(w, h, turn):
    """A steel bridge over a river in the hills, on a brown photograph."""
    a = _sky(w, h, (190,) * 3, (232,) * 3, turn, 0.4)
    _hills(a, turn, [(0.56, 0.34, (158,) * 3, (190,) * 3), (0.62, 0.22, (112,) * 3, (142,) * 3), (0.68, 0.10, (74,) * 3, (96,) * 3)])
    y, x = np.mgrid[0:h, 0:w]
    y, x = y / h, x / w
    river = np.abs(x - 0.52 - 0.10 * np.sin((y - 0.68) * 7)) < 0.10 + (y - 0.68) * 0.75
    stones = 116 + 44 * _cloud(turn, w, h, 9, 5, 3)
    a = np.where((y > 0.68)[..., None], np.where(river, 196 - 40 * (y - 0.68) + 14 * np.sin(y * 260), stones)[..., None], a)
    im = _image(a * np.ones(3))
    d = ImageDraw.Draw(im)
    p = lambda u, v: (u * w, v * h)
    for u in (0.02, 0.335, 0.65, 0.965):
        d.polygon([p(u - 0.018, 0.56), p(u + 0.018, 0.56), p(u + 0.028, 0.80), p(u - 0.028, 0.80)], fill=(150,) * 3)
        d.polygon([p(u + 0.006, 0.56), p(u + 0.018, 0.56), p(u + 0.028, 0.80), p(u + 0.010, 0.80)], fill=(92,) * 3)
    for s in range(3):  # three trusses with crossed bars
        u0, u1 = 0.02 + 0.315 * s, 0.335 + 0.315 * s
        for v in (0.445, 0.55):
            d.line((*p(u0, v), *p(u1, v)), fill=(38,) * 3, width=4)
        for k in range(8):
            a0, a1 = u0 + (u1 - u0) * k / 8, u0 + (u1 - u0) * (k + 1) / 8
            d.line((*p(a0, 0.445), *p(a0, 0.55)), fill=(44,) * 3, width=2)
            d.line((*p(a0, 0.445 if k % 2 else 0.55), *p(a1, 0.55 if k % 2 else 0.445)), fill=(44,) * 3, width=2)
    d.rectangle((*p(0.36, 0.488), *p(0.44, 0.545)), fill=(30,) * 3)  # an engine with two cars and steam
    d.rectangle((*p(0.42, 0.468), *p(0.44, 0.49)), fill=(30,) * 3)
    d.rectangle((*p(0.37, 0.462), *p(0.38, 0.49)), fill=(30,) * 3)
    for u in (0.45, 0.555):
        d.rectangle((*p(u, 0.482), *p(u + 0.10, 0.545)), fill=(70,) * 3)
        for k in range(5):
            d.rectangle((*p(u + 0.008 + 0.019 * k, 0.495), *p(u + 0.020 + 0.019 * k, 0.515)), fill=(190,) * 3)
    for k in range(16):
        r = 0.012 + 0.0032 * k
        c = p(0.378 + 0.013 * k, 0.445 - 0.009 * k + turn.uniform(-0.01, 0.01))
        d.ellipse((c[0] - r * w, c[1] - r * w * 0.8, c[0] + r * w, c[1] + r * w * 0.8), fill=(236 - 2 * k,) * 3)
    return _photograph(im, turn, (232, 206, 164))


def _woodcut(w, h, turn):
    """Terraces and a village under a mountain, cut in wood: black on paper with a red sun."""
    a = np.empty((h, w, 3))
    a[:] = (236, 228, 208)
    y, x = np.mgrid[0:h, 0:w].astype(float)
    Y, X = y / h, x / w
    a[np.hypot(x - w * 0.72, y - h * 0.22) < h * 0.115] = (196, 52, 36)
    black = np.zeros((h, w), bool)
    black |= (np.sin(Y * 150 + 3 * np.sin(X * 9)) > 0.55) & (Y < 0.34) & (np.hypot(x - w * 0.72, y - h * 0.22) > h * 0.15)
    top = 0.44 - 0.34 * np.exp(-np.abs((X - 0.34) / 0.20) ** 1.5) - 0.10 * np.exp(-np.abs((X - 0.82) / 0.12) ** 1.6) + _waves(X, turn, (0.010, 8), (0.006, 21))
    m = (Y > top) & (Y < 0.56)
    black = np.where(m, np.sin((X - 0.34) * 170 + (Y - top) * 60 * np.sign(X - 0.34)) > -0.5 + 1.5 * (X < 0.34) * (1 - (Y - top)), black)
    black |= np.abs(Y - top) < 0.008
    for k in range(7):  # the banks of the terraces
        line = 0.56 + 0.0085 * (k + 1) ** 2 + _waves(X, turn, (0.012 + 0.003 * k, 1.6), (0.005, 4.2))
        m = Y > line
        black = np.where(m, (np.sin((X + 0.2 * k) * (190 - 18 * k)) > 0.80 - 0.10 * k) & (Y > line + 0.02 + 0.006 * k), black)
        black |= np.abs(Y - line) < 0.004 + 0.0014 * k
    a[black] = (26, 24, 26)
    im = _image(a)
    d = ImageDraw.Draw(im)
    for u, v, s in ((0.60, 0.63, 0.8), (0.70, 0.655, 1.0), (0.79, 0.63, 0.75), (0.22, 0.80, 1.6)):
        X0, Y0 = u * w, v * h
        d.rectangle((X0 - 13 * s, Y0 - 12 * s, X0 + 13 * s, Y0 + 5 * s), fill=(236, 228, 208), outline=(26, 24, 26), width=2)
        d.polygon([(X0 - 19 * s, Y0 - 10 * s), (X0 - 10 * s, Y0 - 24 * s), (X0 + 10 * s, Y0 - 24 * s), (X0 + 19 * s, Y0 - 10 * s)], fill=(26, 24, 26))
        for q in (-6, 0, 6):
            d.line((X0 + q * s, Y0 - 22 * s, X0 + q * 1.5 * s, Y0 - 12 * s), fill=(236, 228, 208), width=1)
        d.rectangle((X0 - 3 * s, Y0 - 5 * s, X0 + 3 * s, Y0 + 5 * s), fill=(26, 24, 26))
    a = np.asarray(im, float)
    worn = _cloud(turn, w, h, 4, 2)[..., None] > 0.62  # where the block held no ink
    return _canvas(_image(np.where(worn, a * 0.35 + np.array((236, 228, 208)) * 0.65, a)), turn, 3)


def _map(w, h, turn):
    """An old map of hills, rivers and roads around a small town."""
    a = np.empty((h, w, 3))
    a[:] = (224, 208, 170)
    a *= 1 + 0.07 * _cloud(turn, w, h, 90, 30, 8)[..., None]
    land = _cloud(turn, w, h, 110, 60, 34)
    y, x = np.mgrid[0:h, 0:w]
    land = land + (x / w - 0.42) * 0.9 - 0.5 * np.exp(-((x / w) / 0.12) ** 2) + 0.45 * np.exp(-((x / w - 0.44) ** 2 + (y / h - 0.52) ** 2) / 0.03)
    dy, dx = np.gradient(land)
    line = np.abs((land * 14) % 1 - 0.5) / np.maximum(np.hypot(dx, dy) * 14, 1e-4) < 0.55
    a[line & (land > 0.0)] = (164, 116, 72)
    a = np.where((land > 0.30)[..., None], a * (0.93, 0.97, 0.86), a)
    a[(land < -0.50) & (x < w * 0.3)] = (166, 188, 184)  # the sea in the west
    a[(np.abs(land + 0.50) < 0.012) & (x < w * 0.3)] = (60, 74, 84)
    im = _image(a)
    d = ImageDraw.Draw(im)
    for v, s in ((0.30, 1.0), (0.72, 2.2)):  # two rivers
        d.line([(w * t, h * (v + 0.06 * np.sin(t * 7 + s) + 0.03 * np.sin(t * 17 + s * 3))) for t in np.linspace(0.08, 0.98, 50)], fill=(92, 128, 146), width=4)
    d.line([(w * t, h * (0.95 - 0.86 * t + 0.05 * np.sin(t * 8))) for t in np.linspace(0.16, 0.95, 40)], fill=(150, 48, 40), width=3)
    rail = [(w * (0.30 + 0.12 * t + 0.03 * np.sin(t * 6)), h * t) for t in np.linspace(0, 1, 60)]
    d.line(rail, fill=(40, 36, 36), width=3)
    d.line(rail[::2], fill=(224, 208, 170), width=1)
    for _ in range(70):  # the blocks of the town
        u, v = turn.normal(0.44, 0.055), turn.normal(0.52, 0.06)
        d.rectangle((w * u, h * v, w * u + turn.uniform(3, 8), h * v + turn.uniform(3, 7)), fill=(74, 56, 50))
    font = ImageFont.truetype(str(BRUSH), 17)
    for u, v, name in ((0.52, 0.37, "舊城"), (0.70, 0.20, "東山"), (0.78, 0.62, "南坑"), (0.06, 0.48, "海"), (0.58, 0.82, "竹仔"), (0.20, 0.14, "港口")):
        d.text((w * u, h * v), name, font=font, fill=(40, 34, 32))
    d.rectangle((5, 5, w - 6, h - 6), outline=(70, 56, 44), width=2)
    d.rectangle((9, 9, w - 10, h - 10), outline=(70, 56, 44), width=1)
    d.rectangle((w * 0.72, h * 0.86, w * 0.94, h * 0.93), fill=(232, 220, 188), outline=(70, 56, 44))
    for k in range(4):
        d.rectangle((w * (0.74 + 0.045 * k), h * 0.885, w * (0.785 + 0.045 * k), h * 0.90), fill=(40, 36, 36) if k % 2 else (232, 220, 188), outline=(40, 36, 36))
    a = np.asarray(im, float)
    for u in (0.25, 0.5, 0.75):  # folds
        a[:, int(w * u) - 1: int(w * u) + 1] *= 0.90
    a[h // 2 - 1: h // 2 + 1] *= 0.90
    return _canvas(_image(a), turn, 3)


def _rain(w, h, turn):
    """A street on an evening of rain: lamps, umbrellas and their light on the wet ground."""
    y, x = np.mgrid[0:h, 0:w]
    y, x = y / h, x / w
    a = np.array((44, 58, 84.0)) * (1 - 0.3 * y[..., None]) + np.array((214, 150, 92.0)) * np.exp(-((x - 0.5) / 0.16) ** 2 - ((y - 0.46) / 0.16) ** 2)[..., None]
    im = _image(a)
    d = ImageDraw.Draw(im)
    p = lambda u, v: (u * w, v * h)
    for side in (-1, 1):
        for k, (s, t) in enumerate(((0.10, 0.17), (0.17, 0.28), (0.28, 0.50))):
            tone = np.array((46, 46, 62)) + 9 * k
            d.polygon([p(0.5 + side * s, 0.50 - s * 1.0), p(0.5 + side * t, 0.50 - t * 1.05), p(0.5 + side * t, 0.55 + t * 0.55), p(0.5 + side * s, 0.55 + s * 0.55)], fill=tuple(int(v) for v in tone))
            for _ in range(9):
                q = turn.uniform(s + 0.01, t - 0.01)
                v = 0.50 - q * turn.uniform(-0.2, 0.9)
                r = 0.045 * q
                d.rectangle((*p(0.5 + side * q - r, v - r * 2), *p(0.5 + side * q + r, v + r)), fill=[(250, 206, 120), (238, 156, 84), (120, 160, 186)][int(turn.integers(3))])
            q = (s + t) / 2
            d.rectangle((*p(0.5 + side * q - 0.05 * q, 0.55 + q * 0.12), *p(0.5 + side * q + 0.16 * q, 0.55 + q * 0.5)), fill=(252, 214, 140))
    d.polygon([p(0.40, 0.60), p(0.60, 0.60), p(1, 0.83), p(1, 1), p(0, 1), p(0, 0.83)], fill=(50, 58, 76))
    for _ in range(150):  # light on the wet ground
        v = turn.uniform(0.62, 1)
        u = 0.5 + turn.normal(0, 0.10 + (v - 0.6) * 0.7)
        d.line((*p(u, v), *p(u + turn.uniform(0.01, 0.05), v)), fill=[(236, 170, 92), (252, 214, 140), (108, 130, 160), (190, 90, 70)][int(turn.integers(4))], width=2)
    for u, v, s, tone in ((0.36, 0.90, 1.5, (190, 48, 44)), (0.60, 0.80, 1.0, (54, 96, 130)), (0.49, 0.70, 0.55, (226, 196, 120)), (0.74, 0.92, 1.45, (62, 62, 74)), (0.54, 0.69, 0.5, (120, 140, 120))):
        X, Y = p(u, v)
        d.polygon([(X - 9 * s, Y - 44 * s), (X + 9 * s, Y - 44 * s), (X + 12 * s, Y - 14 * s), (X - 12 * s, Y - 14 * s)], fill=(38, 38, 50))
        for o in (-5, 4):
            d.line((X + o * s, Y - 14 * s, X + o * s, Y), fill=(28, 28, 38), width=max(1, int(5 * s)))
        d.pieslice((X - 26 * s, Y - 74 * s, X + 26 * s, Y - 26 * s), 180, 360, fill=tone)
        d.line((X - 26 * s, Y - 50 * s, X, Y - 74 * s), fill=tuple(min(255, c + 60) for c in tone), width=2)
        d.line((X, Y + 4, X, Y + 30 * s), fill=tuple(int(c * 0.6) for c in tone), width=int(16 * s))
    return _canvas(_dabs(im, turn, (9, 5, 3), 12), turn)


WORKS = (_oil_fields, _shapes, _ink_hills, _brick_house, _flowers, _old_street, _bamboo, _harbour, _bridge, _woodcut, _writing, _map, _rain)


def draw(k: int, w: int, h: int, turn) -> Image.Image:
    return WORKS[k](w, h, turn).convert("RGB")


# ---------------------------------------------------------------- tall ones, for scrolls and narrow frames

def _stroke(d, points, wide, tone) -> None:
    """One pull of the brush through a few points: wide is its width at the start, in the middle and at the end."""
    p = np.asarray(points, float)
    t = np.linspace(0, 1, 40)
    if len(p) == 3:
        q = ((1 - t) ** 2)[:, None] * p[0] + (2 * t * (1 - t))[:, None] * p[1] + (t ** 2)[:, None] * p[2]
    else:
        q = np.c_[[np.interp(t, np.linspace(0, 1, len(p)), p[:, k]) for k in (0, 1)]].T
    r = np.interp(t, (0, 0.5, 1), wide) / 2
    for a, b, s in zip(q[:-1], q[1:], r):
        d.line((*a, *b), fill=tone, width=max(1, int(round(2 * s))))
        d.ellipse((a[0] - s, a[1] - s, a[0] + s, a[1] + s), fill=tone)


def _wash(im: Image.Image, shape, tone, soft: float, turn, rough: float = 0.5) -> Image.Image:
    """Thin ink inside a shape that shape(d) draws, uneven as water leaves it."""
    w, h = im.size
    m = Image.new("L", (w, h), 0)
    shape(ImageDraw.Draw(m))
    m = np.asarray(m.filter(ImageFilter.GaussianBlur(soft)), float) / 255 * np.clip(0.75 + rough * _cloud(turn, w, h, 18, 7), 0, 1)
    return _image(np.asarray(im, float) * (1 - m[..., None]) + np.array(tone, float) * m[..., None])


def _lines(d, x: float, y: float, text: str, size: int) -> None:
    font = ImageFont.truetype(str(BRUSH), size)
    for k, c in enumerate(text):
        d.text((x, y + size * 1.08 * k), c, font=font, fill=(40, 40, 42))
    _seal(d, x + 1, y + size * 1.08 * len(text) + 4, size - 2)


def _orchid(w, h, turn):
    im = _image(_ink_paper(w, h, turn))
    rock = [(0, 0.80), (0.10, 0.70), (0.22, 0.73), (0.30, 0.66), (0.40, 0.76), (0.52, 0.82), (0.60, 0.93), (0.60, 1.0), (0, 1.0)]
    im = _wash(im, lambda d: d.polygon([(w * u, h * v) for u, v in rock], fill=150), (70, 72, 74), 5, turn, 1.4)
    foot = np.array([w * 0.42, h * 0.78])
    for tone, few in (((150, 148, 138), 7), ((44, 46, 48), 9)):
        d = ImageDraw.Draw(im)
        for _ in range(few):
            a, s = turn.uniform(-1.25, 1.25), turn.uniform(0.42, 0.78) * h
            top = foot + np.array([np.sin(a) * s * 0.75, -np.cos(a) * s * 0.85])
            _stroke(d, (foot + turn.uniform(-9, 9, 2), foot + np.array([np.sin(a) * s * 0.10, -s * 0.62]), top + (np.sign(a) * 14, turn.uniform(10, 50))), (2, 5.5, 0.8), tone)
        for u, v in ((0.30, 0.42), (0.62, 0.36), (0.50, 0.50)) if few == 9 else ():
            c = np.array([w * u, h * v])
            _stroke(d, (foot, (foot + c) / 2 + (6, 0), c), (2, 2, 1.5), (90, 92, 88))
            for a in (-1.5, -0.7, 0.0, 0.8, 1.6):
                _stroke(d, (c, c + 11 * np.array([np.sin(a), -np.cos(a)]) + (0, 2), c + 20 * np.array([np.sin(a * 1.1), -np.cos(a * 1.1)])), (2, 6, 1), (146, 142, 130))
            d.ellipse((c[0] - 2, c[1] - 3, c[0] + 2, c[1] + 1), fill=(30, 30, 32))
    _lines(ImageDraw.Draw(im), w * 0.86, h * 0.06, "幽谷", 15)
    return im.filter(ImageFilter.GaussianBlur(0.35))


def _plum(w, h, turn):
    im = _image(_ink_paper(w, h, turn))
    d = ImageDraw.Draw(im)
    twigs = [[(-0.05, 0.96), (0.16, 0.80), (0.24, 0.62), (0.44, 0.50), (0.52, 0.34), (0.74, 0.24), (0.80, 0.08)], [(0.24, 0.62), (0.14, 0.46), (0.20, 0.30), (0.12, 0.16)], [(0.44, 0.50), (0.66, 0.52), (0.84, 0.44), (0.98, 0.47)],
             [(0.52, 0.34), (0.46, 0.20), (0.54, 0.08)], [(0.16, 0.80), (0.40, 0.76), (0.56, 0.68), (0.72, 0.70)]]
    for k, twig in enumerate(twigs):
        q = [(w * u + turn.uniform(-4, 4), h * v + turn.uniform(-4, 4)) for u, v in twig]
        _stroke(d, q, (17, 9, 3) if k == 0 else (6, 4, 1), (46, 44, 44))
    im = _wash(im, lambda d: d.line([(w * u + 5, h * v) for u, v in twigs[0][:5]], fill=150, width=7), PAPER, 2, turn, 1.6)  # light on the bark
    d = ImageDraw.Draw(im)
    for twig in twigs:
        for (a, b), (c, e) in zip(twig[1:-1], twig[2:]):
            for t in turn.uniform(0, 1, 3):
                x, y = w * (a + (c - a) * t) + turn.uniform(-9, 9), h * (b + (e - b) * t) + turn.uniform(-9, 9)
                r = turn.uniform(4.5, 7.5)
                if turn.random() < 0.25:
                    d.ellipse((x - 3, y - 3, x + 3, y + 3), fill=(176, 58, 62))
                    continue
                for s in range(5):
                    q = 1.257 * s + x
                    u, v = x + np.cos(q) * r * 0.9, y + np.sin(q) * r * 0.9
                    d.ellipse((u - r * 0.72, v - r * 0.72, u + r * 0.72, v + r * 0.72), fill=[(206, 96, 98), (222, 134, 132), (190, 70, 76)][s % 3])
                d.ellipse((x - 1.6, y - 1.6, x + 1.6, y + 1.6), fill=(240, 214, 140))
    _lines(d, w * 0.84, h * 0.74, "暗香", 16)
    return im.filter(ImageFilter.GaussianBlur(0.35))


def _lotus(w, h, turn):
    im = _image(_ink_paper(w, h, turn))
    for u, v, r, dark in ((0.30, 0.70, 0.36, 120), (0.78, 0.82, 0.30, 90), (0.66, 0.50, 0.24, 170), (0.12, 0.44, 0.18, 200)):
        x, y, a = w * u, h * v, turn.uniform(0, 6.28)
        d = ImageDraw.Draw(im)
        _stroke(d, ((x, y), (x + 8, (y + h) / 2), (x - 4, h * 1.02)), (3, 4, 4), (96, 100, 90))
        im = _wash(im, lambda d, x=x, y=y, r=r, dark=dark: d.ellipse((x - w * r, y - w * r * 0.55, x + w * r, y + w * r * 0.55), fill=235), (dark * 0.42, dark * 0.46, dark * 0.42), 3, turn, 1.0)
        d = ImageDraw.Draw(im)
        for t in np.arange(11) * 0.571 + a:
            d.line((x, y, x + np.cos(t) * w * r * 0.92, y + np.sin(t) * w * r * 0.5), fill=(150, 152, 138), width=1)
    d = ImageDraw.Draw(im)
    for u, v, s in ((0.46, 0.27, 1.0), (0.86, 0.33, 0.55)):
        x, y = w * u, h * v
        _stroke(d, ((x, y), (x + 6, h * 0.6), (x - 3, h * 1.02)), (3, 3, 3), (84, 96, 80))
        for a, light in ((-1.15, 0), (1.15, 0), (-0.72, 10), (0.72, 10), (-0.35, 20), (0.35, 20), (0.0, 30)):
            tip = np.array([x + np.sin(a) * 44 * s, y - np.cos(a) * 46 * s])
            side = np.array([np.cos(a), np.sin(a)]) * 11 * s
            m = (np.array([x, y]) + tip) / 2
            d.polygon([(x, y), tuple(m + side), tuple(tip), tuple(m - side)], fill=(214 + light // 2, 140 + 2 * light, 144 + 2 * light), outline=(150, 70, 78))
    _lines(d, w * 0.08, h * 0.06, "清蓮", 16)
    return im.filter(ImageFilter.GaussianBlur(0.4))


def _sparrows(w, h, turn):
    im = _image(_ink_paper(w, h, turn))
    d = ImageDraw.Draw(im)
    _stroke(d, [(w * u, h * v) for u, v in ((-0.05, 0.50), (0.25, 0.56), (0.55, 0.53), (0.80, 0.60), (1.04, 0.57))], (9, 6, 2), (54, 50, 48))
    for u, v, a in ((0.20, 0.55, 2.2), (0.45, 0.54, 0.7), (0.70, 0.57, 2.0), (0.62, 0.55, -0.6)):
        q = np.array([w * u, h * v])
        _stroke(d, (q, q + (np.cos(a) * 30, np.sin(a) * 30), q + (np.cos(a) * 46 + 6, np.sin(a) * 62)), (3, 2, 1), (64, 60, 56))
        for _ in range(5):
            c, b, s = q + (np.cos(a) * turn.uniform(20, 52), np.sin(a) * turn.uniform(20, 62)), turn.uniform(0.3, 2.8), turn.uniform(14, 24)
            _stroke(d, (c, c + s * 0.5 * np.array([np.cos(b), np.sin(b)]) + (3, 0), c + s * np.array([np.cos(b), np.sin(b)])), (1, 7, 1), (118, 122, 104))
    for x, y, look, s in ((w * 0.34, h * 0.50, 1, 1.0), (w * 0.50, h * 0.495, -1, 0.92), (w * 0.80, h * 0.545, -1, 1.0)):
        _stroke(d, ((x - look * 14 * s, y + 4 * s), (x - look * 30 * s, y + 14 * s), (x - look * 44 * s, y + 24 * s)), (8 * s, 6 * s, 4 * s), (74, 58, 46))
        d.ellipse((x - 18 * s, y - 15 * s, x + 18 * s, y + 14 * s), fill=(196, 184, 160))
        d.chord((x - 19 * s, y - 17 * s, x + 17 * s, y + 13 * s), 190 if look > 0 else 170, 350 if look > 0 else 10, fill=(122, 92, 66))
        c = x + look * 14 * s
        d.ellipse((c - 11 * s, y - 25 * s, c + 11 * s, y - 4 * s), fill=(134, 88, 58))
        d.chord((c - 10 * s, y - 20 * s, c + 10 * s, y - 3 * s), 10, 170, fill=(224, 214, 192))
        d.ellipse((c + look * 3 - 1.6, y - 17 * s, c + look * 3 + 1.6, y - 14 * s), fill=(20, 20, 22))
        d.polygon([(c + look * 9 * s, y - 17 * s), (c + look * 18 * s, y - 13 * s), (c + look * 9 * s, y - 11 * s)], fill=(44, 40, 38))
        for k in (-4, 4):
            d.line((x + k, y + 12 * s, x + k, y + 22 * s), fill=(70, 52, 44), width=1)
    _lines(d, w * 0.84, h * 0.08, "三友", 16)
    return im.filter(ImageFilter.GaussianBlur(0.4))


def _waterfall(w, h, turn):
    a = _ink_paper(w, h, turn)
    y, x = np.mgrid[0:h, 0:w].astype(float)
    x, y = x / w, y / h
    grain = _cloud(turn, w, h, 26, 11, 5)
    fall = 0.54 + 0.03 * np.sin(y * 9)
    for side, top, dark in ((-1, 0.10, 0.62), (1, 0.20, 0.50), (-1, 0.52, 0.80), (1, 0.60, 0.72)):
        away = (x - fall) * side
        line = top + 0.30 * np.clip(away, 0, 1) * (0.4 if top < 0.4 else 1) - 0.10 * np.exp(-((away - 0.22) / 0.12) ** 2) + _waves(x, turn, (0.02, 7), (0.012, 19))
        inside = (away > 0.045 + 0.02 * grain) & (y > line)
        folds = 0.5 + 0.5 * np.sin(away * 34 + y * 10 + grain * 6)
        ink = np.clip(dark * inside * (0.30 + 0.75 * folds * (0.6 + 0.6 * grain)) * np.clip(1.25 - (y - line) * (1.6 if top < 0.4 else 0.7), 0.12, 1), 0, 0.92)
        a = a * (1 - ink[..., None]) + np.array((36, 38, 42)) * ink[..., None]
    mist = np.clip(1.2 * np.exp(-((y - 0.86) / 0.06) ** 2) + 0.7 * np.exp(-((y - 0.50) / 0.05) ** 2), 0, 1)[..., None] * 0.85
    im = _image(a * (1 - mist) + np.array(PAPER, float) * mist)
    d = ImageDraw.Draw(im)
    for k in range(9):  # the water, a few hairs of the brush
        u = 0.505 + 0.009 * k
        d.line([(w * (u + 0.03 * np.sin(v * 9)), h * v) for v in np.linspace(0.16 + turn.uniform(0, 0.1), 0.80 - turn.uniform(0, 0.12), 20)], fill=(188, 182, 166), width=1)
    d.polygon([(w * 0.13, h * 0.885), (w * 0.22, h * 0.845), (w * 0.31, h * 0.885)], fill=(60, 56, 54))  # who sits there hears it
    for u in (0.155, 0.285):
        d.line((w * u, h * 0.885, w * u, h * 0.94), fill=(60, 56, 54), width=2)
    d.line((w * 0.12, h * 0.94, w * 0.32, h * 0.94), fill=(60, 56, 54), width=2)
    for u, s in ((0.06, 1.1), (0.40, 0.8), (0.88, 1.2)):
        foot = h * 0.97
        _stroke(d, ((w * u, foot), (w * u + 5, foot - 26 * s), (w * u - 2, foot - 52 * s)), (4, 3, 1), (46, 44, 44))
        for k in range(5):
            r = (17 - 2.4 * k) * s
            for q in turn.uniform(-r, r, 22):
                v = foot - (22 + 8.5 * k) * s
                d.line((w * u + q, v, w * u + q + turn.uniform(-2, 2), v - turn.uniform(2, 5)), fill=(48, 50, 50), width=1)
    _lines(d, w * 0.05, h * 0.05, "聽泉", 16)
    return im.filter(ImageFilter.GaussianBlur(0.4))


def _virtue(w, h, turn):
    """Four large characters out of the Book of Changes."""
    im = _image(_ink_paper(w, h, turn))
    d = ImageDraw.Draw(im)
    font = ImageFont.truetype(str(BRUSH), 54)
    for k, c in enumerate("厚德載物"):
        d.text((w * 0.56 + turn.uniform(-2, 2), h * (0.15 + 0.235 * k)), c, font=font, fill=(26, 26, 28), anchor="mm", stroke_width=1, stroke_fill=(26, 26, 28))
    _lines(d, w * 0.10, h * 0.34, "癸卯春日書", 15)
    dry = np.clip(_cloud(turn, w, h, 7, 3) * 2.2 - 0.9, 0, 0.6)[..., None]
    return _image(np.asarray(im, float) * (1 - dry) + np.array(PAPER) * dry).filter(ImageFilter.GaussianBlur(0.5))


def _carps(w, h, turn):
    im = _image(_ink_paper(w, h, turn))
    for u, v, a, tone in ((0.40, 0.34, 1.9, (206, 88, 44)), (0.62, 0.62, -1.1, (58, 60, 64)), (0.30, 0.78, 0.5, (150, 148, 140))):
        c, e = np.array([w * u, h * v]), np.array([np.cos(a), np.sin(a)])
        n = np.array([-e[1], e[0]])
        back = [c + e * 52, c + e * 20 + n * 7, c - e * 22 + n * 2, c - e * 50 - n * 9]
        im = _wash(im, lambda d, c=c, e=e, n=n: [d.polygon([tuple(c + e * s + n * k * 9), tuple(c + e * (s - 12) + n * k * 27), tuple(c + e * (s - 17) + n * k * 9)], fill=200) for s in (26, -14) for k in (-1, 1)]
                   and d.polygon([tuple(c - e * 46 - n * 7), tuple(c - e * 76 + n * 9), tuple(c - e * 62 - n * 10), tuple(c - e * 80 - n * 27)], fill=200), tone, 1.6, turn, 0.9)
        d = ImageDraw.Draw(im)
        _stroke(d, back, (15, 27, 7), tuple(int(k * 0.55 + PAPER[i] * 0.45) for i, k in enumerate(tone)))
        _stroke(d, [q + n * 3 for q in back], (6, 13, 3), tone)
        for s in range(-34, 36, 7):
            d.arc((*(c + e * s - 6), *(c + e * s + 6)), np.degrees(a) + 110, np.degrees(a) + 250, fill=tuple(int(k * 0.6) for k in tone), width=1)
        for k in (-1, 1):
            q = c + e * 47 + n * 6 * k
            d.ellipse((*(q - 2), *(q + 2)), fill=(24, 24, 26))
    d = ImageDraw.Draw(im)
    for _ in range(7):  # weed
        q = np.array([turn.uniform(0, w), h * turn.uniform(0.9, 1.0)])
        _stroke(d, (q, q + (turn.uniform(-16, 16), -36), q + (turn.uniform(-30, 30), -turn.uniform(50, 90))), (1, 4, 1), (128, 134, 118))
    _lines(d, w * 0.84, h * 0.06, "游", 18)
    return im.filter(ImageFilter.GaussianBlur(0.4))


def _fields_of_colour(w, h, turn):
    a = np.empty((h, w, 3))
    a[:] = (196, 74, 40)
    y, x = np.mgrid[0:h, 0:w]
    for v0, v1, tone in ((0.06, 0.46, (226, 158, 60)), (0.50, 0.74, (92, 32, 38)), (0.78, 0.94, (34, 44, 66))):
        m = 1 / (1 + np.exp(-np.minimum.reduce([y - v0 * h, v1 * h - y, x - 0.09 * w, 0.91 * w - x]) / 2.2 - 1.5 * _cloud(turn, w, h, 9, 4)))[..., None]
        a = a * (1 - m) + np.array(tone, float) * m
    return _canvas(_image(a * (1 + 0.10 * _cloud(turn, w, h, 40, 14, 5)[..., None])), turn, 4)


def _birches(w, h, turn):
    a = _sky(w, h, (150, 182, 196), (236, 214, 168), turn, 0.5)
    y = np.mgrid[0:h, 0:w][0] / h
    a = np.where((y > 0.70)[..., None], np.array((178, 124, 52.0)) * (1.25 - 0.6 * (y - 0.70) / 0.3)[..., None], a)
    im = _image(a)
    d = ImageDraw.Draw(im)
    for k in range(260):
        q, r = turn.uniform((0, 0), (w, h * 0.72)), turn.uniform(4, 10)
        d.ellipse((q[0] - r, q[1] - r * 0.7, q[0] + r, q[1] + r * 0.7), fill=[(214, 156, 44), (232, 184, 72), (178, 112, 38), (128, 120, 52)][int(turn.integers(4))])
    for u, s in ((0.10, 0.7), (0.27, 1.0), (0.46, 0.6), (0.62, 1.15), (0.86, 0.85)):
        x, foot, lean = w * u, h * (0.70 + 0.20 * s), turn.uniform(-10, 10)
        d.line((x, foot, x + lean, -4), fill=(232, 226, 210), width=int(11 * s))
        d.line((x + 3 * s, foot, x + lean + 3 * s, -4), fill=(170, 168, 164), width=int(4 * s))
        for _ in range(int(16 * s)):
            t = turn.uniform(0, 1)
            d.line((x + lean * t - 5 * s, foot * (1 - t), x + lean * t + turn.uniform(-2, 5) * s, foot * (1 - t) + 1), fill=(52, 48, 46), width=2)
    return _canvas(_dabs(im, turn, (9, 5, 3), 12), turn)


TALL = (_orchid, _plum, _lotus, _sparrows, _waterfall, _virtue, _carps, _fields_of_colour, _birches)  # the first seven are ink


def draw_tall(k: int, w: int, h: int, turn) -> Image.Image:
    return TALL[k](w, h, turn).convert("RGB")
