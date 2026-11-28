"""
scene_03_thimphu.py — Location 3: Persimpangan Norzin Lam, Thimphu, Bhutan
Frames 862..1202 (28.73s .. 40.07s @ 30fps)
Real References: Iconic Norzin Lam central octagonal carved wooden traffic pavilion (red/gold/white
Bhutanese motifs, tiered upturned roof), zero traffic lights (comedy traffic light pops up then gets
yanked out!), 3-story traditional Bhutanese rabsey-window buildings, yellow-white Bhutanese taxis
stopping synchronously to Tashi's white-gloved conductor sweeps, fluttering Himalayan prayer flags,
potted marigolds, and Raka stiffly imitating on the sidewalk!
"""

import math
import random
import bpy
import bmesh

from timeline import SCENES, CUES
from style_engine import (
    reset_scene, configure_render, ensure_collection, make_toon_material,
    add_ink_outline, setup_painterly_world,
    create_mesh_box, create_mesh_cylinder, create_displaced_terrain,
    scatter_micro_clutter,
    animate_popup, animate_assembly, animate_procedural_wave, animate_architectural_buildup,
    build_animated_camera,
)
from char_bridge import (
    load_vo_lipsync, render_character_frames_for_scene, create_character_billboard_in_blender,
)
from raka_character import RakaCharacter
from tashi_character import TashiCharacter


SCENE_NAME = "scene_03_thimphu"
START_F = SCENES[SCENE_NAME]["start"]   # 862
END_F = SCENES[SCENE_NAME]["end"]       # 1202

# 6+ Continuous 3D Camera Movements: Arrival -> Comedy Traffic Light Yank -> Full 360° Orbit Around Octagon Booth -> Sidewalk Raka Comedy -> Hand Sweep Wipe!
def _build_camera_keyframes():
    kfs = [
        (862,  (0.0, -10.5, 4.2),   (0.0,  0.0, 2.0),  26.0, "snap"),
        # Emphasis on comedy traffic light popping up & getting yanked away!
        (930,  (-4.2, -7.8, 3.1),   (-3.6, -2.6, 2.6), 30.0, "overshoot"),
        (1018, (-3.6, -7.5, 3.6),   (-3.6, -2.6, 3.6), 28.0, "expo"),
    ]
    # True 360° continuous orbit around Tashi's central octagonal traffic pavilion (1020..1150)!
    orbit_steps = 8
    f_orb_start, f_orb_end = 1045, 1152
    for i in range(orbit_steps + 1):
        u = i / float(orbit_steps)
        ang = math.radians(-115.0 + u * 315.0)
        r = 6.2 - math.sin(u * math.pi) * 1.4
        z = 2.65 + math.sin(u * math.tau) * 0.65
        f = int(round(f_orb_start + u * (f_orb_end - f_orb_start)))
        kfs.append((f, (math.cos(ang) * r, math.sin(ang) * r, z), (0.0, 0.0, 1.95), 27.0, "linear"))
    # Whip-pan to Raka stiffly imitating on sidewalk + Tashi grand sweep wipe!
    kfs.append((1178, (4.8, -5.6, 2.35), (4.6, -1.6, 1.65), 32.0, "overshoot"))
    kfs.append((1202, (0.4, -2.5, 2.05), (0.0,  0.0, 1.85), 30.0, "snap"))
    return kfs


CAMERA_KEYFRAMES = _build_camera_keyframes()


def _build_bhutan_building(name, loc, rot_z, col):
    """3-story Traditional Bhutanese Building (white stucco, carved colorful rabsey windows, tiered pitched roof)."""
    mat_stucco = make_toon_material("BhutanStucco", "#F2ECE1", tex_type="painted", tex_scale=5.0)
    mat_red = make_toon_material("BhutanTimberRed", "#9E2A22", tex_type="wood", tex_scale=6.0)
    mat_gold = make_toon_material("BhutanGoldTrim", "#E5B43C", tex_type="painted", tex_scale=4.0)
    mat_roof = make_toon_material("BhutanRoofGreen", "#2F5E4E", tex_type="metal", tex_scale=5.0)
    mat_glass = make_toon_material("BhutanWinGlass", "#2D4F6E", tex_type="painted")

    parent = bpy.data.objects.new(f"Bldg_{name}", None)
    parent.location = loc
    parent.rotation_euler = (0, 0, rot_z)
    col.objects.link(parent)

    fnd, walls, roof, fac = [], [], [], []
    base = create_mesh_box(f"{name}_base", (5.8, 4.2, 0.6), loc=(0, 0, 0), mat=mat_red, col=col, bevel=0.04, outline_tier="context")
    base.parent = parent; fnd.append(base)
    body = create_mesh_box(f"{name}_body", (5.4, 3.8, 6.2), loc=(0, 0, 0.6), mat=mat_stucco, col=col, bevel=0.05, outline_tier="context")
    body.parent = parent; walls.append(body)
    # Iconic horizontal red/gold decorative frieze band under eaves
    band = create_mesh_box(f"{name}_band", (5.65, 4.05, 0.55), loc=(0, 0, 6.35), mat=mat_red, col=col, bevel=0.03, outline_tier="context")
    band.parent = parent; walls.append(band)
    # Tiered overhanging pitched Bhutanese roof
    r1 = create_mesh_box(f"{name}_roof1", (6.6, 4.9, 0.35), loc=(0, 0, 7.0), mat=mat_roof, col=col, bevel=0.05, outline_tier="context")
    r2 = create_mesh_box(f"{name}_roof2", (4.6, 3.4, 0.55), loc=(0, 0, 7.45), mat=mat_roof, col=col, bevel=0.05, outline_tier="context")
    r1.parent = parent; r2.parent = parent; roof.extend([r1, r2])
    # Carved rabsey windows across 3 stories
    for floor_z in (1.7, 3.5, 5.1):
        for wx in (-1.6, 0.0, 1.6):
            frame = create_mesh_box(f"{name}_w_{floor_z}_{wx}", (0.95, 0.16, 1.05), loc=(wx, -1.92, floor_z), mat=mat_red, col=col, bevel=0.02, outline_tier="clutter")
            cornice = create_mesh_box(f"{name}_wc_{floor_z}_{wx}", (1.18, 0.24, 0.20), loc=(wx, -1.96, floor_z + 1.02), mat=mat_gold, col=col, bevel=0.02, outline_tier="none")
            pane = create_mesh_box(f"{name}_wg_{floor_z}_{wx}", (0.66, 0.10, 0.72), loc=(wx, -1.97, floor_z + 0.14), mat=mat_glass, col=col, bevel=0.01, outline_tier="none")
            for o in (frame, cornice, pane):
                o.parent = parent; fac.append(o)
    return parent, fnd, walls, roof, fac


def _build_stylized_taxi(name, body_hex, col):
    """Chunky mid-poly stylized Bhutanese yellow-white taxi / compact car."""
    mat_body = make_toon_material(f"CarBody_{body_hex}", body_hex, tex_type="metal", tex_scale=4.0, highlight_boost=0.25)
    mat_top = make_toon_material("TaxiTopYellow", "#F4C21D", tex_type="metal", tex_scale=4.0)
    mat_tire = make_toon_material("CarTire", "#221E26", tex_type="painted")
    mat_glass = make_toon_material("CarGlass", "#7CC8E8", tex_type="metal", highlight_boost=0.32)
    mat_hl = make_toon_material("CarHeadlight", "#FFF5B8", emit_strength=2.5)

    car = bpy.data.objects.new(name, None)
    col.objects.link(car)
    ch = create_mesh_box(f"{name}_ch", (1.45, 2.75, 0.62), loc=(0, 0, 0.34), mat=mat_body, col=col, bevel=0.14, outline_tier="context")
    cab = create_mesh_box(f"{name}_cab", (1.28, 1.48, 0.56), loc=(0, 0.12, 0.92), mat=mat_top, col=col, bevel=0.12, outline_tier="context")
    ws = create_mesh_box(f"{name}_ws", (1.18, 1.54, 0.38), loc=(0, 0.12, 1.0), mat=mat_glass, col=col, bevel=0.04, outline_tier="none")
    for o in (ch, cab, ws):
        o.parent = car
    for wx in (-0.72, 0.72):
        for wy in (-0.82, 0.82):
            wh = create_mesh_cylinder(f"{name}_w_{wx}_{wy}", 0.28, 0.20, segments=10, loc=(wx, wy, 0.28), rot=(0, math.radians(90), 0), mat=mat_tire, col=col, outline_tier="clutter", pivot_bottom=False)
            wh.parent = car
    for hx in (-0.46, 0.46):
        hl = create_mesh_box(f"{name}_hl_{hx}", (0.22, 0.10, 0.14), loc=(hx, -1.36, 0.58), mat=mat_hl, col=col, bevel=0.02, outline_tier="none")
        hl.parent = car
    return car


def build_scene(width=720, height=1280, samples=12, frames_for_sprites=None, single_frame_override=None):
    scene = reset_scene()
    configure_render(scene, width=width, height=height, fps=30, samples=samples, start_frame=START_F, end_frame=END_F)

    col_env = ensure_collection("01_Environment")
    col_hero = ensure_collection("02_HeroProps")
    col_ctx = ensure_collection("03_ContextProps")
    col_clut = ensure_collection("04_MicroClutter")
    col_fx = ensure_collection("05_FX_Living")
    col_chars = ensure_collection("06_Characters")

    # Crisp high-altitude Himalayan morning sunlight, deep blue sky, clean shadows!
    setup_painterly_world(
        scene,
        zenith_hex="#154D9E",
        mid_hex="#4794DB",
        horizon_hex="#CDE8FC",
        cloud_hex="#FFFFFF",
        sun_hex="#FFF3D2",
        sun_energy=4.8,
        sun_rot_deg=(64, 15, -35),
        fill_hex="#6AAAF0",
        fill_energy=1.25,
        fog_density=0.0025,
        fog_hex="#CBE2F8",
    )

    mat_asphalt = make_toon_material("NorzinAsphalt", "#3B404A", tex_type="stone", tex_scale=8.0, tex_contrast=0.18)
    mat_curb = make_toon_material("StoneCurb", "#D4CFC4", tex_type="stone", tex_scale=6.0)
    mat_line = make_toon_material("RoadStripe", "#F6F5F0", tex_type="painted")
    mat_booth_r = make_toon_material("BoothRedWood", "#B22B22", tex_type="wood", tex_scale=6.0)
    mat_booth_w = make_toon_material("BoothWhitePanel", "#F5F0E4", tex_type="painted", tex_scale=5.0)
    mat_booth_g = make_toon_material("BoothGold", "#ECA92A", tex_type="metal", tex_scale=4.0, highlight_boost=0.30)
    mat_mtn = make_toon_material("HimalayaGreen", "#2E5E4B", tex_type="foliage", tex_scale=3.5, shadow_blue=0.55)
    mat_pot = make_toon_material("MarigoldPot", "#B65432", tex_type="stone", tex_scale=5.0)
    mat_marigold = make_toon_material("MarigoldFlower", "#FF9D1C", tex_type="foliage", tex_scale=7.0)

    # 1) Norzin Lam Clean Asphalt Roundabout + Sidewalk Ring + Towering Himalayan Mountain Ring!
    road = create_mesh_cylinder("RoundaboutAsphalt", 12.5, 0.20, segments=32, loc=(0, 0, -0.20), mat=mat_asphalt, col=col_env, outline_tier="none")
    # Outer raised sidewalk ring
    for i in range(16):
        ang = (i / 16.0) * math.tau
        sw = create_mesh_box(f"SidewalkSeg_{i}", (4.2, 2.8, 0.22), loc=(math.cos(ang) * 9.8, math.sin(ang) * 9.8, 0.0), rot=(0, 0, ang + math.pi * 0.5), mat=mat_curb, col=col_env, bevel=0.03, outline_tier="clutter")
    # Crisp white dashed roundabout lane markings
    for i in range(18):
        ang = (i / 18.0) * math.tau
        create_mesh_box(f"RoadDash_{i}", (0.95, 0.16, 0.02), loc=(math.cos(ang) * 5.2, math.sin(ang) * 5.2, 0.005), rot=(0, 0, ang + math.pi * 0.5), mat=mat_line, col=col_env, bevel=0.0, outline_tier="none")
    # Towering Himalayan mountain backdrop (vertical breakers!)
    for i in range(8):
        ang = (i / 8.0) * math.tau
        mtn = create_mesh_cylinder(
            f"HimalayaPeak_{i}", 18.0, 26.0 + (i % 3) * 8.0, segments=7,
            loc=(math.cos(ang) * 48.0, math.sin(ang) * 48.0, -1.0),
            mat=mat_mtn, col=col_env, outline_tier="none", radius_top=1.8,
        )

    # 2) LAYER 1 HERO PROP (10%): Iconic Central Octagonal Bhutanese Traffic Pavilion Booth!
    # 4-Stage Architectural Build-up (@ 1038 right before "polisi lalu lintas" @ 1056!)
    booth_fnd, booth_walls, booth_roof, booth_fac = [], [], [], []
    # Stage 1: Octagonal carved stone/wood pedestal (top floor at Z = 0.45m where Tashi stands!)
    booth_z = 0.45
    ped = create_mesh_cylinder("BoothPedestal", 1.55, booth_z, segments=8, loc=(0, 0, 0.0), mat=mat_curb, col=col_hero, outline_tier="hero")
    booth_fnd.append(ped)
    # Stage 2: Carved lower octagon railing skirt (waist-height so Tashi's white-gloved arms are 100% visible!) + 8 corner columns
    skirt = create_mesh_cylinder("BoothLowerSkirt", 1.25, 0.92, segments=8, loc=(0, 0, booth_z), mat=mat_booth_w, col=col_hero, outline_tier="hero")
    trim_band = create_mesh_cylinder("BoothGoldTrim", 1.30, 0.14, segments=8, loc=(0, 0, booth_z + 0.88), mat=mat_booth_r, col=col_hero, outline_tier="hero")
    booth_walls.extend([skirt, trim_band])
    for i in range(8):
        ang = (i / 8.0) * math.tau + math.pi / 8.0
        col_post = create_mesh_cylinder(f"BoothCol_{i}", 0.065, 1.85, segments=8, loc=(math.cos(ang) * 1.15, math.sin(ang) * 1.15, booth_z + 0.88), mat=mat_booth_r, col=col_hero, outline_tier="hero")
        booth_walls.append(col_post)
    # Stage 3: Tiered upturned traditional Bhutanese octagon pagoda roof + golden finial!
    rf1 = create_mesh_cylinder("BoothRoofLower", 2.05, 0.42, segments=8, loc=(0, 0, booth_z + 2.68), mat=mat_booth_r, col=col_hero, outline_tier="hero", radius_top=1.18)
    rf2 = create_mesh_cylinder("BoothRoofUpper", 1.28, 0.58, segments=8, loc=(0, 0, booth_z + 3.12), mat=mat_booth_g, col=col_hero, outline_tier="hero", radius_top=0.18)
    fin = create_mesh_cylinder("BoothFinial", 0.12, 0.52, segments=8, loc=(0, 0, booth_z + 3.68), mat=mat_booth_g, col=col_hero, outline_tier="hero", radius_top=0.02)
    booth_roof.extend([rf1, rf2, fin])
    # Stage 4: Gold dragon/cloud cornice brackets around roof eaves!
    for i in range(8):
        ang = (i / 8.0) * math.tau
        brk = create_mesh_box(f"BoothBracket_{i}", (0.24, 0.32, 0.24), loc=(math.cos(ang) * 1.48, math.sin(ang) * 1.48, booth_z + 2.52), rot=(0, 0, ang), mat=mat_booth_g, col=col_hero, bevel=0.03, outline_tier="context")
        booth_fac.append(brk)
    animate_architectural_buildup(booth_fnd, booth_walls, booth_roof, booth_fac, start_f=CUES["polisi_lalu_lintas"] - 22, total_dur_f=34)

    # Comedy Hero Prop: Traffic Light pops up (@918) then gets YANKED straight up into the sky (@1000 on "dicopot"!)
    tl_grp = bpy.data.objects.new("ComedyTrafficLight", None)
    tl_grp.location = (-3.6, -2.6, 0.0)
    col_hero.objects.link(tl_grp)
    mat_tl_metal = make_toon_material("TLPole", "#2E333D", tex_type="metal")
    mat_tl_r = make_toon_material("TLRed", "#FF3328", emit_strength=3.2)
    mat_tl_y = make_toon_material("TLYellow", "#FFD428", emit_strength=2.4)
    mat_tl_g = make_toon_material("TLGreen", "#2BE86B", emit_strength=2.4)
    p = create_mesh_cylinder("TLPole", 0.09, 3.2, segments=8, loc=(0, 0, 0), mat=mat_tl_metal, col=col_hero, outline_tier="hero"); p.parent = tl_grp
    bx = create_mesh_box("TLBox", (0.48, 0.36, 1.25), loc=(0, 0, 2.25), mat=mat_tl_metal, col=col_hero, bevel=0.05, outline_tier="hero"); bx.parent = tl_grp
    for lz, lmat in [(3.18, mat_tl_r), (2.85, mat_tl_y), (2.52, mat_tl_g)]:
        orb = create_mesh_cylinder(f"TLLamp_{lz}", 0.13, 0.10, segments=10, loc=(0, -0.18, lz), rot=(math.radians(90), 0, 0), mat=lmat, col=col_hero, outline_tier="none", pivot_bottom=False)
        orb.parent = tl_grp
    # Giant Red X comedy cross
    x1 = create_mesh_box("TLX1", (1.2, 0.10, 0.18), loc=(0, -0.26, 2.85), rot=(0, math.radians(45), 0), mat=mat_tl_r, col=col_hero, bevel=0.02, outline_tier="hero"); x1.parent = tl_grp
    x2 = create_mesh_box("TLX2", (1.2, 0.10, 0.18), loc=(0, -0.26, 2.85), rot=(0, math.radians(-45), 0), mat=mat_tl_r, col=col_hero, bevel=0.02, outline_tier="hero"); x2.parent = tl_grp
    # Animate: hidden -> pop up @918 -> shake -> yanked straight up out of frame @1004!
    for f, z, rz, sc in [(914, -3.5, 0.0, 0.01), (930, 0.0, 0.0, 1.05), (936, 0.0, 0.0, 1.0), (998, 0.0, 0.0, 1.0), (1006, 0.4, 0.25, 1.08), (1024, 18.0, 2.2, 0.2)]:
        tl_grp.location.z = z
        tl_grp.rotation_euler = (0, 0, rz)
        tl_grp.scale = (sc, sc, sc)
        tl_grp.keyframe_insert("location", frame=f)
        tl_grp.keyframe_insert("rotation_euler", frame=f)
        tl_grp.keyframe_insert("scale", frame=f)

    # 3) LAYER 2 STORYTELLING PROPS (30%): Ring of 3-Story Bhutanese Buildings + Prayer Flags + Potted Marigolds!
    for i in range(6):
        ang = math.radians(20 + i * 60)
        bx, by = math.cos(ang) * 13.5, math.sin(ang) * 13.5
        _, bf, bw, br, bfa = _build_bhutan_building(f"BhutanBldg_{i}", (bx, by, 0.0), ang + math.pi * 0.5, col_ctx)
        animate_architectural_buildup(bf, bw, br, bfa, start_f=START_F + 4 + i * 5, total_dur_f=34)

    # Fluttering Colorful Himalayan Prayer Flags strung overhead!
    flag_cols = ["#2563EB", "#F8FAFC", "#DC2626", "#16A34A", "#FACC15"]
    for row in range(2):
        for i in range(12):
            u = i / 11.0
            fx = -7.5 + u * 15.0
            fy = 4.5 + row * 3.5
            fz = 5.4 - math.sin(u * math.pi) * 1.15
            fmat = make_toon_material(f"PrayerFlag_{i % 5}", flag_cols[i % 5], tex_type="fabric")
            fl = create_mesh_box(f"PrayerFlag_{row}_{i}", (0.48, 0.03, 0.56), loc=(fx, fy, fz), mat=fmat, col=col_fx, bevel=0.0, outline_tier="none")
            for f in range(START_F, END_F + 1, 12):
                fl.rotation_euler = (math.sin(f * 0.25 + i) * 0.35, 0, 0)
                fl.keyframe_insert("rotation_euler", frame=f)

    # Potted Marigold Clusters around roundabout curb (Procedural Staggered Wave!)
    pots = []
    for i in range(10):
        ang = (i / 10.0) * math.tau
        px, py = math.cos(ang) * 8.2, math.sin(ang) * 8.2
        pot = create_mesh_cylinder(f"MarigoldPot_{i}", 0.32, 0.45, segments=8, loc=(px, py, 0.20), mat=mat_pot, col=col_ctx, outline_tier="context", radius_top=0.38)
        flw = create_mesh_cylinder(f"MarigoldBloom_{i}", 0.36, 0.32, segments=8, loc=(0, 0, 0.44), mat=mat_marigold, col=col_ctx, outline_tier="clutter", radius_top=0.22)
        flw.parent = pot
        pots.append(pot)
    animate_procedural_wave(pots, start_f=955, stagger_f=3, dur_f=14, drop_z=0.7)

    # 4) LIVING BUSY ENVIRONMENT: 6 Stylized Yellow-White Bhutanese Taxis Braking Synchronously to Tashi's Hands!
    car_colors = ["#F4F5F7", "#F4F5F7", "#D94C3D", "#3B78A8", "#F4F5F7", "#488A62"]
    for idx, c_hex in enumerate(car_colors):
        car = _build_stylized_taxi(f"BhutanCar_{idx}", c_hex, col_fx)
        base_ang = (idx / 6.0) * math.tau
        radius = 4.6 if idx % 2 == 0 else 6.1
        for f in range(START_F, END_F + 1, 6):
            # Cars drive smoothly, then BRAKE synchronously during Tashi's conductor stop (@1095..1142)!
            if f < 1095:
                prog = (f - START_F) * 0.015
                pitch = 0.0
            elif f < 1142:
                prog = (1095 - START_F) * 0.015 + min(0.08, (f - 1095) * 0.004)
                pitch = math.sin(min(1.0, (f - 1095) / 14.0) * math.pi) * 0.07  # Comic suspension brake nose-dip!
            else:
                prog = (1095 - START_F) * 0.015 + 0.08 + (f - 1142) * 0.018
                pitch = 0.0
            ang = base_ang + prog
            car.location = (math.cos(ang) * radius, math.sin(ang) * radius, 0.0)
            car.rotation_euler = (pitch, 0.0, ang)
            car.keyframe_insert("location", frame=f)
            car.keyframe_insert("rotation_euler", frame=f)

    # Smiling Pedestrian NPCs on sidewalk watching Raka!
    for idx, (nx, ny, hcol) in enumerate([(6.4, -2.5, "#8E3245"), (6.8, -0.4, "#2D5A7B"), (-6.5, 3.2, "#B47A28")]):
        npc = create_mesh_cylinder(f"ThimphuNPC_{idx}", 0.24, 1.55, segments=10, loc=(nx, ny, 0.22), mat=make_toon_material(f"BhuNPC_{idx}", hcol, tex_type="fabric"), col=col_fx, outline_tier="clutter")
        for f in (START_F, 1050, END_F):
            npc.location.z = 0.22 + abs(math.sin(f * 0.12 + idx)) * 0.06
            npc.keyframe_insert("location", frame=f)

    # 5) CONTINUOUS 3D CAMERA RIG
    cam_obj, _ = build_animated_camera(scene, CAMERA_KEYFRAMES, START_F, END_F)

    # 6) 2.5D HYBRID PYTHON CHARACTERS (Tashi inside Octagon Booth + Raka clumsily imitating on sidewalk!)
    lipsync = load_vo_lipsync(fps=30)

    def tashi_state(f: int):
        t = f / 30.0
        # Graceful rhythmic orchestral traffic-conducting sweeps with crisp white gloves!
        sw = math.sin(t * 4.2)
        if f >= 1184:
            # Grand match-cut sweeping gesture across lens!
            u = min(1.0, (f - 1184) / 16.0)
            return {"pos": (0.0, 0.0, booth_z), "facing_yaw": 0.0, "animation": "free", "torso_lean_deg": -6.0 + u * 14.0, "right_hand_target": (98 - u * 165, 198, 44), "left_hand_target": (-76, 224, 34), "eyes": "happy"}
        return {
            "pos": (0.0, 0.0, booth_z),
            "facing_yaw": 0.0,
            "visible": f >= 1042,
            "animation": "free",
            "pelvis_y": math.sin(t * 4.2) * 2.5,
            "torso_lean_deg": sw * 4.0,
            "head_tilt_deg": -sw * 4.0,
            "right_hand_target": (88 + sw * 16, 188 - abs(sw) * 20, 40),
            "left_hand_target": (-84 + sw * 18, 206 + sw * 18, 38),
            "eyes": "honey_oval",
        }

    def raka_state(f: int):
        t = f / 30.0
        mo = lipsync[f] if f < len(lipsync) else 0.0
        # Raka standing on sidewalk trying to imitate Tashi's elegant sweeps — stiff & hilarious!
        jerk = 1.0 if int(t * 4) % 2 == 0 else -1.0
        return {
            "pos": (4.7, -1.7, 0.22),
            "facing_yaw": -35.0,
            "visible": f >= 1085,
            "animation": "free",
            "pelvis_y": 6.0 if jerk > 0 else -2.0,
            "torso_lean_deg": jerk * 9.0,
            "head_tilt_deg": -jerk * 11.0,
            "eyes": "asymmetric",
            "sweat_drop": True,
            "mouth_open": mo,
            "right_hand_target": (94 * jerk, 185, 36),
            "left_hand_target": (-84 * jerk, 232, 34),
        }

    frames = list(frames_for_sprites) if frames_for_sprites is not None else list(range(START_F, END_F + 1))
    tashi_dir = render_character_frames_for_scene(SCENE_NAME, "tashi", TashiCharacter, frames, CAMERA_KEYFRAMES, tashi_state)
    raka_dir = render_character_frames_for_scene(SCENE_NAME, "raka", RakaCharacter, frames, CAMERA_KEYFRAMES, raka_state)

    tashi_obj, tashi_tex = create_character_billboard_in_blender("Tashi", tashi_dir, START_F, END_F, cam_obj, tashi_state, height_m=1.82, tint_hex="#FFF8E8", tint_strength=0.08, col=col_chars, single_frame_override=single_frame_override)
    raka_obj, raka_tex = create_character_billboard_in_blender("Raka", raka_dir, START_F, END_F, cam_obj, raka_state, height_m=1.74, tint_hex="#FFF8E8", tint_strength=0.08, col=col_chars, single_frame_override=single_frame_override)

    return scene, {"tashi": (tashi_obj, tashi_tex, tashi_dir), "raka": (raka_obj, raka_tex, raka_dir)}
