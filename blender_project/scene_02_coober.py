"""
scene_02_coober.py (v3 Studio Overhaul) — Location 2: Coober Pedy, Australia Selatan
Frames 512..862 (17.07s .. 28.73s @ 30fps)
Revisions Applied:
  - Smooth painterly terracotta sandstone cave & earth crust (ZERO WaveTexture zebra stripes!)
  - CLOSED cutaway bottom with deep solid subterranean bedrock earth skirt (ZERO blank orange void at 00:24!)
  - Light-Path Desert Noon Sky + Low 22° Sun + Deep Cel Shadows + Warm Tungsten Interior + AO Contact Shadows!
  - Thin GP Line Art (`hero=3`, `ctx=1`) + text excluded from Line Art (crisp readable "COOBER PEDY / DANGER: OPEN SHAFTS" & "OPAL CAFE" menu!)
  - INTERACTION #1 VERIFIED (00:24-00:26): Raka stands facing the bar counter right across from Jack; Frosty Iced Coffee Glass uses real
    Blender `CHILD_OF` constraints (JackPushHand_Ref -> release at f=774 -> smooth Ease-Out slide across counter -> RakaCatchHand_Ref catches & lifts at f=803)!
  - Uniform 2.5D Python Cafe Patron NPCs (`NPC_Coober_1`, `NPC_Coober_2`) relaxing on vintage lounge sofa!
  - Strictly hidden pre-popup opals (ZERO floating black dots under cave ceiling!)
"""

import math
import random
import bpy
import bmesh
from mathutils import Matrix

from timeline import SCENES, CUES, ease_out_expo
from style_engine import (
    reset_scene, configure_render, ensure_collection, make_toon_material,
    setup_painterly_world, setup_grease_pencil_line_art,
    create_mesh_box, create_mesh_cylinder, create_mesh_ellipsoid, create_displaced_terrain,
    make_safe_3d_plaque, scatter_micro_clutter, set_visibility_window,
    animate_popup, animate_assembly, animate_procedural_wave,
    build_animated_camera,
)
from char_bridge import (
    load_vo_lipsync, render_character_frames_for_scene, create_character_billboard_in_blender,
)
from raka_character import RakaCharacter
from jack_character import JackCharacter
from npc_25d_factory import NPC_Coober_1, NPC_Coober_2


SCENE_NAME = "scene_02_coober"
START_F = SCENES[SCENE_NAME]["start"]   # 512
END_F = SCENES[SCENE_NAME]["end"]       # 862

CAMERA_KEYFRAMES = [
    (512, (0.2,  -5.4,  2.35), (0.0,  0.5, 1.85), 26.0, "snap"),
    (590, (-0.7, -5.0,  2.42), (-0.8, 0.3, 1.95), 29.0, "overshoot"),
    (676, (2.6, -10.4,  3.65), (0.3,  1.4, 1.35), 23.0, "expo"),
    # Dramatic cutaway dive cleanly framed onto bar counter + vaulted cave (ZERO empty orange bottom!)
    (742, (-0.1, -6.2, -3.45), (0.0,  0.85, -3.72), 26.0, "expo"),
    # Intimate warm bar-interaction two-shot: Raka (left facing counter) + sliding glass + Jack (right behind bar)!
    (792, (-0.35, -3.95, -3.55), (0.05, 1.05, -3.92), 29.0, "expo"),
    (826, (-0.55, -3.65, -3.52), (-0.05, 1.05, -3.88), 30.0, "overshoot"),
    # Snappy upward whip following Jack's glowing rainbow opal into Thimphu!
    (862, (0.45, -2.5, -2.55), (0.65, 0.3, -2.4), 32.0, "snap"),
]


def _build_vaulted_cave_shell(name, floor_z, mat_wall, col):
    """Smooth organic arched sandstone dugout cave shell (NO flat cube, NO zebra stripes!)."""
    bm = bmesh.new()
    segs_arc = 16
    segs_y = 10
    radius_x = 5.4
    height_z = 4.15
    y_start, y_end = -1.2, 6.4
    rings = []
    for iy in range(segs_y + 1):
        uy = iy / float(segs_y)
        y = y_start + uy * (y_end - y_start)
        row = []
        for ia in range(segs_arc + 1):
            ang = math.pi * (ia / float(segs_arc))
            wob = 1.0 + 0.038 * math.sin(y * 1.2 + ia * 0.85)
            x = math.cos(ang) * radius_x * wob
            z = floor_z + math.sin(ang) * height_z * wob
            row.append(bm.verts.new((x, y, z)))
        rings.append(row)
    for iy in range(segs_y):
        for ia in range(segs_arc):
            bm.faces.new((rings[iy][ia], rings[iy + 1][ia], rings[iy + 1][ia + 1], rings[iy][ia + 1]))
    center_back = bm.verts.new((0.0, y_end + 0.15, floor_z + 1.6))
    for ia in range(segs_arc):
        bm.faces.new((rings[-1][ia], center_back, rings[-1][ia + 1]))
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh); bm.free()
    for p in mesh.polygons:
        p.use_smooth = True
    obj = bpy.data.objects.new(name, mesh)
    obj.data.materials.append(mat_wall)
    col.objects.link(obj)
    mod_sol = obj.modifiers.new("CaveThickness", "SOLIDIFY")
    mod_sol.thickness = 0.55
    return obj


def _set_constant_fcurves(obj, data_path_substr):
    if obj.animation_data and obj.animation_data.action:
        for fc in obj.animation_data.action.fcurves:
            if data_path_substr in fc.data_path:
                for kp in fc.keyframe_points:
                    kp.interpolation = "CONSTANT"


def build_scene(width=720, height=1280, samples=10, frames_for_sprites=None, single_frame_override=None):
    scene = reset_scene()
    configure_render(scene, width=width, height=height, fps=30, samples=samples, start_frame=START_F, end_frame=END_F)

    col_env = ensure_collection("01_Environment")
    col_hero = ensure_collection("02_HeroProps")
    col_ctx = ensure_collection("03_ContextProps")
    col_clut = ensure_collection("04_MicroClutter")
    col_fx = ensure_collection("05_FX_Living")
    col_chars = ensure_collection("06_Characters")

    # Light-Path Scorching Desert Noon Sky + Low 22° Sun for crisp surface shadows!
    setup_painterly_world(
        scene,
        zenith_hex="#4C8EC9",
        mid_hex="#DFAD7D",
        horizon_hex="#F29150",
        cloud_hex="#FFF1D6",
        sun_hex="#FFEDB2",
        sun_energy=4.8,
        sun_rot_deg=(67, -14, 30),   # 23° low dramatic sun angle!
        fill_hex="#C68964",
        fill_energy=0.32,
        ambient_hex="#8E6856",
        ambient_strength=0.18,
        mist_start=20.0,
        mist_depth=75.0,
        mist_strength=0.22,
        mist_hex="#EBB080",
        add_3d_clouds=True,
        cloud_col=col_env,
    )

    mat_red_earth = make_toon_material("RedOutbackEarth", "#C6522C", tex_type="stone", tex_scale=2.6, tex_contrast=0.18, shadow_factor=0.30, shadow_blue=0.38, ao_strength=0.36)
    mat_spoil = make_toon_material("MullockHeapPale", "#E6D0B4", tex_type="sandstone", tex_scale=2.2, tex_contrast=0.14, shadow_factor=0.36)
    # Smooth warm painterly terracotta dugout sandstone (ZERO zebra WaveTexture!)
    mat_sandstone = make_toon_material("DugoutSandstone", "#C98052", tex_type="sandstone", tex_scale=2.2, tex_contrast=0.14, shadow_factor=0.32, shadow_blue=0.36, ao_strength=0.38)
    mat_slab_cut = make_toon_material("CutawayStrata", "#8F3D22", tex_type="sandstone", tex_scale=2.0, tex_contrast=0.14, shadow_factor=0.28, shadow_blue=0.36)
    mat_bedrock = make_toon_material("SubterraneanBedrock", "#5C2A1A", tex_type="stone", tex_scale=2.2, tex_contrast=0.15, shadow_factor=0.25, shadow_blue=0.45)
    mat_wood_bar = make_toon_material("CafeTimberBar", "#784C2F", tex_type="wood", tex_scale=2.0, shadow_factor=0.28, ao_strength=0.38)
    mat_bar_top = make_toon_material("CafeBarTop", "#D9A472", tex_type="wood", tex_scale=1.8, shadow_factor=0.36, highlight_boost=0.24)
    mat_floor_wood = make_toon_material("CafeTimberFloor", "#66432C", tex_type="wood", tex_scale=2.4, shadow_factor=0.30, ao_strength=0.42)
    mat_pvc = make_toon_material("WhiteVentPVC", "#F0F3F6", tex_type="painted", tex_contrast=0.06, shadow_factor=0.40)
    mat_metal_cap = make_toon_material("VentMetalCowl", "#687280", tex_type="metal", highlight_boost=0.30)
    mat_rust = make_toon_material("RustyMinerMetal", "#854228", tex_type="metal", tex_contrast=0.20)
    mat_thermo_r = make_toon_material("ThermoRedGlow", "#FF3024", emit_strength=2.4)
    mat_thermo_w = make_toon_material("ThermoGlossWhite", "#F8FAFC", tex_type="painted", tex_contrast=0.04, highlight_boost=0.32)
    mat_chrome = make_toon_material("EspressoChrome", "#D6E0EC", tex_type="metal", highlight_boost=0.38)
    mat_leather = make_toon_material("VintageLeather", "#733622", tex_type="painted", tex_scale=2.4, shadow_factor=0.28)
    mat_tungsten = make_toon_material("WarmTungstenBulb", "#FFC564", emit_strength=4.2)
    mat_opal_c = make_toon_material("NeonOpalCyan", "#28F5D4", emit_strength=3.4)
    mat_opal_m = make_toon_material("NeonOpalViolet", "#A855F7", emit_strength=3.2)
    mat_shrub = make_toon_material("DrySpinifex", "#9A8446", tex_type="foliage", tex_scale=3.0)
    mat_glass = make_toon_material("IcedCoffeeGlass", "#D2F4FF", emit_strength=0.55, alpha=0.52)
    mat_coffee = make_toon_material("IcedCoffeeLiquid", "#4A2614", tex_type="painted", highlight_boost=0.28)
    mat_straw = make_toon_material("CoffeeStraw", "#FF5A36", tex_type="painted")
    mat_dark = make_toon_material("DarkIronInk", "#221D26", tex_type="metal")

    # 1) UNDULATING RED DESERT + VAULTED DUGOUT + SOLID BEDROCK CLOSURE (ZERO BLANK ORANGE BOTTOM!)
    cafe_floor_z = -5.4

    def _desert_h(x, y):
        return 0.40 * math.sin(x * 0.18 + 0.5) * math.cos(y * 0.15) + 0.16 * math.sin(x * 0.45 - y * 0.35) + (1.6 if y > 22 else 0.0)

    surf = create_displaced_terrain("OutbackSurface", 90.0, 56.0, subdiv=40, height_fn=_desert_h, mat=mat_red_earth, col=col_env)
    surf.location = (0.0, 27.0, 0.0)

    # Top cutaway strata slab + side earth walls + DEEP SOLID BEDROCK SKIRT sealing 100% of frame below cafe floor!
    create_mesh_box("CutawayTopSlab", (22.0, 8.2, 1.38), loc=(0.0, 2.7, -1.38), mat=mat_slab_cut, col=col_env, bevel=0.06)
    create_mesh_box("CutawaySideEarthL", (7.0, 9.0, 7.0), loc=(-8.4, 2.5, cafe_floor_z - 0.5), mat=mat_slab_cut, col=col_env, bevel=0.06)
    create_mesh_box("CutawaySideEarthR", (7.0, 9.0, 7.0), loc=( 8.4, 2.5, cafe_floor_z - 0.5), mat=mat_slab_cut, col=col_env, bevel=0.06)
    create_mesh_box("CutawayBedrockSkirt", (26.0, 18.0, 12.0), loc=(0.0, 1.0, cafe_floor_z - 12.34), mat=mat_bedrock, col=col_env, bevel=0.08)

    _build_vaulted_cave_shell("VaultedDugoutCave", cafe_floor_z, mat_sandstone, col_env)
    cafe_floor = create_mesh_box("CafeFloor", (12.4, 13.0, 0.35), loc=(0.0, 0.8, cafe_floor_z - 0.35), mat=mat_floor_wood, col=col_env, bevel=0.04)

    # Warm Tungsten Industrial Cage Pendant Lights casting rich warm highlights & shadows inside dugout!
    for idx, lx in enumerate((-2.3, 0.1, 2.5)):
        ld = bpy.data.lights.new(f"TungstenCafeLight_{idx}", type="POINT")
        ld.energy = 380.0
        ld.color = (1.0, 0.74, 0.36)
        ld.shadow_soft_size = 0.35
        lo = bpy.data.objects.new(f"TungstenCafeLight_{idx}", ld)
        lo.location = (lx, 1.15, -2.35)
        col_fx.objects.link(lo)
        create_mesh_cylinder(f"LampCord_{idx}", 0.022, 0.85, segments=6, loc=(lx, 1.15, -2.25), mat=mat_dark, col=col_ctx)
        create_mesh_cylinder(f"LampShade_{idx}", 0.28, 0.22, segments=12, loc=(lx, 1.15, -2.35), mat=mat_rust, col=col_ctx, radius_top=0.10)
        create_mesh_ellipsoid(f"LampBulb_{idx}", (0.10, 0.10, 0.12), subdiv=1, loc=(lx, 1.15, -2.48), mat=mat_tungsten, col=col_fx)

    # 2) SURFACE HERO PROPS: 45°C Thermometer + Crisp Warning Sign + Mechanical Opal Rig!
    thermo_grp = bpy.data.objects.new("Thermometer45C", None)
    thermo_grp.location = (-1.85, 0.35, 0.12)
    col_hero.objects.link(thermo_grp)
    create_mesh_box("ThermoFrame", (0.72, 0.28, 2.85), loc=(0, 0, 0), mat=mat_thermo_w, col=col_hero, bevel=0.14).parent = thermo_grp
    create_mesh_ellipsoid("ThermoBulb", (0.42, 0.36, 0.40), subdiv=2, loc=(0, -0.06, 0.32), mat=mat_thermo_r, col=col_hero).parent = thermo_grp
    create_mesh_cylinder("ThermoTubeGlass", 0.16, 2.25, segments=12, loc=(0, -0.10, 0.45), mat=mat_glass, col=col_fx).parent = thermo_grp
    create_mesh_cylinder("ThermoMercury", 0.11, 2.05, segments=10, loc=(0, -0.11, 0.48), mat=mat_thermo_r, col=col_fx).parent = thermo_grp
    create_mesh_box("ThermoGlassSpec", (0.04, 0.03, 1.95), loc=(0.07, -0.25, 0.56), mat=mat_thermo_w, col=col_fx, bevel=0.01).parent = thermo_grp
    for ti in range(7):
        create_mesh_box(f"ThermoTick_{ti}", (0.14, 0.03, 0.045), loc=(-0.22, -0.15, 0.72 + ti * 0.28), mat=mat_dark, col=col_fx, bevel=0.01).parent = thermo_grp
    t45 = make_safe_3d_plaque("Heat45C", "45°C!", (0, -0.10, 3.12), "#D9261C", "#FFF6C4", col_hero, max_width_m=1.05, border_hex="#FFD23F")
    t45.parent = thermo_grp
    animate_popup(thermo_grp, start_f=CUES["derajat_45"] - 14, dur_f=14, drop_z=1.8)

    create_mesh_cylinder("WarnPostL", 0.055, 1.85, segments=8, loc=(1.15, -0.05, 0.0), mat=mat_rust, col=col_hero)
    create_mesh_cylinder("WarnPostR", 0.055, 1.85, segments=8, loc=(2.25, -0.25, 0.0), mat=mat_rust, col=col_hero)
    make_safe_3d_plaque("CooberWarnSign", "COOBER PEDY\nDANGER:\nOPEN SHAFTS", (1.70, -0.16, 1.38), "#F4C21D", "#1E161E", col_hero, max_width_m=1.45, border_hex="#1E161E", rot_z=math.radians(-10))

    rig_parts = [
        create_mesh_box("RigChassis", (2.2, 1.25, 0.65), loc=(2.9, 3.4, 0.30), mat=mat_rust, col=col_hero, bevel=0.06),
        create_mesh_cylinder("RigBlowerDrum", 0.56, 1.45, segments=14, loc=(2.4, 3.4, 0.98), rot=(0, math.radians(90), 0), mat=mat_rust, col=col_hero),
        create_mesh_cylinder("RigHeadframeL", 0.11, 3.4, segments=8, loc=(3.4, 3.0, 0.30), rot=(math.radians(8), 0, 0), mat=mat_rust, col=col_hero),
        create_mesh_cylinder("RigHeadframeR", 0.11, 3.4, segments=8, loc=(3.4, 3.8, 0.30), rot=(math.radians(-8), 0, 0), mat=mat_rust, col=col_hero),
        create_mesh_cylinder("RigPulleyWheel", 0.42, 0.14, segments=14, loc=(3.4, 3.4, 3.45), rot=(math.radians(90), 0, 0), mat=mat_metal_cap, col=col_hero, pivot_bottom=False),
        create_mesh_cylinder("RigSuctionPipe", 0.18, 2.5, segments=12, loc=(1.55, 3.4, 0.95), rot=(0, math.radians(-35), 0), mat=mat_pvc, col=col_hero),
    ]
    animate_assembly(rig_parts, start_f=CUES["gurun_merah"] - 14, dur_f=22, stagger_f=2)

    for idx, (vx, vy, vh) in enumerate([(-3.5, 2.8, 2.0), (-0.4, 4.5, 2.3), (0.55, 1.7, 1.75), (4.4, 1.3, 2.1)]):
        create_mesh_ellipsoid(f"MullockBase_{idx}", (1.35, 1.15, 0.65), subdiv=2, loc=(vx, vy, 0.18), mat=mat_spoil, col=col_ctx)
        create_mesh_ellipsoid(f"MullockTop_{idx}", (0.75, 0.68, 0.42), subdiv=2, loc=(vx + 0.15, vy - 0.1, 0.55), mat=mat_spoil, col=col_ctx)
        create_mesh_cylinder(f"AirVentPipe_{idx}", 0.16, vh, segments=12, loc=(vx, vy, 0.35), mat=mat_pvc, col=col_ctx)
        create_mesh_cylinder(f"AirVentCollar_{idx}", 0.21, 0.12, segments=12, loc=(vx, vy, 0.42), mat=mat_metal_cap, col=col_ctx)
        create_mesh_cylinder(f"AirVentCowl_{idx}", 0.29, 0.18, segments=12, loc=(vx, vy, 0.35 + vh), mat=mat_metal_cap, col=col_ctx, radius_top=0.06)

    # 3) UNDERGROUND DUGOUT CAFE — INTERACTION #1: BAR COUNTER + CHILD_OF ICED COFFEE GLASS SLIDE!
    create_mesh_box("BarCounterBase", (4.1, 0.88, 1.05), loc=(0.45, 1.12, cafe_floor_z), mat=mat_wood_bar, col=col_hero, bevel=0.05)
    create_mesh_box("BarCounterTop", (4.35, 1.08, 0.14), loc=(0.45, 1.12, cafe_floor_z + 1.05), mat=mat_bar_top, col=col_hero, bevel=0.03)
    # Decorative vertical wood paneling ribs + brass footrest rail on front of bar counter!
    for rx in (-1.3, -0.7, -0.1, 0.5, 1.1, 1.7, 2.2):
        create_mesh_box(f"BarPanelRib_{rx}", (0.07, 0.05, 0.94), loc=(rx, 0.66, cafe_floor_z + 0.06), mat=mat_dark, col=col_ctx, bevel=0.01)
    create_mesh_cylinder("BarFootRail", 0.035, 4.0, segments=10, loc=(0.45, 0.54, cafe_floor_z + 0.22), rot=(0, math.radians(90), 0), mat=mat_chrome, col=col_ctx, pivot_bottom=False)

    # Detailed Chrome Espresso Machine on right end of bar counter
    esp_z = cafe_floor_z + 1.19
    esp_parts = [
        create_mesh_box("EspressoBody", (0.82, 0.54, 0.58), loc=(1.95, 1.12, esp_z), mat=mat_chrome, col=col_hero, bevel=0.05),
        create_mesh_box("EspressoGroupHead", (0.76, 0.32, 0.20), loc=(1.95, 0.96, esp_z + 0.45), mat=mat_rust, col=col_hero, bevel=0.03),
        create_mesh_cylinder("EspressoDial", 0.075, 0.05, segments=10, loc=(1.72, 0.82, esp_z + 0.36), rot=(math.radians(90), 0, 0), mat=mat_thermo_w, col=col_hero, pivot_bottom=False),
        create_mesh_cylinder("EspressoCupWarm", 0.07, 0.12, segments=10, loc=(2.15, 1.12, esp_z + 0.58), mat=mat_thermo_w, col=col_hero),
    ]
    animate_assembly(esp_parts, start_f=CUES["rumah_kafe"] - 18, dur_f=16, stagger_f=2)

    # --- PHYSICAL INTERACTION #1: CHILD OF CONSTRAINT ON ICED COFFEE GLASS ---
    # 1) Jack's Pushing Hand Empty (`f=740..774`): pushes glass across counter from (0.72 -> 0.42, 0.98, esp_z)
    jack_hand_ref = bpy.data.objects.new("JackPushHand_Ref", None)
    col_fx.objects.link(jack_hand_ref)
    for f, loc_j in [(720, (0.78, 1.18, esp_z)), (756, (0.74, 1.12, esp_z)), (774, (0.40, 1.00, esp_z)), (790, (0.48, 1.18, esp_z))]:
        jack_hand_ref.location = loc_j
        jack_hand_ref.keyframe_insert("location", frame=f)

    # 2) Raka's Catching Hand Empty (`f=802..834`): stationed right at arrival point (-0.64, 0.86, esp_z) -> catches & lifts!
    raka_hand_ref = bpy.data.objects.new("RakaCatchHand_Ref", None)
    col_fx.objects.link(raka_hand_ref)
    for f, loc_r in [(720, (-0.64, 0.86, esp_z)), (802, (-0.64, 0.86, esp_z)), (818, (-0.70, 0.72, esp_z + 0.18)), (840, (-0.70, 0.72, esp_z + 0.16))]:
        raka_hand_ref.location = loc_r
        raka_hand_ref.keyframe_insert("location", frame=f)

    # 3) Detailed Frosty Iced Coffee Glass Assembly (Glass + Dark Coffee + Ice + Bright Orange Straw!)
    iced_glass = bpy.data.objects.new("IcedCoffeeGlass", None)
    col_hero.objects.link(iced_glass)
    create_mesh_cylinder("IcedGlassCup", 0.088, 0.27, segments=14, loc=(0, 0, 0), mat=mat_glass, col=col_hero, radius_top=0.112).parent = iced_glass
    create_mesh_cylinder("IcedCoffeeFill", 0.078, 0.21, segments=12, loc=(0, 0, 0.02), mat=mat_coffee, col=col_fx, radius_top=0.098).parent = iced_glass
    create_mesh_box("IcedCube1", (0.055, 0.055, 0.055), loc=(-0.02, 0.01, 0.19), rot=(0.4, 0.3, 0.5), mat=mat_thermo_w, col=col_fx, bevel=0.01).parent = iced_glass
    create_mesh_cylinder("IcedStraw", 0.014, 0.34, segments=8, loc=(0.03, 0.0, 0.06), rot=(0, math.radians(16), 0), mat=mat_straw, col=col_hero).parent = iced_glass

    # Attach BOTH real CHILD_OF constraints with Identity inverse_matrix for exact 0-offset handoff!
    con_j = iced_glass.constraints.new("CHILD_OF")
    con_j.name = "ChildOf_JackHand"
    con_j.target = jack_hand_ref
    con_j.inverse_matrix = Matrix.Identity(4)

    con_r = iced_glass.constraints.new("CHILD_OF")
    con_r.name = "ChildOf_RakaHand"
    con_r.target = raka_hand_ref
    con_r.inverse_matrix = Matrix.Identity(4)

    # Keyframe Phase A (f=720..773: child of Jack), Phase B (f=774..802: free Ease-Out slide), Phase C (f=803..862: child of Raka)!
    iced_glass.location = (0.0, 0.0, 0.0)
    iced_glass.keyframe_insert("location", frame=720)
    iced_glass.keyframe_insert("location", frame=773)
    con_j.influence = 1.0; con_j.keyframe_insert("influence", frame=720); con_j.keyframe_insert("influence", frame=773)
    con_r.influence = 0.0; con_r.keyframe_insert("influence", frame=720); con_r.keyframe_insert("influence", frame=802)

    # Release Jack ChildOf at f=774 & smoothly slide with Ease-Out across bar top to (-0.64, 0.86, esp_z) at f=802!
    con_j.influence = 0.0; con_j.keyframe_insert("influence", frame=774)
    p0 = (0.40, 1.00, esp_z)
    p1 = (-0.64, 0.86, esp_z)
    for f in range(774, 803, 2):
        u = (f - 774) / float(802 - 774)
        w = ease_out_expo(u)
        iced_glass.location = (p0[0] + (p1[0] - p0[0]) * w, p0[1] + (p1[1] - p0[1]) * w, esp_z)
        iced_glass.keyframe_insert("location", frame=f)

    # Engage Raka ChildOf at f=803 right as glass lands in Raka's hand!
    con_r.influence = 1.0; con_r.keyframe_insert("influence", frame=803); con_r.keyframe_insert("influence", frame=END_F)
    iced_glass.location = (0.0, 0.0, 0.0)
    iced_glass.keyframe_insert("location", frame=803)
    iced_glass.keyframe_insert("location", frame=END_F)
    _set_constant_fcurves(iced_glass, "influence")
    # Make only the two handoff location transitions (773->774 and 802->803) CONSTANT so zero interpolation glitch!
    if iced_glass.animation_data and iced_glass.animation_data.action:
        for fc in iced_glass.animation_data.action.fcurves:
            if fc.data_path == "location":
                for kp in fc.keyframe_points:
                    if int(round(kp.co.x)) in (773, 802):
                        kp.interpolation = "CONSTANT"

    # Rich Multi-Tiered Back Shelf (NOT a plain brown box!) + Menu Chalkboard + Stocked Bottles/Mugs/Opals!
    make_safe_3d_plaque("OpalCafeMenu", "OPAL CAFE\nICED COFFEE\nESPRESSO", (-0.85, 4.95, cafe_floor_z + 2.42), "#22262E", "#FFE596", col_ctx, max_width_m=1.45, border_hex="#8C5A34")
    # Modular timber back shelving unit with 3 open shelves & side pillars
    for sx in (0.75, 2.05, 3.35):
        create_mesh_box(f"ShelfSide_{sx}", (0.12, 0.52, 2.45), loc=(sx, 4.85, cafe_floor_z), mat=mat_wood_bar, col=col_ctx, bevel=0.02)
    for sz in (0.80, 1.48, 2.18):
        create_mesh_box(f"ShelfPlank_{sz}", (2.75, 0.50, 0.08), loc=(2.05, 4.85, cafe_floor_z + sz), mat=mat_bar_top, col=col_ctx, bevel=0.015)
    for bi in range(6):
        create_mesh_cylinder(f"CafeBottle_{bi}", 0.065, 0.34, segments=10, loc=(1.05 + bi * 0.40, 4.78, cafe_floor_z + 0.88), mat=mat_leather if bi % 2 == 0 else mat_metal_cap, col=col_ctx, radius_top=0.036)
        create_mesh_cylinder(f"CafeMug_{bi}", 0.068, 0.14, segments=10, loc=(1.08 + bi * 0.38, 4.78, cafe_floor_z + 2.26), mat=mat_thermo_w if bi % 2 == 0 else mat_rust, col=col_ctx)
    opal_gems = []
    for i in range(6):
        gem = create_mesh_ellipsoid(f"OpalSample_{i}", (0.13, 0.11, 0.15), subdiv=1, loc=(1.05 + i * 0.38, 4.78, cafe_floor_z + 1.66), rot=(0.3 * i, 0.5 * i, 0.4 * i), mat=mat_opal_c if i % 2 == 0 else mat_opal_m, col=col_fx)
        opal_gems.append(gem)
    animate_procedural_wave(opal_gems, start_f=CUES["tambang_opal"] - 14, stagger_f=2, dur_f=12, drop_z=0.35)

    # Bar stools neatly on RIGHT side (x=+0.55, +1.35, +2.05 -> 1.4m clear of Raka standing at x=-0.92!)
    for sx in (0.55, 1.35, 2.05):
        create_mesh_cylinder(f"BarStoolLeg_{sx}", 0.045, 0.72, segments=8, loc=(sx, 0.25, cafe_floor_z), mat=mat_dark, col=col_ctx)
        create_mesh_cylinder(f"BarStoolBase_{sx}", 0.20, 0.05, segments=10, loc=(sx, 0.25, cafe_floor_z), mat=mat_dark, col=col_ctx)
        create_mesh_cylinder(f"BarStoolSeat_{sx}", 0.24, 0.11, segments=12, loc=(sx, 0.25, cafe_floor_z + 0.72), mat=mat_leather, col=col_ctx)

    # Cozy Side Lounge: Vintage Leather Sofa + Round Table + Coffee Cups (for Uniform 2.5D Python Patrons!)
    create_mesh_box("VintageSofaSeat", (2.3, 0.94, 0.50), loc=(-3.25, 3.1, cafe_floor_z), rot=(0, 0, math.radians(24)), mat=mat_leather, col=col_ctx, bevel=0.14)
    create_mesh_box("VintageSofaBack", (2.3, 0.32, 0.95), loc=(-3.50, 3.45, cafe_floor_z + 0.25), rot=(0, 0, math.radians(24)), mat=mat_leather, col=col_ctx, bevel=0.12)
    create_mesh_cylinder("SideTableTop", 0.54, 0.08, segments=14, loc=(-2.55, 2.00, cafe_floor_z + 0.68), mat=mat_bar_top, col=col_ctx)
    create_mesh_cylinder("SideTableLeg", 0.06, 0.68, segments=8, loc=(-2.55, 2.00, cafe_floor_z), mat=mat_dark, col=col_ctx)
    create_mesh_cylinder("TableCup1", 0.06, 0.14, segments=8, loc=(-2.65, 1.95, cafe_floor_z + 0.76), mat=mat_thermo_w, col=col_ctx)
    create_mesh_cylinder("TableCup2", 0.06, 0.14, segments=8, loc=(-2.42, 2.08, cafe_floor_z + 0.76), mat=mat_rust, col=col_ctx)

    # 4) MICRO CLUTTER (grounded along surface vents/rocks & dugout wall edges!)
    tmpl_stone = create_mesh_ellipsoid("TmplOutbackRock", (0.28, 0.24, 0.15), subdiv=1, loc=(0, 0, -50), mat=mat_red_earth, col=col_clut)
    tmpl_bush = create_mesh_ellipsoid("TmplSpinifex", (0.34, 0.34, 0.22), subdiv=2, loc=(0, 0, -50), mat=mat_shrub, col=col_clut)
    scatter_micro_clutter(
        "DesertClutter", [tmpl_stone, tmpl_bush], surf,
        cluster_centers=[(-4.5, 1.8), (-2.0, 4.8), (3.8, 4.6), (5.5, 1.6), (-5.5, 6.2), (1.7, -0.1)],
        per_cluster=9, cluster_radius=2.0, col=col_clut, seed=22, embed=0.04,
    )
    tmpl_peb = create_mesh_ellipsoid("TmplSandPebble", (0.14, 0.12, 0.07), subdiv=1, loc=(0, 0, -50), mat=mat_sandstone, col=col_clut)
    scatter_micro_clutter(
        "CafeWallPebbles", [tmpl_peb], cafe_floor,
        cluster_centers=[(-4.4, 1.5), (-4.0, 4.4), (4.2, 2.2), (4.0, 4.2)],
        per_cluster=9, cluster_radius=0.85, path_exclusion_fn=lambda x, y: abs(x) < 2.6, col=col_clut, seed=23, embed=0.01,
    )

    # Match-Cut Glowing Rainbow Opal (STRICTLY HIDDEN until f=836 -> ZERO floating dots on cave ceiling!)
    toss_opal = create_mesh_ellipsoid("HeroTossedOpal", (0.16, 0.14, 0.18), subdiv=1, loc=(0.65, 1.1, cafe_floor_z + 1.35), mat=mat_opal_c, col=col_fx)
    set_visibility_window(toss_opal, show_frame=836)
    toss_opal.location = (0.65, 1.0, cafe_floor_z + 1.45); toss_opal.scale = (0.2, 0.2, 0.2)
    toss_opal.keyframe_insert("location", frame=836); toss_opal.keyframe_insert("scale", frame=836)
    toss_opal.location = (0.50, -1.6, -2.5); toss_opal.rotation_euler = (4.2, 6.0, 2.8); toss_opal.scale = (2.4, 2.4, 2.4)
    toss_opal.keyframe_insert("location", frame=862); toss_opal.keyframe_insert("rotation_euler", frame=862); toss_opal.keyframe_insert("scale", frame=862)

    # 5) THIN GREASE PENCIL LINE ART
    setup_grease_pencil_line_art(scene, col_hero, col_ctx, hero_thickness=3, ctx_thickness=1)

    # 6) CONTINUOUS 3D CAMERA RIG
    cam_obj, _ = build_animated_camera(scene, CAMERA_KEYFRAMES, START_F, END_F)

    # 7) UNIFORM 2.5D PYTHON CHARACTERS & CAFE PATRON NPCs!
    lipsync = load_vo_lipsync(fps=30)

    def raka_state(f: int):
        t = f / 30.0
        mo = lipsync[f] if f < len(lipsync) else 0.0
        if f < 796:
            # Standing right in front of bar counter facing Jack & anticipating sliding iced coffee!
            return {
                "pos": (-0.92, 0.52, cafe_floor_z), "facing_yaw": 62.0, "animation": "free",
                "torso_lean_deg": 5.0, "sweat_drop": f < 776, "eyes": "starry", "mouth_open": mo,
                "right_hand_target": (84, 224, 40), "left_hand_target": (-44, 265, 28),
            }
        # Catching & happily lifting frosty iced coffee glass right at f=803!
        lift = min(1.0, max(0.0, (f - 802) / 16.0))
        return {
            "pos": (-0.92, 0.52, cafe_floor_z), "facing_yaw": 54.0, "animation": "free",
            "pelvis_y": math.sin(t * 2.8) * 2.5, "head_tilt_deg": -4.0, "sweat_drop": False,
            "eyes": "happy", "mouth_open": mo,
            "right_hand_target": (86 - lift * 10, 222 - lift * 24, 44), "left_hand_target": (-48, 276, 24),
        }

    def jack_state(f: int):
        t = f / 30.0
        if f < 778:
            # Pushing frosty iced coffee glass cleanly across bar counter toward Raka!
            push = min(1.0, max(0.0, (f - 756) / 18.0))
            return {
                "pos": (0.95, 1.80, cafe_floor_z), "facing_yaw": -46.0, "animation": "free",
                "pelvis_y": math.sin(t * 2.4) * 2.0, "torso_lean_deg": 4.0 + push * 6.0,
                "right_hand_target": (76 - push * 58, 232, 42), "left_hand_target": (-46, 278, 24), "eyes": "happy",
            }
        elif f < 832:
            return {
                "pos": (0.95, 1.80, cafe_floor_z), "facing_yaw": -40.0, "animation": "free",
                "pelvis_y": math.sin(t * 2.5) * 2.5,
                "right_hand_target": (46, 236, 38), "left_hand_target": (-46, 278, 24), "eyes": "happy",
            }
        u = min(1.0, (f - 832) / 22.0)
        return {
            "pos": (0.95, 1.80, cafe_floor_z), "facing_yaw": -14.0, "animation": "free",
            "pelvis_y": -u * 8.0, "head_tilt_deg": -10.0 * u,
            "right_hand_target": (84, 224 - u * 62, 40), "left_hand_target": (-48, 282, 24), "eyes": "happy",
        }

    def patron1_state(f: int):
        t = f / 30.0
        return {"pos": (-3.15, 2.72, cafe_floor_z + 0.16), "facing_yaw": 34.0, "animation": "free", "pelvis_y": 24.0 + math.sin(t * 2.1) * 2.0, "eyes": "happy", "right_hand_target": (58, 244, 34), "left_hand_target": (-46, 276, 24)}

    def patron2_state(f: int):
        t = f / 30.0
        return {"pos": (-2.25, 2.95, cafe_floor_z + 0.16), "facing_yaw": -28.0, "animation": "free", "pelvis_y": 24.0 + math.cos(t * 2.3) * 2.0, "eyes": "honey_oval", "right_hand_target": (50, 270, 24), "left_hand_target": (-56, 246, 34)}

    frames = list(frames_for_sprites) if frames_for_sprites is not None else list(range(START_F, END_F + 1))
    char_map = {}
    for cid, ccls, sfn, hm in [
        ("raka", RakaCharacter, raka_state, 1.74),
        ("jack", JackCharacter, jack_state, 1.80),
        ("npc_c1", NPC_Coober_1, patron1_state, 1.66),
        ("npc_c2", NPC_Coober_2, patron2_state, 1.60),
    ]:
        sdir = render_character_frames_for_scene(SCENE_NAME, cid, ccls, frames, CAMERA_KEYFRAMES, sfn)
        obj, tex = create_character_billboard_in_blender(cid, sdir, START_F, END_F, cam_obj, sfn, height_m=hm, tint_hex="#FFE4B8", tint_strength=0.10, col=col_chars, single_frame_override=single_frame_override)
        char_map[cid] = (obj, tex, sdir)

    return scene, char_map
