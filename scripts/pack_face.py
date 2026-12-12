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
THEMES = {
    "bronze": [(236, 194, 156), (176, 122, 82), (96, 62, 40)],
    "silver": [(246, 248, 252), (186, 192, 200), (108, 114, 124)],
    "gold":   [(255, 234, 170), (212, 168, 76), (124, 90, 32)],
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


def lerp(stops, t: float) -> tuple[int, int, int]:
    pos = t * (len(stops) - 1)
    i = min(int(pos), len(stops) - 2)
    f = pos - i
    return tuple(int(stops[i][c] + (stops[i + 1][c] - stops[i][c]) * f) for c in range(3))


def extract_digit(src: Path) -> Image.Image:
    img = Image.open(src).convert("RGBA")
    bbox = img.getchannel("A").getbbox()
    return img.crop(bbox) if bbox else img


def fit_uniform_height(sprite: Image.Image, target_h: int, size=(44, 300), pad_y=8) -> Image.Image:
    scale = target_h / max(1, sprite.height)
    nw = max(1, int(sprite.width * scale))
    nh = max(1, int(sprite.height * scale))
    if nw > size[0] - 2:
        k = (size[0] - 2) / nw
        nw = size[0] - 2
        nh = max(1, int(nh * k))
    resized = sprite.resize((nw, nh), Image.LANCZOS)
    canvas = Image.new("RGBA", size, (0, 0, 0, 0))
    canvas.paste(resized, ((size[0] - nw) // 2, size[1] - pad_y - nh), resized)
    return canvas


def tint_digit(sprite: Image.Image, stops, theme: str) -> Image.Image:
    img = sprite.copy()
    if theme == "bronze":
        return img
    alpha = img.getchannel("A")
    px = img.load()
    w, h = img.size
    for y in range(h):
        for x in range(w):
            r, g, b, a = px[x, y]
            if a == 0:
                continue
            tone = min(1.0, max(0.0, (0.299 * r + 0.587 * g + 0.114 * b) / 145.0))
            col = lerp(stops[::-1], tone)
            px[x, y] = (*col, a)
    img.putalpha(alpha)
    return img


def make_colon(stops, size=(16, 300)) -> Image.Image:
    img = Image.new("RGBA", size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    for cy in (132, 172):
        draw.ellipse((3, cy - 5, 13, cy + 5), fill=(*stops[1], 255), outline=(*stops[2], 255), width=2)
    return img


def make_bg(stops) -> Image.Image:
    scale = 4
    w, h = 212 * scale, 520 * scale
    img = Image.new("RGBA", (w, h), (0, 0, 0, 255))
    draw = ImageDraw.Draw(img)
    box = (52 * scale, 388 * scale, 160 * scale, 496 * scale)
    draw.ellipse(box, fill=(18, 18, 21, 255), outline=(*stops[1], 255), width=10 * scale)
    return img.resize((212, 520), Image.LANCZOS)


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
        d.ellipse((3 * s, 3 * s, 12 * s, 12 * s), fill=c)
        d.ellipse((12 * s, 3 * s, 21 * s, 12 * s), fill=c)
        d.polygon([(4 * s, 9 * s), (20 * s, 9 * s), (12 * s, 18 * s)], fill=c)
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


def make_text(text: str, color, size, pt: int, scale_x=0.82) -> Image.Image:
    pad_w = int(size[0] / scale_x) + 16
    tmp = Image.new("RGBA", (pad_w, size[1]), (0, 0, 0, 0))
    draw = ImageDraw.Draw(tmp)
    font = ImageFont.truetype(FONT, pt)
    draw.text((pad_w // 2, size[1] // 2), text, fill=(*color, 255), font=font, anchor="mm")
    new_w = max(1, int(pad_w * scale_x))
    squished = tmp.resize((new_w, size[1]), Image.LANCZOS)
    out = Image.new("RGBA", size, (0, 0, 0, 0))
    out.paste(squished, ((size[0] - new_w) // 2, 0), squished)
    return out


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
    common_scale = min(42 / sp.width for sp in raw_digits.values())
    target_h = min(284, int(min(sp.height for sp in raw_digits.values()) * common_scale))
    fitted = {d: fit_uniform_height(sp, target_h) for d, sp in raw_digits.items()}

    files: list[tuple[str, bytes]] = [
        ("lua/empty.png", png_bytes(Image.new("RGBA", (15, 30), (0, 0, 0, 0)))),
    ]
    gold_imgs: dict[str, Image.Image] = {}

    for theme, stops in THEMES.items():
        bg = make_bg(stops)
        colon = make_colon(stops)
        files.append((f"lua/{theme}_bg.png", png_bytes(bg)))
        files.append((f"lua/{theme}_colon.png", png_bytes(colon)))
        if theme == "gold":
            gold_imgs["bg"] = bg
            gold_imgs["colon"] = colon

        for d in range(10):
            dig = tint_digit(fitted[d], stops, theme)
            files.append((f"lua/{theme}_d{d}.png", png_bytes(dig)))
            files.append((f"lua/{theme}_s{d}.png", png_bytes(make_text(str(d), stops[0], (15, 30), 26))))
            if theme == "gold":
                gold_imgs[f"d{d}"] = dig

        files.append((f"lua/{theme}_sdot.png", png_bytes(make_text(".", stops[0], (8, 30), 26, 1.0))))
        files.append((f"lua/{theme}_sdash.png", png_bytes(make_text("-", stops[0], (15, 30), 26))))

        for idx, wd in enumerate(WEEKDAYS):
            files.append((f"lua/{theme}_wd{idx}.png", png_bytes(make_text(wd, stops[0], (44, 28), 22))))

        for idx, mo in enumerate(MONTHS, 1):
            files.append((f"lua/{theme}_mo{idx}.png", png_bytes(make_text(mo, stops[0], (58, 28), 22))))

        for key in MODES:
            ico = make_icon(key, stops[0])
            lbl = make_text(LABELS[key], stops[0], (64, 18), 14)
            files.append((f"lua/{theme}_ico_{key}.png", png_bytes(ico)))
            files.append((f"lua/{theme}_lbl_{key}.png", png_bytes(lbl)))
            if theme == "gold":
                gold_imgs[f"ico_{key}"] = ico
                gold_imgs[f"lbl_{key}"] = lbl

    files.append(("lua/flux_core.lua", (ROOT / "lua" / "flux_core.lua").read_bytes()))
    for (lua_name, _), (theme, mode) in zip(STYLES, PRESETS):
        files.append((f"lua/{lua_name}", launcher(theme, mode)))

    canvas = gold_imgs["bg"].copy()
    for x, key in ((8, "d1"), (54, "d0"), (98, "colon"), (116, "d0"), (162, "d9")):
        im = gold_imgs[key]
        canvas.paste(im, (x, 72), im)
    canvas.paste(gold_imgs["ico_sleep"], (94, 403), gold_imgs["ico_sleep"])
    canvas.paste(gold_imgs["lbl_sleep"], (74, 460), gold_imgs["lbl_sleep"])

    tail = encode_rle_image(canvas)
    verify_rle_image(tail, 212, 520)

    blob = pack_multistyle_watchface(FACE_ID, FACE_TITLE, files, STYLES, tail)
    verify_watchface_binary(blob, expected_styles=STYLES, check_lua=True)

    dist = ROOT / "dist"
    dist.mkdir(parents=True, exist_ok=True)
    (dist / "flux_ru_band11.face").write_bytes(blob)
    (dist / "flux_ru_band11.bin").write_bytes(blob)


if __name__ == "__main__":
    main()
