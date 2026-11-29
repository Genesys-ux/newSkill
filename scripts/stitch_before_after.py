"""
stitch_before_after.py — Build comprehensive BEFORE vs AFTER 9:16 Verification Sheet PNG
for single-location technical artist sign-off (Diomede @0.5s & @15.4s):
  - Row 1-2: Full 9:16 BEFORE vs AFTER (@0.5s f=16 & @15.4s f=462)
  - Row 3:   200% Zoom Crops of Pier Wood Planks at @0.5s (BEFORE vs AFTER)
  - Row 4:   200% Zoom Crops of Pier Wood Planks at @15.4s (BEFORE vs AFTER — anti-moire check!)
  - Row 5:   200% Zoom Crops of "SENIN 09:00" Signage at @15.4s (BEFORE vs AFTER — 3D bevel/sharpness check!)
  - Row 6:   540px Phone-Width Simulation (exact 540x960 native scale + Reels/TikTok 12%/20% Safe-Zone overlay!)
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
            return (
                ImageFont.truetype(fpath, 28),
                ImageFont.truetype(fpath, 19),
                ImageFont.truetype(fpath, 15),
            )
    d = ImageFont.load_default()
    return d, d, d


def _crop_zoom_200(im: Image.Image, u_center: float, v_bottom_center: float, out_w: int = 540, out_h: int = 400) -> Image.Image:
    """
    Exact 200% magnification crop centered on Blender NDC (u_center, v_bottom_center),
    where u in [0..1] left->right and v in [0..1] bottom->top.
    """
    w, h = im.size
    src_w = max(16, int(round(out_w / 2.0)))
    src_h = max(16, int(round(out_h / 2.0)))
    cx = int(round(u_center * w))
    cy = int(round((1.0 - v_bottom_center) * h))
    x0 = max(0, min(w - src_w, cx - src_w // 2))
    y0 = max(0, min(h - src_h, cy - src_h // 2))
    crop = im.crop((x0, y0, x0 + src_w, y0 + src_h))
    return crop.resize((out_w, out_h), Image.Resampling.BICUBIC)


def _draw_dashed_hline(draw: ImageDraw.ImageDraw, x0: int, x1: int, y: int, color, dash=12, gap=8, width=2):
    x = x0
    while x < x1:
        draw.line([(x, y), (min(x1, x + dash), y)], fill=color, width=width)
        x += dash + gap


def _draw_safe_zone_overlay(im: Image.Image, font_sm) -> Image.Image:
    """Draw 12% top & 20% bottom Reels/TikTok UI safe-zone guides on a copy of the 540x960 frame."""
    ov = im.convert("RGBA")
    w, h = ov.size
    y_top = int(round(h * 0.12))
    y_bot = int(round(h * 0.80))

    shade = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    sd = ImageDraw.Draw(shade)
    sd.rectangle([0, 0, w, y_top], fill=(220, 50, 50, 52))
    sd.rectangle([0, y_bot, w, h], fill=(220, 50, 50, 52))
    ov = Image.alpha_composite(ov, shade).convert("RGB")

    d = ImageDraw.Draw(ov)
    _draw_dashed_hline(d, 0, w, y_top, (255, 110, 110), width=2)
    _draw_dashed_hline(d, 0, w, y_bot, (255, 110, 110), width=2)
    d.text((12, 8), "TOP 12% UI ZONE (AVOID TEXT)", font=font_sm, fill=(255, 170, 170))
    d.text((12, y_bot + 8), "BOTTOM 20% UI ZONE (REELS / TIKTOK)", font=font_sm, fill=(255, 170, 170))
    return ov


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--scene", default="scene_01_diomede")
    ap.add_argument("--frames", default="16,462")
    ap.add_argument("--dir", default=os.path.join(ROOT, "build", "keyframes"))
    args = ap.parse_args()

    frames = [int(x.strip()) for x in args.frames.split(",") if x.strip()]
    ft, fl, fsm = _load_fonts()
    cw, ch = 540, 960
    zh = 400
    pad = 22
    lbl_h = 44
    cols = 2

    is_diomede = (args.scene == "scene_01_diomede")
    is_coober = (args.scene == "scene_02_coober")
    has_extra = is_diomede or is_coober
    total_w = pad + cols * (cw + pad)
    header_h = 84
    main_rows_h = len(frames) * (ch + lbl_h + pad)
    extra_h = (3 * (zh + lbl_h + pad) + (ch + lbl_h + pad)) if has_extra else 0
    total_h = header_h + main_rows_h + extra_h + pad

    sheet = Image.new("RGB", (total_w, total_h), (16, 18, 26))
    draw = ImageDraw.Draw(sheet)
    draw.text(
        (24, 24),
        f"BEFORE vs AFTER VERIFICATION — {args.scene.upper()} (9:16 + 200% CROPS + 540PX PHONE)",
        font=ft,
        fill=(248, 248, 255),
    )

    loaded = {}
    cur_y = header_h

    # --- MAIN ROWS: Full 9:16 BEFORE vs AFTER ---
    for f in frames:
        ts = f / 30.0
        for c, tag in enumerate(("BEFORE", "AFTER")):
            fp = os.path.join(args.dir, f"{args.scene}_{tag.lower()}_f{f:04d}.png")
            x = pad + c * (cw + pad)
            if os.path.exists(fp):
                raw_im = Image.open(fp).convert("RGB")
                loaded[(tag, f)] = raw_im
                im = raw_im.resize((cw, ch), Image.Resampling.LANCZOS)
                sheet.paste(im, (x, cur_y))
            col_bd = (195, 95, 95) if tag == "BEFORE" else (80, 215, 145)
            draw.rectangle([x, cur_y, x + cw, cur_y + ch], outline=col_bd, width=3)
            draw.text((x + 10, cur_y + ch + 10), f"{tag} — @{ts:.1f}s (frame {f})", font=fl, fill=col_bd)
        cur_y += ch + lbl_h + pad

    # --- LOCATION EXTRA VERIFICATION PANELS (200% Detail Crops + 540px Phone Sim!) ---
    if has_extra:
        if is_diomede:
            zoom_specs = [
                (16,  (0.50, 0.15), (0.50, 0.15), "200% ZOOM DERMAGA (SERAT KAYU) @0.5s (f=16)"),
                (462, (0.42, 0.25), (0.42, 0.25), "200% ZOOM DERMAGA (ANTI-MOIRE) @15.4s (f=462)"),
                (462, (0.302, 0.545), (0.364, 0.684), "200% ZOOM PAPAN 'SENIN 09:00' @15.4s (f=462)"),
            ]
            phone_frame = 462
            phone_ts_lbl = "@15.4s"
        else:  # scene_02_coober
            zoom_specs = [
                (766, (0.52, 0.42), (0.52, 0.42), "200% ZOOM COUNTER, GELAS 1A & REL BESI @25.5s (f=766)"),
                (808, (0.36, 0.36), (0.36, 0.36), "200% ZOOM RAKA CATCH 1B, KAKI & STOOL @26.9s (f=808)"),
                (766, (0.366, 0.576), (0.462, 0.626), "200% ZOOM PAPAN 3D 'OPAL CAFE' @25.5s (f=766)"),
            ]
            phone_frame = 808
            phone_ts_lbl = "@26.9s"

        for zf, uv_b, uv_a, ztitle in zoom_specs:
            for c, (tag, uv) in enumerate([("BEFORE", uv_b), ("AFTER", uv_a)]):
                x = pad + c * (cw + pad)
                raw = loaded.get((tag, zf))
                if raw is not None:
                    z_im = _crop_zoom_200(raw, uv[0], uv[1], out_w=cw, out_h=zh)
                    sheet.paste(z_im, (x, cur_y))
                col_bd = (195, 125, 95) if tag == "BEFORE" else (85, 205, 235)
                draw.rectangle([x, cur_y, x + cw, cur_y + zh], outline=col_bd, width=3)
                draw.text((x + 10, cur_y + zh + 10), f"{tag} — {ztitle}", font=fsm, fill=col_bd)
            cur_y += zh + lbl_h + pad

        # --- PHONE-WIDTH SIMULATION (EXACT 540px WIDE!) ---
        raw_after_ph = loaded.get(("AFTER", phone_frame))
        if raw_after_ph is not None:
            phone_im = raw_after_ph.resize((540, 960), Image.Resampling.LANCZOS)
            phone_out = os.path.join(args.dir, f"{args.scene}_phone540_f{phone_frame:04d}.png")
            phone_im.save(phone_out, quality=95)
            print("Saved 540px phone simulation:", phone_out)

            x0 = pad
            sheet.paste(phone_im, (x0, cur_y))
            draw.rectangle([x0, cur_y, x0 + cw, cur_y + ch], outline=(110, 230, 170), width=3)
            draw.text((x0 + 10, cur_y + ch + 10), f"SIMULASI PONSEL 540px (1:1) — AFTER {phone_ts_lbl}", font=fl, fill=(110, 230, 170))

            x1 = pad + (cw + pad)
            safe_im = _draw_safe_zone_overlay(phone_im, fsm)
            sheet.paste(safe_im, (x1, cur_y))
            draw.rectangle([x1, cur_y, x1 + cw, cur_y + ch], outline=(245, 190, 90), width=3)
            draw.text((x1 + 10, cur_y + ch + 10), f"SAFE ZONE 12% ATAS / 20% BAWAH — {phone_ts_lbl}", font=fl, fill=(245, 190, 90))

    out_path = os.path.join(args.dir, f"{args.scene}_before_after_sheet.png")
    sheet.save(out_path, quality=95)
    print("Saved Before/After sheet:", out_path)


if __name__ == "__main__":
    main()
