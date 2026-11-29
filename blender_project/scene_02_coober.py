"""
scene_02_coober.py (v4 Real GLB Asset Integration) — Coober Pedy, Australia Selatan
Frames 512..862 (17.07s .. 28.73s @ 30fps)
Real GLB Catalog Assets Integrated (apply_cel_shade=True):
  - `pickup_truck`: Dusty outback opal miner pickup truck parked on red desert surface!
  - `dead_tree`, `dead_tree_2`, `dead_tree_3`: Instanced arid Australian dead trees snapped onto desert dunes!
  - `rock_medium`, `rock_medium_2`, `rock_medium_3`: Instanced terracotta red outback boulders & canyon outcrops!
  - `pebble_round`, `pebble_square`, `grass_wispy`, `tall_grass`: Instanced spinifex grass & stone micro-clutter on desert & cave edges!
  - `cone`, `box`, `power_box`, `rock_band_poster`: Safety cones near open mine shafts, wooden crates, generator & vintage dugout wall poster!
  - Keeps verified INTERACTION #1 (`CHILD_OF` constraints on Frosty Iced Coffee Glass sliding from Jack -> Raka) + deep bedrock floor closure!
"""

import math
import random
import bpy
import bmesh
from mathutils import Matrix, Vector

from timeline import SCENES, CUES, ease_out_expo
from style_engine import (
    reset_scene, configure_render, ensure_collection, make_toon_material,
    setup_painterly_world, setup_grease_pencil_line_art,
    create_mesh_box, create_mesh_cylinder, create_mesh_ellipsoid, create_displaced_terrain,
    make_safe_3d_plaque, set_visibility_window, add_chunky_bevel, _hex_to_rgba,
    animate_popup, animate_assembly, animate_procedural_wave,
    build_animated_camera,
)
from asset_loader import import_asset, scatter_asset_instances
from signage_presets import build_sd_3d_sign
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
    (742, (-0.1, -6.2, -3.45), (0.0,  0.85, -3.72), 26.0, "expo"),
    (792, (-0.35, -3.95, -3.55), (0.05, 1.05, -3.92), 29.0, "expo"),
    (826, (-0.55, -3.65, -3.52), (-0.05, 1.05, -3.88), 30.0, "overshoot"),
    (862, (0.45, -2.5, -2.55), (0.65, 0.3, -2.4), 32.0, "snap"),
]


def _build_vaulted_cave_shell(name, floor_z, mat_wall, col):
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


def _hide_reversible(obj):
    """Hide legacy object & descendants reversibly without deleting (Aturan Keras #4)."""
    if obj is None:
        return
    for t in [obj] + list(obj.children_recursive):
        t.hide_render = True
        t.hide_viewport = True
        if t.animation_data and t.animation_data.action:
            for fc in list(t.animation_data.action.fcurves):
                if fc.data_path in ("hide_render", "hide_viewport"):
                    t.animation_data.action.fcurves.remove(fc)


def _make_sd_coober_floor_material(name="SD_CooberStoneFloorMat"):
    """
    Butir 2 (Putaran 2) — Calm Compacted Desert Sandstone / Large Matte Stone Flagstone Floor:
      - ONE unified muted sandstone-earth base (#5E402E) with subtle +/-8% value variation, soft stains & hairline cracks
      - Large calm square flagstones (~0.95m x 0.95m, ZERO perspective zebra banding!) with thin shallow dark seams (< 30% old width)
      - Low bump (0.08), low specular (0.07, Coat=0.0), matte roughness (0.84..0.95) -> ZERO hotspots (p99 < 0.92, max < 0.97)!
      - Strong grounded AO (1.35m) beneath counter plinth, stools, rug edge & character boots!
    """
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    tc = nt.nodes.new("ShaderNodeTexCoord")

    # Calm large matte sandstone flagstones (~0.95m x 0.95m, thin subtle 0.008 mortar seam -> ZERO directional stripes!)
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (1.05, 1.05, 1.0)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])

    brick = nt.nodes.new("ShaderNodeTexBrick")
    brick.offset = 0.5
    brick.inputs["Scale"].default_value = 1.0
    brick.inputs["Mortar Size"].default_value = 0.008
    brick.inputs["Mortar Smooth"].default_value = 0.25
    brick.inputs["Brick Width"].default_value = 1.0
    brick.inputs["Row Height"].default_value = 0.92
    # Narrow +/-8% value range around calm compacted desert sandstone earth
    brick.inputs["Color1"].default_value = _hex_to_rgba("#624331")
    brick.inputs["Color2"].default_value = _hex_to_rgba("#553929")
    brick.inputs["Mortar"].default_value = _hex_to_rgba("#382419")
    nt.links.new(mp.outputs["Vector"], brick.inputs["Vector"])

    # Gentle organic dusty stain variation (+/-8%) + subtle micro sand grit + faint hairline cracks
    n_stain = nt.nodes.new("ShaderNodeTexNoise")
    n_stain.inputs["Scale"].default_value = 0.48; n_stain.inputs["Detail"].default_value = 3.5; n_stain.inputs["Distortion"].default_value = 0.20
    nt.links.new(tc.outputs["Object"], n_stain.inputs["Vector"])

    n_mic = nt.nodes.new("ShaderNodeTexNoise")
    n_mic.inputs["Scale"].default_value = 6.5; n_mic.inputs["Detail"].default_value = 3.0
    nt.links.new(tc.outputs["Object"], n_mic.inputs["Vector"])

    vor_c = nt.nodes.new("ShaderNodeTexVoronoi")
    vor_c.feature = "DISTANCE_TO_EDGE"; vor_c.inputs["Scale"].default_value = 1.15
    nt.links.new(tc.outputs["Object"], vor_c.inputs["Vector"])
    crk_r = nt.nodes.new("ShaderNodeValToRGB")
    crk_r.color_ramp.elements[0].position = 0.00; crk_r.color_ramp.elements[0].color = (0.76, 0.72, 0.70, 1.0)
    crk_r.color_ramp.elements[1].position = 0.018; crk_r.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(vor_c.outputs["Distance"], crk_r.inputs["Fac"])

    st_r = nt.nodes.new("ShaderNodeValToRGB")
    st_r.color_ramp.elements[0].position = 0.20; st_r.color_ramp.elements[0].color = (0.91, 0.89, 0.88, 1.0)
    st_r.color_ramp.elements[1].position = 0.82; st_r.color_ramp.elements[1].color = (1.07, 1.05, 1.02, 1.0)
    nt.links.new(n_stain.outputs["Fac"], st_r.inputs["Fac"])

    m1 = nt.nodes.new("ShaderNodeMix"); m1.data_type = "RGBA"; m1.blend_type = "MULTIPLY"; m1.inputs["Factor"].default_value = 0.80
    nt.links.new(brick.outputs["Color"], m1.inputs[6]); nt.links.new(st_r.outputs["Color"], m1.inputs[7])
    m2 = nt.nodes.new("ShaderNodeMix"); m2.data_type = "RGBA"; m2.blend_type = "MULTIPLY"; m2.inputs["Factor"].default_value = 0.45
    nt.links.new(m1.outputs[2], m2.inputs[6]); nt.links.new(crk_r.outputs["Color"], m2.inputs[7])

    # Grounded contact AO under counter, stools, rug & characters (no crushed pure black!)
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 8; ao.inputs["Distance"].default_value = 1.35
    ao_r = nt.nodes.new("ShaderNodeValToRGB")
    ao_r.color_ramp.elements[0].position = 0.14; ao_r.color_ramp.elements[0].color = (0.28, 0.22, 0.20, 1.0)
    ao_r.color_ramp.elements[1].position = 0.88; ao_r.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(ao.outputs["AO"], ao_r.inputs["Fac"])

    mul_ao = nt.nodes.new("ShaderNodeMix"); mul_ao.data_type = "RGBA"; mul_ao.blend_type = "MULTIPLY"; mul_ao.inputs["Factor"].default_value = 0.65
    nt.links.new(m2.outputs[2], mul_ao.inputs[6]); nt.links.new(ao_r.outputs["Color"], mul_ao.inputs[7])

    # Very subtle shallow stone bump (0.08 -> calm quiet floor!)
    inv_m = nt.nodes.new("ShaderNodeMath"); inv_m.operation = "SUBTRACT"; inv_m.inputs[0].default_value = 1.0
    nt.links.new(brick.outputs["Fac"], inv_m.inputs[1])
    b_add = nt.nodes.new("ShaderNodeMath"); b_add.operation = "MULTIPLY_ADD"; b_add.inputs[1].default_value = 0.60
    nt.links.new(inv_m.outputs["Value"], b_add.inputs[0])
    b_mic = nt.nodes.new("ShaderNodeMath"); b_mic.operation = "MULTIPLY"; b_mic.inputs[1].default_value = 0.40
    nt.links.new(n_mic.outputs["Fac"], b_mic.inputs[0]); nt.links.new(b_mic.outputs["Value"], b_add.inputs[2])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.08
    bump.inputs["Distance"].default_value = 0.012
    nt.links.new(b_add.outputs["Value"], bump.inputs["Height"])

    # High matte roughness (0.84..0.95) & very low specular (0.07) -> ZERO overexposed floor hotspots!
    r_ramp = nt.nodes.new("ShaderNodeValToRGB")
    r_ramp.color_ramp.elements[0].position = 0.22; r_ramp.color_ramp.elements[0].color = (0.84, 0.84, 0.84, 1.0)
    r_ramp.color_ramp.elements[1].position = 0.82; r_ramp.color_ramp.elements[1].color = (0.95, 0.95, 0.95, 1.0)
    nt.links.new(n_stain.outputs["Fac"], r_ramp.inputs["Fac"])

    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Specular IOR Level"].default_value = 0.07
    bsdf.inputs["Coat Weight"].default_value = 0.0
    nt.links.new(mul_ao.outputs[2], bsdf.inputs["Base Color"])
    nt.links.new(r_ramp.outputs["Color"], bsdf.inputs["Roughness"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _make_sd_counter_wood_material(name="SD_CounterWoodTopMat", base_hex="#A86D42", dark_hex="#6E4124", satin_top=True):
    """
    Tugas 2 — Australian Red Gum Bar Counter Wood:
      - 1:18 stretched wood fibers (Wave + Noise) + micro pores (distance-faded anti-moire)
      - Satin varnished top sheen (`0.26..0.44`) vs matte distressed front panels (`0.56..0.76`)
      - Pale worn edge wear on upper front bevel (`Generated` top/front border + `Pointiness`)
      - Strong grounded AO right beneath sliding glass, espresso machine & mugs!
    """
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    tc = nt.nodes.new("ShaderNodeTexCoord")

    mp_gr = nt.nodes.new("ShaderNodeMapping")
    mp_gr.inputs["Scale"].default_value = (0.42, 7.6, 1.5)  # ~1:18 stretched along counter X!
    nt.links.new(tc.outputs["Object"], mp_gr.inputs["Vector"])

    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.wave_type = "BANDS"; wave.bands_direction = "Y"; wave.wave_profile = "SIN"
    wave.inputs["Scale"].default_value = 1.5; wave.inputs["Distortion"].default_value = 3.0; wave.inputs["Detail"].default_value = 3.0
    nt.links.new(mp_gr.outputs["Vector"], wave.inputs["Vector"])

    n_fib = nt.nodes.new("ShaderNodeTexNoise")
    n_fib.inputs["Scale"].default_value = 4.6; n_fib.inputs["Detail"].default_value = 4.0; n_fib.inputs["Roughness"].default_value = 0.52
    nt.links.new(mp_gr.outputs["Vector"], n_fib.inputs["Vector"])

    n_pore = nt.nodes.new("ShaderNodeTexNoise")
    n_pore.inputs["Scale"].default_value = 14.0; n_pore.inputs["Detail"].default_value = 3.0
    nt.links.new(mp_gr.outputs["Vector"], n_pore.inputs["Vector"])

    fib_m = nt.nodes.new("ShaderNodeMath"); fib_m.operation = "MULTIPLY_ADD"; fib_m.inputs[1].default_value = 0.52
    nt.links.new(wave.outputs["Fac"], fib_m.inputs[0])
    fn = nt.nodes.new("ShaderNodeMath"); fn.operation = "MULTIPLY"; fn.inputs[1].default_value = 0.48
    nt.links.new(n_fib.outputs["Fac"], fn.inputs[0])
    nt.links.new(fn.outputs["Value"], fib_m.inputs[2])

    w_ramp = nt.nodes.new("ShaderNodeValToRGB")
    w_ramp.color_ramp.elements[0].position = 0.20; w_ramp.color_ramp.elements[0].color = _hex_to_rgba(dark_hex)
    w_ramp.color_ramp.elements[1].position = 0.82; w_ramp.color_ramp.elements[1].color = _hex_to_rgba(base_hex)
    nt.links.new(fib_m.outputs["Value"], w_ramp.inputs["Fac"])

    # Worn pale edge wear on top bevel edge (Generated Y front/back & Z top + Pointiness!)
    sep_g = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep_g.inputs["Vector"])
    gy_c = nt.nodes.new("ShaderNodeMath"); gy_c.operation = "SUBTRACT"; gy_c.inputs[1].default_value = 0.5
    nt.links.new(sep_g.outputs["Y"], gy_c.inputs[0])
    gy_a = nt.nodes.new("ShaderNodeMath"); gy_a.operation = "ABSOLUTE"; nt.links.new(gy_c.outputs["Value"], gy_a.inputs[0])
    ew_y = nt.nodes.new("ShaderNodeMapRange"); ew_y.clamp = True; ew_y.inputs["From Min"].default_value = 0.40; ew_y.inputs["From Max"].default_value = 0.49
    nt.links.new(gy_a.outputs["Value"], ew_y.inputs["Value"])
    ew_z = nt.nodes.new("ShaderNodeMapRange"); ew_z.clamp = True; ew_z.inputs["From Min"].default_value = 0.72; ew_z.inputs["From Max"].default_value = 0.98
    nt.links.new(sep_g.outputs["Z"], ew_z.inputs["Value"])
    ew_top = nt.nodes.new("ShaderNodeMath"); ew_top.operation = "MULTIPLY"
    nt.links.new(ew_y.outputs["Result"], ew_top.inputs[0]); nt.links.new(ew_z.outputs["Result"], ew_top.inputs[1])
    ew_mod = nt.nodes.new("ShaderNodeMath"); ew_mod.operation = "MULTIPLY"
    nt.links.new(ew_top.outputs["Value"], ew_mod.inputs[0]); nt.links.new(n_fib.outputs["Fac"], ew_mod.inputs[1])
    ew_f = nt.nodes.new("ShaderNodeMath"); ew_f.operation = "MULTIPLY"; ew_f.inputs[1].default_value = 0.48 if satin_top else 0.25
    nt.links.new(ew_mod.outputs["Value"], ew_f.inputs[0])

    mix_ew = nt.nodes.new("ShaderNodeMix"); mix_ew.data_type = "RGBA"; mix_ew.blend_type = "SCREEN"
    mix_ew.inputs[7].default_value = _hex_to_rgba("#E4C39A")
    nt.links.new(ew_f.outputs["Value"], mix_ew.inputs["Factor"])
    nt.links.new(w_ramp.outputs["Color"], mix_ew.inputs[6])

    # AO contact shadow
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 8; ao.inputs["Distance"].default_value = 0.85
    ao_r = nt.nodes.new("ShaderNodeValToRGB")
    ao_r.color_ramp.elements[0].position = 0.16; ao_r.color_ramp.elements[0].color = (0.20, 0.14, 0.14, 1.0)
    ao_r.color_ramp.elements[1].position = 0.88; ao_r.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(ao.outputs["AO"], ao_r.inputs["Fac"])

    mul_ao = nt.nodes.new("ShaderNodeMix"); mul_ao.data_type = "RGBA"; mul_ao.blend_type = "MULTIPLY"; mul_ao.inputs["Factor"].default_value = 0.56
    nt.links.new(mix_ew.outputs[2], mul_ao.inputs[6]); nt.links.new(ao_r.outputs["Color"], mul_ao.inputs[7])

    # Wood fiber bump
    b_mix = nt.nodes.new("ShaderNodeMath"); b_mix.operation = "MULTIPLY_ADD"; b_mix.inputs[1].default_value = 0.70
    nt.links.new(fib_m.outputs["Value"], b_mix.inputs[0])
    bp = nt.nodes.new("ShaderNodeMath"); bp.operation = "MULTIPLY"; bp.inputs[1].default_value = 0.30
    nt.links.new(n_pore.outputs["Fac"], bp.inputs[0]); nt.links.new(bp.outputs["Value"], b_mix.inputs[2])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.18 if satin_top else 0.24
    bump.inputs["Distance"].default_value = 0.012
    nt.links.new(b_mix.outputs["Value"], bump.inputs["Height"])

    # Distinct Roughness: polished satin bartop (0.26..0.44) vs matte front slats (0.58..0.80)
    r_lo, r_hi = (0.26, 0.44) if satin_top else (0.58, 0.80)
    r_r = nt.nodes.new("ShaderNodeValToRGB")
    r_r.color_ramp.elements[0].position = 0.22; r_r.color_ramp.elements[0].color = (r_lo, r_lo, r_lo, 1.0)
    r_r.color_ramp.elements[1].position = 0.80; r_r.color_ramp.elements[1].color = (r_hi, r_hi, r_hi, 1.0)
    nt.links.new(fib_m.outputs["Value"], r_r.inputs["Fac"])

    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Specular IOR Level"].default_value = 0.58 if satin_top else 0.38
    bsdf.inputs["Coat Weight"].default_value = 0.32 if satin_top else 0.0
    bsdf.inputs["Coat Roughness"].default_value = 0.18
    nt.links.new(mul_ao.outputs[2], bsdf.inputs["Base Color"])
    nt.links.new(r_r.outputs["Color"], bsdf.inputs["Roughness"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _make_sd_metal_material(name="SD_WroughtIronMat", base_hex="#363B42", wear_hex="#7A828C", metallic=0.88, rough_lo=0.22, rough_hi=0.46):
    """Tugas 2 — Brushed Wrought Iron / Chrome / Copper with distinct metallic specular sheen & scuffed roughness!"""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    tc = nt.nodes.new("ShaderNodeTexCoord")

    n1 = nt.nodes.new("ShaderNodeTexNoise"); n1.inputs["Scale"].default_value = 4.2; n1.inputs["Detail"].default_value = 4.0
    nt.links.new(tc.outputs["Object"], n1.inputs["Vector"])
    n2 = nt.nodes.new("ShaderNodeTexNoise"); n2.inputs["Scale"].default_value = 22.0; n2.inputs["Detail"].default_value = 2.5
    nt.links.new(tc.outputs["Object"], n2.inputs["Vector"])

    c_r = nt.nodes.new("ShaderNodeValToRGB")
    c_r.color_ramp.elements[0].position = 0.28; c_r.color_ramp.elements[0].color = _hex_to_rgba(base_hex)
    c_r.color_ramp.elements[1].position = 0.78; c_r.color_ramp.elements[1].color = _hex_to_rgba(wear_hex)
    nt.links.new(n1.outputs["Fac"], c_r.inputs["Fac"])

    r_r = nt.nodes.new("ShaderNodeValToRGB")
    r_r.color_ramp.elements[0].position = 0.25; r_r.color_ramp.elements[0].color = (rough_lo, rough_lo, rough_lo, 1.0)
    r_r.color_ramp.elements[1].position = 0.78; r_r.color_ramp.elements[1].color = (rough_hi, rough_hi, rough_hi, 1.0)
    nt.links.new(n1.outputs["Fac"], r_r.inputs["Fac"])

    bump = nt.nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.08; bump.inputs["Distance"].default_value = 0.008
    nt.links.new(n2.outputs["Fac"], bump.inputs["Height"])

    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Specular IOR Level"].default_value = 0.72
    nt.links.new(c_r.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(r_r.outputs["Color"], bsdf.inputs["Roughness"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _make_sd_dugout_wall_material(name="SD_DugoutSandstoneWallMat"):
    """
    Butir 1 (Putaran 2 — Budget Kontras!) Calm Fine-Layered Sandstone Walls & Smooth Dark-Medium Ceiling:
      - Normal.Z splits CEILING (abs(N.Z) > 0.35) vs SIDE/BACK WALLS (abs(N.Z) <= 0.35):
          * CEILING: ultra-smooth muted dark-medium umber-ochre (#4B3021..#5F3D2A), ZERO cellular/Voronoi/swirl patterns,
            narrow spread (p95-p5 < 0.25), mean luma ~0.28..0.38, Specular=0.03, Roughness=0.94..0.98 (ZERO white highlights!)
          * SIDE/BACK WALLS: tight calm horizontal Wave strata (tiny distort=1.05, distance-faded at far range!),
            narrow warm palette (dimmed rust #6B3F28 -> ochre #865636 -> dark warm cream #9B7858, NO bright white!),
            shallow regular pick marks (Voronoi SMOOTH_F1, Randomness=0.28) strictly masked to side walls, Bump <= 0.12!
      - Uniform meter Object coordinates (ZERO arch stretching!) + soft corner AO + subtle ceiling lamp soot!
    """
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    geom = nt.nodes.new("ShaderNodeNewGeometry")

    # Surface normal split: 1.0 = overhead CEILING vault, 0.0 = vertical SIDE & BACK walls
    sep_n = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geom.outputs["Normal"], sep_n.inputs["Vector"])
    abs_nz = nt.nodes.new("ShaderNodeMath"); abs_nz.operation = "ABSOLUTE"
    nt.links.new(sep_n.outputs["Z"], abs_nz.inputs[0])
    is_ceil = nt.nodes.new("ShaderNodeMapRange"); is_ceil.clamp = True
    is_ceil.inputs["From Min"].default_value = 0.35; is_ceil.inputs["From Max"].default_value = 0.68
    nt.links.new(abs_nz.outputs["Value"], is_ceil.inputs["Value"])

    is_wall = nt.nodes.new("ShaderNodeMath"); is_wall.operation = "SUBTRACT"; is_wall.inputs[0].default_value = 1.0
    nt.links.new(is_ceil.outputs["Result"], is_wall.inputs[1])

    # Distance attenuation so fine patterns gently soften in far background (ZERO busy distant noise!)
    cam_d = nt.nodes.new("ShaderNodeCameraData")
    far_fade = nt.nodes.new("ShaderNodeMapRange"); far_fade.clamp = True
    far_fade.inputs["From Min"].default_value = 4.5; far_fade.inputs["From Max"].default_value = 13.0
    far_fade.inputs["To Min"].default_value = 1.0; far_fade.inputs["To Max"].default_value = 0.32
    nt.links.new(cam_d.outputs["View Z Depth"], far_fade.inputs["Value"])

    # 1) Fine Calm Horizontal Sandstone Strata (tight Z bands, subtle Noise distort — NEVER cellular/marble!)
    mp_st = nt.nodes.new("ShaderNodeMapping"); mp_st.inputs["Scale"].default_value = (0.35, 0.35, 2.2)
    nt.links.new(tc.outputs["Object"], mp_st.inputs["Vector"])
    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.wave_type = "BANDS"; wave.bands_direction = "Z"; wave.wave_profile = "SIN"
    wave.inputs["Scale"].default_value = 1.65
    wave.inputs["Distortion"].default_value = 1.15
    wave.inputs["Detail"].default_value = 2.5
    wave.inputs["Detail Scale"].default_value = 1.2
    nt.links.new(mp_st.outputs["Vector"], wave.inputs["Vector"])

    # Fade wave amplitude softly toward 0.5 at far distance
    wave_f = nt.nodes.new("ShaderNodeMix"); wave_f.data_type = "FLOAT"
    wave_f.inputs["A"].default_value = 0.50
    nt.links.new(far_fade.outputs["Result"], wave_f.inputs["Factor"])
    nt.links.new(wave.outputs["Fac"], wave_f.inputs["B"])

    # Narrow warm muted sandstone wall palette (dimmed rust -> medium sand-ochre -> dark warm cream; NO bright white!)
    wall_pal = nt.nodes.new("ShaderNodeValToRGB")
    wall_pal.color_ramp.interpolation = "LINEAR"
    wall_pal.color_ramp.elements[0].position = 0.16; wall_pal.color_ramp.elements[0].color = _hex_to_rgba("#6B3F28")  # Karat redup
    wm = wall_pal.color_ramp.elements.new(0.52); wm.color = _hex_to_rgba("#865636")                                   # Ochre-pasir sedang
    wall_pal.color_ramp.elements[1].position = 0.88; wall_pal.color_ramp.elements[1].color = _hex_to_rgba("#9B7858")  # Krem gelap
    nt.links.new(wave_f.outputs["Result"], wall_pal.inputs["Fac"])

    # Smooth calm ceiling base (warm dark-medium sandstone -> mean ~0.28..0.38, p95-p5 < 0.25, ZERO white highlights!)
    n_ceil = nt.nodes.new("ShaderNodeTexNoise")
    n_ceil.inputs["Scale"].default_value = 0.55; n_ceil.inputs["Detail"].default_value = 2.5
    nt.links.new(tc.outputs["Object"], n_ceil.inputs["Vector"])
    ceil_pal = nt.nodes.new("ShaderNodeValToRGB")
    ceil_pal.color_ramp.elements[0].position = 0.18; ceil_pal.color_ramp.elements[0].color = _hex_to_rgba("#64432E")
    ceil_pal.color_ramp.elements[1].position = 0.84; ceil_pal.color_ramp.elements[1].color = _hex_to_rgba("#78523A")
    nt.links.new(n_ceil.outputs["Fac"], ceil_pal.inputs["Fac"])

    # 2) Shallow regular pickaxe marks STRICTLY on SIDE WALLS (ZERO on ceiling, uniform Object coords -> zero stretch!)
    mp_pk = nt.nodes.new("ShaderNodeMapping")
    mp_pk.inputs["Scale"].default_value = (1.6, 1.6, 2.8)
    nt.links.new(tc.outputs["Object"], mp_pk.inputs["Vector"])
    vor_pk = nt.nodes.new("ShaderNodeTexVoronoi")
    vor_pk.feature = "SMOOTH_F1"
    vor_pk.inputs["Scale"].default_value = 4.2
    vor_pk.inputs["Smoothness"].default_value = 0.40
    vor_pk.inputs["Randomness"].default_value = 0.28  # Regular chisel spacing!
    nt.links.new(mp_pk.outputs["Vector"], vor_pk.inputs["Vector"])

    # Combine wall palette vs smooth dark-medium ceiling via is_ceil
    base_col = nt.nodes.new("ShaderNodeMix"); base_col.data_type = "RGBA"
    nt.links.new(is_ceil.outputs["Result"], base_col.inputs["Factor"])
    nt.links.new(wall_pal.outputs["Color"], base_col.inputs[6])
    nt.links.new(ceil_pal.outputs["Color"], base_col.inputs[7])

    # Subtle ceiling lamp soot near y=1.05, z>-1.90
    sep_w = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(geom.outputs["Position"], sep_w.inputs["Vector"])
    soot_z = nt.nodes.new("ShaderNodeMapRange"); soot_z.clamp = True; soot_z.inputs["From Min"].default_value = -1.95; soot_z.inputs["From Max"].default_value = -1.48
    nt.links.new(sep_w.outputs["Z"], soot_z.inputs["Value"])
    dy_l = nt.nodes.new("ShaderNodeMath"); dy_l.operation = "SUBTRACT"; dy_l.inputs[1].default_value = 1.05; nt.links.new(sep_w.outputs["Y"], dy_l.inputs[0])
    ady_l = nt.nodes.new("ShaderNodeMath"); ady_l.operation = "ABSOLUTE"; nt.links.new(dy_l.outputs["Value"], ady_l.inputs[0])
    soot_y = nt.nodes.new("ShaderNodeMapRange"); soot_y.clamp = True; soot_y.inputs["From Min"].default_value = 0.2; soot_y.inputs["From Max"].default_value = 1.4; soot_y.inputs["To Min"].default_value = 0.32; soot_y.inputs["To Max"].default_value = 0.0
    nt.links.new(ady_l.outputs["Value"], soot_y.inputs["Value"])
    soot_f = nt.nodes.new("ShaderNodeMath"); soot_f.operation = "MULTIPLY"; nt.links.new(soot_z.outputs["Result"], soot_f.inputs[0]); nt.links.new(soot_y.outputs["Result"], soot_f.inputs[1])
    m_soot = nt.nodes.new("ShaderNodeMix"); m_soot.data_type = "RGBA"; m_soot.inputs[7].default_value = _hex_to_rgba("#2C1C14")
    nt.links.new(soot_f.outputs["Value"], m_soot.inputs["Factor"]); nt.links.new(base_col.outputs[2], m_soot.inputs[6])

    # Gentle corner AO (keeps warm umber shadow without crushing to pure black!)
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion"); ao.samples = 8; ao.inputs["Distance"].default_value = 1.65
    ao_r = nt.nodes.new("ShaderNodeValToRGB")
    ao_r.color_ramp.elements[0].position = 0.16; ao_r.color_ramp.elements[0].color = (0.36, 0.28, 0.24, 1.0)
    ao_r.color_ramp.elements[1].position = 0.90; ao_r.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(ao.outputs["AO"], ao_r.inputs["Fac"])
    mul_ao = nt.nodes.new("ShaderNodeMix"); mul_ao.data_type = "RGBA"; mul_ao.blend_type = "MULTIPLY"; mul_ao.inputs["Factor"].default_value = 0.48
    nt.links.new(m_soot.outputs[2], mul_ao.inputs[6]); nt.links.new(ao_r.outputs["Color"], mul_ao.inputs[7])

    # Very low bump (<= 0.12 on side walls, <= 0.05 on smooth ceiling -> ZERO distracting visual noise!)
    b_pk = nt.nodes.new("ShaderNodeMath"); b_pk.operation = "MULTIPLY"
    nt.links.new(vor_pk.outputs["Distance"], b_pk.inputs[0]); nt.links.new(is_wall.outputs["Value"], b_pk.inputs[1])
    b_h = nt.nodes.new("ShaderNodeMath"); b_h.operation = "MULTIPLY_ADD"; b_h.inputs[1].default_value = 0.55
    nt.links.new(wave_f.outputs["Result"], b_h.inputs[0])
    b_pk_s = nt.nodes.new("ShaderNodeMath"); b_pk_s.operation = "MULTIPLY"; b_pk_s.inputs[1].default_value = 0.45
    nt.links.new(b_pk.outputs["Value"], b_pk_s.inputs[0]); nt.links.new(b_pk_s.outputs["Value"], b_h.inputs[2])

    b_str = nt.nodes.new("ShaderNodeMix"); b_str.data_type = "FLOAT"
    b_str.inputs["A"].default_value = 0.12  # Side walls: subtle <= 0.15!
    b_str.inputs["B"].default_value = 0.04  # Smooth calm ceiling!
    nt.links.new(is_ceil.outputs["Result"], b_str.inputs["Factor"])

    bump = nt.nodes.new("ShaderNodeBump"); bump.inputs["Distance"].default_value = 0.035
    nt.links.new(b_str.outputs["Result"], bump.inputs["Strength"])
    nt.links.new(b_h.outputs["Value"], bump.inputs["Height"])

    # Completely matte ceiling (0.95) & dry sandstone walls (0.86..0.94) + ultra-low specular (0.04) -> ZERO white ceiling highlights!
    r_m = nt.nodes.new("ShaderNodeMix"); r_m.data_type = "FLOAT"
    r_m.inputs["A"].default_value = 0.88
    r_m.inputs["B"].default_value = 0.96
    nt.links.new(is_ceil.outputs["Result"], r_m.inputs["Factor"])

    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Specular IOR Level"].default_value = 0.04
    nt.links.new(mul_ao.outputs[2], bsdf.inputs["Base Color"])
    nt.links.new(r_m.outputs["Result"], bsdf.inputs["Roughness"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _build_sd_displaced_sandstone_cave(name, floor_z, mat_wall, col_sd):
    """
    Butir 1 & 6 (Putaran 2) — Smooth Closed Vaulted Sandstone Dugout (NO Voronoi cellular lumps!):
      - Dense 72x48 vaulted arch extending y=-6.6..+6.2 (zero open-rim black ellipse at @26.9s!)
      - Subtle broad `IMPROVED_PERLIN` Displace (`strength=0.045`) for gentle organic hand-dug rock contour without cellular noise!
    """
    bm = bmesh.new()
    segs_arc = 72
    segs_y = 48
    radius_x = 5.45
    height_z = 3.92
    y_start, y_end = -6.6, 6.2
    rings = []
    for iy in range(segs_y + 1):
        uy = iy / float(segs_y)
        y = y_start + uy * (y_end - y_start)
        row = []
        for ia in range(segs_arc + 1):
            ang = math.pi * (ia / float(segs_arc))
            wob = 1.0 + 0.014 * math.sin(y * 0.95 + ia * 0.30)
            x = math.cos(ang) * radius_x * wob
            z = floor_z - 0.12 + math.sin(ang) * (height_z + 0.12) * wob
            row.append(bm.verts.new((x, y, z)))
        rings.append(row)
    for iy in range(segs_y):
        for ia in range(segs_arc):
            bm.faces.new((rings[iy][ia], rings[iy + 1][ia], rings[iy + 1][ia + 1], rings[iy][ia + 1]))

    back_rings = [rings[-1]]
    for br in (0.72, 0.44, 0.18):
        brow = []
        for ia in range(segs_arc + 1):
            ang = math.pi * (ia / float(segs_arc))
            x = math.cos(ang) * radius_x * br
            z = floor_z + 0.25 + math.sin(ang) * (height_z - 0.35) * br
            y_b = y_end + (1.0 - br) * 0.14
            brow.append(bm.verts.new((x, y_b, z)))
        back_rings.append(brow)
    for bi in range(len(back_rings) - 1):
        for ia in range(segs_arc):
            bm.faces.new((back_rings[bi][ia], back_rings[bi + 1][ia], back_rings[bi + 1][ia + 1], back_rings[bi][ia + 1]))
    c_back = bm.verts.new((0.0, y_end + 0.18, floor_z + 1.5))
    for ia in range(segs_arc):
        bm.faces.new((back_rings[-1][ia], c_back, back_rings[-1][ia + 1]))

    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    bm.to_mesh(mesh); bm.free()
    for p in mesh.polygons:
        p.use_smooth = True
    obj = bpy.data.objects.new(name, mesh)
    obj.data.materials.append(mat_wall)
    col_sd.objects.link(obj)

    # Subtle gentle organic rock contour via IMPROVED_PERLIN (ZERO lumpy Voronoi cells!)
    disp_tex = bpy.data.textures.new(f"{name}_DispTex", type="CLOUDS")
    disp_tex.noise_scale = 1.65
    disp_tex.noise_depth = 2
    disp_tex.noise_basis = "IMPROVED_PERLIN"
    mod_d = obj.modifiers.new("CaveRockDisplace", "DISPLACE")
    mod_d.texture = disp_tex
    mod_d.texture_coords = "OBJECT"
    mod_d.strength = 0.045
    mod_d.mid_level = 0.50

    mod_sol = obj.modifiers.new("CaveShellThickness", "SOLIDIFY")
    mod_sol.thickness = 0.35
    mod_sol.offset = 1.0
    return obj


def _make_sd_opal_crystal_material(name="SD_OpalSpecimenMat", hue_shift=0.0):
    """Butir 5 — Realistic Iridescent Coober Pedy Opal Specimen (dark host matrix + teal-violet Fresnel fire, low emission 0.42!)."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.42
    vor = nt.nodes.new("ShaderNodeTexVoronoi"); vor.inputs["Scale"].default_value = 18.0
    nt.links.new(tc.outputs["Object"], vor.inputs["Vector"])

    # Iridescent color flash (deep opal blue -> turquoise -> violet fire)
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.10; ramp.color_ramp.elements[0].color = _hex_to_rgba("#162A3E")
    e1 = ramp.color_ramp.elements.new(0.45); e1.color = _hex_to_rgba("#24B8B0" if hue_shift < 0.5 else "#6C4CE0")
    ramp.color_ramp.elements[1].position = 0.85; ramp.color_ramp.elements[1].color = _hex_to_rgba("#8E5CF6" if hue_shift < 0.5 else "#34D6C8")
    m_f = nt.nodes.new("ShaderNodeMath"); m_f.operation = "MULTIPLY_ADD"; m_f.inputs[1].default_value = 0.65
    nt.links.new(vor.outputs["Color"], m_f.inputs[0]); nt.links.new(lw.outputs["Facing"], m_f.inputs[2])
    nt.links.new(m_f.outputs["Value"], ramp.inputs["Fac"])

    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.14
    bsdf.inputs["Specular IOR Level"].default_value = 0.80
    bsdf.inputs["Coat Weight"].default_value = 0.65
    bsdf.inputs["Coat Roughness"].default_value = 0.08
    bsdf.inputs["Emission Strength"].default_value = 0.42
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Emission Color"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _make_sd_dark_timber_material(name="SD_CaveTimberBeamMat", base_hex="#3E2618", dark_hex="#2B1910"):
    """Butir 1c (Putaran 2) — Quiet, Darkened, Low-Contrast Structural Timber (recedes behind counter, NO pale edge wear!)."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    tc = nt.nodes.new("ShaderNodeTexCoord")

    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (3.2, 3.2, 3.2)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])

    n_grain = nt.nodes.new("ShaderNodeTexNoise")
    n_grain.inputs["Scale"].default_value = 5.5; n_grain.inputs["Detail"].default_value = 3.0; n_grain.inputs["Roughness"].default_value = 0.55
    nt.links.new(mp.outputs["Vector"], n_grain.inputs["Vector"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.22; ramp.color_ramp.elements[0].color = _hex_to_rgba(dark_hex)
    ramp.color_ramp.elements[1].position = 0.80; ramp.color_ramp.elements[1].color = _hex_to_rgba(base_hex)
    nt.links.new(n_grain.outputs["Fac"], ramp.inputs["Fac"])

    ao = nt.nodes.new("ShaderNodeAmbientOcclusion"); ao.samples = 8; ao.inputs["Distance"].default_value = 1.15
    ao_r = nt.nodes.new("ShaderNodeValToRGB")
    ao_r.color_ramp.elements[0].position = 0.16; ao_r.color_ramp.elements[0].color = (0.34, 0.26, 0.22, 1.0)
    ao_r.color_ramp.elements[1].position = 0.88; ao_r.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(ao.outputs["AO"], ao_r.inputs["Fac"])
    mul_ao = nt.nodes.new("ShaderNodeMix"); mul_ao.data_type = "RGBA"; mul_ao.blend_type = "MULTIPLY"; mul_ao.inputs["Factor"].default_value = 0.45
    nt.links.new(ramp.outputs["Color"], mul_ao.inputs[6]); nt.links.new(ao_r.outputs["Color"], mul_ao.inputs[7])

    bump = nt.nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.10; bump.inputs["Distance"].default_value = 0.008
    nt.links.new(n_grain.outputs["Fac"], bump.inputs["Height"])

    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.86
    bsdf.inputs["Specular IOR Level"].default_value = 0.14
    nt.links.new(mul_ao.outputs[2], bsdf.inputs["Base Color"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _build_sd_cave_timber_arch(idx, y_pos, floor_z, mat_timber, mat_iron, col_sd):
    """Butir 1a & 2 (Putaran 2) — Darkened Structural Timber Arch + Subtle Curved Vault Rib (strictly clear of lamps & sign!)."""
    z_beam = floor_z + 3.64  # -1.76m (well above pendant shades at -2.14m & sign top at -2.18m!)
    create_mesh_box(f"SD_CaveTimberBeam_{idx}", (5.80, 0.20, 0.22), loc=(0.0, y_pos, z_beam), mat=mat_timber, col=col_sd, bevel=0.010)
    for side, sx in (("L", -3.45), ("R", 3.45)):
        create_mesh_box(f"SD_CaveTimberPost_{idx}_{side}", (0.22, 0.22, 3.66), loc=(sx, y_pos, floor_z), mat=mat_timber, col=col_sd, bevel=0.010)
        ang = math.radians(40.0 if side == "L" else -40.0)
        create_mesh_box(
            f"SD_CaveTimberBrace_{idx}_{side}", (0.16, 0.16, 1.02),
            loc=(sx + (0.48 if side == "L" else -0.48), y_pos, z_beam - 0.62),
            rot=(0.0, ang, 0.0), mat=mat_timber, col=col_sd, bevel=0.008,
        )
        create_mesh_box(
            f"SD_CaveTimberPlate_{idx}_{side}", (0.32, 0.24, 0.14),
            loc=(sx + (0.65 if side == "L" else -0.65), y_pos, z_beam + 0.02),
            mat=mat_iron, col=col_sd, bevel=0.006,
        )

    # Subtle curved wooden ceiling arch rib hugging the smooth upper dugout vault (structure, not noisy pattern!)
    bm = bmesh.new()
    rib_segs = 14
    r_in_x, r_out_x = 5.06, 5.26
    r_in_z, r_out_z = 3.70, 3.88
    hy = 0.065
    ang0, ang1 = math.radians(34.0), math.radians(146.0)
    rings = []
    for k in range(rib_segs + 1):
        a = ang0 + (ang1 - ang0) * (k / float(rib_segs))
        ca, sa = math.cos(a), math.sin(a)
        v0 = bm.verts.new((ca * r_in_x,  y_pos - hy, floor_z + sa * r_in_z))
        v1 = bm.verts.new((ca * r_out_x, y_pos - hy, floor_z + sa * r_out_z))
        v2 = bm.verts.new((ca * r_out_x, y_pos + hy, floor_z + sa * r_out_z))
        v3 = bm.verts.new((ca * r_in_x,  y_pos + hy, floor_z + sa * r_in_z))
        rings.append((v0, v1, v2, v3))
    for k in range(rib_segs):
        a0, a1, a2, a3 = rings[k]
        b0, b1, b2, b3 = rings[k + 1]
        bm.faces.new((a0, b0, b1, a1))
        bm.faces.new((a1, b1, b2, a2))
        bm.faces.new((a2, b2, b3, a3))
        bm.faces.new((a3, b3, b0, a0))
    bm.faces.new(rings[0])
    bm.faces.new(list(reversed(rings[-1])))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    rmesh = bpy.data.meshes.new(f"SD_CaveCeilingRib_{idx}_Mesh")
    bm.to_mesh(rmesh); bm.free()
    robj = bpy.data.objects.new(f"SD_CaveCeilingRib_{idx}", rmesh)
    robj.data.materials.append(mat_timber)
    col_sd.objects.link(robj)


def _build_sd_wall_niche_opal(tag, loc, mat_frame, mat_velvet, mat_glass, mat_opal_a, mat_opal_b, col_sd):
    """Butir 2 & 5 — Carved Wall Niche with Small Illuminated Opal Display Showcase (smooth faceted iridescent opals!)."""
    nx, ny, nz = loc
    # Dark recessed shadow cavity + beveled timber showcase frame + pedestal + 2 smooth iridescent opal specimens + clear glass pane
    create_mesh_box(f"SD_WallNicheBack_{tag}", (0.76, 0.18, 0.64), loc=(nx, ny + 0.08, nz), mat=mat_velvet, col=col_sd, bevel=0.008, pivot_bottom=False)
    for fn, fsz, floc in [
        ("Top",   (0.86, 0.24, 0.06), (nx, ny, nz + 0.34)),
        ("Bot",   (0.86, 0.26, 0.07), (nx, ny - 0.01, nz - 0.34)),
        ("Left",  (0.06, 0.24, 0.64), (nx - 0.40, ny, nz)),
        ("Right", (0.06, 0.24, 0.64), (nx + 0.40, ny, nz)),
    ]:
        create_mesh_box(f"SD_WallNicheFrame_{tag}_{fn}", fsz, loc=floc, mat=mat_frame, col=col_sd, bevel=0.008, pivot_bottom=False)
    # 2 smooth organic sculpted opal stones (`subdiv=2` — NOT low-poly hexagons!) resting on velvet display blocks
    for oi, (ox, om, sc) in enumerate([(-0.16, mat_opal_a, (0.085, 0.065, 0.105)), (0.15, mat_opal_b, (0.095, 0.070, 0.085))]):
        create_mesh_box(f"SD_OpalPedestal_{tag}_{oi}", (0.16, 0.12, 0.07), loc=(nx + ox, ny + 0.01, nz - 0.28), mat=mat_velvet, col=col_sd, bevel=0.006)
        create_mesh_ellipsoid(
            f"SD_OpalDisplay_{tag}_{oi}", sc, subdiv=2,
            loc=(nx + ox, ny + 0.01, nz - 0.14), rot=(0.25 + oi * 0.4, 0.35, 0.5 * oi),
            mat=om, col=col_sd, smooth=True,
        )
    # Subtle glass showcase front pane
    gl = create_mesh_box(f"SD_WallNicheGlass_{tag}", (0.74, 0.012, 0.60), loc=(nx, ny - 0.10, nz), mat=mat_glass, col=col_sd, bevel=0.0, pivot_bottom=False)
    gl.visible_shadow = False
    # Warm miniature showcase LED inside top of niche
    nl_d = bpy.data.lights.new(f"SD_WallNicheLight_{tag}", type="POINT")
    nl_d.energy = 28.0; nl_d.color = (1.0, 0.86, 0.62); nl_d.shadow_soft_size = 0.08
    nl_o = bpy.data.objects.new(f"SD_WallNicheLight_{tag}", nl_d)
    nl_o.location = (nx, ny - 0.02, nz + 0.22)
    col_sd.objects.link(nl_o)


def _make_sd_soft_light_cone_material(name="SD_WarmLightHazeMat", hex_col="#FFD282", strength=1.15, max_alpha=0.055):
    """Tugas 3 — Ultra-soft feathered volumetric light haze under pendant lamps (zero harsh CG edges via Fresnel & vertical fade!)."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    mat.surface_render_method = "BLENDED"
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])

    # Smooth fade to 0 at bottom (Z=0) and soft peak near top shade (Z=0.88)
    vz = nt.nodes.new("ShaderNodeValToRGB")
    vz.color_ramp.elements[0].position = 0.00; vz.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    vm = vz.color_ramp.elements.new(0.75); vm.color = (0.85, 0.85, 0.85, 1.0)
    vz.color_ramp.elements[1].position = 1.00; vz.color_ramp.elements[1].color = (0.20, 0.20, 0.20, 1.0)
    nt.links.new(sep.outputs["Z"], vz.inputs["Fac"])

    # Facing falloff so cone silhouette edges dissolve seamlessly to 0 alpha!
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.5
    inv_f = nt.nodes.new("ShaderNodeMath"); inv_f.operation = "SUBTRACT"; inv_f.inputs[0].default_value = 1.0
    nt.links.new(lw.outputs["Facing"], inv_f.inputs[1])
    edge_soft = nt.nodes.new("ShaderNodeMath"); edge_soft.operation = "POWER"; edge_soft.inputs[1].default_value = 2.4
    nt.links.new(inv_f.outputs["Value"], edge_soft.inputs[0])

    a1 = nt.nodes.new("ShaderNodeMath"); a1.operation = "MULTIPLY"
    nt.links.new(vz.outputs["Color"], a1.inputs[0]); nt.links.new(edge_soft.outputs["Value"], a1.inputs[1])
    a2 = nt.nodes.new("ShaderNodeMath"); a2.operation = "MULTIPLY"; a2.inputs[1].default_value = max_alpha
    nt.links.new(a1.outputs["Value"], a2.inputs[0])

    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    em = nt.nodes.new("ShaderNodeEmission"); em.inputs["Color"].default_value = _hex_to_rgba(hex_col); em.inputs["Strength"].default_value = strength
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(a2.outputs["Value"], mix.inputs["Fac"])
    nt.links.new(tr.outputs[0], mix.inputs[1]); nt.links.new(em.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])
    return mat


def _make_sd_radial_decal_material(name="SD_ContactShadowMat", hex_col="#120A08", max_alpha=0.42):
    """Soft radial floor contact shadow / spill stain decal with zero hard polygon borders!"""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    mat.surface_render_method = "BLENDED"
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    dx = nt.nodes.new("ShaderNodeMath"); dx.operation = "SUBTRACT"; dx.inputs[1].default_value = 0.5; nt.links.new(sep.outputs["X"], dx.inputs[0])
    dy = nt.nodes.new("ShaderNodeMath"); dy.operation = "SUBTRACT"; dy.inputs[1].default_value = 0.5; nt.links.new(sep.outputs["Y"], dy.inputs[0])
    v = nt.nodes.new("ShaderNodeCombineXYZ"); nt.links.new(dx.outputs["Value"], v.inputs["X"]); nt.links.new(dy.outputs["Value"], v.inputs["Y"])
    ln = nt.nodes.new("ShaderNodeVectorMath"); ln.operation = "LENGTH"; nt.links.new(v.outputs["Vector"], ln.inputs[0])
    rm = nt.nodes.new("ShaderNodeMapRange"); rm.clamp = True; rm.inputs["From Min"].default_value = 0.08; rm.inputs["From Max"].default_value = 0.48
    rm.inputs["To Min"].default_value = max_alpha; rm.inputs["To Max"].default_value = 0.0
    nt.links.new(ln.outputs["Value"], rm.inputs["Value"])

    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    sh = nt.nodes.new("ShaderNodeBsdfDiffuse"); sh.inputs["Color"].default_value = _hex_to_rgba(hex_col)
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(rm.outputs["Result"], mix.inputs["Fac"])
    nt.links.new(tr.outputs[0], mix.inputs[1]); nt.links.new(sh.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])
    return mat


def _make_sd_rug_material(name="SD_OutbackKilimRugMat"):
    """
    Butir 3 (Putaran 2) — Quiet Small-Scale Kilim Woven Rug (NO wide high-contrast zebra stripes!):
      - Fine geometric diamond kilim weave (Voronoi CHEBYCHEV/MANHATTAN fine grid + simple woven border)
      - 3 muted harmonious colors: muted rust (#6B3624), dark warm cream (#9A7E62), deep muted olive (#2F4236)
      - Ultra-matte woven wool (Roughness 0.93, Specular 0.06) + subtle weave bump & edge AO!
    """
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    tc = nt.nodes.new("ShaderNodeTexCoord")

    # Small-scale geometric kilim diamonds (Manhattan Voronoi -> crisp woven diamond motifs!)
    mp_k = nt.nodes.new("ShaderNodeMapping"); mp_k.inputs["Scale"].default_value = (14.0, 6.0, 1.0)
    nt.links.new(tc.outputs["Generated"], mp_k.inputs["Vector"])
    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.distance = "MANHATTAN"; vor.inputs["Scale"].default_value = 1.0; vor.inputs["Randomness"].default_value = 0.0
    nt.links.new(mp_k.outputs["Vector"], vor.inputs["Vector"])

    # Muted 3-color kilim palette (rust, muted dark cream, deep olive — ZERO harsh contrast!)
    pal = nt.nodes.new("ShaderNodeValToRGB")
    pal.color_ramp.interpolation = "CONSTANT"
    pal.color_ramp.elements[0].position = 0.00; pal.color_ramp.elements[0].color = _hex_to_rgba("#2F4236")  # Deep muted green
    e1 = pal.color_ramp.elements.new(0.28); e1.color = _hex_to_rgba("#967A5E")                              # Dark warm cream
    e2 = pal.color_ramp.elements.new(0.42); e2.color = _hex_to_rgba("#6B3624")                              # Muted rust field
    nt.links.new(vor.outputs["Distance"], pal.inputs["Fac"])

    # Simple clean border frame around outer 10% edge of rug
    sep_g = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(tc.outputs["Generated"], sep_g.inputs["Vector"])
    gx = nt.nodes.new("ShaderNodeMath"); gx.operation = "SUBTRACT"; gx.inputs[1].default_value = 0.5; nt.links.new(sep_g.outputs["X"], gx.inputs[0])
    agx = nt.nodes.new("ShaderNodeMath"); agx.operation = "ABSOLUTE"; nt.links.new(gx.outputs["Value"], agx.inputs[0])
    gy = nt.nodes.new("ShaderNodeMath"); gy.operation = "SUBTRACT"; gy.inputs[1].default_value = 0.5; nt.links.new(sep_g.outputs["Y"], gy.inputs[0])
    agy = nt.nodes.new("ShaderNodeMath"); agy.operation = "ABSOLUTE"; nt.links.new(gy.outputs["Value"], agy.inputs[0])
    bx = nt.nodes.new("ShaderNodeMapRange"); bx.clamp = True; bx.inputs["From Min"].default_value = 0.43; bx.inputs["From Max"].default_value = 0.445; nt.links.new(agx.outputs["Value"], bx.inputs["Value"])
    by = nt.nodes.new("ShaderNodeMapRange"); by.clamp = True; by.inputs["From Min"].default_value = 0.39; by.inputs["From Max"].default_value = 0.415; nt.links.new(agy.outputs["Value"], by.inputs["Value"])
    b_mask = nt.nodes.new("ShaderNodeMath"); b_mask.operation = "MAXIMUM"; nt.links.new(bx.outputs["Result"], b_mask.inputs[0]); nt.links.new(by.outputs["Result"], b_mask.inputs[1])

    m_bd = nt.nodes.new("ShaderNodeMix"); m_bd.data_type = "RGBA"; m_bd.inputs[7].default_value = _hex_to_rgba("#4A261B")
    nt.links.new(b_mask.outputs["Value"], m_bd.inputs["Factor"]); nt.links.new(pal.outputs["Color"], m_bd.inputs[6])

    n_w = nt.nodes.new("ShaderNodeTexNoise"); n_w.inputs["Scale"].default_value = 48.0; n_w.inputs["Detail"].default_value = 3.0
    nt.links.new(tc.outputs["Generated"], n_w.inputs["Vector"])

    ao = nt.nodes.new("ShaderNodeAmbientOcclusion"); ao.samples = 8; ao.inputs["Distance"].default_value = 0.85
    ao_r = nt.nodes.new("ShaderNodeValToRGB")
    ao_r.color_ramp.elements[0].position = 0.15; ao_r.color_ramp.elements[0].color = (0.34, 0.26, 0.24, 1.0)
    ao_r.color_ramp.elements[1].position = 0.88; ao_r.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(ao.outputs["AO"], ao_r.inputs["Fac"])
    m_ao = nt.nodes.new("ShaderNodeMix"); m_ao.data_type = "RGBA"; m_ao.blend_type = "MULTIPLY"; m_ao.inputs["Factor"].default_value = 0.55
    nt.links.new(m_bd.outputs[2], m_ao.inputs[6]); nt.links.new(ao_r.outputs["Color"], m_ao.inputs[7])

    bump = nt.nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.12; bump.inputs["Distance"].default_value = 0.006
    nt.links.new(n_w.outputs["Fac"], bump.inputs["Height"])

    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.93
    bsdf.inputs["Specular IOR Level"].default_value = 0.06
    nt.links.new(m_ao.outputs[2], bsdf.inputs["Base Color"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _build_catenary_cable(name, p0, p1, sag, radius, mat, col):
    curve_data = bpy.data.curves.new(f"{name}_c", type="CURVE")
    curve_data.dimensions = "3D"
    curve_data.bevel_depth = radius
    curve_data.bevel_resolution = 4
    spl = curve_data.splines.new("POLY")
    steps = 12
    spl.points.add(steps)
    v0, v1 = Vector(p0), Vector(p1)
    for i in range(steps + 1):
        u = i / float(steps)
        pt = v0.lerp(v1, u)
        pt.z -= sag * 4.0 * u * (1.0 - u)
        spl.points[i].co = (pt.x, pt.y, pt.z, 1.0)
    obj = bpy.data.objects.new(name, curve_data)
    obj.data.materials.append(mat)
    col.objects.link(obj)
    return obj


def _build_sd_bar_stool(idx, loc_xy, floor_z, rot_z_deg, seat_mat, iron_mat, brass_mat, col_sd, seat_h=0.72, has_back=False):
    """Detailed industrial-outback 4-leg bar stool with footrest ring, seat rivets & exact floor_z grounding!"""
    sx, sy = loc_xy
    rot_z = math.radians(rot_z_deg)
    # Grounded rubber foot pads / base ring at EXACT floor_z!
    base = create_mesh_cylinder(f"SD_BarStoolBase_{idx}", 0.21, 0.025, segments=12, loc=(sx, sy, floor_z), mat=iron_mat, col=col_sd)
    # 4 splayed wrought-iron legs
    for li in range(4):
        ang = rot_z + (li + 0.5) * (math.pi * 0.5)
        lx = sx + math.cos(ang) * 0.145
        ly = sy + math.sin(ang) * 0.145
        create_mesh_cylinder(
            f"SD_BarStoolLeg_{idx}_{li}", 0.017, seat_h, segments=8,
            loc=(lx, ly, floor_z + 0.015),
            rot=(math.sin(ang) * 0.09, -math.cos(ang) * 0.09, 0.0),
            mat=iron_mat, col=col_sd,
        )
    # Circular footrest ring at +0.26m
    bpy.ops.mesh.primitive_torus_add(major_radius=0.175, minor_radius=0.014, location=(sx, sy, floor_z + 0.26))
    ring = bpy.context.active_object; ring.name = f"SD_BarStoolRing_{idx}"; ring.data.materials.append(brass_mat)
    bpy.context.scene.collection.objects.unlink(ring); col_sd.objects.link(ring)
    # Beveled cushioned/timber seat
    seat = create_mesh_cylinder(
        f"SD_BarStoolSeat_{idx}", 0.215, 0.085, segments=16,
        loc=(sx, sy, floor_z + seat_h), mat=seat_mat, col=col_sd, radius_top=0.205,
    )
    add_chunky_bevel(seat, width=0.008, segments=2)
    if has_back:
        bx = sx - math.sin(rot_z) * 0.18
        by = sy - math.cos(rot_z) * 0.18
        create_mesh_box(f"SD_BarStoolBackPostL_{idx}", (0.028, 0.028, 0.30), loc=(bx - 0.10 * math.cos(rot_z), by + 0.10 * math.sin(rot_z), floor_z + seat_h + 0.04), rot=(0, 0, rot_z), mat=iron_mat, col=col_sd, bevel=0.005)
        create_mesh_box(f"SD_BarStoolBackPostR_{idx}", (0.028, 0.028, 0.30), loc=(bx + 0.10 * math.cos(rot_z), by - 0.10 * math.sin(rot_z), floor_z + seat_h + 0.04), rot=(0, 0, rot_z), mat=iron_mat, col=col_sd, bevel=0.005)
        create_mesh_box(f"SD_BarStoolBackRest_{idx}", (0.34, 0.055, 0.14), loc=(bx, by, floor_z + seat_h + 0.24), rot=(0, 0, rot_z), mat=seat_mat, col=col_sd, bevel=0.015)
    return base, seat


def build_scene(width=720, height=1280, samples=10, frames_for_sprites=None, single_frame_override=None, enable_sd_upgrade=True):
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
        zenith_hex="#4C8EC9",
        mid_hex="#DFAD7D",
        horizon_hex="#F29150",
        cloud_hex="#FFF1D6",
        sun_hex="#FFEDB2",
        sun_energy=4.8,
        sun_rot_deg=(67, -14, 30),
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
    mat_glass = make_toon_material("IcedCoffeeGlass", "#D2F4FF", emit_strength=0.55, alpha=0.52)
    mat_coffee = make_toon_material("IcedCoffeeLiquid", "#4A2614", tex_type="painted", highlight_boost=0.28)
    mat_straw = make_toon_material("CoffeeStraw", "#FF5A36", tex_type="painted")
    mat_dark = make_toon_material("DarkIronInk", "#221D26", tex_type="metal")

    # 1) UNDULATING RED DESERT + VAULTED DUGOUT + SOLID BEDROCK CLOSURE
    cafe_floor_z = -5.4

    def _desert_h(x, y):
        return 0.40 * math.sin(x * 0.18 + 0.5) * math.cos(y * 0.15) + 0.16 * math.sin(x * 0.45 - y * 0.35) + (1.6 if y > 22 else 0.0)

    surf = create_displaced_terrain("OutbackSurface", 90.0, 56.0, subdiv=40, height_fn=_desert_h, mat=mat_red_earth, col=col_env)
    surf.location = (0.0, 27.0, 0.0)

    create_mesh_box("CutawayTopSlab", (22.0, 8.2, 1.38), loc=(0.0, 2.7, -1.38), mat=mat_slab_cut, col=col_env, bevel=0.06)
    create_mesh_box("CutawaySideEarthL", (7.0, 9.0, 7.0), loc=(-8.4, 2.5, cafe_floor_z - 0.5), mat=mat_slab_cut, col=col_env, bevel=0.06)
    create_mesh_box("CutawaySideEarthR", (7.0, 9.0, 7.0), loc=( 8.4, 2.5, cafe_floor_z - 0.5), mat=mat_slab_cut, col=col_env, bevel=0.06)
    create_mesh_box("CutawayBedrockSkirt", (26.0, 18.0, 12.0), loc=(0.0, 1.0, cafe_floor_z - 12.34), mat=mat_bedrock, col=col_env, bevel=0.08)

    cave_obj = _build_vaulted_cave_shell("VaultedDugoutCave", cafe_floor_z, mat_sandstone, col_env)
    cafe_floor = create_mesh_box("CafeFloor", (12.4, 13.0, 0.35), loc=(0.0, 0.8, cafe_floor_z - 0.35), mat=mat_floor_wood, col=col_env, bevel=0.04)

    # Warm Tungsten Pendant Lights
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

    # 2) SURFACE HERO & STORYTELLING PROPS (REAL GLB ASSETS + 45°C THERMOMETER + WARNING SIGN!)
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

    # REAL GLB Miner Pickup Truck, Safety Cones, Generator & Outback Dead Trees snapped cleanly to desert surface!
    import_asset("pickup_truck", loc=(-4.6, 5.2, 0.0), rot_z=math.radians(-38), target_height_m=1.85, col=col_ctx, apply_cel_shade=True, tint_hex="#B85630", tint_strength=0.25, ground_obj=surf, embed=0.02, name="OutbackMinerPickup")
    import_asset("power_box", loc=(1.6, 2.2, 0.0), rot_z=math.radians(-15), target_height_m=1.20, col=col_ctx, apply_cel_shade=True, ground_obj=surf, embed=0.02, name="MinePowerGen")
    for ci, (cx, cy) in enumerate([(0.85, 0.15), (2.45, 0.25)]):
        import_asset("cone", loc=(cx, cy, 0.0), rot_z=0.0, target_height_m=0.68, col=col_ctx, apply_cel_shade=True, ground_obj=surf, embed=0.01, name=f"ShaftCone_{ci}")

    # Instanced Real GLB Arid Outback Dead Trees & Red Canyon Boulders (random Z + 0.85..1.15 scale!)
    scatter_asset_instances(
        ["dead_tree", "dead_tree_2", "dead_tree_3"], surf,
        cluster_centers=[(-6.5, 8.5), (6.8, 7.2), (-3.0, 14.5), (5.2, 16.0)],
        per_cluster=2, cluster_radius=2.6, scale_range=(0.85, 1.15), target_height_m=3.8,
        col=col_ctx, apply_cel_shade=True, tint_hex="#7A5238", tint_strength=0.30,
        seed=201, embed=0.06, name_prefix="OutbackDeadTree",
    )
    scatter_asset_instances(
        ["rock_medium", "rock_medium_2", "rock_medium_3"], surf,
        cluster_centers=[(-5.2, 2.4), (5.8, 2.2), (-2.2, 9.0), (4.5, 10.5), (0.0, 15.5)],
        per_cluster=3, cluster_radius=2.5, scale_range=(0.85, 1.15), target_height_m=1.35,
        col=col_ctx, apply_cel_shade=True, tint_hex="#C45630", tint_strength=0.62,
        seed=202, embed=0.14, name_prefix="OutbackBoulder",
    )

    # Mechanical Opal Mining Blower/Headframe Rig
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

    # 3) UNDERGROUND DUGOUT CAFE — VERIFIED INTERACTION #1 (CHILD_OF ICED COFFEE GLASS SLIDE!)
    create_mesh_box("BarCounterBase", (4.1, 0.88, 1.05), loc=(0.45, 1.12, cafe_floor_z), mat=mat_wood_bar, col=col_hero, bevel=0.05)
    create_mesh_box("BarCounterTop", (4.35, 1.08, 0.14), loc=(0.45, 1.12, cafe_floor_z + 1.05), mat=mat_bar_top, col=col_hero, bevel=0.03)
    for rx in (-1.3, -0.7, -0.1, 0.5, 1.1, 1.7, 2.2):
        create_mesh_box(f"BarPanelRib_{rx}", (0.07, 0.05, 0.94), loc=(rx, 0.66, cafe_floor_z + 0.06), mat=mat_dark, col=col_ctx, bevel=0.01)
    create_mesh_cylinder("BarFootRail", 0.035, 4.0, segments=10, loc=(0.45, 0.54, cafe_floor_z + 0.22), rot=(0, math.radians(90), 0), mat=mat_chrome, col=col_ctx, pivot_bottom=False)

    # Real GLB Vintage Wall Poster (`rock_band_poster`) & Wooden Supply Crates (`box`) inside the dugout cafe!
    import_asset("rock_band_poster", loc=(-2.75, 4.92, cafe_floor_z + 1.85), rot_z=0.0, target_height_m=1.15, col=col_ctx, apply_cel_shade=True, name="DugoutWallPoster")
    import_asset("box", loc=(3.65, 2.35, cafe_floor_z), rot_z=math.radians(-18), target_height_m=0.62, col=col_ctx, apply_cel_shade=True, ground_obj=cafe_floor, embed=0.0, name="CafeSupplyCrate1")
    import_asset("box", loc=(3.75, 1.60, cafe_floor_z), rot_z=math.radians(12), target_height_m=0.52, col=col_ctx, apply_cel_shade=True, ground_obj=cafe_floor, embed=0.0, name="CafeSupplyCrate2")

    esp_z = cafe_floor_z + 1.19
    esp_parts = [
        create_mesh_box("EspressoBody", (0.82, 0.54, 0.58), loc=(1.95, 1.12, esp_z), mat=mat_chrome, col=col_hero, bevel=0.05),
        create_mesh_box("EspressoGroupHead", (0.76, 0.32, 0.20), loc=(1.95, 0.96, esp_z + 0.45), mat=mat_rust, col=col_hero, bevel=0.03),
        create_mesh_cylinder("EspressoDial", 0.075, 0.05, segments=10, loc=(1.72, 0.82, esp_z + 0.36), rot=(math.radians(90), 0, 0), mat=mat_thermo_w, col=col_hero, pivot_bottom=False),
        create_mesh_cylinder("EspressoCupWarm", 0.07, 0.12, segments=10, loc=(2.15, 1.12, esp_z + 0.58), mat=mat_thermo_w, col=col_hero),
    ]
    animate_assembly(esp_parts, start_f=CUES["rumah_kafe"] - 18, dur_f=16, stagger_f=2)

    # PHYSICAL INTERACTION #1: CHILD_OF CONSTRAINTS ON FROSTY ICED COFFEE GLASS
    # In SD mode add +0.002m crisp seated clearance above countertop (-4.210m) -> ZERO BVH overlap across all 42 slide frames!
    glass_z = esp_z + (0.002 if enable_sd_upgrade else 0.0)
    jack_hand_ref = bpy.data.objects.new("JackPushHand_Ref", None)
    col_fx.objects.link(jack_hand_ref)
    for f, loc_j in [(720, (0.78, 1.18, glass_z)), (756, (0.74, 1.12, glass_z)), (774, (0.40, 1.00, glass_z)), (790, (0.48, 1.18, glass_z))]:
        jack_hand_ref.location = loc_j
        jack_hand_ref.keyframe_insert("location", frame=f)

    raka_hand_ref = bpy.data.objects.new("RakaCatchHand_Ref", None)
    col_fx.objects.link(raka_hand_ref)
    for f, loc_r in [(720, (-0.64, 0.86, glass_z)), (802, (-0.64, 0.86, glass_z)), (818, (-0.70, 0.72, glass_z + 0.18)), (840, (-0.70, 0.72, glass_z + 0.16))]:
        raka_hand_ref.location = loc_r
        raka_hand_ref.keyframe_insert("location", frame=f)

    iced_glass = bpy.data.objects.new("IcedCoffeeGlass", None)
    col_hero.objects.link(iced_glass)
    create_mesh_cylinder("IcedGlassCup", 0.088, 0.27, segments=14, loc=(0, 0, 0), mat=mat_glass, col=col_hero, radius_top=0.112).parent = iced_glass
    create_mesh_cylinder("IcedCoffeeFill", 0.078, 0.21, segments=12, loc=(0, 0, 0.02), mat=mat_coffee, col=col_fx, radius_top=0.098).parent = iced_glass
    create_mesh_box("IcedCube1", (0.055, 0.055, 0.055), loc=(-0.02, 0.01, 0.19), rot=(0.4, 0.3, 0.5), mat=mat_thermo_w, col=col_fx, bevel=0.01).parent = iced_glass
    create_mesh_cylinder("IcedStraw", 0.014, 0.34, segments=8, loc=(0.03, 0.0, 0.06), rot=(0, math.radians(16), 0), mat=mat_straw, col=col_hero).parent = iced_glass

    con_j = iced_glass.constraints.new("CHILD_OF")
    con_j.name = "ChildOf_JackHand"
    con_j.target = jack_hand_ref
    con_j.inverse_matrix = Matrix.Identity(4)

    con_r = iced_glass.constraints.new("CHILD_OF")
    con_r.name = "ChildOf_RakaHand"
    con_r.target = raka_hand_ref
    con_r.inverse_matrix = Matrix.Identity(4)

    iced_glass.location = (0.0, 0.0, 0.0)
    iced_glass.keyframe_insert("location", frame=720)
    iced_glass.keyframe_insert("location", frame=773)
    con_j.influence = 1.0; con_j.keyframe_insert("influence", frame=720); con_j.keyframe_insert("influence", frame=773)
    con_r.influence = 0.0; con_r.keyframe_insert("influence", frame=720); con_r.keyframe_insert("influence", frame=802)

    con_j.influence = 0.0; con_j.keyframe_insert("influence", frame=774)
    p0 = (0.40, 1.00, glass_z)
    p1 = (-0.64, 0.86, glass_z)
    for f in range(774, 803, 2):
        u = (f - 774) / float(802 - 774)
        w = ease_out_expo(u)
        iced_glass.location = (p0[0] + (p1[0] - p0[0]) * w, p0[1] + (p1[1] - p0[1]) * w, glass_z)
        iced_glass.keyframe_insert("location", frame=f)

    con_r.influence = 1.0; con_r.keyframe_insert("influence", frame=803); con_r.keyframe_insert("influence", frame=END_F)
    iced_glass.location = (0.0, 0.0, 0.0)
    iced_glass.keyframe_insert("location", frame=803)
    iced_glass.keyframe_insert("location", frame=END_F)
    _set_constant_fcurves(iced_glass, "influence")
    if iced_glass.animation_data and iced_glass.animation_data.action:
        for fc in iced_glass.animation_data.action.fcurves:
            if fc.data_path == "location":
                for kp in fc.keyframe_points:
                    if int(round(kp.co.x)) in (773, 802):
                        kp.interpolation = "CONSTANT"

    make_safe_3d_plaque("OpalCafeMenu", "OPAL CAFE\nICED COFFEE\nESPRESSO", (-0.85, 4.95, cafe_floor_z + 2.42), "#22262E", "#FFE596", col_ctx, max_width_m=1.45, border_hex="#8C5A34")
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

    for sx in (0.55, 1.35, 2.05):
        create_mesh_cylinder(f"BarStoolLeg_{sx}", 0.045, 0.72, segments=8, loc=(sx, 0.25, cafe_floor_z), mat=mat_dark, col=col_ctx)
        create_mesh_cylinder(f"BarStoolBase_{sx}", 0.20, 0.05, segments=10, loc=(sx, 0.25, cafe_floor_z), mat=mat_dark, col=col_ctx)
        create_mesh_cylinder(f"BarStoolSeat_{sx}", 0.24, 0.11, segments=12, loc=(sx, 0.25, cafe_floor_z + 0.72), mat=mat_leather, col=col_ctx)

    create_mesh_box("VintageSofaSeat", (2.3, 0.94, 0.50), loc=(-3.25, 3.1, cafe_floor_z), rot=(0, 0, math.radians(24)), mat=mat_leather, col=col_ctx, bevel=0.14)
    create_mesh_box("VintageSofaBack", (2.3, 0.32, 0.95), loc=(-3.50, 3.45, cafe_floor_z + 0.25), rot=(0, 0, math.radians(24)), mat=mat_leather, col=col_ctx, bevel=0.12)
    create_mesh_cylinder("SideTableTop", 0.54, 0.08, segments=14, loc=(-2.55, 2.00, cafe_floor_z + 0.68), mat=mat_bar_top, col=col_ctx)
    create_mesh_cylinder("SideTableLeg", 0.06, 0.68, segments=8, loc=(-2.55, 2.00, cafe_floor_z), mat=mat_dark, col=col_ctx)
    create_mesh_cylinder("TableCup1", 0.06, 0.14, segments=8, loc=(-2.65, 1.95, cafe_floor_z + 0.76), mat=mat_thermo_w, col=col_ctx)
    create_mesh_cylinder("TableCup2", 0.06, 0.14, segments=8, loc=(-2.42, 2.08, cafe_floor_z + 0.76), mat=mat_rust, col=col_ctx)

    # 4) INSTANCED REAL GLB MICRO CLUTTER (Spinifex grass + sandstone pebbles snapped via ray_cast!)
    scatter_asset_instances(
        ["grass_wispy", "tall_grass"], surf,
        cluster_centers=[(-4.5, 1.8), (-2.0, 4.8), (3.8, 4.6), (5.5, 1.6), (-5.5, 6.2)],
        per_cluster=5, cluster_radius=2.0, scale_range=(0.85, 1.15), target_height_m=0.44,
        col=col_clut, apply_cel_shade=True, tint_hex="#B59848", tint_strength=0.65,
        seed=22, embed=0.04, name_prefix="Spinifex",
    )
    scatter_asset_instances(
        ["pebble_round", "pebble_square"], cafe_floor,
        cluster_centers=[(-4.4, 1.5), (-4.0, 4.4), (4.2, 2.2), (4.0, 4.2)],
        per_cluster=5, cluster_radius=0.85, scale_range=(0.85, 1.15), target_height_m=0.09,
        col=col_clut, apply_cel_shade=True, tint_hex="#C98052", tint_strength=0.55,
        path_exclusion_fn=lambda x, y: abs(x) < 2.6, seed=23, embed=0.01, name_prefix="CafeStone",
    )

    toss_opal = create_mesh_ellipsoid("HeroTossedOpal", (0.16, 0.14, 0.18), subdiv=1, loc=(0.65, 1.1, cafe_floor_z + 1.35), mat=mat_opal_c, col=col_fx)
    set_visibility_window(toss_opal, show_frame=836)
    toss_opal.location = (0.65, 1.0, cafe_floor_z + 1.45); toss_opal.scale = (0.2, 0.2, 0.2)
    toss_opal.keyframe_insert("location", frame=836); toss_opal.keyframe_insert("scale", frame=836)
    toss_opal.location = (0.50, -1.6, -2.5); toss_opal.rotation_euler = (4.2, 6.0, 2.8); toss_opal.scale = (2.4, 2.4, 2.4)
    toss_opal.keyframe_insert("location", frame=862); toss_opal.keyframe_insert("rotation_euler", frame=862); toss_opal.keyframe_insert("scale", frame=862)

    # ========================================================================
    # SD_COOBER TECHNICAL ARTIST UPGRADE PASS (100% REVERSIBLE, ZERO TIMING CHANGE!)
    # ========================================================================
    if enable_sd_upgrade:
        col_sd = ensure_collection("SD_Coober")

        # --- 0. EEVEE NEXT LIGHTING, RAYTRACING/HORIZON SCAN AO, FILTER SIZE 1.0 (BUTIR 3!) ---
        scene.render.filter_size = 1.0  # Sharp clean 3D text & sandstone edges!
        ee = scene.eevee
        ee.use_shadows = True
        ee.use_soft_shadows = True
        ee.shadow_resolution_scale = 1.0
        ee.shadow_ray_count = 2
        ee.shadow_step_count = 6
        ee.use_gtao = True
        ee.gtao_distance = 1.10
        ee.gtao_quality = 0.65
        ee.use_raytracing = True
        ee.ray_tracing_method = "PROBE"
        ee.fast_gi_method = "AMBIENT_OCCLUSION_ONLY"
        ee.fast_gi_distance = 1.25

        # --- 1. DISTINCT PBR MATERIALS (BUDGET KONTRAS: CALM FLOOR & CEILING < COUNTER < SIGNAGE & CHARACTERS!) ---
        sd_floor_mat = _make_sd_coober_floor_material("SD_CooberStoneFloorMat")
        sd_wall_mat = _make_sd_dugout_wall_material("SD_DugoutSandstoneWallMat")
        sd_wood_top_mat = _make_sd_counter_wood_material("SD_BarCounterTopWoodMat", "#B27442", "#683B1E", satin_top=True)
        sd_wood_front_mat = _make_sd_counter_wood_material("SD_BarCounterFrontWoodMat", "#683F26", "#402516", satin_top=False)
        sd_beam_timber_mat = _make_sd_dark_timber_material("SD_CaveTimberBeamMat", "#3E2618", "#2B1910")
        sd_iron_mat = _make_sd_metal_material("SD_WroughtIronMat", "#3A3F48", "#6C7480", metallic=0.86, rough_lo=0.26, rough_hi=0.50)
        sd_galv_mat = _make_sd_metal_material("SD_VentDuctGalvMat", "#666E78", "#9098A2", metallic=0.80, rough_lo=0.38, rough_hi=0.58)
        sd_brass_mat = _make_sd_metal_material("SD_BrushedBrassMat", "#B48036", "#D4B26C", metallic=0.86, rough_lo=0.26, rough_hi=0.46)
        sd_copper_mat = _make_sd_metal_material("SD_BurnishedCopperMat", "#984C2E", "#C0744C", metallic=0.84, rough_lo=0.28, rough_hi=0.48)
        sd_chrome_mat = _make_sd_metal_material("SD_BrushedChromeMat", "#B4BEC8", "#D8E0E8", metallic=0.90, rough_lo=0.20, rough_hi=0.36)
        sd_leather_a = make_toon_material("SD_SaddleLeatherMat", "#76361E", tex_type="painted", tex_scale=3.2, shadow_factor=0.30, highlight_boost=0.18, roughness=0.52)
        sd_leather_b = make_toon_material("SD_DarkEspressoLeatherMat", "#4C2B1E", tex_type="painted", tex_scale=3.2, shadow_factor=0.28, highlight_boost=0.16, roughness=0.56)
        sd_canvas_mat = make_toon_material("SD_CanvasBagMat", "#A28662", tex_type="fabric", tex_scale=5.0, shadow_factor=0.34, roughness=0.88)
        sd_burlap_mat = make_toon_material("SD_BurlapSackMat", "#A6845C", tex_type="fabric", tex_scale=6.5, shadow_factor=0.36, roughness=0.92)
        sd_rope_mat = make_toon_material("SD_SackRopeMat", "#C4A476", tex_type="fabric", tex_scale=8.0, shadow_factor=0.35, roughness=0.90)
        sd_velvet_mat = make_toon_material("SD_DisplayVelvetMat", "#221C26", tex_type="fabric", tex_scale=6.0, shadow_factor=0.30, roughness=0.92)
        sd_rug_mat = _make_sd_rug_material("SD_OutbackKilimRugMat")
        sd_contact_mat = _make_sd_radial_decal_material("SD_ContactShadowMat", "#120A07", max_alpha=0.56)
        sd_spill_mat = _make_sd_radial_decal_material("SD_FloorSpillDecalMat", "#2E1B12", max_alpha=0.20)
        sd_scuff_mat = _make_sd_radial_decal_material("SD_FloorDustScuffMat", "#7A543D", max_alpha=0.14)
        sd_haze_mat = _make_sd_soft_light_cone_material("SD_WarmLampHazeMat", "#FFD07A", strength=0.92, max_alpha=0.034)
        sd_shaft_mat = _make_sd_soft_light_cone_material("SD_LightShaftHazeMat", "#FFE2A8", strength=0.85, max_alpha=0.028)
        sd_bulb_mat = make_toon_material("SD_EdisonBulbMat", "#FFCA6A", emit_strength=2.2)
        sd_lantern_glow_mat = make_toon_material("SD_LanternAmberMat", "#E89B42", emit_strength=0.38)  # Tamed Putaran 2 -> ZERO hotspot!
        sd_dust_mat = make_toon_material("SD_DustMoteMat", "#FFE6B0", emit_strength=0.65, alpha=0.32)
        sd_opal_a = _make_sd_opal_crystal_material("SD_OpalCrystalTeal", hue_shift=0.0)
        sd_opal_b = _make_sd_opal_crystal_material("SD_OpalCrystalViolet", hue_shift=1.0)
        sd_niche_glass = make_toon_material("SD_NicheShowcaseGlass", "#DDF2FA", emit_strength=0.10, alpha=0.20)
        sd_chalk_mat = make_toon_material("SD_ChalkboardSlateMat", "#242A30", tex_type="painted", tex_scale=4.0, shadow_factor=0.36, roughness=0.86)
        sd_ceramic_w = make_toon_material("SD_CeramicMugCreamMat", "#DDD2BE", tex_type="painted", highlight_boost=0.22, roughness=0.30)
        sd_ceramic_t = make_toon_material("SD_CeramicMugRustMat", "#AD4B2E", tex_type="painted", highlight_boost=0.20, roughness=0.34)
        sd_glass_amber = make_toon_material("SD_BottleAmberMat", "#964814", emit_strength=0.12, alpha=0.82)
        sd_glass_green = make_toon_material("SD_BottleEmeraldMat", "#1D6038", emit_strength=0.12, alpha=0.82)
        sd_glass_clear = make_toon_material("SD_BottleClearMat", "#C4E2EC", emit_strength=0.14, alpha=0.54)
        sd_glass_ruby = make_toon_material("SD_BottleRubyMat", "#842026", emit_strength=0.12, alpha=0.84)
        sd_label_cream = make_toon_material("SD_BottleLabelMat", "#E2D2B6", tex_type="painted", roughness=0.78)

        # Apply calm compacted sandstone flagstone floor + smooth closed sandstone vault (NO cellular/Voronoi displace!)
        cafe_floor.data.materials.clear(); cafe_floor.data.materials.append(sd_floor_mat)
        _hide_reversible(cave_obj)
        _build_sd_displaced_sandstone_cave("SD_DugoutSandstoneCave", cafe_floor_z, sd_wall_mat, col_sd)

        # Hide low-poly legacy OpalSample_0..5 hexagons reversibly (replaced by smooth faceted opal showcases in niches!)
        for og in opal_gems:
            _hide_reversible(og)

        # --- 1B. DUGOUT CAVE ARCHITECTURAL DETAILS (DARKENED STRUCTURAL TIMBER ARCHES + CURVED RIBS + NICHES + FAR-SIDE LIGHT SHAFT!) ---
        for ai, ay in enumerate((-0.35, 2.35, 4.18)):
            _build_sd_cave_timber_arch(ai, ay, cafe_floor_z, sd_beam_timber_mat, sd_iron_mat, col_sd)

        # 2 Recessed Carved Sandstone Wall Niches with Illuminated Opal Display Cases
        _build_sd_wall_niche_opal("L", (-2.68, 4.46, cafe_floor_z + 1.56), sd_beam_timber_mat, sd_velvet_mat, sd_niche_glass, sd_opal_a, sd_opal_b, col_sd)
        _build_sd_wall_niche_opal("R", ( 2.74, 4.46, cafe_floor_z + 1.56), sd_beam_timber_mat, sd_velvet_mat, sd_niche_glass, sd_opal_b, sd_opal_a, col_sd)

        # 2 Gentle Industrial Caged Wall Sconces flanking the back wall above the niches (tamed -> zero white ceiling bloom!)
        for stag, sx in (("L", -2.68), ("R", 2.74)):
            sy, sz = 4.42, cafe_floor_z + 2.46
            create_mesh_cylinder(f"SD_WallSconceBack_{stag}", 0.08, 0.04, segments=10, loc=(sx, sy + 0.04, sz), rot=(math.radians(90), 0, 0), mat=sd_iron_mat, col=col_sd, pivot_bottom=False)
            create_mesh_cylinder(f"SD_WallSconceCage_{stag}", 0.095, 0.16, segments=10, loc=(sx, sy - 0.06, sz - 0.06), mat=sd_copper_mat, col=col_sd, radius_top=0.05)
            sb = create_mesh_ellipsoid(f"SD_WallSconceBulb_{stag}", (0.040, 0.040, 0.058), subdiv=1, loc=(sx, sy - 0.06, sz - 0.08), mat=sd_lantern_glow_mat, col=col_sd)
            sb.visible_shadow = False
            wl_d = bpy.data.lights.new(f"SD_WallSconceLight_{stag}", type="POINT")
            wl_d.energy = 24.0; wl_d.color = (1.0, 0.72, 0.38); wl_d.shadow_soft_size = 0.24
            wl_o = bpy.data.objects.new(f"SD_WallSconceLight_{stag}", wl_d)
            wl_o.location = (sx, sy - 0.14, sz - 0.10)
            col_sd.objects.link(wl_o)

        # Antique Crossed Opal Miner Pickaxe & Shovel mounted on left sandstone wall
        create_mesh_cylinder("SD_MinerPickHandle", 0.022, 0.92, segments=8, loc=(-3.20, 4.28, cafe_floor_z + 1.65), rot=(0, math.radians(34), 0), mat=sd_beam_timber_mat, col=col_sd, pivot_bottom=False)
        create_mesh_box("SD_MinerPickHead", (0.52, 0.05, 0.07), loc=(-2.95, 4.26, cafe_floor_z + 1.98), rot=(0, math.radians(-56), 0), mat=sd_iron_mat, col=col_sd, bevel=0.012, pivot_bottom=False)
        create_mesh_cylinder("SD_MinerShovelHandle", 0.020, 0.96, segments=8, loc=(-3.20, 4.26, cafe_floor_z + 1.65), rot=(0, math.radians(-32), 0), mat=sd_beam_timber_mat, col=col_sd, pivot_bottom=False)
        create_mesh_box("SD_MinerShovelBlade", (0.24, 0.03, 0.30), loc=(-3.48, 4.24, cafe_floor_z + 1.24), rot=(0, math.radians(-32), 0), mat=sd_iron_mat, col=col_sd, bevel=0.008, pivot_bottom=False)

        # Overhead Galvanized Dugout Ventilation Duct Pipe running neatly along upper-right vault
        create_mesh_cylinder("SD_CaveVentPipe", 0.16, 6.8, segments=14, loc=(2.48, 1.85, cafe_floor_z + 3.24), rot=(math.radians(90), 0, 0), mat=sd_galv_mat, col=col_sd, pivot_bottom=False)
        for vi, vy in enumerate((-0.8, 0.8, 2.4, 4.0)):
            create_mesh_cylinder(f"SD_CaveVentCollar_{vi}", 0.185, 0.08, segments=14, loc=(2.48, vy, cafe_floor_z + 3.24), rot=(math.radians(90), 0, 0), mat=sd_iron_mat, col=col_sd, pivot_bottom=False)
            create_mesh_box(f"SD_CaveVentStrap_{vi}", (0.04, 0.05, 0.42), loc=(2.48, vy, cafe_floor_z + 3.42), mat=sd_iron_mat, col=col_sd, bevel=0.004)

        # Butir 5 (Putaran 2) — Subtle Atmospheric Light Shaft & Dust Motes STRICTLY on the FAR RIGHT SIDE (100% clear of OPAL CAFE sign in 2D at 1A & 1B!)
        shaft = create_mesh_cylinder(
            "SD_LightShaft_Main", 0.68, 3.45, segments=20,
            loc=(2.95, 3.35, cafe_floor_z + 0.15), rot=(math.radians(4), math.radians(-8), 0),
            mat=sd_shaft_mat, col=col_sd, radius_top=0.22, smooth=True,
        )
        shaft.visible_shadow = False
        d_rng = random.Random(808)
        for di in range(14):
            dx = d_rng.uniform(2.35, 3.15)   # Strictly inside far-right light shaft, 0% 2D overlap with OPAL CAFE sign!
            dy = d_rng.uniform(2.85, 4.00)
            dz = cafe_floor_z + d_rng.uniform(1.15, 2.95)
            dr = d_rng.uniform(0.005, 0.009)
            dm = create_mesh_ellipsoid(f"SD_DustMote_{di:02d}", (dr, dr, dr), subdiv=1, loc=(dx, dy, dz), mat=sd_dust_mat, col=col_sd)
            dm.visible_shadow = False

        # --- 2. REVERSIBLY REPLACE BAR COUNTER, IRON FOOT RAIL & STOOLS (ZERO CLIPPING + STOOLS SEATED ON KILIM RUG!) ---
        for old_n in ("BarCounterBase", "BarCounterTop", "BarFootRail"):
            _hide_reversible(bpy.data.objects.get(old_n))
        for rx in (-1.3, -0.7, -0.1, 0.5, 1.1, 1.7, 2.2):
            _hide_reversible(bpy.data.objects.get(f"BarPanelRib_{rx}"))
        for sx in (0.55, 1.35, 2.05):
            for pfx in ("BarStoolLeg_", "BarStoolBase_", "BarStoolSeat_"):
                _hide_reversible(bpy.data.objects.get(f"{pfx}{sx}"))
        for ep in esp_parts:
            _hide_reversible(ep)

        # Clean Bar Counter: base Y=0.88..1.48 (12cm clear of Raka Y=0.76, 8cm clear of Jack Y=1.56!),
        # beveled satin Red Gum top Y=0.80..1.54 (4cm clear of Raka, 2cm clear of Jack, top Z = -4.210m = esp_z!)
        create_mesh_box("SD_BarCounterBase", (3.76, 0.60, 1.05), loc=(0.56, 1.18, cafe_floor_z), mat=sd_wood_front_mat, col=col_sd, bevel=0.010)
        create_mesh_box("SD_BarCounterPlinth", (3.84, 0.66, 0.11), loc=(0.56, 1.18, cafe_floor_z), mat=sd_iron_mat, col=col_sd, bevel=0.008)
        create_mesh_box("SD_BarCounterTop", (3.98, 0.74, 0.14), loc=(0.56, 1.17, cafe_floor_z + 1.05), mat=sd_wood_top_mat, col=col_sd, bevel=0.012)
        for rx in (-1.18, -0.60, -0.02, 0.56, 1.14, 1.72, 2.30):
            create_mesh_box(f"SD_BarPanelRib_{rx}", (0.065, 0.036, 0.90), loc=(rx, 0.87, cafe_floor_z + 0.11), mat=sd_wood_front_mat, col=col_sd, bevel=0.006)
        create_mesh_box("SD_BarTrimRail", (3.78, 0.025, 0.045), loc=(0.56, 0.875, cafe_floor_z + 0.98), mat=sd_brass_mat, col=col_sd, bevel=0.005)
        create_mesh_cylinder("SD_BarFootRail", 0.026, 3.68, segments=12, loc=(0.56, 0.81, cafe_floor_z + 0.21), rot=(0, math.radians(90), 0), mat=sd_iron_mat, col=col_sd, pivot_bottom=False)
        for bx in (-1.10, -0.25, 0.60, 1.45, 2.25):
            create_mesh_cylinder(f"SD_BarRailBracket_{bx}", 0.016, 0.10, segments=8, loc=(bx, 0.85, cafe_floor_z + 0.21), rot=(math.radians(90), 0, 0), mat=sd_brass_mat, col=col_sd, pivot_bottom=False)

        # Butir 3 (Putaran 2) — Single Small Kilim Rug STRICTLY under the 3 stools (`thickness=0.008m`), with stools seated ON TOP (`+0.0085m` -> ZERO penetration, 0.5mm exact contact!)
        rug_h = 0.008
        stool_z = cafe_floor_z + rug_h + 0.0005  # Exact seated resting plane on top of kilim rug (Tests B & C PASS!)
        create_mesh_box("SD_FloorRug_Bar", (2.18, 0.88, rug_h), loc=(0.94, 0.32, cafe_floor_z), mat=sd_rug_mat, col=col_sd, bevel=0.0025)
        _build_sd_bar_stool(0, (0.16, 0.30), stool_z,  14.0, sd_leather_a, sd_iron_mat, sd_brass_mat, col_sd, seat_h=0.71, has_back=False)
        _build_sd_bar_stool(1, (0.84, 0.34), stool_z, -22.0, sd_wood_top_mat, sd_iron_mat, sd_brass_mat, col_sd, seat_h=0.74, has_back=False)
        _build_sd_bar_stool(2, (1.72, 0.32), stool_z,  24.0, sd_leather_b, sd_iron_mat, sd_brass_mat, col_sd, seat_h=0.72, has_back=True)

        # --- 3. PENDANT LAMPS WITH ULTRA-SOFT POOLS OF LIGHT (BUDGET KONTRAS: FLOOR P99 < 0.92, MAX < 0.97!) ---
        for idx in range(3):
            for pfx in ("TungstenCafeLight_", "LampCord_", "LampShade_", "LampBulb_"):
                _hide_reversible(bpy.data.objects.get(f"{pfx}{idx}"))

        create_mesh_box("SD_LampJunctionBox", (0.24, 0.18, 0.08), loc=(0.98, 1.05, cafe_floor_z + 3.74), mat=sd_iron_mat, col=col_sd, bevel=0.008)
        lamp_xs = (-1.45, 0.98, 2.15)
        for idx, lx in enumerate(lamp_xs):
            ly, lz = 1.05, -2.14  # >1.50m above Raka's cowboy hat (-3.66m) & cleanly above OPAL CAFE sign!
            create_mesh_cylinder(f"SD_LampCord_{idx}", 0.014, 0.62, segments=8, loc=(lx, ly, lz + 0.14), mat=sd_iron_mat, col=col_sd)
            if abs(lx - 0.98) > 0.2:
                _build_catenary_cable(f"SD_LampCable_{idx}", (0.98, ly, cafe_floor_z + 3.72), (lx, ly, cafe_floor_z + 3.68), 0.12, 0.010, sd_iron_mat, col_sd)
            create_mesh_cylinder(f"SD_LampCap_{idx}", 0.060, 0.10, segments=10, loc=(lx, ly, lz + 0.12), mat=sd_brass_mat, col=col_sd)
            create_mesh_cylinder(f"SD_LampShade_{idx}", 0.29, 0.20, segments=16, loc=(lx, ly, lz - 0.04), mat=sd_copper_mat, col=col_sd, radius_top=0.085)
            create_mesh_cylinder(f"SD_LampInner_{idx}", 0.26, 0.035, segments=14, loc=(lx, ly, lz - 0.03), mat=sd_brass_mat, col=col_sd, radius_top=0.13)
            bulb = create_mesh_ellipsoid(f"SD_LampBulb_{idx}", (0.056, 0.056, 0.082), subdiv=2, loc=(lx, ly, lz - 0.08), mat=sd_bulb_mat, col=col_sd)
            bulb.visible_shadow = False

            # Wide long-falloff soft SPOT Light (`spot_size=82 deg, spot_blend=0.90`, reduced energy 215/215/175W -> ZERO harsh lines or floor clip!)
            sp_d = bpy.data.lights.new(f"SD_LampSpot_{idx}", type="SPOT")
            sp_d.energy = 215.0 if idx != 2 else 175.0
            sp_d.color = (1.0, 0.76, 0.46)
            sp_d.spot_size = math.radians(82.0)
            sp_d.spot_blend = 0.90
            sp_d.shadow_soft_size = 0.28
            sp_o = bpy.data.objects.new(f"SD_LampSpot_{idx}", sp_d)
            sp_o.location = (lx, ly, lz - 0.12)
            sp_o.rotation_euler = (math.radians(-4.0), 0.0, 0.0)
            col_sd.objects.link(sp_o)

            cone = create_mesh_cylinder(
                f"SD_LightCone_{idx}", 1.12, 2.38, segments=24,
                loc=(lx, ly, lz - 2.42), mat=sd_haze_mat, col=col_sd, radius_top=0.20, smooth=True,
            )
            cone.visible_shadow = False

        # Warm ambient bounce on back wall shelves (subtle -> never competes with OPAL CAFE!)
        sh_ld = bpy.data.lights.new("SD_BackShelfGlow", type="AREA")
        sh_ld.energy = 100.0; sh_ld.color = (1.0, 0.76, 0.44); sh_ld.size = 3.8; sh_ld.size_y = 0.45
        sh_lo = bpy.data.objects.new("SD_BackShelfGlow", sh_ld)
        sh_lo.location = (0.15, 4.35, cafe_floor_z + 2.20)
        sh_lo.rotation_euler = (math.radians(78.0), 0.0, 0.0)
        col_sd.objects.link(sh_lo)

        # Clean separation rim + horizontal key-fill illuminating Jack, Raka & OPAL CAFE sign (dominates Squint & Grayscale hierarchy!)
        rim_d = bpy.data.lights.new("SD_CharRimLight", type="AREA")
        rim_d.energy = 95.0; rim_d.color = (1.0, 0.85, 0.64); rim_d.size = 2.6
        rim_o = bpy.data.objects.new("SD_CharRimLight", rim_d)
        rim_o.location = (-0.20, 2.95, cafe_floor_z + 2.55)
        rim_o.rotation_euler = (math.radians(56.0), 0.0, math.radians(180.0))
        col_sd.objects.link(rim_o)

        face_d = bpy.data.lights.new("SD_FaceFillLight", type="AREA")
        face_d.energy = 125.0; face_d.color = (1.0, 0.90, 0.76); face_d.size = 2.4; face_d.size_y = 1.4
        face_o = bpy.data.objects.new("SD_FaceFillLight", face_d)
        face_o.location = (-0.15, -1.65, cafe_floor_z + 2.02)
        face_o.rotation_euler = (math.radians(86.0), 0.0, 0.0)
        col_sd.objects.link(face_o)

        # Shadowless wide UPWARD warm dugout bounce so smooth ceiling holds calm mean 0.25..0.40 & p95-p5 < 0.25 with ZERO floor energy added!
        cb_d = bpy.data.lights.new("SD_CeilingWarmBounce", type="AREA")
        cb_d.energy = 78.0; cb_d.color = (1.0, 0.80, 0.58); cb_d.size = 8.0; cb_d.size_y = 6.5
        cb_d.use_shadow = False
        cb_o = bpy.data.objects.new("SD_CeilingWarmBounce", cb_d)
        cb_o.location = (0.0, 1.40, cafe_floor_z + 1.55)
        cb_o.rotation_euler = (math.pi, 0.0, 0.0)  # Points strictly +Z upward!
        col_sd.objects.link(cb_o)

        # Gentle broad floor shadow lift keeping dark shadow corners warm umber (p1 > 0.03, zero pure black crush!)
        fl_d = bpy.data.lights.new("SD_FloorShadowLift", type="AREA")
        fl_d.energy = 32.0; fl_d.color = (1.0, 0.82, 0.62); fl_d.size = 6.0; fl_d.size_y = 5.0
        fl_d.use_shadow = False
        fl_o = bpy.data.objects.new("SD_FloorShadowLift", fl_d)
        fl_o.location = (0.0, -0.50, cafe_floor_z + 2.80)
        fl_o.rotation_euler = (0.0, 0.0, 0.0)
        col_sd.objects.link(fl_o)

        # --- 4. DETAILED COMMERCIAL ESPRESSO MACHINE & GRINDER (RIGHT END OF COUNTER, CLEAR OF GLASS SLIDE!) ---
        create_mesh_box("SD_EspressoBase", (0.76, 0.44, 0.07), loc=(1.88, 1.16, esp_z), mat=sd_iron_mat, col=col_sd, bevel=0.008)
        create_mesh_box("SD_EspressoBody", (0.72, 0.38, 0.44), loc=(1.88, 1.20, esp_z + 0.07), mat=sd_chrome_mat, col=col_sd, bevel=0.012)
        create_mesh_box("SD_EspressoCopperHood", (0.74, 0.40, 0.11), loc=(1.88, 1.19, esp_z + 0.48), mat=sd_copper_mat, col=col_sd, bevel=0.012)
        create_mesh_box("SD_EspressoDripGrate", (0.68, 0.14, 0.025), loc=(1.88, 0.99, esp_z + 0.065), mat=sd_chrome_mat, col=col_sd, bevel=0.004)
        for gx in (1.68, 2.06):
            create_mesh_cylinder(f"SD_EspressoGroup_{gx}", 0.055, 0.09, segments=12, loc=(gx, 1.00, esp_z + 0.36), mat=sd_brass_mat, col=col_sd)
            create_mesh_cylinder(f"SD_EspressoPortafilter_{gx}", 0.016, 0.16, segments=8, loc=(gx, 0.90, esp_z + 0.37), rot=(math.radians(82), 0, 0), mat=sd_wood_front_mat, col=col_sd, pivot_bottom=False)
            create_mesh_cylinder(f"SD_EspressoGauge_{gx}", 0.042, 0.024, segments=12, loc=(gx, 0.995, esp_z + 0.49), rot=(math.radians(90), 0, 0), mat=sd_ceramic_w, col=col_sd, pivot_bottom=False)
        # Steam wand + warming cups atop machine
        create_mesh_cylinder("SD_EspressoSteamWand", 0.009, 0.22, segments=8, loc=(1.54, 0.99, esp_z + 0.22), rot=(math.radians(18), math.radians(-16), 0), mat=sd_chrome_mat, col=col_sd)
        for ci, (cx, cy) in enumerate([(1.68, 1.18), (1.86, 1.22), (2.06, 1.16), (1.86, 1.22)]):
            cz = esp_z + 0.59 + (0.09 if ci == 3 else 0.0)
            create_mesh_cylinder(f"SD_EspressoWarmCup_{ci}", 0.045, 0.085, segments=10, loc=(cx, cy, cz), mat=sd_ceramic_w if ci % 2 == 0 else sd_ceramic_t, col=col_sd, radius_top=0.052)
        # Coffee bean grinder next to espresso machine
        create_mesh_box("SD_CoffeeGrinderBase", (0.20, 0.24, 0.28), loc=(2.38, 1.18, esp_z), mat=sd_iron_mat, col=col_sd, bevel=0.008)
        create_mesh_cylinder("SD_CoffeeGrinderHopper", 0.055, 0.22, segments=12, loc=(2.38, 1.18, esp_z + 0.28), mat=sd_glass_amber, col=col_sd, radius_top=0.115)

        # --- 5. COUNTER STORYTELLING PROPS (STRICTLY OUTSIDE GLASS SLIDE LANE X=-0.95..+1.10!) ---
        # Left counter edge (X=-1.35..-1.05): dirty used cup+saucer, half-drunk glass, wooden napkin box & tip jar!
        create_mesh_box("SD_CounterNapkinBox", (0.14, 0.10, 0.13), loc=(-1.28, 1.28, esp_z), rot=(0, 0, math.radians(16)), mat=sd_wood_front_mat, col=col_sd, bevel=0.006)
        create_mesh_cylinder("SD_CounterTipJar", 0.052, 0.14, segments=12, loc=(-1.12, 1.34, esp_z), mat=sd_glass_clear, col=col_sd, radius_top=0.046)
        create_mesh_cylinder("SD_UsedSaucer_L", 0.072, 0.012, segments=12, loc=(-1.18, 1.02, esp_z), mat=sd_ceramic_w, col=col_sd)
        create_mesh_cylinder("SD_UsedMug_L", 0.042, 0.095, segments=12, loc=(-1.18, 1.02, esp_z + 0.012), mat=sd_ceramic_t, col=col_sd, radius_top=0.048)
        create_mesh_cylinder("SD_UsedMugDregs_L", 0.040, 0.025, segments=10, loc=(-1.18, 1.02, esp_z + 0.02), mat=mat_coffee, col=col_sd)
        create_mesh_cylinder("SD_UsedGlass_L", 0.036, 0.125, segments=10, loc=(-1.32, 0.96, esp_z), mat=sd_glass_clear, col=col_sd, radius_top=0.044)
        # Right counter edge near espresso (X=1.24..1.42): syrup bottle, stacked coasters & mini tent menu!
        create_mesh_cylinder("SD_CounterSyrupBottle", 0.042, 0.26, segments=10, loc=(1.34, 1.32, esp_z), mat=sd_glass_amber, col=col_sd, radius_top=0.018)
        create_mesh_box("SD_CounterMiniMenu", (0.14, 0.08, 0.19), loc=(1.26, 1.12, esp_z), rot=(0, 0, math.radians(-18)), mat=sd_chalk_mat, col=col_sd, bevel=0.005)

        # --- 6. BACK WALL FULL MULTI-TIER BOTTLE SHELVES, CHALKBOARD MENU, PLANTS, FAIRY LIGHTS & 3D "OPAL CAFE" SIGN! ---
        _hide_reversible(bpy.data.objects.get("Plaque_OpalCafeMenu"))
        for sx in (0.75, 2.05, 3.35):
            _hide_reversible(bpy.data.objects.get(f"ShelfSide_{sx}"))
        for sz in (0.80, 1.48, 2.18):
            _hide_reversible(bpy.data.objects.get(f"ShelfPlank_{sz}"))
        for bi in range(6):
            _hide_reversible(bpy.data.objects.get(f"CafeBottle_{bi}"))
            _hide_reversible(bpy.data.objects.get(f"CafeMug_{bi}"))

        # Apply 3-LINE "OPAL CAFE / ICED COFFEE / ESPRESSO" 3D Signage (Putaran 2: Fredoka Bold + Fredoka Medium, OPAQUE solid fill, >=3% cap height!)
        build_sd_3d_sign(
            "SD_Plaque_OpalCafe", "coober_opal_cafe",
            loc=(-0.18, 4.52, cafe_floor_z + 2.66), col=col_sd,
            scale=1.38, rot_euler=(0.0, 0.0, 0.0), font_size=0.46,
            use_fade=False, crisp_bevel=0.0022,
        )

        # Full-Width Timber & Wrought-Iron Back Bar Shelving (X = -2.1 .. +2.5, Y = 4.72)
        for px in (-2.05, -0.55, 0.95, 2.45):
            create_mesh_cylinder(f"SD_BackShelfPost_{px}", 0.032, 2.52, segments=8, loc=(px, 4.75, cafe_floor_z), mat=sd_iron_mat, col=col_sd)
        for si, sz in enumerate((0.82, 1.42, 2.02)):
            create_mesh_box(f"SD_BackShelfPlank_{si}", (4.72, 0.42, 0.065), loc=(0.20, 4.75, cafe_floor_z + sz), mat=sd_wood_top_mat, col=col_sd, bevel=0.008)
        # Lower back-bar cabinet unit filling lower back wall cleanly!
        create_mesh_box("SD_BackCabinetBase", (4.68, 0.56, 0.82), loc=(0.20, 4.76, cafe_floor_z), mat=sd_wood_front_mat, col=col_sd, bevel=0.010)

        # 20 Varied Glass Bottles + Labels on Shelves 0 & 1 (Amber, Emerald, Ruby, Clear decanters!)
        b_rng = random.Random(422)
        b_mats = [sd_glass_amber, sd_glass_green, sd_glass_ruby, sd_glass_clear]
        for bi in range(20):
            row = 0 if bi < 12 else 1
            bx = -1.85 + (bi if row == 0 else (bi - 12)) * (0.37 if row == 0 else 0.34)
            if row == 1 and 0.85 <= bx <= 3.10:
                continue  # Leave clean pocket for glowing OpalSample gems!
            bh = b_rng.uniform(0.24, 0.38)
            br = b_rng.uniform(0.044, 0.064)
            bz = cafe_floor_z + (0.885 if row == 0 else 1.485)
            bm = b_mats[bi % len(b_mats)]
            create_mesh_cylinder(f"SD_ShelfBottleBody_{bi}", br, bh * 0.72, segments=10, loc=(bx, 4.68, bz), mat=bm, col=col_sd)
            create_mesh_cylinder(f"SD_ShelfBottleNeck_{bi}", br * 0.42, bh * 0.32, segments=8, loc=(bx, 4.68, bz + bh * 0.70), mat=bm, col=col_sd, radius_top=br * 0.32)
            create_mesh_cylinder(f"SD_ShelfBottleLabel_{bi}", br + 0.002, bh * 0.28, segments=10, loc=(bx, 4.68, bz + bh * 0.22), mat=sd_label_cream, col=col_sd)

        # Top Shelf Stacked Mugs, Coffee Bean Tins & Real GLB Potted Plants (`flower_pot_2`, `plant`)!
        for mi in range(8):
            mx = -1.75 + mi * 0.46
            create_mesh_cylinder(f"SD_ShelfMug_{mi}", 0.056, 0.125, segments=10, loc=(mx, 4.68, cafe_floor_z + 2.085), mat=sd_ceramic_w if mi % 2 == 0 else sd_ceramic_t, col=col_sd)
            if mi % 2 == 0:
                create_mesh_cylinder(f"SD_ShelfMugTop_{mi}", 0.052, 0.115, segments=10, loc=(mx + 0.01, 4.68, cafe_floor_z + 2.21), mat=sd_ceramic_t, col=col_sd)

        # Small Framed Chalkboard Menu on left back wall (cleanly visible behind Raka!)
        create_mesh_box("SD_ChalkMenuFrame", (0.98, 0.06, 1.24), loc=(-1.42, 4.62, cafe_floor_z + 1.98), mat=sd_wood_front_mat, col=col_sd, bevel=0.012, pivot_bottom=False)
        create_mesh_box("SD_ChalkMenuBoard", (0.86, 0.04, 1.12), loc=(-1.42, 4.59, cafe_floor_z + 1.98), mat=sd_chalk_mat, col=col_sd, bevel=0.006, pivot_bottom=False)
        for li in range(5):
            lw_bar = 0.62 if li == 0 else (0.50 if li % 2 else 0.40)
            create_mesh_box(f"SD_ChalkMenuLine_{li}", (lw_bar, 0.012, 0.032 if li == 0 else 0.022), loc=(-1.42, 4.56, cafe_floor_z + 2.34 - li * 0.16), mat=sd_label_cream, col=col_sd, bevel=0.002, pivot_bottom=False)

        # Real GLB Potted Plants on high shelf & foreground left corner (clear >0.55m of Raka!)
        import_asset("flower_pot_2", loc=(2.18, 4.66, cafe_floor_z + 2.085), rot_z=math.radians(-20), target_height_m=0.52, col=col_sd, apply_cel_shade=True, name="SD_ShelfPlant_R")
        import_asset("flower_pot", loc=(-2.00, 4.66, cafe_floor_z + 2.085), rot_z=math.radians(32), target_height_m=0.48, col=col_sd, apply_cel_shade=True, name="SD_ShelfPlant_L")
        import_asset("flower_pot", loc=(-1.78, 0.45, cafe_floor_z), rot_z=math.radians(18), target_height_m=0.58, col=col_sd, apply_cel_shade=True, ground_obj=cafe_floor, embed=0.0, name="SD_FG_PottedPlant")

        # Cozy Catenary Edison String Lights flanking LEFT & RIGHT upper dugout walls (>40cm clear of OPAL CAFE sign — ZERO stray dots!)
        for s_tag, x0, x1 in (("L", -3.65, -2.25), ("R", 1.95, 3.65)):
            _build_catenary_cable(f"SD_StringLightWire_{s_tag}", (x0, 4.48, cafe_floor_z + 3.40), (x1, 4.48, cafe_floor_z + 3.40), 0.14, 0.008, sd_iron_mat, col_sd)
            for fi in range(3):
                u = (fi + 0.5) / 3.0
                fx = x0 + u * (x1 - x0)
                fz = cafe_floor_z + 3.40 - 0.14 * 4.0 * u * (1.0 - u) - 0.04
                fb = create_mesh_ellipsoid(f"SD_StringBulb_{s_tag}_{fi}", (0.030, 0.030, 0.040), subdiv=1, loc=(fx, 4.48, fz), mat=sd_lantern_glow_mat, col=col_sd)
                fb.visible_shadow = False

        # --- 7. FOREGROUND LOWER-FRAME DRESSING & GROUNDING (PUTARAN 2: NO BLACK BOX, NO ENTRY RUG, TAMED LANTERN, CRISP CONTACT SHADOWS!) ---
        # Grounded Contact Shadow Decals: rug border + Raka/Jack/Counter/Bag/Crate/Sack on stone floor, Stools ON TOP of rug!
        for csn, csx, csy, csz_off, csrx, csry, csmat in [
            ("SD_ContactShadow_Rug",      0.94,  0.32, 0.001,  1.17, 0.52, sd_contact_mat),
            ("SD_ContactShadow_Raka",    -0.92,  0.52, 0.002,  0.46, 0.32, sd_contact_mat),
            ("SD_ContactShadow_Jack",     0.95,  1.80, 0.002,  0.48, 0.34, sd_contact_mat),
            ("SD_ContactShadow_Counter",  0.56,  0.92, 0.002,  2.02, 0.38, sd_contact_mat),
            ("SD_ContactShadow_Stool0",   0.16,  0.30, 0.0095, 0.30, 0.26, sd_contact_mat),
            ("SD_ContactShadow_Stool1",   0.84,  0.34, 0.0095, 0.30, 0.26, sd_contact_mat),
            ("SD_ContactShadow_Stool2",   1.72,  0.32, 0.0095, 0.30, 0.26, sd_contact_mat),
            ("SD_ContactShadow_Bag",     -1.02, -0.82, 0.002,  0.36, 0.24, sd_contact_mat),
            ("SD_ContactShadow_Crate",    0.44, -1.05, 0.002,  0.34, 0.30, sd_contact_mat),
            ("SD_ContactShadow_Sack",    -0.84, -2.06, 0.002,  0.30, 0.22, sd_contact_mat),
            ("SD_FloorDecal_Spill0",     -0.42, -1.22, 0.002,  0.32, 0.22, sd_spill_mat),
            ("SD_FloorDecal_Spill1",      0.52, -0.68, 0.002,  0.24, 0.20, sd_spill_mat),
            ("SD_FloorDecal_Scuff0",     -1.05, -0.45, 0.002,  0.44, 0.30, sd_scuff_mat),
            ("SD_FloorDecal_Scuff1",      0.22, -1.55, 0.002,  0.50, 0.32, sd_scuff_mat),
        ]:
            dec = create_mesh_box(csn, (csrx * 2.0, csry * 2.0, 0.0015), loc=(csx, csy, cafe_floor_z + csz_off), mat=csmat, col=col_sd, bevel=0.0)
            dec.visible_shadow = False

        # Foreground Left: Weathered Explorer Canvas Duffel Bag + Leather Straps (warm mid-tone #A28662 — zero black crush!)
        create_mesh_box("SD_FG_ExplorerBagBody", (0.56, 0.32, 0.28), loc=(-1.02, -0.82, cafe_floor_z), rot=(0, 0, math.radians(24)), mat=sd_canvas_mat, col=col_sd, bevel=0.055)
        create_mesh_box("SD_FG_ExplorerBagStrapL", (0.05, 0.34, 0.29), loc=(-1.16, -0.88, cafe_floor_z + 0.005), rot=(0, 0, math.radians(24)), mat=sd_leather_b, col=col_sd, bevel=0.008)
        create_mesh_box("SD_FG_ExplorerBagStrapR", (0.05, 0.34, 0.29), loc=(-0.88, -0.76, cafe_floor_z + 0.005), rot=(0, 0, math.radians(24)), mat=sd_leather_b, col=col_sd, bevel=0.008)
        create_mesh_cylinder("SD_FG_Bedroll", 0.085, 0.46, segments=10, loc=(-1.02, -0.82, cafe_floor_z + 0.31), rot=(0, math.radians(90), math.radians(24)), mat=sd_leather_a, col=col_sd, pivot_bottom=False)

        # Foreground Right: Real GLB Miner Wooden Crate (`box`) + Compact Tamed Amber Lantern (35% smaller, emit=0.38 -> ZERO hotspot!)
        import_asset("box", loc=(0.44, -1.05, cafe_floor_z), rot_z=math.radians(-18), target_height_m=0.38, col=col_sd, apply_cel_shade=True, ground_obj=cafe_floor, embed=0.0, name="SD_FG_OpalCrate")
        create_mesh_cylinder("SD_FG_MinerLanternBase", 0.048, 0.042, segments=10, loc=(0.48, -1.05, cafe_floor_z + 0.38), mat=sd_iron_mat, col=col_sd)
        create_mesh_cylinder("SD_FG_MinerLanternGlass", 0.036, 0.092, segments=10, loc=(0.48, -1.05, cafe_floor_z + 0.422), mat=sd_lantern_glow_mat, col=col_sd)
        create_mesh_cylinder("SD_FG_MinerLanternCap", 0.050, 0.030, segments=10, loc=(0.48, -1.05, cafe_floor_z + 0.514), mat=sd_copper_mat, col=col_sd, radius_top=0.020)

        # Near-Foreground Left (@25.5s bottom): Warm Mid-Tone Burlap Coffee Bean Sack (replaces pitch-black toolbox; NO entry mat!)
        create_mesh_box("SD_FG_CoffeeSackBody", (0.44, 0.30, 0.22), loc=(-0.84, -2.06, cafe_floor_z), rot=(0, 0, math.radians(-14)), mat=sd_burlap_mat, col=col_sd, bevel=0.068)
        create_mesh_cylinder("SD_FG_CoffeeSackNeck", 0.068, 0.075, segments=10, loc=(-0.64, -2.11, cafe_floor_z + 0.14), rot=(0, math.radians(78), math.radians(-14)), mat=sd_burlap_mat, col=col_sd, radius_top=0.092, pivot_bottom=False)
        create_mesh_cylinder("SD_FG_CoffeeSackRope", 0.062, 0.022, segments=10, loc=(-0.66, -2.105, cafe_floor_z + 0.14), rot=(0, math.radians(78), math.radians(-14)), mat=sd_rope_mat, col=col_sd, pivot_bottom=False)

        # --- 8. REVERSIBLY REPOSITION VINTAGE SOFA SO PATRONS npc_c1 & npc_c2 HAVE ZERO OVERLAP & 0.0m FLOOR CONTACT! ---
        _hide_reversible(bpy.data.objects.get("VintageSofaSeat"))
        _hide_reversible(bpy.data.objects.get("VintageSofaBack"))
        create_mesh_box("SD_VintageSofaSeat", (2.3, 0.88, 0.48), loc=(-3.55, 3.65, cafe_floor_z), rot=(0, 0, math.radians(24)), mat=sd_leather_a, col=col_sd, bevel=0.10)
        create_mesh_box("SD_VintageSofaBack", (2.3, 0.30, 0.92), loc=(-3.78, 3.98, cafe_floor_z + 0.22), rot=(0, 0, math.radians(24)), mat=sd_leather_a, col=col_sd, bevel=0.09)

    # 5) THIN GREASE PENCIL LINE ART
    setup_grease_pencil_line_art(scene, col_hero, col_ctx, hero_thickness=3, ctx_thickness=1)

    # 6) CONTINUOUS 3D CAMERA RIG
    cam_obj, _ = build_animated_camera(scene, CAMERA_KEYFRAMES, START_F, END_F)

    # 7) UNIFORM 2.5D PYTHON CHARACTERS & CAFE PATRON NPCs
    lipsync = load_vo_lipsync(fps=30)

    def raka_state(f: int):
        t = f / 30.0
        mo = lipsync[f] if f < len(lipsync) else 0.0
        if f < 796:
            return {"pos": (-0.92, 0.52, cafe_floor_z), "facing_yaw": 62.0, "animation": "free", "torso_lean_deg": 5.0, "sweat_drop": f < 776, "eyes": "starry", "mouth_open": mo, "right_hand_target": (84, 224, 40), "left_hand_target": (-44, 265, 28)}
        lift = min(1.0, max(0.0, (f - 802) / 16.0))
        return {"pos": (-0.92, 0.52, cafe_floor_z), "facing_yaw": 54.0, "animation": "free", "pelvis_y": math.sin(t * 2.8) * 2.5, "head_tilt_deg": -4.0, "sweat_drop": False, "eyes": "happy", "mouth_open": mo, "right_hand_target": (86 - lift * 10, 222 - lift * 24, 44), "left_hand_target": (-48, 276, 24)}

    def jack_state(f: int):
        t = f / 30.0
        if f < 778:
            push = min(1.0, max(0.0, (f - 756) / 18.0))
            return {"pos": (0.95, 1.80, cafe_floor_z), "facing_yaw": -46.0, "animation": "free", "pelvis_y": math.sin(t * 2.4) * 2.0, "torso_lean_deg": 4.0 + push * 6.0, "right_hand_target": (76 - push * 58, 232, 42), "left_hand_target": (-46, 278, 24), "eyes": "happy"}
        elif f < 832:
            return {"pos": (0.95, 1.80, cafe_floor_z), "facing_yaw": -40.0, "animation": "free", "pelvis_y": math.sin(t * 2.5) * 2.5, "right_hand_target": (46, 236, 38), "left_hand_target": (-46, 278, 24), "eyes": "happy"}
        u = min(1.0, (f - 832) / 22.0)
        return {"pos": (0.95, 1.80, cafe_floor_z), "facing_yaw": -14.0, "animation": "free", "pelvis_y": -u * 8.0, "head_tilt_deg": -10.0 * u, "right_hand_target": (84, 224 - u * 62, 40), "left_hand_target": (-48, 282, 24), "eyes": "happy"}

    def patron1_state(f: int):
        t = f / 30.0
        pz = cafe_floor_z if enable_sd_upgrade else (cafe_floor_z + 0.16)
        return {"pos": (-3.15, 2.72, pz), "facing_yaw": 34.0, "animation": "free", "pelvis_y": 24.0 + math.sin(t * 2.1) * 2.0, "eyes": "happy", "right_hand_target": (58, 244, 34), "left_hand_target": (-46, 276, 24)}

    def patron2_state(f: int):
        t = f / 30.0
        pz = cafe_floor_z if enable_sd_upgrade else (cafe_floor_z + 0.16)
        return {"pos": (-2.25, 2.95, pz), "facing_yaw": -28.0, "animation": "free", "pelvis_y": 24.0 + math.cos(t * 2.3) * 2.0, "eyes": "honey_oval", "right_hand_target": (50, 270, 24), "left_hand_target": (-56, 246, 34)}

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
