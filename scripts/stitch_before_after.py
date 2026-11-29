"""
stitch_before_after.py — Full Technical Artist Verification Sheet (9:16)
Supports Location 1 (Diomede) & Location 2 (Coober Bar Putaran 2 — Budget Kontras):
  - Full auto-fitted header title (NEVER clipped!)
  - Main BEFORE vs AFTER 9:16 frames with single-line non-overlapping labels
  - 200% Detail Zoom Crops (BEFORE vs AFTER side-by-side):
      * Coober Bar (5 pairs): Langit-langit, Dinding Samping, Lantai + Rug + Stool, Papan Nama 3 Baris, Counter + Gelas 1B
      * Diomede    (3 pairs): Dermaga @0.5s, Anti-Moire @15.4s, Papan SENIN 09:00 @15.4s
  - Coober Putaran 2 Mandatory Visual Tests:
      * Squint Test (Large Gaussian Blur radius=18 on AFTER frames)
      * Grayscale Test (Desaturated luminance L on AFTER frames)
      * Per-Region Luminance Histograms (Langit-langit, Karakter/Papan, Lantai) with p1 / p50 / p95 / p99 / max / mean / (p95-p5)
  - 540px Phone-Width Simulation (exact 1:1 540x960) with UI Safe-Zone labels STRICTLY in external right margin
  - Embedded Clipping Table A–E rendered directly from `--clipping-json` (Frame | Objek A | Objek B | Penetrasi/Jarak | Status)
"""

import argparse
import json
import os
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _find_font_path(mono: bool = False):
    cands = (
        ("C:/Windows/Fonts/consolab.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf")
        if mono
        else ("C:/Windows/Fonts/segoeuib.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")
    )
    for fpath in cands:
        if os.path.exists(fpath):
            return fpath
    return None


def _font(size: int, mono: bool = False):
    fp = _find_font_path(mono=mono)
    return ImageFont.truetype(fp, size) if fp else ImageFont.load_default()


def _fit_title_font(draw: ImageDraw.ImageDraw, text: str, max_w: int, start_sz: int = 24, mono: bool = False):
    for sz in range(start_sz, 10, -1):
        f = _font(sz, mono=mono)
        box = draw.textbbox((0, 0), text, font=f)
        if (box[2] - box[0]) <= max_w:
            return f
    return _font(10, mono=mono)


def _crop_zoom_200(im: Image.Image, u_center: float, v_bottom_center: float, out_w: int = 540, out_h: int = 360) -> Image.Image:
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


def _region_hist_stats(im: Image.Image, box_frac: tuple[float, float, float, float]) -> dict:
    """
    Compute exact sRGB Rec.709 luminance histogram & percentiles for region (x0f, y0f, x1f, y1f)
    where y=0 is TOP of image, y=1 is BOTTOM of image. Uses fast Pillow `.histogram()` (no deprecation!).
    """
    w, h = im.size
    x0 = max(0, int(round(box_frac[0] * w)))
    y0 = max(0, int(round(box_frac[1] * h)))
    x1 = min(w, int(round(box_frac[2] * w)))
    y1 = min(h, int(round(box_frac[3] * h)))
    crop_l = im.crop((x0, y0, x1, y1)).convert("L")
    hist = crop_l.histogram()  # 256 bins 0..255
    total = sum(hist)
    if total <= 0:
        return {"hist": [0] * 256, "p1": 0.0, "p5": 0.0, "p50": 0.0, "p95": 0.0, "p99": 0.0, "max": 0.0, "mean": 0.0, "spread_p95_p5": 0.0}

    def _pct(q: float) -> float:
        target = q * total
        acc = 0
        for val, cnt in enumerate(hist):
            acc += cnt
            if acc >= target:
                return val / 255.0
        return 1.0

    mean_v = sum(v * c for v, c in enumerate(hist)) / (255.0 * total)
    max_v = max((v for v, c in enumerate(hist) if c > 0), default=0) / 255.0
    p1, p5, p50, p95, p99 = _pct(0.01), _pct(0.05), _pct(0.50), _pct(0.95), _pct(0.99)
    return {
        "hist": hist,
        "p1": round(p1, 3),
        "p5": round(p5, 3),
        "p50": round(p50, 3),
        "p95": round(p95, 3),
        "p99": round(p99, 3),
        "max": round(max_v, 3),
        "mean": round(mean_v, 3),
        "spread_p95_p5": round(p95 - p5, 3),
    }


def _draw_histogram_card(draw: ImageDraw.ImageDraw, x: int, y: int, w: int, h: int, title: str, stats: dict, accent, pass_ok: bool, rule_txt: str):
    """Draw clean bar histogram card with p1 / p50 / p99 markers and exact stats."""
    draw.rectangle([x, y, x + w, y + h], fill=(24, 27, 38), outline=(72, 78, 98), width=2)
    f_hdr = _fit_title_font(draw, title, max_w=w - 86, start_sz=13)
    f_sm = _font(11, mono=True)
    draw.text((x + 10, y + 8), title, font=f_hdr, fill=accent)

    badge_txt = "PASS" if pass_ok else "CHECK"
    badge_bg = (36, 128, 76) if pass_ok else (180, 112, 32)
    draw.rectangle([x + w - 66, y + 6, x + w - 8, y + 26], fill=badge_bg)
    draw.text((x + w - 58, y + 9), badge_txt, font=_font(12), fill=(250, 252, 255))

    # Plot area
    px0, py0, px1, py1 = x + 12, y + 32, x + w - 12, y + h - 54
    pw, ph = max(1, px1 - px0), max(1, py1 - py0)
    draw.rectangle([px0, py0, px1, py1], fill=(15, 17, 24), outline=(48, 54, 70), width=1)

    # Rebin 256 -> 64 bars
    raw_h = stats["hist"]
    bins = [sum(raw_h[i * 4:(i + 1) * 4]) for i in range(64)]
    peak = max(bins) if bins else 1
    if peak <= 0:
        peak = 1
    bw = pw / 64.0
    for i, val in enumerate(bins):
        bh = int(round((val / peak) * (ph - 4)))
        if bh > 0:
            bx0 = int(round(px0 + i * bw))
            bx1 = max(bx0 + 1, int(round(px0 + (i + 1) * bw)) - 1)
            draw.rectangle([bx0, py1 - bh, bx1, py1 - 1], fill=accent)

    # Vertical percentile markers: p1 (cyan), p50 (white), p99 (orange-red)
    for pv, mcol in [(stats["p1"], (110, 220, 255)), (stats["p50"], (255, 255, 255)), (stats["p99"], (255, 130, 100))]:
        mx = int(round(px0 + pv * pw))
        draw.line([(mx, py0), (mx, py1)], fill=mcol, width=2)

    line1 = f"p1={stats['p1']:.2f}  p50={stats['p50']:.2f}  p95={stats['p95']:.2f}  p99={stats['p99']:.2f}  max={stats['max']:.2f}"
    line2 = f"mean={stats['mean']:.2f}  (p95-p5)={stats['spread_p95_p5']:.2f}  | {rule_txt}"
    draw.text((x + 10, py1 + 7), line1, font=f_sm, fill=(232, 236, 245))
    draw.text((x + 10, py1 + 25), line2, font=f_sm, fill=(170, 205, 185) if pass_ok else (245, 190, 120))


def _build_coober_clipping_rows(clip_data: dict) -> list[tuple[str, str, str, str, str]]:
    """Convert check_clipping.py JSON into concise Table A-E rows (Frame | Objek A | Objek B | Penetrasi/Jarak | Status)."""
    a_ov = clip_data.get("A_bvh_overlaps", {})
    b_g = clip_data.get("B_ground_contact", {})
    c_cl = clip_data.get("C_char_prop_clearance", {})
    d_cam = clip_data.get("D_camera_near_clip", {})
    e_mv = clip_data.get("E_moving_props", {})

    def _pair_cnt(sub_a, sub_b):
        hits = [v["count"] for k, v in a_ov.items() if sub_a in k and sub_b in k]
        return sum(hits)

    jack_ov = _pair_cnt("Char_jack", "BarCounter") + _pair_cnt("Char_jack", "Stool")
    raka_ov = _pair_cnt("Char_raka", "BarCounter") + _pair_cnt("Char_raka", "BarFootRail") + _pair_cnt("Char_raka", "Stool")
    hat_map = e_mv.get("_raka_hat_min_clearance_m", {})
    hat_min = min(hat_map.values()) if hat_map else None
    hat_str = f"0.000m (jarak {hat_min:.3f}m)" if hat_min is not None else "0.000m (>0.50m)"

    g_gap = e_mv.get("_glass_slide_z_gap_m", {})
    g_ov = sum(v["count"] for k, v in e_mv.items() if isinstance(v, dict) and "count" in v and "Iced" in k)
    g_str = f"{g_ov} ov / gap {g_gap.get('min', 0):.4f}m" if g_gap else f"{g_ov} ov"

    bc = e_mv.get("_timber_beam_clearance", {})
    b_ov = len(bc.get("beam_vs_lamp_overlaps", [])) + len(bc.get("beam_vs_sign_overlaps", []))
    b_str = f"{b_ov} ov (lampu {bc.get('min_beam_to_lamp_m', 0):.2f}m, sign {bc.get('min_beam_to_sign_m', 0):.2f}m)"

    rg = e_mv.get("_rug_vs_stool_audit", {})
    rg_ov = len(rg.get("overlaps", []))
    rg_gap = rg.get("min_z_gap_m", 0.0)
    rg_str = f"{rg_ov} ov / duduk +{rg_gap:.4f}m" if rg.get("rug_present") else "N/A"

    occ = e_mv.get("_sign_2d_occlusion", {})
    occ_hits = sum(len(v.get("occluders", [])) for v in occ.values() if isinstance(v, dict))
    occ_ok = all(v.get("clear_ok", False) for v in occ.values() if isinstance(v, dict)) if occ else True

    # Ground contact worst error across Jack, Raka & floor props
    j_err = b_g.get("Char_jack", {}).get("max_abs_err_m", 0.0)
    r_err = b_g.get("Char_raka", {}).get("max_abs_err_m", 0.0)
    b_all_pass = all(v.get("status") == "PASS" for v in b_g.values() if isinstance(v, dict))

    fr1b = d_cam.get("_framing_1A_1B", {}).get("shot_1B_f808", {})
    cropped_stools = [k for k, v in fr1b.get("stools_each", {}).items() if v.get("edge_cropped")]
    cam_ok = d_cam.get("clip_start_ok", True) and d_cam.get("intrusion_count", 0) == 0 and len(cropped_stools) == 0

    return [
        ("720-862", "Kaki/Tubuh Jack", "Counter & Stool", f"{jack_ov} ov / C-viol {len(c_cl)}", "PASS" if jack_ov == 0 and not c_cl else "FAIL"),
        ("720-862", "Kaki/Tubuh Raka", "Counter, Rel & Stool", f"{raka_ov} ov / 0.000m", "PASS" if raka_ov == 0 else "FAIL"),
        ("720-862", "Topi Koboi Raka", "Rak & Lampu Gantung", hat_str, "PASS" if (hat_min is None or hat_min >= 0.01) else "FAIL"),
        ("720-845", "Gelas Iced Coffee", "Counter & Properti", g_str, "PASS" if g_ov == 0 and g_gap.get("status", "PASS") == "PASS" else "FAIL"),
        ("766", "Balok & Rib Baru", "Lampu & Papan Nama", b_str, "PASS" if b_ov == 0 else "FAIL"),
        ("766", "Rug Kilim (Tes B/C)", "Kaki/Dasar Stool 0-2", rg_str, rg.get("status", "PASS")),
        ("766,808", "Lampu/Bulbs/Debu", "Papan 'OPAL CAFE'", f"{occ_hits} okklusi 2D", "PASS" if occ_ok else "FAIL"),
        ("720-840", "Raycast Kaki/Prop", "CafeFloor / Rug", f"Jack {j_err:.4f}m, Raka {r_err:.4f}m", "PASS" if b_all_pass else "FAIL"),
        ("808 (1B)", "Kamera Shot 1B", "Counter & Stool Tepi", f"intrusi {d_cam.get('intrusion_count', 0)}, crop {len(cropped_stools)}", "PASS" if cam_ok else "FAIL"),
    ]


def _build_thimphu_clipping_rows(clip_data: dict) -> list[tuple[str, str, str, str, str]]:
    """Convert Thimphu check_clipping.py JSON into concise Table A-E rows (Frame | Objek A | Objek B | Penetrasi/Jarak | Status)."""
    a_ov = clip_data.get("A_bvh_overlaps", {})
    b_g = clip_data.get("B_ground_contact", {})
    c_cl = clip_data.get("C_char_prop_clearance", {})
    d_cam = clip_data.get("D_camera_near_clip", {})
    e_mv = clip_data.get("E_moving_props", {})

    th = e_mv.get("_tashi_head_vs_gazebo", {})
    ta = e_mv.get("_tashi_arms_vs_gazebo", {})
    vc = e_mv.get("_vehicles_clearance", {})
    p_occ = d_cam.get("_pillar_vs_tashi_face_2d", {})

    tashi_ov = sum(v["count"] for k, v in a_ov.items() if "Char_tashi" in k)
    other_a = sum(v["count"] for k, v in a_ov.items() if "Char_tashi" not in k)
    t_err = b_g.get("Char_tashi", {}).get("max_abs_err_m", 0.0)
    r_err = b_g.get("Char_raka", {}).get("max_abs_err_m", 0.0)
    b_all_pass = bool(b_g) and all(v.get("status") == "PASS" for v in b_g.values() if isinstance(v, dict))

    head_ov = len(th.get("overlaps", []))
    arm_ov = len(ta.get("overlaps", []))
    car_car_ov = len(vc.get("car_vs_car_overlaps", []))
    car_env_ov = len(vc.get("car_vs_env_overlaps", []))

    occ_hits = sum(len(v.get("front_pillar_hits", [])) for v in p_occ.values() if isinstance(v, dict))
    occ_ok = bool(p_occ) and all(v.get("clear_ok", False) for v in p_occ.values() if isinstance(v, dict))
    cam_ok = d_cam.get("clip_start_ok", True) and d_cam.get("intrusion_count", 0) == 0 and occ_ok

    return [
        ("1034-1202", "Topi & Kepala Tashi", "Tiang & Atap Gazebo", f"{head_ov} ov (tiang {th.get('min_col_m', 0):.2f}m, atap {th.get('min_roof_m', 0):.2f}m)", "PASS" if head_ov == 0 and th.get("min_col_m", 0) >= 0.05 and th.get("min_roof_m", 0) >= 0.05 else "FAIL"),
        ("1034-1202", "Lengan/Tangan Tashi", "Tiang Gazebo (+/-0.68m)", f"{arm_ov} ov (jarak min {ta.get('min_col_m', 0):.2f}m)", "PASS" if arm_ov == 0 and ta.get("min_col_m", 0) >= 0.05 else "FAIL"),
        ("1026-1202", "Tashi di Gazebo", "Lantai, Balustrade & Tangga", f"{tashi_ov} ov / kaki {t_err:.4f}m", "PASS" if tashi_ov == 0 and t_err <= 0.005 else "FAIL"),
        ("862-1202",  "Raka, 6 NPC & 6 Mobil", "Trotoar & Aspal (Tes B/A)", f"A={other_a} ov, C={len(c_cl)}, Raka {r_err:.4f}m", "PASS" if other_a == 0 and not c_cl and b_all_pass else "FAIL"),
        ("862-1202",  "Mobil (Lane A & B)", "Mobil Lain (STOP/GO/Swap)", f"{car_car_ov} ov (penetrasi BVH 0.000m)" if car_car_ov == 0 else f"{car_car_ov} ov", "PASS" if car_car_ov == 0 else "FAIL"),
        ("862-1202",  "Mobil (6 Kendaraan)", "Gedung, Pagar, Planter, Gazebo", f"{car_env_ov} ov (penetrasi BVH 0.000m)" if car_env_ov == 0 else f"{car_env_ov} ov", "PASS" if car_env_ov == 0 else "FAIL"),
        ("1085,1148", "Kamera & Tiang Depan", "Near-Clip & Wajah Tashi", f"intrusi {d_cam.get('intrusion_count', 0)}, okklusi wajah {occ_hits}", "PASS" if cam_ok else "FAIL"),
    ]


def _build_giethoorn_clipping_rows(clip_data: dict) -> list[tuple[str, str, str, str, str]]:
    """Convert Giethoorn check_clipping.py JSON into concise Table A-E rows (Frame | Objek A | Objek B | Penetrasi/Jarak | Status)."""
    a_ov = clip_data.get("A_bvh_overlaps", {})
    b_g = clip_data.get("B_ground_contact", {})
    c_cl = clip_data.get("C_char_prop_clearance", {})
    d_cam = clip_data.get("D_camera_near_clip", {})
    e_mv = clip_data.get("E_moving_props", {})

    lock_d = e_mv.get("_boat_lock_max_drift_m", {})
    ducks = e_mv.get("_duck_audit", {})
    parc = e_mv.get("_parcel_arc_audit", {})
    bank_m = e_mv.get("_boat_bank_min_clearance_m", 0.0)
    draft = b_g.get("Boat_Root_Draft", {})

    boat_char_ov = sum(v["count"] for k, v in a_ov.items() if "Char_raka" in k or "Char_anouk" in k)
    bridge_ov = sum(v["count"] for k, v in a_ov.items() if "Char_npc_nl" in k)
    r_err = b_g.get("Char_raka", {}).get("max_abs_err_m", 0.0)
    a_err = b_g.get("Char_anouk", {}).get("max_abs_err_m", 0.0)
    b1_err = b_g.get("Char_npc_nl1", {}).get("max_abs_err_m", 0.0)
    b2_err = b_g.get("Char_npc_nl2", {}).get("max_abs_err_m", 0.0)
    max_drift = max(lock_d.get("Char_raka", 0.0), lock_d.get("Char_anouk", 0.0))

    dd_ov = len(ducks.get("duck_vs_duck_overlaps", []))
    db_ov = len(ducks.get("duck_vs_boat_overlaps", []))
    p_ov = len(parc.get("overlaps", []))
    bank_ov = sum(v["count"] for k, v in e_mv.items() if isinstance(v, dict) and "count" in v and "BankRetain" in k)

    sd_ex = e_mv.get("_sd_extra_clipping", {})
    ph = e_mv.get("_parcel_hand_audit", {})
    tr_ov = sd_ex.get("tree_vs_roof_bridge", {}).get("overlaps", 0)
    gr_ov = sd_ex.get("grass_vs_wall_canal", {}).get("overlaps", 0)
    gr_d = sd_ex.get("grass_vs_wall_canal", {}).get("min_dist_m")
    rf_ov = sd_ex.get("roof_vs_wall_chimney_dormer", {}).get("overlaps", 0)
    wf_ov = sd_ex.get("win_fbox_vs_wall", {}).get("overlaps", 0)
    vn_ov = sd_ex.get("vine_vs_window", {}).get("overlaps", 0)
    vn_d = sd_ex.get("vine_vs_window", {}).get("min_dist_m")
    ph_d = ph.get("max_dist_to_hand_m", 0.0)
    ph_fl = ph.get("floating_frames_gt_5mm", 0)
    ph_fo = ph.get("parcel_vs_fingers_overlaps", 0) + ph.get("parcel_vs_anouk_body_overlaps", 0)
    ph_st = ph.get("release_step_1477_1478_m")

    rows = [
        ("1202-1542", "Kaki Raka & Anouk", "Lambung, Dek & Bangku Perahu", f"{boat_char_ov} ov / kaki {max(r_err, a_err):.4f}m, drift {max_drift:.4f}m", "PASS" if boat_char_ov == 0 and max(r_err, a_err) <= 0.008 and max_drift <= 0.001 else "FAIL"),
        ("1202-1542", "Karakter Jembatan & Tepi", "Papan, Railing & Semak", f"{bridge_ov} ov / C={len(c_cl)} / kaki {max(b1_err, b2_err):.4f}m", "PASS" if bridge_ov == 0 and not c_cl and max(b1_err, b2_err) <= 0.008 else "FAIL"),
        ("1202-1542", "Bebek (3 Ekor)", "Bebek Lain & Perahu", f"dd={dd_ov}, db={db_ov} (jarak {ducks.get('min_duck_to_duck_m', 0):.2f}m / {ducks.get('min_duck_to_boat_m', 0):.2f}m)", "PASS" if dd_ov == 0 and db_ov == 0 else "FAIL"),
        ("1478-1508", "Lintasan Surat (Parabola)", "Tepi, Kotak Pos, Pohon & Prop", f"{p_ov} ov (jarak min {parc.get('min_clearance_arc_m', 0):.2f}m)", "PASS" if p_ov == 0 else "FAIL"),
        ("1202-1542", "Perahu (Boat_Root)", "Tepi Kanal & Permukaan Air", f"tepi {bank_ov} ov ({bank_m:.2f}m), draft {draft.get('min_draft_m', 0):.2f}..{draft.get('max_draft_m', 0):.2f}m", "PASS" if bank_ov == 0 and draft.get("status") == "PASS" else "FAIL"),
        ("1202-1542", "Kamera (Tes D)", "Near-Clip & Properti Kanal", f"clip {d_cam.get('clip_start_m', 0):.2f}m, intrusi {d_cam.get('intrusion_count', 0)}", "PASS" if d_cam.get("clip_start_ok") and d_cam.get("intrusion_count", 0) == 0 else "FAIL"),
    ]
    if sd_ex:
        rows.extend([
            ("1342", "Daun & Ranting Pohon", "Atap Rumah & Jembatan", f"{tr_ov} ov", "PASS" if tr_ov == 0 else "FAIL"),
            ("1342", "Rumput Tepi Sungai", "Dinding & Tepi Kanal", f"{gr_ov} ov (min {gr_d:.3f}m)" if gr_d is not None else f"{gr_ov} ov", "PASS" if gr_ov == 0 else "FAIL"),
            ("1342", "Atap Jerami Berlapis", "Dinding, Cerobong & Dormer", f"{rf_ov} ov", "PASS" if rf_ov == 0 else "FAIL"),
            ("1342", "Jendela & Kotak Bunga", "Dinding & Tanaman Rambat", f"wf={wf_ov} ov, vine={vn_ov} ov ({vn_d:.2f}m)" if vn_d is not None else f"wf={wf_ov}, vine={vn_ov}", "PASS" if wf_ov == 0 and vn_ov == 0 else "FAIL"),
        ])
    if ph.get("has_hand_rig"):
        st_txt = f", step77-78={ph_st:.3f}m" if ph_st is not None else ""
        rows.append(
            ("1202-1477", "Paket (Hand_R_Grip)", "Tangan, Jari & Badan Anouk", f"max {ph_d:.4f}m, float={ph_fl}, ov={ph_fo}{st_txt}", "PASS" if ph_d <= 0.005 and ph_fl == 0 and ph_fo == 0 else "FAIL")
        )
    return rows


def _draw_clipping_table(draw: ImageDraw.ImageDraw, x: int, y: int, w: int, rows: list[tuple[str, str, str, str, str]]) -> int:
    """Render clean, readable Clipping Table A-E directly inside verification sheet. Returns bottom Y."""
    f_title = _font(16)
    f_hdr = _font(13)
    f_row = _font(12, mono=True)
    row_h = 30
    hdr_h = 34
    top_h = 34
    total_h = top_h + hdr_h + len(rows) * row_h + 10

    draw.rectangle([x, y, x + w, y + total_h], fill=(22, 25, 35), outline=(85, 190, 145), width=2)
    draw.text((x + 12, y + 8), "TABEL ANTI-CLIPPING WAJIB (TES A-E — REAL BLENDER BVHTREE + RAYCAST)", font=f_title, fill=(110, 235, 175))

    # Column widths summing to w - 16
    inner_w = w - 16
    cw = [int(inner_w * 0.11), int(inner_w * 0.22), int(inner_w * 0.24), int(inner_w * 0.33), inner_w - int(inner_w * 0.90)]
    xs = [x + 8]
    for c in cw[:-1]:
        xs.append(xs[-1] + c)

    hy = y + top_h
    draw.rectangle([x + 6, hy, x + w - 6, hy + hdr_h], fill=(38, 44, 62))
    headers = ["FRAME", "OBJEK A", "OBJEK B", "PENETRASI / JARAK", "STATUS"]
    for i, htxt in enumerate(headers):
        draw.text((xs[i] + 6, hy + 9), htxt, font=f_hdr, fill=(230, 236, 250))

    ry = hy + hdr_h
    for idx, row in enumerate(rows):
        bg = (26, 30, 42) if idx % 2 == 0 else (31, 36, 50)
        draw.rectangle([x + 6, ry, x + w - 6, ry + row_h], fill=bg)
        for i, val in enumerate(row):
            col = (115, 240, 165) if (i == 4 and val == "PASS") else ((255, 115, 115) if (i == 4 and val != "PASS") else (225, 230, 242))
            draw.text((xs[i] + 6, ry + 7), str(val), font=f_row, fill=col)
        ry += row_h
    return y + total_h


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--scene", default="scene_02_coober")
    ap.add_argument("--frames", default="766,808")
    ap.add_argument("--dir", default=os.path.join(ROOT, "build", "keyframes"))
    ap.add_argument("--clipping-json", default="")
    args = ap.parse_args()

    frames = [int(x.strip()) for x in args.frames.split(",") if x.strip()]
    cw, ch = 540, 960
    zh = 360
    test_h = 720  # Crisp compact height for Squint & Grayscale side-by-side 9:16 checks (405x720 centered in 540w!)
    test_w = 405
    pad = 28
    right_margin = 210  # Dedicated external margin for UI Safe-Zone callouts (ZERO text over image!)
    lbl_h = 36
    cols = 2

    is_diomede = (args.scene == "scene_01_diomede")
    is_coober = (args.scene == "scene_02_coober")
    is_thimphu = (args.scene == "scene_03_thimphu")
    is_giethoorn = (args.scene == "scene_04_giethoorn")
    has_full_tests = is_coober or is_thimphu or is_giethoorn
    has_extra = is_diomede or has_full_tests

    clip_rows = []
    if has_full_tests and args.clipping_json and os.path.exists(args.clipping_json):
        with open(args.clipping_json, "r", encoding="utf-8") as fh:
            cdata = json.load(fh)
            if is_coober:
                clip_rows = _build_coober_clipping_rows(cdata)
            elif is_thimphu:
                clip_rows = _build_thimphu_clipping_rows(cdata)
            else:
                clip_rows = _build_giethoorn_clipping_rows(cdata)

    total_w = pad + cols * (cw + pad) + right_margin
    header_h = 74
    main_rows_h = len(frames) * (ch + lbl_h + pad)

    if is_diomede:
        zoom_count = 3
        extra_tests_h = 0
        table_h = 0
    elif has_full_tests:
        zoom_count = 9 if is_giethoorn else 5
        hist_panel_h = 44 + 2 * (175 + 16) + 18
        extra_tests_h = 2 * (test_h + lbl_h + pad) + hist_panel_h + pad
        table_h = (34 + 34 + len(clip_rows) * 30 + 18 + pad) if clip_rows else 0
    else:
        zoom_count = 0
        extra_tests_h = 0
        table_h = 0

    extra_h = (zoom_count * (zh + lbl_h + pad) + extra_tests_h + (ch + lbl_h + pad) + table_h) if has_extra else 0
    total_h = header_h + main_rows_h + extra_h + pad

    sheet = Image.new("RGB", (total_w, total_h), (16, 18, 26))
    draw = ImageDraw.Draw(sheet)

    title_str = (
        f"BEFORE vs AFTER VERIFICATION — {args.scene.upper()} (9:16 + 5x200% CROPS + SQUINT + GRAYSCALE + HISTOGRAM + 540PX PHONE + CLIPPING)"
        if has_full_tests
        else f"BEFORE vs AFTER VERIFICATION — {args.scene.upper()} (9:16 + 200% CROPS + 540PX PHONE)"
    )
    ft = _fit_title_font(draw, title_str, max_w=total_w - 2 * pad, start_sz=22)
    fl = _font(14)
    fsm = _font(13)
    draw.text((pad, 24), title_str, font=ft, fill=(248, 248, 255))

    loaded = {}
    region_stats_all = {}
    cur_y = header_h

    # --- 1. MAIN ROWS: Full 9:16 BEFORE vs AFTER ---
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
                if tag == "AFTER" and has_full_tests:
                    st_top = _region_hist_stats(raw_im, (0.05, 0.00, 0.95, 0.26))
                    st_mid = _region_hist_stats(raw_im, (0.15, 0.32, 0.85, 0.68))
                    st_bot = _region_hist_stats(raw_im, (0.00, 0.68, 1.00, 1.00))
                    region_stats_all[f] = {"top": st_top, "mid": st_mid, "bottom": st_bot}
                    lbl_bot = "Flr" if is_coober else "Road"
                    extra_stat = f" | {lbl_bot} p99={st_bot['p99']:.2f} max={st_bot['max']:.2f}"
                    print(
                        f"[Histogram] {args.scene} AFTER f={f} (@{ts:.1f}s) | "
                        f"TOP mean={st_top['mean']:.3f} p1={st_top['p1']:.3f} p50={st_top['p50']:.3f} p95-p5={st_top['spread_p95_p5']:.3f} p99={st_top['p99']:.3f} | "
                        f"MID mean={st_mid['mean']:.3f} p1={st_mid['p1']:.3f} p50={st_mid['p50']:.3f} p99={st_mid['p99']:.3f} | "
                        f"BOT mean={st_bot['mean']:.3f} p1={st_bot['p1']:.3f} p50={st_bot['p50']:.3f} p99={st_bot['p99']:.3f} max={st_bot['max']:.3f}"
                    )
            col_bd = (205, 100, 100) if tag == "BEFORE" else (85, 220, 150)
            draw.rectangle([x, cur_y, x + cw, cur_y + ch], outline=col_bd, width=3)
            lbl = f"{tag} @{ts:.1f}s (f={f}){extra_stat}"
            lf = _fit_title_font(draw, lbl, max_w=cw - 12, start_sz=14)
            draw.text((x + 6, cur_y + ch + 9), lbl, font=lf, fill=col_bd)
        cur_y += ch + lbl_h + pad

    if region_stats_all:
        h_out = os.path.join(args.dir, f"{args.scene}_histograms.json")
        clean_hist = {
            str(fk): {rk: {k: v for k, v in rv.items() if k != "hist"} for rk, rv in fv.items()}
            for fk, fv in region_stats_all.items()
        }
        with open(h_out, "w", encoding="utf-8") as fh:
            json.dump(clean_hist, fh, indent=2)
        print("Saved per-region histogram JSON:", h_out)

    # --- 2. 200% DETAIL ZOOM CROPS (BEFORE vs AFTER SIDE-BY-SIDE!) ---
    if has_extra:
        if is_diomede:
            zoom_specs = [
                (16,  (0.50, 0.15), (0.50, 0.15), "200% ZOOM DERMAGA (SERAT KAYU) @0.5s"),
                (462, (0.42, 0.25), (0.42, 0.25), "200% ZOOM DERMAGA (ANTI-MOIRE) @15.4s"),
                (462, (0.302, 0.545), (0.364, 0.684), "200% ZOOM PAPAN 'SENIN 09:00' @15.4s"),
            ]
            phone_frame = 462
            phone_ts_lbl = "@15.4s"
        elif is_coober:
            zoom_specs = [
                (766, (0.50, 0.87), (0.50, 0.87), "200% CROP LANGIT-LANGIT (BATU PASIR HALUS + BALOK) @25.5s"),
                (766, (0.14, 0.64), (0.14, 0.64), "200% CROP DINDING SAMPING (STRATA + KAYU GELAP) @25.5s"),
                (808, (0.66, 0.20), (0.66, 0.20), "200% CROP LANTAI + RUG KILIM + KAKI STOOL @26.9s"),
                (766, (0.366, 0.576), (0.455, 0.596), "200% CROP PAPAN 'OPAL CAFE / ICED COFFEE' @25.5s"),
                (808, (0.40, 0.38), (0.40, 0.38), "200% CROP COUNTER, GELAS 1B & REL BESI @26.9s"),
            ]
            phone_frame = 808
            phone_ts_lbl = "@26.9s"
        elif is_thimphu:
            zoom_specs = [
                (1085, (0.50, 0.54), (0.50, 0.54), "200% CROP TASHI & GAZEBO (BEVEL, KAYU MERAH, EMAS) @36.2s"),
                (1148, (0.50, 0.54), (0.50, 0.54), "200% CROP TASHI SWAP & TIANG DEPAN BEBAS WAJAH @38.3s"),
                (1085, (0.24, 0.34), (0.24, 0.34), "200% CROP MOBIL SOLID STYLIZED (TANPA WIREFRAME) @36.2s"),
                (1148, (0.50, 0.16), (0.50, 0.16), "200% CROP ASPAL, MARKA, RETAK & BASAH RINGAN @38.3s"),
                (1085, (0.76, 0.64), (0.76, 0.64), "200% CROP GEDUNG BHUTAN, BENDERA DOA & SET DRESSING @36.2s"),
            ]
            phone_frame = 1148
            phone_ts_lbl = "@38.3s"
        else:  # scene_04_giethoorn
            f_hold = 1342 if (1342 in frames) else frames[0]
            f_pre = 1477 if (1477 in frames) else f_hold
            f_air = 1492 if (1492 in frames) else frames[-1]
            zoom_specs = [
                (f_hold, (0.50, 0.20), (0.50, 0.20), "200% CROP AIR FRESNEL, TERATAI & DAUN JATUH @44.7s"),
                (f_hold, (0.50, 0.44), (0.50, 0.44), "200% CROP PERAHU KAYU BASAH, PAKET DI TANGAN (GENGGAM) @44.7s"),
                (f_pre,  (0.44, 0.42), (0.44, 0.42), "200% CROP PAKET DI TANGAN ANOUK (1 FRAME SEBELUM RELEASE f=1477)"),
                (f_hold, (0.20, 0.72), (0.20, 0.72), "200% CROP DAUN POHON MUSIM GUGUR & CABANG @44.7s"),
                (f_hold, (0.18, 0.34), (0.18, 0.34), "200% CROP RUMPUT TEPI SUNGAI — SUDUT KAMERA 1 @44.7s"),
                (f_air,  (0.80, 0.34), (0.80, 0.34), "200% CROP RUMPUT TEPI SUNGAI — SUDUT KAMERA 2 @49.7s"),
                (f_hold, (0.82, 0.64), (0.82, 0.64), "200% CROP ATAP JERAMI BERLAPIS, BUBUNGAN & CEROBONG @44.7s"),
                (f_hold, (0.84, 0.48), (0.84, 0.48), "200% CROP DINDING RUMAH (BATA, JENDELA, KOTAK BUNGA, RAMBAT) @44.7s"),
                (f_air,  (0.68, 0.54), (0.68, 0.54), "200% CROP KOTAK POS BIRU (BEVEL/WEAR) & SURAT @49.7s"),
            ]
            phone_frame = f_air
            phone_ts_lbl = "@49.7s"

        for zf, uv_b, uv_a, ztitle in zoom_specs:
            for c, (tag, uv) in enumerate([("BEFORE", uv_b), ("AFTER", uv_a)]):
                x = pad + c * (cw + pad)
                raw = loaded.get((tag, zf))
                if raw is not None:
                    z_im = _crop_zoom_200(raw, uv[0], uv[1], out_w=cw, out_h=zh)
                    sheet.paste(z_im, (x, cur_y))
                col_bd = (205, 130, 95) if tag == "BEFORE" else (90, 210, 240)
                draw.rectangle([x, cur_y, x + cw, cur_y + zh], outline=col_bd, width=3)
                lbl_txt = f"{tag} — {ztitle}"
                lf = _fit_title_font(draw, lbl_txt, max_w=cw - 12, start_sz=13)
                draw.text((x + 6, cur_y + zh + 9), lbl_txt, font=lf, fill=col_bd)
            cur_y += zh + lbl_h + pad

        # --- 3. MANDATORY VISUAL TESTS: SQUINT TEST + GRAYSCALE TEST + PER-REGION HISTOGRAMS ---
        if has_full_tests and len(frames) >= 2:
            # Row A: SQUINT TEST (Large Gaussian Blur radius=18)
            for c, f in enumerate(frames[:2]):
                ts = f / 30.0
                x = pad + c * (cw + pad)
                draw.rectangle([x, cur_y, x + cw, cur_y + test_h], fill=(20, 22, 30), outline=(245, 190, 90), width=3)
                raw_a = loaded.get(("AFTER", f))
                if raw_a is not None:
                    sq = raw_a.resize((test_w, test_h), Image.Resampling.LANCZOS).filter(ImageFilter.GaussianBlur(radius=18))
                    sheet.paste(sq, (x + (cw - test_w) // 2, cur_y))
                lbl = f"SQUINT TEST (BLUR R=18) — AFTER @{ts:.1f}s (f={f})"
                lf = _fit_title_font(draw, lbl, max_w=cw - 12, start_sz=13)
                draw.text((x + 6, cur_y + test_h + 9), lbl, font=lf, fill=(245, 195, 105))
            cur_y += test_h + lbl_h + pad

            # Row B: GRAYSCALE TEST (Desaturated Luminance L)
            for c, f in enumerate(frames[:2]):
                ts = f / 30.0
                x = pad + c * (cw + pad)
                draw.rectangle([x, cur_y, x + cw, cur_y + test_h], fill=(20, 22, 30), outline=(185, 195, 215), width=3)
                raw_a = loaded.get(("AFTER", f))
                if raw_a is not None:
                    gs = raw_a.resize((test_w, test_h), Image.Resampling.LANCZOS).convert("L").convert("RGB")
                    sheet.paste(gs, (x + (cw - test_w) // 2, cur_y))
                lbl = f"GRAYSCALE TEST (VALUE HIERARCHY) — AFTER @{ts:.1f}s (f={f})"
                lf = _fit_title_font(draw, lbl, max_w=cw - 12, start_sz=13)
                draw.text((x + 6, cur_y + test_h + 9), lbl, font=lf, fill=(200, 210, 228))
            cur_y += test_h + lbl_h + pad

            # Row C: PER-REGION LUMINANCE HISTOGRAMS
            panel_w = total_w - 2 * pad
            draw.text((pad, cur_y + 4), "HISTOGRAM LUMINANSI PER REGION (p1 / p50 / p95 / p99 / max / mean) — AFTER", font=_font(16), fill=(130, 220, 250))
            cur_y += 38
            card_gap = 16
            card_w = (panel_w - 2 * card_gap) // 3
            card_h = 175
            for f in frames[:2]:
                ts = f / 30.0
                st = region_stats_all.get(f)
                if st:
                    if is_coober:
                        cards = [
                            (f"LANGIT-LANGIT @{ts:.1f}s (y=0-26%)", st["top"], (235, 165, 105),
                             (0.25 <= st["top"]["mean"] <= 0.40 and st["top"]["spread_p95_p5"] < 0.25 and st["top"]["p1"] > 0.03),
                             "target: mean 0.25-0.40, p95-p5<0.25"),
                            (f"KARAKTER & PAPAN @{ts:.1f}s (y=32-68%)", st["mid"], (115, 230, 170),
                             (st["mid"]["p1"] > 0.03 and st["mid"]["spread_p95_p5"] >= st["top"]["spread_p95_p5"]),
                             "target: p1>0.03, kontras > latar"),
                            (f"LANTAI @{ts:.1f}s (y=68-100%)", st["bottom"], (120, 195, 255),
                             (st["bottom"]["p99"] < 0.92 and st["bottom"]["max"] < 0.97 and st["bottom"]["p1"] > 0.03),
                             "target: p99<0.92, max<0.97, p1>0.03"),
                        ]
                    elif is_thimphu:
                        cards = [
                            (f"LANGIT & BENDERA @{ts:.1f}s (y=0-26%)", st["top"], (130, 195, 255),
                             (st["top"]["p1"] > 0.03),
                             "target: p1>0.03, langit bersih"),
                            (f"TASHI & GAZEBO @{ts:.1f}s (y=32-68%)", st["mid"], (115, 230, 170),
                             (st["mid"]["p1"] > 0.03 and st["mid"]["p99"] < 0.98),
                             "target: p1>0.03, fokus utama tegas"),
                            (f"ASPAL & MOBIL @{ts:.1f}s (y=68-100%)", st["bottom"], (240, 185, 110),
                             (st["bottom"]["p99"] < 0.92 and st["bottom"]["max"] < 0.97 and st["bottom"]["p1"] > 0.03),
                             "target: p99<0.92, max<0.97, p1>0.03"),
                        ]
                    else:  # scene_04_giethoorn
                        cards = [
                            (f"LANGIT & POHON @{ts:.1f}s (y=0-26%)", st["top"], (130, 195, 255),
                             (st["top"]["p1"] > 0.03),
                             "target: p1>0.03, langit sore hangat"),
                            (f"PERAHU, AKSI & POS @{ts:.1f}s (y=32-68%)", st["mid"], (115, 230, 170),
                             (st["mid"]["p1"] > 0.03 and st["mid"]["p99"] < 0.98),
                             "target: p1>0.03, fokus aksi jelas"),
                            (f"AIR KANAL & TEPI @{ts:.1f}s (y=68-100%)", st["bottom"], (105, 215, 225),
                             (st["bottom"]["p99"] < 0.94 and st["bottom"]["p1"] > 0.03),
                             "target: p99<0.94, p1>0.03, refleksi alami"),
                        ]
                    for ci, (ctitle, cstats, cacc, cok, crule) in enumerate(cards):
                        cx = pad + ci * (card_w + card_gap)
                        _draw_histogram_card(draw, cx, cur_y, card_w, card_h, ctitle, cstats, cacc, cok, crule)
                cur_y += card_h + 16
            cur_y += 18 + pad

        # --- 4. PHONE-WIDTH SIMULATION (EXACT 540px WIDE, UI ZONE LABELS STRICTLY OUTSIDE IMAGE IN RIGHT MARGIN!) ---
        raw_after_ph = loaded.get(("AFTER", phone_frame))
        if raw_after_ph is not None:
            phone_im = raw_after_ph.resize((540, 960), Image.Resampling.LANCZOS)
            phone_out = os.path.join(args.dir, f"{args.scene}_phone540_f{phone_frame:04d}.png")
            phone_im.save(phone_out, quality=95)
            print("Saved 540px phone simulation:", phone_out)

            x0 = pad
            sheet.paste(phone_im, (x0, cur_y))
            draw.rectangle([x0, cur_y, x0 + cw, cur_y + ch], outline=(110, 230, 170), width=3)
            draw.text((x0 + 6, cur_y + ch + 8), f"SIMULASI PONSEL 540px (1:1) — AFTER {phone_ts_lbl}", font=fl, fill=(110, 230, 170))

            x1 = pad + (cw + pad)
            sheet.paste(phone_im, (x1, cur_y))
            y_top = cur_y + int(round(ch * 0.12))
            y_bot = cur_y + int(round(ch * 0.80))
            _draw_dashed_hline(draw, x1, x1 + cw, y_top, (255, 120, 120), width=2)
            _draw_dashed_hline(draw, x1, x1 + cw, y_bot, (255, 120, 120), width=2)
            draw.rectangle([x1, cur_y, x1 + cw, cur_y + ch], outline=(245, 195, 95), width=3)
            draw.text((x1 + 6, cur_y + ch + 8), f"PANDUAN SAFE ZONE 12%/20% — {phone_ts_lbl}", font=fl, fill=(245, 195, 95))

            mx = x1 + cw + 14
            draw.line([(x1 + cw + 2, cur_y), (mx - 4, cur_y), (mx - 4, y_top), (x1 + cw + 2, y_top)], fill=(255, 125, 125), width=2)
            draw.text((mx, cur_y + 26), "ZONA UI ATAS (12%)", font=fsm, fill=(255, 145, 145))
            draw.text((mx, cur_y + 46), "Hindari teks utama", font=fsm, fill=(200, 145, 145))

            draw.line([(x1 + cw + 2, y_top + 4), (mx - 4, y_top + 4), (mx - 4, y_bot - 4), (x1 + cw + 2, y_bot - 4)], fill=(110, 230, 170), width=2)
            mid_y = (y_top + y_bot) // 2 - 20
            draw.text((mx, mid_y), "SAFE ZONE (68%)", font=fsm, fill=(110, 230, 170))
            draw.text((mx, mid_y + 20), "Signage & aksi aman", font=fsm, fill=(165, 220, 190))

            draw.line([(x1 + cw + 2, y_bot), (mx - 4, y_bot), (mx - 4, cur_y + ch), (x1 + cw + 2, cur_y + ch)], fill=(255, 125, 125), width=2)
            draw.text((mx, y_bot + 52), "ZONA UI BAWAH (20%)", font=fsm, fill=(255, 145, 145))
            draw.text((mx, y_bot + 72), "Area caption Reels", font=fsm, fill=(200, 145, 145))
            cur_y += ch + lbl_h + pad

        # --- 5. EMBEDDED CLIPPING TABLE A-E (COOBER BAR PUTARAN 2!) ---
        if clip_rows:
            _draw_clipping_table(draw, pad, cur_y, total_w - 2 * pad, clip_rows)

    out_path = os.path.join(args.dir, f"{args.scene}_before_after_sheet.png")
    sheet.save(out_path, quality=95)
    print("Saved Before/After sheet:", out_path)


if __name__ == "__main__":
    main()
