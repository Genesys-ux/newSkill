"""
scene_04_giethoorn.py — Location 4: Desa Giethoorn, Belanda ("Venice of the North")
Frames 1202..1542 (40.07s .. 51.40s @ 30fps)
Real References: Narrow car-free winding Dutch canal (zero asphalt!), manicured grass banks,
high arched wooden pedestrian footbridges, 18th-century Dutch farmhouses with thick rounded
thatched reed roofs (rietdak) & dark green shutters, low silent electric whisper boat (fluisterboot),
waterside wooden mailboxes on posts, pink & blue hydrangeas, parked bicycles, swimming duck family,
Anouk tossing brown twine parcel accurately into mailbox -> mailbox match-cut to shika-senbei!
"""

import math
import random
import bpy
import bmesh

from timeline import SCENES, CUES
from style_engine import (
    reset_scene, configure_render, ensure_collection, make_toon_material,
    add_ink_outline, setup_painterly_world, add_god_ray_shafts,
    create_mesh_box, create_mesh_cylinder, create_displaced_terrain,
    scatter_micro_clutter,
    animate_popup, animate_assembly, animate_procedural_wave, animate_architectural_buildup,
    build_animated_camera,
)
from char_bridge import (
    load_vo_lipsync, render_character_frames_for_scene, create_character_billboard_in_blender,
)
from raka_character import RakaCharacter
from anouk_character import AnoukCharacter


SCENE_NAME = "scene_04_giethoorn"
START_F = SCENES[SCENE_NAME]["start"]   # 1202
END_F = SCENES[SCENE_NAME]["end"]       # 1542

# 6+ Continuous 3D Camera Movements: Low Canal Glide -> Under Arched Footbridge -> Boat Parallel Track -> Parcel Toss -> Mailbox Snap-Open!
CAMERA_KEYFRAMES = [
    # 1202..1265: Low golden tracking glide skimming just above shimmering canal water
    (1202, (0.2, -14.5, 1.35), (0.0,  -4.0, 1.45), 25.0, "snap"),
    (1265, (-0.5, -10.2, 1.65), (0.0,  -1.0, 1.60), 25.0, "expo"),
    # 1265..1355: Glide gracefully UNDER the high arched wooden footbridge with strong 3D parallax!
    (1355, (0.4,  -4.8, 1.55), (0.0,   4.5, 1.50), 24.0, "expo"),
    # 1355..1445: Smooth parallel tracking shot gliding right alongside Anouk's electric whisper boat & ducks!
    (1445, (-2.6,  1.2, 1.95), (0.2,   4.8, 1.35), 27.0, "overshoot"),
    # 1445..1508: Follow Anouk tossing brown twine parcel accurately into waterside wooden mailbox!
    (1508, (-1.2,  5.2, 2.05), (2.4,   7.5, 1.35), 31.0, "expo"),
    # 1508..1542: Snappy push-in right into the opening mailbox lid revealing stacked crackers!
    (1542, (1.65,  6.7, 1.42), (2.55,  7.55, 1.35), 36.0, "snap"),
]


def _build_thatched_cottage(name, loc, rot_z, brick_hex, col):
    """Real Giethoorn 18th-century Dutch farmhouse with thick rounded thatched reed roof (rietdak) & dark green shutters."""
    mat_brick = make_toon_material(f"DutchBrick_{brick_hex}", brick_hex, tex_type="brick", tex_scale=7.0)
    mat_reed = make_toon_material("ThatchedReedRoof", "#8C7450", tex_type="reed", tex_scale=7.0, tex_contrast=0.28)
    mat_shutter = make_toon_material("DutchGreenShutter", "#1E4B35", tex_type="wood", tex_scale=6.0)
    mat_white = make_toon_material("DutchCreamTrim", "#F5F0E2", tex_type="painted", tex_scale=4.0)
    mat_win = make_toon_material("CottageGlass", "#F7DC9E", emit_strength=0.95)

    parent = bpy.data.objects.new(name, None)
    parent.location = loc
    parent.rotation_euler = (0, 0, rot_z)
    col.objects.link(parent)

    body = create_mesh_box(f"{name}_body", (5.2, 3.8, 2.3), loc=(0, 0, 0), mat=mat_brick, col=col, bevel=0.05, outline_tier="context")
    body.parent = parent
    # Thick steeply pitched rounded thatched reed roof (rietdak!)
    roof1 = create_mesh_box(f"{name}_thatch1", (5.9, 4.5, 1.45), loc=(0, 0, 2.1), mat=mat_reed, col=col, bevel=0.55, outline_tier="context")
    roof2 = create_mesh_box(f"{name}_thatch2", (5.5, 2.8, 1.15), loc=(0, 0, 3.05), mat=mat_reed, col=col, bevel=0.52, outline_tier="context")
    chim = create_mesh_box(f"{name}_chim", (0.65, 0.65, 1.2), loc=(1.4, 0.2, 3.8), mat=mat_brick, col=col, bevel=0.04, outline_tier="context")
    for o in (roof1, roof2, chim):
        o.parent = parent
    # Crisp white-framed Dutch windows + dark green painted shutters!
    for wx in (-1.4, 0.0, 1.4):
        wf = create_mesh_box(f"{name}_wf_{wx}", (0.82, 0.12, 0.92), loc=(wx, -1.92, 0.85), mat=mat_white, col=col, bevel=0.02, outline_tier="clutter")
        wg = create_mesh_box(f"{name}_wg_{wx}", (0.62, 0.08, 0.72), loc=(wx, -1.96, 0.95), mat=mat_win, col=col, bevel=0.01, outline_tier="none")
        sh_l = create_mesh_box(f"{name}_shL_{wx}", (0.28, 0.08, 0.92), loc=(wx - 0.56, -1.94, 0.85), mat=mat_shutter, col=col, bevel=0.02, outline_tier="none")
        sh_r = create_mesh_box(f"{name}_shR_{wx}", (0.28, 0.08, 0.92), loc=(wx + 0.56, -1.94, 0.85), mat=mat_shutter, col=col, bevel=0.02, outline_tier="none")
        for o in (wf, wg, sh_l, sh_r):
            o.parent = parent
    return parent


def _build_arched_footbridge(name, loc_y, col):
    """Authentic high humpbacked Giethoorn wooden pedestrian footbridge arching cleanly over canal!"""
    mat_wood = make_toon_material("GiethoornBridgeWood", "#5A3D2B", tex_type="wood", tex_scale=6.5)
    mat_rail = make_toon_material("BridgeCreamRail", "#EFE8D8", tex_type="wood", tex_scale=5.0)
    fnd, walls, roof, fac = [], [], [], []
    # Arched deck planks spanning X = -3.4 .. +3.4 (height peak = 2.45m so boat glides cleanly underneath!)
    for i in range(11):
        u = i / 10.0
        px = -3.3 + u * 6.6
        pz = 0.25 + math.sin(u * math.pi) * 2.15
        slope = math.cos(u * math.pi) * 0.56
        plank = create_mesh_box(
            f"{name}_plank_{i}", (0.68, 1.55, 0.16), loc=(px, loc_y, pz),
            rot=(0, -slope, 0), mat=mat_wood, col=col, bevel=0.02, outline_tier="hero",
        )
        if i in (0, 10):
            fnd.append(plank)
        else:
            walls.append(plank)
        # Side wooden handrail posts
        if i % 2 == 0:
            for sy in (-0.72, 0.72):
                post = create_mesh_cylinder(f"{name}_post_{i}_{sy}", 0.055, 0.92, segments=8, loc=(px, loc_y + sy, pz + 0.12), mat=mat_rail, col=col, outline_tier="context")
                fac.append(post)
    # Curved top timber railings on both sides
    for sy in (-0.72, 0.72):
        for i in range(10):
            u = (i + 0.5) / 10.0
            px = -3.3 + u * 6.6
            pz = 1.15 + math.sin(u * math.pi) * 2.15
            slope = math.cos(u * math.pi) * 0.56
            rail = create_mesh_box(f"{name}_rail_{sy}_{i}", (0.72, 0.09, 0.09), loc=(px, loc_y + sy, pz), rot=(0, -slope, 0), mat=mat_rail, col=col, bevel=0.02, outline_tier="hero")
            roof.append(rail)
    return fnd, walls, roof, fac


def _build_duck(name, loc, scale_s, col):
    """Stylized 3D canal duck with ripples."""
    mat_body = make_toon_material("DuckFeather", "#F2ECE1", tex_type="painted")
    mat_head = make_toon_material("DuckMallardHead", "#216948", tex_type="painted")
    mat_beak = make_toon_material("DuckBeak", "#F59E0B", tex_type="painted")
    d = bpy.data.objects.new(name, None)
    d.location = loc
    d.scale = (scale_s, scale_s, scale_s)
    col.objects.link(d)
    b = create_mesh_box(f"{name}_b", (0.28, 0.44, 0.22), loc=(0, 0, 0.02), mat=mat_body, col=col, bevel=0.09, outline_tier="context"); b.parent = d
    h = create_mesh_box(f"{name}_h", (0.18, 0.18, 0.20), loc=(0, 0.22, 0.18), mat=mat_head, col=col, bevel=0.07, outline_tier="context"); h.parent = d
    bk = create_mesh_box(f"{name}_bk", (0.10, 0.14, 0.06), loc=(0, 0.34, 0.22), mat=mat_beak, col=col, bevel=0.02, outline_tier="none"); bk.parent = d
    return d


def build_scene(width=720, height=1280, samples=12, frames_for_sprites=None, single_frame_override=None):
    scene = reset_scene()
    configure_render(scene, width=width, height=height, fps=30, samples=samples, start_frame=START_F, end_frame=END_F)

    col_env = ensure_collection("01_Environment")
    col_hero = ensure_collection("02_HeroProps")
    col_ctx = ensure_collection("03_ContextProps")
    col_clut = ensure_collection("04_MicroClutter")
    col_fx = ensure_collection("05_FX_Living")
    col_chars = ensure_collection("06_Characters")

    # Soft Golden Afternoon sunlight filtering through weeping willows!
    setup_painterly_world(
        scene,
        zenith_hex="#3472A8",
        mid_hex="#7CB4D6",
        horizon_hex="#FCE0AC",
        cloud_hex="#FFF8E8",
        sun_hex="#FFE2A4",
        sun_energy=4.6,
        sun_rot_deg=(68, -14, -52),
        fill_hex="#7FB8D8",
        fill_energy=1.30,
        fog_density=0.0032,
        fog_hex="#E5DFC8",
    )
    add_god_ray_shafts(col_fx, origin=(-4.5, 4.0, 9.0), direction_deg=(58, -18, -42), count=3, length=16.0, width=1.6, hex_color="#FFE8A8", strength=0.28)

    mat_water = make_toon_material("GiethoornCanal", "#246B6E", tex_type="water", tex_scale=9.0, tex_contrast=0.26, shadow_factor=0.45, highlight_boost=0.28)
    mat_grass = make_toon_material("DutchLawnGrass", "#4A8A44", tex_type="foliage", tex_scale=8.0, tex_contrast=0.22)
    mat_boat_w = make_toon_material("FluisterbootWood", "#8C5430", tex_type="wood", tex_scale=6.0)
    mat_boat_trim = make_toon_material("FluisterbootCream", "#F2EAD8", tex_type="painted")
    mat_mbox = make_toon_material("DutchMailboxWood", "#2B4A38", tex_type="wood", tex_scale=5.0)
    mat_parcel = make_toon_material("BrownParcel", "#B88450", tex_type="painted", tex_scale=6.0)
    mat_hyd_b = make_toon_material("HydrangeaBlue", "#5B8CE8", tex_type="foliage", tex_scale=7.0)
    mat_hyd_p = make_toon_material("HydrangeaPink", "#E878A2", tex_type="foliage", tex_scale=7.0)
    mat_willow = make_toon_material("WillowCanopy", "#5D9442", tex_type="foliage", tex_scale=6.0)
    mat_trunk = make_toon_material("WillowTrunk", "#5C4332", tex_type="wood", tex_scale=6.0)
    mat_cracker = make_toon_material("MatchSenbei", "#D99C54", tex_type="painted", tex_scale=7.0)

    # 1) Winding Narrow Canal + Manicured Green Grass Banks (ZERO Asphalt!)
    canal = create_displaced_terrain(
        "CanalWater", 12.0, 72.0, subdiv=32,
        height_fn=lambda x, y: math.sin(y * 1.4 + x * 0.8) * 0.035,
        mat=mat_water, col=col_env,
    )
    canal.location = (0.0, 4.0, 0.0)
    # Left & Right manicured grass banks + wooden canal retaining boards
    bank_l = create_displaced_terrain("CanalBankLeft", 16.0, 72.0, subdiv=24, height_fn=lambda x, y: 0.35 + math.sin(y * 0.25) * 0.08, mat=mat_grass, col=col_env)
    bank_l.location = (-10.4, 4.0, 0.0)
    bank_r = create_displaced_terrain("CanalBankRight", 16.0, 72.0, subdiv=24, height_fn=lambda x, y: 0.35 + math.cos(y * 0.25) * 0.08, mat=mat_grass, col=col_env)
    bank_r.location = (10.4, 4.0, 0.0)
    create_mesh_box("BankRetainL", (0.22, 68.0, 0.55), loc=(-2.5, 4.0, -0.15), mat=mat_boat_w, col=col_env, bevel=0.02, outline_tier="context")
    create_mesh_box("BankRetainR", (0.22, 68.0, 0.55), loc=(2.5, 4.0, -0.15), mat=mat_boat_w, col=col_env, bevel=0.02, outline_tier="context")

    # 2) LAYER 1 HERO PROPS (10%): Arched Wooden Footbridges + Electric Whisper Boat + Waterside Mailbox + Parcel!
    # Bridge 1 (foreground/midground bridge the camera & boat pass underneath!)
    b1_f, b1_w, b1_r, b1_fa = _build_arched_footbridge("FootbridgeMain", -6.2, col_hero)
    # Bridge 2 (midground/background vertical breaker bridge — Architectural Build-up @ 1450 before "jembatan kayu" @ 1468!)
    b2_f, b2_w, b2_r, b2_fa = _build_arched_footbridge("FootbridgeFar", 11.8, col_hero)
    animate_architectural_buildup(b2_f, b2_w, b2_r, b2_fa, start_f=CUES["jembatan_kayu"] - 18, total_dur_f=26)

    # Electric Whisper Boat (fluisterboot) gliding silently along Y = -10 -> +7.0!
    boat_grp = bpy.data.objects.new("ElectricWhisperBoat", None)
    col_hero.objects.link(boat_grp)
    hull = create_mesh_box("BoatHull", (1.65, 4.1, 0.58), loc=(0, 0, 0.0), mat=mat_boat_w, col=col_hero, bevel=0.18, outline_tier="hero")
    gunwale = create_mesh_box("BoatTrim", (1.72, 4.2, 0.12), loc=(0, 0, 0.52), mat=mat_boat_trim, col=col_hero, bevel=0.04, outline_tier="hero")
    bench_f = create_mesh_box("BoatBenchBow", (1.45, 0.55, 0.34), loc=(0, 1.35, 0.16), mat=mat_boat_w, col=col_hero, bevel=0.04, outline_tier="context")
    motor = create_mesh_box("ElectricMotor", (0.32, 0.42, 0.48), loc=(0, -2.05, 0.28), mat=make_toon_material("WhisperMotor", "#22C7E5", tex_type="metal"), col=col_hero, bevel=0.06, outline_tier="hero")
    for o in (hull, gunwale, bench_f, motor):
        o.parent = boat_grp

    def boat_y_at(f: int) -> float:
        u = (f - START_F) / max(1.0, float(END_F - START_F))
        return -7.8 + u * 14.4

    for f in range(START_F, END_F + 1, 6):
        by = boat_y_at(f)
        boat_grp.location = (0.0, by, 0.04 + math.sin(f * 0.14) * 0.03)
        boat_grp.rotation_euler = (math.sin(f * 0.14) * 0.02, math.cos(f * 0.11) * 0.025, 0.0)
        boat_grp.keyframe_insert("location", frame=f)
        boat_grp.keyframe_insert("rotation_euler", frame=f)

    # Hero Waterside Wooden Mailbox Row right on right canal edge (Y = 7.55, target for Anouk's parcel!)
    for idx, my in enumerate([6.4, 7.55, 8.7]):
        create_mesh_cylinder(f"MailboxPost_{idx}", 0.07, 1.15, segments=8, loc=(2.55, my, 0.25), mat=mat_boat_w, col=col_hero, outline_tier="hero")
        mb = create_mesh_box(f"MailboxBody_{idx}", (0.48, 0.58, 0.44), loc=(2.55, my, 1.25), mat=mat_mbox, col=col_hero, bevel=0.06, outline_tier="hero")
        if idx == 1:
            # Hero match-cut mailbox lid that snaps open revealing stacked round shika-senbei crackers!
            lid = create_mesh_box("HeroMailboxLid", (0.52, 0.62, 0.10), loc=(2.55, my, 1.68), mat=mat_boat_trim, col=col_hero, bevel=0.03, outline_tier="hero")
            lid.rotation_euler = (0, 0, 0)
            lid.keyframe_insert("rotation_euler", frame=1516)
            lid.rotation_euler = (0, math.radians(-105), 0)
            lid.keyframe_insert("rotation_euler", frame=1532)
            # Match-cut crackers popping inside open mailbox!
            for ci in range(4):
                cr = create_mesh_cylinder(f"MatchCracker_{ci}", 0.16, 0.035, segments=14, loc=(2.55, my, 1.38 + ci * 0.045), mat=mat_cracker, col=col_hero, outline_tier="hero")
                cr.scale = (0.01, 0.01, 0.01); cr.keyframe_insert("scale", frame=1518)
                cr.scale = (1.8, 1.8, 1.8); cr.keyframe_insert("scale", frame=1542)

    # Flying Brown Twine-Tied Parcel tossed accurately by Anouk (@ frames 1485..1518)!
    parcel = create_mesh_box("FlyingParcel", (0.34, 0.26, 0.20), loc=(0.3, 4.2, 1.45), mat=mat_parcel, col=col_hero, bevel=0.03, outline_tier="hero")
    for f, loc_p, rot_p in [
        (1480, (0.3, 4.2, 1.45), (0, 0, 0)),
        (1498, (1.45, 5.9, 2.75), (1.8, 2.2, 1.2)),
        (1516, (2.45, 7.55, 1.52), (3.1, 4.4, 2.4)),
    ]:
        parcel.location = loc_p
        parcel.rotation_euler = rot_p
        parcel.keyframe_insert("location", frame=f)
        parcel.keyframe_insert("rotation_euler", frame=f)

    # 3) LAYER 2 STORYTELLING PROPS (30%): Row of Thatched Dutch Cottages (Procedural Staggered Wave!) + Hydrangeas + Willows + Bikes!
    cottages = []
    cottage_specs = [
        ("CottageL1", (-6.8, -5.5, 0.35), math.radians(-90), "#A64B38"),
        ("CottageR1", ( 6.8, -2.0, 0.35), math.radians( 90), "#C48A5A"),
        ("CottageL2", (-6.8,  4.2, 0.35), math.radians(-90), "#944234"),
        ("CottageR2", ( 6.8,  7.6, 0.35), math.radians( 90), "#B56A48"),
        ("CottageL3", (-6.8, 14.0, 0.35), math.radians(-90), "#A64B38"),
    ]
    for cname, cloc, crot, bhex in cottage_specs:
        cottages.append(_build_thatched_cottage(cname, cloc, crot, bhex, col_ctx))
    animate_procedural_wave(cottages, start_f=CUES["desa_giethoorn"] - 16, stagger_f=4, dur_f=18, drop_z=2.0)

    # Weeping Willow Trees framing canal (Foreground framing & vertical breakers!)
    for idx, (tx, ty) in enumerate([(-3.5, -10.5), (3.8, -4.0), (-3.8, 1.2), (3.9, 10.5)]):
        create_mesh_cylinder(f"WillowTrunk_{idx}", 0.24, 3.8, segments=8, loc=(tx, ty, 0.3), mat=mat_trunk, col=col_ctx, outline_tier="context", radius_top=0.14)
        can = create_mesh_cylinder(f"WillowCrown_{idx}", 2.2, 2.8, segments=10, loc=(tx, ty, 3.0), mat=mat_willow, col=col_ctx, outline_tier="context", radius_top=0.6)
        # Gentle breeze sway
        for f in (START_F, 1370, END_F):
            can.rotation_euler = (math.sin(f * 0.08 + idx) * 0.05, math.cos(f * 0.06 + idx) * 0.05, 0)
            can.keyframe_insert("rotation_euler", frame=f)

    # Blooming Blue & Pink Hydrangea Bush Clusters along both manicured banks!
    hyd_rng = random.Random(404)
    for i in range(18):
        side = -1 if i % 2 == 0 else 1
        hx = side * hyd_rng.uniform(3.0, 4.4)
        hy = -10.0 + i * 1.4
        create_mesh_box(f"Hydrangea_{i}", (0.68, 0.68, 0.56), loc=(hx, hy, 0.32), mat=mat_hyd_b if i % 3 else mat_hyd_p, col=col_ctx, bevel=0.22, outline_tier="clutter")

    # 4) LAYER 3 MICRO CLUTTER & LIVING BUSY ENVIRONMENT: Family of Swimming 3D Ducks + Canal Reeds!
    for di, (dx, d_off, sc) in enumerate([(0.95, 2.8, 1.0), (1.15, 2.1, 0.62), (0.82, 1.7, 0.58)]):
        duck = _build_duck(f"CanalDuck_{di}", (dx, -4.0 + d_off, 0.02), sc, col_fx)
        for f in range(START_F, END_F + 1, 10):
            u = (f - START_F) / max(1.0, float(END_F - START_F))
            duck.location = (dx + math.sin(f * 0.1 + di) * 0.18, -5.5 + d_off + u * 13.5, 0.02 + math.sin(f * 0.25 + di) * 0.025)
            duck.keyframe_insert("location", frame=f)

    tmpl_reed = create_mesh_cylinder("TmplReed", 0.04, 0.65, segments=5, loc=(0, 0, -50), mat=mat_willow, col=col_clut, outline_tier="none", radius_top=0.01)
    scatter_micro_clutter(
        "CanalReeds", [tmpl_reed], bank_l,
        cluster_centers=[(-3.0, -7.0), (-3.0, -1.5), (-3.0, 4.5), (-3.0, 9.5)],
        per_cluster=9, cluster_radius=0.9, col=col_clut, seed=44, embed=0.05,
    )

    # 5) CONTINUOUS 3D CAMERA RIG
    cam_obj, _ = build_animated_camera(scene, CAMERA_KEYFRAMES, START_F, END_F)

    # 6) 2.5D HYBRID PYTHON CHARACTERS (Anouk steering stern + tossing parcel, Raka sitting happily on bow!)
    lipsync = load_vo_lipsync(fps=30)

    def anouk_state(f: int):
        t = f / 30.0
        by = boat_y_at(f)
        if f >= 1475:
            # Nimble dynamic parcel toss toward right bank mailbox!
            u = min(1.0, (f - 1475) / 20.0)
            return {"pos": (0.12, by - 1.15, 0.34), "facing_yaw": -42.0, "animation": "free", "torso_lean_deg": -5.0 + u * 12.0, "cape_sway": 18.0, "right_hand_target": (88, 220 - u * 56, 40), "left_hand_target": (-48, 272, 26), "eyes": "happy"}
        return {
            "pos": (0.12, by - 1.15, 0.34),
            "facing_yaw": -12.0,
            "animation": "free",
            "pelvis_y": math.sin(t * 3.0) * 2.5,
            "cape_sway": 14.0 + math.sin(t * 5.0) * 6.0,
            "right_hand_target": (62, 268, 28),
            "left_hand_target": (-52, 268, 28),
            "eyes": "honey_oval",
        }

    def raka_state(f: int):
        t = f / 30.0
        by = boat_y_at(f)
        mo = lipsync[f] if f < len(lipsync) else 0.0
        return {
            "pos": (-0.15, by + 1.15, 0.36),
            "facing_yaw": 18.0,
            "animation": "free",
            "pelvis_y": 14.0 + math.sin(t * 4.5) * 3.0,  # Sitting happily on bow dangling feet!
            "torso_lean_deg": 4.0,
            "mouth_open": mo,
            "eyes": "happy",
            "right_hand_target": (82, 212 + math.sin(t * 4.0) * 8, 36),
            "left_hand_target": (-54, 276, 26),
        }

    frames = list(frames_for_sprites) if frames_for_sprites is not None else list(range(START_F, END_F + 1))
    anouk_dir = render_character_frames_for_scene(SCENE_NAME, "anouk", AnoukCharacter, frames, CAMERA_KEYFRAMES, anouk_state)
    raka_dir = render_character_frames_for_scene(SCENE_NAME, "raka", RakaCharacter, frames, CAMERA_KEYFRAMES, raka_state)

    anouk_obj, anouk_tex = create_character_billboard_in_blender("Anouk", anouk_dir, START_F, END_F, cam_obj, anouk_state, height_m=1.78, tint_hex="#FFF2D2", tint_strength=0.10, col=col_chars, single_frame_override=single_frame_override)
    raka_obj, raka_tex = create_character_billboard_in_blender("Raka", raka_dir, START_F, END_F, cam_obj, raka_state, height_m=1.74, tint_hex="#FFF2D2", tint_strength=0.10, col=col_chars, single_frame_override=single_frame_override)

    return scene, {"anouk": (anouk_obj, anouk_tex, anouk_dir), "raka": (raka_obj, raka_tex, raka_dir)}
