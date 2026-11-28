"""
scene_05_nara.py — Location 5: Taman Nara, Jepang + Comedy Outro Freeze-Frame
Frames 1542..2115 (51.40s .. 70.50s @ 30fps)
Real References: Warm amber autumn backlight through Japanese red-orange maple canopies +
volumetric god rays + falling maple leaves, vermilion Shinto Torii gate, 5-story Kofuku-ji
wooden pagoda silhouette, mossy stone lanterns (ishidoro), yellow Japanese deer warning sign,
Haruka's wooden shika-senbei cart with canvas umbrella & red-white banded cracker stacks,
3 articulated stylized 3D Sika Deer bowing synchronously -> Raka shocked & bowing back ->
Outro cheeky deer tugging Raka's yellow jacket hem + celebratory title freeze-frame!
"""

import math
import random
import bpy

from timeline import SCENES, CUES
from style_engine import (
    reset_scene, configure_render, ensure_collection, make_toon_material,
    add_ink_outline, setup_painterly_world, add_god_ray_shafts,
    create_mesh_box, create_mesh_cylinder, create_displaced_terrain,
    scatter_micro_clutter,
    animate_popup, animate_procedural_wave,
    build_animated_camera,
)
from char_bridge import (
    load_vo_lipsync, render_character_frames_for_scene, create_character_billboard_in_blender,
)
from raka_character import RakaCharacter
from haruka_character import HarukaCharacter


SCENE_NAME = "scene_05_nara"
START_F = SCENES[SCENE_NAME]["start"]   # 1542
END_F = SCENES[SCENE_NAME]["end"]       # 2115

# 7+ Continuous 3D Camera Movements: Pan Through Red Torii -> Stone Lantern Avenue -> Haruka's Cart -> 3 Bowing Sika Deer Emphasis -> Outro Fast Push-In on Raka + Cheeky Jacket-Tug Deer!
CAMERA_KEYFRAMES = [
    # 1542..1615: Dramatic gliding pan sweeping right through towering Vermilion Torii gate into golden autumn park!
    (1542, (-1.8, -12.5, 2.6),  (0.0,  -2.0, 2.4),  24.0, "snap"),
    (1618, (0.4,   -6.8, 2.2),  (0.0,   4.5, 1.85), 25.0, "expo"),
    # 1618..1735: Travel along lantern-lined gravel path toward Haruka's wooden shika-senbei cart
    (1735, (-2.6,  -2.4, 1.95), (0.2,   2.8, 1.45), 27.0, "expo"),
    # 1735..1830: Arc smoothly around Raka raising shika-senbei crackers with 3 Sika Deer lined up in front!
    (1825, (2.4,   -1.8, 1.85), (0.0,   2.2, 1.25), 28.0, "overshoot"),
    # 1825..1905: Emphasis low-angle framing capturing all 3 Sika Deer BOWING in unison & Raka bowing frantically!
    (1898, (1.8,   -1.2, 1.55), (-0.1,  2.1, 1.15), 30.0, "expo"),
    # 1905..1975: Fast energetic push-in to Raka's big proud smile ("Dunia kita ternyata jauh lebih ajaib...")
    (1965, (-0.55, -0.35, 1.72), (-0.45, 2.35, 1.48), 35.0, "overshoot"),
    # 1965..2055: Slight playful pull-out revealing the cheeky deer sneaking in from the right & tugging Raka's yellow jacket!
    (2050, (-0.15, -1.15, 1.65), (0.12,  2.35, 1.35), 32.0, "overshoot"),
    # 2055..2115: Freeze-frame hold with celebratory title plaque!
    (2115, (-0.15, -1.15, 1.65), (0.12,  2.35, 1.35), 32.0, "linear"),
]


def _build_sika_deer(name, loc, rot_z, col, is_hero=True):
    """Articulated stylized 3D Japanese Sika Deer with spotted chestnut fur, blunt antlers & bowing neck/head pivot!"""
    mat_fur = make_toon_material("SikaDeerFur", "#A96E42", tex_type="painted", tex_scale=6.0, tex_contrast=0.22)
    mat_belly = make_toon_material("SikaDeerBelly", "#E6D2B5", tex_type="painted")
    mat_spot = make_toon_material("SikaSpotCream", "#F5E8CE", tex_type="painted")
    mat_hoof = make_toon_material("SikaHoofDark", "#2A201E", tex_type="painted")
    mat_ant = make_toon_material("SikaBluntAntler", "#C9B69A", tex_type="wood")
    tier = "hero" if is_hero else "context"

    root = bpy.data.objects.new(name, None)
    root.location = loc
    root.rotation_euler = (0, 0, rot_z)
    col.objects.link(root)

    # Torso + cream belly + characteristic white sika back spots!
    body = create_mesh_box(f"{name}_body", (0.44, 0.96, 0.48), loc=(0, 0, 0.68), mat=mat_fur, col=col, bevel=0.14, outline_tier=tier)
    body.parent = root
    tail = create_mesh_box(f"{name}_tail", (0.16, 0.14, 0.18), loc=(0, -0.50, 0.95), mat=mat_spot, col=col, bevel=0.05, outline_tier="clutter")
    tail.parent = root
    for sx, sy in [(-0.18, 0.18), (0.18, 0.12), (-0.17, -0.10), (0.17, -0.18)]:
        sp = create_mesh_cylinder(f"{name}_sp_{sx}_{sy}", 0.045, 0.04, segments=8, loc=(sx, sy, 1.05), mat=mat_spot, col=col, outline_tier="none")
        sp.parent = root

    # 4 slender deer legs grounded precisely at Z=0.0!
    for lx in (-0.15, 0.15):
        for ly in (-0.34, 0.34):
            leg = create_mesh_cylinder(f"{name}_leg_{lx}_{ly}", 0.048, 0.72, segments=8, loc=(lx, ly, 0.0), mat=mat_fur, col=col, outline_tier="clutter")
            hoof = create_mesh_cylinder(f"{name}_hoof_{lx}_{ly}", 0.055, 0.09, segments=8, loc=(lx, ly, 0.0), mat=mat_hoof, col=col, outline_tier="none")
            leg.parent = root; hoof.parent = root

    # Articulated Neck + Head pivot for polite Japanese BOWING & jacket-tugging!
    neck_pivot = bpy.data.objects.new(f"{name}_NeckPivot", None)
    neck_pivot.location = (0, 0.38, 1.02)
    col.objects.link(neck_pivot)
    neck_pivot.parent = root

    neck = create_mesh_cylinder(f"{name}_neck", 0.11, 0.56, segments=10, loc=(0, 0.06, 0.0), rot=(math.radians(-16), 0, 0), mat=mat_fur, col=col, outline_tier=tier, radius_top=0.085)
    head = create_mesh_box(f"{name}_head", (0.26, 0.42, 0.24), loc=(0, 0.22, 0.48), mat=mat_fur, col=col, bevel=0.08, outline_tier=tier)
    snout = create_mesh_box(f"{name}_snout", (0.16, 0.18, 0.14), loc=(0, 0.44, 0.47), mat=mat_belly, col=col, bevel=0.05, outline_tier="clutter")
    nose = create_mesh_box(f"{name}_nose", (0.08, 0.06, 0.06), loc=(0, 0.54, 0.52), mat=mat_hoof, col=col, bevel=0.02, outline_tier="none")
    for ex in (-0.14, 0.14):
        ear = create_mesh_box(f"{name}_ear_{ex}", (0.14, 0.06, 0.10), loc=(ex * 1.15, 0.10, 0.68), rot=(0, math.radians(-22 if ex < 0 else 22), 0), mat=mat_fur, col=col, bevel=0.03, outline_tier="clutter")
        eye = create_mesh_cylinder(f"{name}_eye_{ex}", 0.035, 0.04, segments=8, loc=(ex, 0.28, 0.60), rot=(0, math.radians(90), 0), mat=mat_hoof, col=col, outline_tier="none", pivot_bottom=False)
        ant = create_mesh_cylinder(f"{name}_ant_{ex}", 0.026, 0.22, segments=6, loc=(ex * 0.55, 0.12, 0.70), rot=(math.radians(-15), math.radians(-18 if ex < 0 else 18), 0), mat=mat_ant, col=col, outline_tier="clutter")
        ear.parent = neck_pivot; eye.parent = neck_pivot; ant.parent = neck_pivot
    for o in (neck, head, snout, nose):
        o.parent = neck_pivot

    return root, neck_pivot


def _build_ishidoro_lantern(name, loc, col):
    """Real Nara Park mossy stone lantern (ishidoro)."""
    mat_stone = make_toon_material("IshidoroStone", "#8B8E85", tex_type="stone", tex_scale=6.0)
    mat_moss = make_toon_material("IshidoroMoss", "#4B7242", tex_type="foliage", tex_scale=7.0)
    mat_glow = make_toon_material("LanternWarmGlow", "#FFE08A", emit_strength=2.6)
    grp = bpy.data.objects.new(name, None)
    grp.location = loc
    col.objects.link(grp)
    for part in [
        create_mesh_box(f"{name}_base", (0.58, 0.58, 0.22), loc=(0, 0, 0.0), mat=mat_stone, col=col, bevel=0.03, outline_tier="context"),
        create_mesh_cylinder(f"{name}_col", 0.13, 0.88, segments=8, loc=(0, 0, 0.22), mat=mat_stone, col=col, outline_tier="context"),
        create_mesh_box(f"{name}_mid", (0.48, 0.48, 0.18), loc=(0, 0, 1.08), mat=mat_stone, col=col, bevel=0.03, outline_tier="context"),
        create_mesh_box(f"{name}_fire", (0.34, 0.34, 0.34), loc=(0, 0, 1.26), mat=mat_glow, col=col, bevel=0.02, outline_tier="none"),
        create_mesh_cylinder(f"{name}_cap", 0.46, 0.26, segments=6, loc=(0, 0, 1.58), mat=mat_moss, col=col, outline_tier="context", radius_top=0.10),
    ]:
        part.parent = grp
    return grp


def build_scene(width=720, height=1280, samples=12, frames_for_sprites=None, single_frame_override=None):
    scene = reset_scene()
    configure_render(scene, width=width, height=height, fps=30, samples=samples, start_frame=START_F, end_frame=END_F)

    col_env = ensure_collection("01_Environment")
    col_hero = ensure_collection("02_HeroProps")
    col_ctx = ensure_collection("03_ContextProps")
    col_clut = ensure_collection("04_MicroClutter")
    col_fx = ensure_collection("05_FX_Living")
    col_chars = ensure_collection("06_Characters")

    # Warm Amber Autumn Late-Afternoon Backlight + Volumetric God Rays!
    setup_painterly_world(
        scene,
        zenith_hex="#5A456E",
        mid_hex="#D97B48",
        horizon_hex="#FFD584",
        cloud_hex="#FFE8BD",
        sun_hex="#FFB85C",
        sun_energy=5.0,
        sun_rot_deg=(76, 12, 162),  # Low warm backlight streaming straight through torii & maple trees!
        fill_hex="#7A94C8",
        fill_energy=1.25,
        fog_density=0.0045,
        fog_hex="#F2B87A",
    )
    add_god_ray_shafts(col_fx, origin=(0.0, 9.5, 8.2), direction_deg=(65, 0, 175), count=4, length=22.0, width=2.2, hex_color="#FFD27A", strength=0.38)

    mat_gravel = make_toon_material("NaraGravelPath", "#DFCBB0", tex_type="stone", tex_scale=9.0, tex_contrast=0.18)
    mat_grass = make_toon_material("NaraAutumnLawn", "#7D8C42", tex_type="foliage", tex_scale=7.0)
    mat_torii_r = make_toon_material("ToriiVermilion", "#D92B22", tex_type="wood", tex_scale=5.0, highlight_boost=0.22)
    mat_torii_b = make_toon_material("ToriiBlackCap", "#1F1B22", tex_type="wood", tex_scale=5.0)
    mat_wood = make_toon_material("NaraCartWood", "#7A4F30", tex_type="wood", tex_scale=6.0)
    mat_umb = make_toon_material("CartUmbrellaCanvas", "#F4ECE0", tex_type="fabric", tex_scale=5.0)
    mat_maple_r = make_toon_material("MapleRed", "#D43B24", tex_type="foliage", tex_scale=6.0)
    mat_maple_o = make_toon_material("MapleOrange", "#F07C24", tex_type="foliage", tex_scale=6.0)
    mat_maple_g = make_toon_material("MapleGold", "#F5B82E", tex_type="foliage", tex_scale=6.0)
    mat_cedar = make_toon_material("NaraCedarDark", "#2A543B", tex_type="foliage", tex_scale=5.0)
    mat_pagoda = make_toon_material("KofukujiPagoda", "#4A3A38", tex_type="wood", tex_scale=5.0)
    mat_senbei = make_toon_material("ShikaSenbei", "#D99E52", tex_type="painted", tex_scale=7.0)
    mat_band = make_toon_material("SenbeiRedBand", "#D92B22", tex_type="fabric")
    mat_warn = make_toon_material("NaraWarnYellow", "#F4C21D", tex_type="painted")

    # 1) Nara Park Rolling Autumn Meadow + Cream Gravel Walkway!
    lawn = create_displaced_terrain(
        "NaraParkLawn", 90.0, 90.0, subdiv=36,
        height_fn=lambda x, y: (0.0 if abs(x) < 3.0 else math.sin(x * 0.25) * 0.25 + (abs(x) - 3.0) * 0.04),
        mat=mat_grass, col=col_env,
    )
    lawn.location = (0, 8, -0.04)
    gravel = create_mesh_box("NaraGravelWalkway", (4.6, 48.0, 0.08), loc=(0, 6.0, -0.04), mat=mat_gravel, col=col_env, bevel=0.02, outline_tier="none")

    # Distant 5-Story Kofuku-ji Pagoda Silhouette (Iconic Nara Vertical Breaker!)
    pag_grp = bpy.data.objects.new("Kofukuji5StoryPagoda", None)
    pag_grp.location = (-8.5, 28.0, 0.0)
    col_env.objects.link(pag_grp)
    for tier_i in range(5):
        s_t = 1.0 - tier_i * 0.11
        tz = tier_i * 2.35
        b = create_mesh_box(f"PagBody_{tier_i}", (3.4 * s_t, 3.4 * s_t, 1.55), loc=(0, 0, tz), mat=mat_torii_r if tier_i % 2 == 0 else mat_pagoda, col=col_env, bevel=0.04, outline_tier="none")
        rf = create_mesh_box(f"PagRoof_{tier_i}", (5.4 * s_t, 5.4 * s_t, 0.55), loc=(0, 0, tz + 1.55), mat=mat_pagoda, col=col_env, bevel=0.06, outline_tier="none")
        b.parent = pag_grp; rf.parent = pag_grp
    sp = create_mesh_cylinder("PagSpire", 0.12, 3.4, segments=8, loc=(0, 0, 11.75), mat=mat_maple_g, col=col_env, outline_tier="none", radius_top=0.02)
    sp.parent = pag_grp

    # 2) LAYER 1 HERO PROPS (10%): Vermilion Shinto Torii Gate + Haruka's Shika-Senbei Cart + Hero Cracker Stack!
    torii = bpy.data.objects.new("HeroToriiGate", None)
    torii.location = (0.0, -7.2, 0.0)
    col_hero.objects.link(torii)
    for sx in (-2.2, 2.2):
        create_mesh_cylinder(f"ToriiCol_{sx}", 0.28, 5.8, segments=12, loc=(sx, 0, 0), mat=mat_torii_r, col=col_hero, outline_tier="hero").parent = torii
        create_mesh_cylinder(f"ToriiBase_{sx}", 0.38, 0.65, segments=12, loc=(sx, 0, 0), mat=mat_torii_b, col=col_hero, outline_tier="hero").parent = torii
    create_mesh_box("ToriiNuki", (5.8, 0.26, 0.34), loc=(0, 0, 4.45), mat=mat_torii_r, col=col_hero, bevel=0.04, outline_tier="hero").parent = torii
    create_mesh_box("ToriiKasagi", (6.8, 0.44, 0.42), loc=(0, 0, 5.55), mat=mat_torii_r, col=col_hero, bevel=0.06, outline_tier="hero").parent = torii
    create_mesh_box("ToriiTopCap", (7.0, 0.48, 0.20), loc=(0, 0, 5.92), mat=mat_torii_b, col=col_hero, bevel=0.04, outline_tier="hero").parent = torii
    create_mesh_box("ToriiPlaque", (0.72, 0.12, 1.05), loc=(0, -0.18, 4.58), mat=mat_torii_b, col=col_hero, bevel=0.03, outline_tier="hero").parent = torii
    animate_popup(torii, start_f=START_F + 2, dur_f=16, drop_z=3.0)

    # Haruka's Authentic Shika-Senbei Wooden Vendor Cart + Canvas Umbrella + Red-White Banded Cracker Stacks!
    cart = bpy.data.objects.new("HarukaSenbeiCart", None)
    cart.location = (-2.35, 3.0, 0.0)
    cart.rotation_euler = (0, 0, math.radians(-18))
    col_hero.objects.link(cart)
    create_mesh_box("CartBody", (1.65, 0.95, 0.92), loc=(0, 0, 0.22), mat=mat_wood, col=col_hero, bevel=0.04, outline_tier="hero").parent = cart
    create_mesh_cylinder("CartWheelL", 0.34, 0.09, segments=12, loc=(-0.86, 0, 0.34), rot=(0, math.radians(90), 0), mat=mat_torii_b, col=col_hero, outline_tier="hero", pivot_bottom=False).parent = cart
    create_mesh_cylinder("CartWheelR", 0.34, 0.09, segments=12, loc=(0.86, 0, 0.34), rot=(0, math.radians(90), 0), mat=mat_torii_b, col=col_hero, outline_tier="hero", pivot_bottom=False).parent = cart
    create_mesh_cylinder("CartUmbPole", 0.045, 2.35, segments=8, loc=(0, 0, 0.5), mat=mat_wood, col=col_hero, outline_tier="context").parent = cart
    create_mesh_cylinder("CartUmbrella", 1.38, 0.42, segments=10, loc=(0, 0, 2.55), mat=mat_umb, col=col_hero, outline_tier="hero", radius_top=0.14).parent = cart
    # Stacks of round shika-senbei crackers tied in official red paper bands!
    for si in range(3):
        stk = create_mesh_cylinder(f"SenbeiStack_{si}", 0.14, 0.26, segments=12, loc=(-0.42 + si * 0.42, -0.1, 1.15), mat=mat_senbei, col=col_hero, outline_tier="hero")
        bnd = create_mesh_cylinder(f"SenbeiBand_{si}", 0.146, 0.07, segments=12, loc=(-0.42 + si * 0.42, -0.1, 1.24), mat=mat_band, col=col_hero, outline_tier="none")
        stk.parent = cart; bnd.parent = cart

    # Hero Cracker Stack raised by Raka (@ frames 1795..1895)!
    hero_senbei = create_mesh_cylinder("RakaHeroSenbei", 0.13, 0.20, segments=12, loc=(-0.12, 2.22, 1.48), mat=mat_senbei, col=col_hero, outline_tier="hero")
    hero_band = create_mesh_cylinder("RakaHeroBand", 0.135, 0.055, segments=12, loc=(0, 0, 0.07), mat=mat_band, col=col_hero, outline_tier="none")
    hero_band.parent = hero_senbei
    hero_senbei.scale = (0.01, 0.01, 0.01); hero_senbei.keyframe_insert("scale", frame=1785)
    hero_senbei.scale = (1.0, 1.0, 1.0); hero_senbei.location = (-0.12, 2.15, 1.56)
    hero_senbei.keyframe_insert("scale", frame=1804); hero_senbei.keyframe_insert("location", frame=1804)
    hero_senbei.location = (-0.12, 2.15, 1.15)
    hero_senbei.keyframe_insert("location", frame=1875)
    hero_senbei.scale = (0.01, 0.01, 0.01); hero_senbei.keyframe_insert("scale", frame=1912)

    # 3) LAYER 2 STORYTELLING PROPS (30%): Stone Lantern Avenue (Procedural Staggered Wave!) + Japanese Maple Trees + Yellow Deer Warning Sign + Benches!
    lanterns = []
    for i in range(8):
        side = -1 if i % 2 == 0 else 1
        ly = -4.2 + (i // 2) * 3.8
        lanterns.append(_build_ishidoro_lantern(f"Ishidoro_{i}", (side * 2.85, ly, 0.0), col_ctx))
    animate_procedural_wave(lanterns, start_f=CUES["taman_nara"] + 12, stagger_f=3, dur_f=14, drop_z=1.1)

    # Yellow Japanese Deer Warning Sign near park entrance
    create_mesh_cylinder("DeerSignPost", 0.05, 1.75, segments=8, loc=(2.65, -2.5, 0.0), mat=mat_torii_b, col=col_ctx, outline_tier="context")
    create_mesh_box("DeerSignPlate", (0.85, 0.07, 0.85), loc=(2.65, -2.55, 1.25), rot=(0, 0, math.radians(15)), mat=mat_warn, col=col_ctx, bevel=0.03, outline_tier="hero")

    # Giant Autumn Red/Orange/Gold Japanese Maple Trees + Deep Cedars framing walkway!
    maple_mats = [mat_maple_r, mat_maple_o, mat_maple_g]
    tree_locs = [(-4.8, -5.5), (5.0, -4.0), (-5.2, 2.5), (5.2, 3.8), (-4.2, 10.5), (4.5, 11.2), (0.5, 16.0)]
    for idx, (tx, ty) in enumerate(tree_locs):
        create_mesh_cylinder(f"MapleTrunk_{idx}", 0.28, 4.2, segments=8, loc=(tx, ty, 0), mat=mat_wood, col=col_ctx, outline_tier="context", radius_top=0.16)
        m_mat = maple_mats[idx % 3] if idx < 5 else mat_cedar
        for bi, (bx, by, bz, br) in enumerate([(0, 0, 3.8, 2.3), (-1.1, 0.5, 3.3, 1.6), (1.1, -0.4, 3.4, 1.7)]):
            create_mesh_box(f"MapleCanopy_{idx}_{bi}", (br * 1.4, br * 1.4, br * 1.0), loc=(tx + bx, ty + by, bz), mat=m_mat, col=col_ctx, bevel=0.45, outline_tier="context")

    # Park Wooden Benches
    for bx, by in [(3.6, 1.2), (-3.8, 6.2)]:
        create_mesh_box(f"ParkBench_{bx}", (1.6, 0.55, 0.48), loc=(bx, by, 0.0), rot=(0, 0, math.radians(-80 if bx > 0 else 80)), mat=mat_wood, col=col_ctx, bevel=0.04, outline_tier="context")

    # 4) LAYER 3 MICRO CLUTTER (60%) & LIVING BUSY ENVIRONMENT: Falling Maple Leaves + Roaming Deer Herd + 3 HERO BOWING DEER + OUTRO CHEEKY JACKET-TUG DEER!
    # Falling autumn maple leaves drifting gently across backlight
    lf_rng = random.Random(505)
    for i in range(36):
        lx, ly = lf_rng.uniform(-4.5, 4.5), lf_rng.uniform(-5.0, 9.0)
        leaf = create_mesh_box(f"FallMapleLeaf_{i:02d}", (0.12, 0.12, 0.015), loc=(lx, ly, 4.5), mat=maple_mats[i % 3], col=col_fx, bevel=0.0, outline_tier="none", pivot_bottom=False)
        leaf.visible_shadow = False
        for f in range(START_F, END_F + 1, 36):
            ph = ((f * 0.028 + i * 0.19) % 1.0)
            leaf.location = (lx + math.sin(ph * 6.0 + i) * 0.85, ly - ph * 0.5, 5.2 - ph * 5.0)
            leaf.rotation_euler = (ph * 6.0, ph * 4.5, ph * 5.0)
            leaf.keyframe_insert("location", frame=f)
            leaf.keyframe_insert("rotation_euler", frame=f)

    # Clustered fallen leaves & mossy pebbles along gravel edges
    tmpl_lf = create_mesh_box("TmplGroundLeaf", (0.16, 0.14, 0.02), loc=(0, 0, -50), mat=mat_maple_o, col=col_clut, bevel=0.0, outline_tier="none")
    tmpl_st = create_mesh_box("TmplParkStone", (0.24, 0.20, 0.12), loc=(0, 0, -50), mat=mat_gravel, col=col_clut, bevel=0.04, outline_tier="clutter")
    scatter_micro_clutter(
        "NaraEdgeClutter", [tmpl_lf, tmpl_st], lawn,
        cluster_centers=[(-2.5, -2.5), (2.5, -1.0), (-2.5, 4.5), (2.5, 5.5)],
        per_cluster=9, cluster_radius=1.1, path_exclusion_fn=lambda x, y: abs(x) < 1.65, col=col_clut, seed=55, embed=0.01,
    )

    # 3 HERO ARTICULATED SIKA DEER BOWING SYNCHRONOUSLY (@ frames 1838..1890 on "membungkuk sopan"!)
    hero_deer_specs = [
        ("HeroDeer_Center", (0.55, 1.35, 0.0), math.radians(150)),
        ("HeroDeer_Left",   (1.25, 1.95, 0.0), math.radians(125)),
        ("HeroDeer_Right",  (0.15, 0.65, 0.0), math.radians(168)),
    ]
    for dname, dloc, drot in hero_deer_specs:
        d_root, d_neck = _build_sika_deer(dname, dloc, drot, col_hero, is_hero=True)
        # Polite synchronized bow cycle right on "membungkuk sopan"!
        for f, pitch_deg in [(1825, 0.0), (1846, 52.0), (1864, 54.0), (1880, 0.0), (1894, 46.0), (1910, 0.0)]:
            d_neck.rotation_euler = (math.radians(pitch_deg), 0.0, 0.0)
            d_neck.keyframe_insert("rotation_euler", frame=f)
        # Hide center/right hero deer cleanly after 1930 so Outro Cheeky Deer owns the comedy beat cleanly!
        if dname != "HeroDeer_Left":
            d_root.hide_render = False; d_root.keyframe_insert("hide_render", frame=1925)
            d_root.hide_render = True;  d_root.keyframe_insert("hide_render", frame=1930)

    # OUTRO COMEDY HERO: Cheeky Sika Deer sneaking in from the right & tugging Raka's yellow jacket hem (@ 1955..2055)!
    cheeky_root, cheeky_neck = _build_sika_deer("OutroCheekyDeer", (1.9, 2.35, 0.0), math.radians(95), col_hero, is_hero=True)
    for f, cx, cy, npitch, nyaw in [
        (1930, 2.6, 2.45, 0.0, 0.0),
        (1972, 0.72, 2.38, 12.0, 0.0),
        (1992, 0.62, 2.38, 22.0, 0.0),
        (2008, 0.74, 2.38, 20.0, -14.0),  # TUG 1!
        (2024, 0.64, 2.38, 22.0, 6.0),
        (2040, 0.78, 2.38, 18.0, -16.0),  # TUG 2 (freeze on cheeky tug!)
        (2115, 0.78, 2.38, 18.0, -16.0),
    ]:
        cheeky_root.location = (cx, cy, 0.0)
        cheeky_root.keyframe_insert("location", frame=f)
        cheeky_neck.rotation_euler = (math.radians(npitch), 0.0, math.radians(nyaw))
        cheeky_neck.keyframe_insert("rotation_euler", frame=f)

    # Background roaming herd of Sika Deer across park lawn!
    for bi, (bx, by, br) in enumerate([(-3.6, -1.2, 0.5), (3.8, -0.4, -1.2), (-2.8, 7.5, 0.9), (3.4, 8.2, -0.8)]):
        bg_d, bg_n = _build_sika_deer(f"HerdDeer_{bi}", (bx, by, 0.0), br, col_fx, is_hero=False)
        for f in (START_F, 1800, END_F):
            bg_n.rotation_euler = (math.radians(38.0 if (f // 100 + bi) % 2 == 0 else 5.0), 0, 0)
            bg_n.keyframe_insert("rotation_euler", frame=f)

    # Celebratory Outro 3D Title Plaque ("75 DETIK FAKTA GILA DUNIA!") popping cleanly on Freeze-Frame (@ 2052)!
    title_grp = bpy.data.objects.new("OutroTitlePlaque", None)
    title_grp.location = (0.05, 1.35, 2.48)
    col_hero.objects.link(title_grp)
    mat_t_bg = make_toon_material("OutroPlaqueBg", "#1D192B", tex_type="metal")
    mat_t_gold = make_toon_material("OutroPlaqueGold", "#F4B41A", emit_strength=2.2)
    create_mesh_box("OutroBoard", (1.95, 0.10, 0.56), loc=(0, 0, 0), mat=mat_t_bg, col=col_hero, bevel=0.04, outline_tier="hero", pivot_bottom=False).parent = title_grp
    fc = bpy.data.curves.new(type="FONT", name="OutroFont")
    fc.body = "FAKTA GILA DUNIA!"
    fc.align_x = "CENTER"; fc.align_y = "CENTER"; fc.extrude = 0.025; fc.size = 0.21
    tobj = bpy.data.objects.new("OutroText", fc)
    tobj.location = (0, -0.07, 0); tobj.rotation_euler = (math.radians(90), 0, 0)
    tobj.data.materials.append(mat_t_gold); col_hero.objects.link(tobj); tobj.parent = title_grp
    animate_popup(title_grp, start_f=CUES["outro_freeze"] - 6, dur_f=14, drop_z=1.0)

    # 5) CONTINUOUS 3D CAMERA RIG
    cam_obj, _ = build_animated_camera(scene, CAMERA_KEYFRAMES, START_F, END_F)

    # 6) 2.5D HYBRID PYTHON CHARACTERS (Raka & Haruka in Nara Park!)
    lipsync = load_vo_lipsync(fps=30)

    def raka_state(f: int):
        t = f / 30.0
        mo = lipsync[f] if f < len(lipsync) else 0.0
        if f < 1795:
            # Receiving shika-senbei crackers excitedly from Haruka
            return {"pos": (-0.45, 2.35, 0.0), "facing_yaw": -28.0, "animation": "free", "pelvis_y": math.sin(t * 3.2) * 2.5, "eyes": "starry", "mouth_open": mo, "right_hand_target": (76, 224, 36), "left_hand_target": (-58, 232, 36)}
        elif f < 1842:
            # Raising cracker bundle high as 3 deer stop!
            return {"pos": (-0.45, 2.35, 0.0), "facing_yaw": 26.0, "animation": "free", "torso_lean_deg": -2.0, "eyes": "starry", "mouth_open": mo, "right_hand_target": (86, 178, 38), "left_hand_target": (-48, 276, 24)}
        elif f < 1904:
            # SHOCKED jaw-drop -> frantic polite bow back at the 3 bowing deer!
            bow = max(0.0, math.sin(min(1.0, (f - 1848) / 48.0) * math.pi))
            return {"pos": (-0.45, 2.35, 0.0), "facing_yaw": 24.0, "animation": "free", "pelvis_y": bow * 14.0, "torso_lean_deg": bow * 22.0, "head_tilt_deg": bow * 16.0, "eyes": "shocked", "sweat_drop": True, "mouth_open": mo, "right_hand_target": (46, 266, 36), "left_hand_target": (-44, 266, 36)}
        elif f < 2055:
            # Outro proud smile directly to camera, subtly pulled slightly right when cheeky deer tugs jacket!
            tug = math.sin(max(0.0, f - 1995) * 0.35) * 3.5 if f > 1995 else 0.0
            return {"pos": (-0.45, 2.35, 0.0), "facing_yaw": 0.0, "animation": "free", "pelvis_y": math.sin(t * 3.0) * 2.5, "torso_lean_deg": tug, "eyes": "happy", "mouth_open": mo, "right_hand_target": (84, 206, 36), "left_hand_target": (-54, 272, 26)}
        else:
            # Celebratory Freeze-Frame smile!
            return {"pos": (-0.45, 2.35, 0.0), "facing_yaw": 0.0, "animation": "static", "torso_lean_deg": 4.0, "eyes": "happy", "mouth": "happy_open", "right_hand_target": (88, 186, 38), "left_hand_target": (-52, 268, 26)}

    def haruka_state(f: int):
        t = f / 30.0
        vis = f < 1935
        bow = max(0.0, math.sin(t * 2.4)) * 0.5
        return {
            "pos": (-1.55, 2.85, 0.0),
            "facing_yaw": 34.0,
            "visible": vis,
            "animation": "free",
            "pelvis_y": bow * 5.0,
            "torso_lean_deg": 4.0 + bow * 6.0,
            "head_tilt_deg": 3.0 + bow * 5.0,
            "left_hand_target": (-32, 254, 38),
            "right_hand_target": (48, 248, 40),
            "eyes": "happy",
        }

    frames = list(frames_for_sprites) if frames_for_sprites is not None else list(range(START_F, END_F + 1))
    raka_dir = render_character_frames_for_scene(SCENE_NAME, "raka", RakaCharacter, frames, CAMERA_KEYFRAMES, raka_state)
    haruka_dir = render_character_frames_for_scene(SCENE_NAME, "haruka", HarukaCharacter, frames, CAMERA_KEYFRAMES, haruka_state)

    raka_obj, raka_tex = create_character_billboard_in_blender("Raka", raka_dir, START_F, END_F, cam_obj, raka_state, height_m=1.74, tint_hex="#FFE2B4", tint_strength=0.12, col=col_chars, single_frame_override=single_frame_override)
    haruka_obj, haruka_tex = create_character_billboard_in_blender("Haruka", haruka_dir, START_F, END_F, cam_obj, haruka_state, height_m=1.56, tint_hex="#FFE2B4", tint_strength=0.12, col=col_chars, single_frame_override=single_frame_override)

    return scene, {"raka": (raka_obj, raka_tex, raka_dir), "haruka": (haruka_obj, haruka_tex, haruka_dir)}
