#!/usr/bin/env python3
import os
import sys
import glob
import shutil
import time
from PIL import Image, ImageDraw, ImageFont

facekit_dir = os.path.abspath(".facekit")
sys.path.insert(0, facekit_dir)

for root, dirs, files_found in os.walk(facekit_dir):
    if any(f.endswith(".py") for f in files_found):
        sys.path.insert(0, root)

try:
    from facekit import pack_multistyle_watchface, encode_rle_image
except ImportError:
    try:
        from rle import encode_rle_image
        from pack import pack_multistyle_watchface
    except ImportError:
        import importlib
        pack_multistyle_watchface = None
        encode_rle_image = None
        for mod_name in ["builder", "core", "api", "main", "utils", "pack", "rle", "facekit"]:
            try:
                mod = importlib.import_module(mod_name)
                if hasattr(mod, "pack_multistyle_watchface") and not pack_multistyle_watchface:
                    pack_multistyle_watchface = getattr(mod, "pack_multistyle_watchface")
                if hasattr(mod, "encode_rle_image") and not encode_rle_image:
                    encode_rle_image = getattr(mod, "encode_rle_image")
            except ImportError:
                pass

def find_valid_app_keys():
    import re
    packer_path = os.path.join(facekit_dir, "facekit", "packer.py")
    if not os.path.exists(packer_path):
        for root, dirs, files in os.walk(facekit_dir):
            if "packer.py" in files:
                packer_path = os.path.join(root, "packer.py")
                break
    if os.path.exists(packer_path):
        with open(packer_path, "r", encoding="utf-8") as pf:
            content = pf.read()
            matches = re.findall(r'[\'"]([a-zA-Z0-9_-]+)[\'"]\s*:', content)
            if len(matches) >= 3:
                unique = list(dict.fromkeys(matches))
                return tuple(unique[:3])
    return ("hr", "sl", "st")

FACE_ID = "flux_pro_xi11"
FACE_TITLE = "Flux Pro"

METALLICS = {
    "bronze": {"base": (195, 135, 90), "hi": (245, 205, 170), "sh": (80, 50, 30)},
    "gold":   {"base": (235, 185, 60), "hi": (255, 240, 160), "sh": (100, 75, 20)},
    "silver": {"base": (210, 215, 225), "hi": (255, 255, 255), "sh": (85, 90, 100)}
}

def apply_metallic_gradient(img, palette):
    w, h = img.size
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    alpha = img.split()[3]
    grad = Image.new("RGBA", (w, h))
    base, hi, sh = palette["base"], palette["hi"], palette["sh"]
    for y in range(h):
        factor = y / float(h)
        if factor < 0.25:
            t = factor / 0.25
            r = int(hi[0] * (1 - t) + base[0] * t)
            g = int(hi[1] * (1 - t) + base[1] * t)
            b = int(hi[2] * (1 - t) + base[2] * t)
        elif factor < 0.75:
            r, g, b = base
        else:
            t = (factor - 0.75) / 0.25
            r = int(base[0] * (1 - t) + sh[0] * t)
            g = int(base[1] * (1 - t) + sh[1] * t)
            b = int(base[2] * (1 - t) + sh[2] * t)
        for x in range(w):
            grad.putpixel((x, y), (r, g, b, 255))
    out.paste(grad, (0, 0), alpha)
    return out

def generate_assets():
    os.makedirs("dist/assets", exist_ok=True)
    font_path = "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"
    font_date = ImageFont.truetype(font_path, 18)
    font_num = ImageFont.truetype(font_path, 28)
    font_lbl = ImageFont.truetype(font_path, 11)

    date_text = "СБ 12 ДЕК"
    bbox = font_date.getbbox(date_text)
    img_date = Image.new("RGBA", (bbox[2] + 4, bbox[3] + 4), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img_date)
    draw.text((2, 2), date_text, font=font_date, fill=(200, 205, 215, 255))
    img_date.save("dist/assets/date_current.png")

    for theme, pal in METALLICS.items():
        ring = Image.new("RGBA", (110, 110), (0, 0, 0, 0))
        draw = ImageDraw.Draw(ring)
        draw.ellipse([3, 3, 107, 107], outline=(255, 255, 255, 255), width=4)
        apply_metallic_gradient(ring, pal).save(f"dist/assets/ring_{theme}.png")

        colon = Image.new("RGBA", (16, 50), (0, 0, 0, 0))
        draw = ImageDraw.Draw(colon)
        draw.ellipse([4, 10, 12, 18], fill=(255, 255, 255, 255))
        draw.ellipse([4, 32, 12, 40], fill=(255, 255, 255, 255))
        apply_metallic_gradient(colon, pal).save(f"dist/assets/colon_{theme}.png")

        for w_type in ["heart_rate", "sleep", "steps", "battery"]:
            icon = Image.new("RGBA", (20, 20), (0, 0, 0, 0))
            draw = ImageDraw.Draw(icon)
            if w_type == "heart_rate":
                draw.polygon([(10, 16), (2, 8), (6, 2), (10, 6), (14, 2), (18, 8)], fill=(255, 255, 255, 255))
            elif w_type == "sleep":
                draw.arc([2, 2, 18, 18], 30, 300, fill=(255, 255, 255, 255), width=3)
            elif w_type == "steps":
                draw.rectangle([4, 8, 16, 16], fill=(255, 255, 255, 255))
            else:
                draw.rectangle([5, 3, 15, 17], fill=(255, 255, 255, 255))
            apply_metallic_gradient(icon, pal).save(f"dist/assets/icon_{w_type}_{theme}.png")

        sample_vals = [str(i) for i in range(0, 105)] + [f"{i}.{d}" for i in range(0, 15) for d in range(0, 10)]
        for val in sample_vals:
            bbox = font_num.getbbox(val)
            nw, nh = max(bbox[2] + 4, 1), max(bbox[3] + 4, 1)
            num_img = Image.new("RGBA", (nw, nh), (0, 0, 0, 0))
            draw = ImageDraw.Draw(num_img)
            draw.text((2, 2), val, font=font_num, fill=(255, 255, 255, 255))
            apply_metallic_gradient(num_img, pal).save(f"dist/assets/num_{val}_{theme}.png")

    labels = {"heart_rate": "УД/М", "sleep": "СОН", "steps": "ШАГИ", "battery": "%"}
    for w_type, txt in labels.items():
        bbox = font_lbl.getbbox(txt)
        lbl_img = Image.new("RGBA", (bbox[2] + 4, bbox[3] + 4), (0, 0, 0, 0))
        draw = ImageDraw.Draw(lbl_img)
        draw.text((2, 2), txt, font=font_lbl, fill=(160, 165, 175, 255))
        lbl_img.save(f"dist/assets/label_{w_type}.png")

def build_package():
    # Запоминаем время старта, чтобы отследить ВСЕ новые файлы
    start_time = time.time()
    
    generate_assets()

    image_paths = glob.glob("raw/digits/*.png") + glob.glob("dist/assets/*.png")
    files = []
    for f in image_paths:
        clean_name = f
        if clean_name.startswith("dist/"):
            clean_name = clean_name[5:]
        with Image.open(f) as im:
            files.append((clean_name, encode_rle_image(im)))

    with open("lua/flux_core.lua", "rb") as lf:
        files.append(("lua/flux_core.lua", lf.read()))
    
    valid_slots = find_valid_app_keys()
    STYLES = []
    presets = [
        ("bronze", "heart_rate"), ("bronze", "sleep"), ("bronze", "steps"), ("bronze", "battery"),
        ("gold", "heart_rate"),   ("gold", "sleep"),   ("gold", "steps"),   ("gold", "battery"),
        ("silver", "heart_rate"), ("silver", "sleep"), ("silver", "steps"), ("silver", "battery")
    ]

    for idx, (theme, widget) in enumerate(presets):
        content = f'local core = require("lua/flux_core")\ncore.init("{theme}", "{widget}")'
        if idx == 0:
            files.append(("main.lua", content.strip().encode("utf-8")))
        else:
            files.append((f"lua/s{idx}.lua", content.strip().encode("utf-8")))
            STYLES.append((f"s{idx}.lua", valid_slots))

    tail = b""
    
    print("Calling pack_multistyle_watchface...")
    pack_multistyle_watchface(FACE_ID, FACE_TITLE, files, STYLES, tail)
    print("Pack finished.")
    
    # ИЩЕМ АБСОЛЮТНО ВСЕ ФАЙЛЫ, СОЗДАННЫЕ ПОСЛЕ СТАРТА СКРИПТА
    os.makedirs("dist", exist_ok=True)
    found_any = False
    for root, dirs, walk_files in os.walk("."):
        # Пропускаем папки с исходниками и гитом
        if ".git" in root or ".facekit" in root or "raw" in root:
            continue
        for wf in walk_files:
            full_path = os.path.join(root, wf)
            # Если файл создан только что и это не PNG/PY/LUA
            if os.path.getmtime(full_path) >= start_time:
                ext = os.path.splitext(wf)[1].lower()
                if ext not in [".png", ".py", ".lua", ".pyc"]:
                    dest = os.path.join("dist", wf)
                    if full_path != dest:
                        shutil.copy2(full_path, dest)
                        print(f"FOUND AND COPIED OUTPUT FILE: {full_path} -> {dest}")
                        found_any = True

    if not found_any:
        print("WARNING: No new non-png files were created by the packer!")

if __name__ == "__main__":
    build_package()
