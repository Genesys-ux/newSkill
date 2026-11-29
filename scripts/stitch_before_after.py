"""
stitch_before_after.py — Build crisp side-by-side BEFORE vs AFTER 9:16 Contact Sheet PNG
for single-location technical artist verification (e.g., Diomede @0.5s & @15.4s).
"""
import argparse
import os
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _load_fonts():
    for fpath in (
        "C:/Windows/Fonts/segoeuib.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    ):
        if os.path.exists(fpath):
            return ImageFont.truetype(fpath, 30), ImageFont.truetype(fpath, 20)
    d = ImageFont.load_default()
    return d, d


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--scene", default="scene_01_diomede")
    ap.add_argument("--frames", default="16,462")
    ap.add_argument("--dir", default=os.path.join(ROOT, "build", "keyframes"))
    args = ap.parse_args()

    frames = [int(x.strip()) for x in args.frames.split(",") if x.strip()]
    ft, fl = _load_fonts()
    cw, ch = 540, 960
    pad = 22
    cols = 2
    rows = len(frames)

    sheet = Image.new("RGB", (pad + cols * (cw + pad), 88 + rows * (ch + 48 + pad)), (16, 18, 26))
    draw = ImageDraw.Draw(sheet)
    draw.text((24, 24), f"BEFORE vs AFTER VERIFICATION — {args.scene.upper()} (9:16 EEVEE NEXT)", font=ft, fill=(248, 248, 255))

    for r, f in enumerate(frames):
        ts = f / 30.0
        for c, tag in enumerate(("BEFORE", "AFTER")):
            fp = os.path.join(args.dir, f"{args.scene}_{tag.lower()}_f{f:04d}.png")
            x = pad + c * (cw + pad)
            y = 88 + r * (ch + 48 + pad)
            if os.path.exists(fp):
                im = Image.open(fp).convert("RGB").resize((cw, ch), Image.Resampling.LANCZOS)
                sheet.paste(im, (x, y))
            col_bd = (180, 95, 95) if tag == "BEFORE" else (80, 210, 145)
            draw.rectangle([x, y, x + cw, y + ch], outline=col_bd, width=3)
            draw.text((x + 10, y + ch + 10), f"{tag} — @{ts:.1f}s (frame {f})", font=fl, fill=col_bd)

    out_path = os.path.join(args.dir, f"{args.scene}_before_after_sheet.png")
    sheet.save(out_path, quality=95)
    print("Saved Before/After sheet:", out_path)


if __name__ == "__main__":
    main()
