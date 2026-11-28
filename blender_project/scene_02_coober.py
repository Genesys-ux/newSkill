"""
scene_02_coober.py (v2) — Location 2: Coober Pedy, Australia Selatan
Frames 512..862 (17.07s .. 28.73s @ 30fps)
Revisions Applied:
  - Blazing Desert Noon Painterly Sky (pale heat-blue -> dusty terracotta-orange horizon) + contrasting Warm Tungsten Underground Cave!
  - Sculpted undulating red desert terrain, pale terraced mullock heaps, detailed PVC air vents w/ rain cowls, mechanical opal headframe rig!
  - Yellow Warning Sign populated with crisp iconic text: "COOBER PEDY / DANGER: / OPEN SHAFTS"!
  - Chunky stylized 45°C Thermometer with degree scale ticks & cel-shade glass specular highlight!
  - Vaulted arched sandstone dugout cave interior (NOT flat cube!) with carved horizontal mining-machine grooves!
  - ZERO Character Clipping: Raka stands completely clear at (-1.30, -0.35) beside bar counter; stools cleanly spaced right at x=+0.15..+1.75!
  - Rich real cafe props: espresso machine, stocked mug/bottle shelf, written menu chalkboard, glowing opals, & 3 seated patron NPCs!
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
    animate_popup, animate_assembly, animate_procedural_wave,
    build_animated_camera,
)
from asset_library import build_stylized_npc
from char_bridge import (
    load_vo_lipsync, render_character_frames_for_scene, create_character_billboard_in_blender,
)
from raka_character import RakaCharacter
from jack_character import JackCharacter


SCENE_NAME = "scene_02_coober"
START_F = SCENES[SCENE_NAME]["start"]   # 512
END_F = SCENES[SCENE_NAME]["end"]       # 862

CAMERA_KEYFRAMES = [
    (512, (0.2,  -5.4,  2.35), (0.0,  0.5, 1.85), 26.0, "snap"),
    # Emphasis zoom onto chunky 45°C Thermometer + readable yellow warning sign!
    (590, (-1.0, -4.6,  2.45), (-1.75, 0.3, 2.05), 32.0, "overshoot"),
    # Wide desert reveal showing undulating red dunes, mullock heaps, PVC air vents, warning sign & opal drill rig
    (676, (2.6, -10.4,  3.65), (0.3,  1.4, 1.35), 23.0, "expo"),
    # Dramatic vertical cutaway dive-shot straight into cozy warm tungsten vaulted sandstone dugout cafe!
    (742, (-0.1, -7.8, -3.55), (-0.1, 0.5, -3.85), 25.0, "expo"),
    # Warm smooth push-in framing Raka (clear left), Jack (behind counter), espresso machine, menu & seated patrons!
    (826, (-1.35, -4.8, -3.55), (-0.15, 0.8, -3.75), 27.0, "overshoot"),
    # Snappy upward whip following Jack's glowing neon rainbow opal into next location!
    (862, (0.45, -2.6, -2.55), (0.65, 0.3, -2.4), 32.0, "snap"),
]


def _build_vaulted_cave_shell(name, floor_z, mat_wall, col):
    """Sculpted arched/vaulted Coober Pedy sandstone dugout cave shell with organic undulating walls (NOT a flat cube!)."""
    bm = bmesh.new()
    segs_arc = 14
    segs_y = 10
    radius_x = 5.0
    height_z = 4.0
    y_start, y_end = -0.8, 6.2
    rings = []
    for iy in range(segs_y + 1):
        uy = iy / float(segs_y)
        y = y_start + uy * (y_end - y_start)
        row = []
        for ia in range(segs_arc + 1):
            ang = math.pi * (ia / float(segs_arc))  # 0 (right wall) -> pi (left wall)
            wob = 1.0 + 0.045 * math.sin(y * 1.4 + ia * 0.9)
            x = math.cos(ang) * radius_x * wob
            z = floor_z + math.sin(ang) * height_z * wob
            row.append(bm.verts.new((x, y, z)))
        rings.append(row)
    for iy in range(segs_y):
        for ia in range(segs_arc):
            bm.faces.new((rings[iy][ia], rings[iy + 1][ia], rings[iy + 1][ia + 1], rings[iy][ia + 1]))
    # Back arched end-wall closing the cave smoothly at y_end
    center_back = bm.verts.new((0.0, y_end + 0.15, floor_z + 1.5))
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


def build_scene(width=720, height=1280, samples=10, frames_for_sprites=None, single_frame_override=None):
    scene = reset_scene()
    configure_render(scene, width=width, height=height, fps=30, samples=samples, start_frame=START_F, end_frame=END_F)

    col_env = ensure_collection("01_Environment")
    col_hero = ensure_collection("02_HeroProps")
    col_ctx = ensure_collection("03_ContextProps")
    col_clut = ensure_collection("04_MicroClutter")
    col_fx = ensure_collection("05_FX_Living")
    col_chars = ensure_collection("06_Characters")

    # Scorching Australian Desert Noon Painterly Sky (pale heat-blue zenith -> dusty orange-red horizon!)
    setup_painterly_world(
        scene,
        zenith_hex="#5A9AD4",
        mid_hex="#E2B284",
        horizon_hex="#F59452",
        cloud_hex="#FFF1D6",
        sun_hex="#FFF0BA",
        sun_energy=5.2,
        sun_rot_deg=(60, -14, 30),
        fill_hex="#D99872",
        fill_energy=1.05,
        mist_start=18.0,
        mist_depth=75.0,
        mist_strength=0.26,
        mist_hex="#F0B584",
        add_3d_clouds=True,
        cloud_col=col_env,
    )

    mat_red_earth = make_toon_material("RedOutbackEarth", "#C8552E", tex_type="stone", tex_scale=2.8, tex_contrast=0.22, shadow_factor=0.40, shadow_blue=0.16)
    mat_spoil = make_toon_material("MullockHeapPale", "#E6D2B8", tex_type="sandstone", tex_scale=2.5, tex_contrast=0.20)
    mat_sandstone = make_toon_material("DugoutSandstone", "#CC8858", tex_type="sandstone", tex_scale=3.2, tex_contrast=0.28, shadow_factor=0.35, shadow_blue=0.18)
    mat_slab_cut = make_toon_material("CutawayStrata", "#8F3D22", tex_type="sandstone", tex_scale=2.4, tex_contrast=0.26)
    mat_wood_bar = make_toon_material("CafeTimberBar", "#785034", tex_type="wood", tex_scale=2.0)
    mat_pvc = make_toon_material("WhiteVentPVC", "#F0F3F6", tex_type="metal", tex_scale=2.5)
    mat_metal_cap = make_toon_material("VentMetalCowl", "#6B7482", tex_type="metal", tex_scale=3.0, highlight_boost=0.28)
    mat_rust = make_toon_material("RustyMinerMetal", "#85442A", tex_type="metal", tex_scale=3.0, tex_contrast=0.26)
    mat_thermo_r = make_toon_material("ThermoRedGlow", "#FF3024", emit_strength=2.6)
    mat_thermo_w = make_toon_material("ThermoGlossWhite", "#F8FAFC", tex_type="metal", highlight_boost=0.32)
    mat_chrome = make_toon_material("EspressoChrome", "#D6E0EC", tex_type="metal", tex_scale=2.5, highlight_boost=0.35)
    mat_leather = make_toon_material("VintageLeather", "#733824", tex_type="painted", tex_scale=2.8)
    mat_tungsten = make_toon_material("WarmTungstenBulb", "#FFC564", emit_strength=4.5)
    mat_opal_c = make_toon_material("NeonOpalCyan", "#28F5D4", emit_strength=3.6)
    mat_opal_m = make_toon_material("NeonOpalViolet", "#A855F7", emit_strength=3.3)
    mat_shrub = make_toon_material("DrySpinifex", "#9E874A", tex_type="foliage", tex_scale=3.2)
    mat_glass = make_toon_material("IcedCoffeeGlass", "#BCEBFF", emit_strength=0.45, alpha=0.60)
    mat_dark = make_toon_material("DarkIronInk", "#231D26", tex_type="metal")

    # 1) UNDULATING RED DESERT SURFACE + ARCHED VAULTED CUTAWAY SANDSTONE DUGOUT!
    cafe_floor_z = -5.4

    def _desert_h(x, y):
        # Smooth undulating outback dunes & ridges (NEVER flat!)
        return 0.42 * math.sin(x * 0.18 + 0.5) * math.cos(y * 0.15) + 0.18 * math.sin(x * 0.45 - y * 0.35) + (1.6 if y > 22 else 0.0)

    surf = create_displaced_terrain("OutbackSurface", 90.0, 56.0, subdiv=40, height_fn=_desert_h, mat=mat_red_earth, col=col_env)
    surf.location = (0.0, 27.0, 0.0)

    # Cutaway red earth crust slab cleanly framing the arched vaulted dugout below!
    create_mesh_box("CutawayTopSlab", (18.0, 7.2, 1.35), loc=(0.0, 2.7, -1.38), mat=mat_slab_cut, col=col_env, bevel=0.06)
    _build_vaulted_cave_shell("VaultedDugoutCave", cafe_floor_z, mat_sandstone, col_env)
    cafe_floor = create_mesh_box("CafeFloor", (10.6, 7.6, 0.35), loc=(0.0, 2.6, cafe_floor_z - 0.35), mat=mat_wood_bar, col=col_env, bevel=0.04)

    # Warm Tungsten Industrial Cage Pendant Lights casting cozy amber glow inside cave!
    for idx, lx in enumerate((-2.3, 0.1, 2.5)):
        ld = bpy.data.lights.new(f"TungstenCafeLight_{idx}", type="POINT")
        ld.energy = 320.0
        ld.color = (1.0, 0.74, 0.36)
        ld.shadow_soft_size = 0.45
        lo = bpy.data.objects.new(f"TungstenCafeLight_{idx}", ld)
        lo.location = (lx, 1.35, -2.30)
        col_fx.objects.link(lo)
        create_mesh_cylinder(f"LampCord_{idx}", 0.024, 0.85, segments=6, loc=(lx, 1.35, -2.25), mat=mat_dark, col=col_ctx)
        create_mesh_cylinder(f"LampShade_{idx}", 0.28, 0.22, segments=12, loc=(lx, 1.35, -2.35), mat=mat_rust, col=col_ctx, radius_top=0.10)
        create_mesh_ellipsoid(f"LampBulb_{idx}", (0.10, 0.10, 0.12), subdiv=1, loc=(lx, 1.35, -2.48), mat=mat_tungsten, col=col_ctx)

    # 2) SURFACE HERO PROPS (10%): Chunky Cel-Shaded 45°C Thermometer + Written Yellow Warning Sign + Mechanical Opal Rig!
    thermo_grp = bpy.data.objects.new("Thermometer45C", None)
    thermo_grp.location = (-1.85, 0.35, 0.12)
    col_hero.objects.link(thermo_grp)
    create_mesh_box("ThermoFrame", (0.72, 0.28, 2.85), loc=(0, 0, 0), mat=mat_thermo_w, col=col_hero, bevel=0.14).parent = thermo_grp
    create_mesh_ellipsoid("ThermoBulb", (0.42, 0.36, 0.40), subdiv=2, loc=(0, -0.06, 0.32), mat=mat_thermo_r, col=col_hero).parent = thermo_grp
    create_mesh_cylinder("ThermoTubeGlass", 0.16, 2.25, segments=12, loc=(0, -0.10, 0.45), mat=mat_glass, col=col_hero).parent = thermo_grp
    merc = create_mesh_cylinder("ThermoMercury", 0.11, 2.05, segments=10, loc=(0, -0.11, 0.48), mat=mat_thermo_r, col=col_hero)
    merc.parent = thermo_grp
    # Crisp Cel-Shade Specular Glass Stripe & Degree Scale Ticks!
    create_mesh_box("ThermoGlassSpec", (0.04, 0.03, 1.95), loc=(0.07, -0.25, 0.56), mat=mat_thermo_w, col=col_hero, bevel=0.01).parent = thermo_grp
    for ti in range(7):
        create_mesh_box(f"ThermoTick_{ti}", (0.14, 0.03, 0.045), loc=(-0.22, -0.15, 0.72 + ti * 0.28), mat=mat_dark, col=col_hero, bevel=0.01).parent = thermo_grp
    t45 = make_safe_3d_plaque("Heat45C", "45°C!", (0, -0.10, 3.12), "#D9261C", "#FFF6C4", col_hero, max_width_m=1.05, border_hex="#FFD23F")
    t45.parent = thermo_grp
    animate_popup(thermo_grp, start_f=CUES["derajat_45"] - 14, dur_f=14, drop_z=1.8)
    for f, sc in [(560, 1.0), (572, 1.18), (584, 0.98), (594, 1.05), (606, 1.0)]:
        t45.scale = (sc, sc, sc); t45.keyframe_insert("scale", frame=f)

    # Iconic Australian Yellow Warning Sign WITH WRITTEN TEXT ("COOBER PEDY / DANGER: / OPEN SHAFTS")!
    create_mesh_cylinder("WarnPostL", 0.055, 1.85, segments=8, loc=(1.15, -0.05, 0.0), mat=mat_rust, col=col_hero)
    create_mesh_cylinder("WarnPostR", 0.055, 1.85, segments=8, loc=(2.25, -0.25, 0.0), mat=mat_rust, col=col_hero)
    make_safe_3d_plaque(
        "CooberWarnSign", "COOBER PEDY\nDANGER:\nOPEN SHAFTS",
        (1.70, -0.16, 1.38), "#F4C21D", "#1E161E", col_hero,
        max_width_m=1.45, border_hex="#1E161E", rot_z=math.radians(-10),
    )

    # Detailed Rusty Mechanical Opal Mining Blower/Headframe Rig (Assembly @ 655!)
    rig_parts = [
        create_mesh_box("RigChassis", (2.2, 1.25, 0.65), loc=(2.9, 3.4, 0.30), mat=mat_rust, col=col_hero, bevel=0.06),
        create_mesh_cylinder("RigBlowerDrum", 0.56, 1.45, segments=14, loc=(2.4, 3.4, 0.98), rot=(0, math.radians(90), 0), mat=mat_rust, col=col_hero),
        create_mesh_cylinder("RigHeadframeL", 0.11, 3.4, segments=8, loc=(3.4, 3.0, 0.30), rot=(math.radians(8), 0, 0), mat=mat_rust, col=col_hero),
        create_mesh_cylinder("RigHeadframeR", 0.11, 3.4, segments=8, loc=(3.4, 3.8, 0.30), rot=(math.radians(-8), 0, 0), mat=mat_rust, col=col_hero),
        create_mesh_cylinder("RigPulleyWheel", 0.42, 0.14, segments=14, loc=(3.4, 3.4, 3.45), rot=(math.radians(90), 0, 0), mat=mat_metal_cap, col=col_hero, pivot_bottom=False),
        create_mesh_cylinder("RigSuctionPipe", 0.18, 2.5, segments=12, loc=(1.55, 3.4, 0.95), rot=(0, math.radians(-35), 0), mat=mat_pvc, col=col_hero),
    ]
    animate_assembly(rig_parts, start_f=CUES["gurun_merah"] - 14, dur_f=22, stagger_f=2)

    # Surface Storytelling Props: Terraced Pale Mullock Heaps + Detailed PVC Air Vents w/ Metal Rain-Cowls!
    for idx, (vx, vy, vh) in enumerate([(-3.5, 2.8, 2.0), (-0.4, 4.5, 2.3), (0.55, 1.7, 1.75), (4.4, 1.3, 2.1)]):
        create_mesh_ellipsoid(f"MullockBase_{idx}", (1.35, 1.15, 0.65), subdiv=2, loc=(vx, vy, 0.18), mat=mat_spoil, col=col_ctx)
        create_mesh_ellipsoid(f"MullockTop_{idx}", (0.75, 0.68, 0.42), subdiv=2, loc=(vx + 0.15, vy - 0.1, 0.55), mat=mat_spoil, col=col_ctx)
        create_mesh_cylinder(f"AirVentPipe_{idx}", 0.16, vh, segments=12, loc=(vx, vy, 0.35), mat=mat_pvc, col=col_ctx)
        create_mesh_cylinder(f"AirVentCollar_{idx}", 0.21, 0.12, segments=12, loc=(vx, vy, 0.42), mat=mat_metal_cap, col=col_ctx)
        create_mesh_cylinder(f"AirVentCowl_{idx}", 0.29, 0.18, segments=12, loc=(vx, vy, 0.35 + vh), mat=mat_metal_cap, col=col_ctx, radius_top=0.06)

    # 3) UNDERGROUND DUGOUT CAFE HERO & STORYTELLING PROPS (Z = -5.4m, ZERO CLIPPING!)
    # Timber bar counter shifted slightly right so Raka has a huge 1.8m clear zone on left!
    create_mesh_box("BarCounterBase", (3.6, 0.85, 1.05), loc=(0.75, 0.95, cafe_floor_z), mat=mat_wood_bar, col=col_hero, bevel=0.05)
    create_mesh_box("BarCounterTop", (3.8, 1.04, 0.14), loc=(0.75, 0.95, cafe_floor_z + 1.05), mat=mat_sandstone, col=col_hero, bevel=0.03)

    # Detailed Chrome Espresso Machine (Assembly @ 752!)
    esp_z = cafe_floor_z + 1.19
    esp_parts = [
        create_mesh_box("EspressoBody", (0.82, 0.54, 0.58), loc=(1.85, 0.95, esp_z), mat=mat_chrome, col=col_hero, bevel=0.05),
        create_mesh_box("EspressoGroupHead", (0.76, 0.32, 0.20), loc=(1.85, 0.80, esp_z + 0.45), mat=mat_rust, col=col_hero, bevel=0.03),
        create_mesh_cylinder("EspressoDial", 0.075, 0.05, segments=10, loc=(1.62, 0.66, esp_z + 0.36), rot=(math.radians(90), 0, 0), mat=mat_thermo_w, col=col_hero, pivot_bottom=False),
        create_mesh_cylinder("EspressoCupWarm", 0.07, 0.12, segments=10, loc=(2.05, 0.95, esp_z + 0.58), mat=mat_thermo_w, col=col_hero),
    ]
    animate_assembly(esp_parts, start_f=CUES["rumah_kafe"] - 10, dur_f=18, stagger_f=2)

    # Frosty Iced Coffee Glass sliding smoothly across bar counter from Jack -> Raka!
    iced_cup = create_mesh_cylinder("IcedCoffeeCup", 0.085, 0.24, segments=12, loc=(0.65, 0.82, esp_z), mat=mat_glass, col=col_hero, radius_top=0.105)
    iced_cup.keyframe_insert("location", frame=770)
    iced_cup.location.x = -0.65
    iced_cup.keyframe_insert("location", frame=806)

    # Written Cafe Menu Chalkboard + Stocked Bottle/Mug/Glowing Opal Back Shelf!
    make_safe_3d_plaque("OpalCafeMenu", "OPAL CAFE\nICED COFFEE\nESPRESSO", (-0.65, 4.95, cafe_floor_z + 2.35), "#242830", "#FFE596", col_ctx, max_width_m=1.45, border_hex="#8C5A34")
    create_mesh_box("BackShelfFrame", (2.6, 0.46, 2.2), loc=(2.1, 4.85, cafe_floor_z), mat=mat_wood_bar, col=col_ctx, bevel=0.04)
    # Row of coffee mugs & syrup bottles on middle shelf + glowing neon opals on upper shelf!
    for bi in range(5):
        create_mesh_cylinder(f"CafeBottle_{bi}", 0.07, 0.32, segments=10, loc=(1.15 + bi * 0.45, 4.75, cafe_floor_z + 0.72), mat=mat_leather if bi % 2 == 0 else mat_metal_cap, col=col_ctx, radius_top=0.04)
    opal_gems = []
    for i in range(6):
        gem = create_mesh_ellipsoid(f"OpalSample_{i}", (0.14, 0.12, 0.16), subdiv=1, loc=(1.15 + i * 0.38, 4.72, cafe_floor_z + 1.55), rot=(0.3 * i, 0.5 * i, 0.4 * i), mat=mat_opal_c if i % 2 == 0 else mat_opal_m, col=col_hero)
        opal_gems.append(gem)
    animate_procedural_wave(opal_gems, start_f=CUES["tambang_opal"] - 14, stagger_f=2, dur_f=12, drop_z=0.35)

    # Bar Stools placed cleanly at x = +0.15, +0.95, +1.75 (FAR away from Raka at x = -1.30 -> ZERO CLIPPING!)
    for sx in (0.15, 0.95, 1.75):
        create_mesh_cylinder(f"BarStoolLeg_{sx}", 0.045, 0.70, segments=8, loc=(sx, 0.05, cafe_floor_z), mat=mat_dark, col=col_ctx)
        create_mesh_cylinder(f"BarStoolSeat_{sx}", 0.24, 0.10, segments=12, loc=(sx, 0.05, cafe_floor_z + 0.70), mat=mat_leather, col=col_ctx)

    # Cozy Side Lounge: Vintage Leather Sofa + Round Cafe Table + 3 SEATED STYLIZED PATRON NPCs!
    create_mesh_box("VintageSofaSeat", (2.2, 0.92, 0.50), loc=(-3.1, 3.2, cafe_floor_z), rot=(0, 0, math.radians(24)), mat=mat_leather, col=col_ctx, bevel=0.14)
    create_mesh_box("VintageSofaBack", (2.2, 0.32, 0.95), loc=(-3.35, 3.55, cafe_floor_z + 0.25), rot=(0, 0, math.radians(24)), mat=mat_leather, col=col_ctx, bevel=0.12)
    create_mesh_cylinder("SideTableTop", 0.52, 0.08, segments=14, loc=(-2.45, 2.05, cafe_floor_z + 0.68), mat=mat_wood_bar, col=col_ctx)
    create_mesh_cylinder("SideTableLeg", 0.06, 0.68, segments=8, loc=(-2.45, 2.05, cafe_floor_z), mat=mat_dark, col=col_ctx)
    create_mesh_cylinder("TableCup1", 0.06, 0.14, segments=8, loc=(-2.55, 2.00, cafe_floor_z + 0.76), mat=mat_thermo_w, col=col_ctx)

    patron_specs = [
        ("CafePatron_1", (-3.25, 2.95, cafe_floor_z + 0.04), math.radians(-145), "#3C6E7A", "#2C2E38", "#D9A441"),
        ("CafePatron_2", (-2.45, 3.25, cafe_floor_z + 0.04), math.radians(-165), "#9E4F3A", "#38322E", "#F2E6D0"),
        ("CafePatron_3", (-1.85, 2.35, cafe_floor_z + 0.04), math.radians(115),  "#4A6B4C", "#2A2C34", "#E2B45A"),
    ]
    for idx, (pname, ploc, prot, c1, c2, c3) in enumerate(patron_specs):
        p_npc = build_stylized_npc(pname, ploc, prot, c1, c2, c3, seated=True, style="casual", col=col_fx)
        for f in (START_F, 760, 815, END_F):
            p_npc.rotation_euler = (0, math.sin(f * 0.08 + idx) * 0.05, prot)
            p_npc.keyframe_insert("rotation_euler", frame=f)

    # 4) LAYER 3 MICRO CLUTTER (60%): Surface Outback Rocks & Spinifex + Cafe Pebbles!
    tmpl_stone = create_mesh_ellipsoid("TmplOutbackRock", (0.28, 0.24, 0.16), subdiv=1, loc=(0, 0, -50), mat=mat_red_earth, col=col_clut)
    tmpl_bush = create_mesh_ellipsoid("TmplSpinifex", (0.34, 0.34, 0.24), subdiv=2, loc=(0, 0, -50), mat=mat_shrub, col=col_clut)
    scatter_micro_clutter(
        "DesertClutter", [tmpl_stone, tmpl_bush], surf,
        cluster_centers=[(-4.5, 1.8), (-2.0, 4.8), (3.8, 4.6), (5.5, 1.6), (-5.5, 6.2)],
        per_cluster=9, cluster_radius=2.2, col=col_clut, seed=22, embed=0.04,
    )
    tmpl_peb = create_mesh_ellipsoid("TmplSandPebble", (0.14, 0.12, 0.08), subdiv=1, loc=(0, 0, -50), mat=mat_sandstone, col=col_clut)
    scatter_micro_clutter(
        "CafeWallPebbles", [tmpl_peb], cafe_floor,
        cluster_centers=[(-4.1, 1.5), (-3.8, 4.4), (3.9, 2.2), (3.8, 4.2)],
        per_cluster=8, cluster_radius=0.85, path_exclusion_fn=lambda x, y: abs(x) < 2.2, col=col_clut, seed=23, embed=0.01,
    )

    # Match-Cut Hero Prop: Glowing Rainbow Opal tossed by Jack toward lens (@ 838..862)!
    toss_opal = create_mesh_ellipsoid("HeroTossedOpal", (0.16, 0.14, 0.18), subdiv=1, loc=(0.65, 1.1, cafe_floor_z + 1.35), mat=mat_opal_c, col=col_hero)
    toss_opal.scale = (0.01, 0.01, 0.01); toss_opal.keyframe_insert("scale", frame=834)
    toss_opal.location = (0.65, 1.0, cafe_floor_z + 1.45); toss_opal.scale = (1.0, 1.0, 1.0)
    toss_opal.keyframe_insert("location", frame=838); toss_opal.keyframe_insert("scale", frame=838)
    toss_opal.location = (0.50, -1.6, -2.5); toss_opal.rotation_euler = (4.2, 6.0, 2.8); toss_opal.scale = (2.6, 2.6, 2.6)
    toss_opal.keyframe_insert("location", frame=862); toss_opal.keyframe_insert("rotation_euler", frame=862); toss_opal.keyframe_insert("scale", frame=862)

    # 5) GREASE PENCIL LINE ART MODIFIER
    setup_grease_pencil_line_art(scene, col_hero, col_ctx, hero_thickness=12, ctx_thickness=6)

    # 6) CONTINUOUS 3D CAMERA RIG
    cam_obj, _ = build_animated_camera(scene, CAMERA_KEYFRAMES, START_F, END_F)

    # 7) 2.5D HYBRID PYTHON CHARACTERS (ZERO CLIPPING — Raka clear front-left, Jack behind counter!)
    lipsync = load_vo_lipsync(fps=30)

    def raka_state(f: int):
        t = f / 30.0
        mo = lipsync[f] if f < len(lipsync) else 0.0
        if f < 775:
            return {"pos": (-1.30, -0.35, cafe_floor_z), "facing_yaw": 26.0, "animation": "free", "torso_lean_deg": 4.0, "sweat_drop": True, "eyes": "starry", "mouth_open": mo, "right_hand_target": (76, 206, 36), "left_hand_target": (-44, 265, 28)}
        return {"pos": (-1.25, -0.30, cafe_floor_z), "facing_yaw": 30.0, "animation": "free", "pelvis_y": math.sin(t * 2.8) * 3.0, "head_tilt_deg": -4.5, "sweat_drop": False, "eyes": "happy", "mouth_open": mo, "right_hand_target": (66, 232, 42), "left_hand_target": (-48, 280, 24)}

    def jack_state(f: int):
        t = f / 30.0
        if f < 832:
            slide = min(1.0, max(0.0, (f - 770) / 32.0))
            return {"pos": (0.55, 1.62, cafe_floor_z), "facing_yaw": -18.0, "animation": "free", "pelvis_y": math.sin(t * 2.5) * 2.5, "right_hand_target": (74 - slide * 44, 238, 42), "left_hand_target": (-46, 282, 24), "eyes": "happy"}
        u = min(1.0, (f - 832) / 22.0)
        return {"pos": (0.55, 1.62, cafe_floor_z), "facing_yaw": -10.0, "animation": "free", "pelvis_y": -u * 8.0, "head_tilt_deg": -10.0 * u, "right_hand_target": (84, 224 - u * 62, 40), "left_hand_target": (-48, 282, 24), "eyes": "happy"}

    frames = list(frames_for_sprites) if frames_for_sprites is not None else list(range(START_F, END_F + 1))
    raka_dir = render_character_frames_for_scene(SCENE_NAME, "raka", RakaCharacter, frames, CAMERA_KEYFRAMES, raka_state)
    jack_dir = render_character_frames_for_scene(SCENE_NAME, "jack", JackCharacter, frames, CAMERA_KEYFRAMES, jack_state)

    raka_obj, raka_tex = create_character_billboard_in_blender("Raka", raka_dir, START_F, END_F, cam_obj, raka_state, height_m=1.74, tint_hex="#FFE2B4", tint_strength=0.10, col=col_chars, single_frame_override=single_frame_override)
    jack_obj, jack_tex = create_character_billboard_in_blender("Jack", jack_dir, START_F, END_F, cam_obj, jack_state, height_m=1.80, tint_hex="#FFE2B4", tint_strength=0.10, col=col_chars, single_frame_override=single_frame_override)

    return scene, {"raka": (raka_obj, raka_tex, raka_dir), "jack": (jack_obj, jack_tex, jack_dir)}
