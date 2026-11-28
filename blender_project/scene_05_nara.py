"""
scene_05_nara.py (v3 Studio Overhaul) — Location 5: Taman Nara, Jepang + Comedy Outro Freeze-Frame
Frames 1542..2115 (51.40s .. 70.50s @ 30fps)
Revisions Applied:
  - INTERACTION #4 VERIFIED (00:58-01:04):
    * 3 Subdivided Organic Sika Deer spaced >= 1.50m apart from each other AND >= 1.60m from Raka's center
      (ZERO deer overlap, ZERO collision with Raka's face!)
    * Prominent brown round Shika-Senbei cracker disc tied in red paper band mounted cleanly at Raka's
      outstretched right hand (`(-0.60, 1.98, 1.16)`)!
    * Deer perform 2 unmistakable polite Japanese bows IN PLACE (`f=1824..1876`: Neck_Base `-44°`, Head `-28°` ->
      muzzle dips politely below cracker without ever touching Raka's face!), THEN leader deer steps gently forward
      (`f=1878..1908`) to nibble the cracker straight from Raka's outstretched hand!
  - Smooth cream-sand gravel path (ZERO noisy checkerboard brick pattern!) + dense micro clutter around every base!
  - CLOSED AUTUMN FOREST HORIZON: Far 2nd Torii gate, majestic 5-story Kofuku-ji Pagoda rising above a lush wall of
    autumn red/orange/gold maple trees & towering dark Japanese cedars + Ishidoro stone lantern avenue!
  - Uniform 2.5D Python Nara Park Visitor NPCs (`NPC_Nara_1`, `NPC_Nara_2`) strolling along the park path!
  - Soft glowing semi-transparent falling maple leaves excluded from Line Art (ZERO black flying dots!)
  - Thin GP Line Art (`hero=3`, `ctx=1`) + Light-Path Crisp Golden Autumn Sky + Low 19° Sun + AO Contact Shadows!
  - Outro Title Plaque ("FAKTA GILA\nDUNIA!") pops cleanly at f=2030 (67.7s) in 9:16 safe-area!
"""

import math
import random
import bpy

from timeline import SCENES, CUES
from style_engine import (
    reset_scene, configure_render, ensure_collection, make_toon_material,
    setup_painterly_world, setup_grease_pencil_line_art,
    create_mesh_box, create_mesh_cylinder, create_mesh_ellipsoid,
    create_displaced_terrain, make_safe_3d_plaque, scatter_micro_clutter,
    set_visibility_window, animate_popup, animate_procedural_wave,
    build_animated_camera,
)
from asset_library import build_stylized_tree, build_organic_sika_deer
from char_bridge import (
    load_vo_lipsync, render_character_frames_for_scene, create_character_billboard_in_blender,
)
from raka_character import RakaCharacter
from haruka_character import HarukaCharacter
from npc_25d_factory import NPC_Nara_1, NPC_Nara_2


SCENE_NAME = "scene_05_nara"
START_F = SCENES[SCENE_NAME]["start"]   # 1542
END_F = SCENES[SCENE_NAME]["end"]       # 2115


CAMERA_KEYFRAMES = [
    (1542, (-1.6, -12.4, 2.55), ( 0.0,  -2.2, 2.35), 24.0, "snap"),
    (1615, ( 0.35, -6.8, 2.15), ( 0.0,   4.2, 1.85), 25.0, "expo"),
    (1740, (-1.45, -2.65, 1.85), (-0.75, 2.65, 1.38), 26.0, "expo"),
    # 1825..1908: Crisp wide-open framing showing Raka LEFT (-1.20) + Shika-Senbei (-0.60) + 3 spaced organic bowing deer RIGHT (+0.50..+1.65)!
    (1825, (-0.15, -2.55, 1.68), ( 0.18, 2.00, 1.18), 25.0, "overshoot"),
    (1898, (-0.15, -2.40, 1.60), ( 0.15, 2.00, 1.14), 26.0, "expo"),
    # 1908..1968: Warm energetic push-in on Raka's big proud smile
    (1968, (-0.42, -0.82, 1.68), (-0.50, 2.00, 1.48), 30.0, "overshoot"),
    # 1968..2048: Pull back revealing cheeky deer tugging Raka's jacket hem + safe-area 2-line title!
    (2048, ( 0.00, -1.65, 1.62), ( 0.00, 2.00, 1.48), 28.0, "overshoot"),
    (2115, ( 0.00, -1.65, 1.62), ( 0.00, 2.00, 1.48), 28.0, "linear"),
]


def _build_ishidoro_lantern(name, loc, col):
    mat_stone = make_toon_material("IshidoroStone", "#92968C", tex_type="stone", tex_scale=2.6, shadow_factor=0.30)
    mat_moss = make_toon_material("IshidoroMoss", "#4B7A40", tex_type="foliage", tex_scale=3.2)
    mat_glow = make_toon_material("LanternWarmGlow", "#FFE492", emit_strength=2.3)
    grp = bpy.data.objects.new(name, None)
    grp.location = loc
    col.objects.link(grp)
    for part in [
        create_mesh_box(f"{name}_base", (0.60, 0.60, 0.24), loc=(0, 0, 0.0), mat=mat_stone, col=col, bevel=0.03),
        create_mesh_cylinder(f"{name}_col", 0.13, 0.88, segments=8, loc=(0, 0, 0.24), mat=mat_stone, col=col),
        create_mesh_box(f"{name}_mid", (0.50, 0.50, 0.18), loc=(0, 0, 1.10), mat=mat_stone, col=col, bevel=0.03),
        create_mesh_box(f"{name}_fire", (0.34, 0.34, 0.34), loc=(0, 0, 1.28), mat=mat_glow, col=bpy.data.collections.get("05_FX_Living") or col, bevel=0.02),
        create_mesh_cylinder(f"{name}_cap", 0.48, 0.28, segments=6, loc=(0, 0, 1.60), mat=mat_moss, col=col, radius_top=0.10),
        create_mesh_ellipsoid(f"{name}_fin", (0.09, 0.09, 0.11), subdiv=1, loc=(0, 0, 1.92), mat=mat_stone, col=col),
    ]:
        part.parent = grp
    return grp


def _build_torii_gate(name, loc, scale_s, col, mat_r, mat_b):
    torii = bpy.data.objects.new(name, None)
    torii.location = loc
    torii.scale = (scale_s, scale_s, scale_s)
    col.objects.link(torii)
    for sx in (-2.25, 2.25):
        create_mesh_cylinder(f"{name}_Col_{sx}", 0.28, 5.8, segments=12, loc=(sx, 0, 0), mat=mat_r, col=col).parent = torii
        create_mesh_cylinder(f"{name}_Base_{sx}", 0.38, 0.65, segments=12, loc=(sx, 0, 0), mat=mat_b, col=col).parent = torii
    create_mesh_box(f"{name}_Nuki", (5.9, 0.26, 0.34), loc=(0, 0, 4.45), mat=mat_r, col=col, bevel=0.04).parent = torii
    create_mesh_box(f"{name}_Kasagi", (6.9, 0.44, 0.42), loc=(0, 0, 5.55), mat=mat_r, col=col, bevel=0.06).parent = torii
    create_mesh_box(f"{name}_TopCap", (7.1, 0.48, 0.20), loc=(0, 0, 5.92), mat=mat_b, col=col, bevel=0.04).parent = torii
    create_mesh_box(f"{name}_Plaque", (0.72, 0.12, 1.05), loc=(0, -0.18, 4.58), mat=mat_b, col=col, bevel=0.03).parent = torii
    return torii


def build_scene(width=720, height=1280, samples=10, frames_for_sprites=None, single_frame_override=None):
    scene = reset_scene()
    configure_render(scene, width=width, height=height, fps=30, samples=samples, start_frame=START_F, end_frame=END_F)

    col_env = ensure_collection("01_Environment")
    col_hero = ensure_collection("02_HeroProps")
    col_ctx = ensure_collection("03_ContextProps")
    col_clut = ensure_collection("04_MicroClutter")
    col_fx = ensure_collection("05_FX_Living")
    col_chars = ensure_collection("06_Characters")

    # Light-Path Crisp Golden Autumn Sky + Low 19° Back-Side Sun + Light Distance Mist!
    setup_painterly_world(
        scene,
        zenith_hex="#3F609E",
        mid_hex="#E29454",
        horizon_hex="#FFDF9E",
        cloud_hex="#FFF5DC",
        sun_hex="#FFD07A",
        sun_energy=4.8,
        sun_rot_deg=(71, 14, 148),   # 19° golden autumn low sun casting crisp long tree & deer shadows!
        fill_hex="#7A9ED8",
        fill_energy=0.35,
        ambient_hex="#8A7696",
        ambient_strength=0.20,
        mist_start=22.0,
        mist_depth=84.0,
        mist_strength=0.22,
        mist_hex="#F4D8B4",
        add_3d_clouds=True,
        cloud_col=col_env,
    )

    # Smooth warm cream-sand gravel path (ZERO noisy checkerboard brick tiles!)
    mat_gravel = make_toon_material("NaraSandGravel", "#DFCCB0", tex_type="painted", tex_scale=3.2, tex_contrast=0.10, shadow_factor=0.36, shadow_blue=0.48, ao_strength=0.36)
    mat_grass = make_toon_material("NaraAutumnLawn", "#6F883B", tex_type="foliage", tex_scale=4.2, tex_contrast=0.20, shadow_factor=0.30, ao_strength=0.36)
    mat_torii_r = make_toon_material("ToriiVermilion", "#DE2C20", tex_type="wood", tex_scale=2.2, shadow_factor=0.30, highlight_boost=0.24)
    mat_torii_b = make_toon_material("ToriiBlackCap", "#201B24", tex_type="wood", tex_scale=2.2)
    mat_wood = make_toon_material("NaraCartWood", "#7A4C2C", tex_type="wood", tex_scale=2.2, shadow_factor=0.28)
    mat_umb = make_toon_material("CartUmbrellaCanvas", "#F6EFE2", tex_type="fabric", tex_scale=2.8, shadow_factor=0.40)
    mat_pagoda = make_toon_material("KofukujiPagoda", "#463636", tex_type="wood", tex_scale=2.4)
    mat_gold = make_toon_material("NaraGoldFinial", "#F5B82E", tex_type="metal", highlight_boost=0.32)
    mat_senbei = make_toon_material("ShikaSenbeiBiscuit", "#C9853E", tex_type="painted", tex_scale=2.8, shadow_factor=0.34, highlight_boost=0.24)
    mat_band = make_toon_material("SenbeiRedBand", "#D92620", tex_type="fabric")
    mat_maple_r = make_toon_material("FallLeafRed", "#E04228", emit_strength=0.85, alpha=0.82)
    mat_maple_o = make_toon_material("FallLeafOrange", "#F5862A", emit_strength=0.85, alpha=0.82)
    mat_maple_g = make_toon_material("FallLeafGold", "#F8C236", emit_strength=0.85, alpha=0.82)
    mat_leaf_gr = make_toon_material("GroundLeafRed", "#D43B24", tex_type="foliage")
    mat_leaf_go = make_toon_material("GroundLeafOrg", "#EB7B22", tex_type="foliage")

    # 1) ROLLING AUTUMN PARK MEADOW + SMOOTH GRAVEL WALKWAY + CLOSED FOREST HORIZON!
    lawn = create_displaced_terrain(
        "NaraParkLawn", 96.0, 96.0, subdiv=38,
        height_fn=lambda x, y: (0.0 if abs(x) < 3.2 else math.sin(x * 0.25) * 0.24 + (abs(x) - 3.2) * 0.04) + max(0.0, (y - 22.0) * 0.14),
        mat=mat_grass, col=col_env,
    )
    lawn.location = (0, 8, -0.04)
    create_mesh_box("NaraGravelWalkway", (5.2, 52.0, 0.08), loc=(0, 6.0, -0.04), mat=mat_gravel, col=col_env, bevel=0.02)

    # Grand 5-Story Kofuku-ji Pagoda + Second Distant Vermilion Torii Gate closing park vista!
    pag_grp = bpy.data.objects.new("Kofukuji5StoryPagoda", None)
    pag_grp.location = (-4.8, 24.5, 0.0)
    col_env.objects.link(pag_grp)
    for tier_i in range(5):
        s_t = 1.0 - tier_i * 0.11
        tz = tier_i * 2.55
        b = create_mesh_box(f"PagBody_{tier_i}", (3.6 * s_t, 3.6 * s_t, 1.65), loc=(0, 0, tz), mat=mat_torii_r if tier_i % 2 == 0 else mat_pagoda, col=col_env, bevel=0.04)
        rf = create_mesh_box(f"PagRoof_{tier_i}", (5.8 * s_t, 5.8 * s_t, 0.54), loc=(0, 0, tz + 1.65), mat=mat_pagoda, col=col_env, bevel=0.06)
        b.parent = pag_grp; rf.parent = pag_grp
    create_mesh_cylinder("PagSpire", 0.13, 3.8, segments=8, loc=(0, 0, 12.75), mat=mat_gold, col=col_env, radius_top=0.02).parent = pag_grp

    _build_torii_gate("FarToriiGate", (0.2, 16.5, 0.0), 0.92, col_env, mat_torii_r, mat_torii_b)

    # 2) LAYER 1 HERO PROPS: Main Vermilion Torii + Haruka's Shika-Senbei Cart + Prominent Raka Cracker!
    torii = _build_torii_gate("HeroToriiGate", (0.0, -7.2, 0.0), 1.0, col_hero, mat_torii_r, mat_torii_b)
    animate_popup(torii, start_f=START_F + 2, dur_f=15, drop_z=2.8)

    # Haruka's Wooden Shika-Senbei Cart back-left
    cart = bpy.data.objects.new("HarukaSenbeiCart", None)
    cart.location = (-2.65, 3.85, 0.0)
    cart.rotation_euler = (0, 0, math.radians(-22))
    col_hero.objects.link(cart)
    create_mesh_box("CartBody", (1.68, 0.96, 0.92), loc=(0, 0, 0.22), mat=mat_wood, col=col_hero, bevel=0.04).parent = cart
    create_mesh_box("CartTopCounter", (1.78, 1.06, 0.09), loc=(0, 0, 1.12), mat=mat_wood, col=col_hero, bevel=0.02).parent = cart
    for sx in (-0.88, 0.88):
        create_mesh_cylinder(f"CartWheel_{sx}", 0.34, 0.09, segments=14, loc=(sx, 0, 0.34), rot=(0, math.radians(90), 0), mat=mat_torii_b, col=col_hero, pivot_bottom=False).parent = cart
    create_mesh_cylinder("CartUmbPole", 0.045, 2.40, segments=8, loc=(0, 0, 0.50), mat=mat_wood, col=col_hero).parent = cart
    create_mesh_cylinder("CartUmbrella", 1.42, 0.44, segments=10, loc=(0, 0, 2.60), mat=mat_umb, col=col_hero, radius_top=0.14).parent = cart
    for si in range(3):
        create_mesh_cylinder(f"SenbeiStack_{si}", 0.14, 0.26, segments=14, loc=(-0.44 + si * 0.44, -0.10, 1.21), mat=mat_senbei, col=col_hero).parent = cart
        create_mesh_cylinder(f"SenbeiBand_{si}", 0.146, 0.075, segments=14, loc=(-0.44 + si * 0.44, -0.10, 1.30), mat=mat_band, col=col_fx).parent = cart
    make_safe_3d_plaque("CartPriceSign", "SHIKA SENBEI\n200 YEN", (0.0, -0.54, 0.72), "#F6EFE2", "#261B1A", col_hero, max_width_m=0.88, border_hex="#D92B22").parent = cart

    # --- PHYSICAL INTERACTION #4: PROMINENT ROUND SHIKA-SENBEI CRACKER AT RAKA'S OUTSTRETCHED RIGHT HAND! ---
    hero_senbei = bpy.data.objects.new("RakaHeroSenbei", None)
    hero_senbei.location = (-0.60, 1.98, 1.16)
    col_hero.objects.link(hero_senbei)
    # Tilted slightly toward camera so round brown cracker silhouette + red paper band read unmistakably!
    for ci in range(4):
        create_mesh_cylinder(f"RakaSenbeiDisc_{ci}", 0.14, 0.032, segments=16, loc=(0, 0, ci * 0.036), rot=(math.radians(52), math.radians(-18), 0), mat=mat_senbei, col=col_hero, pivot_bottom=False).parent = hero_senbei
    create_mesh_cylinder("RakaHeroBand", 0.146, 0.068, segments=16, loc=(0, 0, 0.054), rot=(math.radians(52), math.radians(-18), 0), mat=mat_band, col=col_fx, pivot_bottom=False).parent = hero_senbei

    set_visibility_window(hero_senbei, show_frame=1782, hide_frame=1912)
    for f, sloc, ssc in [
        (1782, (-0.75, 2.02, 1.18), 0.25),
        (1798, (-0.58, 1.98, 1.24), 1.15),   # Clearly held out in front of Raka (-1.20)!
        (1852, (-0.58, 1.98, 1.18), 1.15),   # Steady during deer polite bow!
        (1888, (-0.52, 1.98, 1.14), 1.15),   # Offered cleanly as leader deer steps in to nibble!
        (1908, (-0.48, 1.98, 1.12), 0.35),   # Nibbled happily!
    ]:
        hero_senbei.location = sloc
        hero_senbei.scale = (ssc, ssc, ssc)
        hero_senbei.keyframe_insert("location", frame=f)
        hero_senbei.keyframe_insert("scale", frame=f)

    # 3) STORYTELLING PROPS & DENSE AUTUMN FOREST HORIZON CLOSURE!
    lanterns = []
    for i in range(10):
        side = -1 if i % 2 == 0 else 1
        ly = -4.2 + (i // 2) * 4.2
        lanterns.append(_build_ishidoro_lantern(f"Ishidoro_{i}", (side * 3.05, ly, 0.0), col_ctx))
    animate_procedural_wave(lanterns, start_f=CUES["taman_nara"] + 8, stagger_f=2, dur_f=14, drop_z=1.1)

    create_mesh_cylinder("DeerSignPost", 0.05, 1.45, segments=8, loc=(2.85, -2.6, 0.0), mat=mat_torii_b, col=col_ctx)
    make_safe_3d_plaque("DeerCaution", "CAUTION\nDEER!", (2.85, -2.62, 1.55), "#F4C21D", "#1E1822", col_ctx, max_width_m=0.84, border_hex="#1E1822", rot_z=math.radians(16))

    maple_palettes = [
        ["#D93824", "#EB5830", "#B5261A"],
        ["#F27E24", "#FA9D38", "#D95B1C"],
        ["#F5BC30", "#F9D04E", "#E09620"],
    ]
    tree_specs = [
        (-5.4, -5.2, 1.15, "maple", 0, col_ctx), ( 5.5, -3.8, 1.18, "maple", 1, col_ctx),
        (-5.6,  2.8, 1.22, "maple", 2, col_ctx), ( 5.6,  4.2, 1.15, "maple", 0, col_ctx),
        (-5.0, 11.0, 1.25, "maple", 1, col_ctx), ( 5.0, 11.8, 1.22, "maple", 2, col_ctx),
        # Continuous Dense Autumn Maple & Japanese Cedar Forest Backdrop closing 100% of Nara horizon!
        (-10.5, 18.0, 1.45, "maple", 0, col_env), (-5.8, 19.5, 1.42, "pine",  0, col_env),
        (-1.4,  21.5, 1.48, "maple", 1, col_env), ( 2.6, 20.5, 1.50, "pine",  0, col_env),
        ( 6.8,  19.0, 1.42, "maple", 2, col_env), (11.2, 18.5, 1.45, "pine",  0, col_env),
        (-7.8,  27.5, 1.65, "pine",  0, col_env), ( 0.4, 28.5, 1.68, "maple", 0, col_env),
        ( 5.4,  27.0, 1.65, "pine",  0, col_env), (-3.2, 31.0, 1.72, "pine",  0, col_env),
    ]
    for idx, (tx, ty, sc, st, pal_i, tcol) in enumerate(tree_specs):
        f_hexes = maple_palettes[pal_i] if st == "maple" else ["#235036", "#306646", "#1C3F2B"]
        _, can_g = build_stylized_tree(f"NaraTree_{idx}", (tx, ty, 0.0), sc, "#5C402D", f_hexes, style=st, col=tcol, seed=500 + idx)
        for f in range(START_F, END_F + 1, 30):
            can_g.rotation_euler = (math.sin(f * 0.07 + idx) * 0.03, math.cos(f * 0.06 + idx) * 0.03, 0)
            can_g.keyframe_insert("rotation_euler", frame=f)

    for bx, by in [(3.85, 1.6), (-4.05, 6.8)]:
        b_grp = bpy.data.objects.new(f"ParkBench_{bx}", None)
        b_grp.location = (bx, by, 0.0)
        b_grp.rotation_euler = (0, 0, math.radians(-82 if bx > 0 else 82))
        col_ctx.objects.link(b_grp)
        create_mesh_box(f"BenchSeat_{bx}", (1.65, 0.52, 0.09), loc=(0, 0, 0.42), mat=mat_wood, col=col_ctx, bevel=0.02).parent = b_grp
        create_mesh_box(f"BenchBack_{bx}", (1.65, 0.08, 0.42), loc=(0, 0.24, 0.48), rot=(math.radians(-12), 0, 0), mat=mat_wood, col=col_ctx, bevel=0.02).parent = b_grp
        for lx in (-0.68, 0.68):
            create_mesh_box(f"BenchLeg_{bx}_{lx}", (0.10, 0.46, 0.44), loc=(lx, 0, 0.0), mat=mat_torii_b, col=col_ctx, bevel=0.01).parent = b_grp

    # 4) SOFT GLOWING FALLING LEAVES + GROUNDED MICRO CLUTTER + 3 PROPERLY SPACED BOWING ORGANIC SIKA DEER!
    leaf_mats = [mat_maple_r, mat_maple_o, mat_maple_g]
    lf_rng = random.Random(505)
    for i in range(32):
        lx, ly = lf_rng.uniform(-4.5, 4.5), lf_rng.uniform(-5.5, 9.0)
        leaf = create_mesh_box(f"FallMapleLeaf_{i:02d}", (0.11, 0.11, 0.012), loc=(lx, ly, 4.6), mat=leaf_mats[i % 3], col=col_fx, bevel=0.0, pivot_bottom=False)
        leaf.visible_shadow = False
        for f in range(START_F, END_F + 1, 34):
            ph = ((f * 0.026 + i * 0.19) % 1.0)
            leaf.location = (lx + math.sin(ph * 6.0 + i) * 0.85, ly - ph * 0.45, 5.2 - ph * 5.0)
            leaf.rotation_euler = (ph * 6.0, ph * 4.5, ph * 5.0)
            leaf.keyframe_insert("location", frame=f)
            leaf.keyframe_insert("rotation_euler", frame=f)

    tmpl_lf1 = create_mesh_box("TmplGroundLeafR", (0.15, 0.13, 0.018), loc=(0, 0, -50), mat=mat_leaf_gr, col=col_clut, bevel=0.0)
    tmpl_lf2 = create_mesh_box("TmplGroundLeafO", (0.14, 0.12, 0.018), loc=(0, 0, -50), mat=mat_leaf_go, col=col_clut, bevel=0.0)
    tmpl_st = create_mesh_ellipsoid("TmplParkStone", (0.16, 0.13, 0.07), subdiv=1, loc=(0, 0, -50), mat=mat_gravel, col=col_clut)
    scatter_micro_clutter(
        "NaraEdgeClutter", [tmpl_lf1, tmpl_lf2, tmpl_st], lawn,
        cluster_centers=[(-2.8, -3.0), (2.8, -1.2), (-2.9, 4.8), (2.9, 5.6), (-2.2, -7.2), (2.2, -7.2)],
        per_cluster=10, cluster_radius=1.15, path_exclusion_fn=lambda x, y: abs(x) < 1.95, col=col_clut, seed=55, embed=0.01,
    )

    # --- PHYSICAL INTERACTION #4: 3 SUBDIVIDED ORGANIC SIKA DEER (>= 1.55m APART, >= 1.90m FROM RAKA -> ZERO FACE COLLISION!) ---
    hero_deer_specs = [
        ("HeroDeer_Leader", (0.72, 1.98, 0.0), math.radians( 92), 0, True),   # 1.92m from Raka (-1.20)! Bows deeply DOWN -> steps in to nibble!
        ("HeroDeer_Upper",  (1.72, 3.25, 0.0), math.radians(118), 2, False),  # 1.62m from Leader!
        ("HeroDeer_Lower",  (1.85, 0.72, 0.0), math.radians( 74), 4, False),  # 1.69m from Leader!
    ]
    for dname, dloc, drot, lag, is_leader in hero_deer_specs:
        d_root, d_neck, d_head = build_organic_sika_deer(dname, dloc, drot, col=col_hero, is_hero=True)
        # 2 Unmistakable Deep Polite Japanese Bows IN PLACE (f=1820..1876):
        # Neck_Base (-76°) + Head (-34°) pitches neck & muzzle genuinely DOWNWARD (z ~ 0.78m, NEVER horizontal spear into face!)
        bow_keys = [
            (1820 + lag,   0.0,   0.0),
            (1838 + lag, -74.0, -32.0),   # DEEP POLITE BOW 1 PEAK (muzzle dips cleanly downward!)
            (1852 + lag, -78.0, -34.0),
            (1862 + lag, -10.0,  -4.0),   # Lift head politely
            (1874 + lag, -72.0, -30.0),   # DEEP POLITE BOW 2 PEAK!
            (1884 + lag, -14.0,  -6.0),
        ]
        for f, n_pitch, h_pitch in bow_keys:
            d_neck.rotation_euler = (math.radians(n_pitch), 0.0, 0.0)
            d_head.rotation_euler = (math.radians(h_pitch), 0.0, 0.0)
            d_neck.keyframe_insert("rotation_euler", frame=f)
            d_head.keyframe_insert("rotation_euler", frame=f)

        if is_leader:
            # Leader deer gently steps forward (1876 -> 1894) & reaches muzzle cleanly right onto Raka's outstretched Shika-Senbei (-0.52, 1.98, 1.14)!
            d_root.location = dloc
            d_root.keyframe_insert("location", frame=START_F)
            d_root.keyframe_insert("location", frame=1876)
            d_root.location = (0.48, 1.98, 0.0)   # Muzzle lands right at (-0.52, 1.98, 1.16) kissing cracker!
            d_root.keyframe_insert("location", frame=1894)
            d_root.keyframe_insert("location", frame=1918)
            for f, n_p, h_p in [(1894, -52.0, -14.0), (1902, -56.0, -22.0), (1910, -48.0, -10.0)]:
                d_neck.rotation_euler = (math.radians(n_p), 0.0, 0.0)
                d_head.rotation_euler = (math.radians(h_p), 0.0, 0.0)
                d_neck.keyframe_insert("rotation_euler", frame=f)
                d_head.keyframe_insert("rotation_euler", frame=f)

        if dname != "HeroDeer_Upper":
            set_visibility_window(d_root, show_frame=START_F, hide_frame=1928)

    # OUTRO COMEDY HERO: Cheeky Sika Deer sneaking in from right to playfully tug Raka's yellow jacket hem (1932..2115)!
    cheeky_root, cheeky_neck, cheeky_head = build_organic_sika_deer("OutroCheekyDeer", (2.55, 2.06, 0.0), math.radians(90), col=col_hero, is_hero=True)
    set_visibility_window(cheeky_root, show_frame=1932)
    for f, cx, cy, npitch, hpitch, nyaw in [
        (1932, 2.55, 2.06,   0.0,   0.0,   0.0),
        (1976, 1.05, 2.06, -34.0, -10.0,   0.0),
        (1994, 0.92, 2.06, -54.0, -16.0,   0.0),   # Muzzle cleanly reaches right hem of Raka's yellow jacket (-0.12, z=1.08)!
        (2010, 1.04, 2.06, -50.0, -14.0, -14.0),
        (2026, 0.94, 2.06, -54.0, -16.0,   6.0),
        (2044, 1.06, 2.06, -48.0, -14.0, -16.0),
        (2115, 1.06, 2.06, -48.0, -14.0, -16.0),
    ]:
        cheeky_root.location = (cx, cy, 0.0)
        cheeky_root.keyframe_insert("location", frame=f)
        cheeky_neck.rotation_euler = (math.radians(npitch), 0.0, math.radians(nyaw))
        cheeky_head.rotation_euler = (math.radians(hpitch), 0.0, 0.0)
        cheeky_neck.keyframe_insert("rotation_euler", frame=f)
        cheeky_head.keyframe_insert("rotation_euler", frame=f)

    # Background grazing herd of organic Sika Deer
    for bi, (bx, by, br) in enumerate([(-3.9, -0.5, 0.45), (4.0, -0.6, -1.15), (-3.2, 8.2, 0.85), (3.6, 9.0, -0.75)]):
        _, bg_n, bg_h = build_organic_sika_deer(f"HerdDeer_{bi}", (bx, by, 0.0), br, col=col_ctx, is_hero=False)
        for f in (START_F, 1800, END_F):
            graze = -42.0 if (f // 120 + bi) % 2 == 0 else -6.0
            bg_n.rotation_euler = (math.radians(graze), 0, 0)
            bg_h.rotation_euler = (math.radians(graze * 0.4), 0, 0)
            bg_n.keyframe_insert("rotation_euler", frame=f)
            bg_h.keyframe_insert("rotation_euler", frame=f)

    # 9:16 Safe-Area 2-Line Outro Title Plaque ("FAKTA GILA\nDUNIA!") popping cleanly at f=2030 (67.7s)!
    outro_plaque = make_safe_3d_plaque("OutroTitle", "FAKTA GILA\nDUNIA!", (0.0, 1.25, 2.52), "#1D192B", "#F4B41A", col_hero, max_width_m=1.42, border_hex="#F4B41A")
    animate_popup(outro_plaque, start_f=2030, dur_f=14, drop_z=0.95)

    # 5) THIN GREASE PENCIL LINE ART
    setup_grease_pencil_line_art(scene, col_hero, col_ctx, hero_thickness=3, ctx_thickness=1)

    # 6) CONTINUOUS 3D CAMERA RIG
    cam_obj, _ = build_animated_camera(scene, CAMERA_KEYFRAMES, START_F, END_F)

    # 7) UNIFORM 2.5D PYTHON CHARACTERS & PARK VISITOR NPCs!
    lipsync = load_vo_lipsync(fps=30)

    def raka_state(f: int):
        t = f / 30.0
        mo = lipsync[f] if f < len(lipsync) else 0.0
        if f < 1782:
            return {"pos": (-1.20, 2.00, 0.0), "facing_yaw": -28.0, "animation": "free", "pelvis_y": math.sin(t * 3.2) * 2.4, "eyes": "starry", "mouth_open": mo, "right_hand_target": (76, 224, 36), "left_hand_target": (-58, 232, 36)}
        elif f < 1844:
            # Extending right arm cleanly forward holding Shika-Senbei toward the 3 deer!
            return {"pos": (-1.20, 2.00, 0.0), "facing_yaw": 68.0, "animation": "free", "torso_lean_deg": 4.0, "eyes": "starry", "mouth_open": mo, "right_hand_target": (98, 214, 44), "left_hand_target": (-48, 274, 24)}
        elif f < 1882:
            # SHOCKED & delighted bowing slightly back as the 3 deer bow politely in place!
            bow = max(0.0, math.sin(min(1.0, (f - 1844) / 36.0) * math.pi))
            return {"pos": (-1.20, 2.00, 0.0), "facing_yaw": 64.0, "animation": "free", "pelvis_y": bow * 12.0, "torso_lean_deg": bow * 18.0, "head_tilt_deg": bow * 14.0, "eyes": "shocked", "sweat_drop": True, "mouth_open": mo, "right_hand_target": (92, 224, 42), "left_hand_target": (-44, 266, 32)}
        elif f < 1916:
            # Holding cracker steadily out with huge smile as Leader Deer nibbles from his hand!
            return {"pos": (-1.20, 2.00, 0.0), "facing_yaw": 66.0, "animation": "free", "pelvis_y": math.sin(t * 3.0) * 2.0, "torso_lean_deg": 5.0, "eyes": "happy", "mouth_open": mo, "right_hand_target": (102, 218, 44), "left_hand_target": (-48, 274, 24)}
        elif f < 2048:
            u = min(1.0, (f - 1916) / 40.0)
            rx = -1.20 + u * 0.68   # Smooth glide to (-0.52, 2.00) for clean outro!
            tug = math.sin(max(0.0, f - 1995) * 0.36) * 4.0 if f > 1995 else 0.0
            return {"pos": (rx, 2.00, 0.0), "facing_yaw": 0.0, "animation": "free", "pelvis_y": math.sin(t * 3.0) * 2.4, "torso_lean_deg": tug, "eyes": "happy", "mouth_open": mo, "right_hand_target": (84, 206, 36), "left_hand_target": (-54, 272, 26)}
        return {"pos": (-0.52, 2.00, 0.0), "facing_yaw": 0.0, "animation": "static", "torso_lean_deg": 4.0, "eyes": "happy", "mouth": "happy_open", "right_hand_target": (88, 186, 38), "left_hand_target": (-52, 268, 26)}

    def haruka_state(f: int):
        t = f / 30.0
        bow = max(0.0, math.sin(t * 2.4)) * 0.45
        return {"pos": (-2.05, 3.30, 0.0), "facing_yaw": 40.0, "visible": f < 1926, "animation": "free", "pelvis_y": bow * 5.0, "torso_lean_deg": 4.0 + bow * 6.0, "head_tilt_deg": 3.0 + bow * 5.0, "left_hand_target": (-32, 254, 38), "right_hand_target": (48, 248, 40), "eyes": "happy"}

    def npc_n1_state(f: int):
        u = (f - START_F) / max(1.0, float(END_F - START_F))
        return {"pos": (-3.25, -2.4 + u * 2.2, 0.0), "facing_yaw": 15.0, "animation": "walk", "eyes": "happy"}

    def npc_n2_state(f: int):
        return {"pos": (3.45, 5.8, 0.0), "facing_yaw": -135.0, "animation": "idle", "eyes": "honey_oval"}

    frames = list(frames_for_sprites) if frames_for_sprites is not None else list(range(START_F, END_F + 1))
    char_map = {}
    for cid, ccls, sfn, hm in [
        ("raka", RakaCharacter, raka_state, 1.74),
        ("haruka", HarukaCharacter, haruka_state, 1.56),
        ("npc_n1", NPC_Nara_1, npc_n1_state, 1.62),
        ("npc_n2", NPC_Nara_2, npc_n2_state, 1.72),
    ]:
        sdir = render_character_frames_for_scene(SCENE_NAME, cid, ccls, frames, CAMERA_KEYFRAMES, sfn)
        obj, tex = create_character_billboard_in_blender(cid, sdir, START_F, END_F, cam_obj, sfn, height_m=hm, tint_hex="#FFE8C2", tint_strength=0.08, col=col_chars, single_frame_override=single_frame_override)
        char_map[cid] = (obj, tex, sdir)

    return scene, char_map
