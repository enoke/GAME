"""The writing on shop signs: one picture with ordinary words for shops, no names of real businesses."""

from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from ..config import ROOT

TARGET = ROOT / "godot" / "assets" / "town" / "signs.png"
UPRIGHT = TARGET.with_name("signs_upright.png")
COLUMNS, ROWS, WIDTH, HEIGHT = 4, 16, 512, 128
WORDS = """牛肉麵 早餐店 便當 小吃店 自助餐 滷肉飯 水餃 火鍋 鹽酥雞 飲料店 咖啡 豆花冰品 麵包店 水果行 雜貨店 菸酒
藥局 牙醫診所 內科診所 中醫 眼鏡 鐘錶 銀樓 當舖 五金行 水電行 機車行 輪胎 汽車保養 洗車 鑰匙 影印
文具 書局 補習班 幼兒園 安親班 才藝教室 美髮 理髮廳 美容 洗衣店 服飾 鞋店 寢具 家具 電器 手機通訊
房屋仲介 旅社 停車場 米粉貢丸 肉圓 米行 茶行 花店 寵物 動物醫院 農藥種子 瓦斯行 鐵工廠 印刷 會計事務所 土地代書""".split()
FONTS = ("msjhbd.ttc", "msjh.ttc", "kaiu.ttf", "mingliu.ttc")


def make(target: Path = TARGET, upright: Path = UPRIGHT) -> Path:
    """Two pictures with the same words: written across for boards, and downwards for signs that stand out from the wall."""
    fonts = [Path("C:/Windows/Fonts") / name for name in FONTS]
    fonts = [f for f in fonts if f.exists()]
    if not fonts:
        raise FileNotFoundError("no Chinese font found on this computer")
    sheet = Image.new("L", (COLUMNS * WIDTH, ROWS * HEIGHT))
    pen = ImageDraw.Draw(sheet)
    for i, word in enumerate(WORDS[:COLUMNS * ROWS]):
        path = str(fonts[0] if i % 4 else fonts[i // 4 % len(fonts)])
        size = min(104, int((WIDTH - 40) / len(word)))
        font = ImageFont.truetype(path, size)
        gap = min(24.0, (WIDTH - 40 - size * len(word)) / max(len(word), 1))
        x = (i % COLUMNS + 0.5) * WIDTH - (size * len(word) + gap * (len(word) - 1)) / 2
        y = (i // COLUMNS + 0.5) * HEIGHT
        for k, sign in enumerate(word):
            pen.text((x + k * (size + gap) + size / 2, y), sign, fill=255, font=font, anchor="mm")
    target.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(target, optimize=True)
    # Sixteen words side by side in four rows, 128 pixels wide and 512 high.
    sheet = Image.new("L", (ROWS * HEIGHT, COLUMNS * WIDTH))
    pen = ImageDraw.Draw(sheet)
    for i, word in enumerate(WORDS[:COLUMNS * ROWS]):
        size = min(104, int((WIDTH - 24) / len(word)))
        font = ImageFont.truetype(str(fonts[0] if i % 4 else fonts[i // 4 % len(fonts)]), size)
        step = min(size * 1.25, (WIDTH - 24) / len(word))
        x, y = (i % ROWS + 0.5) * HEIGHT, (i // ROWS + 0.5) * WIDTH
        for k, sign in enumerate(word):
            pen.text((x, y + (k - (len(word) - 1) / 2) * step), sign, fill=255, font=font, anchor="mm")
    sheet.save(upright, optimize=True)
    return target
