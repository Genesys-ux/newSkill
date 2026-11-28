import os
import sys
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CHAR_DIR = os.path.join(ROOT, "characters")
PREV_DIR = os.path.join(CHAR_DIR, "previews")
os.makedirs(PREV_DIR, exist_ok=True)
sys.path.insert(0, CHAR_DIR)

from raka_character import RakaCharacter
from nuka_character import NukaCharacter
from jack_character import JackCharacter
from tashi_character import TashiCharacter
from anouk_character import AnoukCharacter
from haruka_character import HarukaCharacter


def load_font(size: int, bold: bool = False):
    candidates = [
        "C:/Windows/Fonts/segoeuib.ttf" if bold else "C:/Windows/Fonts/segoeui.ttf",
        "C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf",
    ]
    for p in candidates:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


CAST_SPECS = [
    ("raka", "Raka", "Host Penjelajah (23)", "#F4B41A", RakaCharacter, {"animation": "free", "torso_lean_deg": 4.0, "right_hand_target": (95, 206, 36), "left_hand_target": (-56, 266, 30)}),
    ("nuka", "Nuka", "Pemandu Inupiat (26)", "#1F3A5F", NukaCharacter, {"animation": "free", "right_hand_target": (92, 174, 30), "left_hand_target": (-48, 286, 24), "head_tilt_deg": -3.0}),
    ("jack", "Jack", "Barista & Opal (42)", "#A84A28", JackCharacter, {"animation": "free", "pose": "akimbo", "head_tilt_deg": 3.0}),
    ("tashi", "Tashi", "Polisi Bhutan (34)", "#5DA9E9", TashiCharacter, {"animation": "free", "right_hand_target": (92, 184, 38), "left_hand_target": (-86, 236, 34), "torso_lean_deg": -1.5}),
    ("anouk", "Anouk", "Tukang Pos Kanal (29)", "#FF6B00", AnoukCharacter, {"animation": "free", "right_hand_target": (90, 176, 32), "left_hand_target": (-50, 278, 26), "cape_sway": 14.0}),
    ("haruka", "Haruka", "Penjual Senbei (65)", "#4F6D52", HarukaCharacter, {"animation": "free", "torso_lean_deg": 4.5, "head_tilt_deg": 4.0, "left_hand_target": (-34, 272, 34), "right_hand_target": (36, 272, 34)}),
]


def main():
    font_title = load_font(34, bold=True)
    font_sub = load_font(18, bold=False)
    font_name = load_font(22, bold=True)
    font_role = load_font(15, bold=False)
    font_tag = load_font(14, bold=True)

    # 1. Lineup Sheet (6 characters side by side in Free-Rig signature poses)
    cell_w, cell_h = 340, 720
    pad_top, pad_bot, pad_x = 110, 85, 30
    lineup_w = pad_x * 2 + cell_w * 6
    lineup_h = pad_top + cell_h + pad_bot
    lineup = Image.new("RGBA", (lineup_w, lineup_h), (244, 240, 233, 255))
    draw_l = ImageDraw.Draw(lineup)

    # Header bar
    draw_l.rectangle([0, 0, lineup_w, 92], fill=(24, 21, 34, 255))
    draw_l.text((34, 18), "75 DETIK KELILING FAKTA GILA DUNIA — CAST LINEUP (6 KARAKTER)", font=font_title, fill=(248, 245, 252, 255))
    draw_l.text((34, 60), "Engine: Shared Engine (character_engine_25d.py) + Open Free-Rig IK  |  Kalibrasi Paten: Outline 1.35x/1.00x, Rim 45%, Shadow 150%", font=font_sub, fill=(176, 224, 242, 255))

    # 2. Turnaround Sheet (6 rows x 3 angles: 0 deg Front, 35 deg 3/4, 180 deg Back)
    t_col_w, t_row_h = 360, 560
    t_w = 260 + t_col_w * 3 + 40
    t_h = 96 + t_row_h * 6 + 30
    turn = Image.new("RGBA", (t_w, t_h), (242, 238, 231, 255))
    draw_t = ImageDraw.Draw(turn)
    draw_t.rectangle([0, 0, t_w, 84], fill=(24, 21, 34, 255))
    draw_t.text((28, 16), "360° TURNAROUND SHEET — 0° DEPAN  |  35° 3/4  |  180° BELAKANG", font=load_font(28, bold=True), fill=(248, 245, 252, 255))
    draw_t.text((28, 52), "Validasi konsistensi rambut, topi, pakaian, ransel/syal & proporsi 360° untuk seluruh 6 karakter", font=font_role, fill=(176, 224, 242, 255))

    for idx, (key, name, role, hex_col, cls, free_kwargs) in enumerate(CAST_SPECS):
        char = cls(scale=2.5, fps=30)

        # Save individual front HD PNG (scale=3 -> 720x1560)
        hd_path = os.path.join(PREV_DIR, f"{key}_front_hd.png")
        char.save_frame(hd_path, frame=0, angle=0, scale=3.0, **free_kwargs)

        # Lineup card
        x0 = pad_x + idx * cell_w
        y0 = pad_top
        draw_l.rounded_rectangle([x0 + 8, y0 + 6, x0 + cell_w - 8, y0 + cell_h - 6], radius=16, fill=(252, 250, 246, 255), outline=(215, 208, 198, 255), width=2)

        sprite = char.render_pil(frame=0, angle=14, scale=2.0, **free_kwargs)
        # Scale sprite cleanly to fit inside card
        max_h = 620
        ratio = max_h / sprite.height
        sp_res = sprite.resize((int(sprite.width * ratio), max_h), Image.Resampling.LANCZOS)
        px = x0 + (cell_w - sp_res.width) // 2
        py = y0 + 26
        lineup.alpha_composite(sp_res, (px, py))

        # Swatch + Name footer
        fy = y0 + cell_h - 56
        draw_l.rounded_rectangle([x0 + 20, fy + 8, x0 + 44, fy + 32], radius=6, fill=hex_col, outline=(32, 24, 34, 255), width=2)
        draw_l.text((x0 + 54, fy + 2), name, font=font_name, fill=(26, 22, 34, 255))
        draw_l.text((x0 + 54, fy + 28), role, font=font_role, fill=(96, 88, 108, 255))
        draw_l.text((x0 + 22, y0 + 18), f"#{idx + 1}  {hex_col}", font=font_tag, fill=(110, 102, 122, 255))

        # Turnaround row
        ry = 96 + idx * t_row_h
        bg_row = (250, 248, 244, 255) if idx % 2 == 0 else (243, 240, 234, 255)
        draw_t.rectangle([16, ry + 6, t_w - 16, ry + t_row_h - 6], fill=bg_row, outline=(214, 208, 198, 255), width=2)
        draw_t.rounded_rectangle([32, ry + 30, 62, ry + 60], radius=6, fill=hex_col, outline=(30, 24, 32, 255), width=2)
        draw_t.text((74, ry + 26), name, font=font_name, fill=(26, 22, 34, 255))
        draw_t.text((74, ry + 54), role, font=font_role, fill=(90, 82, 104, 255))
        draw_t.text((34, ry + 92), f"Class: {cls.__name__}\nOutfit: {char.config['outfit']}\nHat: {char.config['hat']}\nHair: {char.config['backHair']}\nCape: {char.config['cape']}\nAnim: free (Open-Rig)", font=font_role, fill=(75, 70, 88, 255))

        for c_idx, (ang, lbl) in enumerate([(0, "0° Depan"), (35, "35° 3/4"), (180, "180° Belakang")]):
            cx = 260 + c_idx * t_col_w
            sp = char.render_pil(frame=0, angle=ang, scale=1.8, animation="idle")
            sh = 490
            r = sh / sp.height
            sp_r = sp.resize((int(sp.width * r), sh), Image.Resampling.LANCZOS)
            turn.alpha_composite(sp_r, (cx + (t_col_w - sp_r.width) // 2, ry + 42))
            draw_t.text((cx + 14, ry + 16), lbl, font=font_tag, fill=(108, 98, 120, 255))

    lineup_path = os.path.join(PREV_DIR, "cast_lineup.png")
    turn_path = os.path.join(PREV_DIR, "cast_turnaround.png")
    lineup.convert("RGB").save(lineup_path, quality=95)
    turn.convert("RGB").save(turn_path, quality=95)
    print("Saved:", lineup_path)
    print("Saved:", turn_path)


if __name__ == "__main__":
    main()
