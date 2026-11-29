"""
scene_03_thimphu.py (v4 Real GLB Asset Integration) — Persimpangan Norzin Lam, Thimphu, Bhutan
Frames 862..1202 (28.73s .. 40.07s @ 30fps)
Real GLB Catalog Assets Integrated (apply_cel_shade=True):
  - `traffic_light`: REAL 3D Traffic Light for the comedy "dicopot!" beat!
  - `car`, `car_2`, `suv`, `pickup_truck`, `van`, `bus`: 6 REAL multi-type 3D vehicles synced to Tashi's left/right gloved hands!
  - `pine`, `pine_2`, `pine_3`, `pine_4`, `pine_5`: Instanced real Himalayan pine trees (0.85..1.15 scale, random Z)!
  - `flower_pot`, `flower_pot_2`, `planter_bushes`, `bench`, `trash_can`, `fire_hydrant`, `manhole_cover`: Real street furniture & planters!
  - `big_building`, `brown_building`, `building_green`, `building_red`, `building_red_corner`: Outer city skyline ring behind our Bhutanese Rabsel buildings!
  - `grass`, `pebble_round`: Instanced sidewalk & curb micro-clutter!
  - Keeps verified INTERACTION #2 (Visible Tashi conducting 2-lane traffic STOP/GO inside open octagonal pavilion!) + uniform 2.5D Bhutanese Gho/Kira NPCs!
"""

import math
import random
import bpy

from timeline import SCENES, CUES
from style_engine import (
    reset_scene, configure_render, ensure_collection, make_toon_material,
    setup_painterly_world, setup_grease_pencil_line_art,
    create_mesh_box, create_mesh_cylinder,
    set_visibility_window,
    animate_procedural_wave, animate_architectural_buildup,
    build_animated_camera,
)
from asset_library import build_sculpted_mountain_range
from asset_loader import import_asset, scatter_asset_instances
from char_bridge import (
    load_vo_lipsync, render_character_frames_for_scene, create_character_billboard_in_blender,
)
from raka_character import RakaCharacter
from tashi_character import TashiCharacter
from npc_25d_factory import NPC_Bhutan_Gho1, NPC_Bhutan_Kira1, NPC_Bhutan_Gho2


SCENE_NAME = "scene_03_thimphu"
START_F = SCENES[SCENE_NAME]["start"]   # 862
END_F = SCENES[SCENE_NAME]["end"]       # 1202


def _build_camera_keyframes():
    kfs = [
        (862,  (0.0,  -10.2, 3.6),  (0.0,  0.0, 2.0),  25.0, "snap"),
        (930,  (-4.1,  -7.6, 2.8),  (-3.6, -2.5, 2.4), 29.0, "overshoot"),
        (1015, (-3.4,  -7.2, 3.1),  (-3.6, -2.5, 3.1), 27.0, "expo"),
    ]
    orbit_steps = 8
    f_orb_start, f_orb_end = 1038, 1160
    for i in range(orbit_steps + 1):
        u = i / float(orbit_steps)
        ang = math.radians(-105.0 + u * 295.0)
        r = 6.2 - math.sin(u * math.pi) * 1.15
        z = 2.08 + math.sin(u * math.tau) * 0.22
        f = int(round(f_orb_start + u * (f_orb_end - f_orb_start)))
        kfs.append((f, (math.cos(ang) * r, math.sin(ang) * r, z), (0.0, 0.0, 1.78), 26.0, "linear"))
    kfs.append((1182, (4.8, -5.6, 2.15), (4.7, -1.6, 1.60), 30.0, "overshoot"))
    kfs.append((1202, (0.35, -3.5, 1.98), (0.0, 0.0, 1.85), 29.0, "snap"))
    return kfs


CAMERA_KEYFRAMES = _build_camera_keyframes()


def _build_bhutan_building(name, loc, rot_z, col, wall_hex="#F4EDE0", height_scale=1.0):
    mat_stucco = make_toon_material(f"BhutanStucco_{wall_hex}", wall_hex, tex_type="painted", tex_scale=2.2, tex_contrast=0.08, shadow_factor=0.36)
    mat_stone = make_toon_material("BhutanFoundStone", "#7D756D", tex_type="stone", tex_scale=2.6, shadow_factor=0.30)
    mat_red = make_toon_material("BhutanKhemarRed", "#A82820", tex_type="wood", tex_scale=2.2, shadow_factor=0.28)
    mat_gold = make_toon_material("BhutanGoldTrim", "#F0B22A", tex_type="painted", tex_contrast=0.06, highlight_boost=0.28)
    mat_teal = make_toon_material("BhutanRabselTeal", "#297D7B", tex_type="painted", tex_contrast=0.08)
    mat_roof = make_toon_material("BhutanRoofSlate", "#2B5B4B", tex_type="painted", tex_contrast=0.08, shadow_factor=0.28)
    mat_glass = make_toon_material("BhutanWinGlass", "#3C7AA6", tex_type="painted", tex_contrast=0.04, highlight_boost=0.34)
    mat_wood = make_toon_material("BhutanDoorWood", "#5A3824", tex_type="wood")

    parent = bpy.data.objects.new(f"Bldg_{name}", None)
    parent.location = loc
    parent.rotation_euler = (0, 0, rot_z)
    parent.scale = (1.0, 1.0, height_scale)
    col.objects.link(parent)

    base = create_mesh_box(f"{name}_base", (6.8, 4.6, 0.72), loc=(0, 0, 0), mat=mat_stone, col=col, bevel=0.04); base.parent = parent
    plinth = create_mesh_box(f"{name}_plinth", (6.5, 4.35, 0.25), loc=(0, 0, 0.68), mat=mat_red, col=col, bevel=0.02); plinth.parent = parent
    body = create_mesh_box(f"{name}_body", (6.3, 4.1, 6.4), loc=(0, 0, 0.85), mat=mat_stucco, col=col, bevel=0.05); body.parent = parent
    band = create_mesh_box(f"{name}_khemar", (6.55, 4.35, 0.66), loc=(0, 0, 6.55), mat=mat_red, col=col, bevel=0.03); band.parent = parent
    gband = create_mesh_box(f"{name}_gtrim", (6.65, 4.42, 0.18), loc=(0, 0, 6.45), mat=mat_gold, col=col, bevel=0.02); gband.parent = parent
    r1 = create_mesh_box(f"{name}_rf1", (7.6, 5.4, 0.34), loc=(0, 0, 7.35), mat=mat_roof, col=col, bevel=0.06); r1.parent = parent
    r2 = create_mesh_box(f"{name}_rf2", (5.4, 3.8, 0.56), loc=(0, 0, 7.78), mat=mat_roof, col=col, bevel=0.06); r2.parent = parent
    fin = create_mesh_cylinder(f"{name}_fin", 0.14, 0.68, segments=8, loc=(0, 0, 8.32), mat=mat_gold, col=col, radius_top=0.03); fin.parent = parent
    create_mesh_box(f"{name}_dfr", (1.35, 0.18, 1.95), loc=(0, -2.06, 0.85), mat=mat_red, col=col, bevel=0.02).parent = parent
    create_mesh_box(f"{name}_door", (1.06, 0.12, 1.78), loc=(0, -2.10, 0.85), mat=mat_wood, col=col, bevel=0.02).parent = parent
    create_mesh_box(f"{name}_awn", (2.15, 0.72, 0.14), loc=(0, -2.35, 2.72), rot=(math.radians(22), 0, 0), mat=mat_teal, col=col, bevel=0.02).parent = parent

    for f_idx, floor_z in enumerate((1.55, 3.35, 4.95)):
        if f_idx >= 1:
            create_mesh_box(f"{name}_rabsel_{f_idx}", (5.2, 0.44, 1.18), loc=(0, -2.12, floor_z - 0.05), mat=mat_red if f_idx == 2 else mat_teal, col=col, bevel=0.03).parent = parent
        for wx in (-1.85, 0.0, 1.85):
            if f_idx == 0 and wx == 0.0:
                continue
            y_win = -2.30 if f_idx >= 1 else -2.06
            create_mesh_box(f"{name}_wf_{f_idx}_{wx}", (1.08, 0.18, 1.08), loc=(wx, y_win, floor_z), mat=mat_teal if f_idx == 1 else mat_red, col=col, bevel=0.02).parent = parent
            create_mesh_box(f"{name}_wc_{f_idx}_{wx}", (1.36, 0.28, 0.24), loc=(wx, y_win - 0.05, floor_z + 1.05), mat=mat_gold, col=col, bevel=0.02).parent = parent
            create_mesh_box(f"{name}_wg_{f_idx}_{wx}", (0.76, 0.09, 0.76), loc=(wx, y_win - 0.06, floor_z + 0.14), mat=mat_glass, col=col, bevel=0.01).parent = parent
    return parent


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
        zenith_hex="#1452A4",
        mid_hex="#4A9AE0",
        horizon_hex="#D6EEFF",
        cloud_hex="#FFFFFF",
        sun_hex="#FFF4D4",
        sun_energy=4.6,
        sun_rot_deg=(67, 14, -36),
        fill_hex="#6AAAE8",
        fill_energy=0.34,
        ambient_hex="#5A88C4",
        ambient_strength=0.20,
        mist_start=20.0,
        mist_depth=78.0,
        mist_strength=0.28,
        mist_hex="#CBE3F8",
        add_3d_clouds=True,
        cloud_col=col_env,
    )

    mat_asphalt = make_toon_material("NorzinAsphaltClean", "#39404E", tex_type="painted", tex_scale=2.0, tex_contrast=0.06, shadow_factor=0.30, shadow_blue=0.52, ao_strength=0.28)
    mat_curb = make_toon_material("StoneCurb", "#DDD6C8", tex_type="stone", tex_scale=2.6, tex_contrast=0.12, shadow_factor=0.38)
    mat_line = make_toon_material("RoadStripe", "#F8F7F2", tex_type="painted", tex_contrast=0.03)
    mat_booth_r = make_toon_material("BoothRedWood", "#B8281E", tex_type="wood", tex_scale=2.2, shadow_factor=0.28)
    mat_booth_w = make_toon_material("BoothWhitePanel", "#F8F4EA", tex_type="painted", tex_contrast=0.04, shadow_factor=0.40)
    mat_booth_g = make_toon_material("BoothGold", "#F2B22A", tex_type="metal", highlight_boost=0.32)
    mat_booth_t = make_toon_material("BoothTealCarve", "#28807E", tex_type="painted", tex_contrast=0.08)
    mat_lamp_m = make_toon_material("BhutanLampIron", "#262B34", tex_type="metal")
    mat_lamp_g = make_toon_material("BhutanLampGlow", "#FFE8A4", emit_strength=2.2)
    mat_tl_r = make_toon_material("TLRedX", "#FF3328", emit_strength=3.0)

    # 1) CLEAN NORZIN LAM ROUNDABOUT + WHITE STOP LINES + 360° HIMALAYAN MOUNTAINS
    road = create_mesh_cylinder("RoundaboutAsphalt", 15.0, 0.20, segments=48, loc=(0, 0, -0.20), mat=mat_asphalt, col=col_env)
    for i in range(24):
        ang = (i / 24.0) * math.tau
        create_mesh_box(f"SidewalkSeg_{i}", (3.4, 3.2, 0.22), loc=(math.cos(ang) * 10.2, math.sin(ang) * 10.2, 0.0), rot=(0, 0, ang + math.pi * 0.5), mat=mat_curb, col=col_env, bevel=0.03)
        create_mesh_box(f"RoadDash_{i}", (0.88, 0.15, 0.02), loc=(math.cos(ang) * 5.3, math.sin(ang) * 5.3, 0.006), rot=(0, 0, ang + math.pi * 0.5), mat=mat_line, col=col_env, bevel=0.0)

    for ang_d in (0, 90, 180, 270):
        a = math.radians(ang_d)
        create_mesh_box(f"StopLineA_{ang_d}", (0.28, 2.2, 0.02), loc=(math.cos(a) * 4.4, math.sin(a) * 4.4, 0.008), rot=(0, 0, a + math.pi * 0.5), mat=mat_line, col=col_env, bevel=0.0)
        create_mesh_box(f"StopLineB_{ang_d}", (0.28, 2.2, 0.02), loc=(math.cos(a) * 6.3, math.sin(a) * 6.3, 0.008), rot=(0, 0, a + math.pi * 0.5), mat=mat_line, col=col_env, bevel=0.0)

    for idx in range(8):
        a = math.radians(idx * 45.0)
        dist = 46.0 + (idx % 2) * 6.0
        mh = 26.0 + (idx % 3) * 4.0
        build_sculpted_mountain_range(f"HimalayaRidge_{idx}", (math.sin(a) * dist, math.cos(a) * dist, -0.5), 48.0, 24.0, mh, "#345E50", "#22463A", seed=60 + idx, col=col_env, cap_ratio=0.35)

    # 2) LAYER 1 HERO PROP: AUTHENTIC OPEN NORZIN LAM OCTAGONAL TRAFFIC PAVILION (TASHI STANDS INSIDE!)
    booth_z = 0.52
    booth_fnd, booth_walls, booth_roof, booth_fac = [], [], [], []
    booth_fnd.append(create_mesh_cylinder("BoothStep1", 1.88, 0.26, segments=8, loc=(0, 0, 0.0), mat=mat_curb, col=col_hero, smooth=False))
    booth_fnd.append(create_mesh_cylinder("BoothStep2", 1.54, 0.26, segments=8, loc=(0, 0, 0.26), mat=mat_booth_r, col=col_hero, smooth=False))
    booth_walls.append(create_mesh_cylinder("BoothBalustrade", 1.24, 0.60, segments=8, loc=(0, 0, booth_z), mat=mat_booth_w, col=col_hero, smooth=False))
    booth_walls.append(create_mesh_cylinder("BoothRailRed", 1.32, 0.11, segments=8, loc=(0, 0, booth_z + 0.56), mat=mat_booth_r, col=col_hero, smooth=False))
    booth_walls.append(create_mesh_cylinder("BoothCarveTeal", 1.27, 0.12, segments=8, loc=(0, 0, booth_z + 0.24), mat=mat_booth_t, col=col_hero, smooth=False))
    for i in range(8):
        ang = (i / 8.0) * math.tau + math.pi / 8.0
        booth_walls.append(create_mesh_cylinder(f"BoothCol_{i}", 0.052, 2.38, segments=8, loc=(math.cos(ang) * 1.18, math.sin(ang) * 1.18, booth_z + 0.64), mat=mat_booth_r, col=col_hero))
    booth_roof.append(create_mesh_cylinder("BoothRoofEave", 2.12, 0.36, segments=8, loc=(0, 0, booth_z + 3.00), mat=mat_booth_r, col=col_hero, radius_top=1.22, smooth=False))
    booth_roof.append(create_mesh_cylinder("BoothRoofTier2", 1.34, 0.52, segments=8, loc=(0, 0, booth_z + 3.40), mat=mat_booth_g, col=col_hero, radius_top=0.22, smooth=False))
    booth_roof.append(create_mesh_cylinder("BoothFinial", 0.13, 0.56, segments=8, loc=(0, 0, booth_z + 3.90), mat=mat_booth_g, col=col_hero, radius_top=0.02))
    for i in range(8):
        ang = (i / 8.0) * math.tau
        booth_fac.append(create_mesh_box(f"BoothBracket_{i}", (0.24, 0.32, 0.22), loc=(math.cos(ang) * 1.48, math.sin(ang) * 1.48, booth_z + 2.88), rot=(0, 0, ang), mat=mat_booth_g, col=col_hero, bevel=0.03))
    animate_architectural_buildup(booth_fnd, booth_walls, booth_roof, booth_fac, start_f=1004, total_dur_f=28)

    # REAL GLB COMEDY TRAFFIC LIGHT (`traffic_light`) popping up (@914) then yanked out cleanly (@1004)!
    tl_grp = bpy.data.objects.new("ComedyTrafficLight", None)
    tl_grp.location = (-3.6, -2.5, 0.0)
    col_hero.objects.link(tl_grp)
    tl_mesh = import_asset("traffic_light", loc=(0, 0, 0), rot_z=0.0, target_height_m=3.8, col=col_hero, apply_cel_shade=True, name="GLB_TrafficLight")
    tl_mesh.parent = tl_grp
    create_mesh_box("TLX1", (1.25, 0.10, 0.18), loc=(0, -0.32, 2.85), rot=(0, math.radians(45), 0), mat=mat_tl_r, col=col_fx, bevel=0.02).parent = tl_grp
    create_mesh_box("TLX2", (1.25, 0.10, 0.18), loc=(0, -0.32, 2.85), rot=(0, math.radians(-45), 0), mat=mat_tl_r, col=col_fx, bevel=0.02).parent = tl_grp
    set_visibility_window(tl_grp, show_frame=914, hide_frame=1025)
    for f, z, rz, sc in [(914, -3.5, 0.0, 0.01), (928, 0.0, 0.0, 1.05), (934, 0.0, 0.0, 1.0), (998, 0.0, 0.0, 1.0), (1006, 0.4, 0.25, 1.08), (1024, 18.0, 2.2, 0.2)]:
        tl_grp.location.z = z; tl_grp.rotation_euler = (0, 0, rz); tl_grp.scale = (sc, sc, sc)
        tl_grp.keyframe_insert("location", frame=f); tl_grp.keyframe_insert("rotation_euler", frame=f); tl_grp.keyframe_insert("scale", frame=f)

    # 3) CLOSED 360° CITY HORIZON: 12 Bhutanese Rabsel Buildings + REAL GLB Skyline Buildings + Instanced Real GLB Pines & Street Furniture!
    wall_pal = ["#F4EDE0", "#EFE3CE", "#F2E9DB", "#E8DFCE"]
    for i in range(12):
        ang = math.radians(15 + i * 30)
        bx, by = math.cos(ang) * 14.5, math.sin(ang) * 14.5
        _build_bhutan_building(f"BhutanBldg_{i}", (bx, by, 0.0), ang + math.pi * 0.5, col_ctx, wall_hex=wall_pal[i % 4], height_scale=0.95 + (i % 3) * 0.10)

    # Outer skyline buildings using REAL GLB City Buildings (instanced, cel-shaded, zero Line Art clutter!)
    skyline_keys = ["big_building", "brown_building", "building_green", "building_red", "building_red_corner"]
    for i in range(10):
        ang = math.radians(i * 36.0)
        bx, by = math.cos(ang) * 23.5, math.sin(ang) * 23.5
        import_asset(
            skyline_keys[i % len(skyline_keys)], loc=(bx, by, 0.0), rot_z=ang + math.pi * 0.5,
            scale_mult=0.95 + (i % 3) * 0.12, col=col_env, apply_cel_shade=True, name=f"SkylineGLB_{i}",
        )

    # Instanced REAL GLB Himalayan Pine Trees (`pine`..`pine_5`, random Z & 0.85..1.15 scale!)
    pine_keys = ["pine", "pine_2", "pine_3", "pine_4", "pine_5"]
    pine_rng = random.Random(305)
    for idx in range(16):
        ang = math.radians(idx * 22.5 + pine_rng.uniform(-4, 4))
        r_t = 12.2 if idx % 2 == 0 else 18.8
        import_asset(
            pine_keys[idx % len(pine_keys)],
            loc=(math.cos(ang) * r_t, math.sin(ang) * r_t, 0.20),
            rot_z=pine_rng.uniform(0, math.tau),
            target_height_m=6.4,
            scale_mult=pine_rng.uniform(0.85, 1.15),
            col=col_env if r_t > 14 else col_ctx,
            apply_cel_shade=True,
            name=f"HimalayaGLBPine_{idx}",
        )

    # Street Lamps + REAL GLB Street Furniture (`flower_pot`, `planter_bushes`, `bench`, `trash_can`, `fire_hydrant`, `manhole_cover`)!
    for li in range(8):
        ang = math.radians(22.5 + li * 45.0)
        lx, ly = math.cos(ang) * 8.9, math.sin(ang) * 8.9
        create_mesh_cylinder(f"StreetLamp_{li}", 0.065, 3.8, segments=8, loc=(lx, ly, 0.22), mat=mat_lamp_m, col=col_ctx)
        create_mesh_box(f"StreetLampHead_{li}", (0.34, 0.34, 0.40), loc=(lx, ly, 3.95), mat=mat_lamp_g, col=col_fx, bevel=0.04)
        create_mesh_cylinder(f"StreetLampCap_{li}", 0.30, 0.18, segments=6, loc=(lx, ly, 4.35), mat=mat_booth_r, col=col_ctx, radius_top=0.05)

    for bi, ang_d in enumerate((50, 140, 230, 320)):
        a = math.radians(ang_d)
        import_asset("bench", loc=(math.cos(a) * 9.5, math.sin(a) * 9.5, 0.22), rot_z=a + math.pi * 0.5, target_height_m=0.88, col=col_ctx, apply_cel_shade=True, name=f"ThimphuBench_{bi}")
        import_asset("trash_can", loc=(math.cos(a + 0.18) * 9.3, math.sin(a + 0.18) * 9.3, 0.22), rot_z=a, target_height_m=0.90, col=col_ctx, apply_cel_shade=True, name=f"ThimphuTrash_{bi}")
    for hi, ang_d in enumerate((15, 195)):
        a = math.radians(ang_d)
        import_asset("fire_hydrant", loc=(math.cos(a) * 8.6, math.sin(a) * 8.6, 0.22), rot_z=a, target_height_m=0.80, col=col_ctx, apply_cel_shade=True, name=f"ThimphuHydrant_{hi}")
    for mi, (mx, my) in enumerate([(-2.8, 4.6), (3.4, -4.2)]):
        import_asset("manhole_cover", loc=(mx, my, 0.005), rot_z=0.4 * mi, target_height_m=0.04, col=col_clut, apply_cel_shade=True, name=f"ThimphuManhole_{mi}")

    pots = []
    pot_keys = ["flower_pot", "flower_pot_2", "planter_bushes"]
    for i in range(10):
        ang = (i / 10.0) * math.tau
        px, py = math.cos(ang) * 8.4, math.sin(ang) * 8.4
        p_obj = import_asset(pot_keys[i % 3], loc=(px, py, 0.22), rot_z=ang, target_height_m=0.72, scale_mult=0.95 + (i % 3) * 0.08, col=col_ctx, apply_cel_shade=True, name=f"GLBPlanter_{i}")
        pots.append(p_obj)
    animate_procedural_wave(pots, start_f=925, stagger_f=2, dur_f=14, drop_z=0.7)

    # Fluttering Lungta Prayer Flags
    flag_cols = ["#2563EB", "#F8FAFC", "#DC2626", "#16A34A", "#FACC15"]
    for row in range(2):
        for i in range(14):
            u = i / 13.0
            fx = -9.0 + u * 18.0
            fy = 5.4 + row * 4.2
            fz = 6.2 - math.sin(u * math.pi) * 1.15
            fmat = make_toon_material(f"LungtaFlag_{i % 5}", flag_cols[i % 5], tex_type="fabric")
            fl = create_mesh_box(f"LungtaFlag_{row}_{i}", (0.48, 0.03, 0.56), loc=(fx, fy, fz), mat=fmat, col=col_fx, bevel=0.0)
            for f in range(START_F, END_F + 1, 10):
                fl.rotation_euler = (math.sin(f * 0.26 + i) * 0.38, 0, 0)
                fl.keyframe_insert("rotation_euler", frame=f)

    # Instanced REAL GLB Curb Micro-Clutter (`grass`, `pebble_round`) grounded on sidewalk (`z=0.22`)!
    scatter_asset_instances(
        ["grass", "pebble_round", "pebble_round_2"], None,
        cluster_centers=[(math.cos(math.radians(i * 45)) * 8.85, math.sin(math.radians(i * 45)) * 8.85) for i in range(8)],
        per_cluster=5, cluster_radius=0.80, scale_range=(0.85, 1.15), target_height_m=0.14,
        col=col_clut, apply_cel_shade=True, seed=33, z_fallback=0.22, name_prefix="CurbClutterGLB",
    )

    # 4) INTERACTION #2 TRAFFIC SYNC: 6 REAL GLB VEHICLES (Cars, SUVs, Pickup, Van) SYNCED TO TASHI'S HANDS!
    veh_specs = [
        ("car",          "#F5BE18", ["lightblue"], 1.48, 0),   # Bhutan Yellow-Top Taxi (Lane A)
        ("car_2",        "#D94436", None,          1.48, 1),   # Crimson Sedan (Lane B)
        ("suv",          "#2E6A9E", ["white"],     1.68, 0),   # Blue SUV (Lane A)
        ("pickup_truck", None,      None,          1.72, 1),   # Utility Pickup (Lane B)
        ("car",          "#388A5C", ["lightblue"], 1.48, 0),   # Green Sedan (Lane A)
        ("van",          None,      None,          1.88, 1),   # City Van (Lane B)
    ]
    for idx, (vkey, vtint, vfilt, vh, lane) in enumerate(veh_specs):
        car = import_asset(
            vkey, loc=(0, 0, 0.0), rot_z=0.0, target_height_m=vh,
            col=col_hero, apply_cel_shade=True,
            tint_hex=vtint, tint_strength=0.72 if vtint else 0.0, tint_material_filter=vfilt,
            name=f"BhutanVeh_{idx}",
        )
        lane_idx = idx // 2
        base_ang = (lane_idx / 3.0) * math.tau + (0.45 if lane == 1 else 0.0)
        radius = 4.4 if lane == 0 else 6.3
        for f in range(START_F, END_F + 1, 4):
            if lane == 0:
                if f < 1052:
                    prog = (f - START_F) * 0.015; pitch = 0.0
                elif f < 1120:
                    prog = (1052 - START_F) * 0.015 + min(0.05, (f - 1052) * 0.004)
                    pitch = math.sin(min(1.0, (f - 1052) / 12.0) * math.pi) * 0.06
                else:
                    prog = (1052 - START_F) * 0.015 + 0.05 + (f - 1120) * 0.019; pitch = 0.0
            else:
                if f < 1122:
                    prog = (f - START_F) * 0.016; pitch = 0.0
                elif f < 1180:
                    prog = (1122 - START_F) * 0.016 + min(0.05, (f - 1122) * 0.004)
                    pitch = math.sin(min(1.0, (f - 1122) / 12.0) * math.pi) * 0.06
                else:
                    prog = (1122 - START_F) * 0.016 + 0.05 + (f - 1180) * 0.018; pitch = 0.0

            ang = base_ang + prog
            car.location = (math.cos(ang) * radius, math.sin(ang) * radius, 0.0)
            # GLB car front is -Y -> rot_z = ang + pi aligns front (-Y) strictly along CCW tangent (-sin, +cos)!
            car.rotation_euler = (pitch, 0.0, ang + math.pi)
            car.keyframe_insert("location", frame=f)
            car.keyframe_insert("rotation_euler", frame=f)

    # 5) THIN GREASE PENCIL LINE ART
    setup_grease_pencil_line_art(scene, col_hero, col_ctx, hero_thickness=3, ctx_thickness=1)

    # 6) CONTINUOUS 3D CAMERA RIG
    cam_obj, _ = build_animated_camera(scene, CAMERA_KEYFRAMES, START_F, END_F)

    # 7) UNIFORM 2.5D PYTHON CHARACTERS & BHUTANESE GHO/KIRA NPCs
    lipsync = load_vo_lipsync(fps=30)

    def tashi_state(f: int):
        t = f / 30.0
        if 1052 <= f <= 1118:
            sw = math.sin(t * 5.2)
            return {"pos": (0.0, 0.0, booth_z), "facing_yaw": 0.0, "visible": True, "animation": "free", "pelvis_y": math.sin(t * 4.2) * 2.4, "torso_lean_deg": -3.0 + sw * 3.0, "right_hand_target": (96, 152, 44), "left_hand_target": (-92 + sw * 28, 208 + sw * 24, 42), "eyes": "honey_oval"}
        elif 1120 <= f <= 1182:
            sw = math.sin(t * 5.5)
            return {"pos": (0.0, 0.0, booth_z), "facing_yaw": 0.0, "visible": True, "animation": "free", "pelvis_y": math.sin(t * 4.5) * 2.5, "torso_lean_deg": 3.0 + sw * 3.0, "right_hand_target": (92 + sw * 26, 206 - sw * 24, 44), "left_hand_target": (-96, 154, 44), "eyes": "happy"}
        elif f >= 1183:
            u = min(1.0, (f - 1183) / 16.0)
            return {"pos": (0.0, 0.0, booth_z), "facing_yaw": 0.0, "visible": True, "animation": "free", "torso_lean_deg": -5.0 + u * 12.0, "right_hand_target": (96 - u * 165, 194, 44), "left_hand_target": (-78, 224, 34), "eyes": "happy"}
        sw = math.sin(t * 4.8)
        return {"pos": (0.0, 0.0, booth_z), "facing_yaw": 0.0, "visible": f >= 1020, "animation": "free", "pelvis_y": math.sin(t * 4.8) * 2.8, "torso_lean_deg": sw * 4.0, "right_hand_target": (90 + sw * 18, 184 - abs(sw) * 20, 42), "left_hand_target": (-86 + sw * 20, 204 + sw * 20, 40), "eyes": "honey_oval"}

    def raka_state(f: int):
        t = f / 30.0
        mo = lipsync[f] if f < len(lipsync) else 0.0
        jerk = 1.0 if int(t * 4) % 2 == 0 else -1.0
        return {"pos": (4.7, -1.65, 0.22), "facing_yaw": -32.0, "visible": f >= 1070, "animation": "free", "pelvis_y": 6.0 if jerk > 0 else -2.0, "torso_lean_deg": jerk * 9.0, "head_tilt_deg": -jerk * 11.0, "eyes": "asymmetric", "sweat_drop": True, "mouth_open": mo, "right_hand_target": (94 * jerk, 185, 36), "left_hand_target": (-84 * jerk, 232, 34)}

    def gho1_state(f: int):
        u = (f - START_F) / max(1.0, float(END_F - START_F))
        return {"pos": (7.8, -3.2 + u * 1.4, 0.22), "facing_yaw": -125.0, "animation": "walk", "eyes": "happy"}

    def kira1_state(f: int):
        return {"pos": (8.0, -0.8, 0.22), "facing_yaw": -105.0, "animation": "idle", "eyes": "happy"}

    def gho2_state(f: int):
        u = (f - START_F) / max(1.0, float(END_F - START_F))
        return {"pos": (-7.8, 3.2 - u * 1.6, 0.22), "facing_yaw": 55.0, "animation": "walk", "eyes": "honey_oval"}

    frames = list(frames_for_sprites) if frames_for_sprites is not None else list(range(START_F, END_F + 1))
    char_map = {}
    for cid, ccls, sfn, hm in [
        ("tashi", TashiCharacter, tashi_state, 1.92),
        ("raka", RakaCharacter, raka_state, 1.74),
        ("npc_b1", NPC_Bhutan_Gho1, gho1_state, 1.72),
        ("npc_b2", NPC_Bhutan_Kira1, kira1_state, 1.62),
        ("npc_b3", NPC_Bhutan_Gho2, gho2_state, 1.76),
    ]:
        sdir = render_character_frames_for_scene(SCENE_NAME, cid, ccls, frames, CAMERA_KEYFRAMES, sfn)
        obj, tex = create_character_billboard_in_blender(cid, sdir, START_F, END_F, cam_obj, sfn, height_m=hm, tint_hex="#FFF8E8", tint_strength=0.06, col=col_chars, single_frame_override=single_frame_override)
        char_map[cid] = (obj, tex, sdir)

    return scene, char_map
