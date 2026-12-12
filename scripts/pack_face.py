#!/usr/bin/env python3
from __future__ import annotations

import subprocess
import sys
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
FACEKIT_ROOT = ROOT / ".facekit"
if str(FACEKIT_ROOT) not in sys.path:
    sys.path.insert(0, str(FACEKIT_ROOT))

from facekit.packer import pack_multistyle_watchface, verify_watchface_binary
from facekit.rle import encode_rle_image, verify_rle_image

FACE_ID = "167288412"
FACE_TITLE = "Flux RU Band 11"

THEMES = ("gold", "bronze", "silver")
MODES = ("hr", "sleep", "steps", "battery")

PRESETS = [(theme, mode) for theme in THEMES for mode in MODES]
STYLES = [
    ("main.lua" if idx == 0 else f"s{idx}.lua", (mode, mode, mode))
    for idx, (_, mode) in enumerate(PRESETS)
]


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


def build_preview(assets_root: Path) -> Image.Image:
    gold = assets_root / "gold"
    canvas = Image.open(gold / "bg.png").convert("RGBA")
    for x, fname in ((8, "1.png"), (54, "0.png"), (98, "colon.png"), (116, "0.png"), (162, "9.png")):
        im = Image.open(gold / "digits" / fname).convert("RGBA")
        canvas.paste(im, (x, 72), im)
    lbl_path = gold / "labels" / "hr.png"
    if lbl_path.exists():
        lbl = Image.open(lbl_path).convert("RGBA")
        canvas.paste(lbl, (74, 454), lbl)
    return canvas


def main() -> None:
    subprocess.run([sys.executable, str(ROOT / "scripts" / "build_assets.py")], cwd=ROOT, check=True)
    assets_root = ROOT / "assets" if (ROOT / "assets" / "gold" / "bg.png").exists() else ROOT / "build"

    files: list[tuple[str, bytes]] = []
    for theme in ("bronze", "silver", "gold"):
        tdir = assets_root / theme
        files.append((f"lua/{theme}_bg.png", (tdir / "bg.png").read_bytes()))
        files.append((f"lua/{theme}_colon.png", (tdir / "digits" / "colon.png").read_bytes()))
        for d in range(10):
            files.append((f"lua/{theme}_d{d}.png", (tdir / "digits" / f"{d}.png").read_bytes()))
        for key in MODES:
            files.append((f"lua/{theme}_lbl_{key}.png", (tdir / "labels" / f"{key}.png").read_bytes()))

    files.append(("lua/flux_core.lua", (ROOT / "lua" / "flux_core.lua").read_bytes()))
    for (lua_name, _), (theme, mode) in zip(STYLES, PRESETS):
        files.append((f"lua/{lua_name}", launcher(theme, mode)))

    preview = build_preview(assets_root).resize((212, 520), Image.Resampling.LANCZOS)
    tail = encode_rle_image(preview)
    verify_rle_image(tail, 212, 520)

    blob = pack_multistyle_watchface(FACE_ID, FACE_TITLE, files, STYLES, tail)
    verify_watchface_binary(blob, expected_styles=STYLES, check_lua=True)

    dist = ROOT / "dist"
    dist.mkdir(parents=True, exist_ok=True)
    (dist / "flux_ru_band11.face").write_bytes(blob)
    (dist / "flux_ru_band11.bin").write_bytes(blob)


if __name__ == "__main__":
    main()
