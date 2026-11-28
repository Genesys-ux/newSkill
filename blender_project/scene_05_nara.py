"""
scene_05_nara.py (v2 Overhaul) — Location 5: Taman Nara, Jepang + Comedy Outro Freeze-Frame
Frames 1542..2115 (51.40s .. 70.50s @ 30fps)
Revisions Applied:
  - Crisp Bright Golden Autumn Afternoon Painterly Sky + 3D Clouds + Light Mist Pass (ZERO muddy brown haze, ZERO cone god rays!)
  - Grease Pencil Line Art Modifier (3-tier hierarchy: Hero bold, Context thin, Clutter/BG none)
  - Organic Multi-Branch Autumn Japanese Maple (Momiji) & Deep Cedar Trees (ZERO blocky cubes!)
  - Organic Sculpted 3D Japanese Sika Deer (tapered torso, sika spots, slender jointed legs, glossy eyes w/ catchlight, cupped ears, blunt antlers & 2-JOINT articulated bowing neck+head!)
  - ZERO BLOCKING & ZERO DEER OVERLAP: Haruka + shika-senbei cart back-left, Raka completely unobstructed front-left holding chunky red-banded round crackers, 3 Hero Sika Deer spaced >=1.15m apart on the right bowing deeply FORWARD (verified right-hand negative X-pitch!) right on "membungkuk sopan"!
  - Active strolling park visitor NPCs, yellow Nara Deer Caution sign, Vermilion Torii gate, 5-story Kofuku-ji pagoda, mossy Ishidoro lanterns, wooden benches & drifting falling maple leaves!
  - Outro Comedy Beat + 9:16 Safe-Area 2-Line Title Plaque ("FAKTA GILA\nDUNIA!", <= 68% frame width -> ZERO letter cropping!) as cheeky deer sneaks in from right to tug Raka's yellow jacket hem!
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
    animate_popup, animate_procedural_wave,
    build_animated_camera,
)
from asset_library import (
    build_stylized_npc, build_stylized_tree, build_organic_sika_deer,
)
from char_bridge import (
    load_vo_lipsync, render_character_frames_for_scene, create_character_billboard_in_blender,
)
from raka_character import RakaCharacter
from haruka_character import HarukaCharacter


SCENE_NAME = "scene_05_nara"
START_F = SCENES[SCENE_NAME]["start"]   # 1542
END_F = SCENES[SCENE_NAME]["end"]       # 2115


# 7+ Continuous Open-Corridor 3D Camera Movements (ZERO deer blocking Raka, 9:16 Safe-Area Outro!):
CAMERA_KEYFRAMES = [
    # 1542..1615: Crisp gliding pan sweeping through Vermilion Shinto Torii into golden autumn Nara Park!
    (1542, (-1.6, -12.4, 2.55), (0.0,  -2.2, 2.35), 24.0, "snap"),
    (1615, ( 0.35, -6.8, 2.15), (0.0,   4.2, 1.85), 25.0, "expo"),
    # 1615..1740: Travel down Ishidoro stone lantern avenue toward Haruka's shika-senbei cart & Raka!
    (1740, (-1.45, -2.55, 1.85), (-0.75, 2.65, 1.38), 26.0, "expo"),
    # 1740..1825: Open wide two-group framing: Raka + chunky senbei LEFT (-0.88), 3 Organic Sika Deer RIGHT (+0.68..+1.55) -> ZERO occlusion!
    (1825, (-0.20, -2.15, 1.65), ( 0.22, 2.05, 1.22), 26.0, "overshoot"),
    # 1825..1905: Hold crisp hero low-angle shot capturing ALL 3 Sika Deer BOWING deeply forward & Raka bowing back!
    (1898, (-0.12, -1.95, 1.55), ( 0.20, 2.05, 1.15), 27.0, "expo"),
    # 1905..1968: Energetic push-in toward Raka's big proud smile ("Dunia kita ternyata jauh lebih ajaib...")
    (1968, (-0.42, -0.78, 1.68), (-0.48, 2.05, 1.48), 31.0, "overshoot"),
    # 1968..2048: Smooth pull-back revealing cheeky deer sneaking in from right to tug Raka's yellow jacket hem + room for 2-line safe title!
    (2048, ( 0.00, -1.55, 1.62), ( 0.00, 2.05, 1.48), 28.0, "overshoot"),
    # 2048..2115: Celebratory freeze-frame hold with crisp safe-area title plaque!
    (2115, ( 0.00, -1.55, 1.62), ( 0.00, 2.05, 1.48), 28.0, "linear"),
]


def _build_ishidoro_lantern(name, loc, col):
    """Authentic Nara Park mossy stone lantern (ishidoro)."""
    mat_stone = make_toon_material("IshidoroStone", "#92968C", tex_type="stone", tex_scale=3.2)
    mat_moss = make_toon_material("IshidoroMoss", "#4D7A42", tex_type="foliage", tex_scale=4.0)
    mat_glow = make_toon_material("LanternWarmGlow", "#FFE492", emit_strength=2.4)
    grp = bpy.data.objects.new(name, None)
    grp.location = loc
    col.objects.link(grp)
    for part in [
        create_mesh_box(f"{name}_base", (0.60, 0.60, 0.24), loc=(0, 0, 0.0), mat=mat_stone, col=col, bevel=0.03),
        create_mesh_cylinder(f"{name}_col", 0.13, 0.88, segments=8, loc=(0, 0, 0.24), mat=mat_stone, col=col),
        create_mesh_box(f"{name}_mid", (0.50, 0.50, 0.18), loc=(0, 0, 1.10), mat=mat_stone, col=col, bevel=0.03),
        create_mesh_box(f"{name}_fire", (0.34, 0.34, 0.34), loc=(0, 0, 1.28), mat=mat_glow, col=col, bevel=0.02),
        create_mesh_cylinder(f"{name}_cap", 0.48, 0.28, segments=6, loc=(0, 0, 1.60), mat=mat_moss, col=col, radius_top=0.10),
        create_mesh_ellipsoid(f"{name}_fin", (0.09, 0.09, 0.11), subdiv=1, loc=(0, 0, 1.92), mat=mat_stone, col=col),
    ]:
        part.parent = grp
    return grp


def build_scene(width=720, height=1280, samples=10, frames_for_sprites=None, single_frame_override=None):
    scene = reset_scene()
    configure_render(scene, width=width, height=height, fps=30, samples=samples, start_frame=START_F, end_frame=END_F)

    col_env = ensure_collection("01_Environment")
    col_hero = ensure_collection("02_HeroProps")
    col_ctx = ensure_collection("03_ContextProps")
    col_clut = ensure_collection("04_MicroClutter")
    col_fx = ensure_collection("05_FX_Living")
    col_chars = ensure_collection("06_Characters")

    # Crisp Bright Golden Autumn Afternoon Painterly Sky + 3D Clouds + Subtle Distance Mist (ZERO muddy brown fog, ZERO cone god rays!)
    setup_painterly_world(
        scene,
        zenith_hex="#4668A4",
        mid_hex="#E69B5C",
        horizon_hex="#FFE2A4",
        cloud_hex="#FFF6DF",
        sun_hex="#FFD27D",
        sun_energy=4.8,
        sun_rot_deg=(72, 14, 152),   # Low golden autumn rim sunlight casting crisp long park shadows!
        fill_hex="#88B0E6",
        fill_energy=1.35,
        mist_start=22.0,
        mist_depth=88.0,
        mist_strength=0.18,
        mist_hex="#F6DCBA",
        add_3d_clouds=True,
        cloud_col=col_env,
    )

    # True Blender 4.2 Grease Pencil Line Art Modifier (3-Tier Hierarchy!)
    setup_grease_pencil_line_art(scene, col_hero, col_ctx, hero_thickness=12, ctx_thickness=6)

    mat_gravel = make_toon_material("NaraGravelPath", "#E3D2B8", tex_type="paving", tex_scale=4.5, tex_contrast=0.16)
    mat_grass = make_toon_material("NaraAutumnLawn", "#768E40", tex_type="foliage", tex_scale=4.5, tex_contrast=0.22)
    mat_torii_r = make_toon_material("ToriiVermilion", "#DE2E22", tex_type="wood", tex_scale=2.2, highlight_boost=0.24)
    mat_torii_b = make_toon_material("ToriiBlackCap", "#201B24", tex_type="wood", tex_scale=2.2)
    mat_wood = make_toon_material("NaraCartWood", "#7D5030", tex_type="wood", tex_scale=2.2)
    mat_umb = make_toon_material("CartUmbrellaCanvas", "#F6EFE2", tex_type="fabric", tex_scale=3.0)
    mat_pagoda = make_toon_material("KofukujiPagoda", "#4A3B3A", tex_type="wood", tex_scale=2.4)
    mat_gold = make_toon_material("NaraGoldFinial", "#F5B82E", tex_type="metal", highlight_boost=0.30)
    mat_senbei = make_toon_material("ShikaSenbei", "#DFA256", tex_type="painted", tex_scale=3.2, highlight_boost=0.20)
    mat_band = make_toon_material("SenbeiRedBand", "#D92B22", tex_type="fabric")
    mat_maple_r = make_toon_material("FallLeafRed", "#DC3C24", tex_type="foliage")
    mat_maple_o = make_toon_material("FallLeafOrange", "#F28024", tex_type="foliage")
    mat_maple_g = make_toon_material("FallLeafGold", "#F5BC2E", tex_type="foliage")

    # 1) Rolling Autumn Park Meadow + Flagstone/Gravel Walkway
    lawn = create_displaced_terrain(
        "NaraParkLawn", 90.0, 90.0, subdiv=36,
        height_fn=lambda x, y: (0.0 if abs(x) < 3.2 else math.sin(x * 0.25) * 0.24 + (abs(x) - 3.2) * 0.04),
        mat=mat_grass, col=col_env,
    )
    lawn.location = (0, 8, -0.04)
    create_mesh_box("NaraGravelWalkway", (5.0, 48.0, 0.08), loc=(0, 6.0, -0.04), mat=mat_gravel, col=col_env, bevel=0.02)

    # Distant 5-Story Kofuku-ji Wooden Pagoda (Iconic Nara Vertical Breaker!)
    pag_grp = bpy.data.objects.new("Kofukuji5StoryPagoda", None)
    pag_grp.location = (-8.2, 27.5, 0.0)
    col_env.objects.link(pag_grp)
    for tier_i in range(5):
        s_t = 1.0 - tier_i * 0.11
        tz = tier_i * 2.35
        b = create_mesh_box(f"PagBody_{tier_i}", (3.4 * s_t, 3.4 * s_t, 1.55), loc=(0, 0, tz), mat=mat_torii_r if tier_i % 2 == 0 else mat_pagoda, col=col_env, bevel=0.04)
        rf = create_mesh_box(f"PagRoof_{tier_i}", (5.5 * s_t, 5.5 * s_t, 0.52), loc=(0, 0, tz + 1.55), mat=mat_pagoda, col=col_env, bevel=0.06)
        b.parent = pag_grp; rf.parent = pag_grp
    sp = create_mesh_cylinder("PagSpire", 0.12, 3.5, segments=8, loc=(0, 0, 11.75), mat=mat_gold, col=col_env, radius_top=0.02)
    sp.parent = pag_grp

    # 2) LAYER 1 HERO PROPS (10%): Vermilion Shinto Torii Gate + Haruka's Shika-Senbei Cart + Prominent Raka Cracker Stack!
    torii = bpy.data.objects.new("HeroToriiGate", None)
    torii.location = (0.0, -7.2, 0.0)
    col_hero.objects.link(torii)
    for sx in (-2.25, 2.25):
        create_mesh_cylinder(f"ToriiCol_{sx}", 0.28, 5.8, segments=12, loc=(sx, 0, 0), mat=mat_torii_r, col=col_hero).parent = torii
        create_mesh_cylinder(f"ToriiBase_{sx}", 0.38, 0.65, segments=12, loc=(sx, 0, 0), mat=mat_torii_b, col=col_hero).parent = torii
    create_mesh_box("ToriiNuki", (5.9, 0.26, 0.34), loc=(0, 0, 4.45), mat=mat_torii_r, col=col_hero, bevel=0.04).parent = torii
    create_mesh_box("ToriiKasagi", (6.9, 0.44, 0.42), loc=(0, 0, 5.55), mat=mat_torii_r, col=col_hero, bevel=0.06).parent = torii
    create_mesh_box("ToriiTopCap", (7.1, 0.48, 0.20), loc=(0, 0, 5.92), mat=mat_torii_b, col=col_hero, bevel=0.04).parent = torii
    create_mesh_box("ToriiPlaque", (0.72, 0.12, 1.05), loc=(0, -0.18, 4.58), mat=mat_torii_b, col=col_hero, bevel=0.03).parent = torii
    animate_popup(torii, start_f=START_F + 2, dur_f=15, drop_z=2.8)

    # Haruka's Authentic Wooden Shika-Senbei Vendor Cart positioned neatly back-left (ZERO crowding!)
    cart = bpy.data.objects.new("HarukaSenbeiCart", None)
    cart.location = (-2.38, 3.65, 0.0)
    cart.rotation_euler = (0, 0, math.radians(-22))
    col_hero.objects.link(cart)
    create_mesh_box("CartBody", (1.68, 0.96, 0.92), loc=(0, 0, 0.22), mat=mat_wood, col=col_hero, bevel=0.04).parent = cart
    create_mesh_box("CartTopCounter", (1.78, 1.06, 0.09), loc=(0, 0, 1.12), mat=mat_wood, col=col_hero, bevel=0.02).parent = cart
    for sx in (-0.88, 0.88):
        create_mesh_cylinder(f"CartWheel_{sx}", 0.34, 0.09, segments=14, loc=(sx, 0, 0.34), rot=(0, math.radians(90), 0), mat=mat_torii_b, col=col_hero, pivot_bottom=False).parent = cart
    create_mesh_cylinder("CartUmbPole", 0.045, 2.40, segments=8, loc=(0, 0, 0.50), mat=mat_wood, col=col_hero).parent = cart
    create_mesh_cylinder("CartUmbrella", 1.42, 0.44, segments=10, loc=(0, 0, 2.60), mat=mat_umb, col=col_hero, radius_top=0.14).parent = cart
    # Stacks of round shika-senbei crackers tied in official red paper bands!
    for si in range(3):
        stk = create_mesh_cylinder(f"SenbeiStack_{si}", 0.14, 0.26, segments=14, loc=(-0.44 + si * 0.44, -0.10, 1.21), mat=mat_senbei, col=col_hero)
        bnd = create_mesh_cylinder(f"SenbeiBand_{si}", 0.146, 0.075, segments=14, loc=(-0.44 + si * 0.44, -0.10, 1.30), mat=mat_band, col=col_hero)
        stk.parent = cart; bnd.parent = cart
    make_safe_3d_plaque("CartPriceSign", "SHIKA SENBEI\n200 YEN", (0.0, -0.54, 0.72), "#F6EFE2", "#261B1A", col_hero, max_width_m=0.88, border_hex="#D92B22").parent = cart

    # Prominent Hero Shika-Senbei Cracker Bundle held right in open air between Raka (-0.88) and the 3 bowing deer (+0.68)!
    hero_senbei = bpy.data.objects.new("RakaHeroSenbei", None)
    hero_senbei.location = (-0.28, 2.08, 1.38)
    col_hero.objects.link(hero_senbei)
    for ci in range(4):
        c_disc = create_mesh_cylinder(f"RakaSenbeiDisc_{ci}", 0.15, 0.036, segments=16, loc=(0, 0, ci * 0.042), mat=mat_senbei, col=col_hero)
        c_disc.parent = hero_senbei
    c_band = create_mesh_cylinder("RakaHeroBand", 0.156, 0.072, segments=16, loc=(0, 0, 0.048), mat=mat_band, col=col_hero)
    c_band.parent = hero_senbei

    hero_senbei.scale = (0.01, 0.01, 0.01); hero_senbei.keyframe_insert("scale", frame=1778)
    hero_senbei.scale = (1.15, 1.15, 1.15); hero_senbei.location = (-0.26, 2.08, 1.46)
    hero_senbei.keyframe_insert("scale", frame=1798); hero_senbei.keyframe_insert("location", frame=1798)
    hero_senbei.location = (-0.20, 2.06, 1.28)
    hero_senbei.keyframe_insert("location", frame=1852)
    hero_senbei.location = (-0.08, 2.05, 1.12)
    hero_senbei.keyframe_insert("location", frame=1895)
    hero_senbei.scale = (0.01, 0.01, 0.01); hero_senbei.keyframe_insert("scale", frame=1912)

    # 3) LAYER 2 STORYTELLING PROPS (30%): Ishidoro Stone Lantern Avenue + Yellow Caution Deer Sign + Organic Maple & Cedar Trees + Benches!
    lanterns = []
    for i in range(8):
        side = -1 if i % 2 == 0 else 1
        ly = -4.2 + (i // 2) * 3.8
        lanterns.append(_build_ishidoro_lantern(f"Ishidoro_{i}", (side * 2.95, ly, 0.0), col_ctx))
    animate_procedural_wave(lanterns, start_f=CUES["taman_nara"] + 10, stagger_f=3, dur_f=14, drop_z=1.1)

    # Authentic Yellow Japanese Nara Deer Warning Sign!
    create_mesh_cylinder("DeerSignPost", 0.05, 1.45, segments=8, loc=(2.75, -2.6, 0.0), mat=mat_torii_b, col=col_ctx)
    make_safe_3d_plaque("DeerCaution", "CAUTION\nDEER!", (2.75, -2.62, 1.55), "#F4C21D", "#1E1822", col_ctx, max_width_m=0.84, border_hex="#1E1822", rot_z=math.radians(16))

    # Lush Multi-Branch Organic Autumn Japanese Maple (Momiji) & Deep Cedar Trees (ZERO blocky trees!)
    maple_palettes = [
        ["#D93824", "#EB5830", "#B5261A"],
        ["#F27E24", "#FA9D38", "#D95B1C"],
        ["#F5BC30", "#F9D04E", "#E09620"],
    ]
    tree_specs = [
        (-5.2, -5.2, 1.15, "maple", 0),
        ( 5.4, -3.8, 1.18, "maple", 1),
        (-5.5,  2.8, 1.22, "maple", 2),
        ( 5.6,  4.2, 1.15, "maple", 0),
        (-4.8, 11.0, 1.25, "maple", 1),
        ( 4.9, 11.8, 1.22, "maple", 2),
        (-1.2, 17.5, 1.35, "pine",  0),
        ( 3.2, 18.2, 1.30, "pine",  0),
    ]
    for idx, (tx, ty, sc, st, pal_i) in enumerate(tree_specs):
        f_hexes = maple_palettes[pal_i] if st == "maple" else ["#265239", "#346A4A", "#1E422E"]
        _, can_g = build_stylized_tree(f"NaraTree_{idx}", (tx, ty, 0.0), sc, "#5C402D", f_hexes, style=st, col=col_ctx, seed=500 + idx)
        for f in range(START_F, END_F + 1, 30):
            can_g.rotation_euler = (math.sin(f * 0.07 + idx) * 0.032, math.cos(f * 0.06 + idx) * 0.032, 0)
            can_g.keyframe_insert("rotation_euler", frame=f)

    # Park Wooden Benches
    for bx, by in [(3.75, 1.6), (-3.95, 6.8)]:
        b_grp = bpy.data.objects.new(f"ParkBench_{bx}", None)
        b_grp.location = (bx, by, 0.0)
        b_grp.rotation_euler = (0, 0, math.radians(-82 if bx > 0 else 82))
        col_ctx.objects.link(b_grp)
        create_mesh_box(f"BenchSeat_{bx}", (1.65, 0.52, 0.09), loc=(0, 0, 0.42), mat=mat_wood, col=col_ctx, bevel=0.02).parent = b_grp
        create_mesh_box(f"BenchBack_{bx}", (1.65, 0.08, 0.42), loc=(0, 0.24, 0.48), rot=(math.radians(-12), 0, 0), mat=mat_wood, col=col_ctx, bevel=0.02).parent = b_grp
        for lx in (-0.68, 0.68):
            create_mesh_box(f"BenchLeg_{bx}_{lx}", (0.10, 0.46, 0.44), loc=(lx, 0, 0.0), mat=mat_torii_b, col=col_ctx, bevel=0.01).parent = b_grp

    # Active Strolling Park Visitor NPCs admiring the autumn park & deer!
    npc_v1 = build_stylized_npc("NaraVisitor_1", (-3.25, -1.8, 0.0), math.radians(-22), "#D95D48", "#2B3242", "#F5E8D0", hair_hex="#1E1822", style="casual", col=col_ctx)
    npc_v2 = build_stylized_npc("NaraVisitor_2", ( 3.45,  5.6, 0.0), math.radians(145), "#3A6B8E", "#383234", "#E6B84C", hair_hex="#2A2024", style="casual", col=col_ctx)
    npc_v3 = build_stylized_npc("NaraVisitor_3", (-2.60,  8.8, 0.0), math.radians(-10), "#4A7A58", "#2D3648", "#F2A04A", hair_hex="#342622", style="casual", col=col_ctx)
    for f in range(START_F, END_F + 1, 24):
        u = (f - START_F) / max(1.0, float(END_F - START_F))
        npc_v1.location = (-3.25, -2.5 + u * 2.2, abs(math.sin(f * 0.22)) * 0.03)
        npc_v1.keyframe_insert("location", frame=f)
        npc_v2.rotation_euler = (0, 0, math.radians(145 + math.sin(f * 0.05) * 18))
        npc_v2.keyframe_insert("rotation_euler", frame=f)
        npc_v3.location = (-2.60 + u * 1.4, 8.8, abs(math.sin(f * 0.20 + 1.0)) * 0.03)
        npc_v3.keyframe_insert("location", frame=f)

    # 4) LAYER 3 MICRO CLUTTER (60%) & LIVING BUSY ENVIRONMENT:
    # Falling autumn maple leaves drifting gently across sunlit air
    leaf_mats = [mat_maple_r, mat_maple_o, mat_maple_g]
    lf_rng = random.Random(505)
    for i in range(36):
        lx, ly = lf_rng.uniform(-4.5, 4.5), lf_rng.uniform(-5.5, 9.0)
        leaf = create_mesh_box(f"FallMapleLeaf_{i:02d}", (0.12, 0.12, 0.015), loc=(lx, ly, 4.6), mat=leaf_mats[i % 3], col=col_fx, bevel=0.0, pivot_bottom=False)
        leaf.visible_shadow = False
        for f in range(START_F, END_F + 1, 34):
            ph = ((f * 0.026 + i * 0.19) % 1.0)
            leaf.location = (lx + math.sin(ph * 6.0 + i) * 0.85, ly - ph * 0.45, 5.2 - ph * 5.0)
            leaf.rotation_euler = (ph * 6.0, ph * 4.5, ph * 5.0)
            leaf.keyframe_insert("location", frame=f)
            leaf.keyframe_insert("rotation_euler", frame=f)

    # Clustered fallen maple leaves & mossy stones along gravel walkway edges
    tmpl_lf1 = create_mesh_box("TmplGroundLeafR", (0.15, 0.13, 0.018), loc=(0, 0, -50), mat=mat_maple_r, col=col_clut, bevel=0.0)
    tmpl_lf2 = create_mesh_box("TmplGroundLeafO", (0.14, 0.12, 0.018), loc=(0, 0, -50), mat=mat_maple_o, col=col_clut, bevel=0.0)
    tmpl_st = create_mesh_ellipsoid("TmplParkStone", (0.16, 0.13, 0.08), subdiv=1, loc=(0, 0, -50), mat=mat_gravel, col=col_clut)
    scatter_micro_clutter(
        "NaraEdgeClutter", [tmpl_lf1, tmpl_lf2, tmpl_st], lawn,
        cluster_centers=[(-2.7, -3.0), (2.7, -1.2), (-2.8, 4.8), (2.8, 5.6)],
        per_cluster=10, cluster_radius=1.15, path_exclusion_fn=lambda x, y: abs(x) < 1.85, col=col_clut, seed=55, embed=0.01,
    )

    # 3 HERO ORGANIC ARTICULATED SIKA DEER ON THE RIGHT (>= 1.15m APART, ZERO BLOCKING OF RAKA!):
    # Verified right-hand rule around +X: NEGATIVE rotation_euler.x pitches +Z neck/head FORWARD & DOWN into a true polite bow!
    hero_deer_specs = [
        ("HeroDeer_Front", (0.68, 2.05, 0.0), math.radians(102), 0),
        ("HeroDeer_Mid",   (1.55, 2.95, 0.0), math.radians(122), 2),
        ("HeroDeer_Low",   (1.22, 0.92, 0.0), math.radians( 80), 4),
    ]
    for dname, dloc, drot, lag in hero_deer_specs:
        d_root, d_neck, d_head = build_organic_sika_deer(dname, dloc, drot, col=col_hero, is_hero=True)
        # 2 Unmistakable Deep Polite Japanese Bows right on "kerupuk khusus" -> "membungkuk sopan" (1832..1902)!
        bow_keys = [
            (1824 + lag,   0.0,   0.0),
            (1844 + lag, -46.0, -28.0),  # BOW 1 PEAK (deep polite forward bow!)
            (1858 + lag, -48.0, -30.0),
            (1870 + lag,  -4.0,  -2.0),  # Lift head up politely
            (1884 + lag, -44.0, -26.0),  # BOW 2 PEAK!
            (1902 + lag,   0.0,   0.0),
        ]
        for f, n_pitch, h_pitch in bow_keys:
            d_neck.rotation_euler = (math.radians(n_pitch), 0.0, 0.0)
            d_head.rotation_euler = (math.radians(h_pitch), 0.0, 0.0)
            d_neck.keyframe_insert("rotation_euler", frame=f)
            d_head.keyframe_insert("rotation_euler", frame=f)

        # Hide HeroDeer_Front & HeroDeer_Low smoothly at f=1928 so OutroCheekyDeer owns the clean outro gag!
        if dname != "HeroDeer_Mid":
            d_root.hide_render = False; d_root.keyframe_insert("hide_render", frame=1924)
            d_root.hide_render = True;  d_root.keyframe_insert("hide_render", frame=1928)

    # OUTRO COMEDY HERO: Organic Cheeky Sika Deer sneaking in from right to playfully tug Raka's yellow jacket hem (1940..2115)!
    cheeky_root, cheeky_neck, cheeky_head = build_organic_sika_deer("OutroCheekyDeer", (2.35, 2.15, 0.0), math.radians(90), col=col_hero, is_hero=True)
    for f, cx, cy, npitch, hpitch, nyaw in [
        (1930, 2.45, 2.15,   0.0,   0.0,   0.0),
        (1976, 0.68, 2.12, -14.0,  -8.0,   0.0),
        (1994, 0.56, 2.12, -26.0, -14.0,   0.0),   # Muzzle reaches Raka's right jacket hem (-0.18) cleanly!
        (2010, 0.68, 2.12, -24.0, -12.0, -14.0),   # TUG 1!
        (2026, 0.58, 2.12, -26.0, -14.0,   6.0),
        (2044, 0.70, 2.12, -22.0, -12.0, -16.0),   # TUG 2 (held on celebratory freeze-frame!)
        (2115, 0.70, 2.12, -22.0, -12.0, -16.0),
    ]:
        cheeky_root.location = (cx, cy, 0.0)
        cheeky_root.keyframe_insert("location", frame=f)
        cheeky_neck.rotation_euler = (math.radians(npitch), 0.0, math.radians(nyaw))
        cheeky_head.rotation_euler = (math.radians(hpitch), 0.0, 0.0)
        cheeky_neck.keyframe_insert("rotation_euler", frame=f)
        cheeky_head.keyframe_insert("rotation_euler", frame=f)

    # Background Roaming Herd of Organic Sika Deer grazing peacefully on park lawn!
    for bi, (bx, by, br) in enumerate([(-3.8, -0.5, 0.45), (3.9, -0.6, -1.15), (-3.1, 7.6, 0.85), (3.5, 8.4, -0.75)]):
        _, bg_n, bg_h = build_organic_sika_deer(f"HerdDeer_{bi}", (bx, by, 0.0), br, col=col_fx, is_hero=False)
        for f in (START_F, 1800, END_F):
            graze = -42.0 if (f // 120 + bi) % 2 == 0 else -6.0
            bg_n.rotation_euler = (math.radians(graze), 0, 0)
            bg_h.rotation_euler = (math.radians(graze * 0.4), 0, 0)
            bg_n.keyframe_insert("rotation_euler", frame=f)
            bg_h.keyframe_insert("rotation_euler", frame=f)

    # 9:16 SAFE-AREA GUARANTEED 2-LINE CELEBRATORY OUTRO TITLE PLAQUE ("FAKTA GILA\nDUNIA!")
    # At D=2.94m, lens=28mm -> visible width = 2.13m -> max_width_m=1.44m = 67.6% width (>16% safe margin each side!)
    outro_plaque = make_safe_3d_plaque(
        "OutroTitle", "FAKTA GILA\nDUNIA!",
        (0.0, 1.25, 2.52), "#1D192B", "#F4B41A", col_hero,
        max_width_m=1.44, border_hex="#F4B41A",
    )
    animate_popup(outro_plaque, start_f=CUES["outro_freeze"] - 6, dur_f=14, drop_z=0.95)

    # 5) CONTINUOUS 3D CAMERA RIG
    cam_obj, _ = build_animated_camera(scene, CAMERA_KEYFRAMES, START_F, END_F)

    # 6) 2.5D HYBRID PYTHON CHARACTERS (Raka unobstructed front-left + Haruka smiling beside her senbei cart!)
    lipsync = load_vo_lipsync(fps=30)

    def raka_state(f: int):
        t = f / 30.0
        mo = lipsync[f] if f < len(lipsync) else 0.0
        if f < 1782:
            # Receiving shika-senbei bundle happily from Haruka
            return {
                "pos": (-0.88, 2.05, 0.0), "facing_yaw": -28.0, "animation": "free",
                "pelvis_y": math.sin(t * 3.2) * 2.4, "eyes": "starry", "mouth_open": mo,
                "right_hand_target": (76, 224, 36), "left_hand_target": (-58, 232, 36),
            }
        elif f < 1842:
            # Holding out prominent round shika-senbei bundle clearly toward the 3 approaching deer!
            return {
                "pos": (-0.88, 2.05, 0.0), "facing_yaw": 34.0, "animation": "free",
                "torso_lean_deg": 4.0, "eyes": "starry", "mouth_open": mo,
                "right_hand_target": (94, 198, 40), "left_hand_target": (-48, 274, 24),
            }
        elif f < 1906:
            # SHOCKED jaw-drop -> frantic polite bow back in sync with the 3 deeply bowing Sika Deer!
            bow = max(0.0, math.sin(min(1.0, (f - 1848) / 50.0) * math.pi))
            return {
                "pos": (-0.88, 2.05, 0.0), "facing_yaw": 30.0, "animation": "free",
                "pelvis_y": bow * 14.0, "torso_lean_deg": bow * 22.0, "head_tilt_deg": bow * 16.0,
                "eyes": "shocked", "sweat_drop": True, "mouth_open": mo,
                "right_hand_target": (46, 266, 36), "left_hand_target": (-44, 266, 36),
            }
        elif f < 2052:
            # Smooth glide to left-center (-0.52) smiling proudly to camera while cheeky deer tugs jacket hem!
            u = min(1.0, (f - 1906) / 42.0)
            rx = -0.88 + u * 0.36
            tug = math.sin(max(0.0, f - 1995) * 0.36) * 4.0 if f > 1995 else 0.0
            return {
                "pos": (rx, 2.05, 0.0), "facing_yaw": 0.0, "animation": "free",
                "pelvis_y": math.sin(t * 3.0) * 2.4, "torso_lean_deg": tug,
                "eyes": "happy", "mouth_open": mo,
                "right_hand_target": (84, 206, 36), "left_hand_target": (-54, 272, 26),
            }
        else:
            # Celebratory Freeze-Frame big smile!
            return {
                "pos": (-0.52, 2.05, 0.0), "facing_yaw": 0.0, "animation": "static",
                "torso_lean_deg": 4.0, "eyes": "happy", "mouth": "happy_open",
                "right_hand_target": (88, 186, 38), "left_hand_target": (-52, 268, 26),
            }

    def haruka_state(f: int):
        t = f / 30.0
        vis = f < 1926
        bow = max(0.0, math.sin(t * 2.4)) * 0.45
        return {
            "pos": (-1.75, 3.15, 0.0),
            "facing_yaw": 36.0,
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

    raka_obj, raka_tex = create_character_billboard_in_blender("Raka", raka_dir, START_F, END_F, cam_obj, raka_state, height_m=1.74, tint_hex="#FFE8C2", tint_strength=0.08, col=col_chars, single_frame_override=single_frame_override)
    haruka_obj, haruka_tex = create_character_billboard_in_blender("Haruka", haruka_dir, START_F, END_F, cam_obj, haruka_state, height_m=1.56, tint_hex="#FFE8C2", tint_strength=0.08, col=col_chars, single_frame_override=single_frame_override)

    return scene, {"raka": (raka_obj, raka_tex, raka_dir), "haruka": (haruka_obj, haruka_tex, haruka_dir)}
