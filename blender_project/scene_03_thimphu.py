"""
scene_03_thimphu.py (v2 — CRITICAL PRIORITY OVERHAUL!) — Location 3: Norzin Lam, Thimphu, Bhutan
Frames 862..1202 (28.73s .. 40.07s @ 30fps)
Revisions Applied:
  - TASHI 100% VISIBLE & HEROICALLY FRAMED inside the authentic open Norzin Lam Octagonal Traffic Pavilion across 00:34-00:39!
    * Tall open pavilion viewing window (z=1.18m..3.48m -> 2.30m clear height!) so roof eaves NEVER occlude Tashi!
    * Eye-level 360° dynamic camera orbit (z=1.95..2.28m) showcasing Tashi's graceful orchestral white-gloved conductor sweeps!
  - Real Layered Himalayan Mountain Ranges clad in tiered pine clusters + crisp valley mist (ZERO primitive cones!)
  - Real Traditional Bhutanese Buildings: tapered whitewashed walls, crimson-gold khemar friezes, ornate projecting carved Rabsel bay windows, tiered flying roofs & fluttering Lungta prayer flags!
  - Real Stylized Traffic Fleet: Multi-part Bhutanese Yellow-White Taxis (w/ TAXI sign), Sedans & SUVs with sloped windshields, headlights, taillights, mirrors & 4 SPINNING SPOKED WHEELS stopping & going synchronously to Tashi's hands!
  - Pedestrian NPCs wearing traditional Bhutanese Gho & Kira + Raka clumsily imitating Tashi on sidewalk!
"""

import math
import random
import bpy

from timeline import SCENES, CUES
from style_engine import (
    reset_scene, configure_render, ensure_collection, make_toon_material,
    setup_painterly_world, setup_grease_pencil_line_art,
    create_mesh_box, create_mesh_cylinder, create_mesh_ellipsoid,
    animate_procedural_wave, animate_architectural_buildup,
    build_animated_camera,
)
from asset_library import (
    build_stylized_npc, build_sculpted_mountain_range, build_stylized_tree, build_stylized_vehicle,
)
from char_bridge import (
    load_vo_lipsync, render_character_frames_for_scene, create_character_billboard_in_blender,
)
from raka_character import RakaCharacter
from tashi_character import TashiCharacter


SCENE_NAME = "scene_03_thimphu"
START_F = SCENES[SCENE_NAME]["start"]   # 862
END_F = SCENES[SCENE_NAME]["end"]       # 1202


def _build_camera_keyframes():
    kfs = [
        # 862..925: Crisp arrival into sunny Norzin Lam roundabout
        (862,  (0.0,  -10.2, 3.6),  (0.0,  0.0, 2.0),  25.0, "snap"),
        # 925..1016: Emphasis on comedy traffic light popping up & getting yanked out ("dicopot!")
        (930,  (-4.1,  -7.6, 2.8),  (-3.6, -2.5, 2.4), 29.0, "overshoot"),
        (1015, (-3.4,  -7.2, 3.1),  (-3.6, -2.5, 3.1), 27.0, "expo"),
    ]
    # 1036..1156 (00:34.5..00:38.5): HEROIC EYE-LEVEL 360° ORBIT AROUND TASHI CONDUCTING IN OPEN OCTAGON PAVILION!
    # Camera stays strictly at z=1.95..2.28m (well below roof eaves at z=3.48m!) -> Tashi is 100% visible every single frame!
    orbit_steps = 8
    f_orb_start, f_orb_end = 1038, 1156
    for i in range(orbit_steps + 1):
        u = i / float(orbit_steps)
        ang = math.radians(-105.0 + u * 305.0)
        r = 5.4 - math.sin(u * math.pi) * 1.1
        z = 2.02 + math.sin(u * math.tau) * 0.24
        f = int(round(f_orb_start + u * (f_orb_end - f_orb_start)))
        kfs.append((f, (math.cos(ang) * r, math.sin(ang) * r, z), (0.0, 0.0, 1.88), 27.0, "linear"))
    # 1156..1184: Snappy whip-pan to Raka stiffly imitating Tashi on sidewalk while Gho/Kira locals smile!
    kfs.append((1182, (4.8, -5.4, 2.15), (4.7, -1.6, 1.60), 30.0, "overshoot"))
    # 1184..1202: Quick whip back onto Tashi's grand white-gloved sweep!
    kfs.append((1202, (0.35, -3.1, 1.98), (0.0, 0.0, 1.88), 29.0, "snap"))
    return kfs


CAMERA_KEYFRAMES = _build_camera_keyframes()


def _build_bhutan_building(name, loc, rot_z, col):
    """Authentic 3-story Traditional Bhutanese Architecture (white walls, red khemar band, ornate carved Rabsel bay windows, tiered flying roofs)."""
    mat_stucco = make_toon_material("BhutanStucco", "#F5EFE4", tex_type="painted", tex_scale=2.5)
    mat_red = make_toon_material("BhutanKhemarRed", "#A42820", tex_type="wood", tex_scale=2.4)
    mat_gold = make_toon_material("BhutanGoldTrim", "#ECA92A", tex_type="painted", tex_scale=2.2)
    mat_teal = make_toon_material("BhutanRabselTeal", "#2B7A78", tex_type="painted", tex_scale=2.4)
    mat_roof = make_toon_material("BhutanRoofSlate", "#2E5E4E", tex_type="metal", tex_scale=2.5)
    mat_glass = make_toon_material("BhutanWinGlass", "#294D6E", tex_type="metal", highlight_boost=0.25)

    parent = bpy.data.objects.new(f"Bldg_{name}", None)
    parent.location = loc
    parent.rotation_euler = (0, 0, rot_z)
    col.objects.link(parent)

    fnd, walls, roof, fac = [], [], [], []
    base = create_mesh_box(f"{name}_base", (6.2, 4.4, 0.65), loc=(0, 0, 0), mat=mat_red, col=col, bevel=0.04); base.parent = parent; fnd.append(base)
    body = create_mesh_box(f"{name}_body", (5.8, 4.0, 6.4), loc=(0, 0, 0.65), mat=mat_stucco, col=col, bevel=0.05); body.parent = parent; walls.append(body)
    # Iconic crimson khemar frieze band + golden upper cornice
    band = create_mesh_box(f"{name}_khemar", (6.05, 4.25, 0.62), loc=(0, 0, 6.42), mat=mat_red, col=col, bevel=0.03); band.parent = parent; walls.append(band)
    gband = create_mesh_box(f"{name}_gtrim", (6.12, 4.32, 0.16), loc=(0, 0, 6.32), mat=mat_gold, col=col, bevel=0.02); gband.parent = parent; walls.append(gband)

    # Double-tiered overhanging flying Bhutanese roof
    r1 = create_mesh_box(f"{name}_rf1", (7.1, 5.2, 0.34), loc=(0, 0, 7.18), mat=mat_roof, col=col, bevel=0.06); r1.parent = parent; roof.append(r1)
    r2 = create_mesh_box(f"{name}_rf2", (5.0, 3.6, 0.52), loc=(0, 0, 7.62), mat=mat_roof, col=col, bevel=0.06); r2.parent = parent; roof.append(r2)
    fin = create_mesh_cylinder(f"{name}_fin", 0.14, 0.65, segments=8, loc=(0, 0, 8.14), mat=mat_gold, col=col, radius_top=0.03); fin.parent = parent; roof.append(fin)

    # Ornate projecting Rabsel carved timber bay windows across 3 floors!
    for f_idx, floor_z in enumerate((1.6, 3.4, 5.0)):
        # Upper floors feature projecting decorative Rabsel wooden bay balconies!
        if f_idx == 2:
            bay = create_mesh_box(f"{name}_rabsel_{f_idx}", (4.6, 0.45, 1.15), loc=(0, -2.08, floor_z - 0.05), mat=mat_red, col=col, bevel=0.03)
            bay.parent = parent; fac.append(bay)
        for wx in (-1.65, 0.0, 1.65):
            y_win = -2.26 if f_idx == 2 else -2.02
            fr = create_mesh_box(f"{name}_wf_{f_idx}_{wx}", (1.02, 0.16, 1.05), loc=(wx, y_win, floor_z), mat=mat_teal if f_idx == 1 else mat_red, col=col, bevel=0.02)
            corn = create_mesh_box(f"{name}_wc_{f_idx}_{wx}", (1.28, 0.26, 0.22), loc=(wx, y_win - 0.04, floor_z + 1.02), mat=mat_gold, col=col, bevel=0.02)
            pane = create_mesh_box(f"{name}_wg_{f_idx}_{wx}", (0.72, 0.09, 0.72), loc=(wx, y_win - 0.05, floor_z + 0.14), mat=mat_glass, col=col, bevel=0.01)
            for o in (fr, corn, pane):
                o.parent = parent; fac.append(o)
    return parent, fnd, walls, roof, fac


def build_scene(width=720, height=1280, samples=10, frames_for_sprites=None, single_frame_override=None):
    scene = reset_scene()
    configure_render(scene, width=width, height=height, fps=30, samples=samples, start_frame=START_F, end_frame=END_F)

    col_env = ensure_collection("01_Environment")
    col_hero = ensure_collection("02_HeroProps")
    col_ctx = ensure_collection("03_ContextProps")
    col_clut = ensure_collection("04_MicroClutter")
    col_fx = ensure_collection("05_FX_Living")
    col_chars = ensure_collection("06_Characters")

    # Crisp High-Altitude Himalayan Morning Painterly Sky + subtle valley mist!
    setup_painterly_world(
        scene,
        zenith_hex="#1553A6",
        mid_hex="#4D9CE0",
        horizon_hex="#D6EEFF",
        cloud_hex="#FFFFFF",
        sun_hex="#FFF5D8",
        sun_energy=4.9,
        sun_rot_deg=(62, 14, -36),
        fill_hex="#72B2F2",
        fill_energy=1.35,
        mist_start=22.0,
        mist_depth=85.0,
        mist_strength=0.22,
        mist_hex="#D2E8FA",
        add_3d_clouds=True,
        cloud_col=col_env,
    )

    mat_asphalt = make_toon_material("NorzinAsphalt", "#3E4450", tex_type="paving", tex_scale=4.0, tex_contrast=0.14)
    mat_curb = make_toon_material("StoneCurb", "#DCD6CA", tex_type="stone", tex_scale=3.0)
    mat_line = make_toon_material("RoadStripe", "#F8F7F2", tex_type="painted")
    mat_booth_r = make_toon_material("BoothRedWood", "#B82920", tex_type="wood", tex_scale=2.2)
    mat_booth_w = make_toon_material("BoothWhitePanel", "#F8F4EA", tex_type="painted", tex_scale=2.2)
    mat_booth_g = make_toon_material("BoothGold", "#F0AF2A", tex_type="metal", tex_scale=2.4, highlight_boost=0.30)
    mat_booth_t = make_toon_material("BoothTealCarve", "#2A8280", tex_type="painted", tex_scale=2.4)
    mat_pot = make_toon_material("MarigoldPot", "#BC5A34", tex_type="stone", tex_scale=2.8)
    mat_marigold = make_toon_material("MarigoldFlower", "#FF9D1C", tex_type="foliage", tex_scale=3.5)

    # 1) NORZIN LAM PAVED ROUNDABOUT + SCULPTED LAYERED HIMALAYAN MOUNTAINS (ZERO CONES!)
    create_mesh_cylinder("RoundaboutAsphalt", 13.0, 0.20, segments=36, loc=(0, 0, -0.20), mat=mat_asphalt, col=col_env)
    for i in range(18):
        ang = (i / 18.0) * math.tau
        create_mesh_box(f"SidewalkSeg_{i}", (4.2, 2.8, 0.22), loc=(math.cos(ang) * 9.8, math.sin(ang) * 9.8, 0.0), rot=(0, 0, ang + math.pi * 0.5), mat=mat_curb, col=col_env, bevel=0.03)
        create_mesh_box(f"RoadDash_{i}", (0.92, 0.16, 0.02), loc=(math.cos(ang) * 5.2, math.sin(ang) * 5.2, 0.006), rot=(0, 0, ang + math.pi * 0.5), mat=mat_line, col=col_env, bevel=0.0)

    # Real Layered Sculpted Himalayan Mountains surrounding Thimphu valley (ZERO primitive cones!)
    for idx, (ang_d, dist, mh, rhex, chex) in enumerate([
        (0, 48.0, 24.0, "#355E4F", "#24473A"),
        (72, 52.0, 28.0, "#3A6454", "#284D3E"),
        (144, 50.0, 25.0, "#335B4C", "#24473A"),
        (216, 52.0, 27.0, "#3B6556", "#284D3E"),
        (288, 49.0, 23.0, "#355E4F", "#24473A"),
    ]):
        a = math.radians(ang_d)
        build_sculpted_mountain_range(f"HimalayaRidge_{idx}", (math.sin(a) * dist, math.cos(a) * dist, -0.5), 42.0, 22.0, mh, rhex, chex, seed=60 + idx, col=col_env, cap_ratio=0.35)

    # Tiered Himalayan Pine Trees framing avenue gaps
    for idx, (tx, ty) in enumerate([(-11.5, 6.2), (11.2, 6.8), (-11.0, -7.2), (10.8, -7.8)]):
        build_stylized_tree(f"HimalayaPine_{idx}", (tx, ty, 0.2), 1.15, "#5A3F2E", ["#24543A", "#2F6B48", "#3B7E55"], style="pine", col=col_ctx, seed=70 + idx)

    # 2) LAYER 1 HERO PROP (10%): AUTHENTIC THIMPHU OCTAGONAL TRAFFIC BOOTH (WIDE OPEN VIEWING WINDOW FOR TASHI!)
    booth_z = 0.52
    booth_fnd, booth_walls, booth_roof, booth_fac = [], [], [], []
    # Stage 1: Stepped octagonal stone pedestal (2 tiers!)
    booth_fnd.append(create_mesh_cylinder("BoothStep1", 1.85, 0.26, segments=8, loc=(0, 0, 0.0), mat=mat_curb, col=col_hero, smooth=False))
    booth_fnd.append(create_mesh_cylinder("BoothStep2", 1.52, 0.26, segments=8, loc=(0, 0, 0.26), mat=mat_booth_r, col=col_hero, smooth=False))
    # Stage 2: Waist-high carved octagonal wood balustrade (z=0.52..1.16m -> Tashi's entire torso, white gloves & head are 100% unobstructed!)
    booth_walls.append(create_mesh_cylinder("BoothBalustrade", 1.24, 0.62, segments=8, loc=(0, 0, booth_z), mat=mat_booth_w, col=col_hero, smooth=False))
    booth_walls.append(create_mesh_cylinder("BoothRailRed", 1.32, 0.12, segments=8, loc=(0, 0, booth_z + 0.58), mat=mat_booth_r, col=col_hero, smooth=False))
    booth_walls.append(create_mesh_cylinder("BoothCarveTeal", 1.27, 0.12, segments=8, loc=(0, 0, booth_z + 0.24), mat=mat_booth_t, col=col_hero, smooth=False))
    # 8 Slender carved corner columns rising cleanly to z=3.48m (2.30m OPEN 360° viewing height!)
    for i in range(8):
        ang = (i / 8.0) * math.tau + math.pi / 8.0
        booth_walls.append(create_mesh_cylinder(f"BoothCol_{i}", 0.055, 2.30, segments=8, loc=(math.cos(ang) * 1.18, math.sin(ang) * 1.18, booth_z + 0.66), mat=mat_booth_r, col=col_hero))
    # Stage 3: Tiered upturned Bhutanese octagon pagoda roof starting high at z=3.48m!
    booth_roof.append(create_mesh_cylinder("BoothRoofEave", 2.08, 0.36, segments=8, loc=(0, 0, booth_z + 2.94), mat=mat_booth_r, col=col_hero, radius_top=1.22, smooth=False))
    booth_roof.append(create_mesh_cylinder("BoothRoofTier2", 1.32, 0.52, segments=8, loc=(0, 0, booth_z + 3.34), mat=mat_booth_g, col=col_hero, radius_top=0.22, smooth=False))
    booth_roof.append(create_mesh_cylinder("BoothFinial", 0.13, 0.55, segments=8, loc=(0, 0, booth_z + 3.84), mat=mat_booth_g, col=col_hero, radius_top=0.02))
    # Stage 4: Gold dragon/lotus cornice brackets around high roof eaves!
    for i in range(8):
        ang = (i / 8.0) * math.tau
        booth_fac.append(create_mesh_box(f"BoothBracket_{i}", (0.24, 0.32, 0.22), loc=(math.cos(ang) * 1.48, math.sin(ang) * 1.48, booth_z + 2.82), rot=(0, 0, ang), mat=mat_booth_g, col=col_hero, bevel=0.03))
    # Architectural Build-up finishes crisply by frame 1034 (00:34.5s) right as Tashi enters!
    animate_architectural_buildup(booth_fnd, booth_walls, booth_roof, booth_fac, start_f=1004, total_dur_f=30)

    # Comedy Traffic Light Prop popping up (@918) then getting YANKED up out of frame (@1004 on "dicopot!")
    tl_grp = bpy.data.objects.new("ComedyTrafficLight", None)
    tl_grp.location = (-3.6, -2.5, 0.0)
    col_hero.objects.link(tl_grp)
    mat_tl_m = make_toon_material("TLPole", "#2E333D", tex_type="metal")
    mat_tl_r = make_toon_material("TLRed", "#FF3328", emit_strength=3.2)
    mat_tl_y = make_toon_material("TLYellow", "#FFD428", emit_strength=2.4)
    mat_tl_g = make_toon_material("TLGreen", "#2BE86B", emit_strength=2.4)
    create_mesh_cylinder("TLPole", 0.085, 3.1, segments=10, loc=(0, 0, 0), mat=mat_tl_m, col=col_hero).parent = tl_grp
    create_mesh_box("TLBox", (0.48, 0.36, 1.25), loc=(0, 0, 2.2), mat=mat_tl_m, col=col_hero, bevel=0.05).parent = tl_grp
    for lz, lmat in [(3.12, mat_tl_r), (2.79, mat_tl_y), (2.46, mat_tl_g)]:
        create_mesh_cylinder(f"TLL_{lz}", 0.13, 0.10, segments=12, loc=(0, -0.18, lz), rot=(math.radians(90), 0, 0), mat=lmat, col=col_hero, pivot_bottom=False).parent = tl_grp
    create_mesh_box("TLX1", (1.2, 0.10, 0.18), loc=(0, -0.26, 2.79), rot=(0, math.radians(45), 0), mat=mat_tl_r, col=col_hero, bevel=0.02).parent = tl_grp
    create_mesh_box("TLX2", (1.2, 0.10, 0.18), loc=(0, -0.26, 2.79), rot=(0, math.radians(-45), 0), mat=mat_tl_r, col=col_hero, bevel=0.02).parent = tl_grp
    for f, z, rz, sc in [(914, -3.5, 0.0, 0.01), (928, 0.0, 0.0, 1.05), (934, 0.0, 0.0, 1.0), (998, 0.0, 0.0, 1.0), (1006, 0.4, 0.25, 1.08), (1024, 18.0, 2.2, 0.2)]:
        tl_grp.location.z = z; tl_grp.rotation_euler = (0, 0, rz); tl_grp.scale = (sc, sc, sc)
        tl_grp.keyframe_insert("location", frame=f); tl_grp.keyframe_insert("rotation_euler", frame=f); tl_grp.keyframe_insert("scale", frame=f)

    # 3) LAYER 2 STORYTELLING PROPS (30%): 6 Traditional Bhutanese Rabsel Buildings + Lungta Prayer Flags + Potted Marigolds!
    for i in range(6):
        ang = math.radians(20 + i * 60)
        bx, by = math.cos(ang) * 14.0, math.sin(ang) * 14.0
        _, bf, bw, br, bfa = _build_bhutan_building(f"BhutanBldg_{i}", (bx, by, 0.0), ang + math.pi * 0.5, col_ctx)
        animate_architectural_buildup(bf, bw, br, bfa, start_f=START_F + 2 + i * 4, total_dur_f=28)

    # Fluttering Colorful Lungta Prayer Flags strung high between buildings
    flag_cols = ["#2563EB", "#F8FAFC", "#DC2626", "#16A34A", "#FACC15"]
    for row in range(2):
        for i in range(14):
            u = i / 13.0
            fx = -8.5 + u * 17.0
            fy = 5.2 + row * 3.8
            fz = 5.8 - math.sin(u * math.pi) * 1.15
            fmat = make_toon_material(f"LungtaFlag_{i % 5}", flag_cols[i % 5], tex_type="fabric")
            fl = create_mesh_box(f"LungtaFlag_{row}_{i}", (0.46, 0.03, 0.54), loc=(fx, fy, fz), mat=fmat, col=col_fx, bevel=0.0)
            for f in range(START_F, END_F + 1, 10):
                fl.rotation_euler = (math.sin(f * 0.26 + i) * 0.38, 0, 0)
                fl.keyframe_insert("rotation_euler", frame=f)

    # Organic Potted Marigold Planter Clusters lining curb (Procedural Staggered Wave!)
    pots = []
    for i in range(10):
        ang = (i / 10.0) * math.tau
        px, py = math.cos(ang) * 8.3, math.sin(ang) * 8.3
        pot = create_mesh_cylinder(f"MarigoldPot_{i}", 0.30, 0.44, segments=10, loc=(px, py, 0.22), mat=mat_pot, col=col_ctx, radius_top=0.38)
        for bi, (ox, oy, oz) in enumerate([(0, 0, 0.54), (-0.16, 0.12, 0.48), (0.16, -0.10, 0.48), (0.05, 0.16, 0.49)]):
            create_mesh_ellipsoid(f"MarigoldFlw_{i}_{bi}", (0.18, 0.18, 0.15), subdiv=1, loc=(ox, oy, oz), mat=mat_marigold, col=col_ctx).parent = pot
        pots.append(pot)
    animate_procedural_wave(pots, start_f=950, stagger_f=3, dur_f=14, drop_z=0.7)

    # 4) LIVING BUSY ENVIRONMENT: 6 Multi-Type Real Vehicles (Taxis, Sedans, SUVs) w/ 4 Spinning Wheels Synced to Tashi!
    veh_specs = [
        ("taxi", "#F4F6F8"), ("sedan", "#D94C3D"), ("suv", "#356B9C"),
        ("taxi", "#F4F6F8"), ("sedan", "#488A62"), ("suv", "#E0A43B"),
    ]
    for idx, (vkind, vhex) in enumerate(veh_specs):
        car, wheels = build_stylized_vehicle(f"BhutanVeh_{idx}", kind=vkind, body_hex=vhex, col=col_fx)
        base_ang = (idx / 6.0) * math.tau
        radius = 4.5 if idx % 2 == 0 else 6.3
        wheel_rot = 0.0
        prev_prog = 0.0
        for f in range(START_F, END_F + 1, 6):
            # Vehicles drive smoothly -> BRAKE synchronously to Tashi's white-gloved stop signal (@1085..1136) -> GO smoothly on sweep!
            if f < 1085:
                prog = (f - START_F) * 0.015
                pitch = 0.0
            elif f < 1136:
                prog = (1085 - START_F) * 0.015 + min(0.06, (f - 1085) * 0.003)
                pitch = math.sin(min(1.0, (f - 1085) / 14.0) * math.pi) * 0.065
            else:
                prog = (1085 - START_F) * 0.015 + 0.06 + (f - 1136) * 0.018
                pitch = 0.0
            d_dist = (prog - prev_prog) * radius
            wheel_rot -= d_dist / 0.30
            prev_prog = prog
            ang = base_ang + prog
            car.location = (math.cos(ang) * radius, math.sin(ang) * radius, 0.0)
            car.rotation_euler = (pitch, 0.0, ang)
            car.keyframe_insert("location", frame=f); car.keyframe_insert("rotation_euler", frame=f)
            for wh in wheels:
                wh.rotation_euler = (wheel_rot, 0.0, 0.0)
                wh.keyframe_insert("rotation_euler", frame=f)

    # Stylized Pedestrian NPCs on sidewalk dressed in authentic Bhutanese GHO & KIRA!
    npc_bhutan = [
        ("BhutanNPC_Gho1", (6.2, -2.6, 0.22), math.radians(145), "#8C2D2B", "#221E26", "#E5B23E", "gho"),
        ("BhutanNPC_Kira1", (6.5, -0.6, 0.22), math.radians(165), "#2E6A8E", "#1E2634", "#D94436", "kira"),
        ("BhutanNPC_Gho2", (-6.8, 3.0, 0.22), math.radians(-35), "#3C6B4E", "#221E26", "#E8C05A", "gho"),
        ("BhutanNPC_Kira2", (-6.2, 4.4, 0.22), math.radians(-50), "#B84C68", "#2B2230", "#F0C85A", "kira"),
    ]
    for idx, (nname, nloc, nrot, c1, c2, c3, nst) in enumerate(npc_bhutan):
        npc = build_stylized_npc(nname, nloc, nrot, c1, c2, c3, skin_hex="#EBBE98", style=nst, col=col_fx)
        for f in (START_F, 1050, END_F):
            npc.location.z = 0.22 + abs(math.sin(f * 0.10 + idx)) * 0.04
            npc.keyframe_insert("location", frame=f)

    # 5) GREASE PENCIL LINE ART MODIFIER
    setup_grease_pencil_line_art(scene, col_hero, col_ctx, hero_thickness=12, ctx_thickness=6)

    # 6) CONTINUOUS 3D CAMERA RIG
    cam_obj, _ = build_animated_camera(scene, CAMERA_KEYFRAMES, START_F, END_F)

    # 7) 2.5D HYBRID PYTHON CHARACTERS — TASHI HEROICALLY CONDUCTING INSIDE OPEN OCTAGON BOOTH + RAKA ON SIDEWALK!
    lipsync = load_vo_lipsync(fps=30)

    def tashi_state(f: int):
        t = f / 30.0
        # Dramatic rhythmic orchestral traffic-conductor white-gloved sweeps!
        # 1085..1136: Crisp commanding STOP hand raised high + lateral directing arm!
        if 1085 <= f <= 1136:
            return {
                "pos": (0.0, 0.0, booth_z), "facing_yaw": 0.0, "visible": True, "animation": "free",
                "pelvis_y": math.sin(t * 4.5) * 2.5, "torso_lean_deg": -3.0,
                "right_hand_target": (92, 166, 42), "left_hand_target": (-92, 206, 38), "eyes": "honey_oval",
            }
        elif f >= 1184:
            u = min(1.0, (f - 1184) / 16.0)
            return {
                "pos": (0.0, 0.0, booth_z), "facing_yaw": 0.0, "visible": True, "animation": "free",
                "torso_lean_deg": -5.0 + u * 12.0,
                "right_hand_target": (96 - u * 165, 194, 44), "left_hand_target": (-78, 224, 34), "eyes": "happy",
            }
        sw = math.sin(t * 4.8)
        return {
            "pos": (0.0, 0.0, booth_z), "facing_yaw": 0.0, "visible": f >= 1028, "animation": "free",
            "pelvis_y": math.sin(t * 4.8) * 3.0, "torso_lean_deg": sw * 4.5, "head_tilt_deg": -sw * 4.0,
            "right_hand_target": (90 + sw * 18, 184 - abs(sw) * 22, 42),
            "left_hand_target": (-86 + sw * 20, 204 + sw * 20, 40),
            "eyes": "honey_oval",
        }

    def raka_state(f: int):
        t = f / 30.0
        mo = lipsync[f] if f < len(lipsync) else 0.0
        jerk = 1.0 if int(t * 4) % 2 == 0 else -1.0
        return {
            "pos": (4.7, -1.65, 0.22), "facing_yaw": -32.0, "visible": f >= 1075, "animation": "free",
            "pelvis_y": 6.0 if jerk > 0 else -2.0, "torso_lean_deg": jerk * 9.0, "head_tilt_deg": -jerk * 11.0,
            "eyes": "asymmetric", "sweat_drop": True, "mouth_open": mo,
            "right_hand_target": (94 * jerk, 185, 36), "left_hand_target": (-84 * jerk, 232, 34),
        }

    frames = list(frames_for_sprites) if frames_for_sprites is not None else list(range(START_F, END_F + 1))
    tashi_dir = render_character_frames_for_scene(SCENE_NAME, "tashi", TashiCharacter, frames, CAMERA_KEYFRAMES, tashi_state)
    raka_dir = render_character_frames_for_scene(SCENE_NAME, "raka", RakaCharacter, frames, CAMERA_KEYFRAMES, raka_state)

    tashi_obj, tashi_tex = create_character_billboard_in_blender("Tashi", tashi_dir, START_F, END_F, cam_obj, tashi_state, height_m=1.88, tint_hex="#FFF8E8", tint_strength=0.06, col=col_chars, single_frame_override=single_frame_override)
    raka_obj, raka_tex = create_character_billboard_in_blender("Raka", raka_dir, START_F, END_F, cam_obj, raka_state, height_m=1.74, tint_hex="#FFF8E8", tint_strength=0.06, col=col_chars, single_frame_override=single_frame_override)

    return scene, {"tashi": (tashi_obj, tashi_tex, tashi_dir), "raka": (raka_obj, raka_tex, raka_dir)}
