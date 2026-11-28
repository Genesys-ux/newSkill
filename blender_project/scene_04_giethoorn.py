"""
scene_04_giethoorn.py (v3 Studio Overhaul) — Location 4: Desa Giethoorn, Belanda ("Venice of the North")
Frames 1202..1542 (40.07s .. 51.40s @ 30fps)
Revisions Applied:
  - INTERACTION #3 VERIFIED (00:40-00:50): Raka, Anouk AND FlyingParcel are PHYSICALLY PARENTED to `Boat_Root`
    (Raka & Anouk via `parent_obj=boat_grp`, Parcel via real `CHILD_OF` constraint releasing at f=1478!)
    -> 100% IMPOSSIBLE for characters to be left behind in the canal!
  - SIMULTANEOUS WIDE-MEDIUM MAILBOX TOSS (00:48-00:50): Frames BOTH the whisper boat (Anouk swinging arm + Raka)
    AND the open hollow waterside mailbox together as the twine parcel follows a true physical gravity parabola
    straight into the open mailbox mouth!
  - Modular Upgraded Whisper Boat (floorboards, cushioned benches, rudder, tiller, bow cleat & coiled mooring rope)
    & Detailed 18th-Century Dutch Farmhouses (stone plinth, paneled door, white mullions, shutters, curved reed roof, dormer & chimney)!
  - CLOSED CANAL HORIZON: Far curving tree-lined canal bend, 3rd distant bridge, cottages & golden afternoon Mist Pass!
  - Uniform 2.5D Python Dutch Villager NPCs (`NPC_Dutch_1` walking over FootbridgeMain, `NPC_Dutch_2` gardening on bank)!
  - Thin GP Line Art (`hero=3`, `ctx=1`) + Light-Path Golden Afternoon Sky + Low 21° Sun + AO Contact Shadows!
"""

import math
import random
import bpy
import bmesh
from mathutils import Matrix

from timeline import SCENES, CUES
from style_engine import (
    reset_scene, configure_render, ensure_collection, make_toon_material,
    setup_painterly_world, setup_grease_pencil_line_art,
    create_mesh_box, create_mesh_cylinder, create_mesh_ellipsoid,
    create_displaced_terrain, scatter_micro_clutter, set_visibility_window,
    animate_procedural_wave, animate_architectural_buildup,
    build_animated_camera, add_chunky_bevel,
)
from asset_library import (
    build_stylized_tree, build_hydrangea_cluster,
    build_stylized_boat, build_organic_duck, build_stylized_bicycle,
)
from char_bridge import (
    load_vo_lipsync, render_character_frames_for_scene, create_character_billboard_in_blender,
)
from raka_character import RakaCharacter
from anouk_character import AnoukCharacter
from npc_25d_factory import NPC_Dutch_1, NPC_Dutch_2


SCENE_NAME = "scene_04_giethoorn"
START_F = SCENES[SCENE_NAME]["start"]   # 1202
END_F = SCENES[SCENE_NAME]["end"]       # 1542


def boat_y_at(f: float) -> float:
    if f <= START_F:
        return -7.2
    if f <= 1472:
        u = (f - START_F) / float(1472 - START_F)
        return -7.2 + u * 12.3   # -7.2 -> +5.1 (passes right under FootbridgeMain @ Y=-0.8 around f=1342!)
    if f <= 1516:
        u = (f - 1472) / float(1516 - 1472)
        return 5.1 + u * 0.85    # +5.1 -> +5.95
    u = min(1.0, (f - 1516) / max(1.0, float(END_F - 1516)))
    return 5.95 + u * 0.25


# Boat-Locked Leading Camera + SIMULTANEOUS Boat & Open Mailbox Framing (f=1472..1508)!
CAMERA_KEYFRAMES = [
    (1202, (-1.35, -2.05, 1.85), (0.0,  -7.1, 1.18), 25.0, "linear"),
    (1265, (-0.55,  0.95, 1.70), (0.0,  -4.2, 1.18), 25.0, "linear"),
    # 1342: Boat with Raka & Anouk parented cleanly on deck glides right under FootbridgeMain (Y=-0.8)!
    (1342, ( 0.90,  4.45, 1.82), (0.0,  -0.7, 1.24), 25.0, "linear"),
    (1418, (-1.85,  7.75, 1.98), (0.10,  2.8, 1.22), 25.0, "linear"),
    # 1472..1508: WIDE-MEDIUM 2-SHOT framing BOTH Whisper Boat (Anouk + Raka) LEFT & Open Hollow Mailbox RIGHT simultaneously!
    (1472, (-1.65, 10.25, 2.15), (0.95,  5.75, 1.38), 24.0, "linear"),
    (1504, (-1.45, 10.35, 2.12), (1.15,  6.15, 1.42), 24.0, "linear"),
    # 1508..1542: Snappy push-in peering directly into open hollow mailbox revealing round shika-senbei crackers!
    (1542, ( 1.12,  7.50, 1.50), (2.45,  6.95, 1.40), 35.0, "snap"),
]


def _build_thatched_cottage(name, loc, rot_z, brick_hex, col):
    """Modular 18th-century Giethoorn Farmhouse: stone foundation, paneled door, recessed white mullion windows, green shutters, curved reed gable roof, eyebrow dormer & brick chimney!"""
    mat_brick = make_toon_material(f"DutchBrick_{brick_hex}", brick_hex, tex_type="brick", tex_scale=4.2, shadow_factor=0.30)
    mat_plinth = make_toon_material("DutchFoundStone", "#6A6660", tex_type="stone", tex_scale=2.6, shadow_factor=0.28)
    mat_reed = make_toon_material("ThatchedReedRoof", "#8A714E", tex_type="reed", tex_scale=2.8, tex_contrast=0.20, shadow_factor=0.30)
    mat_shutter = make_toon_material("DutchGreenShutter", "#1E5236", tex_type="wood", tex_scale=2.2, shadow_factor=0.28)
    mat_white = make_toon_material("DutchCreamTrim", "#F5F0E2", tex_type="painted", tex_contrast=0.05, shadow_factor=0.40)
    mat_door = make_toon_material("DutchFrontDoor", "#245940", tex_type="wood", tex_scale=2.2)
    mat_win = make_toon_material("CottageGlassWarm", "#FCE2A4", emit_strength=1.05)

    parent = bpy.data.objects.new(name, None)
    parent.location = loc
    parent.rotation_euler = (0, 0, rot_z)
    col.objects.link(parent)

    plinth = create_mesh_box(f"{name}_plinth", (5.65, 4.25, 0.36), loc=(0, 0, 0), mat=mat_plinth, col=col, bevel=0.03)
    body = create_mesh_box(f"{name}_body", (5.45, 4.05, 2.25), loc=(0, 0, 0.34), mat=mat_brick, col=col, bevel=0.05)
    plinth.parent = parent; body.parent = parent

    # Steeply pitched rounded hipped thatched reed roof (rietdak!)
    bm = bmesh.new()
    rx, ry = 3.22, 2.52
    tx, ty = 2.18, 0.38
    z0, z1 = 2.42, 4.92
    v = [
        bm.verts.new((-rx, -ry, z0)), bm.verts.new((rx, -ry, z0)),
        bm.verts.new((rx,  ry, z0)),  bm.verts.new((-rx, ry, z0)),
        bm.verts.new((-tx, -ty, z1)), bm.verts.new((tx, -ty, z1)),
        bm.verts.new((tx,  ty, z1)),  bm.verts.new((-tx, ty, z1)),
    ]
    for f_idx in [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7), (3, 2, 1, 0)]:
        bm.faces.new([v[k] for k in f_idx])
    rm = bpy.data.meshes.new(f"{name}_thatch_m")
    bm.to_mesh(rm); bm.free()
    roof = bpy.data.objects.new(f"{name}_thatch", rm)
    roof.data.materials.append(mat_reed)
    col.objects.link(roof)
    add_chunky_bevel(roof, width=0.28, segments=3)
    roof.parent = parent

    dorm = create_mesh_box(f"{name}_dorm", (1.38, 0.98, 1.08), loc=(0, -1.68, 2.72), mat=mat_white, col=col, bevel=0.04)
    dorm_cap = create_mesh_ellipsoid(f"{name}_dormcap", (0.90, 0.68, 0.36), subdiv=2, loc=(0, -1.75, 3.82), mat=mat_reed, col=col)
    dorm_gl = create_mesh_box(f"{name}_dormgl", (0.88, 0.08, 0.74), loc=(0, -2.18, 2.86), mat=mat_win, col=col, bevel=0.01)
    chim = create_mesh_box(f"{name}_chim", (0.64, 0.64, 1.40), loc=(1.38, 0.25, 4.35), mat=mat_brick, col=col, bevel=0.04)
    chim_cap = create_mesh_box(f"{name}_chimcap", (0.78, 0.78, 0.14), loc=(1.38, 0.25, 5.72), mat=mat_plinth, col=col, bevel=0.02)
    door_fr = create_mesh_box(f"{name}_dfr", (1.16, 0.14, 1.98), loc=(0.0, -2.04, 0.34), mat=mat_white, col=col, bevel=0.02)
    door = create_mesh_box(f"{name}_door", (0.94, 0.14, 1.84), loc=(0.0, -2.07, 0.34), mat=mat_door, col=col, bevel=0.025)
    for o in (dorm, dorm_cap, dorm_gl, chim, chim_cap, door_fr, door):
        o.parent = parent

    for wx in (-1.68, 1.68):
        wf = create_mesh_box(f"{name}_wf_{wx}", (0.98, 0.14, 1.06), loc=(wx, -2.04, 1.08), mat=mat_white, col=col, bevel=0.02)
        sill = create_mesh_box(f"{name}_sill_{wx}", (1.12, 0.22, 0.10), loc=(wx, -2.09, 1.02), mat=mat_plinth, col=col, bevel=0.015)
        wg = create_mesh_box(f"{name}_wg_{wx}", (0.76, 0.08, 0.84), loc=(wx, -2.09, 1.20), mat=mat_win, col=col, bevel=0.01)
        mull_v = create_mesh_box(f"{name}_mv_{wx}", (0.06, 0.10, 0.86), loc=(wx, -2.11, 1.19), mat=mat_white, col=col, bevel=0.01)
        mull_h = create_mesh_box(f"{name}_mh_{wx}", (0.78, 0.10, 0.06), loc=(wx, -2.11, 1.58), mat=mat_white, col=col, bevel=0.01)
        sh_l = create_mesh_box(f"{name}_shL_{wx}", (0.34, 0.09, 1.06), loc=(wx - 0.66, -2.07, 1.08), mat=mat_shutter, col=col, bevel=0.02)
        sh_r = create_mesh_box(f"{name}_shR_{wx}", (0.34, 0.09, 1.06), loc=(wx + 0.66, -2.07, 1.08), mat=mat_shutter, col=col, bevel=0.02)
        for o in (wf, sill, wg, mull_v, mull_h, sh_l, sh_r):
            o.parent = parent

    return parent


def _build_solid_arched_footbridge(name, loc_y, col):
    mat_wood = make_toon_material("GiethoornBridgeWood", "#63402A", tex_type="wood", tex_scale=2.2, shadow_factor=0.28)
    mat_rail = make_toon_material("BridgeCreamRail", "#F2EBDC", tex_type="wood", tex_scale=2.0, shadow_factor=0.40)
    mat_stone = make_toon_material("BridgeAbutStone", "#7D7870", tex_type="stone", tex_scale=2.6)
    fnd, walls, roof, fac = [], [], [], []

    def bridge_z(px: float) -> float:
        u = max(0.0, min(1.0, (px + 4.2) / 8.4))
        return 0.34 + (math.sin(u * math.pi) ** 1.15) * 2.48

    for sx in (-1, 1):
        fnd.append(create_mesh_box(f"{name}_abut_{sx}", (0.95, 1.95, 0.75), loc=(sx * 4.25, loc_y, -0.32), mat=mat_stone, col=col, bevel=0.05))
        for px_pile in (sx * 2.68, sx * 3.55):
            pz_top = bridge_z(px_pile)
            for sy in (-0.72, 0.72):
                fnd.append(create_mesh_cylinder(f"{name}_pile_{px_pile}_{sy}", 0.095, pz_top + 0.65, segments=10, loc=(px_pile, loc_y + sy, -0.60), mat=mat_wood, col=col))
            fnd.append(create_mesh_box(f"{name}_brace_{px_pile}", (0.16, 1.62, 0.16), loc=(px_pile, loc_y, pz_top - 0.18), mat=mat_wood, col=col, bevel=0.02))

    n_planks = 15
    for i in range(n_planks):
        u = i / float(n_planks - 1)
        px = -4.2 + u * 8.4
        pz = bridge_z(px)
        dz = bridge_z(min(4.2, px + 0.15)) - bridge_z(max(-4.2, px - 0.15))
        slope = math.atan2(dz, 0.30)
        walls.append(create_mesh_box(f"{name}_plank_{i}", (0.64, 1.65, 0.16), loc=(px, loc_y, pz), rot=(0, -slope, 0), mat=mat_wood, col=col, bevel=0.02))
        if i % 2 == 0 or i in (0, n_planks - 1):
            for sy in (-0.78, 0.78):
                post_h = 1.05 if i in (0, n_planks - 1) else 0.94
                post_r = 0.075 if i in (0, n_planks - 1) else 0.052
                fac.append(create_mesh_cylinder(f"{name}_post_{i}_{sy}", post_r, post_h, segments=8, loc=(px, loc_y + sy, pz + 0.08), mat=mat_rail, col=col))

    for sy in (-0.78, 0.78):
        for i in range(n_planks - 1):
            px0 = -4.2 + (i / float(n_planks - 1)) * 8.4
            px1 = -4.2 + ((i + 1) / float(n_planks - 1)) * 8.4
            px = (px0 + px1) * 0.5
            pz0, pz1 = bridge_z(px0), bridge_z(px1)
            seg_len = math.hypot(px1 - px0, pz1 - pz0) + 0.06
            slope = math.atan2(pz1 - pz0, px1 - px0)
            for r_off, r_sz in [(0.96, 0.095), (0.52, 0.06)]:
                roof.append(create_mesh_box(f"{name}_rail_{sy}_{i}_{r_off}", (seg_len, r_sz, r_sz), loc=(px, loc_y + sy, (pz0 + pz1) * 0.5 + r_off), rot=(0, -slope, 0), mat=mat_rail, col=col, bevel=0.02))

    return fnd, walls, roof, fac, bridge_z


def _build_hollow_open_mailbox(name, loc, col):
    mat_post = make_toon_material("MailboxPostWood", "#66432B", tex_type="wood", tex_scale=2.2)
    mat_mbox = make_toon_material("DutchMailboxGreen", "#214D37", tex_type="wood", tex_scale=2.2, shadow_factor=0.28)
    mat_in = make_toon_material("DutchMailboxInterior", "#3C2D22", tex_type="wood", tex_scale=2.2)
    mat_trim = make_toon_material("MailboxCreamTrim", "#F4ECE0", tex_type="painted", tex_contrast=0.05)
    mat_flag = make_toon_material("MailboxPostOrange", "#FF6B00", tex_type="metal")

    grp = bpy.data.objects.new(name, None)
    grp.location = loc
    col.objects.link(grp)

    create_mesh_cylinder(f"{name}_post", 0.075, 1.48, segments=10, loc=(0, 0, -0.25), mat=mat_post, col=col).parent = grp
    for o in [
        create_mesh_box(f"{name}_floor", (0.54, 0.58, 0.055), loc=(0.0, 0.0, 1.18), mat=mat_in, col=col, bevel=0.01),
        create_mesh_box(f"{name}_back", (0.055, 0.58, 0.44), loc=(0.25, 0.0, 1.18), mat=mat_mbox, col=col, bevel=0.015),
        create_mesh_box(f"{name}_sideL", (0.54, 0.055, 0.44), loc=(0.0, -0.265, 1.18), mat=mat_mbox, col=col, bevel=0.015),
        create_mesh_box(f"{name}_sideR", (0.54, 0.055, 0.44), loc=(0.0,  0.265, 1.18), mat=mat_mbox, col=col, bevel=0.015),
        create_mesh_box(f"{name}_frontLip", (0.055, 0.52, 0.14), loc=(-0.25, 0.0, 1.18), mat=mat_mbox, col=col, bevel=0.015),
        create_mesh_box(f"{name}_flag", (0.04, 0.08, 0.24), loc=(0.02, 0.31, 1.36), mat=mat_flag, col=col, bevel=0.01),
    ]:
        o.parent = grp

    lid_pivot = bpy.data.objects.new(f"{name}_LidPivot", None)
    lid_pivot.location = (0.26, 0.0, 1.62)
    col.objects.link(lid_pivot)
    lid_pivot.parent = grp
    create_mesh_box(f"{name}_lidTop", (0.60, 0.64, 0.065), loc=(-0.27, 0.0, 0.0), mat=mat_trim, col=col, bevel=0.02).parent = lid_pivot
    create_mesh_box(f"{name}_lidFront", (0.05, 0.58, 0.28), loc=(-0.54, 0.0, -0.26), mat=mat_trim, col=col, bevel=0.015).parent = lid_pivot
    return grp, lid_pivot


def build_scene(width=720, height=1280, samples=10, frames_for_sprites=None, single_frame_override=None):
    scene = reset_scene()
    configure_render(scene, width=width, height=height, fps=30, samples=samples, start_frame=START_F, end_frame=END_F)

    col_env = ensure_collection("01_Environment")
    col_hero = ensure_collection("02_HeroProps")
    col_ctx = ensure_collection("03_ContextProps")
    col_clut = ensure_collection("04_MicroClutter")
    col_fx = ensure_collection("05_FX_Living")
    col_chars = ensure_collection("06_Characters")

    # Light-Path Golden European Afternoon Sky + Low 21° Sun + Soft Mist Pass!
    setup_painterly_world(
        scene,
        zenith_hex="#2F72B2",
        mid_hex="#7CB9DE",
        horizon_hex="#FFE0A6",
        cloud_hex="#FFF8EA",
        sun_hex="#FFE09C",
        sun_energy=4.6,
        sun_rot_deg=(69, -14, -52),   # 21° golden afternoon sun casting rich long bridge & willow shadows!
        fill_hex="#78B0DC",
        fill_energy=0.34,
        ambient_hex="#6892B8",
        ambient_strength=0.20,
        mist_start=18.0,
        mist_depth=72.0,
        mist_strength=0.24,
        mist_hex="#EDE0C8",
        add_3d_clouds=True,
        cloud_col=col_env,
    )

    mat_water = make_toon_material("GiethoornCanal", "#226F75", tex_type="water", tex_scale=4.2, tex_contrast=0.22, shadow_factor=0.34, highlight_boost=0.30, ao_strength=0.25)
    mat_grass = make_toon_material("DutchLawnGrass", "#478A40", tex_type="foliage", tex_scale=4.2, tex_contrast=0.18, shadow_factor=0.30, ao_strength=0.36)
    mat_ret = make_toon_material("CanalRetainWood", "#66422A", tex_type="wood", tex_scale=2.2, shadow_factor=0.28)
    mat_parcel = make_toon_material("BrownParcelCraft", "#C48A4E", tex_type="painted", tex_scale=2.6, shadow_factor=0.32)
    mat_twine = make_toon_material("ParcelTwine", "#F4EAD4", tex_type="painted")
    mat_cracker = make_toon_material("MatchSenbei", "#DC9E52", tex_type="painted", tex_scale=2.8)
    mat_band = make_toon_material("MatchSenbeiBand", "#D92B22", tex_type="fabric")
    mat_lamp_m = make_toon_material("GardenLampIron", "#242B30", tex_type="metal")
    mat_lamp_g = make_toon_material("GardenLampGlow", "#FFE598", emit_strength=2.4)
    mat_reed_g = make_toon_material("CanalReedGreen", "#3A7838", tex_type="foliage", tex_scale=2.8)
    mat_peb = make_toon_material("BankCobble", "#8C8A82", tex_type="stone", tex_scale=2.6)

    # 1) SHIMMERING WINDING CANAL + MANICURED GRASS BANKS + CLOSED HORIZON CANAL BEND!
    canal = create_displaced_terrain("CanalWater", 12.0, 84.0, subdiv=38, height_fn=lambda x, y: math.sin(y * 1.45 + x * 0.9) * 0.032, mat=mat_water, col=col_env)
    canal.location = (0.0, -4.0, 0.0)
    bank_l = create_displaced_terrain("CanalBankLeft", 18.0, 84.0, subdiv=28, height_fn=lambda x, y: 0.36 + math.sin(y * 0.22) * 0.05, mat=mat_grass, col=col_env)
    bank_l.location = (-11.6, -4.0, 0.0)
    bank_r = create_displaced_terrain("CanalBankRight", 18.0, 84.0, subdiv=28, height_fn=lambda x, y: 0.36 + math.cos(y * 0.22) * 0.05, mat=mat_grass, col=col_env)
    bank_r.location = (11.6, -4.0, 0.0)
    create_mesh_box("BankRetainL", (0.24, 80.0, 0.62), loc=(-2.62, -4.0, -0.22), mat=mat_ret, col=col_env, bevel=0.02)
    create_mesh_box("BankRetainR", (0.24, 80.0, 0.62), loc=( 2.62, -4.0, -0.22), mat=mat_ret, col=col_env, bevel=0.02)

    # Horizon Bend Closing Mound & Dense Distant Willow/Cottage Grove (at Y=-22..-34 so canal bends organically out of sight!)
    bend_hill = create_displaced_terrain("HorizonCanalBend", 46.0, 22.0, subdiv=24, height_fn=lambda x, y: 0.45 + max(0.0, (y + 10.0) * 0.08) + math.sin(x * 0.25) * 0.25, mat=mat_grass, col=col_env)
    bend_hill.location = (1.5, -31.0, 0.0)

    # 2) LAYER 1 HERO PROPS: Solid Grounded Footbridges + Boat_Root + Hollow Open Mailbox + ChildOf Parabola Parcel!
    _, _, _, _, b1_z_fn = _build_solid_arched_footbridge("FootbridgeMain", -0.8, col_hero)
    # FootbridgeBack already built from start (no floating dots!) + distant FootbridgeBend closing canal view!
    _build_solid_arched_footbridge("FootbridgeBack", -11.5, col_ctx)
    _build_solid_arched_footbridge("FootbridgeHorizon", -21.5, col_env)

    # BOAT_ROOT: Detailed Modular Curved Whisper Boat (Raka, Anouk & Parcel all parented directly to Boat_Root!)
    boat_grp = build_stylized_boat("Boat_Root", (0.0, boat_y_at(START_F), 0.04), 0.0, "#8C522E", "#F2E9D6", kind="whisper", col=col_hero)
    for f in range(START_F, END_F + 1, 4):
        by = boat_y_at(f)
        boat_grp.location = (0.0, by, 0.04 + math.sin(f * 0.14) * 0.026)
        boat_grp.rotation_euler = (math.sin(f * 0.14) * 0.016, math.cos(f * 0.11) * 0.020, 0.0)
        boat_grp.keyframe_insert("location", frame=f)
        boat_grp.keyframe_insert("rotation_euler", frame=f)

    # Waterside Hollow Open-Cavity Mailbox Row (Hero at X=+2.45, Y=+6.95!)
    hero_lid_pivot = None
    for idx, my in enumerate([5.85, 6.95, 8.05]):
        _, lid_p = _build_hollow_open_mailbox(f"WatersideMailbox_{idx}", (2.45, my, 0.26), col_hero)
        if idx == 1:
            hero_lid_pivot = lid_p

    # Lid flips WIDE OPEN FIRST (1468..1480) BEFORE Anouk releases parcel (1478 -> lands 1508)!
    hero_lid_pivot.rotation_euler = (0.0, 0.0, 0.0)
    hero_lid_pivot.keyframe_insert("rotation_euler", frame=1466)
    hero_lid_pivot.rotation_euler = (0.0, math.radians(114.0), 0.0)
    hero_lid_pivot.keyframe_insert("rotation_euler", frame=1478)
    hero_lid_pivot.keyframe_insert("rotation_euler", frame=END_F)

    # Match-Cut Round Shika-Senbei Cracker Stack inside open hollow mailbox (STRICTLY HIDDEN until f=1512!)
    cracker_grp = bpy.data.objects.new("MatchCrackerStack", None)
    cracker_grp.location = (2.44, 6.95, 1.48)
    col_hero.objects.link(cracker_grp)
    for ci in range(4):
        create_mesh_cylinder(f"MatchCracker_{ci}", 0.14, 0.032, segments=14, loc=(0, 0, ci * 0.036), mat=mat_cracker, col=col_hero).parent = cracker_grp
    create_mesh_cylinder("MatchCrackerBand", 0.145, 0.065, segments=14, loc=(0, 0, 0.04), mat=mat_band, col=col_hero).parent = cracker_grp
    set_visibility_window(cracker_grp, show_frame=1512)
    cracker_grp.scale = (0.15, 0.15, 0.15); cracker_grp.keyframe_insert("scale", frame=1512)
    cracker_grp.scale = (1.35, 1.35, 1.35); cracker_grp.keyframe_insert("scale", frame=1542)

    # --- PHYSICAL INTERACTION #3: FLYING PARCEL PARENTED TO BOAT_ROOT -> TRUE GRAVITY PARABOLA INTO OPEN MAILBOX! ---
    parcel_grp = bpy.data.objects.new("FlyingParcel", None)
    col_hero.objects.link(parcel_grp)
    create_mesh_box("ParcelBox", (0.34, 0.26, 0.20), loc=(0, 0, 0), mat=mat_parcel, col=col_hero, bevel=0.025, pivot_bottom=False).parent = parcel_grp
    create_mesh_box("ParcelTwine1", (0.35, 0.045, 0.21), loc=(0, 0, 0), mat=mat_twine, col=col_fx, bevel=0.005, pivot_bottom=False).parent = parcel_grp
    create_mesh_box("ParcelTwine2", (0.045, 0.27, 0.21), loc=(0, 0, 0), mat=mat_twine, col=col_fx, bevel=0.005, pivot_bottom=False).parent = parcel_grp

    # Child Of Boat_Root while Anouk holds parcel on board (f=1202..1477), then releases cleanly into gravity parabola!
    con_boat = parcel_grp.constraints.new("CHILD_OF")
    con_boat.name = "ChildOf_BoatRoot"
    con_boat.target = boat_grp
    con_boat.inverse_matrix = Matrix.Identity(4)

    parcel_grp.location = (0.48, -0.55, 1.40)
    parcel_grp.rotation_euler = (0.0, 0.0, 0.2)
    parcel_grp.keyframe_insert("location", frame=START_F)
    parcel_grp.keyframe_insert("location", frame=1477)
    parcel_grp.keyframe_insert("rotation_euler", frame=START_F)
    parcel_grp.keyframe_insert("rotation_euler", frame=1477)
    con_boat.influence = 1.0; con_boat.keyframe_insert("influence", frame=START_F); con_boat.keyframe_insert("influence", frame=1477)

    # Release ChildOf at f=1478 & launch parcel along exact physical gravity parabola into open hollow mailbox!
    con_boat.influence = 0.0; con_boat.keyframe_insert("influence", frame=1478); con_boat.keyframe_insert("influence", frame=END_F)
    p0 = (0.48, boat_y_at(1478) - 0.55, 1.48)
    p1 = (2.42, 6.95, 1.54)   # Center of open hollow mailbox interior!
    arc_h = 1.25              # Crisp high gravity arc clearing open rim cleanly!
    for f in range(1478, 1511, 2):
        u = (f - 1478) / float(1510 - 1478)
        px = p0[0] + (p1[0] - p0[0]) * u
        py = p0[1] + (p1[1] - p0[1]) * u
        pz = p0[2] + (p1[2] - p0[2]) * u + 4.0 * arc_h * u * (1.0 - u)
        parcel_grp.location = (px, py, pz)
        parcel_grp.rotation_euler = (u * 3.4, u * 4.8, 0.2 + u * 2.5)
        parcel_grp.keyframe_insert("location", frame=f)
        parcel_grp.keyframe_insert("rotation_euler", frame=f)

    # Hide parcel cleanly at f=1512 right as match-cut crackers appear inside open mailbox!
    set_visibility_window(parcel_grp, show_frame=START_F, hide_frame=1512)
    if parcel_grp.animation_data and parcel_grp.animation_data.action:
        for fc in parcel_grp.animation_data.action.fcurves:
            if "influence" in fc.data_path:
                for kp in fc.keyframe_points:
                    kp.interpolation = "CONSTANT"
            elif fc.data_path == "location":
                for kp in fc.keyframe_points:
                    if int(round(kp.co.x)) == 1477:
                        kp.interpolation = "CONSTANT"

    # 3) LAYER 2 STORYTELLING PROPS & HORIZON CLOSURE: Dutch Thatched Cottages + Willows + Hydrangeas + Bicycles + Lamps!
    cottage_specs = [
        ("CottageL1", (-7.1, -9.2, 0.36), math.radians(-90), "#A64B38", col_ctx),
        ("CottageR1", ( 7.1, -5.8, 0.36), math.radians( 90), "#C48A5A", col_ctx),
        ("CottageL2", (-7.1, -0.5, 0.36), math.radians(-90), "#944234", col_ctx),
        ("CottageR2", ( 7.1,  3.2, 0.36), math.radians( 90), "#B56A48", col_ctx),
        ("CottageL3", (-7.1,  8.0, 0.36), math.radians(-90), "#A8523C", col_ctx),
        ("CottageR3", ( 7.1, 11.2, 0.36), math.radians( 90), "#BA7C4E", col_ctx),
        # Far horizon bend cottages closing background completely (in col_env -> zero Line Art clutter!)
        ("CottageFar1", (-5.5, -18.5, 0.36), math.radians(-55), "#A64B38", col_env),
        ("CottageFar2", ( 6.5, -19.5, 0.36), math.radians( 65), "#BA7C4E", col_env),
        ("CottageFar3", ( 0.8, -26.5, 0.36), math.radians( 12), "#944234", col_env),
    ]
    for cname, cloc, crot, bhex, tcol in cottage_specs:
        _build_thatched_cottage(cname, cloc, crot, bhex, tcol)

    willow_locs = [
        (-4.2, -13.5, 1.05, col_ctx), (4.4, -8.5, 1.10, col_ctx), (-4.4, -4.6, 1.0, col_ctx),
        ( 4.5,   0.6, 1.08, col_ctx), (-4.3,  4.8, 1.05, col_ctx), (4.6, 10.2, 1.12, col_ctx),
        # Dense distant weeping willows closing the canal horizon!
        (-3.2, -23.5, 1.28, col_env), (3.8, -24.0, 1.32, col_env), (-0.4, -28.5, 1.40, col_env),
        (-7.8, -25.0, 1.35, col_env), (7.5, -26.0, 1.30, col_env),
    ]
    for idx, (tx, ty, sc, tcol) in enumerate(willow_locs):
        _, w_can = build_stylized_tree(f"WeepingWillow_{idx}", (tx, ty, 0.34), sc, "#5A402E", ["#56903E", "#6CA44C", "#447A32"], style="willow", col=tcol, seed=40 + idx)
        for f in range(START_F, END_F + 1, 24):
            w_can.rotation_euler = (math.sin(f * 0.08 + idx) * 0.04, math.cos(f * 0.06 + idx) * 0.04, 0)
            w_can.keyframe_insert("rotation_euler", frame=f)

    hyd_rng = random.Random(404)
    hyd_colors = ["#5D8EEB", "#EB78A8", "#9B7CE8", "#6CA4F2", "#F28CB6"]
    for i in range(18):
        side = -1 if i % 2 == 0 else 1
        hx = side * hyd_rng.uniform(3.1, 4.3)
        hy = -11.5 + i * 1.35
        if side == 1 and 5.2 <= hy <= 8.5:
            hx = 4.6
        build_hydrangea_cluster(f"Hydrangea_{i}", (hx, hy, 0.36), hyd_colors[i % len(hyd_colors)], col=col_ctx, seed=410 + i)

    build_stylized_bicycle("DutchBike_1", (-3.9, 0.8, 0.36), math.radians(28), "#224F7A", col=col_ctx)
    build_stylized_bicycle("DutchBike_2", ( 3.9, -2.5, 0.36), math.radians(-145), "#C84B31", col=col_ctx)
    build_stylized_bicycle("DutchBike_3", (-3.8, 6.2, 0.36), math.radians(15), "#2F6B4E", col=col_ctx)

    for li, (lx, ly) in enumerate([(-3.2, -3.5), (3.2, 2.2), (-3.2, 4.5), (3.4, 8.8)]):
        create_mesh_cylinder(f"LampPost_{li}", 0.05, 2.15, segments=8, loc=(lx, ly, 0.35), mat=mat_lamp_m, col=col_ctx)
        create_mesh_box(f"LampLantern_{li}", (0.26, 0.26, 0.34), loc=(lx, ly, 2.45), mat=mat_lamp_g, col=col_fx, bevel=0.04)
        create_mesh_cylinder(f"LampCap_{li}", 0.22, 0.16, segments=6, loc=(lx, ly, 2.78), mat=mat_lamp_m, col=col_ctx, radius_top=0.04)

    # 4) ORGANIC SWIMMING DUCKS + GROUNDED SHORELINE MICRO CLUTTER!
    for di, (dx, d_off, sc) in enumerate([(1.32, 2.1, 1.0), (1.52, 1.45, 0.65), (1.18, 1.10, 0.62)]):
        duck, rip = build_organic_duck(f"CanalDuck_{di}", (dx, boat_y_at(START_F) + d_off, 0.02), sc, col_ctx)
        for f in range(START_F, END_F + 1, 8):
            by = boat_y_at(f)
            duck.location = (dx + math.sin(f * 0.10 + di) * 0.14, by + d_off, 0.02 + math.sin(f * 0.25 + di) * 0.020)
            duck.rotation_euler = (0.0, 0.0, math.sin(f * 0.09 + di) * 0.12)
            duck.keyframe_insert("location", frame=f)
            duck.keyframe_insert("rotation_euler", frame=f)
            rp = 0.88 + 0.30 * ((f * 0.05 + di * 0.33) % 1.0)
            rip.scale = (rp, rp, 1.0)
            rip.keyframe_insert("scale", frame=f)

    tmpl_reed = create_mesh_cylinder("TmplReed", 0.032, 0.60, segments=5, loc=(0, 0, -50), mat=mat_reed_g, col=col_clut, radius_top=0.008)
    tmpl_cob = create_mesh_ellipsoid("TmplCobble", (0.14, 0.11, 0.05), subdiv=1, loc=(0, 0, -50), mat=mat_peb, col=col_clut)
    scatter_micro_clutter(
        "CanalReedsL", [tmpl_reed, tmpl_cob], bank_l,
        cluster_centers=[(-3.0, -8.5), (-3.0, -3.5), (-3.0, -0.8), (-3.0, 2.5), (-3.0, 7.5)],
        per_cluster=9, cluster_radius=0.85, col=col_clut, seed=44, embed=0.03,
    )
    scatter_micro_clutter(
        "CanalReedsR", [tmpl_reed, tmpl_cob], bank_r,
        cluster_centers=[(3.0, -7.5), (3.0, -2.0), (3.0, -0.8), (3.0, 3.5), (3.0, 6.9), (3.0, 9.8)],
        per_cluster=9, cluster_radius=0.85, col=col_clut, seed=45, embed=0.03,
    )

    # 5) THIN GREASE PENCIL LINE ART
    setup_grease_pencil_line_art(scene, col_hero, col_ctx, hero_thickness=3, ctx_thickness=1)

    # 6) CONTINUOUS BOAT-LOCKED 3D CAMERA RIG
    cam_obj, _ = build_animated_camera(scene, CAMERA_KEYFRAMES, START_F, END_F)

    # 7) UNIFORM 2.5D PYTHON CHARACTERS (RAKA & ANOUK PARENTED DIRECTLY TO BOAT_ROOT!) + 2.5D DUTCH NPCs!
    lipsync = load_vo_lipsync(fps=30)

    def anouk_state(f: int):
        t = f / 30.0
        by = boat_y_at(f)
        lpos = (0.28, -0.78, 0.24)
        wpos = (0.28, by - 0.78, 0.28)
        if f >= 1466:
            # Nimble dynamic arm swing launching parcel cleanly into open hollow mailbox at f=1478!
            u = min(1.0, (f - 1466) / 18.0)
            return {
                "local_pos": lpos, "world_pos": wpos, "facing_yaw": 128.0,
                "animation": "free", "torso_lean_deg": -6.0 + u * 16.0, "cape_sway": 18.0,
                "right_hand_target": (92, 224 - u * 72, 42), "left_hand_target": (-48, 268, 26), "eyes": "happy",
            }
        return {
            "local_pos": lpos, "world_pos": wpos, "facing_yaw": 166.0,
            "animation": "free", "pelvis_y": math.sin(t * 3.0) * 2.2,
            "cape_sway": 14.0 + math.sin(t * 5.0) * 5.0,
            "right_hand_target": (64, 264, 28), "left_hand_target": (-52, 266, 28), "eyes": "honey_oval",
        }

    def raka_state(f: int):
        t = f / 30.0
        by = boat_y_at(f)
        mo = lipsync[f] if f < len(lipsync) else 0.0
        lpos = (-0.28, 0.85, 0.24)
        wpos = (-0.28, by + 0.85, 0.28)
        return {
            "local_pos": lpos, "world_pos": wpos, "facing_yaw": 192.0,
            "animation": "free", "pelvis_y": 8.0 + math.sin(t * 4.2) * 2.4,
            "torso_lean_deg": 4.0, "mouth_open": mo, "eyes": "happy",
            "right_hand_target": (84, 208 + math.sin(t * 4.0) * 8, 36), "left_hand_target": (-54, 272, 26),
        }

    def dutch_bridge_state(f: int):
        u = (f - START_F) / max(1.0, float(END_F - START_F))
        nx = -2.6 + u * 5.2
        return {"pos": (nx, -0.8, b1_z_fn(nx) + 0.16), "facing_yaw": 90.0, "animation": "walk", "eyes": "happy"}

    def dutch_bank_state(f: int):
        return {"pos": (-3.65, 2.25, 0.36), "facing_yaw": 105.0, "animation": "idle", "eyes": "happy"}

    frames = list(frames_for_sprites) if frames_for_sprites is not None else list(range(START_F, END_F + 1))
    char_map = {}
    for cid, ccls, sfn, hm, p_obj in [
        ("anouk", AnoukCharacter, anouk_state, 1.78, boat_grp),
        ("raka", RakaCharacter, raka_state, 1.74, boat_grp),
        ("npc_nl1", NPC_Dutch_1, dutch_bridge_state, 1.72, None),
        ("npc_nl2", NPC_Dutch_2, dutch_bank_state, 1.64, None),
    ]:
        sdir = render_character_frames_for_scene(SCENE_NAME, cid, ccls, frames, CAMERA_KEYFRAMES, sfn)
        obj, tex = create_character_billboard_in_blender(
            cid, sdir, START_F, END_F, cam_obj, sfn, height_m=hm,
            tint_hex="#FFF2D6", tint_strength=0.08, col=col_chars,
            single_frame_override=single_frame_override, parent_obj=p_obj,
        )
        char_map[cid] = (obj, tex, sdir)

    return scene, char_map
