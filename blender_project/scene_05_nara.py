"""
scene_05_nara.py (v4 Real GLB Asset Integration) — Taman Nara, Jepang + Comedy Outro Freeze-Frame
Frames 1542..2115 (51.40s .. 70.50s @ 30fps)
Real GLB Catalog Assets Integrated (apply_cel_shade=True):
  - `deer` & `stag`: REAL RIGGED & ANIMATED 3D Sika Deer & Stag (`Idle_AnimalArmature` -> `Idle_Headlow_AnimalArmature`
    polite bow in place -> `Eating_AnimalArmature` stepping forward to nibble Raka's outstretched Shika-Senbei!)
    + background grazing deer herd + Outro cheeky deer walking in & nibbling Raka's yellow jacket hem!
  - `tree_2`..`tree_6` & `twisted_tree`..`twisted_tree_4`: Instanced Japanese Autumn Maple trees tinted vivid Momiji
    crimson, tangerine & amber gold (0.85..1.15 scale, random Z, raycast grounded)!
  - `pine`..`pine_5`: Instanced towering dark Nara Cedar forest backdrop closing 100% of park horizon!
  - `bench`, `bicycle`, `rock_medium`..`rock_medium_3`, `bush`, `fern`, `grass`, `tall_grass`, `flower_petal`, `pebble_round`, `mushroom`:
    Real park benches, visitor bike, mossy rocks, stepping paths & autumn ground micro-clutter!
  - Keeps verified INTERACTION #4 (3 deer spaced >= 1.55m apart & clear of Raka's face, prominent Shika-Senbei cracker,
    polite bow in place -> nibble cracker, plus 9:16 Safe-Area "FAKTA GILA\nDUNIA!" Outro Title)!
"""

import math
import random
import bpy

from timeline import SCENES, CUES
from style_engine import (
    reset_scene, configure_render, ensure_collection, make_toon_material,
    setup_painterly_world, setup_grease_pencil_line_art,
    create_mesh_box, create_mesh_cylinder, create_mesh_ellipsoid,
    create_displaced_terrain, make_safe_3d_plaque,
    set_visibility_window, animate_popup, animate_procedural_wave,
    build_animated_camera,
)
from asset_loader import import_asset, scatter_asset_instances, set_rig_action_sequence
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
    (1825, (-0.15, -2.55, 1.68), ( 0.18, 2.00, 1.18), 25.0, "overshoot"),
    (1898, (-0.15, -2.40, 1.60), ( 0.15, 2.00, 1.14), 26.0, "expo"),
    (1968, (-0.42, -0.82, 1.68), (-0.50, 2.00, 1.48), 30.0, "overshoot"),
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

    setup_painterly_world(
        scene,
        zenith_hex="#3F609E",
        mid_hex="#E29454",
        horizon_hex="#FFDF9E",
        cloud_hex="#FFF5DC",
        sun_hex="#FFD07A",
        sun_energy=4.8,
        sun_rot_deg=(71, 14, 148),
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

    # 1) ROLLING AUTUMN PARK MEADOW + SMOOTH GRAVEL WALKWAY + PAGODA + 2ND TORII GATE
    lawn = create_displaced_terrain(
        "NaraParkLawn", 96.0, 96.0, subdiv=38,
        height_fn=lambda x, y: (0.0 if abs(x) < 3.2 else math.sin(x * 0.25) * 0.24 + (abs(x) - 3.2) * 0.04) + max(0.0, (y - 22.0) * 0.14),
        mat=mat_grass, col=col_env,
    )
    lawn.location = (0, 8, -0.04)
    create_mesh_box("NaraGravelWalkway", (5.2, 52.0, 0.08), loc=(0, 6.0, -0.04), mat=mat_gravel, col=col_env, bevel=0.02)

    pag_grp = bpy.data.objects.new("Kofukuji5StoryPagoda", None)
    pag_grp.location = (-4.8, 24.5, 0.0)
    col_env.objects.link(pag_grp)
    for tier_i in range(5):
        s_t = 1.0 - tier_i * 0.11
        tz = tier_i * 2.55
        create_mesh_box(f"PagBody_{tier_i}", (3.6 * s_t, 3.6 * s_t, 1.65), loc=(0, 0, tz), mat=mat_torii_r if tier_i % 2 == 0 else mat_pagoda, col=col_env, bevel=0.04).parent = pag_grp
        create_mesh_box(f"PagRoof_{tier_i}", (5.8 * s_t, 5.8 * s_t, 0.54), loc=(0, 0, tz + 1.65), mat=mat_pagoda, col=col_env, bevel=0.06).parent = pag_grp
    create_mesh_cylinder("PagSpire", 0.13, 3.8, segments=8, loc=(0, 0, 12.75), mat=mat_gold, col=col_env, radius_top=0.02).parent = pag_grp

    _build_torii_gate("FarToriiGate", (0.2, 16.5, 0.0), 0.92, col_env, mat_torii_r, mat_torii_b)

    # 2) LAYER 1 HERO PROPS: Main Vermilion Torii + Haruka's Shika-Senbei Cart + Prominent Raka Cracker!
    torii = _build_torii_gate("HeroToriiGate", (0.0, -7.2, 0.0), 1.0, col_hero, mat_torii_r, mat_torii_b)
    animate_popup(torii, start_f=START_F + 2, dur_f=15, drop_z=2.8)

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

    hero_senbei = bpy.data.objects.new("RakaHeroSenbei", None)
    hero_senbei.location = (-0.60, 1.98, 1.12)
    col_hero.objects.link(hero_senbei)
    for ci in range(4):
        create_mesh_cylinder(f"RakaSenbeiDisc_{ci}", 0.14, 0.032, segments=16, loc=(0, 0, ci * 0.036), rot=(math.radians(52), math.radians(-18), 0), mat=mat_senbei, col=col_hero, pivot_bottom=False).parent = hero_senbei
    create_mesh_cylinder("RakaHeroBand", 0.146, 0.068, segments=16, loc=(0, 0, 0.054), rot=(math.radians(52), math.radians(-18), 0), mat=mat_band, col=col_fx, pivot_bottom=False).parent = hero_senbei

    set_visibility_window(hero_senbei, show_frame=1782, hide_frame=1914)
    for f, sloc, ssc in [
        (1782, (-0.75, 2.02, 1.14), 0.25),
        (1798, (-0.58, 1.98, 1.16), 1.15),
        (1852, (-0.58, 1.98, 1.12), 1.15),
        (1894, (-0.50, 1.98, 1.05), 1.15),
        (1910, (-0.46, 1.98, 1.02), 0.35),
    ]:
        hero_senbei.location = sloc
        hero_senbei.scale = (ssc, ssc, ssc)
        hero_senbei.keyframe_insert("location", frame=f)
        hero_senbei.keyframe_insert("scale", frame=f)

    # 3) STORYTELLING PROPS & INSTANCED REAL GLB AUTUMN MAPLE & CEDAR FOREST HORIZON!
    lanterns = []
    for i in range(10):
        side = -1 if i % 2 == 0 else 1
        ly = -4.2 + (i // 2) * 4.2
        lanterns.append(_build_ishidoro_lantern(f"Ishidoro_{i}", (side * 3.05, ly, 0.0), col_ctx))
    animate_procedural_wave(lanterns, start_f=CUES["taman_nara"] + 8, stagger_f=2, dur_f=14, drop_z=1.1)

    create_mesh_cylinder("DeerSignPost", 0.05, 1.45, segments=8, loc=(2.85, -2.6, 0.0), mat=mat_torii_b, col=col_ctx)
    make_safe_3d_plaque("DeerCaution", "CAUTION\nDEER!", (2.85, -2.62, 1.55), "#F4C21D", "#1E1822", col_ctx, max_width_m=0.84, border_hex="#1E1822", rot_z=math.radians(16))

    # REAL GLB Park Benches (`bench`), Parked Bicycle (`bicycle`) & Mossy Park Boulders (`rock_medium`)!
    import_asset("bench", loc=(3.85, 1.6, 0.0), rot_z=math.radians(-82), target_height_m=0.88, col=col_ctx, apply_cel_shade=True, ground_obj=lawn, embed=0.02, name="NaraGLBBench_R")
    import_asset("bench", loc=(-4.05, 6.8, 0.0), rot_z=math.radians(82), target_height_m=0.88, col=col_ctx, apply_cel_shade=True, ground_obj=lawn, embed=0.02, name="NaraGLBBench_L")
    import_asset("bicycle", loc=(-3.65, -4.8, 0.0), rot_z=math.radians(32), target_height_m=1.06, col=col_ctx, apply_cel_shade=True, ground_obj=lawn, embed=0.01, name="NaraVisitorBike")

    # Instanced REAL GLB Autumn Japanese Maple (`tree_2..6`, `twisted_tree..4` tinted Crimson/Tangerine/Gold!) & Nara Cedars (`pine..5`)!
    t_rng = random.Random(510)
    momiji_tints = ["#D93824", "#F27E24", "#F5BC30"]
    maple_keys = ["tree_2", "tree_3", "tree_4", "twisted_tree", "twisted_tree_2", "tree_5"]
    pine_keys = ["pine", "pine_2", "pine_3", "pine_4", "pine_5"]
    tree_specs = [
        (-5.4, -5.2, 6.4, "maple", 0, col_ctx), ( 5.5, -3.8, 6.6, "maple", 1, col_ctx),
        (-5.6,  2.8, 6.8, "maple", 2, col_ctx), ( 5.6,  4.2, 6.5, "maple", 0, col_ctx),
        (-5.0, 11.0, 7.0, "maple", 1, col_ctx), ( 5.0, 11.8, 6.9, "maple", 2, col_ctx),
        # Continuous Dense Autumn Maple & Cedar Forest Backdrop closing 100% of Nara horizon!
        (-10.5, 18.0, 8.2, "maple", 0, col_env), (-5.8, 19.5, 8.4, "pine",  0, col_env),
        (-1.4,  21.5, 8.6, "maple", 1, col_env), ( 2.6, 20.5, 8.8, "pine",  0, col_env),
        ( 6.8,  19.0, 8.2, "maple", 2, col_env), (11.2, 18.5, 8.5, "pine",  0, col_env),
        (-7.8,  27.5, 9.5, "pine",  0, col_env), ( 0.4, 28.5, 9.6, "maple", 0, col_env),
        ( 5.4,  27.0, 9.4, "pine",  0, col_env), (-3.2, 31.0, 9.8, "pine",  0, col_env),
    ]
    for idx, (tx, ty, th, st, pal_i, tcol) in enumerate(tree_specs):
        key = maple_keys[idx % len(maple_keys)] if st == "maple" else pine_keys[idx % len(pine_keys)]
        tint = momiji_tints[pal_i] if st == "maple" else "#235238"
        tr = import_asset(
            key, loc=(tx, ty, 0.0), rot_z=t_rng.uniform(0, math.tau),
            target_height_m=th, scale_mult=t_rng.uniform(0.85, 1.15),
            col=tcol, apply_cel_shade=True,
            tint_hex=tint, tint_strength=0.72 if st == "maple" else 0.32,
            tint_material_filter=["leaves"], ground_obj=lawn, embed=0.10,
            name=f"NaraGLBTree_{idx}",
        )
        for f in range(START_F, END_F + 1, 30):
            tr.rotation_euler = (math.sin(f * 0.07 + idx) * 0.015, math.cos(f * 0.06 + idx) * 0.015, tr.rotation_euler.z)
            tr.keyframe_insert("rotation_euler", frame=f)

    # Instanced REAL GLB Mossy Park Boulders, Bushes, Ferns, Grass, Pebbles & Autumn Petals (random Z + 0.85..1.15 scale!)
    scatter_asset_instances(
        ["rock_medium", "rock_medium_2", "rock_medium_3"], lawn,
        cluster_centers=[(-4.4, -2.5), (4.6, 0.2), (-4.5, 8.5), (4.5, 9.2)],
        per_cluster=2, cluster_radius=1.4, scale_range=(0.85, 1.15), target_height_m=0.85,
        col=col_ctx, apply_cel_shade=True, tint_hex="#6D7A66", tint_strength=0.35,
        seed=512, embed=0.12, name_prefix="NaraBoulder",
    )
    scatter_asset_instances(
        ["bush", "fern", "grass", "tall_grass", "mushroom"], lawn,
        cluster_centers=[(-2.9, -3.0), (2.9, -1.2), (-3.0, 4.8), (3.0, 5.6), (-2.3, -7.2), (2.3, -7.2)],
        per_cluster=5, cluster_radius=1.15, scale_range=(0.85, 1.15), target_height_m=0.42,
        col=col_clut, apply_cel_shade=True, path_exclusion_fn=lambda x, y: abs(x) < 2.05,
        seed=55, embed=0.02, name_prefix="NaraFoliageClut",
    )
    scatter_asset_instances(
        ["pebble_round", "pebble_round_2", "flower_petal"], lawn,
        cluster_centers=[(-2.6, -1.0), (2.6, 0.5), (-2.6, 3.8), (2.6, 4.4)],
        per_cluster=6, cluster_radius=1.05, scale_range=(0.85, 1.15), target_height_m=0.07,
        col=col_clut, apply_cel_shade=True, tint_hex="#E26426", tint_strength=0.45,
        path_exclusion_fn=lambda x, y: abs(x) < 1.95, seed=56, embed=0.01, name_prefix="NaraGroundLeaf",
    )

    # Soft glowing drifting autumn maple leaves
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

    # 4) INTERACTION #4: REAL RIGGED & ANIMATED GLB DEER & STAG (apply_cel_shade=True)!
    # GLB Deer front is -Y -> rot_z = -90° faces LEFT (-X) directly toward Raka (-1.20, 2.00)!
    # Spaced >= 1.60m apart from each other & >= 1.85m from Raka (ZERO clipping, ZERO face collision!)
    hero_deer_specs = [
        ("HeroDeer_Leader", "deer", (0.68, 1.98, 0.0), math.radians(-92),  1.38, 0, True),
        ("HeroDeer_Upper",  "stag", (1.68, 3.25, 0.0), math.radians(-118), 1.54, 2, False),
        ("HeroDeer_Lower",  "deer", (1.82, 0.72, 0.0), math.radians(-68),  1.32, 4, False),
    ]
    for dname, dkey, dloc, drot, dh, lag, is_leader in hero_deer_specs:
        d_root, d_arm, d_acts = import_asset(
            dkey, loc=dloc, rot_z=drot, target_height_m=dh,
            col=col_hero, apply_cel_shade=True, name=dname, keep_armature=True,
        )
        # Seamless NLA animation sequence: Idle -> Polite Head-Low Bow IN PLACE (1822..1876) -> Eating/Nibbling (1876..1924)!
        set_rig_action_sequence(d_arm, d_acts, [
            (START_F, 1822 + lag, "Idle_Animal"),
            (1822 + lag, 1876 + lag, "Idle_Headlow"),
            (1876 + lag, 1926, "Eating" if is_leader else "Idle_2_Animal"),
        ])
        if is_leader:
            # Leader steps gently forward (1876 -> 1894) to nibble Shika-Senbei right from Raka's outstretched hand (-0.50, 1.98)!
            d_root.location = dloc
            d_root.keyframe_insert("location", frame=START_F)
            d_root.keyframe_insert("location", frame=1876)
            d_root.location = (0.20, 1.98, 0.0)
            d_root.keyframe_insert("location", frame=1894)
            d_root.keyframe_insert("location", frame=1924)

        if dname != "HeroDeer_Upper":
            set_visibility_window(d_root, show_frame=START_F, hide_frame=1928)

    # OUTRO COMEDY HERO: Real Rigged GLB Stag walking in from right & cheekily nibbling Raka's yellow jacket hem (1932..2115)!
    cheeky_root, cheeky_arm, cheeky_acts = import_asset(
        "stag", loc=(2.45, 2.06, 0.0), rot_z=math.radians(-90),
        target_height_m=1.48, col=col_hero, apply_cel_shade=True,
        name="OutroCheekyDeer", keep_armature=True,
    )
    set_rig_action_sequence(cheeky_arm, cheeky_acts, [
        (1932, 1990, "Walk_Animal"),
        (1990, 2115, "Eating"),
    ])
    set_visibility_window(cheeky_root, show_frame=1932)
    for f, cx, cy in [(1932, 2.45, 2.06), (1990, 0.72, 2.06), (2044, 0.65, 2.06), (2115, 0.65, 2.06)]:
        cheeky_root.location = (cx, cy, 0.0)
        cheeky_root.keyframe_insert("location", frame=f)

    # Background grazing herd of REAL GLB Sika Deer on park lawn (snapped to lawn via ray_cast!)
    for bi, (bk, bx, by, br, bh) in enumerate([
        ("deer", -3.9, -0.5, 0.45, 1.28), ("stag", 4.0, -0.6, -1.15, 1.44),
        ("deer", -3.2,  8.2, 0.85, 1.30), ("deer", 3.6,  9.0, -0.75, 1.26),
    ]):
        _, bg_arm, bg_acts = import_asset(
            bk, loc=(bx, by, 0.0), rot_z=br, target_height_m=bh,
            col=col_ctx, apply_cel_shade=True, ground_obj=lawn, embed=0.01,
            name=f"HerdGLBDeer_{bi}", keep_armature=True,
        )
        set_rig_action_sequence(bg_arm, bg_acts, [(START_F, END_F, "Eating" if bi % 2 == 0 else "Idle_Headlow")])

    # 9:16 Safe-Area 2-Line Outro Title Plaque ("FAKTA GILA\nDUNIA!")
    outro_plaque = make_safe_3d_plaque("OutroTitle", "FAKTA GILA\nDUNIA!", (0.0, 1.25, 2.52), "#1D192B", "#F4B41A", col_hero, max_width_m=1.42, border_hex="#F4B41A")
    animate_popup(outro_plaque, start_f=2030, dur_f=14, drop_z=0.95)

    # 5) THIN GREASE PENCIL LINE ART
    setup_grease_pencil_line_art(scene, col_hero, col_ctx, hero_thickness=3, ctx_thickness=1)

    # 6) CONTINUOUS 3D CAMERA RIG
    cam_obj, _ = build_animated_camera(scene, CAMERA_KEYFRAMES, START_F, END_F)

    # 7) UNIFORM 2.5D PYTHON CHARACTERS & PARK VISITOR NPCs
    lipsync = load_vo_lipsync(fps=30)

    def raka_state(f: int):
        t = f / 30.0
        mo = lipsync[f] if f < len(lipsync) else 0.0
        if f < 1782:
            return {"pos": (-1.20, 2.00, 0.0), "facing_yaw": -28.0, "animation": "free", "pelvis_y": math.sin(t * 3.2) * 2.4, "eyes": "starry", "mouth_open": mo, "right_hand_target": (76, 224, 36), "left_hand_target": (-58, 232, 36)}
        elif f < 1844:
            return {"pos": (-1.20, 2.00, 0.0), "facing_yaw": 68.0, "animation": "free", "torso_lean_deg": 4.0, "eyes": "starry", "mouth_open": mo, "right_hand_target": (98, 214, 44), "left_hand_target": (-48, 274, 24)}
        elif f < 1882:
            bow = max(0.0, math.sin(min(1.0, (f - 1844) / 36.0) * math.pi))
            return {"pos": (-1.20, 2.00, 0.0), "facing_yaw": 64.0, "animation": "free", "pelvis_y": bow * 12.0, "torso_lean_deg": bow * 18.0, "head_tilt_deg": bow * 14.0, "eyes": "shocked", "sweat_drop": True, "mouth_open": mo, "right_hand_target": (92, 224, 42), "left_hand_target": (-44, 266, 32)}
        elif f < 1916:
            return {"pos": (-1.20, 2.00, 0.0), "facing_yaw": 66.0, "animation": "free", "pelvis_y": math.sin(t * 3.0) * 2.0, "torso_lean_deg": 5.0, "eyes": "happy", "mouth_open": mo, "right_hand_target": (102, 218, 44), "left_hand_target": (-48, 274, 24)}
        elif f < 2048:
            u = min(1.0, (f - 1916) / 40.0)
            rx = -1.20 + u * 0.68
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
