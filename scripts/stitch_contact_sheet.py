"""Build a crisp 4x3 visual audit contact sheet from all 12 rendered Blender 4.2 keyframes."""
import glob
import os
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KF_DIR = os.path.join(ROOT, "build", "keyframes")

LABELS = {
    "scene_01_diomede_f0016.png":   "1A. Hook: Clean Raka + Arctic Dusk (0.5s)",
    "scene_01_diomede_f0125.png":   "1B. Diomede: Raka & Snowy Village (4.2s)",
    "scene_01_diomede_f0462.png":   "1C. 2 Islands + SENIN/SELASA + Nuka (15.4s)",
    "scene_02_coober_f0585.png":    "2A. Coober Pedy: Sign & 45°C Noon (19.5s)",
    "scene_02_coober_f0800.png":    "2B. Vaulted Dugout Opal Cafe (26.7s)",
    "scene_03_thimphu_f0934.png":   "3A. Thimphu: Himalaya & No Light (31.1s)",
    "scene_03_thimphu_f1105.png":   "3B. Thimphu: Tashi Open Booth 360 (36.8s)",
    "scene_04_giethoorn_f1335.png": "4A. Giethoorn: Boat Under Bridge (44.5s)",
    "scene_04_giethoorn_f1504.png": "4B. Giethoorn: Open Mailbox Toss (50.1s)",
    "scene_05_nara_f1595.png":      "5A. Nara: Crisp Torii & Maples (53.2s)",
    "scene_05_nara_f1852.png":      "5B. Nara: Raka & 3 Bowing Deer (61.7s)",
    "scene_05_nara_f2070.png":      "5C. Outro: Cheeky Deer + Safe Title (69.0s)",
}


def main():
    files = sorted(glob.glob(os.path.join(KF_DIR, "scene_*.png")))
    if not files:
        raise RuntimeError("No keyframes found in " + KF_DIR)
    cw, ch = 360, 640
    cols, rows = 4, 3
    pad = 18
    sheet = Image.new("RGB", (pad + cols * (cw + pad), 80 + rows * (ch + 44 + pad)), (20, 18, 28))
    draw = ImageDraw.Draw(sheet)
    ft = fl = None
    for fpath in (
        "C:/Windows/Fonts/segoeuib.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    ):
        if os.path.exists(fpath):
            ft = ImageFont.truetype(fpath, 28)
            fl = ImageFont.truetype(fpath, 17)
            break
    if ft is None:
        ft = fl = ImageFont.load_default()

    draw.text((24, 22), "BLENDER 4.2 EEVEE NEXT — 5-LOCATION VISUAL AUDIT SHEET (9:16 HYBRID 2.5D + 3D)", font=ft, fill=(248, 245, 252))

    for i, fp in enumerate(files[:12]):
        r, c = divmod(i, cols)
        x = pad + c * (cw + pad)
        y = 80 + r * (ch + 44 + pad)
        im = Image.open(fp).convert("RGB").resize((cw, ch), Image.Resampling.LANCZOS)
        sheet.paste(im, (x, y))
        draw.rectangle([x, y, x + cw, y + ch], outline=(90, 82, 118), width=2)
        bn = os.path.basename(fp)
        draw.text((x + 6, y + ch + 8), LABELS.get(bn, bn), font=fl, fill=(195, 232, 250))

    out = os.path.join(KF_DIR, "audit_contact_sheet.png")
    sheet.save(out, quality=94)
    print("Saved audit contact sheet:", out)


if __name__ == "__main__":
    main()
