"""
stitch_contact_sheet.py — Generates TWO crisp visual audit sheets from the rendered Blender 4.2 PNGs:
  1. verification_8_interactions_sheet.png (4x2 high-res grid of the exact 8 mandatory interaction verification frames!)
  2. audit_contact_sheet.png (4x3 complete 5-location overview!)
"""
import glob
import os
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KF_DIR = os.path.join(ROOT, "build", "keyframes")

INTERACTION_8_ORDER = [
    ("scene_02_coober_f0766.png",    "1A. Coober Bar: Jack Pushes Glass (25.5s)"),
    ("scene_02_coober_f0808.png",    "1B. Coober Bar: Raka Catches Glass (26.9s)"),
    ("scene_03_thimphu_f1085.png",   "2A. Thimphu: Tashi STOP A / GO B (36.2s)"),
    ("scene_03_thimphu_f1148.png",   "2B. Thimphu: Tashi Conducts Swap (38.3s)"),
    ("scene_04_giethoorn_f1342.png", "3A. Giethoorn: Boat_Root Locked (44.7s)"),
    ("scene_04_giethoorn_f1492.png", "3B. Giethoorn: Parabola Mailbox Toss (49.7s)"),
    ("scene_05_nara_f1852.png",      "4A. Nara: 3 Spaced Deer Bowing (61.7s)"),
    ("scene_05_nara_f1894.png",      "4B. Nara: Deer Nibbles Senbei (63.1s)"),
]

LABELS = {
    "scene_01_diomede_f0016.png":   "0A. Diomede Hook + Dusk Sky (0.5s)",
    "scene_01_diomede_f0462.png":   "0B. Diomede: 2 Islands + Nuka (15.4s)",
    **dict(INTERACTION_8_ORDER),
    "scene_05_nara_f1600.png":      "5A. Nara: Crisp Torii & Forest (53.3s)",
    "scene_05_nara_f2065.png":      "5B. Outro: Cheeky Deer + Title (68.8s)",
}


def _load_fonts():
    for fpath in (
        "C:/Windows/Fonts/segoeuib.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    ):
        if os.path.exists(fpath):
            return ImageFont.truetype(fpath, 28), ImageFont.truetype(fpath, 17)
    d = ImageFont.load_default()
    return d, d


def _build_grid(items, cols, rows, cw, ch, title, out_path):
    ft, fl = _load_fonts()
    pad = 18
    sheet = Image.new("RGB", (pad + cols * (cw + pad), 80 + rows * (ch + 44 + pad)), (18, 16, 26))
    draw = ImageDraw.Draw(sheet)
    draw.text((24, 22), title, font=ft, fill=(248, 245, 252))
    for i, (fp, label) in enumerate(items[: cols * rows]):
        r, c = divmod(i, cols)
        x = pad + c * (cw + pad)
        y = 80 + r * (ch + 44 + pad)
        im = Image.open(fp).convert("RGB").resize((cw, ch), Image.Resampling.LANCZOS)
        sheet.paste(im, (x, y))
        draw.rectangle([x, y, x + cw, y + ch], outline=(105, 96, 138), width=2)
        draw.text((x + 6, y + ch + 8), label, font=fl, fill=(205, 238, 255))
    sheet.save(out_path, quality=94)
    print("Saved:", out_path)


def main():
    files = sorted(glob.glob(os.path.join(KF_DIR, "scene_*.png")))
    if not files:
        raise RuntimeError("No keyframes found in " + KF_DIR)

    # 1) Dedicated 4x2 High-Res Sheet for the 8 Mandatory Interaction Verification Frames!
    inter_items = []
    for bn, lbl in INTERACTION_8_ORDER:
        fp = os.path.join(KF_DIR, bn)
        if os.path.exists(fp):
            inter_items.append((fp, lbl))
    if inter_items:
        _build_grid(
            inter_items, cols=4, rows=2, cw=420, ch=746,
            title="8-FRAME INTERACTION VERIFICATION SHEET (COOBER BAR • THIMPHU TASHI • GIETHOORN BOAT • NARA DEER)",
            out_path=os.path.join(KF_DIR, "verification_8_interactions_sheet.png"),
        )

    # 2) Complete 4x3 Overview Sheet (All 12 Frames across 5 Locations!)
    all_items = [(fp, LABELS.get(os.path.basename(fp), os.path.basename(fp))) for fp in files]
    _build_grid(
        all_items, cols=4, rows=3, cw=360, ch=640,
        title="BLENDER 4.2 EEVEE NEXT (v3) — 5-LOCATION COMPLETE VISUAL AUDIT SHEET (9:16)",
        out_path=os.path.join(KF_DIR, "audit_contact_sheet.png"),
    )


if __name__ == "__main__":
    main()
