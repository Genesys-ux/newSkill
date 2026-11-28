"""Build a crisp 4x3 visual audit contact sheet from all 12 rendered Blender 4.2 keyframes."""
import glob
import os
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KF_DIR = os.path.join(ROOT, "build", "keyframes")

LABELS = {
    "scene_01_diomede_f0018.png": "1A. Hook: Holo Globe (0.6s)",
    "scene_01_diomede_f0125.png": "1B. Diomede: Raka Close-up (4.2s)",
    "scene_01_diomede_f0455.png": "1C. Bering: Date Line + Nuka (15.2s)",
    "scene_02_coober_f0580.png":  "2A. Coober Pedy: 45°C Surface (19.3s)",
    "scene_02_coober_f0795.png":  "2B. Cutaway Dugout Opal Cafe (26.5s)",
    "scene_03_thimphu_f0934.png": "3A. Thimphu: No Traffic Light (31.1s)",
    "scene_03_thimphu_f1110.png": "3B. Thimphu: Tashi 360 Booth (37.0s)",
    "scene_04_giethoorn_f1320.png": "4A. Giethoorn: Under Bridge (44.0s)",
    "scene_04_giethoorn_f1470.png": "4B. Giethoorn: Anouk & Boat (49.0s)",
    "scene_05_nara_f1600.png":    "5A. Nara: Torii & Lanterns (53.3s)",
    "scene_05_nara_f1858.png":    "5B. Nara: 3 Bowing Sika Deer (61.9s)",
    "scene_05_nara_f2065.png":    "5C. Outro: Cheeky Deer + Title (68.8s)",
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
