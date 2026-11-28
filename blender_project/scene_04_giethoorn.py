"""
scene_04_giethoorn.py (v2 Overhaul) — Location 4: Desa Giethoorn, Belanda ("Venice of the North")
Frames 1202..1542 (40.07s .. 51.40s @ 30fps)
Revisions Applied:
  - Golden European afternoon Painterly Sky + 3D clouds + subtle Compositor Mist Pass (ZERO black sky, ZERO cone god rays!)
  - Grease Pencil Line Art Modifier (3-tier hierarchy: Hero bold, Context thin, Clutter/BG none)
  - BOAT-LOCKED CONTINUOUS CAMERA (00:40-00:49): Camera leads ahead of the sculpted curved wooden whisper boat so BOTH Anouk (steering stern) AND Raka (cheering at bow) stay 100% visible & framed cleanly from start to finish — NEVER slices through Anouk or loses characters!
  - Solid Grounded Arched Wooden Footbridges with deep vertical timber pilings & stepped landing stairs anchored firmly onto BOTH grass banks (ZERO floating ends!)
  - Authentic 18th-century Dutch Thatched-Roof Farmhouses (pitched rietdak reed gables, dormers, white mullions, green shutters, chimneys, garden lamps)
  - Sculpted weeping willows, clustered pink/blue/lavender hydrangea shrubs, parked Dutch bicycles, swimming organic ducks w/ pulsing water ripples, & walking Dutch villager NPCs!
  - HOLLOW OPEN-CAVITY WOODEN MAILBOX (00:50): Lid flips wide open BEFORE Anouk tosses the brown twine parcel cleanly straight INTO the open hollow interior (ZERO wall clipping!) -> reveals stacked round crackers for Nara match-cut!
"""

import math
import random
import bpy
import bmesh

from timeline import SCENES, CUES
from style_engine import (
    reset_scene, configure_render, ensure_collection, make_toon_material,
    setup_painterly_world, setup_grease_pencil_line_art,
    create_mesh_box, create_mesh_cylinder, create_mesh_ellipsoid,
    create_displaced_terrain, scatter_micro_clutter,
    animate_procedural_wave, animate_architectural_buildup,
    build_animated_camera, add_chunky_bevel,
)
from asset_library import (
    build_stylized_npc, build_stylized_tree, build_hydrangea_cluster,
    build_stylized_boat, build_organic_duck, build_stylized_bicycle,
)
from char_bridge import (
    load_vo_lipsync, render_character_frames_for_scene, create_character_billboard_in_blender,
)
from raka_character import RakaCharacter
from anouk_character import AnoukCharacter


SCENE_NAME = "scene_04_giethoorn"
START_F = SCENES[SCENE_NAME]["start"]   # 1202
END_F = SCENES[SCENE_NAME]["end"]       # 1542


def boat_y_at(f: float) -> float:
    """Smooth piecewise whisper-boat glide along the winding canal, pulling gently beside the waterside mailbox."""
    if f <= START_F:
        return -7.2
    if f <= 1472:
        u = (f - START_F) / float(1472 - START_F)
        return -7.2 + u * 12.3  # -7.2 -> +5.1 (passes right under FootbridgeMain @ Y=-0.8 around f=1342!)
    if f <= 1516:
        u = (f - 1472) / float(1516 - 1472)
        return 5.1 + u * 0.90   # +5.1 -> +6.0 (glides gently beside mailbox @ Y=+6.95)
    u = min(1.0, (f - 1516) / max(1.0, float(END_F - 1516)))
    return 6.0 + u * 0.25


# Boat-Locked Lead & Bank-to-Bank Tracking Camera:
# Camera ALWAYS stays 4.3m..5.3m AHEAD of the approaching boat (facing -Y toward Raka & Anouk!),
# passing cleanly under FootbridgeMain (z=1.70 < arch underside z=2.75) so BOTH characters stay 100% in frame!
CAMERA_KEYFRAMES = [
    # 1202..1265: Golden opening tracking ahead of approaching whisper boat, lush canal & cottages framing!
    (1202, (-1.35, -2.05, 1.85), (0.0,  -7.1, 1.18), 25.0, "linear"),
    (1265, (-0.55,  0.95, 1.70), (0.0,  -4.2, 1.18), 25.0, "linear"),
    # 1265..1335: Boat glides gracefully RIGHT UNDER solid grounded FootbridgeMain (Y=-0.8) with NPC crossing overhead!
    (1335, ( 0.95,  4.35, 1.82), (0.0,  -0.9, 1.24), 25.0, "linear"),
    # 1335..1418: Weave smoothly to left bank showcasing blooming hydrangeas, thatched farmhouses, ducks & BOTH Raka + Anouk!
    (1418, (-1.85,  7.75, 1.98), (0.10,  2.8, 1.22), 26.0, "linear"),
    # 1418..1472: Pull gracefully beside the waterside mailbox row (X=+2.45, Y=+6.95) as Anouk prepares parcel toss!
    (1472, (-1.45,  9.35, 2.00), (0.85,  5.6, 1.24), 26.0, "linear"),
    # 1472..1508: Clear golden arc shot capturing lid flipping open & parcel soaring cleanly INTO hollow mailbox!
    (1504, (-0.75,  9.45, 1.90), (1.65,  6.55, 1.32), 28.0, "expo"),
    # 1508..1542: Snappy match-cut push-in peering directly into the open hollow mailbox revealing stacked crackers!
    (1542, ( 1.15,  7.52, 1.50), (2.45,  6.95, 1.38), 35.0, "snap"),
]


def _build_thatched_cottage(name, loc, rot_z, brick_hex, col):
    """Authentic 18th-century Giethoorn Dutch Farmhouse: pitched rounded rietdak reed gable roof, dormer, green shutters & garden lamp!"""
    mat_brick = make_toon_material(f"DutchBrick_{brick_hex}", brick_hex, tex_type="brick", tex_scale=4.5)
    mat_reed = make_toon_material("ThatchedReedRoof", "#8D7552", tex_type="reed", tex_scale=3.2, tex_contrast=0.24)
    mat_shutter = make_toon_material("DutchGreenShutter", "#1E4F36", tex_type="wood", tex_scale=2.4)
    mat_white = make_toon_material("DutchCreamTrim", "#F5F0E2", tex_type="painted", tex_scale=2.5)
    mat_door = make_toon_material("DutchFrontDoor", "#265942", tex_type="wood", tex_scale=2.2)
    mat_win = make_toon_material("CottageGlassWarm", "#FBE0A2", emit_strength=1.05)

    parent = bpy.data.objects.new(name, None)
    parent.location = loc
    parent.rotation_euler = (0, 0, rot_z)
    col.objects.link(parent)

    body = create_mesh_box(f"{name}_body", (5.4, 4.0, 2.35), loc=(0, 0, 0), mat=mat_brick, col=col, bevel=0.05)
    body.parent = parent

    # Steeply pitched rounded hipped thatched reed roof (bmesh pitched gable prism — NOT stacked flat boxes!)
    bm = bmesh.new()
    rx, ry = 3.15, 2.45
    tx, ty = 2.15, 0.38
    z0, z1 = 2.15, 4.65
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

    # Arched reed eyebrow dormer window facing canal (-Y in local space) + brick chimney
    dorm = create_mesh_box(f"{name}_dorm", (1.35, 0.95, 1.05), loc=(0, -1.65, 2.45), mat=mat_white, col=col, bevel=0.04)
    dorm_cap = create_mesh_ellipsoid(f"{name}_dormcap", (0.88, 0.65, 0.36), subdiv=2, loc=(0, -1.72, 3.52), mat=mat_reed, col=col)
    dorm_gl = create_mesh_box(f"{name}_dormgl", (0.85, 0.08, 0.72), loc=(0, -2.14, 2.60), mat=mat_win, col=col, bevel=0.01)
    chim = create_mesh_box(f"{name}_chim", (0.62, 0.62, 1.35), loc=(1.35, 0.25, 4.15), mat=mat_brick, col=col, bevel=0.04)
    door = create_mesh_box(f"{name}_door", (0.92, 0.14, 1.85), loc=(0.0, -2.02, 0.0), mat=mat_door, col=col, bevel=0.03)
    door_fr = create_mesh_box(f"{name}_dfr", (1.12, 0.10, 1.98), loc=(0.0, -2.00, 0.0), mat=mat_white, col=col, bevel=0.02)
    for o in (dorm, dorm_cap, dorm_gl, chim, door, door_fr):
        o.parent = parent

    # Crisp white-framed Dutch mullion windows + dark green shutters on left & right of front door!
    for wx in (-1.65, 1.65):
        wf = create_mesh_box(f"{name}_wf_{wx}", (0.94, 0.12, 1.02), loc=(wx, -2.02, 0.85), mat=mat_white, col=col, bevel=0.02)
        wg = create_mesh_box(f"{name}_wg_{wx}", (0.72, 0.08, 0.80), loc=(wx, -2.06, 0.96), mat=mat_win, col=col, bevel=0.01)
        mull_v = create_mesh_box(f"{name}_mv_{wx}", (0.06, 0.10, 0.82), loc=(wx, -2.08, 0.95), mat=mat_white, col=col, bevel=0.01)
        mull_h = create_mesh_box(f"{name}_mh_{wx}", (0.74, 0.10, 0.06), loc=(wx, -2.08, 1.33), mat=mat_white, col=col, bevel=0.01)
        sh_l = create_mesh_box(f"{name}_shL_{wx}", (0.32, 0.08, 1.02), loc=(wx - 0.64, -2.04, 0.85), mat=mat_shutter, col=col, bevel=0.02)
        sh_r = create_mesh_box(f"{name}_shR_{wx}", (0.32, 0.08, 1.02), loc=(wx + 0.64, -2.04, 0.85), mat=mat_shutter, col=col, bevel=0.02)
        for o in (wf, wg, mull_v, mull_h, sh_l, sh_r):
            o.parent = parent

    return parent


def _build_solid_arched_footbridge(name, loc_y, col):
    """
    Authentic High Humpbacked Giethoorn Wooden Pedestrian Footbridge:
    Spans X = -4.2 .. +4.2 (1.6m onto BOTH manicured grass banks!),
    anchored by heavy vertical timber pilings sunk into the canal bed & solid stone abutments on both banks!
    Clear peak underside height = 2.78m -> camera & whisper boat glide smoothly underneath!
    """
    mat_wood = make_toon_material("GiethoornBridgeWood", "#63422D", tex_type="wood", tex_scale=2.2)
    mat_rail = make_toon_material("BridgeCreamRail", "#F2EBDC", tex_type="wood", tex_scale=2.0)
    mat_stone = make_toon_material("BridgeAbutStone", "#7D7870", tex_type="stone", tex_scale=3.0)
    fnd, walls, roof, fac = [], [], [], []

    def bridge_z(px: float) -> float:
        # Smooth arch from X=-4.2 (z=0.35 grounded on bank!) -> peak X=0 (z=2.82!) -> X=+4.2 (z=0.35!)
        u = max(0.0, min(1.0, (px + 4.2) / 8.4))
        return 0.34 + (math.sin(u * math.pi) ** 1.15) * 2.48

    # 1) Grounded stone & timber bank abutments + deep canal pilings (ZERO floating bridge ends!)
    for sx in (-1, 1):
        abut = create_mesh_box(f"{name}_abut_{sx}", (0.95, 1.95, 0.75), loc=(sx * 4.25, loc_y, -0.32), mat=mat_stone, col=col, bevel=0.05)
        fnd.append(abut)
        for px_pile in (sx * 2.68, sx * 3.55):
            pz_top = bridge_z(px_pile)
            for sy in (-0.72, 0.72):
                pile = create_mesh_cylinder(
                    f"{name}_pile_{px_pile}_{sy}", 0.095, pz_top + 0.65, segments=10,
                    loc=(px_pile, loc_y + sy, -0.60), mat=mat_wood, col=col,
                )
                fnd.append(pile)
            # Horizontal timber cross-brace tying each piling pair
            brace = create_mesh_box(f"{name}_brace_{px_pile}", (0.16, 1.62, 0.16), loc=(px_pile, loc_y, pz_top - 0.18), mat=mat_wood, col=col, bevel=0.02)
            fnd.append(brace)

    # 2) Continuous arched timber deck planks & stepped approach ramps from X=-4.2..+4.2
    n_planks = 15
    for i in range(n_planks):
        u = i / float(n_planks - 1)
        px = -4.2 + u * 8.4
        pz = bridge_z(px)
        # Numeric slope tangent
        dz = bridge_z(min(4.2, px + 0.15)) - bridge_z(max(-4.2, px - 0.15))
        slope = math.atan2(dz, 0.30)
        plank = create_mesh_box(
            f"{name}_plank_{i}", (0.64, 1.65, 0.16), loc=(px, loc_y, pz),
            rot=(0, -slope, 0), mat=mat_wood, col=col, bevel=0.02,
        )
        walls.append(plank)
        # Side wooden handrail posts & end newel posts planted into banks
        if i % 2 == 0 or i in (0, n_planks - 1):
            for sy in (-0.78, 0.78):
                post_h = 1.05 if i in (0, n_planks - 1) else 0.94
                post_r = 0.075 if i in (0, n_planks - 1) else 0.052
                post = create_mesh_cylinder(
                    f"{name}_post_{i}_{sy}", post_r, post_h, segments=8,
                    loc=(px, loc_y + sy, pz + 0.08), mat=mat_rail, col=col,
                )
                fac.append(post)

    # 3) Continuous curved cream timber top & mid railings spanning bank-to-bank
    for sy in (-0.78, 0.78):
        for i in range(n_planks - 1):
            px0 = -4.2 + (i / float(n_planks - 1)) * 8.4
            px1 = -4.2 + ((i + 1) / float(n_planks - 1)) * 8.4
            px = (px0 + px1) * 0.5
            pz0, pz1 = bridge_z(px0), bridge_z(px1)
            seg_len = math.hypot(px1 - px0, pz1 - pz0) + 0.06
            slope = math.atan2(pz1 - pz0, px1 - px0)
            for r_off, r_sz in [(0.96, 0.095), (0.52, 0.06)]:
                rail = create_mesh_box(
                    f"{name}_rail_{sy}_{i}_{r_off}", (seg_len, r_sz, r_sz),
                    loc=(px, loc_y + sy, (pz0 + pz1) * 0.5 + r_off),
                    rot=(0, -slope, 0), mat=mat_rail, col=col, bevel=0.02,
                )
                roof.append(rail)

    return fnd, walls, roof, fac, bridge_z


def _build_hollow_open_mailbox(name, loc, col, is_hero=False):
    """
    True HOLLOW OPEN-CAVITY Waterside Dutch Wooden Mailbox (NOT a solid cube!):
    Built from 4 separate walls (floor, back +X, left -Y, right +Y) leaving the canal-facing -X front
    and top cavity genuinely OPEN when the hinged lid flips up (+112°)!
    """
    mat_post = make_toon_material("MailboxPostWood", "#66432B", tex_type="wood", tex_scale=2.2)
    mat_mbox = make_toon_material("DutchMailboxGreen", "#234C38", tex_type="wood", tex_scale=2.2)
    mat_in = make_toon_material("DutchMailboxInterior", "#403125", tex_type="wood", tex_scale=2.2)
    mat_trim = make_toon_material("MailboxCreamTrim", "#F4ECE0", tex_type="painted", tex_scale=2.2)
    mat_flag = make_toon_material("MailboxPostOrange", "#FF6B00", tex_type="metal")

    grp = bpy.data.objects.new(name, None)
    grp.location = loc
    col.objects.link(grp)

    # Sturdy grounded post sunk cleanly into grass bank
    post = create_mesh_cylinder(f"{name}_post", 0.075, 1.48, segments=10, loc=(0, 0, -0.25), mat=mat_post, col=col)
    post.parent = grp

    # Hollow Box Dimensions: X = -0.26..+0.26 (0.52m deep), Y = -0.28..+0.28 (0.56m wide), Z = 1.18..1.62 (0.44m tall)
    # Front (-X facing canal & camera!) has a low front lip so interior cavity is completely accessible & visible!
    floor = create_mesh_box(f"{name}_floor", (0.52, 0.56, 0.055), loc=(0.0, 0.0, 1.18), mat=mat_in, col=col, bevel=0.01)
    back = create_mesh_box(f"{name}_back", (0.055, 0.56, 0.44), loc=(0.24, 0.0, 1.18), mat=mat_mbox, col=col, bevel=0.015)
    side_l = create_mesh_box(f"{name}_sideL", (0.52, 0.055, 0.44), loc=(0.0, -0.255, 1.18), mat=mat_mbox, col=col, bevel=0.015)
    side_r = create_mesh_box(f"{name}_sideR", (0.52, 0.055, 0.44), loc=(0.0,  0.255, 1.18), mat=mat_mbox, col=col, bevel=0.015)
    lip_f = create_mesh_box(f"{name}_frontLip", (0.055, 0.50, 0.14), loc=(-0.24, 0.0, 1.18), mat=mat_mbox, col=col, bevel=0.015)
    flag = create_mesh_box(f"{name}_flag", (0.04, 0.08, 0.24), loc=(0.02, 0.30, 1.36), mat=mat_flag, col=col, bevel=0.01)
    for o in (floor, back, side_l, side_r, lip_f, flag):
        o.parent = grp

    # Hinged Top + Front Flap Lid pivoted at back-top edge (+0.25, 0, 1.62)!
    lid_pivot = bpy.data.objects.new(f"{name}_LidPivot", None)
    lid_pivot.location = (0.25, 0.0, 1.62)
    col.objects.link(lid_pivot)
    lid_pivot.parent = grp

    lid_top = create_mesh_box(f"{name}_lidTop", (0.58, 0.62, 0.065), loc=(-0.26, 0.0, 0.0), mat=mat_trim, col=col, bevel=0.02)
    lid_front = create_mesh_box(f"{name}_lidFront", (0.05, 0.56, 0.28), loc=(-0.52, 0.0, -0.26), mat=mat_trim, col=col, bevel=0.015)
    lid_top.parent = lid_pivot
    lid_front.parent = lid_pivot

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

    # Warm Golden European Afternoon Painterly Sky + 3D Clouds + Subtle Mist Pass (ZERO black sky, ZERO cone god rays!)
    setup_painterly_world(
        scene,
        zenith_hex="#3476B4",
        mid_hex="#82BDE0",
        horizon_hex="#FFE2AC",
        cloud_hex="#FFF8EA",
        sun_hex="#FFE09C",
        sun_energy=4.6,
        sun_rot_deg=(68, -14, -52),
        fill_hex="#84BAE0",
        fill_energy=1.35,
        mist_start=18.0,
        mist_depth=78.0,
        mist_strength=0.22,
        mist_hex="#EDE3CE",
        add_3d_clouds=True,
        cloud_col=col_env,
    )

    # True Blender 4.2 Grease Pencil Line Art Modifier (3-Tier Hierarchy!)
    setup_grease_pencil_line_art(scene, col_hero, col_ctx, hero_thickness=12, ctx_thickness=6)

    mat_water = make_toon_material("GiethoornCanal", "#247276", tex_type="water", tex_scale=4.5, tex_contrast=0.24, shadow_factor=0.48, highlight_boost=0.30)
    mat_grass = make_toon_material("DutchLawnGrass", "#4B8E44", tex_type="foliage", tex_scale=4.5, tex_contrast=0.20)
    mat_ret = make_toon_material("CanalRetainWood", "#69452C", tex_type="wood", tex_scale=2.2)
    mat_parcel = make_toon_material("BrownParcelCraft", "#C48C54", tex_type="painted", tex_scale=3.0)
    mat_twine = make_toon_material("ParcelTwine", "#F2E6D0", tex_type="painted")
    mat_cracker = make_toon_material("MatchSenbei", "#DC9F54", tex_type="painted", tex_scale=3.2)
    mat_band = make_toon_material("MatchSenbeiBand", "#D92B22", tex_type="fabric")
    mat_lamp_m = make_toon_material("GardenLampIron", "#242B30", tex_type="metal")
    mat_lamp_g = make_toon_material("GardenLampGlow", "#FFE598", emit_strength=2.6)
    mat_reed_g = make_toon_material("CanalReedGreen", "#3D7A3C", tex_type="foliage", tex_scale=3.0)
    mat_peb = make_toon_material("BankCobble", "#8C8A82", tex_type="stone", tex_scale=3.0)

    # 1) Shimmering Narrow Winding Canal + Manicured Green Grass Banks (ZERO Asphalt!)
    canal = create_displaced_terrain(
        "CanalWater", 12.0, 72.0, subdiv=36,
        height_fn=lambda x, y: math.sin(y * 1.45 + x * 0.9) * 0.032,
        mat=mat_water, col=col_env,
    )
    canal.location = (0.0, 2.0, 0.0)

    bank_l = create_displaced_terrain(
        "CanalBankLeft", 16.0, 72.0, subdiv=28,
        height_fn=lambda x, y: 0.36 + math.sin(y * 0.22) * 0.05,
        mat=mat_grass, col=col_env,
    )
    bank_l.location = (-10.6, 2.0, 0.0)
    bank_r = create_displaced_terrain(
        "CanalBankRight", 16.0, 72.0, subdiv=28,
        height_fn=lambda x, y: 0.36 + math.cos(y * 0.22) * 0.05,
        mat=mat_grass, col=col_env,
    )
    bank_r.location = (10.6, 2.0, 0.0)
    create_mesh_box("BankRetainL", (0.24, 68.0, 0.62), loc=(-2.62, 2.0, -0.22), mat=mat_ret, col=col_env, bevel=0.02)
    create_mesh_box("BankRetainR", (0.24, 68.0, 0.62), loc=( 2.62, 2.0, -0.22), mat=mat_ret, col=col_env, bevel=0.02)

    # 2) LAYER 1 HERO PROPS (10%): Solid Grounded Arched Footbridges + Sculpted Curved Whisper Boat + Hollow Open Mailbox + Flying Parcel!
    # Main Arched Footbridge right at Y = -0.8 (boat glides cleanly underneath @ f=1335!)
    _, _, _, _, b1_z_fn = _build_solid_arched_footbridge("FootbridgeMain", -0.8, col_hero)
    # Far Arched Footbridge at Y = -11.5 (visible behind the approaching boat!)
    b2_f, b2_w, b2_r, b2_fa, _ = _build_solid_arched_footbridge("FootbridgeBack", -11.5, col_hero)
    animate_architectural_buildup(b2_f, b2_w, b2_r, b2_fa, start_f=CUES["desa_giethoorn"] - 14, total_dur_f=24)

    # Sculpted Curved Tapered Wooden Electric Whisper Boat (fluisterboot!) gliding smoothly along canal!
    boat_grp = build_stylized_boat("ElectricWhisperBoat", (0.0, boat_y_at(START_F), 0.04), 0.0, "#8C522E", "#F2E9D6", kind="whisper", col=col_hero)
    for f in range(START_F, END_F + 1, 4):
        by = boat_y_at(f)
        boat_grp.location = (0.0, by, 0.04 + math.sin(f * 0.14) * 0.028)
        boat_grp.rotation_euler = (math.sin(f * 0.14) * 0.018, math.cos(f * 0.11) * 0.022, 0.0)
        boat_grp.keyframe_insert("location", frame=f)
        boat_grp.keyframe_insert("rotation_euler", frame=f)

    # Row of 3 Hollow Open-Cavity Waterside Wooden Mailboxes along right canal edge (Hero at Y = +6.95!)
    hero_lid_pivot = None
    for idx, my in enumerate([5.85, 6.95, 8.05]):
        _, lid_p = _build_hollow_open_mailbox(f"WatersideMailbox_{idx}", (2.45, my, 0.26), col_hero, is_hero=(idx == 1))
        if idx == 1:
            hero_lid_pivot = lid_p

    # CRITICAL FIX: Lid flips WIDE OPEN FIRST (1478..1490) BEFORE parcel arrives (1516) — ZERO wall/lid clipping!
    hero_lid_pivot.rotation_euler = (0.0, 0.0, 0.0)
    hero_lid_pivot.keyframe_insert("rotation_euler", frame=1476)
    hero_lid_pivot.rotation_euler = (0.0, math.radians(114.0), 0.0)  # Swings UP & BACK around +Y hinge!
    hero_lid_pivot.keyframe_insert("rotation_euler", frame=1490)
    hero_lid_pivot.keyframe_insert("rotation_euler", frame=END_F)

    # Match-cut Round Shika-Senbei Cracker Stack inside the OPEN hollow mailbox cavity (pops up @ 1518..1542)!
    cracker_grp = bpy.data.objects.new("MatchCrackerStack", None)
    cracker_grp.location = (2.44, 6.95, 1.48)
    col_hero.objects.link(cracker_grp)
    for ci in range(4):
        cr = create_mesh_cylinder(f"MatchCracker_{ci}", 0.14, 0.032, segments=14, loc=(0, 0, ci * 0.036), mat=mat_cracker, col=col_hero)
        cr.parent = cracker_grp
    bnd = create_mesh_cylinder("MatchCrackerBand", 0.145, 0.065, segments=14, loc=(0, 0, 0.04), mat=mat_band, col=col_hero)
    bnd.parent = cracker_grp
    cracker_grp.scale = (0.01, 0.01, 0.01); cracker_grp.keyframe_insert("scale", frame=1516)
    cracker_grp.scale = (1.35, 1.35, 1.35); cracker_grp.keyframe_insert("scale", frame=1542)

    # Flying Brown Twine-Tied Parcel tossed cleanly by Anouk from stern straight INTO the open hollow mailbox!
    parcel_grp = bpy.data.objects.new("FlyingParcel", None)
    col_hero.objects.link(parcel_grp)
    pbox = create_mesh_box("ParcelBox", (0.30, 0.24, 0.18), loc=(0, 0, 0), mat=mat_parcel, col=col_hero, bevel=0.025, pivot_bottom=False)
    tw1 = create_mesh_box("ParcelTwine1", (0.31, 0.04, 0.19), loc=(0, 0, 0), mat=mat_twine, col=col_hero, bevel=0.005, pivot_bottom=False)
    tw2 = create_mesh_box("ParcelTwine2", (0.04, 0.25, 0.19), loc=(0, 0, 0), mat=mat_twine, col=col_hero, bevel=0.005, pivot_bottom=False)
    for o in (pbox, tw1, tw2):
        o.parent = parcel_grp

    # Parcel rides with Anouk until f=1488, arcs high over canal (f=1500), and drops cleanly straight INTO open hollow box (f=1515)!
    for f in range(START_F, 1488, 6):
        by = boat_y_at(f)
        parcel_grp.location = (0.50, by - 0.65, 1.24)
        parcel_grp.rotation_euler = (0.0, 0.0, 0.2)
        parcel_grp.scale = (1.0, 1.0, 1.0)
        parcel_grp.keyframe_insert("location", frame=f)
        parcel_grp.keyframe_insert("rotation_euler", frame=f)
        parcel_grp.keyframe_insert("scale", frame=f)

    for f, loc_p, rot_p, sc_p in [
        (1488, (0.52, 4.78, 1.48), (0.0, 0.0, 0.2), 1.0),
        (1496, (1.15, 5.65, 2.38), (1.1, 1.6, 0.8), 1.0),
        (1504, (1.78, 6.42, 2.42), (2.2, 3.0, 1.6), 1.0),
        (1511, (2.18, 6.82, 1.88), (3.0, 4.2, 2.3), 1.0),  # Clears open front-top rim cleanly!
        (1516, (2.44, 6.95, 1.56), (3.14, 4.6, 2.8), 0.92),  # Inside open hollow interior!
        (1522, (2.44, 6.95, 1.54), (3.14, 4.6, 2.8), 0.01),  # Replaced by match-cut crackers!
    ]:
        parcel_grp.location = loc_p
        parcel_grp.rotation_euler = rot_p
        parcel_grp.scale = (sc_p, sc_p, sc_p)
        parcel_grp.keyframe_insert("location", frame=f)
        parcel_grp.keyframe_insert("rotation_euler", frame=f)
        parcel_grp.keyframe_insert("scale", frame=f)

    # 3) LAYER 2 STORYTELLING PROPS (30%): Authentic Thatched Cottages + Weeping Willows + Hydrangeas + Bikes + Garden Lamps!
    cottages = []
    cottage_specs = [
        ("CottageL1", (-7.1, -9.2, 0.36), math.radians(-90), "#A64B38"),
        ("CottageR1", ( 7.1, -5.8, 0.36), math.radians( 90), "#C48A5A"),
        ("CottageL2", (-7.1, -0.5, 0.36), math.radians(-90), "#944234"),
        ("CottageR2", ( 7.1,  3.2, 0.36), math.radians( 90), "#B56A48"),
        ("CottageL3", (-7.1,  8.0, 0.36), math.radians(-90), "#A8523C"),
        ("CottageR3", ( 7.1, 11.2, 0.36), math.radians( 90), "#BA7C4E"),
    ]
    for cname, cloc, crot, bhex in cottage_specs:
        cottages.append(_build_thatched_cottage(cname, cloc, crot, bhex, col_ctx))
    animate_procedural_wave(cottages, start_f=CUES["desa_giethoorn"] - 16, stagger_f=3, dur_f=16, drop_z=1.8)

    # Organic Weeping Willow Trees with drooping foliage fronds & gentle breeze sway!
    willow_locs = [(-4.2, -13.5, 1.05), (4.4, -8.5, 1.10), (-4.4, -4.6, 1.0), (4.5, 0.6, 1.08), (-4.3, 4.8, 1.05), (4.6, 10.2, 1.12)]
    for idx, (tx, ty, sc) in enumerate(willow_locs):
        _, w_can = build_stylized_tree(
            f"WeepingWillow_{idx}", (tx, ty, 0.34), sc, "#5A402E",
            ["#5C9642", "#72AA50", "#4A8036"], style="willow", col=col_ctx, seed=40 + idx,
        )
        for f in range(START_F, END_F + 1, 24):
            w_can.rotation_euler = (math.sin(f * 0.08 + idx) * 0.045, math.cos(f * 0.06 + idx) * 0.045, 0)
            w_can.keyframe_insert("rotation_euler", frame=f)

    # Lush Blooming Blue, Pink & Lavender Hydrangea Shrubs along both manicured banks (ZERO cubes!)
    hyd_rng = random.Random(404)
    hyd_colors = ["#5D8EEB", "#EB78A8", "#9B7CE8", "#6CA4F2", "#F28CB6"]
    for i in range(18):
        side = -1 if i % 2 == 0 else 1
        hx = side * hyd_rng.uniform(3.1, 4.3)
        hy = -11.5 + i * 1.35
        # Keep right mailbox clear zone around Y=5.4..8.4
        if side == 1 and 5.2 <= hy <= 8.5:
            hx = 4.6
        build_hydrangea_cluster(f"Hydrangea_{i}", (hx, hy, 0.36), hyd_colors[i % len(hyd_colors)], col=col_ctx, seed=410 + i)

    # Parked Dutch Bicycles beside the wooden footbridges & waterside garden lamp posts!
    build_stylized_bicycle("DutchBike_1", (-3.9, 0.8, 0.36), math.radians(28), "#224F7A", col=col_ctx)
    build_stylized_bicycle("DutchBike_2", ( 3.9, -2.5, 0.36), math.radians(-145), "#C84B31", col=col_ctx)
    build_stylized_bicycle("DutchBike_3", (-3.8, 6.2, 0.36), math.radians(15), "#2F6B4E", col=col_ctx)

    for li, (lx, ly) in enumerate([(-3.2, -3.5), (3.2, 2.2), (-3.2, 4.5), (3.4, 8.8)]):
        create_mesh_cylinder(f"LampPost_{li}", 0.05, 2.15, segments=8, loc=(lx, ly, 0.35), mat=mat_lamp_m, col=col_ctx)
        create_mesh_box(f"LampLantern_{li}", (0.26, 0.26, 0.34), loc=(lx, ly, 2.45), mat=mat_lamp_g, col=col_ctx, bevel=0.04)
        create_mesh_cylinder(f"LampCap_{li}", 0.22, 0.16, segments=6, loc=(lx, ly, 2.78), mat=mat_lamp_m, col=col_ctx, radius_top=0.04)

    # 4) LAYER 3 LIVING BUSY VILLAGE & MICRO CLUTTER (60%):
    # Organic Swimming Duck Family with pulsing water ripple rings gliding smoothly beside the whisper boat!
    for di, (dx, d_off, sc) in enumerate([(1.28, 1.8, 1.0), (1.48, 1.15, 0.65), (1.15, 0.80, 0.62)]):
        duck, rip = build_organic_duck(f"CanalDuck_{di}", (dx, boat_y_at(START_F) + d_off, 0.02), sc, col_fx)
        for f in range(START_F, END_F + 1, 8):
            by = boat_y_at(f)
            duck.location = (dx + math.sin(f * 0.10 + di) * 0.14, by + d_off, 0.02 + math.sin(f * 0.25 + di) * 0.022)
            duck.rotation_euler = (0.0, 0.0, math.sin(f * 0.09 + di) * 0.12)
            duck.keyframe_insert("location", frame=f)
            duck.keyframe_insert("rotation_euler", frame=f)
            rp = 0.88 + 0.32 * ((f * 0.05 + di * 0.33) % 1.0)
            rip.scale = (rp, rp, 1.0)
            rip.keyframe_insert("scale", frame=f)

    # Active Dutch Villager NPCs: one crossing FootbridgeMain overhead & two strolling/gardening on banks!
    npc_bridge = build_stylized_npc("DutchNPC_Bridge", (-2.6, -0.8, b1_z_fn(-2.6) + 0.16), math.radians(-90), "#2E6A8E", "#2C3545", "#F0C442", hair_hex="#C98A42", style="dutch", col=col_ctx)
    for f in range(START_F, END_F + 1, 10):
        u = (f - START_F) / max(1.0, float(END_F - START_F))
        nx = -2.8 + u * 5.6
        npc_bridge.location = (nx, -0.8, b1_z_fn(nx) + 0.16 + abs(math.sin(f * 0.24)) * 0.04)
        npc_bridge.keyframe_insert("location", frame=f)

    npc_bank_l = build_stylized_npc("DutchNPC_BankL", (-3.7, 2.2, 0.36), math.radians(-70), "#D95D39", "#293954", "#F4EAD8", hair_hex="#5A3A28", style="dutch", col=col_ctx)
    npc_bank_r = build_stylized_npc("DutchNPC_BankR", ( 4.2, -3.5, 0.36), math.radians(105), "#3C7A52", "#3A312C", "#F0A830", hair_hex="#D6A65C", style="dutch", col=col_ctx)
    for f in (START_F, 1370, END_F):
        npc_bank_l.rotation_euler = (0, 0, math.radians(-70 + math.sin(f * 0.04) * 16))
        npc_bank_l.keyframe_insert("rotation_euler", frame=f)
        npc_bank_r.rotation_euler = (0, 0, math.radians(105 + math.cos(f * 0.04) * 14))
        npc_bank_r.keyframe_insert("rotation_euler", frame=f)

    # Micro clutter: shoreline canal reeds & cobblestones grounded via raycast
    tmpl_reed = create_mesh_cylinder("TmplReed", 0.032, 0.62, segments=5, loc=(0, 0, -50), mat=mat_reed_g, col=col_clut, radius_top=0.008)
    tmpl_cob = create_mesh_ellipsoid("TmplCobble", (0.14, 0.11, 0.05), subdiv=1, loc=(0, 0, -50), mat=mat_peb, col=col_clut)
    scatter_micro_clutter(
        "CanalReedsL", [tmpl_reed, tmpl_cob], bank_l,
        cluster_centers=[(-3.0, -8.5), (-3.0, -3.5), (-3.0, 2.5), (-3.0, 7.5)],
        per_cluster=9, cluster_radius=0.85, col=col_clut, seed=44, embed=0.03,
    )
    scatter_micro_clutter(
        "CanalReedsR", [tmpl_reed, tmpl_cob], bank_r,
        cluster_centers=[(3.0, -7.5), (3.0, -2.0), (3.0, 3.5), (3.0, 9.8)],
        per_cluster=9, cluster_radius=0.85, col=col_clut, seed=45, embed=0.03,
    )

    # 5) CONTINUOUS BOAT-LOCKED 3D CAMERA RIG
    cam_obj, _ = build_animated_camera(scene, CAMERA_KEYFRAMES, START_F, END_F)

    # 6) 2.5D HYBRID PYTHON CHARACTERS — BOTH ANOUK & RAKA CLEARLY IN FRAME & FACING FORWARD (+Y -> facing_yaw ~ 180°)!
    lipsync = load_vo_lipsync(fps=30)

    def anouk_state(f: int):
        t = f / 30.0
        by = boat_y_at(f)
        if f >= 1475:
            # Nimble dynamic parcel toss cleanly toward right bank open mailbox!
            u = min(1.0, (f - 1475) / 18.0)
            return {
                "pos": (0.28, by - 0.85, 0.28),
                "facing_yaw": 135.0,  # Turned 3/4 toward right bank mailbox & camera!
                "animation": "free",
                "torso_lean_deg": -4.0 + u * 12.0,
                "cape_sway": 16.0,
                "right_hand_target": (88, 218 - u * 58, 40),
                "left_hand_target": (-48, 270, 26),
                "eyes": "happy",
            }
        return {
            "pos": (0.28, by - 0.85, 0.28),
            "facing_yaw": 168.0,  # Facing forward (+Y) down the canal directly toward leading camera!
            "animation": "free",
            "pelvis_y": math.sin(t * 3.0) * 2.2,
            "cape_sway": 14.0 + math.sin(t * 5.0) * 5.0,
            "right_hand_target": (64, 264, 28),
            "left_hand_target": (-52, 266, 28),
            "eyes": "honey_oval",
        }

    def raka_state(f: int):
        t = f / 30.0
        by = boat_y_at(f)
        mo = lipsync[f] if f < len(lipsync) else 0.0
        return {
            "pos": (-0.28, by + 0.85, 0.28),
            "facing_yaw": 192.0,  # Facing forward (+Y) & slightly toward camera/Anouk!
            "animation": "free",
            "pelvis_y": 10.0 + math.sin(t * 4.2) * 2.6,
            "torso_lean_deg": 4.0,
            "mouth_open": mo,
            "eyes": "happy",
            "right_hand_target": (82, 210 + math.sin(t * 4.0) * 8, 36),
            "left_hand_target": (-54, 272, 26),
        }

    frames = list(frames_for_sprites) if frames_for_sprites is not None else list(range(START_F, END_F + 1))
    anouk_dir = render_character_frames_for_scene(SCENE_NAME, "anouk", AnoukCharacter, frames, CAMERA_KEYFRAMES, anouk_state)
    raka_dir = render_character_frames_for_scene(SCENE_NAME, "raka", RakaCharacter, frames, CAMERA_KEYFRAMES, raka_state)

    anouk_obj, anouk_tex = create_character_billboard_in_blender("Anouk", anouk_dir, START_F, END_F, cam_obj, anouk_state, height_m=1.78, tint_hex="#FFF2D6", tint_strength=0.08, col=col_chars, single_frame_override=single_frame_override)
    raka_obj, raka_tex = create_character_billboard_in_blender("Raka", raka_dir, START_F, END_F, cam_obj, raka_state, height_m=1.74, tint_hex="#FFF2D6", tint_strength=0.08, col=col_chars, single_frame_override=single_frame_override)

    return scene, {"anouk": (anouk_obj, anouk_tex, anouk_dir), "raka": (raka_obj, raka_tex, raka_dir)}
