"""
scene_01_diomede.py — Location 1: Little & Big Diomede, Bering Strait, Alaska
Frames 0..512 (0.00s .. 17.07s @ 30fps)
Diomede Technical Artist Revision (SD_Diomede):
  - LOCKED timing, main action keyframes, camera track & duration (ZERO timing edits!)
  - ALL new assets placed in collection `SD_Diomede` with prefix `SD_`
  - ALL replaced legacy objects preserved reversibly via `hide_render = True` (never deleted!)
  - Mountain Height-Gradient Stylized-Toon Shader (dark wet granite base -> pale stratified rock -> bright Arctic snow peaks, 2-scale noise, strata bump, roughness ramp, Pointiness edge wear)
  - Arctic Sea Water Shader (Fresnel sky reflection, 2-scale small wind ripples, dark depth AO under pier & shoreline frost foam — ZERO marble!)
  - Wood Plank Pier Shader (2-scale wood grain + dark plank seams, bump, roughness sheen, Pointiness edge wear, AO under pilings/crates/feet, Bevel 0.008m) + sculpted snow seam drifts
  - 3-Layer Set Dressing (`SD_Diomede`): Foreground mooring cleats, coiled ropes, folded fishing net & buoys, ice bucket, snow footprints, sea ice chunks (<20% bare floor!); Midground snow caps on crates/drums/lamp + icicles + catenary mooring lines + subtle Raka breath vapor; Background layered sea-icebergs & Mist depth haze
  - Transparent Layered Cyan Compass Ring (`SD_HookCompassHalo`) cleanly behind Raka (zero head/shoulder intersection!)
  - Anti-Clipping Fixes: Husky paws grounded to +/-0.002m, Red Boat moved clear of pier edge & seated cleanly in sea, NPC 1 clear of snowdrifts/pebbles, NPC 2 grounded cleanly on Cabin1_deck!
"""

import math
import random
import bpy
import bmesh
from mathutils import Vector

from timeline import SCENES, CUES
from style_engine import (
    reset_scene, configure_render, ensure_collection, make_toon_material,
    setup_painterly_world, setup_grease_pencil_line_art,
    create_mesh_box, create_mesh_cylinder, create_mesh_ellipsoid, create_displaced_terrain,
    make_safe_3d_plaque, set_visibility_window, add_chunky_bevel, _hex_to_rgba,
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

# LOCKED CAMERA KEYFRAMES (DO NOT CHANGE TIMING OR CUTS!)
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


# ============================================================================
# DIOMEDE SPECIALIZED STYLIZED-TOON PBR MATERIALS (STANDAR MATERIAL WAJIB!)
# ============================================================================

def _hide_reversible(obj):
    """Hide legacy object & children reversibly without deleting (Aturan Keras #4)."""
    if obj is None:
        return
    for t in [obj] + list(obj.children_recursive):
        t.hide_render = True
        t.hide_viewport = True
        if t.animation_data and t.animation_data.action:
            for fc in list(t.animation_data.action.fcurves):
                if fc.data_path in ("hide_render", "hide_viewport"):
                    t.animation_data.action.fcurves.remove(fc)


def _make_sd_mountain_material(name="SD_DiomedeMountainMat", max_h=14.0):
    """
    Height-Gradient Stylized-Toon Arctic Mountain Shader:
      - Z gradient (World/Object Z + macro strata warp): Dark wet basalt base -> Pale slate cliff -> Crisp snow peaks!
      - 2-Scale Noise (macro strata + micro rock grit) -> subtle Bump
      - Roughness variation via ColorRamp (damp dark base 0.52 -> matte rock 0.84 -> soft snow sheen 0.48)
      - Light edge wear via Geometry Pointiness on rock ridges + Ambient Occlusion in gullies!
    """
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])

    # Macro strata noise (stretched horizontally to carve geological rock bands!)
    mp_str = nt.nodes.new("ShaderNodeMapping")
    mp_str.inputs["Scale"].default_value = (0.14, 0.14, 0.55)
    nt.links.new(tc.outputs["Object"], mp_str.inputs["Vector"])
    n_macro = nt.nodes.new("ShaderNodeTexNoise")
    n_macro.inputs["Scale"].default_value = 2.4
    n_macro.inputs["Detail"].default_value = 4.0
    n_macro.inputs["Roughness"].default_value = 0.58
    n_macro.inputs["Distortion"].default_value = 0.35
    nt.links.new(mp_str.outputs["Vector"], n_macro.inputs["Vector"])

    # Micro stylized grain noise (readable stylized rock grit on 14m cliffs)
    n_micro = nt.nodes.new("ShaderNodeTexNoise")
    n_micro.inputs["Scale"].default_value = 3.8
    n_micro.inputs["Detail"].default_value = 3.0
    n_micro.inputs["Roughness"].default_value = 0.50
    nt.links.new(tc.outputs["Object"], n_micro.inputs["Vector"])

    # Combine Object Z + organic strata ripple so snowline follows jagged mountain ridges naturally!
    m_off = nt.nodes.new("ShaderNodeMath")
    m_off.operation = "MULTIPLY_ADD"
    m_off.inputs[1].default_value = 2.4
    m_off.inputs[2].default_value = -1.2
    nt.links.new(n_macro.outputs["Fac"], m_off.inputs[0])

    z_add = nt.nodes.new("ShaderNodeMath")
    z_add.operation = "ADD"
    nt.links.new(sep.outputs["Z"], z_add.inputs[0])
    nt.links.new(m_off.outputs["Value"], z_add.inputs[1])

    z_norm = nt.nodes.new("ShaderNodeMapRange")
    z_norm.clamp = True
    z_norm.inputs["From Min"].default_value = 0.2
    z_norm.inputs["From Max"].default_value = max_h * 0.82
    nt.links.new(z_add.outputs["Value"], z_norm.inputs["Value"])

    # Height Color Ramp: Dark Wet Granite Base -> Mid Charcoal Cliff -> Pale Frost Stone -> Pure Snow Peaks!
    h_ramp = nt.nodes.new("ShaderNodeValToRGB")
    h_ramp.color_ramp.interpolation = "LINEAR"
    e0 = h_ramp.color_ramp.elements[0]; e0.position = 0.00; e0.color = _hex_to_rgba("#1C2533")
    e1 = h_ramp.color_ramp.elements.new(0.24); e1.color = _hex_to_rgba("#324054")
    e2 = h_ramp.color_ramp.elements.new(0.50); e2.color = _hex_to_rgba("#6A7C92")
    e3 = h_ramp.color_ramp.elements.new(0.64); e3.color = _hex_to_rgba("#C8DCEF")
    e4 = h_ramp.color_ramp.elements[1]; e4.position = 0.76; e4.color = _hex_to_rgba("#F2F7FD")
    nt.links.new(z_norm.outputs["Result"], h_ramp.inputs["Fac"])

    # Blend subtle 2-scale strata variation into base color
    mix_var = nt.nodes.new("ShaderNodeMix")
    mix_var.data_type = "RGBA"
    mix_var.blend_type = "MULTIPLY"
    mix_var.inputs["Factor"].default_value = 0.24
    v_ramp = nt.nodes.new("ShaderNodeValToRGB")
    v_ramp.color_ramp.elements[0].position = 0.25; v_ramp.color_ramp.elements[0].color = (0.68, 0.72, 0.80, 1.0)
    v_ramp.color_ramp.elements[1].position = 0.78; v_ramp.color_ramp.elements[1].color = (1.06, 1.06, 1.04, 1.0)
    nt.links.new(n_macro.outputs["Fac"], v_ramp.inputs["Fac"])
    nt.links.new(h_ramp.outputs["Color"], mix_var.inputs[6])
    nt.links.new(v_ramp.outputs["Color"], mix_var.inputs[7])

    # Light ridge edge wear via Geometry -> Pointiness
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    pt_ramp = nt.nodes.new("ShaderNodeValToRGB")
    pt_ramp.color_ramp.elements[0].position = 0.50; pt_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    pt_ramp.color_ramp.elements[1].position = 0.59; pt_ramp.color_ramp.elements[1].color = (0.28, 0.28, 0.28, 1.0)
    nt.links.new(geom.outputs["Pointiness"], pt_ramp.inputs["Fac"])

    mix_edge = nt.nodes.new("ShaderNodeMix")
    mix_edge.data_type = "RGBA"
    mix_edge.blend_type = "SCREEN"
    mix_edge.inputs[7].default_value = _hex_to_rgba("#C4D8EE")
    nt.links.new(pt_ramp.outputs["Color"], mix_edge.inputs["Factor"])
    nt.links.new(mix_var.outputs[2], mix_edge.inputs[6])

    # Subtle 2-scale strata bump (low strength -> smooth stylized-toon, not rough photo noise!)
    bump_mix = nt.nodes.new("ShaderNodeMath")
    bump_mix.operation = "MULTIPLY_ADD"
    bump_mix.inputs[1].default_value = 0.75
    nt.links.new(n_macro.outputs["Fac"], bump_mix.inputs[0])
    m_mic = nt.nodes.new("ShaderNodeMath"); m_mic.operation = "MULTIPLY"; m_mic.inputs[1].default_value = 0.25
    nt.links.new(n_micro.outputs["Fac"], m_mic.inputs[0])
    nt.links.new(m_mic.outputs["Value"], bump_mix.inputs[2])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.24
    bump.inputs["Distance"].default_value = 0.14
    nt.links.new(bump_mix.outputs["Value"], bump.inputs["Height"])

    # Roughness variation from height + macro noise
    r_ramp = nt.nodes.new("ShaderNodeValToRGB")
    r_ramp.color_ramp.elements[0].position = 0.15; r_ramp.color_ramp.elements[0].color = (0.52, 0.52, 0.52, 1.0)
    r_mid = r_ramp.color_ramp.elements.new(0.55); r_mid.color = (0.86, 0.86, 0.86, 1.0)
    r_ramp.color_ramp.elements[1].position = 0.82; r_ramp.color_ramp.elements[1].color = (0.48, 0.48, 0.48, 1.0)
    nt.links.new(z_norm.outputs["Result"], r_ramp.inputs["Fac"])

    # Stylized-Toon Principled BSDF -> ShaderToRGB Cel Band + Subtle Specular Sheen + AO!
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    bsdf.inputs["Specular IOR Level"].default_value = 0.35
    nt.links.new(r_ramp.outputs["Color"], bsdf.inputs["Roughness"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    s2rgb = nt.nodes.new("ShaderNodeShaderToRGB")
    nt.links.new(bsdf.outputs["BSDF"], s2rgb.inputs["Shader"])

    toon = nt.nodes.new("ShaderNodeValToRGB")
    toon.color_ramp.elements[0].position = 0.24; toon.color_ramp.elements[0].color = (0.28, 0.34, 0.54, 1.0)
    toon.color_ramp.elements[1].position = 0.40; toon.color_ramp.elements[1].color = (0.98, 0.98, 0.98, 1.0)
    el2 = toon.color_ramp.elements.new(0.76); el2.color = (1.16, 1.14, 1.08, 1.0)
    nt.links.new(s2rgb.outputs["Color"], toon.inputs["Fac"])

    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 8; ao.inputs["Distance"].default_value = 2.4
    ao_r = nt.nodes.new("ShaderNodeValToRGB")
    ao_r.color_ramp.elements[0].position = 0.20; ao_r.color_ramp.elements[0].color = (0.34, 0.38, 0.54, 1.0)
    ao_r.color_ramp.elements[1].position = 0.90; ao_r.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(ao.outputs["AO"], ao_r.inputs["Fac"])

    mul_c = nt.nodes.new("ShaderNodeMix"); mul_c.data_type = "RGBA"; mul_c.blend_type = "MULTIPLY"; mul_c.inputs["Factor"].default_value = 1.0
    nt.links.new(mix_edge.outputs[2], mul_c.inputs[6])
    nt.links.new(toon.outputs["Color"], mul_c.inputs[7])

    mul_ao = nt.nodes.new("ShaderNodeMix"); mul_ao.data_type = "RGBA"; mul_ao.blend_type = "MULTIPLY"; mul_ao.inputs["Factor"].default_value = 0.34
    nt.links.new(mul_c.outputs[2], mul_ao.inputs[6])
    nt.links.new(ao_r.outputs["Color"], mul_ao.inputs[7])
    nt.links.new(mul_ao.outputs[2], out.inputs["Surface"])
    return mat


def _make_sd_arctic_water_material(name="SD_ArcticSeaWaterMat"):
    """
    Stylized-Toon Arctic Sea Water (ZERO marble distortion!):
      - Fresnel (IOR 1.333) blending deep dark Bering teal-navy near pier into crisp dusk sky reflection at grazing angles
      - 2-Scale small crisp wind-ripple Bump normal (macro swell + micro wind capillary ripples)
      - Darkened AO depth around dock pilings & boat hull + subtle icy shoreline sheen
      - Roughness variation ColorRamp (0.08..0.24) for crisp low-sun water sparkles!
    """
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    tc = nt.nodes.new("ShaderNodeTexCoord")

    # Small directional wind ripples in meter Object-space (~38cm swells + ~10cm fine ripples -> crisp readable WATER!)
    mp1 = nt.nodes.new("ShaderNodeMapping")
    mp1.inputs["Scale"].default_value = (1.6, 0.85, 1.0)
    nt.links.new(tc.outputs["Object"], mp1.inputs["Vector"])
    n_rip1 = nt.nodes.new("ShaderNodeTexNoise")
    n_rip1.inputs["Scale"].default_value = 2.6
    n_rip1.inputs["Detail"].default_value = 4.0
    n_rip1.inputs["Roughness"].default_value = 0.45
    n_rip1.inputs["Distortion"].default_value = 0.14
    nt.links.new(mp1.outputs["Vector"], n_rip1.inputs["Vector"])

    n_rip2 = nt.nodes.new("ShaderNodeTexNoise")
    n_rip2.inputs["Scale"].default_value = 9.5
    n_rip2.inputs["Detail"].default_value = 2.5
    n_rip2.inputs["Roughness"].default_value = 0.42
    nt.links.new(mp1.outputs["Vector"], n_rip2.inputs["Vector"])

    rip_sum = nt.nodes.new("ShaderNodeMath")
    rip_sum.operation = "MULTIPLY_ADD"
    rip_sum.inputs[1].default_value = 0.65
    nt.links.new(n_rip1.outputs["Fac"], rip_sum.inputs[0])
    rip2_s = nt.nodes.new("ShaderNodeMath"); rip2_s.operation = "MULTIPLY"; rip2_s.inputs[1].default_value = 0.35
    nt.links.new(n_rip2.outputs["Fac"], rip2_s.inputs[0])
    nt.links.new(rip2_s.outputs["Value"], rip_sum.inputs[2])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.22
    bump.inputs["Distance"].default_value = 0.05
    nt.links.new(rip_sum.outputs["Value"], bump.inputs["Height"])

    # Fresnel angle blending deep dark navy-teal near pier -> cool dusk sky reflection toward horizon!
    fres = nt.nodes.new("ShaderNodeFresnel")
    fres.inputs["IOR"].default_value = 1.333
    nt.links.new(bump.outputs["Normal"], fres.inputs["Normal"])

    fr_ramp = nt.nodes.new("ShaderNodeValToRGB")
    fr_ramp.color_ramp.elements[0].position = 0.04; fr_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    fr_ramp.color_ramp.elements[1].position = 0.55; fr_ramp.color_ramp.elements[1].color = (0.78, 0.78, 0.78, 1.0)
    nt.links.new(fres.outputs["Fac"], fr_ramp.inputs["Fac"])

    mix_col = nt.nodes.new("ShaderNodeMix")
    mix_col.data_type = "RGBA"
    mix_col.inputs[6].default_value = _hex_to_rgba("#0E2942")   # Deep rich Bering Sea blue-teal
    mix_col.inputs[7].default_value = _hex_to_rgba("#8EB6DC")   # Dusk sky reflection
    nt.links.new(fr_ramp.outputs["Color"], mix_col.inputs["Factor"])

    # AO darkening right beside dock pilings, under pier overhang & around red skiff hull!
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 8; ao.inputs["Distance"].default_value = 2.6
    ao_r = nt.nodes.new("ShaderNodeValToRGB")
    ao_r.color_ramp.elements[0].position = 0.15; ao_r.color_ramp.elements[0].color = (0.20, 0.26, 0.36, 1.0)
    ao_r.color_ramp.elements[1].position = 0.88; ao_r.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(ao.outputs["AO"], ao_r.inputs["Fac"])

    mul_ao = nt.nodes.new("ShaderNodeMix"); mul_ao.data_type = "RGBA"; mul_ao.blend_type = "MULTIPLY"; mul_ao.inputs["Factor"].default_value = 0.65
    nt.links.new(mix_col.outputs[2], mul_ao.inputs[6])
    nt.links.new(ao_r.outputs["Color"], mul_ao.inputs[7])

    # Crisp stylized glossy water sheen via Principled BSDF with ripple roughness variation!
    r_ramp = nt.nodes.new("ShaderNodeValToRGB")
    r_ramp.color_ramp.elements[0].position = 0.25; r_ramp.color_ramp.elements[0].color = (0.06, 0.06, 0.06, 1.0)
    r_ramp.color_ramp.elements[1].position = 0.78; r_ramp.color_ramp.elements[1].color = (0.20, 0.20, 0.20, 1.0)
    nt.links.new(n_rip1.outputs["Fac"], r_ramp.inputs["Fac"])

    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["IOR"].default_value = 1.333
    bsdf.inputs["Specular IOR Level"].default_value = 0.70
    bsdf.inputs["Coat Weight"].default_value = 0.32
    bsdf.inputs["Coat Roughness"].default_value = 0.07
    nt.links.new(mul_ao.outputs[2], bsdf.inputs["Base Color"])
    nt.links.new(r_ramp.outputs["Color"], bsdf.inputs["Roughness"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _make_sd_dock_plank_material(name="SD_DockPlanksSnowMat"):
    """
    Weathered Arctic Timber Plank Pier with Snow Packed into Plank Seams & Edges:
      - Brick Texture configured as clean parallel timber boards + dark plank gaps
      - 2-Scale Wood Grain Noise (macro board color variation + fine grain fibers)
      - Subtle Bump on plank seams & wood grain (strength = 0.22)
      - Packed Snow Mask sitting naturally inside seams & near pier borders!
      - Roughness variation ColorRamp (damp dark gaps 0.35, weathered planks 0.78, snow 0.52)
      - Geometry Pointiness light edge wear + strong AO under every piling, bollard, crate & character!
    """
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    tc = nt.nodes.new("ShaderNodeTexCoord")

    # Parallel wooden planks (~19cm wide) running along X (bold readable seams along Y!)
    mp_pl = nt.nodes.new("ShaderNodeMapping")
    mp_pl.inputs["Scale"].default_value = (0.48, 1.30, 1.0)
    nt.links.new(tc.outputs["Object"], mp_pl.inputs["Vector"])

    brick = nt.nodes.new("ShaderNodeTexBrick")
    brick.offset = 0.45
    brick.inputs["Scale"].default_value = 1.15
    brick.inputs["Mortar Size"].default_value = 0.036
    brick.inputs["Mortar Smooth"].default_value = 0.22
    brick.inputs["Brick Width"].default_value = 1.45
    brick.inputs["Row Height"].default_value = 0.28
    brick.inputs["Color1"].default_value = _hex_to_rgba("#76543A")
    brick.inputs["Color2"].default_value = _hex_to_rgba("#5C402B")
    brick.inputs["Mortar"].default_value = _hex_to_rgba("#241913")
    nt.links.new(mp_pl.outputs["Vector"], brick.inputs["Vector"])

    # 2-Scale Wood Grain Noise (stretched along plank direction X)
    mp_gr = nt.nodes.new("ShaderNodeMapping")
    mp_gr.inputs["Scale"].default_value = (0.45, 3.8, 1.0)
    nt.links.new(tc.outputs["Object"], mp_gr.inputs["Vector"])
    n_macro = nt.nodes.new("ShaderNodeTexNoise")
    n_macro.inputs["Scale"].default_value = 2.6
    n_macro.inputs["Detail"].default_value = 4.0
    n_macro.inputs["Distortion"].default_value = 0.65
    nt.links.new(mp_gr.outputs["Vector"], n_macro.inputs["Vector"])

    n_micro = nt.nodes.new("ShaderNodeTexNoise")
    n_micro.inputs["Scale"].default_value = 18.0
    n_micro.inputs["Detail"].default_value = 3.0
    nt.links.new(mp_gr.outputs["Vector"], n_micro.inputs["Vector"])

    gr_ramp = nt.nodes.new("ShaderNodeValToRGB")
    gr_ramp.color_ramp.elements[0].position = 0.25; gr_ramp.color_ramp.elements[0].color = (0.76, 0.72, 0.68, 1.0)
    gr_ramp.color_ramp.elements[1].position = 0.78; gr_ramp.color_ramp.elements[1].color = (1.10, 1.06, 1.00, 1.0)
    nt.links.new(n_macro.outputs["Fac"], gr_ramp.inputs["Fac"])

    wood_col = nt.nodes.new("ShaderNodeMix"); wood_col.data_type = "RGBA"; wood_col.blend_type = "MULTIPLY"; wood_col.inputs["Factor"].default_value = 0.85
    nt.links.new(brick.outputs["Color"], wood_col.inputs[6])
    nt.links.new(gr_ramp.outputs["Color"], wood_col.inputs[7])

    # Snow dusted into plank gaps + drifting patches along outer pier edges!
    n_snow = nt.nodes.new("ShaderNodeTexNoise")
    n_snow.inputs["Scale"].default_value = 0.85
    n_snow.inputs["Detail"].default_value = 4.0
    nt.links.new(tc.outputs["Object"], n_snow.inputs["Vector"])

    # Edge distance mask (more snow near pier borders |x|>2.0 or |y|>1.4!)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])
    ax = nt.nodes.new("ShaderNodeMath"); ax.operation = "ABSOLUTE"; nt.links.new(sep.outputs["X"], ax.inputs[0])
    ay = nt.nodes.new("ShaderNodeMath"); ay.operation = "ABSOLUTE"; nt.links.new(sep.outputs["Y"], ay.inputs[0])
    sx = nt.nodes.new("ShaderNodeMapRange"); sx.clamp = True; sx.inputs["From Min"].default_value = 1.6; sx.inputs["From Max"].default_value = 3.5; nt.links.new(ax.outputs["Value"], sx.inputs["Value"])
    sy = nt.nodes.new("ShaderNodeMapRange"); sy.clamp = True; sy.inputs["From Min"].default_value = 1.2; sy.inputs["From Max"].default_value = 2.6; nt.links.new(ay.outputs["Value"], sy.inputs["Value"])
    edge_m = nt.nodes.new("ShaderNodeMath"); edge_m.operation = "MAXIMUM"; nt.links.new(sx.outputs["Result"], edge_m.inputs[0]); nt.links.new(sy.outputs["Result"], edge_m.inputs[1])

    # Seam snow + edge drift snow mask
    seam_s = nt.nodes.new("ShaderNodeMath"); seam_s.operation = "MULTIPLY"; seam_s.inputs[1].default_value = 0.65
    nt.links.new(brick.outputs["Fac"], seam_s.inputs[0])  # Fac=1 in mortar/seam!
    drift_s = nt.nodes.new("ShaderNodeMath"); drift_s.operation = "MULTIPLY"
    nt.links.new(edge_m.outputs["Value"], drift_s.inputs[0])
    nt.links.new(n_snow.outputs["Fac"], drift_s.inputs[1])

    snow_raw = nt.nodes.new("ShaderNodeMath"); snow_raw.operation = "MAXIMUM"
    nt.links.new(seam_s.outputs["Value"], snow_raw.inputs[0])
    nt.links.new(drift_s.outputs["Value"], snow_raw.inputs[1])

    snow_mask = nt.nodes.new("ShaderNodeValToRGB")
    snow_mask.color_ramp.elements[0].position = 0.34; snow_mask.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    snow_mask.color_ramp.elements[1].position = 0.54; snow_mask.color_ramp.elements[1].color = (0.92, 0.92, 0.92, 1.0)
    nt.links.new(snow_raw.outputs["Value"], snow_mask.inputs["Fac"])

    mix_snow = nt.nodes.new("ShaderNodeMix"); mix_snow.data_type = "RGBA"
    mix_snow.inputs[7].default_value = _hex_to_rgba("#EBF3FC")
    nt.links.new(snow_mask.outputs["Color"], mix_snow.inputs["Factor"])
    nt.links.new(wood_col.outputs[2], mix_snow.inputs[6])

    # Light edge wear on timber bevels via Pointiness
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    pt_r = nt.nodes.new("ShaderNodeValToRGB")
    pt_r.color_ramp.elements[0].position = 0.51; pt_r.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    pt_r.color_ramp.elements[1].position = 0.62; pt_r.color_ramp.elements[1].color = (0.24, 0.24, 0.24, 1.0)
    nt.links.new(geom.outputs["Pointiness"], pt_r.inputs["Fac"])
    mix_ew = nt.nodes.new("ShaderNodeMix"); mix_ew.data_type = "RGBA"; mix_ew.blend_type = "SCREEN"
    mix_ew.inputs[7].default_value = _hex_to_rgba("#C9B49B")
    nt.links.new(pt_r.outputs["Color"], mix_ew.inputs["Factor"])
    nt.links.new(mix_snow.outputs[2], mix_ew.inputs[6])

    # Plank groove + micro wood grain Bump
    inv_seam = nt.nodes.new("ShaderNodeMath"); inv_seam.operation = "SUBTRACT"; inv_seam.inputs[0].default_value = 1.0
    nt.links.new(brick.outputs["Fac"], inv_seam.inputs[1])
    b_add = nt.nodes.new("ShaderNodeMath"); b_add.operation = "MULTIPLY_ADD"; b_add.inputs[1].default_value = 0.72
    nt.links.new(inv_seam.outputs["Value"], b_add.inputs[0])
    b_mic = nt.nodes.new("ShaderNodeMath"); b_mic.operation = "MULTIPLY"; b_mic.inputs[1].default_value = 0.28
    nt.links.new(n_micro.outputs["Fac"], b_mic.inputs[0])
    nt.links.new(b_mic.outputs["Value"], b_add.inputs[2])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.22
    bump.inputs["Distance"].default_value = 0.04
    nt.links.new(b_add.outputs["Value"], bump.inputs["Height"])

    # Roughness variation (damp gaps 0.42 -> weathered timber 0.80 -> snow 0.52)
    r_ramp = nt.nodes.new("ShaderNodeValToRGB")
    r_ramp.color_ramp.elements[0].position = 0.2; r_ramp.color_ramp.elements[0].color = (0.58, 0.58, 0.58, 1.0)
    r_ramp.color_ramp.elements[1].position = 0.8; r_ramp.color_ramp.elements[1].color = (0.84, 0.84, 0.84, 1.0)
    nt.links.new(n_macro.outputs["Fac"], r_ramp.inputs["Fac"])

    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    bsdf.inputs["Specular IOR Level"].default_value = 0.35
    nt.links.new(r_ramp.outputs["Color"], bsdf.inputs["Roughness"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    s2rgb = nt.nodes.new("ShaderNodeShaderToRGB")
    nt.links.new(bsdf.outputs["BSDF"], s2rgb.inputs["Shader"])
    toon = nt.nodes.new("ShaderNodeValToRGB")
    toon.color_ramp.elements[0].position = 0.24; toon.color_ramp.elements[0].color = (0.28, 0.32, 0.48, 1.0)
    toon.color_ramp.elements[1].position = 0.40; toon.color_ramp.elements[1].color = (0.98, 0.98, 0.98, 1.0)
    el2 = toon.color_ramp.elements.new(0.76); el2.color = (1.16, 1.14, 1.08, 1.0)
    nt.links.new(s2rgb.outputs["Color"], toon.inputs["Fac"])

    # Strong grounded AO under every piling, bollard, crate, drum & character feet!
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 8; ao.inputs["Distance"].default_value = 1.05
    ao_r = nt.nodes.new("ShaderNodeValToRGB")
    ao_r.color_ramp.elements[0].position = 0.14; ao_r.color_ramp.elements[0].color = (0.18, 0.20, 0.34, 1.0)
    ao_r.color_ramp.elements[1].position = 0.88; ao_r.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(ao.outputs["AO"], ao_r.inputs["Fac"])

    mul_c = nt.nodes.new("ShaderNodeMix"); mul_c.data_type = "RGBA"; mul_c.blend_type = "MULTIPLY"; mul_c.inputs["Factor"].default_value = 1.0
    nt.links.new(mix_ew.outputs[2], mul_c.inputs[6])
    nt.links.new(toon.outputs["Color"], mul_c.inputs[7])

    mul_ao = nt.nodes.new("ShaderNodeMix"); mul_ao.data_type = "RGBA"; mul_ao.blend_type = "MULTIPLY"; mul_ao.inputs["Factor"].default_value = 0.55
    nt.links.new(mul_c.outputs[2], mul_ao.inputs[6])
    nt.links.new(ao_r.outputs["Color"], mul_ao.inputs[7])
    nt.links.new(mul_ao.outputs[2], out.inputs["Surface"])
    return mat


def _make_sd_snow_material(name="SD_ArcticSnowMat"):
    """Soft sculpted snow with 2-scale sparkle noise, subtle bump, roughness variation & cool blue cel shadows."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    n1 = nt.nodes.new("ShaderNodeTexNoise"); n1.inputs["Scale"].default_value = 2.4; n1.inputs["Detail"].default_value = 3.5; nt.links.new(tc.outputs["Object"], n1.inputs["Vector"])
    n2 = nt.nodes.new("ShaderNodeTexNoise"); n2.inputs["Scale"].default_value = 28.0; n2.inputs["Detail"].default_value = 2.0; nt.links.new(tc.outputs["Object"], n2.inputs["Vector"])

    b_m = nt.nodes.new("ShaderNodeMath"); b_m.operation = "MULTIPLY_ADD"; b_m.inputs[1].default_value = 0.7; nt.links.new(n1.outputs["Fac"], b_m.inputs[0])
    b2 = nt.nodes.new("ShaderNodeMath"); b2.operation = "MULTIPLY"; b2.inputs[1].default_value = 0.3; nt.links.new(n2.outputs["Fac"], b2.inputs[0]); nt.links.new(b2.outputs["Value"], b_m.inputs[2])
    bump = nt.nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.14; bump.inputs["Distance"].default_value = 0.03; nt.links.new(b_m.outputs["Value"], bump.inputs["Height"])

    r_r = nt.nodes.new("ShaderNodeValToRGB")
    r_r.color_ramp.elements[0].position = 0.25; r_r.color_ramp.elements[0].color = (0.42, 0.42, 0.42, 1.0)
    r_r.color_ramp.elements[1].position = 0.78; r_r.color_ramp.elements[1].color = (0.64, 0.64, 0.64, 1.0)
    nt.links.new(n2.outputs["Fac"], r_r.inputs["Fac"])

    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = _hex_to_rgba("#EEF5FD")
    nt.links.new(r_r.outputs["Color"], bsdf.inputs["Roughness"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    s2rgb = nt.nodes.new("ShaderNodeShaderToRGB"); nt.links.new(bsdf.outputs["BSDF"], s2rgb.inputs["Shader"])
    toon = nt.nodes.new("ShaderNodeValToRGB")
    toon.color_ramp.elements[0].position = 0.25; toon.color_ramp.elements[0].color = (0.44, 0.56, 0.80, 1.0)
    toon.color_ramp.elements[1].position = 0.42; toon.color_ramp.elements[1].color = (0.98, 0.99, 1.0, 1.0)
    el2 = toon.color_ramp.elements.new(0.78); el2.color = (1.10, 1.12, 1.15, 1.0)
    nt.links.new(s2rgb.outputs["Color"], toon.inputs["Fac"])

    ao = nt.nodes.new("ShaderNodeAmbientOcclusion"); ao.samples = 8; ao.inputs["Distance"].default_value = 0.85
    ao_r = nt.nodes.new("ShaderNodeValToRGB")
    ao_r.color_ramp.elements[0].position = 0.18; ao_r.color_ramp.elements[0].color = (0.40, 0.48, 0.68, 1.0)
    ao_r.color_ramp.elements[1].position = 0.90; ao_r.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(ao.outputs["AO"], ao_r.inputs["Fac"])

    mul_ao = nt.nodes.new("ShaderNodeMix"); mul_ao.data_type = "RGBA"; mul_ao.blend_type = "MULTIPLY"; mul_ao.inputs["Factor"].default_value = 0.40
    nt.links.new(toon.outputs["Color"], mul_ao.inputs[6])
    nt.links.new(ao_r.outputs["Color"], mul_ao.inputs[7])
    nt.links.new(mul_ao.outputs[2], out.inputs["Surface"])
    return mat


def _make_sd_transparent_cyan_halo(name="SD_CyanHaloMat", hex_col="#3CEEFF", alpha=0.40, emit=2.2):
    """Layered translucent cyan compass ring with clean Fresnel edge-glow (never harsh opaque block!)."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    mat.surface_render_method = "BLENDED"
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.35
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = _hex_to_rgba(hex_col)
    em.inputs["Strength"].default_value = emit
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    # Boost opacity softly on silhouette edges while keeping core delicately translucent!
    mul = nt.nodes.new("ShaderNodeMath"); mul.operation = "MULTIPLY_ADD"; mul.inputs[1].default_value = 0.45; mul.inputs[2].default_value = alpha
    mul.use_clamp = True
    nt.links.new(lw.outputs["Facing"], mul.inputs[0])
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(mul.outputs["Value"], mix.inputs["Fac"])
    nt.links.new(tr.outputs[0], mix.inputs[1])
    nt.links.new(em.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])
    return mat


def _build_catenary_rope(name, p0, p1, sag, radius, mat, col):
    """Smooth hanging catenary mooring rope connecting dock bollard cleanly to red boat cleat."""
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
        mist_strength=0.30 if enable_sd_upgrade else 0.28,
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
        height_fn=lambda x, y: math.sin(x * 0.42) * 0.06 + math.cos(y * 0.32) * 0.06,
        mat=mat_sea, col=col_env,
    )
    sea.location = (0, 35, 0)

    cliff_l = build_sculpted_mountain_range("LittleDiomedeCliff", (-11.5, 4.5, 0.0), 22.0, 22.0, 13.5, "#425062", "#EDF4FC", seed=17, col=col_env, cap_ratio=0.42)
    cliff_r = build_sculpted_mountain_range("BigDiomedeIsland", (10.5, 34.0, 0.0), 30.0, 24.0, 15.5, "#3B4B62", "#E9F2FA", seed=29, col=col_env, cap_ratio=0.38)
    cliff_f = build_sculpted_mountain_range("FarArcticRidge", (-18.0, 52.0, -0.3), 42.0, 20.0, 12.0, "#4B6280", "#DDEBF7", seed=33, col=col_env, cap_ratio=0.45)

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

    # 2) LAYER 1 HERO PROPS: Snowy Plank Pier + Husky + Moored Boat + Neon Date Line + Signs
    dock_z = 0.68
    dock_deck = create_mesh_box("SnowyDockDeck", (7.6, 5.6, 0.28), loc=(0.0, 0.0, dock_z - 0.28), mat=mat_dock, col=col_hero, bevel=0.008)
    create_mesh_box("DockCurbFront", (7.6, 0.20, 0.14), loc=(0.0, 2.70, dock_z), mat=mat_dock, col=col_hero, bevel=0.008)
    for px in (-3.2, -1.6, 0.0, 1.6, 3.2):
        for py in (-2.4, 2.4):
            create_mesh_cylinder(f"DockPile_{px}_{py}", 0.16, 2.2, segments=10, loc=(px, py, -0.95), mat=mat_dock, col=col_hero)
    for bx, by in [(-2.9, 2.2), (2.9, 2.2), (-2.9, -2.2)]:
        create_mesh_cylinder(f"Bollard_{bx}_{by}", 0.15, 0.58, segments=10, loc=(bx, by, dock_z), mat=mat_dock, col=col_hero)
        for r_i in range(3):
            bpy.ops.mesh.primitive_torus_add(major_radius=0.19, minor_radius=0.038, location=(bx, by, dock_z + 0.12 + r_i * 0.078))
            rp = bpy.context.active_object; rp.name = f"Rope_{bx}_{by}_{r_i}"; rp.data.materials.append(mat_rope)
            bpy.context.scene.collection.objects.unlink(rp); col_hero.objects.link(rp)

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

    # Legacy Opening Hook Compass Halo (preserved reversibly; hidden when SD upgrade active!)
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

    dateline_segs = []
    for i in range(14):
        seg = create_mesh_box(f"DateLineSeg_{i:02d}", (0.34, 2.6, 0.42), loc=(1.6, 4.5 + i * 3.1, 0.25), mat=mat_neon, col=col_fx, bevel=0.05)
        dateline_segs.append(seg)
    animate_procedural_wave(dateline_segs, start_f=CUES["garis_tanggal"] - 12, stagger_f=2, dur_f=14, drop_z=1.1)

    sign_senin = make_safe_3d_plaque("Senin", "SENIN\n09:00", (-2.6, 8.2, 4.4), "#1D3B63", "#FFE15E", col_hero, max_width_m=2.35, border_hex="#FFE15E")
    sign_selasa = make_safe_3d_plaque("Selasa", "SELASA\n09:00", (4.6, 15.2, 5.8), "#4D1E36", "#42F4FF", col_hero, max_width_m=2.95, border_hex="#42F4FF")
    animate_popup(sign_senin, start_f=CUES["hari_senin"] - 12, dur_f=14, drop_z=1.5)
    animate_popup(sign_selasa, start_f=CUES["hari_selasa"] - 14, dur_f=14, drop_z=1.8)

    # 3) LAYER 2 STORYTELLING PROPS
    cabin_specs = [
        ("Cabin1", (-6.2,  3.2, 2.0), "#B85C4A", "#EDF4FB"),
        ("Cabin2", (-8.8,  0.6, 3.8), "#4A7599", "#E5EEF7"),
        ("Cabin3", (-6.5, -2.8, 2.6), "#C4974C", "#EDF4FB"),
        ("Cabin4", (-10.4, 5.2, 5.2), "#68856A", "#E5EEF7"),
    ]
    for idx, (cname, cloc, wc, rc) in enumerate(cabin_specs):
        f_o, w_o, r_o, fa_o = _build_stilt_cabin(cname, cloc, wc, rc, col_ctx)
        animate_architectural_buildup(f_o, w_o, r_o, fa_o, start_f=168 + idx * 8, total_dur_f=30)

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
    create_mesh_box("PierLampHead", (0.34, 0.34, 0.42), loc=(3.05, 2.05, dock_z + 3.45), mat=mat_lamp, col=col_ctx, bevel=0.008)

    snowdrifts = []
    for idx, (sx, sy, rx, ry, rz) in enumerate([(-2.8, 1.8, 0.9, 0.7, 0.24), (-2.9, -1.3, 0.85, 0.9, 0.22), (2.7, -1.6, 0.95, 0.75, 0.20), (2.4, 2.0, 0.75, 0.65, 0.18)]):
        snowdrifts.append(create_mesh_ellipsoid(f"DockSnowdrift_{idx}", (rx, ry, rz), subdiv=2, loc=(sx, sy, dock_z + rz * 0.25), mat=mat_snow, col=col_clut))

    # 4) MICRO CLUTTER & DRIFTING SEA ICE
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

    ice_chunks = scatter_asset_instances(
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

    # ========================================================================
    # SD_DIOMEDE TECHNICAL ARTIST UPGRADE PASS (100% REVERSIBLE, ZERO TIMING CHANGE!)
    # ========================================================================
    if enable_sd_upgrade:
        col_sd = ensure_collection("SD_Diomede")

        # --- 0. EEVEE NEXT LIGHTING, RAYTRACING/HORIZON SCAN AO & CHARACTER RIM LIGHT ---
        ee = scene.eevee
        ee.use_shadows = True
        ee.use_soft_shadows = True
        ee.shadow_resolution_scale = 1.0
        ee.shadow_ray_count = 2
        ee.shadow_step_count = 6
        ee.use_gtao = True
        ee.gtao_distance = 0.95
        ee.gtao_quality = 0.60
        ee.use_raytracing = True
        ee.ray_tracing_method = "PROBE"
        ee.fast_gi_method = "AMBIENT_OCCLUSION_ONLY"
        ee.fast_gi_distance = 1.15

        # Soft Rim Light behind Raka & Nuka separating hero silhouette from cold background!
        rim_d = bpy.data.lights.new("SD_CharRimLight", type="AREA")
        rim_d.energy = 140.0
        rim_d.color = (0.76, 0.90, 1.0)
        rim_d.size = 2.6
        rim_o = bpy.data.objects.new("SD_CharRimLight", rim_d)
        rim_o.location = (0.2, 2.2, 3.1)
        rim_o.rotation_euler = (math.radians(52), 0.0, math.radians(180))
        col_sd.objects.link(rim_o)

        # Warm localized glow from snowy pier lamp casting rich highlight on nearby snow & wood!
        pl_d = bpy.data.lights.new("SD_PierLampPoint", type="POINT")
        pl_d.energy = 160.0
        pl_d.color = (1.0, 0.80, 0.48)
        pl_d.shadow_soft_size = 0.25
        pl_o = bpy.data.objects.new("SD_PierLampPoint", pl_d)
        pl_o.location = (3.05, 2.05, dock_z + 3.20)
        col_sd.objects.link(pl_o)

        # --- 1. MOUNTAIN HEIGHT-GRADIENT SHADER (DARK BASE -> PALE ROCK -> SNOW PEAKS!) ---
        sd_mtn_l = _make_sd_mountain_material("SD_MountainMat_Left", max_h=13.5)
        sd_mtn_r = _make_sd_mountain_material("SD_MountainMat_Right", max_h=15.5)
        sd_mtn_f = _make_sd_mountain_material("SD_MountainMat_Far", max_h=12.0)
        for m_obj, m_mat in [(cliff_l, sd_mtn_l), (cliff_r, sd_mtn_r), (cliff_f, sd_mtn_f)]:
            m_obj.data.materials.clear()
            m_obj.data.materials.append(m_mat)
            # Hide old flat cap mesh reversibly so unified height gradient shines cleanly!
            cap_obj = bpy.data.objects.get(f"{m_obj.name}_Cap")
            _hide_reversible(cap_obj)

        # --- 2. FRESNEL + SMALL RIPPLE ARCTIC SEA WATER (ZERO MARBLE!) ---
        sd_water_mat = _make_sd_arctic_water_material("SD_ArcticSeaWaterMat")
        sea.data.materials.clear()
        sea.data.materials.append(sd_water_mat)

        # --- 3. TIMBER PLANK + SNOW-SEAM PIER MATERIAL + SUBTLE BEVELS ---
        sd_dock_mat = _make_sd_dock_plank_material("SD_DockPlanksSnowMat")
        sd_snow_mat = _make_sd_snow_material("SD_ArcticSnowMat")
        dock_deck.data.materials.clear()
        dock_deck.data.materials.append(sd_dock_mat)
        for o in (bpy.data.objects.get("DockCurbFront"),):
            if o and o.type == "MESH":
                o.data.materials.clear(); o.data.materials.append(sd_dock_mat)
        for sd_old in snowdrifts:
            sd_old.data.materials.clear(); sd_old.data.materials.append(sd_snow_mat)

        # Subtle Bevel (0.008m) on pier posts & crates edge polish
        for o_name in ("Bollard_-2.9_2.2", "Bollard_2.9_2.2", "Bollard_-2.9_-2.2"):
            bo = bpy.data.objects.get(o_name)
            if bo and bo.type == "MESH":
                add_chunky_bevel(bo, width=0.008, segments=2)

        # --- 4. ANTI-CLIPPING FIXES (REVERSIBLE! ZERO OVERLAPS, ZERO FLOATING!) ---
        # 4a) Hide legacy overlapping DockSnowdrift_2 & pebbles near npc_d1 (2.25, -1.25) -> place clean SD_SnowDrift_SE well clear!
        _hide_reversible(bpy.data.objects.get("DockSnowdrift_2"))
        for ic in ice_chunks:
            if (ic.location.x - 2.25) ** 2 + (ic.location.y + 1.25) ** 2 < 0.85 ** 2:
                _hide_reversible(ic)
        create_mesh_ellipsoid("SD_SnowDrift_SE", (0.72, 0.56, 0.20), subdiv=2, loc=(3.28, -2.18, dock_z + 0.05), mat=sd_snow_mat, col=col_sd)

        # 4b) Switch Husky to calm grounded Idle_AnimalArmature & snap lowest evaluated paw vertex strictly to dock_z (+/-0.001m)!
        set_rig_action_sequence(husky_arm, husky_acts, [(0, 512, "Idle_AnimalArmature")])
        scene.frame_set(16)
        dg_h = bpy.context.evaluated_depsgraph_get()
        h_meshes = [o for o in husky_root.children_recursive if o.type == "MESH"]
        if h_meshes:
            h_zs = []
            for o in h_meshes:
                eo = o.evaluated_get(dg_h)
                m = eo.to_mesh()
                if m is not None:
                    h_zs.extend((eo.matrix_world @ v.co).z for v in m.vertices)
                    eo.to_mesh_clear()
            if h_zs:
                husky_root.location.z += (dock_z - min(h_zs))

        # 4b2) Cozy wooden front porch extension (`SD_Cabin1_Porch`) on Cabin1 so npc_d2 walks cleanly over stilt porch (>1.5m above cliff & >=0.45m off wall!)
        sd_porch_deck = create_mesh_box("SD_Cabin1_PorchDeck", (2.8, 1.18, 0.22), loc=(-6.0, 1.52, 2.40), mat=sd_dock_mat, col=col_sd, bevel=0.008)
        for sx in (-1.15, 1.15):
            create_mesh_cylinder(f"SD_Cabin1_PorchStilt_{sx}", 0.10, 2.4, segments=8, loc=(-6.0 + sx, 1.05, 0.10), mat=mat_dock, col=col_sd)
        # Hide any cliff boulders protruding into Cabin1 porch walkway reversibly
        for ob in list(col_ctx.objects):
            if ob.name.startswith("ArcticBoulder_") and (-7.8 <= ob.location.x <= -4.4 and 0.3 <= ob.location.y <= 3.0):
                _hide_reversible(ob)

        # 4c) Hide legacy colliding MooredInuitSkiff -> place clean SD_MooredInuitSkiff 0.34m clear of dock edge (X=5.18) & seated 0.12m in water!
        _hide_reversible(skiff)
        sd_skiff = build_stylized_boat("SD_MooredInuitSkiff", (5.18, 1.15, -0.09), math.radians(-14), "#B83B2C", "#EBE2D0", kind="skiff", col=col_sd)
        for f in (0, 256, 512):
            sd_skiff.location.z = -0.09 + math.sin(f * 0.08) * 0.035
            sd_skiff.rotation_euler = (math.sin(f * 0.07) * 0.028, math.cos(f * 0.06) * 0.025, math.radians(-14))
            sd_skiff.keyframe_insert("location", frame=f); sd_skiff.keyframe_insert("rotation_euler", frame=f)

        # Catenary mooring ropes tying SD_MooredInuitSkiff cleanly to pier bollards!
        mat_sd_rope = make_toon_material("SD_MooringRopeMat", "#C8A46E", tex_type="reed", tex_scale=3.2, shadow_factor=0.30)
        _build_catenary_rope("SD_MooringLine_Bow", (2.90, 2.20, dock_z + 0.32), (4.86, 2.42, 0.56), 0.24, 0.024, mat_sd_rope, col_sd)
        _build_catenary_rope("SD_MooringLine_Stern", (3.55, -0.25, dock_z + 0.16), (5.38, -0.25, 0.44), 0.22, 0.022, mat_sd_rope, col_sd)

        # --- 5. RICH 3-LAYER SET DRESSING IN `SD_Diomede` (FILLS FOREGROUND <= 20% BARE!) ---
        mat_sd_iron = make_toon_material("SD_IronCleatMat", "#2C333E", tex_type="metal", highlight_boost=0.32, shadow_factor=0.24)
        mat_sd_net = make_toon_material("SD_FishNetMat", "#2A5E56", tex_type="fabric", tex_scale=4.5, shadow_factor=0.28)
        mat_sd_buoy = make_toon_material("SD_OrangeBuoyMat", "#E85D2A", tex_type="painted", highlight_boost=0.28, shadow_factor=0.32)
        mat_sd_bucket = make_toon_material("SD_GalvBucketMat", "#8E9BA8", tex_type="metal", highlight_boost=0.35, shadow_factor=0.30)
        mat_sd_icicle = make_toon_material("SD_IcicleGlassMat", "#D8F2FF", emit_strength=0.65, alpha=0.72)
        mat_sd_foot = make_toon_material("SD_FootprintMat", "#7D92AE", tex_type="painted", shadow_factor=0.45)

        # FOREGROUND (visible in lower 9:16 frame at @0.5s AND @15.4s, strictly clear of character feet!)
        # 5a) Left-Foreground Iron Mooring Cleat + Coiled Hemp Rope + Snow Drift (`(-1.82, -2.02)` & `(-1.42, -1.68)`)
        create_mesh_box("SD_FG_CleatBaseL", (0.36, 0.14, 0.05), loc=(-1.82, -2.08, dock_z), rot=(0, 0, math.radians(12)), mat=mat_sd_iron, col=col_sd, bevel=0.008)
        create_mesh_box("SD_FG_CleatHornL", (0.50, 0.09, 0.07), loc=(-1.82, -2.08, dock_z + 0.07), rot=(0, 0, math.radians(12)), mat=mat_sd_iron, col=col_sd, bevel=0.008)
        for ri in range(3):
            bpy.ops.mesh.primitive_torus_add(major_radius=0.24 - ri * 0.035, minor_radius=0.032, location=(-1.42, -1.92, dock_z + 0.032 + ri * 0.048))
            ro = bpy.context.active_object; ro.name = f"SD_FG_CoiledRopeL_{ri}"; ro.data.materials.append(mat_sd_rope)
            bpy.context.scene.collection.objects.unlink(ro); col_sd.objects.link(ro)

        # 5b) Center-Foreground Folded Arctic Fishing Net + Bright Orange Marine Buoys + Snow-Dusted Galvanized Bucket (`(0.55, -2.08)` & `(1.18, -2.12)`)
        create_mesh_ellipsoid("SD_FG_FishNetPile", (0.56, 0.36, 0.16), subdiv=2, loc=(0.52, -2.14, dock_z + 0.09), rot=(0, 0, math.radians(-14)), mat=mat_sd_net, col=col_sd)
        create_mesh_ellipsoid("SD_FG_FishNetSnow", (0.42, 0.24, 0.08), subdiv=2, loc=(0.48, -2.10, dock_z + 0.18), mat=sd_snow_mat, col=col_sd)
        for bi, (bx, by, br) in enumerate([(0.12, -2.02, 0.14), (0.94, -2.26, 0.12), (-0.12, -2.32, 0.11)]):
            create_mesh_ellipsoid(f"SD_FG_Buoy_{bi}", (br, br, br * 1.05), subdiv=2, loc=(bx, by, dock_z + br * 0.92), mat=mat_sd_buoy, col=col_sd)
        create_mesh_cylinder("SD_FG_IceBucket", 0.17, 0.34, segments=12, loc=(1.32, -2.12, dock_z), mat=mat_sd_bucket, col=col_sd, radius_top=0.22)
        create_mesh_ellipsoid("SD_FG_BucketSnow", (0.20, 0.20, 0.08), subdiv=2, loc=(1.32, -2.12, dock_z + 0.34), mat=sd_snow_mat, col=col_sd)

        # 5c) Sculpted Snow Edge Strips along front/back dock seams (clear of f=504..512 camera whip-down!)
        for si, (sx, sy, rx, ry, rz) in enumerate([
            (-1.85, -2.52, 0.78, 0.32, 0.11),
            ( 2.15, -2.52, 0.85, 0.32, 0.11),
            ( 0.85,  2.55, 0.88, 0.28, 0.12),
            (-1.35,  2.52, 0.82, 0.28, 0.12),
        ]):
            create_mesh_ellipsoid(f"SD_SnowSeamDrift_{si}", (rx, ry, rz), subdiv=2, loc=(sx, sy, dock_z + rz * 0.25), mat=sd_snow_mat, col=col_sd)

        # 5d) Subtle Snow Boot Footprints leading across dock toward Raka & Nuka (flat z=0.684, non-blocking!)
        fp_pts = [
            (-1.08, -1.52, 18), (-0.84, -1.22, 14), (-1.02, -0.88, 12), (-0.78, -0.54, 8),
            ( 0.42, -1.35, -16), (0.64, -1.02, -12), (0.50, -0.66, -10), (0.72, -0.32, -8),
        ]
        for fi, (fx, fy, fyaw) in enumerate(fp_pts):
            create_mesh_ellipsoid(f"SD_Footprint_{fi}", (0.075, 0.145, 0.008), subdiv=1, loc=(fx, fy, dock_z + 0.004), rot=(0, 0, math.radians(fyaw)), mat=mat_sd_foot, col=col_sd)

        # 5e) Foreground Sea Ice Chunks bobbing in dark water in front of pier (visible in Shot 0B @15.4s!)
        for wi, (wx, wy, rx, ry) in enumerate([(-2.8, -4.4, 0.95, 0.72), (0.4, -5.0, 1.15, 0.82), (3.1, -4.2, 0.88, 0.65), (-0.9, -6.2, 0.76, 0.58)]):
            create_mesh_ellipsoid(f"SD_FG_WaterIceChunk_{wi}", (rx, ry, 0.16), subdiv=2, loc=(wx, wy, 0.02), rot=(0, 0, wi * 0.8), mat=sd_snow_mat, col=col_sd)

        # MIDGROUND: Snow caps sitting naturally atop crates, fuel drums, bollards & snowy pier lamp + hanging icicles!
        for ci, (cx, cy, cz, rx, ry, rz) in enumerate([
            (-2.55, 0.88, dock_z + 1.24, 0.34, 0.30, 0.10),  # Top crate snow cap
            (-2.48, -0.05, dock_z + 0.46, 0.30, 0.28, 0.09), # Small crate snow cap
            ( 2.45, 1.15, dock_z + 0.88, 0.31, 0.31, 0.09),  # Blue fuel drum snow cap
            ( 2.82, 0.42, dock_z + 0.88, 0.31, 0.31, 0.09),  # Red fuel drum snow cap
            ( 3.05, 2.05, dock_z + 3.87, 0.26, 0.26, 0.11),  # Snowy Pier Lamp cap!
            (-2.90, 2.20, dock_z + 0.58, 0.16, 0.16, 0.07),  # Bollard snow cap 1
            ( 2.90, 2.20, dock_z + 0.58, 0.16, 0.16, 0.07),  # Bollard snow cap 2
            (-2.90, -2.20, dock_z + 0.58, 0.16, 0.16, 0.07), # Bollard snow cap 3
        ]):
            create_mesh_ellipsoid(f"SD_PropSnowCap_{ci}", (rx, ry, rz), subdiv=2, loc=(cx, cy, cz), mat=sd_snow_mat, col=col_sd)

        # Hanging translucent icicles beneath Pier Lamp Head!
        for ii, (ox, oy, ilen) in enumerate([(-0.14, -0.14, 0.24), (0.14, -0.14, 0.20), (-0.14, 0.14, 0.18), (0.14, 0.14, 0.22)]):
            create_mesh_cylinder(f"SD_LampIcicle_{ii}", 0.005, ilen, segments=6, loc=(3.05 + ox, 2.05 + oy, dock_z + 3.45 - ilen), mat=mat_sd_icicle, col=col_sd, radius_top=0.026)

        # Grounded Piling Ice Collars where pier pilings enter the dark Bering Sea!
        for px in (-3.2, -1.6, 0.0, 1.6, 3.2):
            for py in (-2.4, 2.4):
                create_mesh_ellipsoid(f"SD_PilingIce_{px}_{py}", (0.28, 0.28, 0.09), subdiv=1, loc=(px, py, 0.03), mat=sd_snow_mat, col=col_sd)

        # Subtle Raka Cold Breath Vapor Puff (soft translucent mist, offset cleanly forward-left of mouth, never covers eyes!)
        mat_breath = make_toon_material("SD_BreathVaporMat", "#EEF8FF", emit_strength=0.95, alpha=0.22)
        br_obj = create_mesh_ellipsoid("SD_BreathPuff_Raka", (0.11, 0.08, 0.07), subdiv=2, loc=(-0.38, -0.26, dock_z + 1.38), mat=mat_breath, col=col_sd)
        br_obj.visible_shadow = False
        for f, bx, bz, bsc in [(0, -0.38, dock_z + 1.38, 0.25), (16, -0.28, dock_z + 1.44, 1.0), (34, -0.16, dock_z + 1.54, 0.15), (64, -0.38, dock_z + 1.38, 0.25), (82, -0.28, dock_z + 1.44, 1.0), (104, -0.16, dock_z + 1.54, 0.01)]:
            br_obj.location = (bx, -0.26, bz); br_obj.scale = (bsc, bsc, bsc)
            br_obj.keyframe_insert("location", frame=f); br_obj.keyframe_insert("scale", frame=f)
        set_visibility_window(br_obj, show_frame=0, hide_frame=108)

        # --- 6. CLEAN LAYERED TRANSLUCENT CYAN COMPASS RING BEHIND RAKA (ZERO HEAD/SHOULDER CLIP!) ---
        _hide_reversible(halo_grp)
        sd_halo_outer_mat = _make_sd_transparent_cyan_halo("SD_CyanRingOuterMat", "#38EFFF", alpha=0.34, emit=1.9)
        sd_halo_inner_mat = _make_sd_transparent_cyan_halo("SD_CyanRingInnerMat", "#78FAFF", alpha=0.24, emit=1.5)
        sd_halo = bpy.data.objects.new("SD_HookCompassHalo", None)
        # Placed strictly 1.35m BEHIND Raka (-0.55, 0.0) in Y, rotating cleanly around Y so NEVER intersects head/shoulders!
        sd_halo.location = (-0.55, 1.35, 2.08)
        col_sd.objects.link(sd_halo)
        bpy.ops.mesh.primitive_torus_add(major_radius=1.18, minor_radius=0.024, location=(0, 0, 0), rotation=(math.radians(90), 0, 0))
        sh1 = bpy.context.active_object; sh1.name = "SD_HookRingOuter"; sh1.data.materials.append(sd_halo_outer_mat); sh1.visible_shadow = False
        bpy.context.scene.collection.objects.unlink(sh1); col_sd.objects.link(sh1); sh1.parent = sd_halo
        bpy.ops.mesh.primitive_torus_add(major_radius=0.92, minor_radius=0.014, location=(0, 0, 0), rotation=(math.radians(90), 0, 0))
        sh2 = bpy.context.active_object; sh2.name = "SD_HookRingInner"; sh2.data.materials.append(sd_halo_inner_mat); sh2.visible_shadow = False
        bpy.context.scene.collection.objects.unlink(sh2); col_sd.objects.link(sh2); sh2.parent = sd_halo
        # 8 crisp compass dial ticks around outer ring
        for ti in range(8):
            ang = (ti / 8.0) * math.tau
            tk = create_mesh_box(f"SD_HookTick_{ti}", (0.04, 0.015, 0.14 if ti % 2 == 0 else 0.08), loc=(math.sin(ang) * 1.18, 0.0, math.cos(ang) * 1.18), rot=(0, ang, 0), mat=sd_halo_outer_mat, col=col_sd, bevel=0.0, pivot_bottom=False)
            tk.visible_shadow = False; tk.parent = sd_halo
        set_visibility_window(sd_halo, show_frame=0, hide_frame=90)
        for f, ry, sc in [(0, 0.0, 1.04), (58, 3.6, 1.0), (88, 5.8, 0.01)]:
            sd_halo.rotation_euler = (0.0, ry, 0.0); sd_halo.scale = (sc, sc, sc)
            sd_halo.keyframe_insert("rotation_euler", frame=f); sd_halo.keyframe_insert("scale", frame=f)

        # BACKGROUND: Layered distant floating sea icebergs adding horizon depth!
        for bi, (bx, by, rx, ry, rz) in enumerate([(-6.5, 22.0, 2.4, 1.8, 1.25), (3.8, 25.5, 2.8, 2.0, 1.55), (12.5, 19.0, 2.1, 1.6, 1.10)]):
            create_mesh_ellipsoid(f"SD_FarIceBerg_{bi}", (rx, ry, rz), subdiv=2, loc=(bx, by, rz * 0.25), rot=(0, 0, bi * 1.1), mat=sd_snow_mat, col=col_sd)

    # 5) THIN GREASE PENCIL LINE ART
    setup_grease_pencil_line_art(scene, col_hero, col_ctx, hero_thickness=3, ctx_thickness=1)

    # 6) CONTINUOUS 3D CAMERA RIG (LOCKED!)
    cam_obj, _ = build_animated_camera(scene, CAMERA_KEYFRAMES, START_F, END_F)

    # 7) UNIFORM 2.5D PYTHON CHARACTERS & NPCs (MAIN TIMING LOCKED; ONLY NPC2 GROUND-CONTACT FIXED IN SD!)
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
        if enable_sd_upgrade:
            # Grounded strictly atop SD_Cabin1_PorchDeck (z = 2.62m, x = -5.61..-5.10, y = 1.48 -> >1.7m above cliff & >=0.46m off Cabin1!)
            return {"pos": (-5.95 + u * 0.85, 1.48, 2.62), "facing_yaw": 12.0, "visible": f >= 205, "animation": "walk", "eyes": "honey_oval"}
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
