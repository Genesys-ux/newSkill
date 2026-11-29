"""
scene_01_diomede.py (v4 Real GLB Asset Integration) — Little & Big Diomede, Bering Strait, Alaska
Frames 0..512 (0.00s .. 17.07s @ 30fps)
Real GLB Catalog Assets Integrated (apply_cel_shade=True):
  - `husky`: Rigged animated Arctic sled dog sitting warmly on the snowy pier (`Idle` clip!)
  - `rock_medium`, `rock_medium_2`, `rock_medium_3`: Instanced coastal granite & snow-dusted boulders
  - `pine`, `pine_2`, `pine_3`: Instanced frosted sub-Arctic coastal pines on island slopes
  - `box`: Authentic wooden cargo crates stacked on the snowy pier
  - `fence`, `fence_piece`: Pier timber safety railings
  - `power_box`: Pier electrical/generator box
  - `pebble_round`, `pebble_round_2`, `pebble_round_3`: Instanced icy rock & snow micro-clutter snapped via ray_cast!
"""

import math
import random
import bpy
import bmesh

from timeline import SCENES, CUES
from style_engine import (
    reset_scene, configure_render, ensure_collection, make_toon_material,
    setup_painterly_world, setup_grease_pencil_line_art,
    create_mesh_box, create_mesh_cylinder, create_mesh_ellipsoid, create_displaced_terrain,
    make_safe_3d_plaque, set_visibility_window,
    animate_popup, animate_procedural_wave, animate_architectural_buildup,
    build_animated_camera,
)
from asset_library import build_sculpted_mountain_range, build_stylized_boat
from asset_loader import import_asset, scatter_asset_instances, set_rig_action_sequence
from char_bridge import (
    load_vo_lipsync, render_character_frames_for_scene, create_character_billboard_in_blender,
)
from raka_character import RakaCharacter
from nuka_character import NukaCharacter
from npc_25d_factory import NPC_Diomede_1, NPC_Diomede_2


SCENE_NAME = "scene_01_diomede"
START_F = SCENES[SCENE_NAME]["start"]   # 0
END_F = SCENES[SCENE_NAME]["end"]       # 512

CAMERA_KEYFRAMES = [
    (0,   (-2.4, -7.8, 2.55),  (-0.55, 0.0, 1.85), 24.0, "snap"),
    (42,  (-0.85, -3.5, 2.10), (-0.55, 0.0, 1.92), 30.0, "overshoot"),
    (150, (-0.65, -2.65, 2.12), (-0.55, 0.0, 1.98), 34.0, "expo"),
    (248, (1.8,  -10.2, 5.2),  (0.5,  11.0, 2.6),  23.0, "expo"),
    (360, (-3.6,  -7.6, 3.15), (0.8,  10.5, 2.2),  23.0, "expo"),
    (462, (0.6,   -9.4, 4.65), (0.6,  11.5, 2.8),  22.0, "overshoot"),
    (496, (-0.75, -3.4, 2.25), (-0.55, 0.0, 1.75), 28.0, "expo"),
    (512, (-0.55, -2.0, 1.05), (-0.55, 0.4, 0.35), 22.0, "snap"),
]


def _build_stilt_cabin(name, loc, wall_hex, roof_hex, col):
    mat_stilt = make_toon_material("DiomedeStiltWood", "#4C3A2E", tex_type="wood", tex_scale=2.2, shadow_factor=0.28)
    mat_wall = make_toon_material(f"DiomedeWall_{wall_hex}", wall_hex, tex_type="wood", tex_scale=2.4, shadow_factor=0.30)
    mat_roof = make_toon_material(f"DiomedeRoof_{roof_hex}", roof_hex, tex_type="painted", tex_scale=2.4, shadow_factor=0.42, shadow_blue=0.58)
    mat_win = make_toon_material("DiomedeWarmWin", "#FFD476", emit_strength=1.85)
    mat_trim = make_toon_material("DiomedeTrim", "#E5ECF4", tex_type="painted")
    mat_door = make_toon_material("DiomedeDoor", "#382820", tex_type="wood")

    px, py, pz = loc
    fnd, walls, roof, fac = [], [], [], []
    for sx in (-1.15, 1.15):
        for sy in (-0.90, 0.90):
            fnd.append(create_mesh_cylinder(f"{name}_st_{sx}_{sy}", 0.11, 2.4, segments=8, loc=(px + sx, py + sy, pz - 1.9), mat=mat_stilt, col=col))
    fnd.append(create_mesh_box(f"{name}_deck", (2.9, 2.4, 0.22), loc=(px, py, pz + 0.4), mat=mat_stilt, col=col, bevel=0.03))
    walls.append(create_mesh_box(f"{name}_body", (2.55, 2.05, 1.88), loc=(px, py, pz + 0.62), mat=mat_wall, col=col, bevel=0.05))

    bm = bmesh.new()
    v0 = bm.verts.new((-1.52, -1.24, 0.0)); v1 = bm.verts.new((1.52, -1.24, 0.0))
    v2 = bm.verts.new((1.52, 1.24, 0.0));   v3 = bm.verts.new((-1.52, 1.24, 0.0))
    v4 = bm.verts.new((-1.52, 0.0, 0.98));  v5 = bm.verts.new((1.52, 0.0, 0.98))
    for face in [(0, 1, 5, 4), (2, 3, 4, 5), (0, 4, 3), (1, 2, 5), (0, 3, 2, 1)]:
        bm.faces.new([[v0, v1, v2, v3, v4, v5][k] for k in face])
    rm = bpy.data.meshes.new(f"{name}_roof_m")
    bm.to_mesh(rm); bm.free()
    ro = bpy.data.objects.new(f"{name}_roof", rm)
    ro.location = (px, py, pz + 2.46)
    ro.data.materials.append(mat_roof)
    col.objects.link(ro)
    roof.append(ro)
    roof.append(create_mesh_cylinder(f"{name}_chim", 0.12, 0.95, segments=8, loc=(px + 0.72, py + 0.25, pz + 2.86), mat=mat_stilt, col=col))

    fac.append(create_mesh_box(f"{name}_door", (0.58, 0.10, 1.25), loc=(px, py - 1.04, pz + 0.64), mat=mat_door, col=col, bevel=0.02))
    for wx in (-0.75, 0.75):
        fac.append(create_mesh_box(f"{name}_wt_{wx}", (0.64, 0.08, 0.62), loc=(px + wx, py - 1.02, pz + 1.36), mat=mat_trim, col=col, bevel=0.01))
        fac.append(create_mesh_box(f"{name}_w_{wx}", (0.50, 0.08, 0.48), loc=(px + wx, py - 1.05, pz + 1.43), mat=mat_win, col=col, bevel=0.01))
    return fnd, walls, roof, fac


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
        zenith_hex="#183868",
        mid_hex="#4678AD",
        horizon_hex="#F4C498",
        cloud_hex="#F7E5D4",
        sun_hex="#FFD294",
        sun_energy=4.6,
        sun_rot_deg=(70, 10, -44),
        fill_hex="#5A8AC8",
        fill_energy=0.35,
        ambient_hex="#4B72A8",
        ambient_strength=0.22,
        mist_start=22.0,
        mist_depth=78.0,
        mist_strength=0.28,
        mist_hex="#C6D8EC",
        add_3d_clouds=True,
        cloud_col=col_env,
    )

    mat_sea = make_toon_material("ArcticSea", "#174268", tex_type="water", tex_scale=3.8, tex_contrast=0.20, shadow_factor=0.30, shadow_blue=0.58)
    mat_snow = make_toon_material("ArcticSnow", "#EDF4FC", tex_type="painted", tex_scale=2.5, tex_contrast=0.10, shadow_factor=0.42, shadow_blue=0.60, ao_strength=0.38)
    mat_ice = make_toon_material("SeaIceFloe", "#C4DFF4", tex_type="stone", tex_scale=2.6, tex_contrast=0.16, shadow_factor=0.38, shadow_blue=0.55)
    mat_rock = make_toon_material("DiomedeGranite", "#445163", tex_type="stone", tex_scale=2.4, tex_contrast=0.22, shadow_factor=0.26, shadow_blue=0.55)
    mat_dock = make_toon_material("DockPlanks", "#74543B", tex_type="wood", tex_scale=2.2, tex_contrast=0.16, shadow_factor=0.28, ao_strength=0.38)
    mat_rope = make_toon_material("MooringRope", "#C8A978", tex_type="reed", tex_scale=2.8)
    mat_drum_b = make_toon_material("FuelDrumBlue", "#286296", tex_type="metal", tex_scale=2.4)
    mat_drum_r = make_toon_material("FuelDrumRed", "#C43F32", tex_type="metal", tex_scale=2.4)
    mat_neon = make_toon_material("DateLineNeon", "#22F2FF", emit_strength=3.2)
    mat_halo = make_toon_material("CompassHaloGold", "#44E8FF", emit_strength=2.1, alpha=0.72)
    mat_flake = make_toon_material("SoftSnowFlake", "#FFFFFF", emit_strength=1.15, alpha=0.52)

    # 1) BERING STRAIT SEA + TWO SEPARATED SNOWY CLIFF ISLANDS
    sea = create_displaced_terrain(
        "BeringStraitSea", 160.0, 180.0, subdiv=40,
        height_fn=lambda x, y: math.sin(x * 0.42) * 0.08 + math.cos(y * 0.32) * 0.08,
        mat=mat_sea, col=col_env,
    )
    sea.location = (0, 35, 0)

    cliff_l = build_sculpted_mountain_range("LittleDiomedeCliff", (-11.5, 4.5, 0.0), 22.0, 22.0, 13.5, "#425062", "#EDF4FC", seed=17, col=col_env, cap_ratio=0.42)
    build_sculpted_mountain_range("BigDiomedeIsland", (10.5, 34.0, 0.0), 30.0, 24.0, 15.5, "#3B4B62", "#E9F2FA", seed=29, col=col_env, cap_ratio=0.38)
    build_sculpted_mountain_range("FarArcticRidge", (-18.0, 52.0, -0.3), 42.0, 20.0, 12.0, "#4B6280", "#DDEBF7", seed=33, col=col_env, cap_ratio=0.45)

    # Instanced REAL GLB Granite Boulders & Frosted Coastal Pines snapped precisely onto Little Diomede cliff!
    scatter_asset_instances(
        ["rock_medium", "rock_medium_2", "rock_medium_3"], cliff_l,
        cluster_centers=[(-5.5, 4.5), (-7.2, 1.5), (-6.0, -1.5), (-8.5, 6.2)],
        per_cluster=3, cluster_radius=2.2, scale_range=(0.85, 1.15), target_height_m=1.45,
        col=col_ctx, apply_cel_shade=True, tint_hex="#5A6C82", tint_strength=0.45,
        seed=101, embed=0.18, name_prefix="ArcticBoulder",
    )
    scatter_asset_instances(
        ["pine", "pine_2", "pine_3"], cliff_l,
        cluster_centers=[(-9.2, 6.8), (-11.5, 3.0), (-8.5, -3.5)],
        per_cluster=2, cluster_radius=2.0, scale_range=(0.85, 1.15), target_height_m=4.6,
        col=col_env, apply_cel_shade=True, tint_hex="#D6E8F8", tint_strength=0.42,
        tint_material_filter=["leaves"], seed=102, embed=0.12, name_prefix="ArcticPine",
    )

    # 2) LAYER 1 HERO PROPS: Snowy Plank Pier + Real GLB Husky + Moored Boat + Neon Date Line + Signs!
    dock_z = 0.68
    dock_deck = create_mesh_box("SnowyDockDeck", (7.6, 5.6, 0.28), loc=(0.0, 0.0, dock_z - 0.28), mat=mat_dock, col=col_hero, bevel=0.04)
    create_mesh_box("DockCurbFront", (7.6, 0.20, 0.14), loc=(0.0, 2.70, dock_z), mat=mat_dock, col=col_hero, bevel=0.02)
    for px in (-3.2, -1.6, 0.0, 1.6, 3.2):
        for py in (-2.4, 2.4):
            create_mesh_cylinder(f"DockPile_{px}_{py}", 0.16, 2.2, segments=10, loc=(px, py, -0.95), mat=mat_dock, col=col_hero)
    for bx, by in [(-2.9, 2.2), (2.9, 2.2), (-2.9, -2.2)]:
        create_mesh_cylinder(f"Bollard_{bx}_{by}", 0.15, 0.58, segments=10, loc=(bx, by, dock_z), mat=mat_dock, col=col_hero)
        for r_i in range(3):
            bpy.ops.mesh.primitive_torus_add(major_radius=0.19, minor_radius=0.038, location=(bx, by, dock_z + 0.12 + r_i * 0.078))
            rp = bpy.context.active_object; rp.name = f"Rope_{bx}_{by}_{r_i}"; rp.data.materials.append(mat_rope)
            bpy.context.scene.collection.objects.unlink(rp); col_hero.objects.link(rp)

    # REAL RIGGED & ANIMATED GLB ARCTIC HUSKY sitting happily beside Nuka on the snowy pier!
    husky_root, husky_arm, husky_acts = import_asset(
        "husky", loc=(1.65, 0.15, dock_z), rot_z=math.radians(-28),
        target_height_m=0.78, col=col_hero, apply_cel_shade=True,
        ground_obj=dock_deck, embed=0.0, name="ArcticPierHusky", keep_armature=True,
    )
    set_rig_action_sequence(husky_arm, husky_acts, [(0, 512, "Idle_2_AnimalArmature")])

    skiff = build_stylized_boat("MooredInuitSkiff", (4.55, 1.2, 0.08), math.radians(-18), "#B84432", "#E8DFCE", kind="skiff", col=col_hero)
    for f in (0, 256, 512):
        skiff.location.z = 0.08 + math.sin(f * 0.08) * 0.05
        skiff.rotation_euler = (math.sin(f * 0.07) * 0.035, math.cos(f * 0.06) * 0.035, math.radians(-18))
        skiff.keyframe_insert("location", frame=f); skiff.keyframe_insert("rotation_euler", frame=f)

    # Opening Hook Compass Halo spinning BEHIND Raka
    halo_grp = bpy.data.objects.new("HookCompassHalo", None)
    halo_grp.location = (-0.55, 1.55, 2.15)
    col_fx.objects.link(halo_grp)
    bpy.ops.mesh.primitive_torus_add(major_radius=1.15, minor_radius=0.035, location=(0, 0, 0), rotation=(math.radians(90), 0, 0))
    hr = bpy.context.active_object; hr.name = "HookRingOuter"; hr.data.materials.append(mat_halo); hr.visible_shadow = False
    bpy.context.scene.collection.objects.unlink(hr); col_fx.objects.link(hr); hr.parent = halo_grp
    bpy.ops.mesh.primitive_torus_add(major_radius=0.82, minor_radius=0.022, location=(0, 0, 0), rotation=(math.radians(90), 0, 0))
    hr2 = bpy.context.active_object; hr2.name = "HookRingInner"; hr2.data.materials.append(mat_neon); hr2.visible_shadow = False
    bpy.context.scene.collection.objects.unlink(hr2); col_fx.objects.link(hr2); hr2.parent = halo_grp
    set_visibility_window(halo_grp, show_frame=0, hide_frame=90)
    for f, rz, sc in [(0, 0.0, 1.05), (58, 3.8, 1.0), (88, 6.2, 0.01)]:
        halo_grp.rotation_euler = (0, rz, 0); halo_grp.scale = (sc, sc, sc)
        halo_grp.keyframe_insert("rotation_euler", frame=f); halo_grp.keyframe_insert("scale", frame=f)

    # Neon Dashed Date Line
    dateline_segs = []
    for i in range(14):
        seg = create_mesh_box(f"DateLineSeg_{i:02d}", (0.34, 2.6, 0.42), loc=(1.6, 4.5 + i * 3.1, 0.25), mat=mat_neon, col=col_fx, bevel=0.05)
        dateline_segs.append(seg)
    animate_procedural_wave(dateline_segs, start_f=CUES["garis_tanggal"] - 12, stagger_f=2, dur_f=14, drop_z=1.1)

    sign_senin = make_safe_3d_plaque("Senin", "SENIN\n09:00", (-2.6, 8.2, 4.4), "#1D3B63", "#FFE15E", col_hero, max_width_m=2.35, border_hex="#FFE15E")
    sign_selasa = make_safe_3d_plaque("Selasa", "SELASA\n09:00", (4.6, 15.2, 5.8), "#4D1E36", "#42F4FF", col_hero, max_width_m=2.95, border_hex="#42F4FF")
    animate_popup(sign_senin, start_f=CUES["hari_senin"] - 12, dur_f=14, drop_z=1.5)
    animate_popup(sign_selasa, start_f=CUES["hari_selasa"] - 14, dur_f=14, drop_z=1.8)

    # 3) LAYER 2 STORYTELLING PROPS: Stilt Cabins + REAL GLB Crates, Fence, Power Box + Fuel Drums + Pier Lamp!
    cabin_specs = [
        ("Cabin1", (-6.2,  3.2, 2.0), "#B85C4A", "#EDF4FB"),
        ("Cabin2", (-8.8,  0.6, 3.8), "#4A7599", "#E5EEF7"),
        ("Cabin3", (-6.5, -2.8, 2.6), "#C4974C", "#EDF4FB"),
        ("Cabin4", (-10.4, 5.2, 5.2), "#68856A", "#E5EEF7"),
    ]
    for idx, (cname, cloc, wc, rc) in enumerate(cabin_specs):
        f_o, w_o, r_o, fa_o = _build_stilt_cabin(cname, cloc, wc, rc, col_ctx)
        animate_architectural_buildup(f_o, w_o, r_o, fa_o, start_f=168 + idx * 8, total_dur_f=30)

    # REAL GLB Cargo Crates (`box`), Pier Railings (`fence_piece`) & Pier Generator (`power_box`)!
    import_asset("box", loc=(-2.65, 0.85, dock_z), rot_z=math.radians(14), target_height_m=0.74, col=col_ctx, apply_cel_shade=True, ground_obj=dock_deck, embed=0.0, name="PierCrate_Big")
    import_asset("box", loc=(-2.55, 0.88, dock_z + 0.74), rot_z=math.radians(-12), target_height_m=0.50, col=col_ctx, apply_cel_shade=True, name="PierCrate_Top")
    import_asset("box", loc=(-2.48, -0.05, dock_z), rot_z=math.radians(24), target_height_m=0.46, col=col_ctx, apply_cel_shade=True, ground_obj=dock_deck, embed=0.0, name="PierCrate_Sml")
    import_asset("power_box", loc=(-3.15, -1.35, dock_z), rot_z=math.radians(90), target_height_m=1.18, col=col_ctx, apply_cel_shade=True, ground_obj=dock_deck, embed=0.0, name="PierPowerBox")
    for fx in (-2.0, -0.8, 1.8):
        import_asset("fence_piece", loc=(fx, 2.52, dock_z), rot_z=0.0, target_height_m=0.95, col=col_ctx, apply_cel_shade=True, ground_obj=dock_deck, embed=0.0, name=f"PierFence_{fx}")

    create_mesh_cylinder("FuelDrum1", 0.30, 0.88, segments=12, loc=(2.45, 1.15, dock_z), mat=mat_drum_b, col=col_ctx)
    create_mesh_cylinder("FuelDrum2", 0.30, 0.88, segments=12, loc=(2.82, 0.42, dock_z), mat=mat_drum_r, col=col_ctx)
    create_mesh_cylinder("PierLampPost", 0.085, 3.6, segments=10, loc=(3.05, 2.05, dock_z), mat=mat_rock, col=col_ctx)
    mat_lamp = make_toon_material("ArcticLampGlow", "#FFE090", emit_strength=2.8)
    create_mesh_box("PierLampHead", (0.34, 0.34, 0.42), loc=(3.05, 2.05, dock_z + 3.45), mat=mat_lamp, col=col_ctx, bevel=0.05)

    for idx, (sx, sy, rx, ry, rz) in enumerate([(-2.8, 1.8, 0.9, 0.7, 0.24), (-2.9, -1.3, 0.85, 0.9, 0.22), (2.7, -1.6, 0.95, 0.75, 0.20), (2.4, 2.0, 0.75, 0.65, 0.18)]):
        create_mesh_ellipsoid(f"DockSnowdrift_{idx}", (rx, ry, rz), subdiv=2, loc=(sx, sy, dock_z + rz * 0.25), mat=mat_snow, col=col_clut)

    # 4) INSTANCED REAL GLB PEBBLE/ICE CLUTTER + DRIFTING SEA ICE + SOFT SNOWFALL
    floe_rng = random.Random(303)
    for i in range(28):
        fx = floe_rng.uniform(-22.0, 24.0)
        fy = floe_rng.uniform(4.8, 30.0)
        rad = floe_rng.uniform(0.85, 3.0)
        floe = create_mesh_cylinder(
            f"SeaIceFloe_{i:02d}", rad, floe_rng.uniform(0.18, 0.34), segments=7,
            loc=(fx, fy, -0.04), rot=(0, 0, floe_rng.uniform(0, math.tau)),
            mat=mat_ice if i % 3 else mat_snow, col=col_clut, smooth=False,
        )
        for f in (0, 256, 512):
            floe.location.x = fx + (f / 512.0) * floe_rng.uniform(0.6, 1.8)
            floe.location.z = -0.04 + math.sin(f * 0.04 + i) * 0.05
            floe.keyframe_insert("location", frame=f)

    scatter_asset_instances(
        ["pebble_round", "pebble_round_2", "pebble_round_3"], dock_deck,
        cluster_centers=[(-2.5, 1.5), (-2.4, -1.2), (2.3, 1.4), (2.4, -1.4), (-2.9, 2.2), (2.9, 2.2)],
        per_cluster=5, cluster_radius=0.80, scale_range=(0.85, 1.15), target_height_m=0.10,
        col=col_clut, apply_cel_shade=True, tint_hex="#EAF3FC", tint_strength=0.68,
        path_exclusion_fn=lambda x, y: abs(x) < 1.4, seed=11, embed=0.01, name_prefix="DockIceChunk",
    )

    s_rng = random.Random(707)
    for i in range(34):
        sx, sy = s_rng.uniform(-5.5, 5.5), s_rng.uniform(-3.0, 9.0)
        flake = create_mesh_ellipsoid(f"SnowFlake_{i:02d}", (0.028, 0.028, 0.028), subdiv=1, loc=(sx, sy, 4.0), mat=mat_flake, col=col_fx)
        flake.visible_shadow = False
        for f in (0, 170, 340, 512):
            phase = ((f * 0.05 + i * 0.37) % 1.0)
            flake.location = (sx + phase * 2.2, sy - phase * 0.5, 6.8 - phase * 6.2)
            flake.keyframe_insert("location", frame=f)

    # 5) THIN GREASE PENCIL LINE ART
    setup_grease_pencil_line_art(scene, col_hero, col_ctx, hero_thickness=3, ctx_thickness=1)

    # 6) CONTINUOUS 3D CAMERA RIG
    cam_obj, _ = build_animated_camera(scene, CAMERA_KEYFRAMES, START_F, END_F)

    # 7) UNIFORM 2.5D PYTHON CHARACTERS & NPCs
    lipsync = load_vo_lipsync(fps=30)

    def raka_state(f: int):
        t = f / 30.0
        mo = lipsync[f] if f < len(lipsync) else 0.0
        shiver = math.sin(t * 22.0) * 1.2 if f < 155 else 0.0
        if f < 165:
            return {"pos": (-0.55, 0.0, dock_z), "facing_yaw": 8.0, "animation": "free", "torso_lean_deg": 4.5 + shiver, "eyes": "starry", "mouth_open": mo, "right_hand_target": (94, 198, 38), "left_hand_target": (-54, 256, 30)}
        elif f < 475:
            return {"pos": (-0.65, 0.15, dock_z), "facing_yaw": 12.0, "animation": "free", "pelvis_y": math.sin(t * 3.5) * 3.0, "torso_lean_deg": 3.0, "mouth_open": mo, "right_hand_target": (90 + math.sin(t * 4.0) * 8, 204, 36), "left_hand_target": (-52, 266, 26)}
        else:
            u = min(1.0, (f - 475) / 28.0)
            return {"pos": (-0.55, 0.05, dock_z), "facing_yaw": 4.0, "animation": "free", "torso_lean_deg": 4.0, "eyes": "happy", "mouth_open": mo, "right_hand_target": (42, 232 - u * 24, 44), "left_hand_target": (-28, 238, 44)}

    def nuka_state(f: int):
        t = f / 30.0
        vis = f >= 165
        if f < 310:
            return {"pos": (0.85, 0.45, dock_z), "facing_yaw": -18.0, "visible": vis, "animation": "free", "pelvis_y": math.sin(t * 2.6) * 2.5, "right_hand_target": (32, 168, 44), "left_hand_target": (-28, 172, 44), "eyes": "focused"}
        elif f < 435:
            return {"pos": (0.85, 0.45, dock_z), "facing_yaw": -14.0, "visible": vis, "animation": "free", "pelvis_y": math.sin(t * 3.2) * 3.0, "right_hand_target": (88 + math.sin(t * 9.5) * 14, 166, 32), "left_hand_target": (-48, 282, 24), "eyes": "happy"}
        else:
            return {"pos": (0.55, 0.30, dock_z), "facing_yaw": -22.0, "visible": vis, "animation": "free", "pelvis_y": math.sin(t * 2.8) * 2.5, "left_hand_target": (-82, 224 + math.sin(t * 10.0) * 6, 36), "right_hand_target": (54, 282, 24), "eyes": "happy"}

    def npc1_state(f: int):
        u = f / 512.0
        return {"pos": (2.25, -1.25 + math.sin(u * math.tau) * 0.45, dock_z), "facing_yaw": -25.0, "visible": f >= 165, "animation": "idle", "eyes": "happy"}

    def npc2_state(f: int):
        u = f / 512.0
        return {"pos": (-4.55, 2.35 + u * 0.85, 2.40), "facing_yaw": 20.0, "visible": f >= 195, "animation": "walk", "eyes": "honey_oval"}

    frames = list(frames_for_sprites) if frames_for_sprites is not None else list(range(START_F, END_F + 1))
    char_map = {}
    for cid, ccls, sfn, hm in [
        ("raka", RakaCharacter, raka_state, 1.74),
        ("nuka", NukaCharacter, nuka_state, 1.78),
        ("npc_d1", NPC_Diomede_1, npc1_state, 1.66),
        ("npc_d2", NPC_Diomede_2, npc2_state, 1.72),
    ]:
        sdir = render_character_frames_for_scene(SCENE_NAME, cid, ccls, frames, CAMERA_KEYFRAMES, sfn)
        obj, tex = create_character_billboard_in_blender(cid, sdir, START_F, END_F, cam_obj, sfn, height_m=hm, tint_hex="#DCEEFF", tint_strength=0.08, col=col_chars, single_frame_override=single_frame_override)
        char_map[cid] = (obj, tex, sdir)

    return scene, char_map
