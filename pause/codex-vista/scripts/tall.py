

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
    return im.filter(ImageFilter.GaussianBlur(0.55))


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
    return im.filter(ImageFilter.GaussianBlur(0.55))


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
    return im.filter(ImageFilter.GaussianBlur(0.55))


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
    for x, y, look, s in ((w * 0.27, h * 0.495, 1, 1.0), (w * 0.72, h * 0.525, -1, 0.95)):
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
    _lines(d, w * 0.84, h * 0.08, "雙雀", 16)
    return im.filter(ImageFilter.GaussianBlur(0.55))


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
        d.line([(w * (u + 0.03 * np.sin(v * 9)), h * v) for v in np.linspace(0.23 + turn.uniform(0, 0.06), 0.80 - turn.uniform(0, 0.12), 20)], fill=(188, 182, 166), width=1)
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
    return im.filter(ImageFilter.GaussianBlur(0.55))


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
    return im.filter(ImageFilter.GaussianBlur(0.55))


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
