#!/usr/bin/env python3
from __future__ import annotations

import io
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
FACEKIT_ROOT = ROOT / ".facekit"
if str(FACEKIT_ROOT) not in sys.path:
    sys.path.insert(0, str(FACEKIT_ROOT))

from facekit.packer import pack_multistyle_watchface, verify_watchface_binary
from facekit.rle import encode_rle_image, verify_rle_image

FACE_ID = "167288412"
FACE_TITLE = "Flux RU Band 11"

FONT = "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"
INK = (10, 10, 12)
STRETCH_Y = 1.38
DIGIT_SIZE = (47, 300)

PALETTES = {
    "bronze": {"hi": (236, 194, 156), "base": (176, 122, 82),  "sh": (96, 62, 40)},
    "silver": {"hi": (246, 248, 252), "base": (186, 192, 200), "sh": (108, 114, 124)},
    "gold":   {"hi": (255, 236, 178), "base": (212, 168, 76),  "sh": (122, 88, 34)},
}
WEEKDAYS = ["ВС", "ПН", "ВТ", "СР", "ЧТ", "ПТ", "СБ"]
MONTHS = ["ЯНВ", "ФЕВ", "МАР", "АПР", "МАЙ", "ИЮН",
          "ИЮЛ", "АВГ", "СЕН", "ОКТ", "НОЯ", "ДЕК"]
LABELS = {
    "hr": "УД/М",
    "sleep": "СОН",
    "steps": "ШАГИ",
    "battery": "%",
}

THEME_ORDER = ("gold", "bronze", "silver")
MODES = ("hr", "sleep", "steps", "battery")

PRESETS = [(theme, mode) for theme in THEME_ORDER for mode in MODES]
STYLES = [
    ("main.lua" if idx == 0 else f"s{idx}.lua", (mode, mode, mode))
    for idx, (_, mode) in enumerate(PRESETS)
]


def png_bytes(img: Image.Image) -> bytes:
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def extract_digit(src: Path) -> Image.Image:
    img = Image.open(src).convert("RGBA")
    bbox = img.getchannel("A").getbbox()
    return img.crop(bbox) if bbox else img


def fit_tall_digit(sprite: Image.Image, target_h: int, size=DIGIT_SIZE, stretch_y=STRETCH_Y) -> Image.Image:
    scale_x = target_h / max(1, sprite.height * stretch_y)
    nw = max(1, int(sprite.width * scale_x))
    nh = max(1, int(sprite.height * scale_x * stretch_y))
    if nw > size[0] - 1:
        k = (size[0] - 1) / nw
        nw = size[0] - 1
        nh = max(1, int(nh * k))
    if nh > size[1] - 4:
        k = (size[1] - 4) / nh
        nh = size[1] - 4
        nw = max(1, int(nw * k))
    resized = sprite.resize((nw, nh), Image.LANCZOS)
    canvas = Image.new("RGBA", size, (0, 0, 0, 0))
    canvas.paste(resized, ((size[0] - nw) // 2, size[1] - 2 - nh), resized)
    return canvas


def apply_metallic_gradient(sprite: Image.Image, palette: dict[str, tuple[int, int, int]]) -> Image.Image:
    rgba = sprite.convert("RGBA")
    alpha = rgba.getchannel("A")
    bbox = alpha.getbbox()
    if not bbox:
        return rgba

    hi, base, sh = palette["hi"], palette["base"], palette["sh"]
    _, y0, _, y1 = bbox
    span = max(1, y1 - y0 - 1)

    w, h = rgba.size
    src_px = rgba.load()
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    out_px = out.load()

    for y in range(y0, y1):
        t = (y - y0) / span
        if t < 0.45:
            k = t / 0.45
            grad = tuple(int(hi[c] + (base[c] - hi[c]) * k) for c in range(3))
        else:
            k = (t - 0.45) / 0.55
            grad = tuple(int(base[c] + (sh[c] - base[c]) * k) for c in range(3))

        for x in range(w):
            r, g, b, a = src_px[x, y]
            if a == 0:
                continue
            lum = (0.299 * r + 0.587 * g + 0.114 * b) / 255.0
            shade = 0.78 + 0.44 * lum
            col = tuple(min(255, max(0, int(grad[c] * shade))) for c in range(3))
            out_px[x, y] = (*col, a)

    return out


def make_colon(palette: dict[str, tuple[int, int, int]], size=(12, 300)) -> Image.Image:
    img = Image.new("RGBA", size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    mid = size[1] // 2
    for cy in (mid - 28, mid + 28):
        draw.ellipse((1, cy - 5, 11, cy + 5), fill=(255, 255, 255, 255))
    return apply_metallic_gradient(img, palette)


def make_bg(palette: dict[str, tuple[int, int, int]]) -> Image.Image:
    scale = 4
    d = 122
    disc_mask = Image.new("RGBA", (d * scale, d * scale), (0, 0, 0, 0))
    ImageDraw.Draw(disc_mask).ellipse((0, 0, d * scale - 1, d * scale - 1), fill=(255, 255, 255, 255))
    disc = apply_metallic_gradient(disc_mask, palette)

    draw = ImageDraw.Draw(disc)
    draw.ellipse((0, 0, d * scale - 1, d * scale - 1), outline=(*palette["sh"], 255), width=3 * scale)
    inset = 3 * scale
    draw.ellipse((inset, inset, d * scale - 1 - inset, d * scale - 1 - inset), outline=(*palette["hi"], 255), width=scale)

    disc = disc.resize((d, d), Image.LANCZOS)
    bg = Image.new("RGBA", (212, 520), (0, 0, 0, 255))
    bg.paste(disc, (45, 374), disc)
    return bg


def make_icon(mode: str, color) -> Image.Image:
    scale = 4
    img = Image.new("RGBA", (24 * scale, 20 * scale), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    c = (*color, 255)
    s = scale
    if mode == "sleep":
        d.rounded_rectangle((2 * s, 9 * s, 22 * s, 15 * s), radius=2 * s, fill=c)
        d.rectangle((2 * s, 5 * s, 4 * s, 18 * s), fill=c)
        d.rectangle((20 * s, 11 * s, 22 * s, 18 * s), fill=c)
        d.ellipse((5 * s, 6 * s, 10 * s, 10 * s), fill=c)
    elif mode == "hr":
        d.ellipse((5 * s, 3 * s, 12 * s, 10 * s), fill=c)
        d.ellipse((12 * s, 3 * s, 19 * s, 10 * s), fill=c)
        d.polygon([(5 * s, 7 * s), (19 * s, 7 * s), (12 * s, 17 * s)], fill=c)
    elif mode == "steps":
        d.ellipse((5 * s, 2 * s, 11 * s, 11 * s), fill=c)
        d.ellipse((6 * s, 12 * s, 10 * s, 16 * s), fill=c)
        d.ellipse((13 * s, 5 * s, 19 * s, 14 * s), fill=c)
        d.ellipse((14 * s, 15 * s, 18 * s, 19 * s), fill=c)
    else:
        d.rounded_rectangle((3 * s, 5 * s, 19 * s, 15 * s), radius=2 * s, outline=c, width=2 * s)
        d.rectangle((6 * s, 8 * s, 14 * s, 12 * s), fill=c)
        d.rectangle((20 * s, 8 * s, 22 * s, 12 * s), fill=c)
    return img.resize((24, 20), Image.LANCZOS)


def make_text(text: str, color, size, pt: int) -> Image.Image:
    scale = 4
    w, h = size[0] * scale, size[1] * scale
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    font = ImageFont.truetype(FONT, pt * scale)
    draw.text((w // 2, h // 2), text, fill=(*color, 255), font=font, anchor="mm")
    return img.resize(size, Image.LANCZOS)


def launcher(theme: str, mode: str) -> bytes:
    code = (
        'local dir = SCRIPT_PATH or ""\n'
        'local ok, runCore = pcall(dofile, dir .. "flux_core.lua")\n'
        'if not ok or type(runCore) ~= "function" then\n'
        '    if package and type(package.path) == "string" then\n'
        '        package.path = dir .. "?.lua;" .. package.path\n'
        '    end\n'
        '    package.loaded["flux_core"] = nil\n'
        '    runCore = require("flux_core")\n'
        'end\n'
        f'runCore("{theme}", "{mode}")\n'
    )
    return code.encode("utf-8")


def main() -> None:
    raw_digits = {d: extract_digit(ROOT / "raw" / "digits" / f"{d}.png") for d in range(10)}
    common_scale_x = min((DIGIT_SIZE[0] - 1) / sp.width for sp in raw_digits.values())
    target_h = min(296, int(min(sp.height for sp in raw_digits.values()) * common_scale_x * STRETCH_Y))
    fitted = {d: fit_tall_digit(sp, target_h) for d, sp in raw_digits.items()}

    files: list[tuple[str, bytes]] = [
        ("lua/empty.png", png_bytes(Image.new("RGBA", (15, 30), (0, 0, 0, 0)))),
    ]
    gold_imgs: dict[str, Image.Image] = {}

    for theme, palette in PALETTES.items():
        bg = make_bg(palette)
        colon = make_colon(palette)
        files.append((f"lua/{theme}_bg.png", png_bytes(bg)))
        files.append((f"lua/{theme}_colon.png", png_bytes(colon)))
        if theme == "gold":
            gold_imgs["bg"] = bg
            gold_imgs["colon"] = colon

        for d in range(10):
            dig = apply_metallic_gradient(fitted[d], palette)
            files.append((f"lua/{theme}_d{d}.png", png_bytes(dig)))
            files.append((f"lua/{theme}_s{d}.png", png_bytes(make_text(str(d), INK, (16, 32), 23))))
            files.append((f"lua/{theme}_dt{d}.png", png_bytes(make_text(str(d), palette["hi"], (16, 32), 23))))
            if theme == "gold":
                gold_imgs[f"d{d}"] = dig

        files.append((f"lua/{theme}_sdot.png", png_bytes(make_text(".", INK, (8, 32), 23))))
        files.append((f"lua/{theme}_sdash.png", png_bytes(make_text("-", INK, (15, 32), 23))))

        for idx, wd in enumerate(WEEKDAYS):
            files.append((f"lua/{theme}_wd{idx}.png", png_bytes(make_text(wd, palette["hi"], (48, 32), 22))))

        for idx, mo in enumerate(MONTHS, 1):
            files.append((f"lua/{theme}_mo{idx}.png", png_bytes(make_text(mo, palette["hi"], (64, 32), 22))))

        for key in MODES:
            ico = make_icon(key, INK)
            lbl = make_text(LABELS[key], INK, (64, 22), 14)
            files.append((f"lua/{theme}_ico_{key}.png", png_bytes(ico)))
            files.append((f"lua/{theme}_lbl_{key}.png", png_bytes(lbl)))
            if theme == "gold":
                gold_imgs[f"ico_{key}"] = ico
                gold_imgs[f"lbl_{key}"] = lbl

    files.append(("lua/flux_core.lua", (ROOT / "lua" / "flux_core.lua").read_bytes()))
    for (lua_name, _), (theme, mode) in zip(STYLES, PRESETS):
        files.append((f"lua/{lua_name}", launcher(theme, mode)))

    canvas = gold_imgs["bg"].copy()
    for x, key in ((4, "d1"), (52, "d2"), (100, "colon"), (113, "d0"), (161, "d0")):
        im = gold_imgs[key]
        canvas.paste(im, (x, 62), im)
    canvas.paste(gold_imgs["ico_hr"], (94, 394), gold_imgs["ico_hr"])
    canvas.paste(gold_imgs["lbl_hr"], (74, 456), gold_imgs["lbl_hr"])

    tail = encode_rle_image(canvas)
    verify_rle_image(tail, 212, 520)

    blob = pack_multistyle_watchface(FACE_ID, FACE_TITLE, files, STYLES, tail)
    verify_watchface_binary(blob, expected_styles=STYLES, check_lua=True)

    dist = ROOT / "dist"
    dist.mkdir(parents=True, exist_ok=True)
(dist / "flux_ru_band11.face").write_bytes(blob)
(dist / "flux_ru_band11.bin").write_bytes(blob)
if name == "main":
main()
