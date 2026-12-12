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


def fit_canvas(sprite: Image.Image, size=(44, 300), pad_y=4) -> Image.Image:
    max_w = size[0] - 2
    max_h = size[1] - pad_y * 2
    scale = min(max_w / sprite.width, max_h / sprite.height)
    nw = max(1, int(sprite.width * scale))
    nh = max(1, int(sprite.height * scale))
    resized = sprite.resize((nw, nh), Image.LANCZOS)
    canvas = Image.new("RGBA", size, (0, 0, 0, 0))
    canvas.paste(resized, ((size[0] - nw) // 2, size[1] - pad_y - nh), resized)
    return canvas


def tint_digit(src: Path, stops, theme: str) -> Image.Image:
    sprite = fit_canvas(extract_digit(src))
    if theme == "bronze":
        return sprite
    alpha = sprite.getchannel("A")
    px = sprite.load()
    w, h = sprite.size
    for y in range(h):
        for x in range(w):
            r, g, b, a = px[x, y]
            if a == 0:
                continue
            tone = min(1.0, max(0.0, (0.299 * r + 0.587 * g + 0.114 * b) / 145.0))
            col = lerp(stops[::-1], tone)
            px[x, y] = (*col, a)
    sprite.putalpha(alpha)
    return sprite


def make_colon(stops, size=(16, 300)) -> Image.Image:
    img = Image.new("RGBA", size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    for cy in (112, 188):
        draw.ellipse((2, cy - 6, 14, cy + 6), fill=(*stops[1], 255), outline=(*stops[2], 255), width=2)
    return img


def make_bg(accent) -> Image.Image:
    img = Image.new("RGBA", (212, 520), (0, 0, 0, 255))
    draw = ImageDraw.Draw(img)
    draw.ellipse((56, 392, 156, 492), fill=(20, 20, 23, 255), outline=(*accent, 255), width=2)
    return img


def make_label(text: str, color, size=(64, 18), pt=14, scale_x=0.84) -> Image.Image:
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
    files: list[tuple[str, bytes]] = []
    gold_imgs: dict[str, Image.Image] = {}

    for theme, stops in THEMES.items():
        bg = make_bg(stops[1])
        colon = make_colon(stops)
        files.append((f"lua/{theme}_bg.png", png_bytes(bg)))
        files.append((f"lua/{theme}_colon.png", png_bytes(colon)))
        if theme == "gold":
            gold_imgs["bg"] = bg
            gold_imgs["colon"] = colon

        for d in range(10):
            dig = tint_digit(ROOT / "raw" / "digits" / f"{d}.png", stops, theme)
            files.append((f"lua/{theme}_d{d}.png", png_bytes(dig)))
            if theme == "gold":
                gold_imgs[f"d{d}"] = dig

        for key in MODES:
            lbl = make_label(LABELS[key], stops[0])
            files.append((f"lua/{theme}_lbl_{key}.png", png_bytes(lbl)))
            if theme == "gold":
                gold_imgs[f"lbl_{key}"] = lbl

    files.append(("lua/flux_core.lua", (ROOT / "lua" / "flux_core.lua").read_bytes()))
    for (lua_name, _), (theme, mode) in zip(STYLES, PRESETS):
        files.append((f"lua/{lua_name}", launcher(theme, mode)))

    canvas = gold_imgs["bg"].copy()
    for x, key in ((8, "d1"), (54, "d0"), (98, "colon"), (116, "d0"), (162, "d9")):
        im = gold_imgs[key]
        canvas.paste(im, (x, 72), im)
    canvas.paste(gold_imgs["lbl_hr"], (74, 454), gold_imgs["lbl_hr"])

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
