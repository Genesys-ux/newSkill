"""
scene_01_diomede.py (v2) — Location 1: Little & Big Diomede, Bering Strait, Alaska
Frames 0..512 (0.00s .. 17.07s @ 30fps)
Revisions Applied:
  - Vivid Painterly Arctic Dusk Sky (deep blue -> pale peach-gold horizon) + 3D clouds + Mist Pass (ZERO black sky, ZERO cone god-rays!)
  - Clean 0:00-0:02 Hook: Raka's face 100% visible from Frame 0 (spinning glowing compass halo BEHIND Raka, snappy whip-zoom!)
  - Two clearly distinct snowy cliff islands (Little Diomede left + Big Diomede right) split by glowing neon Date Line + BOTH 9:16 Safe-Area plaques ("SENIN 09:00" & "SELASA 09:00")!
  - Rich 10-30-60 Pier Set Dressing: curved wooden Inuit boat moored at pier, supply crates, coiled ropes on bollards, stilt village cabins on rocky cliff, uneven snowdrifts, 3 parka-clad Inupiat NPCs!
  - ZERO white flash at 00:16 -> snappy speed-ramped downward whip transition!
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
    make_safe_3d_plaque, scatter_micro_clutter,
    animate_popup, animate_procedural_wave, animate_architectural_buildup,
    build_animated_camera,
)
from asset_library import (
    build_stylized_npc, build_sculpted_mountain_range, build_stylized_boat,
)
from char_bridge import (
    load_vo_lipsync, render_character_frames_for_scene, create_character_billboard_in_blender,
)
from raka_character import RakaCharacter
from nuka_character import NukaCharacter


SCENE_NAME = "scene_01_diomede"
START_F = SCENES[SCENE_NAME]["start"]   # 0
END_F = SCENES[SCENE_NAME]["end"]       # 512

# Continuous Dynamic 3D Camera (0:00-0:02 fast whip-zoom directly onto Raka's clear face -> wide 2-island reveal -> Date Line & SENIN/SELASA -> snappy whip-down transition, ZERO white flash!)
CAMERA_KEYFRAMES = [
    # 0..38: Energetic whip-zoom from wide snowy Arctic pier straight onto Raka (face visible from frame 0!)
    (0,   (-2.4, -7.8, 2.55),  (-0.55, 0.0, 1.85), 24.0, "snap"),
    (42,  (-0.85, -3.5, 2.10), (-0.55, 0.0, 1.92), 30.0, "overshoot"),
    # 42..155: Speed-ramped push-in to Raka's sparkling eyes ("hari esok!")
    (150, (-0.65, -2.65, 2.12), (-0.55, 0.0, 1.98), 34.0, "expo"),
    # 150..248: Sweeping crane-up revealing BOTH Little Diomede (left) & Big Diomede (right) across icy sea!
    (248, (1.8,  -10.2, 5.2),  (0.5,  11.0, 2.6),  23.0, "expo"),
    # 248..360: Lateral parallax glide past pier showing Raka & Nuka + village stilt houses + moored skiff!
    (360, (-3.6,  -7.6, 3.15), (0.8,  10.5, 2.2),  23.0, "expo"),
    # 360..465: Elevated heroic framing clearly displaying BOTH "SENIN 09:00" & "SELASA 09:00" + glowing Date Line!
    (462, (0.6,   -9.4, 4.65), (0.6,  11.5, 2.8),  22.0, "overshoot"),
    # 462..512: Fast energetic whip-zoom down into steaming thermos (NO white screen flash -> clean whip into Coober Pedy!)
    (496, (-0.75, -3.4, 2.25), (-0.55, 0.0, 1.75), 28.0, "expo"),
    (512, (-0.55, -2.0, 1.05), (-0.55, 0.4, 0.35), 22.0, "snap"),
]


def _build_stilt_cabin(name, loc, wall_hex, roof_hex, col):
    """Authentic Little Diomede wooden Inupiat stilt house perched on steep rocky slope."""
    mat_stilt = make_toon_material("DiomedeStiltWood", "#4E3C31", tex_type="wood", tex_scale=2.2)
    mat_wall = make_toon_material(f"DiomedeWall_{wall_hex}", wall_hex, tex_type="wood", tex_scale=2.4)
    mat_roof = make_toon_material(f"DiomedeRoof_{roof_hex}", roof_hex, tex_type="snow", tex_scale=2.6)
    mat_win = make_toon_material("DiomedeWarmWin", "#FFD476", emit_strength=1.8)
    mat_trim = make_toon_material("DiomedeTrim", "#E5ECF4", tex_type="painted")

    px, py, pz = loc
    fnd, walls, roof, fac = [], [], [], []
    for sx in (-1.1, 1.1):
        for sy in (-0.85, 0.85):
            fnd.append(create_mesh_cylinder(f"{name}_st_{sx}_{sy}", 0.11, 2.4, segments=8, loc=(px + sx, py + sy, pz - 1.9), mat=mat_stilt, col=col))
    fnd.append(create_mesh_box(f"{name}_deck", (2.8, 2.3, 0.22), loc=(px, py, pz + 0.4), mat=mat_stilt, col=col, bevel=0.03))
    walls.append(create_mesh_box(f"{name}_body", (2.5, 2.0, 1.85), loc=(px, py, pz + 0.62), mat=mat_wall, col=col, bevel=0.05))

    bm = bmesh.new()
    v0 = bm.verts.new((-1.48, -1.20, 0.0)); v1 = bm.verts.new((1.48, -1.20, 0.0))
    v2 = bm.verts.new((1.48, 1.20, 0.0));   v3 = bm.verts.new((-1.48, 1.20, 0.0))
    v4 = bm.verts.new((-1.48, 0.0, 0.95));  v5 = bm.verts.new((1.48, 0.0, 0.95))
    for face in [(0, 1, 5, 4), (2, 3, 4, 5), (0, 4, 3), (1, 2, 5), (0, 3, 2, 1)]:
        bm.faces.new([ [v0, v1, v2, v3, v4, v5][k] for k in face ])
    rm = bpy.data.meshes.new(f"{name}_roof_m")
    bm.to_mesh(rm); bm.free()
    ro = bpy.data.objects.new(f"{name}_roof", rm)
    ro.location = (px, py, pz + 2.44)
    ro.data.materials.append(mat_roof)
    col.objects.link(ro)
    roof.append(ro)
    roof.append(create_mesh_cylinder(f"{name}_chim", 0.12, 0.9, segments=8, loc=(px + 0.72, py + 0.25, pz + 2.85), mat=mat_stilt, col=col))

    for wx in (-0.62, 0.62):
        fac.append(create_mesh_box(f"{name}_w_{wx}", (0.58, 0.10, 0.56), loc=(px + wx, py - 1.02, pz + 1.38), mat=mat_win, col=col, bevel=0.01))
        fac.append(create_mesh_box(f"{name}_wt_{wx}", (0.68, 0.06, 0.66), loc=(px + wx, py - 0.99, pz + 1.33), mat=mat_trim, col=col, bevel=0.01))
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

    # Vivid Arctic Dusk Painterly Sky (deep twilight blue -> soft peach-amber horizon) + Mist Pass (ZERO black sky, ZERO cone god-rays!)
    setup_painterly_world(
        scene,
        zenith_hex="#1B3C6E",
        mid_hex="#4D7EB0",
        horizon_hex="#F4C59B",
        cloud_hex="#F7E5D4",
        sun_hex="#FFD294",
        sun_energy=4.6,
        sun_rot_deg=(72, 10, -44),
        fill_hex="#689AD8",
        fill_energy=1.35,
        mist_start=20.0,
        mist_depth=75.0,
        mist_strength=0.28,
        mist_hex="#C8D8EC",
        add_3d_clouds=True,
        cloud_col=col_env,
    )

    mat_sea = make_toon_material("ArcticSea", "#194366", tex_type="water", tex_scale=4.0, tex_contrast=0.22, shadow_factor=0.40)
    mat_snow = make_toon_material("ArcticSnow", "#EEF5FC", tex_type="snow", tex_scale=3.0, tex_contrast=0.14, shadow_factor=0.58, shadow_blue=0.50)
    mat_ice = make_toon_material("SeaIceFloe", "#CAE2F5", tex_type="stone", tex_scale=2.8, tex_contrast=0.18, shadow_factor=0.52, shadow_blue=0.48)
    mat_rock = make_toon_material("DiomedeGranite", "#485464", tex_type="stone", tex_scale=2.4, tex_contrast=0.24, shadow_factor=0.38, shadow_blue=0.45)
    mat_dock = make_toon_material("DockPlanks", "#745740", tex_type="wood", tex_scale=2.2, tex_contrast=0.18, shadow_factor=0.42)
    mat_crate = make_toon_material("SupplyCrateWood", "#9B7448", tex_type="wood", tex_scale=2.0)
    mat_rope = make_toon_material("MooringRope", "#C8A978", tex_type="reed", tex_scale=3.0)
    mat_drum_b = make_toon_material("FuelDrumBlue", "#2C6394", tex_type="metal", tex_scale=2.5)
    mat_drum_r = make_toon_material("FuelDrumRed", "#C24234", tex_type="metal", tex_scale=2.5)
    mat_neon = make_toon_material("DateLineNeon", "#22F2FF", emit_strength=3.4)
    mat_halo = make_toon_material("CompassHaloGold", "#44E8FF", emit_strength=2.2, alpha=0.80)

    # 1) BERING STRAIT SEA + TWO CLEARLY SEPARATED SNOWY CLIFF ISLANDS!
    sea = create_displaced_terrain(
        "BeringStraitSea", 160.0, 180.0, subdiv=40,
        height_fn=lambda x, y: math.sin(x * 0.42) * 0.08 + math.cos(y * 0.32) * 0.08,
        mat=mat_sea, col=col_env,
    )
    sea.location = (0, 35, 0)

    # ISLAND 1 (LEFT / FOREGROUND): Sculpted steep snowy granite cliff of Little Diomede (USA)!
    build_sculpted_mountain_range("LittleDiomedeCliff", (-11.5, 4.5, 0.0), 22.0, 22.0, 13.5, "#465262", "#EEF5FC", seed=17, col=col_env, cap_ratio=0.42)
    # ISLAND 2 (RIGHT / ACROSS STRAIT): Towering separated Big Diomede Island (Russia)!
    build_sculpted_mountain_range("BigDiomedeIsland", (10.5, 34.0, 0.0), 30.0, 24.0, 15.5, "#3E4D63", "#E9F2FA", seed=29, col=col_env, cap_ratio=0.38)

    # 2) LAYER 1 HERO PROPS (10%): Snowy Plank Pier + Moored Curved Wooden Boat + Neon Date Line + BOTH Safe-Area Time Signs!
    dock_z = 0.68
    dock_deck = create_mesh_box("SnowyDockDeck", (7.4, 5.4, 0.28), loc=(0.0, 0.0, dock_z - 0.28), mat=mat_dock, col=col_hero, bevel=0.04, outline_tier="hero_bold")
    # Heavy vertical timber pilings + beveled mooring bollards with coiled hemp rope!
    for px in (-3.2, -1.6, 0.0, 1.6, 3.2):
        for py in (-2.4, 2.4):
            create_mesh_cylinder(f"DockPile_{px}_{py}", 0.16, 2.2, segments=10, loc=(px, py, -0.95), mat=mat_dock, col=col_hero)
    for bx, by in [(-2.9, 2.2), (2.9, 2.2), (-2.9, -2.2)]:
        create_mesh_cylinder(f"Bollard_{bx}_{by}", 0.15, 0.58, segments=10, loc=(bx, by, dock_z), mat=mat_dock, col=col_hero)
        # Coiled mooring rope around bollard!
        for r_i in range(3):
            bpy.ops.mesh.primitive_torus_add(major_radius=0.19, minor_radius=0.04, location=(bx, by, dock_z + 0.12 + r_i * 0.08))
            rp = bpy.context.active_object; rp.name = f"Rope_{bx}_{by}_{r_i}"; rp.data.materials.append(mat_rope)
            bpy.context.scene.collection.objects.unlink(rp); col_hero.objects.link(rp)

    # Sculpted curved wooden Inuit skiff moored beside right dock edge (NOT a box!)
    skiff = build_stylized_boat("MooredInuitSkiff", (4.55, 1.2, 0.08), math.radians(-18), "#B84432", "#E8DFCE", kind="skiff", col=col_hero)
    for f in (0, 256, 512):
        skiff.location.z = 0.08 + math.sin(f * 0.08) * 0.06
        skiff.rotation_euler = (math.sin(f * 0.07) * 0.04, math.cos(f * 0.06) * 0.04, math.radians(-18))
        skiff.keyframe_insert("location", frame=f); skiff.keyframe_insert("rotation_euler", frame=f)

    # Clean Opening Hook Prop: Glowing Holographic Compass Halo spinning BEHIND Raka (ZERO face blocking!)
    halo_grp = bpy.data.objects.new("HookCompassHalo", None)
    halo_grp.location = (-0.55, 1.55, 2.15)
    col_fx.objects.link(halo_grp)
    bpy.ops.mesh.primitive_torus_add(major_radius=1.15, minor_radius=0.04, location=(0, 0, 0), rotation=(math.radians(90), 0, 0))
    hr = bpy.context.active_object; hr.name = "HookRingOuter"; hr.data.materials.append(mat_halo); hr.visible_shadow = False
    bpy.context.scene.collection.objects.unlink(hr); col_fx.objects.link(hr); hr.parent = halo_grp
    bpy.ops.mesh.primitive_torus_add(major_radius=0.82, minor_radius=0.025, location=(0, 0, 0), rotation=(math.radians(90), 0, 0))
    hr2 = bpy.context.active_object; hr2.name = "HookRingInner"; hr2.data.materials.append(mat_neon); hr2.visible_shadow = False
    bpy.context.scene.collection.objects.unlink(hr2); col_fx.objects.link(hr2); hr2.parent = halo_grp
    for f, rz, sc in [(0, 0.0, 1.05), (58, 3.8, 1.0), (88, 6.2, 0.001)]:
        halo_grp.rotation_euler = (0, rz, 0); halo_grp.scale = (sc, sc, sc)
        halo_grp.keyframe_insert("rotation_euler", frame=f); halo_grp.keyframe_insert("scale", frame=f)

    # Hero Neon Dashed 3D International Date Line slicing clearly between Little & Big Diomede!
    dateline_segs = []
    for i in range(14):
        seg = create_mesh_box(
            f"DateLineSeg_{i:02d}", (0.34, 2.6, 0.42),
            loc=(1.6, 4.5 + i * 3.1, 0.25), mat=mat_neon, col=col_hero, bevel=0.05,
        )
        dateline_segs.append(seg)
    animate_procedural_wave(dateline_segs, start_f=CUES["garis_tanggal"] - 12, stagger_f=2, dur_f=14, drop_z=1.1)

    # BOTH 9:16 Safe-Area Floating Time Signs clearly contrasting "SENIN 09:00" (left) & "SELASA 09:00" (right)!
    sign_senin = make_safe_3d_plaque("Senin", "SENIN\n09:00", (-2.6, 8.2, 4.4), "#1D3B63", "#FFE15E", col_hero, max_width_m=2.35, border_hex="#FFE15E")
    sign_selasa = make_safe_3d_plaque("Selasa", "SELASA\n09:00", (4.6, 15.2, 5.8), "#4D1E36", "#42F4FF", col_hero, max_width_m=2.95, border_hex="#42F4FF")
    animate_popup(sign_senin, start_f=CUES["hari_senin"] - 12, dur_f=14, drop_z=1.5)
    animate_popup(sign_selasa, start_f=CUES["hari_selasa"] - 14, dur_f=14, drop_z=1.8)

    # 3) LAYER 2 STORYTELLING PROPS (30%) — 3+ Clusters (Big-Medium-Small) + Stilt Village!
    cabin_specs = [
        ("Cabin1", (-6.2,  3.2, 2.0), "#B85C4A", "#EDF4FB"),
        ("Cabin2", (-8.8,  0.6, 3.8), "#4A7599", "#E5EEF7"),
        ("Cabin3", (-6.5, -2.8, 2.6), "#C4974C", "#EDF4FB"),
        ("Cabin4", (-10.4, 5.2, 5.2), "#68856A", "#E5EEF7"),
    ]
    for idx, (cname, cloc, wc, rc) in enumerate(cabin_specs):
        f_o, w_o, r_o, fa_o = _build_stilt_cabin(cname, cloc, wc, rc, col_ctx)
        animate_architectural_buildup(f_o, w_o, r_o, fa_o, start_f=168 + idx * 8, total_dur_f=30)

    # Cluster 1 (Dock Left): Stacked Logistics Crates (Big-Medium-Small) + Orange Buoy
    create_mesh_box("CrateBig", (0.95, 0.78, 0.72), loc=(-2.65, 0.85, dock_z), rot=(0, 0, math.radians(14)), mat=mat_crate, col=col_ctx, bevel=0.04)
    create_mesh_box("CrateMed", (0.64, 0.56, 0.50), loc=(-2.55, 0.88, dock_z + 0.72), rot=(0, 0, math.radians(-10)), mat=mat_dock, col=col_ctx, bevel=0.03)
    create_mesh_box("CrateSml", (0.48, 0.42, 0.36), loc=(-2.50, -0.05, dock_z), rot=(0, 0, math.radians(22)), mat=mat_crate, col=col_ctx, bevel=0.03)
    create_mesh_ellipsoid("MarineBuoy", (0.22, 0.22, 0.24), subdiv=2, loc=(-2.05, 0.45, dock_z + 0.22), mat=mat_drum_r, col=col_ctx)

    # Cluster 2 (Dock Right): Arctic Fuel Drums + Pier Lantern Post (Vertical Breaker!)
    create_mesh_cylinder("FuelDrum1", 0.30, 0.88, segments=12, loc=(2.45, 1.15, dock_z), mat=mat_drum_b, col=col_ctx)
    create_mesh_cylinder("FuelDrum2", 0.30, 0.88, segments=12, loc=(2.82, 0.42, dock_z), mat=mat_drum_r, col=col_ctx)
    create_mesh_cylinder("PierLampPost", 0.085, 3.6, segments=10, loc=(3.05, 2.05, dock_z), mat=mat_rock, col=col_ctx)
    mat_lamp = make_toon_material("ArcticLampGlow", "#FFE090", emit_strength=3.0)
    create_mesh_box("PierLampHead", (0.34, 0.34, 0.42), loc=(3.05, 2.05, dock_z + 3.45), mat=mat_lamp, col=col_ctx, bevel=0.05)

    # Cluster 3 (Uneven Sculpted Snowdrifts piled along dock edges!)
    for idx, (sx, sy, rx, ry, rz) in enumerate([(-2.8, 1.8, 0.9, 0.7, 0.26), (-2.9, -1.3, 0.85, 0.9, 0.24), (2.7, -1.6, 0.95, 0.75, 0.22), (2.4, 2.0, 0.75, 0.65, 0.20)]):
        create_mesh_ellipsoid(f"DockSnowdrift_{idx}", (rx, ry, rz), subdiv=2, loc=(sx, sy, dock_z + rz * 0.3), mat=mat_snow, col=col_clut)

    # 4) LAYER 3 MICRO CLUTTER & LIVING BUSY ENVIRONMENT: 3 Parka-Clad Inupiat NPCs + Drifting Sea Ice + Gentle Snow!
    npc_specs = [
        ("InupiatNPC_1", (-4.8, 2.8, 1.75), math.radians(-20), "#2A4E78", "#352822", "#EADBC2"),
        ("InupiatNPC_2", (-5.4, 0.2, 2.15), math.radians(15),  "#8C3A32", "#282C36", "#F0E4CE"),
        ("InupiatNPC_3", ( 2.2, -1.1, dock_z), math.radians(-140), "#3B6B5C", "#2A2422", "#E8D8BC"),
    ]
    for idx, (nname, nloc, nrot, c1, c2, c3) in enumerate(npc_specs):
        npc = build_stylized_npc(nname, nloc, nrot, c1, c2, c3, skin_hex="#E8BA94", style="parka", col=col_fx)
        for f in (0, 256, 512):
            npc.location.y = nloc[1] + math.sin(f * 0.025 + idx) * (0.45 if idx == 2 else 1.2)
            npc.keyframe_insert("location", frame=f)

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

    # Clustered snow chunks & pebbles along dock edges
    tmpl_ice = create_mesh_ellipsoid("TmplSnowClump", (0.18, 0.15, 0.10), subdiv=1, loc=(0, 0, -50), mat=mat_snow, col=col_clut)
    tmpl_wood = create_mesh_box("TmplWoodSplint", (0.28, 0.09, 0.05), loc=(0, 0, -50), mat=mat_dock, col=col_clut, bevel=0.01)
    scatter_micro_clutter(
        "DockMicroClutter", [tmpl_ice, tmpl_wood], dock_deck,
        cluster_centers=[(-2.5, 1.5), (-2.4, -1.2), (2.3, 1.4), (2.4, -1.4)],
        per_cluster=8, cluster_radius=0.85,
        path_exclusion_fn=lambda x, y: abs(x) < 1.35,
        col=col_clut, seed=11, embed=0.01,
    )

    # Gentle Arctic snowfall particles
    s_rng = random.Random(707)
    for i in range(38):
        sx, sy = s_rng.uniform(-5.5, 5.5), s_rng.uniform(-4.0, 9.0)
        flake = create_mesh_ellipsoid(f"SnowFlake_{i:02d}", (0.032, 0.032, 0.032), subdiv=1, loc=(sx, sy, 4.0), mat=mat_snow, col=col_fx)
        flake.visible_shadow = False
        for f in (0, 170, 340, 512):
            phase = ((f * 0.05 + i * 0.37) % 1.0)
            flake.location = (sx + phase * 2.2, sy - phase * 0.5, 6.8 - phase * 6.2)
            flake.keyframe_insert("location", frame=f)

    # 5) GREASE PENCIL LINE ART MODIFIER (Hero bold > Context thin > Clutter/BG none!)
    setup_grease_pencil_line_art(scene, col_hero, col_ctx, hero_thickness=12, ctx_thickness=6)

    # 6) CONTINUOUS 3D CAMERA RIG
    cam_obj, _ = build_animated_camera(scene, CAMERA_KEYFRAMES, START_F, END_F)

    # 7) 2.5D HYBRID PYTHON CHARACTERS (Raka & Nuka cleanly grounded at dock_z=0.68m!)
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

    frames = list(frames_for_sprites) if frames_for_sprites is not None else list(range(START_F, END_F + 1))
    raka_dir = render_character_frames_for_scene(SCENE_NAME, "raka", RakaCharacter, frames, CAMERA_KEYFRAMES, raka_state)
    nuka_dir = render_character_frames_for_scene(SCENE_NAME, "nuka", NukaCharacter, frames, CAMERA_KEYFRAMES, nuka_state)

    raka_obj, raka_tex = create_character_billboard_in_blender("Raka", raka_dir, START_F, END_F, cam_obj, raka_state, height_m=1.74, tint_hex="#DCEEFF", tint_strength=0.08, col=col_chars, single_frame_override=single_frame_override)
    nuka_obj, nuka_tex = create_character_billboard_in_blender("Nuka", nuka_dir, START_F, END_F, cam_obj, nuka_state, height_m=1.78, tint_hex="#DCEEFF", tint_strength=0.08, col=col_chars, single_frame_override=single_frame_override)

    return scene, {"raka": (raka_obj, raka_tex, raka_dir), "nuka": (nuka_obj, nuka_tex, nuka_dir)}
