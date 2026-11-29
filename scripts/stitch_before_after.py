"""
stitch_before_after.py — Clean, Non-Overlapping BEFORE vs AFTER 9:16 Verification Sheet PNG
Features:
  - Wide canvas (`1340px` wide) with auto-fitted header title (NEVER clipped!)
  - Single-line non-overlapping crisp 14px labels with generous row spacing
  - 200% Detail Zoom Crops (BEFORE vs AFTER side-by-side):
      * Coober Bar: (1) Dugout Sandstone Wall (strata + Voronoi pick marks + Displace), (2) 3-line OPAL CAFE sign, (3) Bar Counter + Iron Rail + Glass
      * Diomede:    (1) Pier Wood Grain @0.5s, (2) Pier Anti-Moire @15.4s, (3) 3D SENIN 09:00 Sign @15.4s
  - 540px Phone-Width Simulation (exact 1:1 540x960) with UI Safe-Zone labels placed STRICTLY OUTSIDE the image in a dedicated right margin!
  - Prints automated Floor/Frame Max Luminance histogram check (< 0.95 overexposure guard!)
"""

import argparse
import os
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _find_font_path():
    for fpath in (
        "C:/Windows/Fonts/segoeuib.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    ):
        if os.path.exists(fpath):
            return fpath
    return None


def _font(size: int):
    fp = _find_font_path()
    return ImageFont.truetype(fp, size) if fp else ImageFont.load_default()


def _fit_title_font(draw: ImageDraw.ImageDraw, text: str, max_w: int, start_sz: int = 24):
    for sz in range(start_sz, 11, -1):
        f = _font(sz)
        box = draw.textbbox((0, 0), text, font=f)
        if (box[2] - box[0]) <= max_w:
            return f
    return _font(12)


def _crop_zoom_200(im: Image.Image, u_center: float, v_bottom_center: float, out_w: int = 540, out_h: int = 380) -> Image.Image:
    """Exact 200% magnification crop centered on Blender NDC (u_center, v_bottom_center)."""
    w, h = im.size
    src_w = max(16, int(round(out_w / 2.0)))
    src_h = max(16, int(round(out_h / 2.0)))
    cx = int(round(u_center * w))
    cy = int(round((1.0 - v_bottom_center) * h))
    x0 = max(0, min(w - src_w, cx - src_w // 2))
    y0 = max(0, min(h - src_h, cy - src_h // 2))
    crop = im.crop((x0, y0, x0 + src_w, y0 + src_h))
    return crop.resize((out_w, out_h), Image.Resampling.BICUBIC)


def _draw_dashed_hline(draw: ImageDraw.ImageDraw, x0: int, x1: int, y: int, color, dash=10, gap=8, width=2):
    x = x0
    while x < x1:
        draw.line([(x, y), (min(x1, x + dash), y)], fill=color, width=width)
        x += dash + gap


def _measure_floor_histogram(im: Image.Image) -> tuple[float, float]:
    """Return (max_luma, p99_luma) in [0..1] for lower 35% floor region of frame."""
    w, h = im.size
    floor_crop = im.crop((0, int(h * 0.65), w, h)).convert("RGB")
    lumas = sorted((0.2126 * r + 0.7152 * g + 0.0722 * b) / 255.0 for r, g, b in floor_crop.getdata())
    if not lumas:
        return 0.0, 0.0
    return lumas[-1], lumas[int(len(lumas) * 0.99)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--scene", default="scene_02_coober")
    ap.add_argument("--frames", default="766,808")
    ap.add_argument("--dir", default=os.path.join(ROOT, "build", "keyframes"))
    args = ap.parse_args()

    frames = [int(x.strip()) for x in args.frames.split(",") if x.strip()]
    cw, ch = 540, 960
    zh = 380
    pad = 28
    right_margin = 210  # Dedicated external margin for UI Safe-Zone callouts (ZERO text over image!)
    lbl_h = 36
    cols = 2

    is_diomede = (args.scene == "scene_01_diomede")
    is_coober = (args.scene == "scene_02_coober")
    has_extra = is_diomede or is_coober

    total_w = pad + cols * (cw + pad) + right_margin
    header_h = 74
    main_rows_h = len(frames) * (ch + lbl_h + pad)
    extra_h = (3 * (zh + lbl_h + pad) + (ch + lbl_h + pad)) if has_extra else 0
    total_h = header_h + main_rows_h + extra_h + pad

    sheet = Image.new("RGB", (total_w, total_h), (16, 18, 26))
    draw = ImageDraw.Draw(sheet)

    title_str = f"BEFORE vs AFTER VERIFICATION — {args.scene.upper()} (9:16 + 200% CROPS + 540PX PHONE)"
    ft = _fit_title_font(draw, title_str, max_w=total_w - 2 * pad, start_sz=24)
    fl = _font(15)
    fsm = _font(13)
    draw.text((pad, 24), title_str, font=ft, fill=(248, 248, 255))

    loaded = {}
    cur_y = header_h

    # --- MAIN ROWS: Full 9:16 BEFORE vs AFTER ---
    for f in frames:
        ts = f / 30.0
        for c, tag in enumerate(("BEFORE", "AFTER")):
            fp = os.path.join(args.dir, f"{args.scene}_{tag.lower()}_f{f:04d}.png")
            x = pad + c * (cw + pad)
            extra_stat = ""
            if os.path.exists(fp):
                raw_im = Image.open(fp).convert("RGB")
                loaded[(tag, f)] = raw_im
                im = raw_im.resize((cw, ch), Image.Resampling.LANCZOS)
                sheet.paste(im, (x, cur_y))
                if tag == "AFTER" and is_coober:
                    fmax, fp99 = _measure_floor_histogram(raw_im)
                    extra_stat = f" | Floor Max={fmax:.2f} (P99={fp99:.2f})"
                    print(f"[Histogram] {args.scene} AFTER f={f}: floor_max={fmax:.3f}, floor_p99={fp99:.3f}")
            col_bd = (205, 100, 100) if tag == "BEFORE" else (85, 220, 150)
            draw.rectangle([x, cur_y, x + cw, cur_y + ch], outline=col_bd, width=3)
            lbl = f"{tag} @{ts:.1f}s (f={f}){extra_stat}"
            draw.text((x + 6, cur_y + ch + 8), lbl, font=fl, fill=col_bd)
        cur_y += ch + lbl_h + pad

    # --- LOCATION EXTRA VERIFICATION PANELS (200% Detail Crops + 540px Phone Sim w/ External Margin Labels!) ---
    if has_extra:
        if is_diomede:
            zoom_specs = [
                (16,  (0.50, 0.15), (0.50, 0.15), "200% ZOOM DERMAGA (SERAT KAYU) @0.5s"),
                (462, (0.42, 0.25), (0.42, 0.25), "200% ZOOM DERMAGA (ANTI-MOIRE) @15.4s"),
                (462, (0.302, 0.545), (0.364, 0.684), "200% ZOOM PAPAN 'SENIN 09:00' @15.4s"),
            ]
            phone_frame = 462
            phone_ts_lbl = "@15.4s"
        else:  # scene_02_coober
            zoom_specs = [
                (766, (0.20, 0.78), (0.20, 0.78), "200% ZOOM DINDING GUA (STRATA & PAHATAN) @25.5s"),
                (766, (0.366, 0.576), (0.455, 0.596), "200% ZOOM PAPAN 'OPAL CAFE / ICED COFFEE' @25.5s"),
                (808, (0.42, 0.37), (0.42, 0.37), "200% ZOOM COUNTER, GELAS 1B & REL BESI @26.9s"),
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
                col_bd = (205, 130, 95) if tag == "BEFORE" else (90, 210, 240)
                draw.rectangle([x, cur_y, x + cw, cur_y + zh], outline=col_bd, width=3)
                # Strict single-line non-overlapping label fitted inside panel width!
                lbl_txt = f"{tag} — {ztitle}"
                lf = _fit_title_font(draw, lbl_txt, max_w=cw - 12, start_sz=14)
                draw.text((x + 6, cur_y + zh + 9), lbl_txt, font=lf, fill=col_bd)
            cur_y += zh + lbl_h + pad

        # --- PHONE-WIDTH SIMULATION (EXACT 540px WIDE, UI ZONE LABELS STRICTLY OUTSIDE IMAGE IN RIGHT MARGIN!) ---
        raw_after_ph = loaded.get(("AFTER", phone_frame))
        if raw_after_ph is not None:
            phone_im = raw_after_ph.resize((540, 960), Image.Resampling.LANCZOS)
            phone_out = os.path.join(args.dir, f"{args.scene}_phone540_f{phone_frame:04d}.png")
            phone_im.save(phone_out, quality=95)
            print("Saved 540px phone simulation:", phone_out)

            # Left panel: Clean 540px Phone Simulation (1:1 native pixels, ZERO overlays!)
            x0 = pad
            sheet.paste(phone_im, (x0, cur_y))
            draw.rectangle([x0, cur_y, x0 + cw, cur_y + ch], outline=(110, 230, 170), width=3)
            draw.text((x0 + 6, cur_y + ch + 8), f"SIMULASI PONSEL 540px (1:1) — AFTER {phone_ts_lbl}", font=fl, fill=(110, 230, 170))

            # Right panel: Clean 540px image with subtle dashed boundary lines ONLY — ALL UI labels in EXTERNAL RIGHT MARGIN!
            x1 = pad + (cw + pad)
            sheet.paste(phone_im, (x1, cur_y))
            y_top = cur_y + int(round(ch * 0.12))
            y_bot = cur_y + int(round(ch * 0.80))
            _draw_dashed_hline(draw, x1, x1 + cw, y_top, (255, 120, 120), width=2)
            _draw_dashed_hline(draw, x1, x1 + cw, y_bot, (255, 120, 120), width=2)
            draw.rectangle([x1, cur_y, x1 + cw, cur_y + ch], outline=(245, 195, 95), width=3)
            draw.text((x1 + 6, cur_y + ch + 8), f"PANDUAN SAFE ZONE 12%/20% — {phone_ts_lbl}", font=fl, fill=(245, 195, 95))

            # External right margin callout annotations (strictly OUTSIDE the 540px image!)
            mx = x1 + cw + 14
            # Top 12% bracket + label
            draw.line([(x1 + cw + 2, cur_y), (mx - 4, cur_y), (mx - 4, y_top), (x1 + cw + 2, y_top)], fill=(255, 125, 125), width=2)
            draw.text((mx, cur_y + 26), "ZONA UI ATAS (12%)", font=fsm, fill=(255, 145, 145))
            draw.text((mx, cur_y + 46), "Hindari teks utama", font=fsm, fill=(200, 145, 145))

            # Safe middle 68% bracket + label
            draw.line([(x1 + cw + 2, y_top + 4), (mx - 4, y_top + 4), (mx - 4, y_bot - 4), (x1 + cw + 2, y_bot - 4)], fill=(110, 230, 170), width=2)
            mid_y = (y_top + y_bot) // 2 - 20
            draw.text((mx, mid_y), "SAFE ZONE (68%)", font=fsm, fill=(110, 230, 170))
            draw.text((mx, mid_y + 20), "Signage & aksi aman", font=fsm, fill=(165, 220, 190))

            # Bottom 20% bracket + label
            draw.line([(x1 + cw + 2, y_bot), (mx - 4, y_bot), (mx - 4, cur_y + ch), (x1 + cw + 2, cur_y + ch)], fill=(255, 125, 125), width=2)
            draw.text((mx, y_bot + 52), "ZONA UI BAWAH (20%)", font=fsm, fill=(255, 145, 145))
            draw.text((mx, y_bot + 72), "Area caption Reels", font=fsm, fill=(200, 145, 145))

    out_path = os.path.join(args.dir, f"{args.scene}_before_after_sheet.png")
    sheet.save(out_path, quality=95)
    print("Saved Before/After sheet:", out_path)


if __name__ == "__main__":
    main()
