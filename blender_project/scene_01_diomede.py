"""
scene_01_diomede.py — Location 1: Little & Big Diomede, Bering Strait, Alaska
Frames 0..512 (0.00s .. 17.07s @ 30fps)
Real References: Little Diomede steep granite cliff & wooden stilt houses climbing slope,
snowy plank dock, sea ice floes, towering Big Diomede island 3.8km across strait,
International Date Line neon divider, SENIN/SELASA diegetic 3D signs, thermos steam match-cut.
"""

import math
import random
import bpy
import bmesh

from timeline import SCENES, CUES, ease_out_expo, ease_in_out_expo, ease_out_back
from style_engine import (
    reset_scene, configure_render, ensure_collection, make_toon_material,
    add_ink_outline, add_chunky_bevel, setup_painterly_world, add_god_ray_shafts,
    create_mesh_box, create_mesh_cylinder, create_displaced_terrain,
    ground_object_raycast, scatter_micro_clutter,
    animate_popup, animate_assembly, animate_procedural_wave, animate_architectural_buildup,
    build_animated_camera,
)
from char_bridge import (
    load_vo_lipsync, render_character_frames_for_scene, create_character_billboard_in_blender,
)
from raka_character import RakaCharacter
from nuka_character import NukaCharacter


SCENE_NAME = "scene_01_diomede"
START_F = SCENES[SCENE_NAME]["start"]   # 0
END_F = SCENES[SCENE_NAME]["end"]       # 512

# 6+ Continuous 3D Camera Movements with Wide-Angle Parallax, Speed-Ramp & Overshoot
CAMERA_KEYFRAMES = [
    # 0..42: Tight on spinning 3D Holographic Globe shattering into snow (2-Second Hook!)
    (0,   (0.0, -3.4, 2.2),   (0.0,  0.2, 2.1),  28.0, "expo"),
    (44,  (0.1, -2.9, 2.15),  (0.0,  0.2, 2.1),  26.0, "snap"),
    # 44..78: Snappy whip-pan down/right to Raka shivering excitedly on snowy dock
    (78,  (-1.8, -5.2, 2.2),  (-0.3,  0.0, 1.85), 28.0, "overshoot"),
    # 78..150: Speed-ramped emphasis dolly-in to Raka's sparkling eyes ("hari esok!")
    (148, (-0.7, -2.55, 2.15), (-0.45, 0.0, 2.02), 36.0, "expo"),
    # 150..235: Dramatic crane-up & pull-back revealing Little Diomede village & Big Diomede across strait!
    (235, (3.2, -9.8, 5.4),   (-0.2,  8.5, 2.3),  24.0, "expo"),
    # 235..345: Low lateral parallax travel across snowy pier with Raka & Nuka + Big Diomede backdrop
    (345, (-3.8, -7.2, 3.0),  (0.4,  10.0, 2.0),  24.0, "expo"),
    # 345..440: Crane sweep highlighting glowing 3D International Date Line slicing sea + SENIN/SELASA!
    (440, (2.6, -8.4, 4.8),   (0.0,  11.5, 2.4),  25.0, "overshoot"),
    # 440..512: Push-in onto Raka opening steaming thermos -> steam billows straight into lens!
    (488, (-0.9, -3.8, 2.25), (-0.45, 0.0, 1.95), 30.0, "expo"),
    (512, (-0.5, -1.7, 2.05), (-0.45, 0.0, 1.85), 34.0, "snap"),
]


def _make_3d_text_sign(name, text_str, loc, bg_hex, txt_hex, col, scale=0.45):
    """Create a chunky stylized 3D floating diegetic time plaque with extruded text."""
    parent = bpy.data.objects.new(f"SignGroup_{name}", None)
    parent.location = loc
    col.objects.link(parent)

    mat_bg = make_toon_material(f"SignBg_{name}", bg_hex, tex_type="metal", tex_scale=4.0, shadow_factor=0.55)
    mat_txt = make_toon_material(f"SignTxt_{name}", txt_hex, emit_strength=1.9)

    board = create_mesh_box(
        f"SignBoard_{name}", (len(text_str) * scale * 0.62 + 0.6, 0.16, scale * 1.9),
        loc=(0, 0, 0), mat=mat_bg, col=col, bevel=0.05, outline_tier="hero", pivot_bottom=False,
    )
    board.parent = parent

    font_curve = bpy.data.curves.new(type="FONT", name=f"Font_{name}")
    font_curve.body = text_str
    font_curve.align_x = "CENTER"
    font_curve.align_y = "CENTER"
    font_curve.extrude = 0.035
    font_curve.size = scale
    txt_obj = bpy.data.objects.new(f"SignText_{name}", font_curve)
    txt_obj.location = (0, -0.11, 0)
    txt_obj.rotation_euler = (math.radians(90), 0, 0)
    txt_obj.data.materials.append(mat_txt)
    col.objects.link(txt_obj)
    txt_obj.parent = parent
    return parent


def _build_stilt_cabin(name, loc, rot_z, wall_hex, roof_hex, col):
    """Real Little Diomede wooden village cabin perched on cliff stilts (4-stage Architectural Build-up!)."""
    mat_stilt = make_toon_material("DiomedeStiltWood", "#4B3B31", tex_type="wood", tex_scale=5.0)
    mat_wall = make_toon_material(f"DiomedeWall_{wall_hex}", wall_hex, tex_type="wood", tex_scale=6.0)
    mat_roof = make_toon_material(f"DiomedeRoof_{roof_hex}", roof_hex, tex_type="snow", tex_scale=4.0)
    mat_win = make_toon_material("DiomedeWarmWin", "#FFD479", emit_strength=1.8)
    mat_trim = make_toon_material("DiomedeTrim", "#D8DEE6", tex_type="painted")

    px, py, pz = loc
    foundation, walls, roof, facade = [], [], [], []
    # 1) Timber stilts driven into rocky slope
    for sx in (-1.1, 1.1):
        for sy in (-0.85, 0.85):
            st = create_mesh_cylinder(
                f"{name}_stilt_{sx}_{sy}", 0.11, 2.2, segments=8,
                loc=(px + sx, py + sy, pz - 1.7), mat=mat_stilt, col=col, outline_tier="context",
            )
            foundation.append(st)
    deck = create_mesh_box(f"{name}_deck", (2.8, 2.3, 0.2), loc=(px, py, pz + 0.4), mat=mat_stilt, col=col, bevel=0.02, outline_tier="context")
    foundation.append(deck)

    # 2) Weathered timber cabin body
    body = create_mesh_box(f"{name}_body", (2.5, 2.0, 1.85), loc=(px, py, pz + 0.6), mat=mat_wall, col=col, bevel=0.04, outline_tier="context")
    walls.append(body)

    # 3) Snow-laden pitched gable roof + stovepipe chimney
    bm = bmesh.new()
    v0 = bm.verts.new((-1.45, -1.18, 0.0))
    v1 = bm.verts.new(( 1.45, -1.18, 0.0))
    v2 = bm.verts.new(( 1.45,  1.18, 0.0))
    v3 = bm.verts.new((-1.45,  1.18, 0.0))
    v4 = bm.verts.new((-1.45,  0.0,  0.92))
    v5 = bm.verts.new(( 1.45,  0.0,  0.92))
    bm.faces.new((v0, v1, v5, v4))
    bm.faces.new((v2, v3, v4, v5))
    bm.faces.new((v0, v4, v3))
    bm.faces.new((v1, v2, v5))
    bm.faces.new((v0, v3, v2, v1))
    rmesh = bpy.data.meshes.new(f"{name}_roof_m")
    bm.to_mesh(rmesh); bm.free()
    robj = bpy.data.objects.new(f"{name}_roof", rmesh)
    robj.location = (px, py, pz + 2.42)
    robj.data.materials.append(mat_roof)
    col.objects.link(robj)
    add_ink_outline(robj, tier="context")
    roof.append(robj)

    chim = create_mesh_cylinder(f"{name}_chim", 0.12, 0.85, segments=8, loc=(px + 0.7, py + 0.3, pz + 2.8), mat=mat_stilt, col=col, outline_tier="context")
    roof.append(chim)

    # 4) Warm glowing cabin windows & framed door
    for wx in (-0.62, 0.62):
        wf = create_mesh_box(f"{name}_win_{wx}", (0.58, 0.1, 0.56), loc=(px + wx, py - 1.02, pz + 1.35), mat=mat_win, col=col, bevel=0.01, outline_tier="clutter")
        wt = create_mesh_box(f"{name}_wtrim_{wx}", (0.68, 0.06, 0.66), loc=(px + wx, py - 0.99, pz + 1.30), mat=mat_trim, col=col, bevel=0.01, outline_tier="none")
        facade.extend([wf, wt])

    return foundation, walls, roof, facade


def build_scene(width=720, height=1280, samples=12, frames_for_sprites=None, single_frame_override=None):
    scene = reset_scene()
    configure_render(scene, width=width, height=height, fps=30, samples=samples, start_frame=START_F, end_frame=END_F)

    col_env = ensure_collection("01_Environment")
    col_hero = ensure_collection("02_HeroProps")
    col_ctx = ensure_collection("03_ContextProps")
    col_clut = ensure_collection("04_MicroClutter")
    col_fx = ensure_collection("05_FX_Living")
    col_chars = ensure_collection("06_Characters")

    # Cool Arctic daylight overcast + golden low rim sun touching snow peaks!
    setup_painterly_world(
        scene,
        zenith_hex="#234873",
        mid_hex="#5A83AE",
        horizon_hex="#EAC8A2",
        cloud_hex="#EBF2FA",
        sun_hex="#FFD598",
        sun_energy=4.4,
        sun_rot_deg=(74, 8, -42),
        fill_hex="#6898D6",
        fill_energy=1.35,
        fog_density=0.0045,
        fog_hex="#B4CEE4",
    )
    add_god_ray_shafts(col_fx, origin=(-6.0, 22.0, 14.0), direction_deg=(55, 18, -32), count=3, length=26.0, width=2.4, hex_color="#FFE0A6", strength=0.32)

    # Materials (Zero flat surfaces — all procedural hand-painted + toon cel-shaded!)
    mat_sea = make_toon_material("ArcticSea", "#1C3F5E", tex_type="water", tex_scale=8.0, tex_contrast=0.25, shadow_factor=0.35)
    mat_snow = make_toon_material("ArcticSnow", "#E9F1F8", tex_type="snow", tex_scale=6.0, tex_contrast=0.14, shadow_factor=0.55, shadow_blue=0.55)
    mat_ice = make_toon_material("SeaIceFloe", "#CBE3F5", tex_type="stone", tex_scale=5.0, tex_contrast=0.18, shadow_factor=0.50, shadow_blue=0.50)
    mat_rock = make_toon_material("DiomedeGranite", "#485260", tex_type="stone", tex_scale=4.5, tex_contrast=0.28, shadow_factor=0.36, shadow_blue=0.45)
    mat_dock = make_toon_material("DockPlanks", "#6D5441", tex_type="wood", tex_scale=7.0, tex_contrast=0.24, shadow_factor=0.40)
    mat_boat = make_toon_material("SkiffRed", "#B84735", tex_type="wood", tex_scale=5.0)
    mat_drum_b = make_toon_material("FuelDrumBlue", "#2E5E8A", tex_type="metal", tex_scale=6.0)
    mat_drum_r = make_toon_material("FuelDrumRed", "#B83B2E", tex_type="metal", tex_scale=6.0)
    mat_neon = make_toon_material("DateLineNeon", "#26F4FF", emit_strength=3.6)
    mat_holo = make_toon_material("GlobeHolo", "#35E6FF", emit_strength=2.6, alpha=0.82)
    mat_holo_land = make_toon_material("GlobeLand", "#F4B41A", emit_strength=2.2)

    # 1) Bering Strait Sea Plane + Steep Little Diomede Granite Cliff + Towering Big Diomede Island!
    sea = create_displaced_terrain(
        "BeringStraitSea", 160.0, 180.0, subdiv=40,
        height_fn=lambda x, y: math.sin(x * 0.45) * 0.08 + math.cos(y * 0.35) * 0.08,
        mat=mat_sea, col=col_env,
    )
    sea.location = (0, 35, 0)

    # Little Diomede shoreline + steep rocky mountain slope behind dock (left/back-left)
    def _cliff_h(x, y):
        base = max(0.0, (-x - 1.5) * 0.72 + (-y - 1.5) * 0.45)
        n = math.sin(x * 0.6) * math.cos(y * 0.5) * 0.65
        return max(-0.5, base + n) if (x < 3.5 and y < 5.0) else -1.2

    cliff = create_displaced_terrain("LittleDiomedeCliff", 26.0, 22.0, subdiv=32, height_fn=_cliff_h, mat=mat_rock, col=col_env)
    cliff.location = (-8.5, -2.5, 0.0)
    add_ink_outline(cliff, tier="clutter")

    # Snow blankets crowning Little Diomede shoreline slope
    snow_bank = create_displaced_terrain(
        "SnowSlopeCap", 14.0, 12.0, subdiv=24,
        height_fn=lambda x, y: max(0.0, (-x + 2.0) * 0.25) + math.sin(x * 0.9) * 0.14,
        mat=mat_snow, col=col_env,
    )
    snow_bank.location = (-5.5, -1.5, 0.32)

    # Massive Towering Big Diomede Island (Russia) looming 3.8km across strait!
    big_diomede = create_displaced_terrain(
        "BigDiomedeIsland", 48.0, 26.0, subdiv=28,
        height_fn=lambda x, y: max(0.0, (max(0.0, 1.0 - ((x / 20.0) ** 2 + (y / 11.0) ** 2)) ** 0.7) * 13.5 + math.sin(x * 0.35) * 1.1),
        mat=mat_rock, col=col_env,
    )
    big_diomede.location = (2.5, 42.0, -0.3)
    big_cap = create_displaced_terrain(
        "BigDiomedeSnowCap", 40.0, 20.0, subdiv=22,
        height_fn=lambda x, y: max(0.0, (max(0.0, 1.0 - ((x / 17.0) ** 2 + (y / 9.0) ** 2)) ** 0.7) * 13.9 + math.sin(x * 0.35) * 0.9),
        mat=mat_snow, col=col_env,
    )
    big_cap.location = (2.5, 42.0, 0.25)

    # 2) LAYER 1 HERO PROPS (10%): Snowy Wooden Dock + Holographic Shattering Globe + Neon Date Line + SENIN/SELASA Signs!
    dock_z = 0.68
    dock_deck = create_mesh_box("SnowyDockDeck", (6.8, 5.2, 0.28), loc=(0.0, 0.0, dock_z - 0.28), mat=mat_dock, col=col_hero, bevel=0.04, outline_tier="hero")
    # Plank snow cap strips on dock edges (leaves crisp 1.5x navigable center path!)
    create_mesh_box("DockSnowEdgeL", (1.2, 4.9, 0.12), loc=(-2.7, 0.0, dock_z), mat=mat_snow, col=col_hero, bevel=0.04, outline_tier="context")
    create_mesh_box("DockSnowEdgeR", (1.1, 4.9, 0.12), loc=(2.75, 0.0, dock_z), mat=mat_snow, col=col_hero, bevel=0.04, outline_tier="context")
    # Heavy vertical timber dock pilings + mooring bollards + foreground framing signpost!
    for px in (-3.0, -1.5, 0.0, 1.5, 3.0):
        for py in (-2.3, 2.3):
            create_mesh_cylinder(f"DockPile_{px}_{py}", 0.16, 2.1, segments=10, loc=(px, py, -0.85), mat=mat_dock, col=col_hero, outline_tier="hero")
    # Foreground framing snow-capped weathered wooden marker post near left lens edge
    fg_post = create_mesh_cylinder("ForegroundMarkerPost", 0.15, 2.75, segments=10, loc=(-2.95, -2.35, dock_z - 0.1), mat=mat_dock, col=col_hero, outline_tier="hero")
    create_mesh_box("ForegroundSignPlank", (0.95, 0.12, 0.34), loc=(-2.65, -2.35, dock_z + 2.05), rot=(0, 0, math.radians(-12)), mat=mat_snow, col=col_hero, bevel=0.02, outline_tier="hero")

    # 2-Second Hook Hero Prop: Spinning Holographic Globe shattering into snow flakes (Frames 0..76)!
    globe_grp = bpy.data.objects.new("HoloGlobeGroup", None)
    globe_grp.location = (0.0, 0.2, 2.15)
    col_hero.objects.link(globe_grp)
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=0.82, location=(0, 0, 0))
    globe_core = bpy.context.active_object
    globe_core.name = "HoloGlobeCore"
    globe_core.data.materials.append(mat_holo)
    globe_core.parent = globe_grp
    bpy.context.scene.collection.objects.unlink(globe_core)
    col_hero.objects.link(globe_core)
    # Glowing latitude ring + continent shards that burst outward into snowflakes!
    bpy.ops.mesh.primitive_torus_add(major_radius=1.08, minor_radius=0.035, location=(0, 0, 0))
    g_ring = bpy.context.active_object
    g_ring.name = "HoloGlobeRing"
    g_ring.rotation_euler = (math.radians(65), math.radians(22), 0)
    g_ring.data.materials.append(mat_holo_land)
    g_ring.parent = globe_grp
    bpy.context.scene.collection.objects.unlink(g_ring)
    col_hero.objects.link(g_ring)

    # Animate Globe spinning rapidly (0..42), then shrinking out as snow shards explode (42..72)
    for f, rz, sc in [(0, 0.0, 1.0), (38, 4.2, 1.08), (46, 5.4, 0.01), (75, 5.4, 0.001)]:
        globe_grp.rotation_euler = (0, 0, rz)
        globe_grp.scale = (sc, sc, sc)
        globe_grp.keyframe_insert("rotation_euler", frame=f)
        globe_grp.keyframe_insert("scale", frame=f)

    # Shattering snowflake shards bursting out of the globe (frames 38..85)
    rng = random.Random(101)
    for i in range(28):
        shard = create_mesh_box(
            f"GlobeSnowShard_{i:02d}", (0.14, 0.14, 0.04), loc=(0.0, 0.2, 2.15),
            mat=mat_snow if i % 2 == 0 else mat_holo, col=col_fx, bevel=0.01, outline_tier="none", pivot_bottom=False,
        )
        ang = rng.uniform(0, math.tau)
        elev = rng.uniform(-0.6, 0.9)
        dist = rng.uniform(2.5, 6.5)
        shard.scale = (0.01, 0.01, 0.01)
        shard.keyframe_insert("location", frame=38)
        shard.keyframe_insert("scale", frame=38)
        shard.location = (math.cos(ang) * dist, 0.2 + math.sin(ang) * dist * 0.5, 2.15 + elev * 3.0)
        shard.rotation_euler = (rng.uniform(0, 6), rng.uniform(0, 6), rng.uniform(0, 6))
        shard.scale = (1.1, 1.1, 1.1)
        shard.keyframe_insert("location", frame=58)
        shard.keyframe_insert("rotation_euler", frame=58)
        shard.keyframe_insert("scale", frame=58)
        shard.location.z -= 2.2
        shard.scale = (0.01, 0.01, 0.01)
        shard.keyframe_insert("location", frame=90)
        shard.keyframe_insert("scale", frame=90)

    # Hero Prop: Neon Dashed 3D International Date Line slicing Bering Strait (Dynamic Reveal @ 368!)
    dateline_segments = []
    for i in range(14):
        seg = create_mesh_box(
            f"DateLineSeg_{i:02d}", (2.4, 0.28, 0.42),
            loc=(-16.0 + i * 3.0, 19.5, 0.28), mat=mat_neon, col=col_hero, bevel=0.05, outline_tier="none",
        )
        dateline_segments.append(seg)
    animate_procedural_wave(dateline_segments, start_f=CUES["garis_tanggal"] - 12, stagger_f=2, dur_f=14, drop_z=1.2)

    # Hero Diegetic 3D Floating Time Signs ("SENIN 09:00" & "SELASA 06:00")
    sign_senin = _make_3d_text_sign("Senin", "SENIN 09:00", (-2.6, 6.8, 3.6), "#1E3A5F", "#FFE066", col_hero, scale=0.52)
    sign_selasa = _make_3d_text_sign("Selasa", "SELASA 06:00", (3.6, 23.5, 6.4), "#4A1F32", "#4CF4FF", col_hero, scale=0.82)
    animate_popup(sign_senin, start_f=CUES["hari_senin"] - 8, dur_f=16, drop_z=1.5)
    animate_popup(sign_selasa, start_f=CUES["hari_selasa"] - 10, dur_f=16, drop_z=2.0)

    # 3) LAYER 2 STORYTELLING PROPS (30%) — 3+ Clusters (Big-Medium-Small) + Stilt Village!
    # Little Diomede stilt village climbing rocky slope (4-Stage Architectural Build-up!)
    cabin_specs = [
        ("Cabin1", (-6.2,  1.2, 2.2), "#B85C4A", "#DCE6F0"),
        ("Cabin2", (-8.5, -1.8, 4.1), "#4A7396", "#E5EEF7"),
        ("Cabin3", (-5.8, -4.6, 3.0), "#C4974C", "#DCE6F0"),
        ("Cabin4", (-10.2, 2.5, 5.4), "#6B8268", "#E5EEF7"),
    ]
    for idx, (cname, cloc, wc, rc) in enumerate(cabin_specs):
        f_o, w_o, r_o, fa_o = _build_stilt_cabin(cname, cloc, 0.0, wc, rc, col_ctx)
        animate_architectural_buildup(f_o, w_o, r_o, fa_o, start_f=165 + idx * 10, total_dur_f=36)

    # Cluster 1 (Dock Left): Overturned wooden skiff covered in snow + wooden crate + buoy
    skiff = create_mesh_box("OverturnedSkiff", (1.65, 0.85, 0.48), loc=(-2.35, 1.05, dock_z), rot=(0, 0, math.radians(18)), mat=mat_boat, col=col_ctx, bevel=0.14, outline_tier="hero")
    create_mesh_box("SkiffSnowCap", (1.4, 0.68, 0.14), loc=(-2.35, 1.05, dock_z + 0.42), rot=(0, 0, math.radians(18)), mat=mat_snow, col=col_ctx, bevel=0.05, outline_tier="context")
    create_mesh_box("FishCrate", (0.62, 0.48, 0.42), loc=(-2.5, -0.25, dock_z), rot=(0, 0, math.radians(-14)), mat=mat_dock, col=col_ctx, bevel=0.03, outline_tier="context")
    create_mesh_cylinder("OrangeBuoy", 0.22, 0.44, segments=10, loc=(-1.95, 0.35, dock_z), mat=mat_drum_r, col=col_ctx, outline_tier="context")

    # Cluster 2 (Dock Right): Arctic Fuel Drums + Fish Barrel + Pier Lantern Post (Vertical Breaker!)
    create_mesh_cylinder("FuelDrum1", 0.30, 0.88, segments=12, loc=(2.35, 1.15, dock_z), mat=mat_drum_b, col=col_ctx, outline_tier="context")
    create_mesh_cylinder("FuelDrum2", 0.30, 0.88, segments=12, loc=(2.65, 0.45, dock_z), mat=mat_drum_r, col=col_ctx, outline_tier="context")
    create_mesh_cylinder("PierLampPost", 0.09, 3.6, segments=8, loc=(2.85, 2.0, dock_z), mat=mat_rock, col=col_ctx, outline_tier="context")
    mat_lamp = make_toon_material("ArcticLampGlow", "#FFE090", emit_strength=3.2)
    create_mesh_box("PierLampHead", (0.34, 0.34, 0.42), loc=(2.85, 2.0, dock_z + 3.45), mat=mat_lamp, col=col_ctx, bevel=0.04, outline_tier="context")

    # 4) LAYER 3 MICRO CLUTTER (60%) & LIVING BUSY ENVIRONMENT!
    # Floating drifting Sea Ice Floes (bobbing & drifting continuously!)
    floe_rng = random.Random(303)
    for i in range(26):
        fx = floe_rng.uniform(-22.0, 22.0)
        fy = floe_rng.uniform(4.5, 34.0)
        rad = floe_rng.uniform(0.9, 3.4)
        floe = create_mesh_cylinder(
            f"SeaIceFloe_{i:02d}", rad, floe_rng.uniform(0.18, 0.38), segments=7,
            loc=(fx, fy, -0.04), rot=(0, 0, floe_rng.uniform(0, math.tau)),
            mat=mat_ice if i % 3 else mat_snow, col=col_clut, outline_tier="clutter",
        )
        # Gentle animated drift & Arctic swell bob
        for f in (0, 256, 512):
            floe.location.x = fx + (f / 512.0) * floe_rng.uniform(0.8, 2.2)
            floe.location.z = -0.04 + math.sin(f * 0.04 + i) * 0.06
            floe.keyframe_insert("location", frame=f)

    # Clustered snow rocks & frost chunks on dock edges (Collection Instancing!)
    tmpl_rock = create_mesh_box("TmplIceChunk", (0.28, 0.24, 0.16), loc=(0, 0, -50), mat=mat_snow, col=col_clut, bevel=0.06, outline_tier="clutter")
    tmpl_rock2 = create_mesh_box("TmplGranitePebble", (0.22, 0.20, 0.14), loc=(0, 0, -50), mat=mat_rock, col=col_clut, bevel=0.05, outline_tier="none")
    scatter_micro_clutter(
        "DockClutter", [tmpl_rock, tmpl_rock2], dock_deck,
        cluster_centers=[(-2.5, 1.5), (-2.4, -1.2), (2.4, 1.4), (2.4, -1.4)],
        per_cluster=7, cluster_radius=0.85,
        path_exclusion_fn=lambda x, y: abs(x) < 1.35,  # >1.5x character shoulder clearance!
        col=col_clut, seed=11, embed=0.02,
    )

    # Animated Arctic Snowfall Particles sweeping diagonally
    s_rng = random.Random(707)
    for i in range(42):
        sx = s_rng.uniform(-5.5, 5.5)
        sy = s_rng.uniform(-4.0, 9.0)
        sz = s_rng.uniform(1.0, 7.5)
        flake = create_mesh_box(f"SnowFlake_{i:02d}", (0.055, 0.055, 0.055), loc=(sx, sy, sz), mat=mat_snow, col=col_fx, bevel=0.01, outline_tier="none", pivot_bottom=False)
        flake.visible_shadow = False
        for f in (0, 170, 340, 512):
            phase = ((f * 0.06 + i * 0.37) % 1.0)
            flake.location = (sx + phase * 2.4, sy - phase * 0.6, 7.0 - phase * 6.5)
            flake.keyframe_insert("location", frame=f)

    # Living Background NPCs: Distant Inuit villagers walking slope + bobbing offshore skiff
    mat_npc1 = make_toon_material("ArcticNPC1", "#2B4C72", tex_type="fabric")
    mat_npc2 = make_toon_material("ArcticNPC2", "#8C3B32", tex_type="fabric")
    for idx, (nx, ny, nz, nmat) in enumerate([(-4.6, 2.2, 2.2, mat_npc1), (-5.2, -0.5, 2.5, mat_npc2)]):
        npc = create_mesh_cylinder(f"VillageNPC_{idx}", 0.24, 1.45, segments=8, loc=(nx, ny, nz), mat=nmat, col=col_fx, outline_tier="clutter")
        for f in (0, 256, 512):
            npc.location.y = ny + math.sin(f * 0.02 + idx) * 1.4
            npc.keyframe_insert("location", frame=f)

    # Match-Cut Thermos Steam Cloud (Frames 488..512): expands & morphs white -> desert red dust!
    mat_steam = make_toon_material("ThermosSteamMat", "#F5F8FC", tex_type="snow", emit_strength=1.15, alpha=0.92)
    steam_puffs = []
    for i in range(10):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=0.45, location=(-0.45 + (i - 5) * 0.18, -0.8 - (i % 3) * 0.2, 1.85 + (i % 2) * 0.25))
        puff = bpy.context.active_object
        puff.name = f"SteamPuff_{i:02d}"
        puff.data.materials.append(mat_steam)
        puff.visible_shadow = False
        bpy.context.scene.collection.objects.unlink(puff)
        col_fx.objects.link(puff)
        puff.scale = (0.001, 0.001, 0.001)
        puff.keyframe_insert("scale", frame=488)
        puff.scale = (2.8, 2.8, 2.8)
        puff.keyframe_insert("scale", frame=512)
        steam_puffs.append(puff)

    # 5) CONTINUOUS 3D CAMERA RIG
    cam_obj, _ = build_animated_camera(scene, CAMERA_KEYFRAMES, START_F, END_F)

    # 6) 2.5D HYBRID PYTHON CHARACTERS (Raka & Nuka — Ground-Snapped on Dock Z=0.68m!)
    lipsync = load_vo_lipsync(fps=30)

    def raka_state(f: int):
        t = f / 30.0
        mo = lipsync[f] if f < len(lipsync) else 0.0
        shiver = math.sin(t * 24.0) * 1.4 if f < 155 else 0.0
        if f < 75:
            return {"pos": (-0.45, 0.0, dock_z), "facing_yaw": 8.0, "animation": "free", "torso_lean_deg": 4.0 + shiver, "eyes": "starry", "mouth_open": mo, "right_hand_target": (85, 200, 36), "left_hand_target": (-52, 262, 28)}
        elif f < 165:
            return {"pos": (-0.45, 0.0, dock_z), "facing_yaw": 5.0, "animation": "free", "torso_lean_deg": 5.5 + shiver * 0.5, "head_tilt_deg": -4.0, "eyes": "starry", "mouth_open": mo, "right_hand_target": (96, 198, 38), "left_hand_target": (-55, 254, 30)}
        elif f < 475:
            return {"pos": (-0.55, 0.15, dock_z), "facing_yaw": 12.0, "animation": "free", "pelvis_y": math.sin(t * 3.5) * 3.0, "torso_lean_deg": 3.0, "mouth_open": mo, "right_hand_target": (90 + math.sin(t * 4.0) * 8, 204, 36), "left_hand_target": (-52, 266, 26)}
        else:
            # Opening steaming hot thermos!
            u = min(1.0, (f - 475) / 28.0)
            return {"pos": (-0.48, 0.05, dock_z), "facing_yaw": 4.0, "animation": "free", "torso_lean_deg": 4.0, "eyes": "happy", "mouth_open": mo, "right_hand_target": (42, 232 - u * 26, 44), "left_hand_target": (-28, 238, 44)}

    def nuka_state(f: int):
        t = f / 30.0
        vis = f >= 165
        if f < 310:
            # Holding binoculars inspecting Big Diomede across strait
            return {"pos": (0.85, 0.45, dock_z), "facing_yaw": -18.0, "visible": vis, "animation": "free", "pelvis_y": math.sin(t * 2.6) * 2.5, "right_hand_target": (32, 168, 44), "left_hand_target": (-28, 172, 44), "eyes": "focused"}
        elif f < 435:
            # Waving enthusiastically across strait to Big Diomede!
            return {"pos": (0.85, 0.45, dock_z), "facing_yaw": -14.0, "visible": vis, "animation": "free", "pelvis_y": math.sin(t * 3.2) * 3.0, "right_hand_target": (88 + math.sin(t * 9.5) * 14, 166, 32), "left_hand_target": (-48, 282, 24), "eyes": "happy"}
        else:
            # Warmly reaching over to pat Raka's shoulder
            return {"pos": (0.55, 0.30, dock_z), "facing_yaw": -22.0, "visible": vis, "animation": "free", "pelvis_y": math.sin(t * 2.8) * 2.5, "left_hand_target": (-82, 224 + math.sin(t * 10.0) * 6, 36), "right_hand_target": (54, 282, 24), "eyes": "happy"}

    frames = list(frames_for_sprites) if frames_for_sprites is not None else list(range(START_F, END_F + 1))
    raka_dir = render_character_frames_for_scene(SCENE_NAME, "raka", RakaCharacter, frames, CAMERA_KEYFRAMES, raka_state)
    nuka_dir = render_character_frames_for_scene(SCENE_NAME, "nuka", NukaCharacter, frames, CAMERA_KEYFRAMES, nuka_state)

    raka_obj, raka_tex = create_character_billboard_in_blender("Raka", raka_dir, START_F, END_F, cam_obj, raka_state, height_m=1.74, tint_hex="#D6ECFF", tint_strength=0.10, col=col_chars, single_frame_override=single_frame_override)
    nuka_obj, nuka_tex = create_character_billboard_in_blender("Nuka", nuka_dir, START_F, END_F, cam_obj, nuka_state, height_m=1.78, tint_hex="#D6ECFF", tint_strength=0.10, col=col_chars, single_frame_override=single_frame_override)

    return scene, {"raka": (raka_obj, raka_tex, raka_dir), "nuka": (nuka_obj, nuka_tex, nuka_dir)}
