"""
scene_04_giethoorn.py (v4 Real GLB Asset Integration) — Desa Giethoorn, Belanda
Frames 1202..1542 (40.07s .. 51.40s @ 30fps)
Real GLB Catalog Assets Integrated (apply_cel_shade=True):
  - `twisted_tree`..`twisted_tree_5` & `tree_2`..`tree_6`: Instanced real Dutch canal weeping & garden trees (0.85..1.15, random Z)!
  - `bush_with_flowers`, `bush`, `flower_group`, `flower_single`: Instanced blooming blue/pink/lavender hydrangea & flower clusters!
  - `bicycle`: Real parked Dutch bicycles beside wooden footbridges!
  - `mailbox`: Authentic neighboring waterside mailboxes flanking our animated hollow open-lid hero mailbox!
  - `bench`, `fence_piece`, `greenhouse`, `flower_pot`: Authentic Dutch waterside garden props!
  - `tall_grass`, `fern`, `clover`, `pebble_round`, `rock_path_round_wide`: Instanced shoreline reeds, stepping stones & cobblestones snapped via ray_cast!
  - Keeps verified INTERACTION #3 (`Boat_Root` parenting of Raka & Anouk + `CHILD_OF` gravity parabola parcel toss into open hollow mailbox)!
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
    create_displaced_terrain, set_visibility_window,
    build_animated_camera, add_chunky_bevel,
)
from asset_library import build_stylized_boat, build_organic_duck
from asset_loader import import_asset, scatter_asset_instances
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
        return -7.2 + u * 12.3
    if f <= 1516:
        u = (f - 1472) / float(1516 - 1472)
        return 5.1 + u * 0.85
    u = min(1.0, (f - 1516) / max(1.0, float(END_F - 1516)))
    return 5.95 + u * 0.25


CAMERA_KEYFRAMES = [
    (1202, (-1.35, -2.05, 1.85), (0.0,  -7.1, 1.18), 25.0, "linear"),
    (1265, (-0.55,  0.95, 1.70), (0.0,  -4.2, 1.18), 25.0, "linear"),
    (1342, ( 0.90,  4.45, 1.82), (0.0,  -0.7, 1.24), 25.0, "linear"),
    (1418, (-1.85,  7.75, 1.98), (0.10,  2.8, 1.22), 26.0, "linear"),
    (1472, (-1.65, 10.25, 2.15), (0.95,  5.75, 1.38), 24.0, "linear"),
    (1504, (-1.45, 10.35, 2.12), (1.15,  6.15, 1.42), 24.0, "linear"),
    (1542, ( 1.12,  7.50, 1.50), (2.45,  6.95, 1.40), 35.0, "snap"),
]


def _build_thatched_cottage(name, loc, rot_z, brick_hex, col):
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

    create_mesh_box(f"{name}_plinth", (5.65, 4.25, 0.36), loc=(0, 0, 0), mat=mat_plinth, col=col, bevel=0.03).parent = parent
    create_mesh_box(f"{name}_body", (5.45, 4.05, 2.25), loc=(0, 0, 0.34), mat=mat_brick, col=col, bevel=0.05).parent = parent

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

    for o in [
        create_mesh_box(f"{name}_dorm", (1.38, 0.98, 1.08), loc=(0, -1.68, 2.72), mat=mat_white, col=col, bevel=0.04),
        create_mesh_ellipsoid(f"{name}_dormcap", (0.90, 0.68, 0.36), subdiv=2, loc=(0, -1.75, 3.82), mat=mat_reed, col=col),
        create_mesh_box(f"{name}_dormgl", (0.88, 0.08, 0.74), loc=(0, -2.18, 2.86), mat=mat_win, col=col, bevel=0.01),
        create_mesh_box(f"{name}_chim", (0.64, 0.64, 1.40), loc=(1.38, 0.25, 4.35), mat=mat_brick, col=col, bevel=0.04),
        create_mesh_box(f"{name}_chimcap", (0.78, 0.78, 0.14), loc=(1.38, 0.25, 5.72), mat=mat_plinth, col=col, bevel=0.02),
        create_mesh_box(f"{name}_dfr", (1.16, 0.14, 1.98), loc=(0.0, -2.04, 0.34), mat=mat_white, col=col, bevel=0.02),
        create_mesh_box(f"{name}_door", (0.94, 0.14, 1.84), loc=(0.0, -2.07, 0.34), mat=mat_door, col=col, bevel=0.025),
    ]:
        o.parent = parent

    for wx in (-1.68, 1.68):
        for o in [
            create_mesh_box(f"{name}_wf_{wx}", (0.98, 0.14, 1.06), loc=(wx, -2.04, 1.08), mat=mat_white, col=col, bevel=0.02),
            create_mesh_box(f"{name}_sill_{wx}", (1.12, 0.22, 0.10), loc=(wx, -2.09, 1.02), mat=mat_plinth, col=col, bevel=0.015),
            create_mesh_box(f"{name}_wg_{wx}", (0.76, 0.08, 0.84), loc=(wx, -2.09, 1.20), mat=mat_win, col=col, bevel=0.01),
            create_mesh_box(f"{name}_mv_{wx}", (0.06, 0.10, 0.86), loc=(wx, -2.11, 1.19), mat=mat_white, col=col, bevel=0.01),
            create_mesh_box(f"{name}_mh_{wx}", (0.78, 0.10, 0.06), loc=(wx, -2.11, 1.58), mat=mat_white, col=col, bevel=0.01),
            create_mesh_box(f"{name}_shL_{wx}", (0.34, 0.09, 1.06), loc=(wx - 0.66, -2.07, 1.08), mat=mat_shutter, col=col, bevel=0.02),
            create_mesh_box(f"{name}_shR_{wx}", (0.34, 0.09, 1.06), loc=(wx + 0.66, -2.07, 1.08), mat=mat_shutter, col=col, bevel=0.02),
        ]:
            o.parent = parent
    return parent


def _build_solid_arched_footbridge(name, loc_y, col):
    mat_wood = make_toon_material("GiethoornBridgeWood", "#63402A", tex_type="wood", tex_scale=2.2, shadow_factor=0.28)
    mat_rail = make_toon_material("BridgeCreamRail", "#F2EBDC", tex_type="wood", tex_scale=2.0, shadow_factor=0.40)
    mat_stone = make_toon_material("BridgeAbutStone", "#7D7870", tex_type="stone", tex_scale=2.6)

    def bridge_z(px: float) -> float:
        u = max(0.0, min(1.0, (px + 4.2) / 8.4))
        return 0.34 + (math.sin(u * math.pi) ** 1.15) * 2.48

    for sx in (-1, 1):
        create_mesh_box(f"{name}_abut_{sx}", (0.95, 1.95, 0.75), loc=(sx * 4.25, loc_y, -0.32), mat=mat_stone, col=col, bevel=0.05)
        for px_pile in (sx * 2.68, sx * 3.55):
            pz_top = bridge_z(px_pile)
            for sy in (-0.72, 0.72):
                create_mesh_cylinder(f"{name}_pile_{px_pile}_{sy}", 0.095, pz_top + 0.65, segments=10, loc=(px_pile, loc_y + sy, -0.60), mat=mat_wood, col=col)
            create_mesh_box(f"{name}_brace_{px_pile}", (0.16, 1.62, 0.16), loc=(px_pile, loc_y, pz_top - 0.18), mat=mat_wood, col=col, bevel=0.02)

    n_planks = 15
    for i in range(n_planks):
        u = i / float(n_planks - 1)
        px = -4.2 + u * 8.4
        pz = bridge_z(px)
        dz = bridge_z(min(4.2, px + 0.15)) - bridge_z(max(-4.2, px - 0.15))
        slope = math.atan2(dz, 0.30)
        create_mesh_box(f"{name}_plank_{i}", (0.64, 1.65, 0.16), loc=(px, loc_y, pz), rot=(0, -slope, 0), mat=mat_wood, col=col, bevel=0.02)
        if i % 2 == 0 or i in (0, n_planks - 1):
            for sy in (-0.78, 0.78):
                post_h = 1.05 if i in (0, n_planks - 1) else 0.94
                post_r = 0.075 if i in (0, n_planks - 1) else 0.052
                create_mesh_cylinder(f"{name}_post_{i}_{sy}", post_r, post_h, segments=8, loc=(px, loc_y + sy, pz + 0.08), mat=mat_rail, col=col)

    for sy in (-0.78, 0.78):
        for i in range(n_planks - 1):
            px0 = -4.2 + (i / float(n_planks - 1)) * 8.4
            px1 = -4.2 + ((i + 1) / float(n_planks - 1)) * 8.4
            px = (px0 + px1) * 0.5
            pz0, pz1 = bridge_z(px0), bridge_z(px1)
            seg_len = math.hypot(px1 - px0, pz1 - pz0) + 0.06
            slope = math.atan2(pz1 - pz0, px1 - px0)
            for r_off, r_sz in [(0.96, 0.095), (0.52, 0.06)]:
                create_mesh_box(f"{name}_rail_{sy}_{i}_{r_off}", (seg_len, r_sz, r_sz), loc=(px, loc_y + sy, (pz0 + pz1) * 0.5 + r_off), rot=(0, -slope, 0), mat=mat_rail, col=col, bevel=0.02)

    return bridge_z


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

    setup_painterly_world(
        scene,
        zenith_hex="#2F72B2",
        mid_hex="#7CB9DE",
        horizon_hex="#FFE0A6",
        cloud_hex="#FFF8EA",
        sun_hex="#FFE09C",
        sun_energy=4.6,
        sun_rot_deg=(69, -14, -52),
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

    # 1) SHIMMERING WINDING CANAL + MANICURED GRASS BANKS + CLOSED CANAL HORIZON
    canal = create_displaced_terrain("CanalWater", 12.0, 84.0, subdiv=38, height_fn=lambda x, y: math.sin(y * 1.45 + x * 0.9) * 0.032, mat=mat_water, col=col_env)
    canal.location = (0.0, -4.0, 0.0)
    bank_l = create_displaced_terrain("CanalBankLeft", 18.0, 84.0, subdiv=28, height_fn=lambda x, y: 0.36 + math.sin(y * 0.22) * 0.05, mat=mat_grass, col=col_env)
    bank_l.location = (-11.6, -4.0, 0.0)
    bank_r = create_displaced_terrain("CanalBankRight", 18.0, 84.0, subdiv=28, height_fn=lambda x, y: 0.36 + math.cos(y * 0.22) * 0.05, mat=mat_grass, col=col_env)
    bank_r.location = (11.6, -4.0, 0.0)
    create_mesh_box("BankRetainL", (0.24, 80.0, 0.62), loc=(-2.62, -4.0, -0.22), mat=mat_ret, col=col_env, bevel=0.02)
    create_mesh_box("BankRetainR", (0.24, 80.0, 0.62), loc=( 2.62, -4.0, -0.22), mat=mat_ret, col=col_env, bevel=0.02)

    bend_hill = create_displaced_terrain("HorizonCanalBend", 46.0, 22.0, subdiv=24, height_fn=lambda x, y: 0.45 + max(0.0, (y + 10.0) * 0.08) + math.sin(x * 0.25) * 0.25, mat=mat_grass, col=col_env)
    bend_hill.location = (1.5, -31.0, 0.0)

    # 2) LAYER 1 HERO PROPS: Solid Grounded Footbridges + Boat_Root + Hollow Open Mailbox + Neighbor GLB Mailboxes + ChildOf Parabola Parcel!
    b1_z_fn = _build_solid_arched_footbridge("FootbridgeMain", -0.8, col_hero)
    _build_solid_arched_footbridge("FootbridgeBack", -11.5, col_ctx)
    _build_solid_arched_footbridge("FootbridgeHorizon", -21.5, col_env)

    boat_grp = build_stylized_boat("Boat_Root", (0.0, boat_y_at(START_F), 0.04), 0.0, "#8C522E", "#F2E9D6", kind="whisper", col=col_hero)
    for f in range(START_F, END_F + 1, 4):
        by = boat_y_at(f)
        boat_grp.location = (0.0, by, 0.04 + math.sin(f * 0.14) * 0.026)
        boat_grp.rotation_euler = (math.sin(f * 0.14) * 0.016, math.cos(f * 0.11) * 0.020, 0.0)
        boat_grp.keyframe_insert("location", frame=f)
        boat_grp.keyframe_insert("rotation_euler", frame=f)

    # Hero Hollow Open-Cavity Mailbox @ (2.45, 6.95) flanked by REAL GLB Mailboxes (`mailbox`)!
    _, hero_lid_pivot = _build_hollow_open_mailbox("WatersideMailbox_Hero", (2.45, 6.95, 0.26), col_hero)
    import_asset("mailbox", loc=(2.62, 5.85, 0.36), rot_z=math.radians(-90), target_height_m=1.42, col=col_hero, apply_cel_shade=True, ground_obj=bank_r, embed=0.02, name="GLBMailbox_South")
    import_asset("mailbox", loc=(2.62, 8.05, 0.36), rot_z=math.radians(-90), target_height_m=1.42, col=col_hero, apply_cel_shade=True, ground_obj=bank_r, embed=0.02, name="GLBMailbox_North")

    hero_lid_pivot.rotation_euler = (0.0, 0.0, 0.0)
    hero_lid_pivot.keyframe_insert("rotation_euler", frame=1466)
    hero_lid_pivot.rotation_euler = (0.0, math.radians(114.0), 0.0)
    hero_lid_pivot.keyframe_insert("rotation_euler", frame=1478)
    hero_lid_pivot.keyframe_insert("rotation_euler", frame=END_F)

    cracker_grp = bpy.data.objects.new("MatchCrackerStack", None)
    cracker_grp.location = (2.44, 6.95, 1.48)
    col_hero.objects.link(cracker_grp)
    for ci in range(4):
        create_mesh_cylinder(f"MatchCracker_{ci}", 0.14, 0.032, segments=14, loc=(0, 0, ci * 0.036), mat=mat_cracker, col=col_hero).parent = cracker_grp
    create_mesh_cylinder("MatchCrackerBand", 0.145, 0.065, segments=14, loc=(0, 0, 0.04), mat=mat_band, col=col_hero).parent = cracker_grp
    set_visibility_window(cracker_grp, show_frame=1512)
    cracker_grp.scale = (0.15, 0.15, 0.15); cracker_grp.keyframe_insert("scale", frame=1512)
    cracker_grp.scale = (1.35, 1.35, 1.35); cracker_grp.keyframe_insert("scale", frame=1542)

    # PHYSICAL INTERACTION #3: PARCEL CHILD_OF BOAT_ROOT -> TRUE GRAVITY PARABOLA INTO OPEN MAILBOX!
    parcel_grp = bpy.data.objects.new("FlyingParcel", None)
    col_hero.objects.link(parcel_grp)
    create_mesh_box("ParcelBox", (0.34, 0.26, 0.20), loc=(0, 0, 0), mat=mat_parcel, col=col_hero, bevel=0.025, pivot_bottom=False).parent = parcel_grp
    create_mesh_box("ParcelTwine1", (0.35, 0.045, 0.21), loc=(0, 0, 0), mat=mat_twine, col=col_fx, bevel=0.005, pivot_bottom=False).parent = parcel_grp
    create_mesh_box("ParcelTwine2", (0.045, 0.27, 0.21), loc=(0, 0, 0), mat=mat_twine, col=col_fx, bevel=0.005, pivot_bottom=False).parent = parcel_grp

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

    con_boat.influence = 0.0; con_boat.keyframe_insert("influence", frame=1478); con_boat.keyframe_insert("influence", frame=END_F)
    p0 = (0.48, boat_y_at(1478) - 0.55, 1.48)
    p1 = (2.42, 6.95, 1.54)
    arc_h = 1.25
    for f in range(1478, 1511, 2):
        u = (f - 1478) / float(1510 - 1478)
        px = p0[0] + (p1[0] - p0[0]) * u
        py = p0[1] + (p1[1] - p0[1]) * u
        pz = p0[2] + (p1[2] - p0[2]) * u + 4.0 * arc_h * u * (1.0 - u)
        parcel_grp.location = (px, py, pz)
        parcel_grp.rotation_euler = (u * 3.4, u * 4.8, 0.2 + u * 2.5)
        parcel_grp.keyframe_insert("location", frame=f)
        parcel_grp.keyframe_insert("rotation_euler", frame=f)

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

    # 3) STORYTELLING PROPS: Thatched Dutch Cottages + INSTANCED REAL GLB TREES, HYDRANGEAS, BICYCLES, BENCHES & GREENHOUSE!
    cottage_specs = [
        ("CottageL1", (-7.1, -9.2, 0.36), math.radians(-90), "#A64B38", col_ctx),
        ("CottageR1", ( 7.1, -5.8, 0.36), math.radians( 90), "#C48A5A", col_ctx),
        ("CottageL2", (-7.1, -0.5, 0.36), math.radians(-90), "#944234", col_ctx),
        ("CottageR2", ( 7.1,  3.2, 0.36), math.radians( 90), "#B56A48", col_ctx),
        ("CottageL3", (-7.1,  8.0, 0.36), math.radians(-90), "#A8523C", col_ctx),
        ("CottageR3", ( 7.1, 11.2, 0.36), math.radians( 90), "#BA7C4E", col_ctx),
        ("CottageFar1", (-5.5, -18.5, 0.36), math.radians(-55), "#A64B38", col_env),
        ("CottageFar2", ( 6.5, -19.5, 0.36), math.radians( 65), "#BA7C4E", col_env),
        ("CottageFar3", ( 0.8, -26.5, 0.36), math.radians( 12), "#944234", col_env),
    ]
    for cname, cloc, crot, bhex, tcol in cottage_specs:
        _build_thatched_cottage(cname, cloc, crot, bhex, tcol)

    # Charming Dutch Garden Greenhouse (`greenhouse`), Parked REAL GLB Bicycles (`bicycle`), Benches (`bench`) & Fences!
    import_asset("greenhouse", loc=(-8.8, 4.0, 0.36), rot_z=math.radians(90), target_height_m=3.1, col=col_ctx, apply_cel_shade=True, ground_obj=bank_l, embed=0.02, name="DutchGreenhouse")
    import_asset("bicycle", loc=(-3.9, 0.85, 0.36), rot_z=math.radians(28), target_height_m=1.08, col=col_ctx, apply_cel_shade=True, ground_obj=bank_l, embed=0.01, name="DutchGLBBike_1")
    import_asset("bicycle", loc=( 3.9, -2.55, 0.36), rot_z=math.radians(-145), target_height_m=1.08, col=col_ctx, apply_cel_shade=True, ground_obj=bank_r, embed=0.01, name="DutchGLBBike_2")
    import_asset("bicycle", loc=(-3.8, 6.25, 0.36), rot_z=math.radians(15), target_height_m=1.08, col=col_ctx, apply_cel_shade=True, ground_obj=bank_l, embed=0.01, name="DutchGLBBike_3")
    import_asset("bench", loc=(-3.85, -3.2, 0.36), rot_z=math.radians(90), target_height_m=0.86, col=col_ctx, apply_cel_shade=True, ground_obj=bank_l, embed=0.01, name="CanalBenchL")
    import_asset("bench", loc=( 4.05,  2.6, 0.36), rot_z=math.radians(-90), target_height_m=0.86, col=col_ctx, apply_cel_shade=True, ground_obj=bank_r, embed=0.01, name="CanalBenchR")

    # Instanced REAL GLB Canal Trees (`twisted_tree`..`twisted_tree_5` & `tree_2`..`tree_6`, random Z & 0.85..1.15 scale!)
    tree_rng = random.Random(402)
    canal_tree_keys = ["twisted_tree", "twisted_tree_2", "twisted_tree_3", "tree_2", "tree_3", "tree_4"]
    tree_locs = [
        (-4.2, -13.5, 6.0, bank_l, col_ctx), (4.4, -8.5, 6.2, bank_r, col_ctx), (-4.4, -4.6, 5.8, bank_l, col_ctx),
        ( 4.5,   0.6, 6.0, bank_r, col_ctx), (-4.3,  4.8, 5.9, bank_l, col_ctx), (4.6, 10.2, 6.2, bank_r, col_ctx),
        # Dense distant tree grove closing the canal horizon!
        (-3.2, -23.5, 7.2, bend_hill, col_env), (3.8, -24.0, 7.5, bend_hill, col_env), (-0.4, -28.5, 8.0, bend_hill, col_env),
        (-7.8, -25.0, 7.6, bend_hill, col_env), (7.5, -26.0, 7.4, bend_hill, col_env),
    ]
    for idx, (tx, ty, th, g_obj, tcol) in enumerate(tree_locs):
        tr = import_asset(
            canal_tree_keys[idx % len(canal_tree_keys)],
            loc=(tx, ty, 0.36), rot_z=tree_rng.uniform(0, math.tau),
            target_height_m=th, scale_mult=tree_rng.uniform(0.85, 1.15),
            col=tcol, apply_cel_shade=True,
            tint_hex="#5A9642" if idx % 2 == 0 else "#6EAA4E", tint_strength=0.28,
            tint_material_filter=["leaves"], ground_obj=g_obj, embed=0.08,
            name=f"GiethoornGLBTree_{idx}",
        )
        for f in range(START_F, END_F + 1, 30):
            tr.rotation_euler = (math.sin(f * 0.08 + idx) * 0.018, math.cos(f * 0.06 + idx) * 0.018, tr.rotation_euler.z)
            tr.keyframe_insert("rotation_euler", frame=f)

    # Instanced REAL GLB Flowering Hydrangea Bushes & Flower Groups (random Z + 0.85..1.15 scale, raycast grounded!)
    hyd_colors = ["#5D8EEB", "#EB78A8", "#9B7CE8"]
    for ci, hcol in enumerate(hyd_colors):
        scatter_asset_instances(
            ["bush_with_flowers", "flower_group", "flower_single"], bank_l,
            cluster_centers=[(-3.6, -10.0 + ci * 2.2), (-3.6, -2.5 + ci * 2.2), (-3.7, 4.5 + ci * 2.0)],
            per_cluster=2, cluster_radius=0.85, scale_range=(0.85, 1.15), target_height_m=0.82,
            col=col_ctx, apply_cel_shade=True, tint_hex=hcol, tint_strength=0.58,
            tint_material_filter=["flower"], seed=410 + ci, embed=0.03, name_prefix=f"HydrangeaL_{ci}",
        )
        scatter_asset_instances(
            ["bush_with_flowers", "flower_group", "flower_single"], bank_r,
            cluster_centers=[(3.6, -9.2 + ci * 2.2), (3.6, -2.0 + ci * 2.0), (4.6, 5.5 + ci * 1.8)],
            per_cluster=2, cluster_radius=0.85, scale_range=(0.85, 1.15), target_height_m=0.82,
            col=col_ctx, apply_cel_shade=True, tint_hex=hcol, tint_strength=0.58,
            tint_material_filter=["flower"], seed=420 + ci, embed=0.03, name_prefix=f"HydrangeaR_{ci}",
        )

    for li, (lx, ly) in enumerate([(-3.2, -3.5), (3.2, 2.2), (-3.2, 4.5), (3.4, 8.8)]):
        create_mesh_cylinder(f"LampPost_{li}", 0.05, 2.15, segments=8, loc=(lx, ly, 0.35), mat=mat_lamp_m, col=col_ctx)
        create_mesh_box(f"LampLantern_{li}", (0.26, 0.26, 0.34), loc=(lx, ly, 2.45), mat=mat_lamp_g, col=col_fx, bevel=0.04)
        create_mesh_cylinder(f"LampCap_{li}", 0.22, 0.16, segments=6, loc=(lx, ly, 2.78), mat=mat_lamp_m, col=col_ctx, radius_top=0.04)

    # 4) ORGANIC SWIMMING DUCKS + INSTANCED REAL GLB SHORELINE REEDS, FERNS, STEPPING STONES & COBBLES!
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

    scatter_asset_instances(
        ["tall_grass", "fern", "clover"], bank_l,
        cluster_centers=[(-3.0, -8.5), (-3.0, -3.5), (-3.0, -0.8), (-3.0, 2.5), (-3.0, 7.5)],
        per_cluster=5, cluster_radius=0.85, scale_range=(0.85, 1.15), target_height_m=0.52,
        col=col_clut, apply_cel_shade=True, seed=44, embed=0.03, name_prefix="CanalReedL",
    )
    scatter_asset_instances(
        ["tall_grass", "fern", "clover"], bank_r,
        cluster_centers=[(3.0, -7.5), (3.0, -2.0), (3.0, -0.8), (3.0, 3.5), (3.0, 6.9), (3.0, 9.8)],
        per_cluster=5, cluster_radius=0.85, scale_range=(0.85, 1.15), target_height_m=0.52,
        col=col_clut, apply_cel_shade=True, seed=45, embed=0.03, name_prefix="CanalReedR",
    )
    scatter_asset_instances(
        ["pebble_round", "pebble_round_2"], bank_l,
        cluster_centers=[(-3.5, -0.8), (-3.4, 4.5)],
        per_cluster=5, cluster_radius=0.90, scale_range=(0.85, 1.15), target_height_m=0.08,
        col=col_clut, apply_cel_shade=True, seed=46, embed=0.01, name_prefix="CanalCobbleL",
    )

    # 5) THIN GREASE PENCIL LINE ART
    setup_grease_pencil_line_art(scene, col_hero, col_ctx, hero_thickness=3, ctx_thickness=1)

    # 6) CONTINUOUS BOAT-LOCKED 3D CAMERA RIG
    cam_obj, _ = build_animated_camera(scene, CAMERA_KEYFRAMES, START_F, END_F)

    # 7) UNIFORM 2.5D PYTHON CHARACTERS (RAKA & ANOUK PARENTED DIRECTLY TO BOAT_ROOT!) + 2.5D DUTCH NPCs
    lipsync = load_vo_lipsync(fps=30)

    def anouk_state(f: int):
        t = f / 30.0
        by = boat_y_at(f)
        lpos = (0.28, -0.78, 0.24)
        wpos = (0.28, by - 0.78, 0.28)
        if f >= 1466:
            u = min(1.0, (f - 1466) / 18.0)
            return {"local_pos": lpos, "world_pos": wpos, "facing_yaw": 128.0, "animation": "free", "torso_lean_deg": -6.0 + u * 16.0, "cape_sway": 18.0, "right_hand_target": (92, 224 - u * 72, 42), "left_hand_target": (-48, 268, 26), "eyes": "happy"}
        return {"local_pos": lpos, "world_pos": wpos, "facing_yaw": 166.0, "animation": "free", "pelvis_y": math.sin(t * 3.0) * 2.2, "cape_sway": 14.0 + math.sin(t * 5.0) * 5.0, "right_hand_target": (64, 264, 28), "left_hand_target": (-52, 266, 28), "eyes": "honey_oval"}

    def raka_state(f: int):
        t = f / 30.0
        by = boat_y_at(f)
        mo = lipsync[f] if f < len(lipsync) else 0.0
        lpos = (-0.28, 0.85, 0.24)
        wpos = (-0.28, by + 0.85, 0.28)
        return {"local_pos": lpos, "world_pos": wpos, "facing_yaw": 192.0, "animation": "free", "pelvis_y": 8.0 + math.sin(t * 4.2) * 2.4, "torso_lean_deg": 4.0, "mouth_open": mo, "eyes": "happy", "right_hand_target": (84, 208 + math.sin(t * 4.0) * 8, 36), "left_hand_target": (-54, 272, 26)}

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
