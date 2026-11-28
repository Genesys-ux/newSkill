"""
scene_02_coober.py — Location 2: Coober Pedy, South Australia (2-Layer Surface & Underground Dugout Cutaway)
Frames 512..862 (17.07s .. 28.73s @ 30fps)
Real References: Scorching red outback earth + white spoil mounds + tall white PVC air vents +
yellow mine warning sign + rusty opal drill rig + 45C exploding 3D thermometer; cutaway cross-section
into arched vaulted sandstone dugout cafe with tunneling grooves, warm tungsten cage lamps,
chrome espresso machine, glowing neon opal showcase, vintage leather sofa & Jack tossing neon opal!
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
    animate_popup, animate_assembly, animate_procedural_wave,
    build_animated_camera,
)
from char_bridge import (
    load_vo_lipsync, render_character_frames_for_scene, create_character_billboard_in_blender,
)
from raka_character import RakaCharacter
from jack_character import JackCharacter


SCENE_NAME = "scene_02_coober"
START_F = SCENES[SCENE_NAME]["start"]   # 512
END_F = SCENES[SCENE_NAME]["end"]       # 862

# 5+ Dynamic Camera Movements: Red Dust -> 45C Thermometer Zoom -> Desert Wide -> Dramatic Vertical Cutaway Dive -> Opal Bar Arc!
CAMERA_KEYFRAMES = [
    # 512..542: Burst out of swirling red desert dust onto scorching Australian outback surface
    (512, (0.2, -4.8, 2.2),    (0.0,  0.5, 1.8),  28.0, "snap"),
    # 542..598: Snappy emphasis zoom onto 3D Thermometer exploding at 45°C!
    (592, (-1.1, -4.2, 2.55),  (-1.8, 0.2, 2.25), 34.0, "overshoot"),
    # 592..682: Pull back revealing vast barren red desert, white PVC vents, warning sign & opal drill rig
    (680, (3.4, -10.5, 3.8),   (0.2,  1.2, 1.2),  24.0, "expo"),
    # 680..748: DRAMATIC VERTICAL DIVE-SHOT plunging through red earth cross-section cutaway into cool cave cafe!
    (746, (0.4, -7.8, -3.4),   (0.0,  0.2, -3.8), 26.0, "expo"),
    # 746..825: Warm tracking push-in & arc around Jack's timber bar counter, espresso machine & glowing opals
    (825, (-1.8, -4.6, -3.55), (0.1,  0.6, -3.7), 29.0, "overshoot"),
    # 825..862: Whip-push upward following Jack's glowing neon rainbow opal tossed into the lens!
    (862, (0.45, -2.5, -2.55), (0.65, 0.2, -2.4), 34.0, "snap"),
]


def build_scene(width=720, height=1280, samples=12, frames_for_sprites=None, single_frame_override=None):
    scene = reset_scene()
    configure_render(scene, width=width, height=height, fps=30, samples=samples, start_frame=START_F, end_frame=END_F)

    col_env = ensure_collection("01_Environment")
    col_hero = ensure_collection("02_HeroProps")
    col_ctx = ensure_collection("03_ContextProps")
    col_clut = ensure_collection("04_MicroClutter")
    col_fx = ensure_collection("05_FX_Living")
    col_chars = ensure_collection("06_Characters")

    # Harsh scorching orange desert noon sky + bright blazing sun!
    setup_painterly_world(
        scene,
        zenith_hex="#C65D28",
        mid_hex="#E8924C",
        horizon_hex="#FFE2A8",
        cloud_hex="#FFF3D6",
        sun_hex="#FFF0BA",
        sun_energy=5.2,
        sun_rot_deg=(62, -16, 28),
        fill_hex="#D68E68",
        fill_energy=0.95,
        fog_density=0.004,
        fog_hex="#E8A26A",
    )

    # Materials (Layered sandstone grooves, red iron-oxide earth, rusty mining iron, chrome, warm tungsten, neon opal!)
    mat_red_earth = make_toon_material("RedOutbackEarth", "#C6542D", tex_type="stone", tex_scale=5.5, tex_contrast=0.26, shadow_factor=0.38, shadow_blue=0.18)
    mat_spoil = make_toon_material("WhiteSpoilMound", "#E2CBB2", tex_type="sandstone", tex_scale=5.0, tex_contrast=0.22)
    mat_sandstone = make_toon_material("DugoutSandstone", "#C98556", tex_type="sandstone", tex_scale=6.5, tex_contrast=0.30, shadow_factor=0.32, shadow_blue=0.22)
    mat_slab_cut = make_toon_material("CutawayStrata", "#8A3A20", tex_type="sandstone", tex_scale=4.0, tex_contrast=0.32)
    mat_cave_floor = make_toon_material("CafeTimberFloor", "#6F4A32", tex_type="wood", tex_scale=6.0)
    mat_pvc = make_toon_material("WhiteVentPVC", "#EDF0F2", tex_type="metal", tex_scale=4.0)
    mat_rust = make_toon_material("RustyMinerMetal", "#7E4129", tex_type="metal", tex_scale=7.0, tex_contrast=0.32)
    mat_warn = make_toon_material("MineWarnYellow", "#F4C21D", tex_type="painted", tex_scale=4.0)
    mat_thermo_r = make_toon_material("ThermoRedGlow", "#FF2E22", emit_strength=2.8)
    mat_chrome = make_toon_material("EspressoChrome", "#D2DDE8", tex_type="metal", tex_scale=5.0, highlight_boost=0.35)
    mat_leather = make_toon_material("VintageLeather", "#6E3524", tex_type="painted", tex_scale=6.0)
    mat_tungsten = make_toon_material("WarmTungstenBulb", "#FFC466", emit_strength=4.5)
    mat_opal_c = make_toon_material("NeonOpalCyan", "#28F5D4", emit_strength=3.8)
    mat_opal_m = make_toon_material("NeonOpalViolet", "#A855F7", emit_strength=3.5)
    mat_shrub = make_toon_material("DrySpinifex", "#9A8248", tex_type="foliage", tex_scale=7.0)
    mat_glass = make_toon_material("IcedCoffeeGlass", "#B8E8FA", emit_strength=0.4, alpha=0.55)

    # 1) 2-LAYER CUTAWAY ENVIRONMENT (Surface Z = 0.0m, Underground Cafe Floor Z = -5.4m!)
    cafe_floor_z = -5.4

    # Surface red outback terrain (behind Y = -0.8 so the cutaway front slab is crisp!)
    surf = create_displaced_terrain(
        "OutbackSurface", 90.0, 56.0, subdiv=36,
        height_fn=lambda x, y: math.sin(x * 0.25) * 0.22 + math.cos(y * 0.3) * 0.18 + (1.2 if (abs(x) > 12 and y > 10) else 0.0),
        mat=mat_red_earth, col=col_env,
    )
    surf.location = (0.0, 26.8, 0.0)

    # Clean 3D Cutaway Earth Crust Frame (Left, Right, Roof Slab, Floor Slab — open front facing -Y camera!)
    create_mesh_box("CutawayTopSlab", (18.0, 7.6, 1.45), loc=(0.0, 2.6, -1.45), mat=mat_slab_cut, col=col_env, bevel=0.06, outline_tier="hero")
    create_mesh_box("CutawayLeftWall", (4.5, 7.6, 5.6), loc=(-6.75, 2.6, cafe_floor_z - 0.1), mat=mat_sandstone, col=col_env, bevel=0.08, outline_tier="context")
    create_mesh_box("CutawayRightWall", (4.5, 7.6, 5.6), loc=(6.75, 2.6, cafe_floor_z - 0.1), mat=mat_sandstone, col=col_env, bevel=0.08, outline_tier="context")
    create_mesh_box("CutawayBackWall", (10.2, 1.2, 5.6), loc=(0.0, 5.8, cafe_floor_z - 0.1), mat=mat_sandstone, col=col_env, bevel=0.08, outline_tier="context")
    cafe_floor = create_mesh_box("CafeFloor", (10.0, 7.6, 0.35), loc=(0.0, 2.4, cafe_floor_z - 0.35), mat=mat_cave_floor, col=col_env, bevel=0.04, outline_tier="hero")

    # Carved Arched Sandstone Vault Ribs inside underground dugout cave!
    for y_rib in (-0.4, 1.6, 3.6):
        create_mesh_box(f"VaultArchL_{y_rib}", (1.4, 0.85, 1.15), loc=(-3.85, y_rib, -2.55), rot=(0, math.radians(32), 0), mat=mat_sandstone, col=col_env, bevel=0.1, outline_tier="context")
        create_mesh_box(f"VaultArchR_{y_rib}", (1.4, 0.85, 1.15), loc=(3.85, y_rib, -2.55), rot=(0, math.radians(-32), 0), mat=mat_sandstone, col=col_env, bevel=0.1, outline_tier="context")

    # Warm Tungsten Underground Point Lights (extreme cozy contrast against harsh outdoor desert sun!)
    for idx, lx in enumerate((-2.2, 0.2, 2.4)):
        ld = bpy.data.lights.new(f"TungstenCafeLight_{idx}", type="POINT")
        ld.energy = 260.0
        ld.color = (1.0, 0.72, 0.34)
        ld.shadow_soft_size = 0.45
        lo = bpy.data.objects.new(f"TungstenCafeLight_{idx}", ld)
        lo.location = (lx, 1.4, -2.35)
        col_fx.objects.link(lo)
        # Hanging industrial wire cage pendant lamp
        create_mesh_cylinder(f"LampCord_{idx}", 0.025, 0.9, segments=6, loc=(lx, 1.4, -2.35), mat=mat_rust, col=col_ctx, outline_tier="none")
        create_mesh_cylinder(f"LampShade_{idx}", 0.26, 0.22, segments=10, loc=(lx, 1.4, -2.42), mat=mat_rust, col=col_ctx, outline_tier="context", radius_top=0.10)
        create_mesh_cylinder(f"LampBulb_{idx}", 0.09, 0.14, segments=8, loc=(lx, 1.4, -2.55), mat=mat_tungsten, col=col_ctx, outline_tier="none")

    # 2) SURFACE HERO PROPS (10%): Exploding 45°C 3D Thermometer + Yellow Mine Warning Sign + Rusty Opal Drill Rig!
    # 3D Thermometer pulsing/exploding at 45°C!
    thermo_grp = bpy.data.objects.new("Thermometer45C", None)
    thermo_grp.location = (-1.9, 0.3, 0.2)
    col_hero.objects.link(thermo_grp)
    t_body = create_mesh_box("ThermoBody", (0.58, 0.24, 2.75), loc=(0, 0, 0), mat=mat_pvc, col=col_hero, bevel=0.12, outline_tier="hero")
    t_body.parent = thermo_grp
    t_bulb = create_mesh_cylinder("ThermoBulb", 0.38, 0.36, segments=12, loc=(0, -0.05, 0.15), mat=mat_thermo_r, col=col_hero, outline_tier="hero")
    t_bulb.parent = thermo_grp
    t_merc = create_mesh_cylinder("ThermoMercury", 0.11, 2.25, segments=10, loc=(0, -0.11, 0.35), mat=mat_thermo_r, col=col_hero, outline_tier="none")
    t_merc.parent = thermo_grp
    # 45°C extruded 3D text pop!
    fc = bpy.data.curves.new(type="FONT", name="Font45C")
    fc.body = "45°C!"
    fc.align_x = "CENTER"
    fc.extrude = 0.05
    fc.size = 0.62
    t45 = bpy.data.objects.new("Text45C", fc)
    t45.location = (0, -0.18, 2.95)
    t45.rotation_euler = (math.radians(90), 0, 0)
    t45.data.materials.append(mat_thermo_r)
    col_hero.objects.link(t45)
    t45.parent = thermo_grp
    animate_popup(thermo_grp, start_f=CUES["derajat_45"] - 14, dur_f=14, drop_z=1.8)
    # Pulse mercury & 45C explosion right on "45"!
    for f, sc in [(560, 1.0), (572, 1.24), (582, 0.96), (592, 1.08), (605, 1.0)]:
        t45.scale = (sc, sc, sc)
        t45.keyframe_insert("scale", frame=f)

    # Authentic Yellow Australian Warning Sign ("AWAS LUBANG TAMBANG")
    create_mesh_cylinder("WarnPost", 0.06, 1.9, segments=8, loc=(1.8, -0.1, 0.0), mat=mat_rust, col=col_hero, outline_tier="hero")
    create_mesh_box("WarnPlate", (1.25, 0.08, 0.85), loc=(1.8, -0.14, 1.25), rot=(0, 0, math.radians(-10)), mat=mat_warn, col=col_hero, bevel=0.03, outline_tier="hero")

    # Rusty Corrugated Opal Mining Blower/Drill Rig (Dynamic Reveal: Build-up/Assembly @ 655!)
    rig_parts = [
        create_mesh_box("RigChassis", (2.1, 1.2, 0.65), loc=(2.6, 3.2, 0.35), mat=mat_rust, col=col_hero, bevel=0.05, outline_tier="hero"),
        create_mesh_cylinder("RigBlowerDrum", 0.58, 1.4, segments=12, loc=(2.2, 3.2, 1.0), rot=(0, math.radians(90), 0), mat=mat_rust, col=col_hero, outline_tier="hero"),
        create_mesh_cylinder("RigDrillTower", 0.14, 3.2, segments=8, loc=(3.2, 3.2, 0.35), mat=mat_rust, col=col_hero, outline_tier="hero"),
        create_mesh_cylinder("RigSuctionPipe", 0.18, 2.4, segments=10, loc=(1.4, 3.2, 0.95), rot=(0, math.radians(-35), 0), mat=mat_pvc, col=col_hero, outline_tier="hero"),
    ]
    animate_assembly(rig_parts, start_f=CUES["gurun_merah"] - 14, dur_f=22, stagger_f=3)

    # Surface Storytelling Props: Iconic Real White PVC Air Vents sticking out of spoil mounds!
    for idx, (vx, vy, vh) in enumerate([(-3.6, 2.8, 2.1), (-0.4, 4.4, 2.4), (0.6, 1.6, 1.85), (4.2, 1.2, 2.2)]):
        create_mesh_cylinder(f"SpoilMound_{idx}", 1.15, 0.72, segments=10, loc=(vx, vy, -0.1), mat=mat_spoil, col=col_ctx, outline_tier="context", radius_top=0.35)
        create_mesh_cylinder(f"AirVentPipe_{idx}", 0.16, vh, segments=10, loc=(vx, vy, 0.2), mat=mat_pvc, col=col_ctx, outline_tier="context")
        create_mesh_cylinder(f"AirVentCap_{idx}", 0.25, 0.14, segments=10, loc=(vx, vy, 0.2 + vh), mat=mat_pvc, col=col_ctx, outline_tier="context", radius_top=0.08)

    # 3) UNDERGROUND CAFE HERO & STORYTELLING PROPS (Z = -5.4m)!
    # Rough timber barista counter (placed at Y = 0.85 so Jack stands cleanly behind it at Y = 1.6!)
    create_mesh_box("BarCounterBase", (3.8, 0.85, 1.05), loc=(0.4, 0.95, cafe_floor_z), mat=mat_cave_floor, col=col_hero, bevel=0.05, outline_tier="hero")
    create_mesh_box("BarCounterTop", (4.0, 1.02, 0.14), loc=(0.4, 0.95, cafe_floor_z + 1.05), mat=mat_sandstone, col=col_hero, bevel=0.03, outline_tier="hero")

    # Chrome Espresso Machine (Dynamic Reveal: Build-up/Assembly @ frame 752!)
    esp_z = cafe_floor_z + 1.19
    esp_parts = [
        create_mesh_box("EspressoBase", (0.78, 0.52, 0.56), loc=(1.55, 0.95, esp_z), mat=mat_chrome, col=col_hero, bevel=0.04, outline_tier="hero"),
        create_mesh_box("EspressoHead", (0.72, 0.32, 0.20), loc=(1.55, 0.82, esp_z + 0.44), mat=mat_rust, col=col_hero, bevel=0.03, outline_tier="hero"),
        create_mesh_cylinder("EspressoSteamWand", 0.03, 0.35, segments=8, loc=(1.25, 0.72, esp_z + 0.12), mat=mat_chrome, col=col_hero, outline_tier="context"),
    ]
    animate_assembly(esp_parts, start_f=CUES["rumah_kafe"] - 10, dur_f=18, stagger_f=2)

    # Frosty Iced Coffee Glass sliding across bar counter from Jack to Raka (@ frames 775..810)!
    iced_cup = create_mesh_cylinder("IcedCoffeeCup", 0.09, 0.24, segments=10, loc=(0.65, 0.88, esp_z), mat=mat_glass, col=col_hero, outline_tier="hero", radius_top=0.11)
    iced_cup.keyframe_insert("location", frame=770)
    iced_cup.location.x = -0.35
    iced_cup.keyframe_insert("location", frame=806)

    # Glass Showcase Shelf full of Glowing Neon Blue-Green Opals (Pop-up @ frame 804!)
    create_mesh_box("OpalShelfFrame", (2.4, 0.48, 2.1), loc=(2.4, 4.6, cafe_floor_z), mat=mat_cave_floor, col=col_ctx, bevel=0.04, outline_tier="context")
    opal_gems = []
    for i in range(8):
        ox = 1.65 + (i % 4) * 0.48
        oz = cafe_floor_z + 0.72 + (i // 4) * 0.75
        gem = create_mesh_box(
            f"OpalSample_{i:02d}", (0.20, 0.18, 0.22), loc=(ox, 4.42, oz),
            rot=(0.3 * i, 0.4 * i, 0.5 * i),
            mat=mat_opal_c if i % 2 == 0 else mat_opal_m, col=col_hero, bevel=0.05, outline_tier="none",
        )
        opal_gems.append(gem)
    animate_procedural_wave(opal_gems, start_f=CUES["tambang_opal"] - 14, stagger_f=2, dur_f=12, drop_z=0.45)

    # Cafe Storytelling Clusters: Vintage Leather Sofa + Coffee Table + Mining Posters + Bar Stools
    create_mesh_box("VintageSofaSeat", (2.1, 0.95, 0.55), loc=(-2.9, 3.2, cafe_floor_z), rot=(0, 0, math.radians(24)), mat=mat_leather, col=col_ctx, bevel=0.12, outline_tier="context")
    create_mesh_box("VintageSofaBack", (2.1, 0.32, 0.95), loc=(-3.15, 3.55, cafe_floor_z + 0.25), rot=(0, 0, math.radians(24)), mat=mat_leather, col=col_ctx, bevel=0.10, outline_tier="context")
    create_mesh_box("CrateCoffeeTable", (0.95, 0.65, 0.45), loc=(-2.4, 2.05, cafe_floor_z), rot=(0, 0, math.radians(15)), mat=mat_cave_floor, col=col_ctx, bevel=0.04, outline_tier="context")
    for sx in (-0.7, 0.2, 1.1):
        create_mesh_cylinder(f"BarStool_{sx}", 0.22, 0.72, segments=10, loc=(sx, 0.15, cafe_floor_z), mat=mat_leather, col=col_ctx, outline_tier="context", radius_top=0.25)
    # Framed Mining History Posters on Back Sandstone Wall
    create_mesh_box("MinePoster1", (1.05, 0.08, 1.35), loc=(-1.2, 5.15, cafe_floor_z + 1.8), mat=mat_warn, col=col_ctx, bevel=0.02, outline_tier="context")
    create_mesh_box("MinePoster2", (0.95, 0.08, 1.2), loc=(0.1, 5.15, cafe_floor_z + 1.9), mat=mat_spoil, col=col_ctx, bevel=0.02, outline_tier="context")

    # 4) LAYER 3 MICRO CLUTTER (60%) & LIVING BUSY ENVIRONMENT!
    tmpl_stone = create_mesh_box("TmplOutbackRock", (0.35, 0.30, 0.20), loc=(0, 0, -50), mat=mat_red_earth, col=col_clut, bevel=0.08, outline_tier="clutter")
    tmpl_bush = create_mesh_box("TmplOutbackBush", (0.42, 0.42, 0.34), loc=(0, 0, -50), mat=mat_shrub, col=col_clut, bevel=0.14, outline_tier="clutter")
    scatter_micro_clutter(
        "DesertClutter", [tmpl_stone, tmpl_bush], surf,
        cluster_centers=[(-4.5, 1.8), (-2.0, 4.5), (3.8, 4.5), (5.5, 1.5), (-5.5, 6.2)],
        per_cluster=8, cluster_radius=2.2, col=col_clut, seed=22, embed=0.04,
    )
    # Cafe sandstone wall base pebbles
    tmpl_peb = create_mesh_box("TmplSandPebble", (0.18, 0.16, 0.10), loc=(0, 0, -50), mat=mat_sandstone, col=col_clut, bevel=0.04, outline_tier="none")
    scatter_micro_clutter(
        "CafeWallPebbles", [tmpl_peb], cafe_floor,
        cluster_centers=[(-4.1, 1.5), (-3.8, 4.4), (3.9, 2.2), (3.8, 4.2)],
        per_cluster=7, cluster_radius=0.9, path_exclusion_fn=lambda x, y: abs(x) < 1.6, col=col_clut, seed=23, embed=0.01,
    )

    # Living Background Cafe Patrons chatting on vintage sofa!
    mat_pat = make_toon_material("CafePatronMat", "#4D6D7A", tex_type="fabric")
    patron = create_mesh_cylinder("CafePatronNPC", 0.25, 1.35, segments=10, loc=(-2.8, 3.0, cafe_floor_z + 0.35), mat=mat_pat, col=col_fx, outline_tier="clutter")
    for f in (START_F, 760, 820, END_F):
        patron.rotation_euler = (0, math.sin(f * 0.08) * 0.08, 0)
        patron.keyframe_insert("rotation_euler", frame=f)

    # Match-Cut Hero Prop: Glowing Rainbow Opal tossed upward by Jack into camera lens (@ 838..862)!
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=0.16, location=(0.85, 1.1, cafe_floor_z + 1.35))
    toss_opal = bpy.context.active_object
    toss_opal.name = "HeroTossedOpal"
    toss_opal.data.materials.append(mat_opal_c)
    bpy.context.scene.collection.objects.unlink(toss_opal)
    col_hero.objects.link(toss_opal)
    toss_opal.scale = (0.01, 0.01, 0.01)
    toss_opal.keyframe_insert("scale", frame=834)
    toss_opal.location = (0.85, 1.0, cafe_floor_z + 1.4)
    toss_opal.scale = (1.0, 1.0, 1.0)
    toss_opal.keyframe_insert("location", frame=838)
    toss_opal.keyframe_insert("scale", frame=838)
    toss_opal.location = (0.50, -1.5, -2.5)
    toss_opal.rotation_euler = (4.5, 6.2, 3.0)
    toss_opal.scale = (3.4, 3.4, 3.4)
    toss_opal.keyframe_insert("location", frame=862)
    toss_opal.keyframe_insert("rotation_euler", frame=862)
    toss_opal.keyframe_insert("scale", frame=862)

    # 5) CONTINUOUS 3D CAMERA RIG
    cam_obj, _ = build_animated_camera(scene, CAMERA_KEYFRAMES, START_F, END_F)

    # 6) 2.5D HYBRID PYTHON CHARACTERS (Raka & Jack inside Underground Cafe!)
    lipsync = load_vo_lipsync(fps=30)

    def raka_state(f: int):
        t = f / 30.0
        mo = lipsync[f] if f < len(lipsync) else 0.0
        if f < 775:
            # Entering cool cave, wiping desert sweat, eyes amazed!
            return {"pos": (-0.95, 0.25, cafe_floor_z), "facing_yaw": 24.0, "animation": "free", "torso_lean_deg": 4.0, "sweat_drop": True, "eyes": "starry", "mouth_open": mo, "right_hand_target": (76, 206, 36), "left_hand_target": (-44, 265, 28)}
        else:
            # Sighing happily holding iced coffee & admiring sandstone cave walls!
            return {"pos": (-0.85, 0.25, cafe_floor_z), "facing_yaw": 28.0, "animation": "free", "pelvis_y": math.sin(t * 2.8) * 3.0, "head_tilt_deg": -5.0, "sweat_drop": False, "eyes": "happy", "mouth_open": mo, "right_hand_target": (62, 232, 42), "left_hand_target": (-48, 280, 24)}

    def jack_state(f: int):
        t = f / 30.0
        if f < 832:
            # Relaxed hearty barista behind counter sliding iced coffee to Raka!
            slide = min(1.0, max(0.0, (f - 770) / 32.0))
            return {"pos": (0.75, 1.65, cafe_floor_z), "facing_yaw": -15.0, "animation": "free", "hide_hat": False, "pelvis_y": math.sin(t * 2.5) * 2.5, "right_hand_target": (72 - slide * 42, 238, 42), "left_hand_target": (-46, 282, 24), "eyes": "happy"}
        else:
            # Tossing glowing rainbow opal high into the air!
            u = min(1.0, (f - 832) / 22.0)
            return {"pos": (0.75, 1.65, cafe_floor_z), "facing_yaw": -8.0, "animation": "free", "pelvis_y": -u * 8.0, "head_tilt_deg": -10.0 * u, "right_hand_target": (82, 224 - u * 62, 40), "left_hand_target": (-48, 282, 24), "eyes": "happy"}

    frames = list(frames_for_sprites) if frames_for_sprites is not None else list(range(START_F, END_F + 1))
    raka_dir = render_character_frames_for_scene(SCENE_NAME, "raka", RakaCharacter, frames, CAMERA_KEYFRAMES, raka_state)
    jack_dir = render_character_frames_for_scene(SCENE_NAME, "jack", JackCharacter, frames, CAMERA_KEYFRAMES, jack_state)

    raka_obj, raka_tex = create_character_billboard_in_blender("Raka", raka_dir, START_F, END_F, cam_obj, raka_state, height_m=1.74, tint_hex="#FFE0B0", tint_strength=0.14, col=col_chars, single_frame_override=single_frame_override)
    jack_obj, jack_tex = create_character_billboard_in_blender("Jack", jack_dir, START_F, END_F, cam_obj, jack_state, height_m=1.80, tint_hex="#FFE0B0", tint_strength=0.14, col=col_chars, single_frame_override=single_frame_override)

    return scene, {"raka": (raka_obj, raka_tex, raka_dir), "jack": (jack_obj, jack_tex, jack_dir)}
