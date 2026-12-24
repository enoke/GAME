"""compare.py OUT.jpg OURS PHOTO [OURS PHOTO ...]: our pictures beside real photographs, with numbers that say how they differ.

light: middle brightness (0 to 1, as on the screen). dark, bright: the levels that 1 % of the picture lies below and above.
colour: mean saturation. hue: shares of green, blue and warm pixels. detail: how strongly the picture varies at 2, 8 and 32 pixels, and
local: contrast within patches of 64 pixels. A photograph usually has more detail at 2 and 8 pixels than a rendering, true blacks, and less saturation.
Crop the same subject from both first when the views differ (CROP="x0,y0,x1,y1;..." as shares of the width and height, one for each picture).
"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage


def numbers(picture: Image.Image) -> str:
    rgb = np.asarray(picture.resize((1280, round(1280 * picture.height / picture.width)), Image.LANCZOS), np.float32) / 255
    grey = rgb @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    high, low = rgb.max(2), rgb.min(2)
    saturation = (high - low) / np.maximum(high, 1e-3)
    strong = saturation > 0.12
    r, g, b = rgb.transpose(2, 0, 1)
    detail = [float((ndimage.gaussian_filter(grey, s / 2) - ndimage.gaussian_filter(grey, s)).std()) for s in (2, 8, 32)]
    patch = grey[: grey.shape[0] // 64 * 64, : grey.shape[1] // 64 * 64].reshape(grey.shape[0] // 64, 64, -1, 64)
    share = lambda mask: float((mask & strong).mean())
    return (f"light {np.median(grey):.2f}  dark {np.percentile(grey, 1):.2f}  bright {np.percentile(grey, 99):.2f}  colour {saturation.mean():.2f}  "
            f"green {share((g >= r) & (g >= b)):.2f} blue {share((b > r) & (b > g)):.2f} warm {share((r > g) & (r >= b)):.2f}  detail " + " ".join(f"{d:.3f}" for d in detail) + f"  local {patch.std((1, 3)).mean():.3f}")


if __name__ == "__main__":
    out, *names = sys.argv[1:]
    crops = [[float(v) for v in c.split(",")] if c else None for c in os.environ.get("CROP", "").split(";")]
    sheet = Image.new("RGB", (1920, 600 * ((len(names) + 1) // 2)))
    pen = ImageDraw.Draw(sheet)
    for i, name in enumerate(names):
        picture = Image.open(name).convert("RGB")
        if i < len(crops) and crops[i]:
            x0, y0, x1, y1 = crops[i]
            picture = picture.crop((int(x0 * picture.width), int(y0 * picture.height), int(x1 * picture.width), int(y1 * picture.height)))
        text = numbers(picture)
        print(f"{'ours ' if i % 2 == 0 else 'photo'} {text}  {name}")
        picture.thumbnail((956, 560), Image.LANCZOS)
        sheet.paste(picture, (i % 2 * 960, i // 2 * 600))
        pen.text((i % 2 * 960 + 4, i // 2 * 600 + 572), text, fill="white")
    sheet.save(out, quality=90)
