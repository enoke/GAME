"""Everything printed or written in rooms on one sheet: posters, boards, screens, the backs of books, goods, signs.

All of it is invented. The sheet has 256 x 256 units of 16 pixels. A face shows a cell of it: its corners carry the place in
units as their colour (see Sheet.show in fabric.py). A piece shows the first cell of a kind, and one() is the colour of the
place that moves it on to another one.
Run as a program to draw godot/assets/indoors/prints.png: python -m worldgen.indoors.prints
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

UNIT, SIDE = 16, 256
# kind: width and height of a cell in units, and how many there are.
KINDS = {"chart": (40, 28, 6), "poster": (18, 25, 28), "board": (62, 20, 4), "chalk": (62, 20, 4), "spines": (56, 16, 8), "goods": (56, 16, 4), "art": (20, 16, 13), "cloth": (16, 16, 6),
         "paper": (11, 15, 24), "cover": (11, 15, 20), "screen": (20, 11, 24), "menu": (40, 10, 6), "sign": (10, 10, 12), "clock": (10, 10, 1), "exit": (16, 7, 3), "keys": (16, 6, 1), "label": (12, 6, 5)}
FOLDER = Path(__file__).resolve().parents[2] / "godot" / "assets" / "indoors"
FONTS = Path("C:/Windows/Fonts")


def _pack() -> dict[str, list[tuple[int, int]]]:
    """Rows of equal height from the top, with smaller cells in what is left of a row."""
    rows, cells = [], {}  # row: top, height, how much of it is taken
    for kind, (w, h, count) in KINDS.items():
        cells[kind] = []
        for _ in range(count):
            row = next((r for r in rows if r[1] >= h and r[2] + w <= SIDE - 1), None)
            if row is None:
                row = [rows[-1][0] + rows[-1][1] if rows else 0, h, 0]
                rows.append(row)
            cells[kind].append((row[2], row[0]))
            row[2] += w
    assert rows[-1][0] + rows[-1][1] < SIDE, "the sheet is full"
    return cells


CELLS = _pack()


def cell(kind: str) -> tuple[int, int, int, int]:
    """Left, top, width and height of the first cell of a kind, in units."""
    return (*CELLS[kind][0], *KINDS[kind][:2])


def one(kind: str, k: int) -> tuple[float, float, float]:
    """The colour of a place that shows the k-th cell of a kind."""
    (x0, y0), (x, y) = CELLS[kind][0], CELLS[kind][int(k) % len(CELLS[kind])]
    return (x - x0) % SIDE / SIDE, (y - y0) % SIDE / SIDE, 1.0


# ---------------------------------------------------------------- drawing

INK, WHITE = (28, 28, 32), (246, 245, 240)
PALETTES = [((22, 45, 78), (240, 190, 70), (232, 232, 224)), ((168, 44, 40), (250, 226, 180), (40, 36, 44)), ((28, 92, 86), (238, 236, 214), (236, 140, 80)), ((244, 206, 72), (34, 40, 58), (214, 74, 60)),
            ((232, 230, 222), (190, 60, 54), (38, 60, 110)), ((62, 48, 92), (236, 170, 190), (250, 240, 220)), ((20, 24, 34), (120, 200, 210), (244, 244, 240)), ((222, 124, 70), (252, 240, 214), (60, 44, 40)),
            ((106, 142, 92), (250, 248, 232), (44, 62, 44)), ((206, 224, 232), (30, 74, 116), (226, 98, 74))]


@lru_cache(None)
def _font(size: int, kind: str = "sans", weight: int = 500):
    file = {"sans": "NotoSansTC-VF.ttf", "serif": "NotoSerifTC-VF.ttf", "brush": "kaiu.ttf", "hand": "Inkfree.ttf", "signs": "seguisym.ttf", "code": "consola.ttf"}[kind]
    font = ImageFont.truetype(str(FONTS / file), size)
    if kind in ("sans", "serif"):
        font.set_variation_by_axes([weight])
    return font


def _fit(text: str, wide: float, most: int, kind: str = "sans", weight: int = 700):
    """The largest font in which a line fits a width."""
    size = most
    while size > 8 and _font(size, kind, weight).getlength(text) > wide:
        size -= max(1, size // 12)
    return _font(size, kind, weight)


def _text(d, at, text, font, fill, anchor="lt") -> None:
    d.text(at, text, font=font, fill=tuple(fill), anchor=anchor)


def _figure(d, turn, w: int, h: int, box, a, b, what: int) -> None:
    """A simple picture for a poster."""
    x0, y0, x1, y1 = box
    X, Y = x1 - x0, y1 - y0
    if what == 0:  # sun over hills
        r = X * 0.17
        cx, cy = x0 + X * turn.uniform(0.3, 0.7), y0 + Y * 0.34
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=b)
        for k in range(3):
            pts = [(x0 + X * t, y0 + Y * (0.52 + 0.15 * k) - Y * 0.10 * np.sin(t * turn.uniform(4, 9) + k * 2) - Y * turn.uniform(0, 0.03)) for t in np.linspace(0, 1, 24)]
            tone = tuple(int(u * (0.85 - 0.22 * k)) for u in b)
            d.polygon([*pts, (x1, y1), (x0, y1)], fill=tone)
    elif what == 1:  # rings
        cx, cy = x0 + X * 0.5, y0 + Y * 0.5
        for k in range(9, 0, -1):
            r = min(X, Y) * 0.055 * k
            d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=b if k % 2 else a)
    elif what == 2:  # stars and a telescope's circle
        for _ in range(90):
            x, y, r = turn.uniform(x0, x1), turn.uniform(y0, y1), turn.choice([1, 1, 2, 3])
            d.ellipse((x - r, y - r, x + r, y + r), fill=b)
        r = min(X, Y) * 0.3
        d.arc((x0 + X / 2 - r, y0 + Y / 2 - r, x0 + X / 2 + r, y0 + Y / 2 + r), 20, 320, fill=b, width=5)
    elif what == 3:  # strings
        for k in range(6):
            y = y0 + Y * (0.2 + 0.12 * k)
            d.line([(x0 + X * t, y + Y * 0.07 * np.sin(t * 9 + k) * np.sin(t * np.pi)) for t in np.linspace(0, 1, 40)], fill=b, width=4)
    elif what == 4:  # blocks
        n = 5
        for i in range(n):
            for j in range(n):
                if turn.random() < 0.7:
                    s = min(X, Y) / n
                    x, y = x0 + (X - n * s) / 2 + i * s, y0 + (Y - n * s) / 2 + j * s
                    (d.ellipse if turn.random() < 0.4 else d.rectangle)((x + 3, y + 3, x + s - 3, y + s - 3), fill=tuple(int(u * turn.uniform(0.6, 1)) for u in b))
    elif what == 5:  # leaves
        for k in range(14):
            x, y, r, t = turn.uniform(x0 + 30, x1 - 30), turn.uniform(y0 + 30, y1 - 30), min(X, Y) * turn.uniform(0.08, 0.17), turn.uniform(0, np.pi)
            pts = [(x + r * u * np.cos(t) - v * np.sin(t), y + r * u * np.sin(t) + v * np.cos(t)) for u, v in [*((u, r * 0.35 * (1 - u * u)) for u in np.linspace(-1, 1, 9)), *((u, -r * 0.35 * (1 - u * u)) for u in np.linspace(1, -1, 9))]]
            d.polygon(pts, fill=tuple(int(u * turn.uniform(0.55, 1)) for u in b))
    elif what == 6:  # a bar chart that is a city
        x = x0
        while x < x1 - 8:
            s, t = turn.uniform(14, 44), turn.uniform(0.2, 0.85)
            d.rectangle((x, y1 - Y * t, min(x + s, x1), y1), fill=tuple(int(u * turn.uniform(0.6, 1)) for u in b))
            for yy in np.arange(y1 - Y * t + 8, y1 - 6, 12):
                for xx in np.arange(x + 5, min(x + s, x1) - 6, 9):
                    if turn.random() < 0.6:
                        d.rectangle((xx, yy, xx + 3, yy + 5), fill=a)
            x += s + 3
    else:  # waves
        for k in range(12):
            y = y0 + Y * k / 11
            d.line([(x0 + X * t, y + 9 * np.sin(t * 14 + k * 0.9)) for t in np.linspace(0, 1, 50)], fill=b if k % 3 else tuple(int(u * 0.7) for u in b), width=5)


POSTERS = [("弦樂之夜", "冬季音樂會", "12.18 五 19:30　合勤演藝廳", 3), ("觀星夜", "天文社", "帶一件外套，其他我們準備", 2), ("週末走中級山", "登山社", "六日出發　初學可", 0), ("黑洞的影子", "週三通識演講", "14:20　第二綜合大樓 國際會議廳", 1), ("為什麼葉子會變色", "生命科學講座", "歡迎高中生參加", 5),
           ("程式之夜", "寫到天亮的比賽", "24 小時　三人一隊", 4), ("合唱團招生", "會說話就會唱歌", "每週二、四 18:30", 3), ("風城", "攝影聯展", "藝術工坊　11.02 - 12.20", 6), ("等雨", "話劇社年度公演", "19:00 開演　自由入座", 7), ("校園路跑", "六公里，一座湖，一座山", "報名至月底", 0),
           ("二手書市集", "舊書找新家", "成功湖畔　中午十二點起", 4), ("羽球新生盃", "體育室", "單打　雙打　混雙", 1), ("吉他社", "一把吉他三個和弦", "社辦 每晚有人", 3), ("交換一學期", "國際事務說明會", "十五個國家　七十所學校", 6), ("週四放電影", "電影社", "燈暗之後請小聲", 1), ("進實驗室前", "戴護目鏡　穿實驗衣", "長髮請綁起來", 4),
           ("隨手關燈", "一盞燈一棵樹", "節能小組", 5), ("地震來了", "趴下　掩護　穩住", "先保護頭部，搖晃停止再離開", 7), ("垃圾分四類", "紙　塑膠　金屬　一般", "廚餘請放一樓", 4), ("一起讀書", "哲學讀書會", "每週一本，讀不完也可以來", 1), ("陶藝體驗", "手會記得", "陶藝教室　每週三晚上", 7), ("捐血車來了", "一袋血救三個人", "大草坪旁　9:00 - 17:00", 1),
           ("熱舞社成發", "沒有地板接不住你", "風雲樓地下一樓", 4), ("賞鳥早課", "六點半，湖邊見", "自然保育社", 5), ("夜唱團練", "搖滾樂研究社", "隔音很好，請放心", 3), ("棋社", "圍棋　象棋　西洋棋", "輸的人請飲料", 4), ("材料週", "金屬、陶瓷、高分子與它們的朋友", "工程館一樓展出", 6), ("期末點心", "學生會請客", "圖書館前　21:30　發完為止", 0)]


def _poster(k: int, w: int, h: int, turn) -> Image.Image:
    title, sub, foot, what = POSTERS[k % len(POSTERS)]
    a, b, c = PALETTES[(k * 3 + k // 10) % len(PALETTES)]
    im = Image.new("RGB", (w, h), a)
    d = ImageDraw.Draw(im)
    style = k % 4
    m = int(w * 0.08)
    if style == 0:
        _figure(d, turn, w, h, (0, int(h * 0.36), w, h - int(h * 0.12)), a, b, what)
        _text(d, (m, h * 0.07), title, _fit(title, w - 2 * m, 74), c)
        _text(d, (m, h * 0.24), sub, _fit(sub, w - 2 * m, 28, weight=500), b)
        d.rectangle((0, h - int(h * 0.12), w, h), fill=a)
        _text(d, (m, h * 0.92), foot, _fit(foot, w - 2 * m, 20, weight=500), c)
    elif style == 1:
        _figure(d, turn, w, h, (m, m, w - m, int(h * 0.55)), a, b, what)
        _text(d, (w / 2, h * 0.62), title, _fit(title, w - 2 * m, 64, "serif", 800), c, "mt")
        d.line((w * 0.3, h * 0.79, w * 0.7, h * 0.79), fill=b, width=2)
        _text(d, (w / 2, h * 0.815), sub, _fit(sub, w - 2 * m, 24, "serif", 500), c, "mt")
        _text(d, (w / 2, h * 0.90), foot, _fit(foot, w - 2 * m, 18, weight=400), b, "mt")
    elif style == 2:  # letters from top to bottom
        d.rectangle((w * 0.62, 0, w, h), fill=b)
        size = int(min(w * 0.30, h * 0.80 / len(title)))
        for i, letter in enumerate(title):
            _text(d, (w * 0.81, h * 0.07 + i * size * 1.05), letter, _font(size, "serif", 800), a, "mt")
        _figure(d, turn, w, h, (m, int(h * 0.12), int(w * 0.56), int(h * 0.62)), a, c, what)
        _text(d, (m, h * 0.72), sub, _fit(sub, w * 0.5, 22), c)
        _text(d, (m, h * 0.80), foot.split("　")[0], _fit(foot.split("　")[0], w * 0.5, 18, weight=400), c)
    else:
        d.rectangle((m // 2, m // 2, w - m // 2, h - m // 2), outline=b, width=3)
        _figure(d, turn, w, h, (m, int(h * 0.42), w - m, int(h * 0.80)), a, b, what)
        _text(d, (w / 2, h * 0.10), sub, _fit(sub, w - 3 * m, 24, weight=400), b, "mt")
        _text(d, (w / 2, h * 0.18), title, _fit(title, w - 3 * m, 80, weight=900), c, "mt")
        _text(d, (w / 2, h * 0.86), foot, _fit(foot, w - 3 * m, 18), c, "mt")
    return im


LESSONS = [["∇·E = ρ/ε₀", "∇×E = −∂B/∂t", "∇·B = 0", "∇×B = μ₀J + μ₀ε₀ ∂E/∂t"], ["A = P D P⁻¹", "det(A − λI) = 0", "λ₁ = 3, λ₂ = −1", "Aⁿ = P Dⁿ P⁻¹"], ["dS = δQ / T", "dU = T dS − p dV", "G = H − T S", "(∂G/∂T)p = −S"], ["f(x) = Σ aₙ cos nx + bₙ sin nx", "aₙ = (1/π) ∫ f cos nx dx", "|aₙ| → 0"],
           ["iℏ ∂ψ/∂t = Hψ", "⟨x⟩ = ∫ ψ* x ψ dx", "Δx Δp ≥ ℏ/2", "Eₙ = (n + ½) ℏω"], ["P(A|B) = P(B|A) P(A) / P(B)", "n = 30, x̄ = 12.4", "s = 2.1", "t = 1.83"], ["v = v₀ e^(−t/RC)", "Z = R + jωL", "ω₀ = 1/√(LC)", "Q = ω₀L/R"], ["O(n log n)", "T(n) = 2T(n/2) + n", "a[i] ≤ a[j]", "return merge(left, right)"]]
ASIDES = ["期末考 1/12 二 13:20", "作業三 週五前交", "請把椅子靠好", "值日生：第四組", "下週停課一次", "分組名單在門口", "練習 5.3, 5.7, 5.11", "勿擦!! 明天要用"]


def _writing(k: int, w: int, h: int, turn, chalk: bool) -> Image.Image:
    """A board after a lesson: lines of thought, a drawing, what was wiped away shines through."""
    ground = np.array((24, 60, 46) if chalk else (232, 234, 233), float)
    wipe = Image.effect_noise((w // 8, h // 8), 60).resize((w, h), Image.BICUBIC).filter(ImageFilter.GaussianBlur(9))
    cloud = (np.asarray(wipe, float)[..., None] - 128) * (0.32 if chalk else 0.10)
    streak = np.repeat(turn.normal(0, 1, (h // 6 + 1, 1)), 6, 0)[:h, :, None] * (1.6 if chalk else 0.6)
    im = Image.fromarray(np.clip(ground + cloud + streak, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(im)
    inks = [(226, 228, 220), (226, 228, 220), (232, 206, 110), (226, 150, 150)] if chalk else [(26, 34, 92), (26, 34, 92), (24, 24, 28), (178, 34, 34)]
    def hand(x, y, line, size, ink, slope=0.0):
        for letter in line:
            font = _font(int(size * turn.uniform(0.94, 1.06)), "brush" if ord(letter) > 0x2E80 else "hand" if letter.isascii() and letter.isalnum() else "signs", 400)
            _text(d, (x + turn.uniform(-1, 1), y + turn.uniform(-2, 2)), letter, font, ink, "ls")
            x += font.getlength(letter) + size * 0.02
            y += slope
        return x
    lines = LESSONS[(k + (4 if chalk else 0)) % len(LESSONS)]
    y = h * 0.22
    for i, line in enumerate(lines):
        hand(w * 0.03 + turn.uniform(0, 20), y, line, 44, inks[0 if i else 2], turn.uniform(-0.25, 0.1))
        y += h * 0.215
    if turn.random() < 0.8:
        d.arc((w * 0.02, h * 0.62, w * 0.02 + 300, h * 0.95), 10, 350, fill=inks[3], width=3)
    # Axes with a curve, a circuit or a ring of atoms in the middle.
    x0, y0, X, Y = w * 0.46, h * 0.86, w * 0.20, h * 0.66
    if k % 2 == 0:
        for q in ((x0 + X, y0), (x0, y0 - Y)):
            d.line((x0, y0, *q), fill=inks[1], width=4)
        for ink, f in ((inks[2], lambda t: np.exp(-3 * t) * np.cos(14 * t) * 0.42 + 0.5), (inks[3], lambda t: np.exp(-3 * t) * 0.42 + 0.5)):
            d.line([(x0 + X * t, y0 - Y * f(t) + turn.uniform(-1, 1)) for t in np.linspace(0, 0.95, 60)], fill=ink, width=4)
        hand(x0 + X * 0.9, y0 + 34, "t", 34, inks[1])
    else:
        c = np.array([x0 + X * 0.16, y0 - Y * 0.5])
        for r in range(2):
            ring = [c + (r * 104, 0) + 60 * np.array([np.sin(a), np.cos(a)]) for a in np.arange(7) * np.pi / 3]
            d.line([tuple(p + turn.uniform(-2, 2, 2)) for p in ring], fill=inks[1], width=4)
            for i in range(0, 6, 2):
                p, q = c + (r * 104, 0) + (ring[i] - c - (r * 104, 0)) * 0.78, c + (r * 104, 0) + (ring[i + 1] - c - (r * 104, 0)) * 0.78
                d.line((*p, *q), fill=inks[1], width=3)
        hand(*(c + (200, 10)), "OH", 40, inks[3])
        d.line((*(c + (164, 0)), *(c + (196, 0))), fill=inks[1], width=4)
    x0 = w * 0.72
    d.line((x0 - 20, h * 0.06, x0 - 16, h * 0.94), fill=inks[1], width=3)
    for i in range(3):
        hand(x0, h * (0.24 + 0.24 * i), ASIDES[(k * 3 + i) % len(ASIDES)], 33, inks[(i + 1) % 4])
    return im


def _screen(k: int, w: int, h: int, turn) -> Image.Image:
    """What a monitor shows. The last ones are off."""
    dark, light = (30, 32, 38), (244, 245, 247)
    if k >= 20:
        return Image.new("RGB", (w, h), (7, 8, 10))
    what = k % 10
    im = Image.new("RGB", (w, h), dark if what in (0, 1, 4, 7) else light)
    d = ImageDraw.Draw(im)
    if what in (0, 1):  # source text
        d.rectangle((0, 0, 46, h), fill=(24, 25, 30))
        for i in range(h // 9):
            x, y = 54 + 12 * int(turn.integers(0, 4)), 8 + i * 9
            if turn.random() < 0.12:
                continue
            for _ in range(int(turn.integers(1, 6))):
                n = int(turn.integers(10, 52))
                if x + n > w - 10:
                    break
                d.rectangle((x, y, x + n, y + 3), fill=[(200, 200, 205), (120, 170, 220), (210, 150, 120), (140, 190, 120), (190, 140, 200)][int(turn.integers(5))])
                x += n + 6
    elif what == 2:  # a letter being written
        d.rectangle((0, 0, w, 22), fill=(44, 88, 150))
        d.rectangle((70, 32, w - 70, h), fill=(255, 255, 255))
        _text(d, (88, 42), ["第三章　實驗方法", "計畫書草稿"][k // 10], _font(15), INK)
        for i in range(11):
            d.rectangle((88, 68 + i * 9, w - 88 - int(turn.integers(0, 90) if i % 4 == 3 else 0), 70 + i * 9), fill=(120, 120, 124))
    elif what == 3:  # a table
        d.rectangle((0, 0, w, 18), fill=(40, 110, 70))
        for i in range(12):
            d.line((0, 18 + i * 13, w, 18 + i * 13), fill=(205, 205, 208))
        for j in range(9):
            d.line((j * 38, 18, j * 38, h), fill=(205, 205, 208))
            for i in range(11):
                if turn.random() < 0.75:
                    _text(d, (j * 38 + 34, 20 + i * 13), f"{turn.uniform(0, 99):.1f}", _font(9, "code"), (60, 60, 64), "rt")
    elif what == 4:  # measured curves
        for i in range(5):
            d.line((24, 20 + i * 32, w - 10, 20 + i * 32), fill=(60, 64, 72))
        for c in ((240, 200, 70), (90, 200, 220)):
            f, p = turn.uniform(3, 14), turn.uniform(0, 6)
            d.line([(24 + (w - 34) * t, 84 - 50 * np.sin(f * t * 2 + p) * np.exp(-t * turn.choice([0, 2])) + turn.normal(0, 1)) for t in np.linspace(0, 1, 160)], fill=c, width=2)
    elif what == 5:  # a page to read
        d.rectangle((0, 0, w, 16), fill=(222, 225, 230))
        d.ellipse((6, 5, 12, 11), fill=(220, 90, 80))
        _text(d, (24, 24), ["圖書館空間預約", "選課系統"][k // 10], _font(18, weight=700), (30, 60, 110))
        for i in range(3):
            x = 24 + i * 96
            d.rectangle((x, 54, x + 84, 104), fill=tuple(int(v) for v in turn.uniform(120, 220, 3)))
            for j in range(4):
                d.rectangle((x, 112 + j * 10, x + 84 - 20 * (j == 3), 114 + j * 10), fill=(140, 140, 146))
    elif what == 6:  # colours of a measurement
        x, y = np.meshgrid(np.linspace(-2, 2, w - 90), np.linspace(-1.2, 1.2, h - 40))
        v = np.exp(-((x - 0.5) ** 2 + y**2) * 2) + 0.7 * np.exp(-((x + 0.8) ** 2 + (y - 0.3) ** 2) * 5) + 0.06 * turn.normal(0, 1, x.shape)
        v = np.clip(v, 0, 1)[..., None]
        ramp = np.where(v < 0.5, (30, 20, 80) + (np.array((210, 60, 90)) - (30, 20, 80)) * v * 2, (210, 60, 90) + (np.array((252, 230, 120)) - (210, 60, 90)) * (v * 2 - 1))
        im.paste(Image.fromarray(ramp.astype(np.uint8)), (20, 20))
        for i in range(8):
            d.rectangle((w - 58, 24 + i * 16, w - 14, 28 + i * 16), fill=(150, 150, 156))
    elif what == 7:  # a drawing of a part
        for i in range(0, w, 16):
            d.line((i, 0, i, h), fill=(38, 41, 48))
        for i in range(0, h, 16):
            d.line((0, i, w, i), fill=(38, 41, 48))
        c = (130, 220, 170)
        d.rectangle((60, 40, 200, 120), outline=c, width=2)
        d.ellipse((86, 56, 134, 104), outline=c, width=2)
        d.ellipse((98, 68, 122, 92), outline=c, width=2)
        d.line([(200, 40), (250, 66), (250, 146), (200, 120)], fill=c, width=2)
        d.line([(60, 120), (110, 146), (250, 146)], fill=c, width=2)
    elif what == 8:  # slides
        d.rectangle((0, 0, w, h), fill=(250, 250, 250))
        d.rectangle((0, 0, 8, h), fill=PALETTES[k % 10][0])
        _text(d, (28, 22), ["研究動機", "結果與討論"][k // 10], _font(24, weight=700), INK)
        for i in range(4):
            d.ellipse((30, 68 + i * 20, 35, 73 + i * 20), fill=PALETTES[k % 10][0])
            d.rectangle((44, 68 + i * 20, 44 + int(turn.integers(60, 110)), 72 + i * 20), fill=(110, 110, 114))
        for i in range(5):
            t = turn.uniform(20, 90)
            d.rectangle((190 + i * 22, 150 - t, 206 + i * 22, 150), fill=PALETTES[(k + i) % 10][0])
    else:  # the picture behind the windows of a desktop
        y = np.linspace(0, 1, h)[:, None, None]
        im = Image.fromarray(np.broadcast_to(np.array((70, 120, 180)) * (1 - y) + np.array((240, 200, 160)) * y, (h, w, 3)).astype(np.uint8))
        d = ImageDraw.Draw(im)
        for i in range(3):
            pts = [(w * t, h * (0.55 + 0.14 * i) - 16 * np.sin(t * (5 + 3 * i) + i + k)) for t in np.linspace(0, 1, 30)]
            d.polygon([*pts, (w, h), (0, h)], fill=(70 - 18 * i, 96 - 20 * i, 110 - 24 * i))
        d.rectangle((0, h - 12, w, h), fill=(28, 30, 36))
        for i in range(6):
            d.rectangle((8, 8 + i * 24, 20, 20 + i * 24), fill=(235, 235, 235))
    return im


NOTICES = ["失物招領", "停水通知", "徵室友", "讀書會", "值日生輪值表", "實驗室守則", "借用登記", "期中座位表", "冷氣使用時間", "家教徵求", "腳踏車轉讓", "會議記錄", "器材清單", "課表", "垃圾分類", "尋貓啟事", "電梯保養", "健康檢查", "演講公告", "消防演習", "影印收費", "門禁時間", "社費收取", "請勿張貼"]


def _paper(k: int, w: int, h: int, turn) -> Image.Image:
    tone = [WHITE, WHITE, WHITE, (250, 236, 170), (206, 230, 240), (246, 212, 206), (214, 236, 204)][int(turn.integers(7))]
    im = Image.new("RGB", (w, h), tone)
    d = ImageDraw.Draw(im)
    ink = [(28, 28, 32), (28, 28, 32), (30, 50, 120), (170, 36, 32)][k % 4]
    title = NOTICES[k % len(NOTICES)]
    _text(d, (w / 2, 14), title, _fit(title, w - 24, 34, "sans", 800), ink, "mt")
    what = k % 5
    if what == 0:  # a table
        for i in range(8):
            d.line((14, 64 + i * 20, w - 14, 64 + i * 20), fill=(90, 90, 94))
        for j in range(5):
            d.line((14 + j * (w - 28) / 4, 64, 14 + j * (w - 28) / 4, 204), fill=(90, 90, 94))
        for i in range(7):
            for j in range(4):
                if turn.random() < 0.7:
                    _text(d, (14 + (j + 0.5) * (w - 28) / 4, 67 + i * 20), ["微積分", "物理", "英文", "體育", "專題", "化學", "通識", "一", "二", "三"][int(turn.integers(10))], _font(11), INK, "mt")
    elif what == 1:  # strips with a number to tear off
        for i in range(6):
            d.rectangle((20, 66 + i * 14, w - 20 - int(turn.integers(0, 50)), 69 + i * 14), fill=(110, 110, 112))
        for i in range(9):
            x = 4 + i * (w - 8) / 9
            if turn.random() < 0.7:
                d.line((x, h - 66, x, h), fill=(120, 120, 120))
            else:
                d.rectangle((x, h - 64, x + (w - 8) / 9, h), fill=(150, 150, 148))
    elif what == 2:  # a picture
        d.rectangle((20, 60, w - 20, 146), fill=tuple(int(v) for v in turn.uniform(90, 200, 3)))
        _figure(d, turn, w, h, (24, 64, w - 24, 142), (90, 90, 90), tuple(int(v) for v in turn.uniform(120, 240, 3)), int(turn.integers(8)))
        for i in range(5):
            d.rectangle((20, 160 + i * 13, w - 20 - int(turn.integers(0, 60)), 163 + i * 13), fill=(110, 110, 112))
    else:
        for i in range(11):
            if i % 5 != 4:
                d.rectangle((18, 62 + i * 14, w - 18 - int(turn.integers(0, 70) if i % 5 == 3 else 0), 65 + i * 14), fill=(110, 110, 112))
        if what == 4:
            d.ellipse((w - 62, h - 62, w - 18, h - 18), outline=(190, 40, 36), width=3)
    return im


SUBJECTS = ["熱力學", "有機化學", "線性代數", "電磁學", "微積分", "普通物理學", "演算法", "統計學", "材料科學導論", "量子力學", "生物化學", "臺灣史", "社會學", "哲學概論", "詩選", "語言學", "經濟學原理", "工程數學", "流體力學", "訊號與系統", "半導體元件", "遺傳學", "心理學", "藝術史", "作業系統", "機率論", "地質學", "宋詞", "小說選", "植物圖鑑", "建築", "電子學", "光學", "作物學", "天文學", "海洋學", "人類學", "民法總則", "音樂欣賞", "化工熱力學"]


def _spines(k: int, w: int, h: int, turn) -> Image.Image:
    """A shelf seen from the front: backs of books of all heights with their titles and the small white labels of a library."""
    im = Image.new("RGB", (w, h), (16, 14, 13))
    d = ImageDraw.Draw(im)
    x = 0
    series = None
    while x < w:
        if series is None or turn.random() < 0.25:
            series = (tuple(int(v) for v in np.clip(np.array([(134, 40, 36), (28, 50, 92), (34, 78, 56), (214, 206, 188), (40, 40, 44), (186, 140, 66), (226, 226, 222), (232, 228, 214), (78, 112, 128), (150, 88, 58)][int(turn.integers(10))]) + turn.normal(0, 9, 3), 0, 255)), int(turn.integers(16, 46)), turn.uniform(0.70, 0.95)) if k != 7 else ((30, 88, 60), 44, 0.93)
        c, wide, high = series
        if turn.random() < 0.75 and k != 7:
            s = turn.uniform(0.7, 1.15)
            c, wide, high = tuple(int(np.clip(v * s + t, 0, 255)) for v, t in zip(c, turn.normal(0, 7, 3))), int(np.clip(wide * turn.uniform(0.6, 1.5), 12, 58)), np.clip(high + turn.normal(0, 0.05), 0.62, 0.97)
        if turn.random() < 0.03 and k != 7:
            x += int(turn.integers(20, 90))  # somebody has taken one out
            continue
        top = int(h * (1 - high))
        for i in range(wide):  # a round back
            s = 0.62 + 0.38 * np.sin(np.pi * (i + 0.5) / wide)
            d.line((x + i, top, x + i, h), fill=tuple(int(v * s) for v in c))
        ink = (240, 236, 220) if sum(c) < 380 else (40, 36, 34)
        title = SUBJECTS[int(turn.integers(len(SUBJECTS)))]
        size = int(min(wide * 0.66, (h - top) * 0.62 / len(title), 26))
        if size > 8:
            for i, letter in enumerate(title):
                _text(d, (x + wide / 2, top + 16 + i * size * 1.08), letter, _font(size, ["sans", "serif"][int(turn.integers(2))], 600), ink, "mt")
        if turn.random() < 0.4:
            d.rectangle((x, top + 6, x + wide, top + 9), fill=ink)
        if k < 6:
            d.rectangle((x + 2, h - 46, x + wide - 3, h - 16), fill=(238, 238, 232))
            if wide > 18:
                for i in range(3):
                    d.line((x + 5, h - 40 + i * 8, x + wide - 6, h - 40 + i * 8), fill=(80, 80, 80))
        x += wide + 1
    return im


def _cover(k: int, w: int, h: int, turn) -> Image.Image:
    a, b, c = PALETTES[(k * 7 + 2) % 10]
    im = Image.new("RGB", (w, h), a)
    d = ImageDraw.Draw(im)
    _figure(d, turn, w, h, (8, int(h * 0.30), w - 8, h - 30), a, b, (k * 5) % 8)
    name = ["科學月報", "山岳", "建築與光", "電子世界", "文學季刊", "海風", "數學傳播站", "影像", "化學通訊", "島嶼旅行", "音樂家", "設計筆記", "機械", "生態", "歷史月刊", "廚房", "天文觀測", "語言", "材料", "田野"][k % 20]
    _text(d, (w / 2, 12), name, _fit(name, w - 18, 44, ["sans", "serif"][k % 2], 900), c, "mt")
    _text(d, (w - 10, h - 24), f"No. {int(turn.integers(20, 480))}", _font(13), c, "rt")
    return im


def _goods(k: int, w: int, h: int, turn) -> Image.Image:
    """A shelf of a shop: bottles, bags or boxes in groups, prices below them."""
    im = Image.new("RGB", (w, h), (30, 30, 32))
    d = ImageDraw.Draw(im)
    x, floor = 4, h - 28
    while x < w - 30:
        base = np.array(PALETTES[int(turn.integers(10))][int(turn.integers(2))]) * turn.uniform(0.8, 1.1)
        c, ink = tuple(int(v) for v in np.clip(base, 0, 255)), tuple(int(v) for v in np.clip(PALETTES[int(turn.integers(10))][2], 0, 255))
        wide, high = [(38, 170), (74, 176), (60, 120), (46, 100)][k] if turn.random() < 0.8 else (52, 140)
        first = x
        for _ in range(int(turn.integers(2, 5))):
            if x + wide > w - 4:
                break
            top = floor - high
            if k == 0 or k == 3 and wide < 50:  # bottles or cans
                d.rounded_rectangle((x, top + (34 if k == 0 else 4), x + wide - 3, floor), 9, fill=c)
                if k == 0:
                    d.rectangle((x + wide * 0.32, top + 8, x + wide * 0.62, top + 40), fill=c)
                    d.rectangle((x + wide * 0.28, top, x + wide * 0.66, top + 12), fill=ink)
                d.rectangle((x, floor - high * 0.52, x + wide - 3, floor - high * 0.22), fill=ink)
                for i in range(wide - 3):
                    s = abs(i / (wide - 3) - 0.3)
                    if s < 0.06:
                        d.line((x + i, top + 40, x + i, floor), fill=tuple(int(v + (255 - v) * 0.35) for v in c))
            else:  # bags and boxes
                d.rounded_rectangle((x, top, x + wide - 4, floor), 5 if k == 1 else 1, fill=c)
                if k == 1:
                    d.line((x, top + 8, x + wide - 4, top + 8), fill=tuple(int(v * 0.6) for v in c), width=2)
                d.ellipse((x + wide * 0.18, floor - high * 0.45, x + wide * 0.78, floor - high * 0.12), fill=ink)
                _text(d, (x + (wide - 4) / 2, top + high * 0.2), ["香", "脆", "麵", "茶", "米", "豆", "果", "乳"][int(turn.integers(8))], _font(int(wide * 0.44), weight=900), ink, "mt")
            x += wide
        d.rectangle((first + 4, h - 24, first + 44, h - 6), fill=(244, 236, 150))
        _text(d, (first + 24, h - 23), str(int(turn.integers(3, 20)) * 5), _font(14, weight=700), (180, 30, 26), "mt")
        x += 6
    d.rectangle((0, h - 28, w, h - 25), fill=(150, 150, 152))
    return im


STALLS = [("家常自助餐", ["排骨飯 85", "雞腿飯 95", "三菜一湯 70", "滷蛋 12"]), ("山城麵館", ["牛肉麵 120", "陽春麵 45", "餛飩湯 50", "燙青菜 35"]), ("素食小館", ["什錦燴飯 75", "麻油麵線 60", "時蔬 30", "豆腐湯 25"]), ("鐵板燒", ["雞肉飯 100", "豬肉飯 95", "海鮮飯 130", "加蛋 15"]), ("早午餐", ["蛋餅 35", "蘿蔔糕 40", "三明治 45", "豆漿 20"]), ("風城果汁", ["木瓜牛奶 55", "檸檬綠茶 40", "西瓜汁 45", "紅茶 25"])]


def _menu(k: int, w: int, h: int, turn) -> Image.Image:
    name, dishes = STALLS[k]
    a, b, c = [((150, 30, 26), (250, 224, 150), WHITE), ((34, 40, 48), (240, 180, 80), WHITE), ((46, 96, 56), (244, 240, 200), WHITE), ((214, 120, 30), (60, 30, 20), WHITE), ((244, 214, 90), (150, 50, 40), (60, 40, 30)), ((40, 130, 120), (252, 236, 150), WHITE)][k]
    im = Image.new("RGB", (w, h), a)
    d = ImageDraw.Draw(im)
    _text(d, (20, h / 2), name, _fit(name, w * 0.42, 84, weight=900), b, "lm")
    for i, dish in enumerate(dishes):
        _text(d, (w * (0.50 + 0.26 * (i % 2)), h * (0.18 + 0.38 * (i // 2))), dish, _font(23, weight=600), c, "lt")
    d.rectangle((0, h - 6, w, h), fill=b)
    return im


ELEMENTS = "H He Li Be B C N O F Ne Na Mg Al Si P S Cl Ar K Ca Sc Ti V Cr Mn Fe Co Ni Cu Zn Ga Ge As Se Br Kr Rb Sr Y Zr Nb Mo Tc Ru Rh Pd Ag Cd In Sn Sb Te I Xe Cs Ba La Ce Pr Nd Pm Sm Eu Gd Tb Dy Ho Er Tm Yb Lu Hf Ta W Re Os Ir Pt Au Hg Tl Pb Bi Po At Rn Fr Ra Ac Th Pa U Np Pu Am Cm Bk Cf Es Fm Md No Lr Rf Db Sg Bh Hs Mt Ds Rg Cn Nh Fl Mc Lv Ts Og".split()


def _chart(k: int, w: int, h: int, turn) -> Image.Image:
    im = Image.new("RGB", (w, h), WHITE)
    d = ImageDraw.Draw(im)
    if k == 0:
        _text(d, (w / 2, 10), "元素週期表", _font(30, weight=800), INK, "mt")
        s, x0, y0 = (w - 30) / 18, 15, 52
        for n, name in enumerate(ELEMENTS, 1):
            if n <= 2:
                r, c = 0, 0 if n == 1 else 17
            elif n <= 18:
                r, c = (1 if n <= 10 else 2), (n - 3) % 8 + (0 if (n - 3) % 8 < 2 else 10)
            elif n <= 54:
                r, c = 3 + (n - 19) // 18, (n - 19) % 18
            else:
                i = (n - 55) % 32
                r, c = 5 + (n - 55) // 32, i if i < 2 else i - 14 if i > 16 else None
                if c is None:
                    r, c = r + 2.4, i + 1
            tone = [(250, 200, 190), (250, 226, 180), (206, 224, 246), (214, 240, 206), (240, 214, 240)][(int(c) * 7 // 24 + (2 if r > 7 else 0)) % 5]
            d.rectangle((x0 + c * s, y0 + r * s, x0 + (c + 1) * s - 2, y0 + (r + 1) * s - 2), fill=tone, outline=(120, 120, 120))
            _text(d, (x0 + (c + 0.5) * s - 1, y0 + r * s + 12), name, _font(15, weight=700), INK, "mt")
            _text(d, (x0 + c * s + 3, y0 + r * s + 1), str(n), _font(9), INK)
    elif k == 1:
        im.paste((14, 22, 52), (0, 0, w, h))
        c = np.array([w / 2, h / 2 + 8])
        for r in (60, 120, 180):
            d.ellipse((*(c - r), *(c + r)), outline=(70, 90, 140))
        for a in np.arange(12) * np.pi / 6:
            d.line((*c, *(c + 200 * np.array([np.sin(a), np.cos(a)]))), fill=(46, 62, 108))
        last = None
        for i in range(130):
            p = c + turn.uniform(10, 198) * np.array([np.sin(t := turn.uniform(0, 7)), np.cos(t)])
            r = turn.choice([1, 1, 2, 3])
            d.ellipse((*(p - r), *(p + r)), fill=(250, 246, 220))
            if last is not None and np.hypot(*(p - last)) < 70:
                d.line((*p, *last), fill=(130, 150, 200))
            last = p
        _text(d, (18, 14), "冬季星圖", _font(30, "serif", 700), (240, 230, 190))
    elif k == 2:
        _text(d, (20, 14), "電磁波譜", _font(30, weight=800), INK)
        for x in range(20, w - 20):
            t = (x - 20) / (w - 40)
            v = np.clip([1.6 - abs(t * 6 - 4.6), 1.4 - abs(t * 6 - 3.2), 1.4 - abs(t * 6 - 1.8)], 0, 1)
            d.line((x, 150, x, 250), fill=tuple(int(60 + 190 * q) for q in v))
        d.line([(20 + (w - 40) * t, 100 - 34 * np.sin(2 * np.pi * np.exp(3.2 * t))) for t in np.linspace(0, 1, 900)], fill=(40, 60, 130), width=2)
        for i, name in enumerate(["無線電波", "微波", "紅外線", "可見光", "紫外線", "X 射線"]):
            _text(d, (30 + i * (w - 60) / 6, 268), name, _font(19, weight=600), INK)
            d.line((26 + i * (w - 60) / 6, 262, 26 + i * (w - 60) / 6, 330), fill=(140, 140, 144))
            for j in range(3):
                d.rectangle((30 + i * (w - 60) / 6, 300 + j * 14, 100 + i * (w - 60) / 6, 303 + j * 14), fill=(160, 160, 164))
    elif k == 3:
        im.paste((250, 236, 90), (0, 0, w, h))
        _text(d, (w / 2, 14), "實驗室安全守則", _font(44, weight=900), INK, "mt")
        for i, line in enumerate(["一　進入實驗室須穿實驗衣、戴護目鏡", "二　嚴禁飲食，手機請收起", "三　藥品用畢放回原櫃並登記", "四　廢液分類倒入標示的桶子", "五　離開前關閉氣體、水與電源", "六　發生意外先沖水十五分鐘並通報"]):
            _text(d, (36, 92 + i * 56), line, _font(29, weight=600), INK)
    elif k == 4:
        im.paste((228, 240, 236), (0, 0, w, h))
        d.ellipse((60, 60, w - 60, h - 30), fill=(196, 226, 190), outline=(70, 120, 80), width=5)
        d.ellipse((230, 150, 400, 310), fill=(150, 120, 190), outline=(80, 60, 120), width=4)
        d.ellipse((290, 200, 340, 250), fill=(90, 60, 130))
        for i in range(9):
            x, y = turn.uniform(120, w - 160), turn.uniform(110, h - 90)
            if not 200 < x < 420:
                d.ellipse((x, y, x + 62, y + 30), fill=(226, 130, 90), outline=(150, 70, 40), width=3)
        for i in range(5):
            d.arc((410 + i * 14, 150 + i * 6, 480 + i * 14, 320 - i * 6), 250, 110, fill=(60, 110, 160), width=4)
        _text(d, (20, 12), "動物細胞", _font(32, weight=800), INK)
    else:
        im.paste((236, 238, 226), (0, 0, w, h))
        _text(d, (20, 12), "校園平面圖", _font(30, weight=800), INK)
        d.ellipse((250, 190, 400, 300), fill=(150, 196, 220))
        for i in range(5):
            d.line([(w * t, 90 + i * 80 + 30 * np.sin(t * 5 + i)) for t in np.linspace(0, 1, 30)], fill=(250, 250, 246), width=12)
        for i in range(34):
            x, y, s, t = turn.uniform(20, w - 80), turn.uniform(60, h - 50), turn.uniform(24, 66), turn.uniform(18, 40)
            d.rectangle((x, y, x + s, y + t), fill=[(206, 150, 120), (190, 176, 150), (170, 180, 190)][i % 3], outline=(110, 90, 80))
            _text(d, (x + 4, y + 2), str(i + 1), _font(12), INK)
        d.ellipse((330, 320, 346, 336), fill=(214, 40, 36))
    return im


def _art(k: int, w: int, h: int, turn) -> Image.Image:
    """Paintings: fields of colour, landscapes and ink."""
    a, b, c = (np.array(v, float) for v in PALETTES[(k * 3 + 1) % 10])
    y, x = np.mgrid[0:h, 0:w] / (h, w)[0]
    if k % 4 == 0:
        v = np.clip(y[..., None] * 1.0, 0, 1)
        im = a * (1 - v) + b * v
        for i in range(5):
            line = 0.35 + 0.13 * i + 0.05 * np.sin(x * turn.uniform(4, 11) + i) + 0.02 * np.sin(x * 40 + i)
            im = np.where((y > line)[..., None], im * 0.6 + a * (0.35 - 0.05 * i), im)
    elif k % 4 == 1:
        im = np.broadcast_to(c, (h, w, 3)).copy()
        for i in range(12):
            u, s, r, t = turn.uniform(0, 1.2), turn.uniform(0, 1), turn.uniform(0.05, 0.3), [a, b, a * 0.5, b * 0.7 + 60][i % 4]
            m = np.hypot(x - u, y - s) < r if i % 2 else (abs(x - u) < r) & (abs(y - s) < r * 0.6)
            im[m] = im[m] * 0.15 + t * 0.85
    elif k % 4 == 2:  # ink
        im = np.broadcast_to(np.array((232, 226, 210.0)), (h, w, 3)).copy()
        for i in range(4):
            line = 0.75 - 0.15 * i + 0.16 * np.abs(np.sin(x * (3 + i) + turn.uniform(0, 6))) * (-1) + 0.03 * np.sin(x * 31 + i)
            m = np.clip((y - line) * 9, 0, 1) * np.clip(1 - (y - line) * 2.4, 0, 1)
            im = im * (1 - 0.6 * m[..., None]) + np.array((36, 40, 46)) * 0.6 * m[..., None]
    else:
        v = sum(np.sin(x * turn.uniform(3, 22) + y * turn.uniform(-20, 20) + i) for i in range(5)) / 5
        v = (v[..., None] + 1) / 2
        im = a * (1 - v) + b * v
        im = np.where(np.abs(v - 0.5) < 0.05, c, im)
    im = im + turn.normal(0, 5, (h, w, 1)) + np.repeat(turn.normal(0, 4, (h, w // 6 + 1, 1)), 6, 1)[:, :w]
    return Image.fromarray(np.clip(im, 0, 255).astype(np.uint8))


def _cloth(k: int, w: int, h: int, turn) -> Image.Image:
    a, b, c = PALETTES[[4, 1, 8, 9, 5, 6][k]]
    if k == 1:  # peonies on red, as on old blankets
        a, b, c = (176, 24, 34), (238, 150, 170), (60, 120, 70)
    im = Image.new("RGB", (w, h), a)
    d = ImageDraw.Draw(im)
    if k in (0, 3):  # checks
        for i in range(0, w, 32):
            d.rectangle((i, 0, i + 12, h), fill=tuple((np.array(a) + b) // 2))
        for i in range(0, h, 32):
            d.rectangle((0, i, w, i + 12), fill=tuple((np.array(a) + c) // 2))
            d.line((0, i + 22, w, i + 22), fill=b)
    elif k in (1, 2):
        for _ in range(16):
            x, y, r = turn.uniform(0, w), turn.uniform(0, h), turn.uniform(16, 38)
            for t in np.arange(7) * 0.9:
                d.ellipse((x + r * 0.6 * np.cos(t) - r * 0.45, y + r * 0.6 * np.sin(t) - r * 0.45, x + r * 0.6 * np.cos(t) + r * 0.45, y + r * 0.6 * np.sin(t) + r * 0.45), fill=tuple(int(v * turn.uniform(0.75, 1)) for v in b))
            d.ellipse((x - r * 0.3, y - r * 0.3, x + r * 0.3, y + r * 0.3), fill=(244, 214, 120))
            for t in (0.4, 2.6):
                d.ellipse((x + r * 1.2 * np.cos(t) - 14, y + r * 1.2 * np.sin(t) - 7, x + r * 1.2 * np.cos(t) + 14, y + r * 1.2 * np.sin(t) + 7), fill=c)
    elif k == 4:
        for i in range(-h, w, 24):
            d.line((i, 0, i + h, h), fill=b, width=7)
    else:
        for i in range(8):
            for j in range(8):
                d.ellipse((i * 32 + 16 * (j % 2) - 7, j * 32 + 9, i * 32 + 16 * (j % 2) + 7, j * 32 + 23), fill=b if (i + j) % 3 else c)
    return im


SIGNS = [("禁止飲食", (190, 30, 28), WHITE), ("輕聲細語", (40, 90, 140), WHITE), ("小心地滑", (246, 204, 40), INK), ("高壓危險", (246, 204, 40), (180, 24, 20)), ("雷射開啟中", (246, 204, 40), INK), ("監視錄影中", (40, 44, 52), WHITE), ("請隨手關燈", (50, 124, 80), WHITE), ("滅火器", (190, 30, 28), WHITE), ("推", (60, 64, 70), WHITE), ("拉", (60, 64, 70), WHITE), ("飲水機", (40, 120, 170), WHITE), ("禁止吸菸", WHITE, (190, 30, 28))]


def _sign(k: int, w: int, h: int, turn) -> Image.Image:
    words, a, b = SIGNS[k]
    im = Image.new("RGB", (w, h), a)
    d = ImageDraw.Draw(im)
    d.rectangle((4, 4, w - 5, h - 5), outline=b, width=3)
    if len(words) < 3:
        _text(d, (w / 2, h / 2), words, _font(100, weight=800), b, "mm")
    else:
        if k in (0, 11):
            d.ellipse((w * 0.3, 16, w * 0.7, 16 + w * 0.4), outline=b, width=8)
            d.line((w * 0.36, 28, w * 0.64, 4 + w * 0.4), fill=b, width=8)
        elif k in (2, 3, 4):
            d.polygon([(w / 2, 16), (w * 0.72, w * 0.52), (w * 0.28, w * 0.52)], fill=INK)
            _text(d, (w / 2, w * 0.36), "!", _font(48, weight=900), a, "mm")
        else:
            d.ellipse((w * 0.32, 18, w * 0.68, 18 + w * 0.36), fill=b)
            _text(d, (w / 2, 18 + w * 0.18), words[0] if k != 10 else "水", _font(38, weight=900), a, "mm")
        _text(d, (w / 2, h - 20), words, _fit(words, w - 20, 36, weight=800), b, "mb")
    return im


def _exit(k: int, w: int, h: int, turn) -> Image.Image:
    im = Image.new("RGB", (w, h), (14, 124, 66))
    d = ImageDraw.Draw(im)
    d.rectangle((3, 3, w - 4, h - 4), outline=(230, 250, 236), width=2)
    _text(d, (w / 2 + (0 if k == 0 else 26 if k == 1 else -26), h / 2 - 12), "出口", _font(56, weight=800), (238, 252, 242), "mm")
    _text(d, (w / 2 + (0 if k == 0 else 26 if k == 1 else -26), h - 18), "EXIT", _font(24, weight=700), (238, 252, 242), "mm")
    if k:
        s = -1 if k == 1 else 1
        c = w / 2 + s * 86
        d.polygon([(c + s * 26, h / 2), (c - s * 4, h / 2 - 24), (c - s * 4, h / 2 + 24)], fill=(238, 252, 242))
        d.rectangle((min(c - s * 4, c - s * 26), h / 2 - 8, max(c - s * 4, c - s * 26), h / 2 + 8), fill=(238, 252, 242))
    return im


def _clock(k: int, w: int, h: int, turn) -> Image.Image:
    im = Image.new("RGB", (w, h), (20, 20, 22))
    d = ImageDraw.Draw(im)
    c = np.array([w / 2, h / 2])
    d.ellipse((6, 6, w - 6, h - 6), fill=(244, 244, 240))
    for i in range(60):
        a = i * np.pi / 30
        v = np.array([np.sin(a), -np.cos(a)])
        d.line((*(c + v * (w / 2 - 10)), *(c + v * (w / 2 - (20 if i % 5 == 0 else 14)))), fill=INK, width=3 if i % 5 == 0 else 1)
    for i in range(1, 13):
        a = i * np.pi / 6
        _text(d, tuple(c + 50 * np.array([np.sin(a), -np.cos(a)])), str(i), _font(15, weight=600), INK, "mm")
    for a, r, t in ((10.15 * np.pi / 6, 32, 6), (9 * np.pi / 30, 50, 4)):
        d.line((*c, *(c + r * np.array([np.sin(a), -np.cos(a)]))), fill=INK, width=t)
    return im


def _keys(k: int, w: int, h: int, turn) -> Image.Image:
    im = Image.new("RGB", (w, h), (22, 23, 26))
    d = ImageDraw.Draw(im)
    for r in range(5):
        x = 5
        while x < w - 12:
            t = 15 if r < 4 or not 60 < x < 100 else 90
            if r == 4 and 50 < x < 70:
                t = 92
            d.rounded_rectangle((x, 5 + r * 18, min(x + t - 2, w - 5), 20 + r * 18), 2, fill=(46, 48, 53))
            d.point((x + 4, 9 + r * 18), fill=(170, 170, 172))
            x += t
    return im


def _label(k: int, w: int, h: int, turn) -> Image.Image:
    a = [WHITE, WHITE, (252, 220, 90), (232, 236, 240), (244, 240, 226)][k]
    im = Image.new("RGB", (w, h), a)
    d = ImageDraw.Draw(im)
    d.rectangle((2, 2, w - 3, h - 3), outline=(170, 40, 36) if k < 2 else (60, 60, 64), width=3)
    _text(d, (w / 2, 10), ["乙醇", "丙酮", "易燃", "樣品", "易碎"][k], _font(38, weight=800), (170, 40, 36) if k < 2 else INK, "mt")
    for i in range(2):
        d.rectangle((14, 60 + i * 14, w - 14 - 30 * i, 64 + i * 14), fill=(110, 110, 112))
    return im


def draw() -> Image.Image:
    sheet = Image.new("RGB", (SIDE * UNIT, SIDE * UNIT), (120, 120, 120))
    make = {"chart": _chart, "poster": _poster, "spines": _spines, "goods": _goods, "art": _art, "cloth": _cloth, "paper": _paper, "cover": _cover, "screen": _screen, "menu": _menu, "sign": _sign, "clock": _clock, "exit": _exit, "keys": _keys, "label": _label,
            "board": lambda *a: _writing(*a, chalk=False), "chalk": lambda *a: _writing(*a, chalk=True)}
    for number, (kind, (w, h, _)) in enumerate(KINDS.items()):
        for k, (x, y) in enumerate(CELLS[kind]):
            sheet.paste(make[kind](k, w * UNIT, h * UNIT, np.random.default_rng([number, k])), (x * UNIT, y * UNIT))
    return sheet


if __name__ == "__main__":
    FOLDER.mkdir(parents=True, exist_ok=True)
    draw().save(FOLDER / "prints.png", optimize=True)
    print({kind: len(v) for kind, v in CELLS.items()}, (FOLDER / "prints.png").stat().st_size // 1024, "KB")
