"""
scene_03_thimphu.py (v5 Technical Artist SD_Thimphu Upgrade) — Persimpangan Norzin Lam, Thimphu, Bhutan
Frames 862..1202 (28.73s .. 40.07s @ 30fps)
100% Reversible Upgrade (`enable_sd_upgrade=True`, collection `SD_Thimphu`, prefix `SD_`):
  - ZERO changes to animation timing, STOP A / GO B & swap keyframes, camera orbit, or duration!
  - Tugas 1: Stylized Norzin Lam asphalt with crisp road markings, zebra crosswalks, fine cracks, tire stains,
             subtle aggregate bump, light dampness sheen for soft reflections & grounded AO.
  - Tugas 2: Authentic 4-pillar open Bhutanese octagonal traffic pavilion (`SD_Booth_*`) with beveled edges,
             hollow interior floor deck (`z=0.52m`, ZERO leg burial!), weathered red timber + wood wear,
             soft metallic antique gold ornaments, teal lotus trim & strong joint/floor AO; 4 corner pillars
             at 45/135/225/315 deg keep Tashi's face, cap & gesturing arms 100% unobstructed at @36.2s & @38.3s!
  - Tugas 3: Solid stylized-toon painted vehicles (`SD_BhutanVeh_0..5`) in `SD_Thimphu` — ZERO wireframe
             GP Line Art creases, proper semantic paint/rubber/alloy/tinted-glass materials, collision-free
             Lane A (r=3.95m) / Lane B (r=6.95m) radii preserving 100% identical STOP/GO/swap keyframes!
  - Tugas 4: Full 360° Bhutanese set dressing: carved Bhutanese facade friezes, lotus medallions, Rabsel
             window pediments & warm weathered stucco on all 12 buildings; 6 catenary Lungta prayer flag
             garlands; low Bhutanese sidewalk railings; roundabout/street signs; ornate Bhutanese street
             lamps (zero camera near-clip intrusion!); marigold/rhododendron flower planters; & uniform
             2.5D Python Bhutanese Gho/Kira background pedestrians grounded accurately on sidewalks (`0.000m`)!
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
    create_mesh_box, create_mesh_cylinder, create_mesh_ellipsoid,
    set_visibility_window, add_chunky_bevel, _hex_to_rgba,
    animate_procedural_wave, animate_architectural_buildup,
    build_animated_camera,
)
from asset_library import build_sculpted_mountain_range
from asset_loader import import_asset, scatter_asset_instances
from char_bridge import (
    load_vo_lipsync, render_character_frames_for_scene, create_character_billboard_in_blender,
)
from raka_character import RakaCharacter
from tashi_character import TashiCharacter
from npc_25d_factory import NPC_Bhutan_Gho1, NPC_Bhutan_Kira1, NPC_Bhutan_Gho2


SCENE_NAME = "scene_03_thimphu"
START_F = SCENES[SCENE_NAME]["start"]   # 862
END_F = SCENES[SCENE_NAME]["end"]       # 1202


def _build_camera_keyframes():
    kfs = [
        (862,  (0.0,  -10.2, 3.6),  (0.0,  0.0, 2.0),  25.0, "snap"),
        (930,  (-4.1,  -7.6, 2.8),  (-3.6, -2.5, 2.4), 29.0, "overshoot"),
        (1015, (-3.4,  -7.2, 3.1),  (-3.6, -2.5, 3.1), 27.0, "expo"),
    ]
    orbit_steps = 8
    f_orb_start, f_orb_end = 1038, 1160
    for i in range(orbit_steps + 1):
        u = i / float(orbit_steps)
        ang = math.radians(-105.0 + u * 295.0)
        r = 6.2 - math.sin(u * math.pi) * 1.15
        z = 2.08 + math.sin(u * math.tau) * 0.22
        f = int(round(f_orb_start + u * (f_orb_end - f_orb_start)))
        kfs.append((f, (math.cos(ang) * r, math.sin(ang) * r, z), (0.0, 0.0, 1.78), 26.0, "linear"))
    kfs.append((1182, (4.8, -5.6, 2.15), (4.7, -1.6, 1.60), 30.0, "overshoot"))
    kfs.append((1202, (0.35, -3.5, 1.98), (0.0, 0.0, 1.85), 29.0, "snap"))
    return kfs


CAMERA_KEYFRAMES = _build_camera_keyframes()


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


def _build_bhutan_building(name, loc, rot_z, col, wall_hex="#F4EDE0", height_scale=1.0):
    mat_stucco = make_toon_material(f"BhutanStucco_{wall_hex}", wall_hex, tex_type="painted", tex_scale=2.2, tex_contrast=0.08, shadow_factor=0.36)
    mat_stone = make_toon_material("BhutanFoundStone", "#7D756D", tex_type="stone", tex_scale=2.6, shadow_factor=0.30)
    mat_red = make_toon_material("BhutanKhemarRed", "#A82820", tex_type="wood", tex_scale=2.2, shadow_factor=0.28)
    mat_gold = make_toon_material("BhutanGoldTrim", "#F0B22A", tex_type="painted", tex_contrast=0.06, highlight_boost=0.28)
    mat_teal = make_toon_material("BhutanRabselTeal", "#297D7B", tex_type="painted", tex_contrast=0.08)
    mat_roof = make_toon_material("BhutanRoofSlate", "#2B5B4B", tex_type="painted", tex_contrast=0.08, shadow_factor=0.28)
    mat_glass = make_toon_material("BhutanWinGlass", "#3C7AA6", tex_type="painted", tex_contrast=0.04, highlight_boost=0.34)
    mat_wood = make_toon_material("BhutanDoorWood", "#5A3824", tex_type="wood")

    parent = bpy.data.objects.new(f"Bldg_{name}", None)
    parent.location = loc
    parent.rotation_euler = (0, 0, rot_z)
    parent.scale = (1.0, 1.0, height_scale)
    col.objects.link(parent)

    base = create_mesh_box(f"{name}_base", (6.8, 4.6, 0.72), loc=(0, 0, 0), mat=mat_stone, col=col, bevel=0.04); base.parent = parent
    plinth = create_mesh_box(f"{name}_plinth", (6.5, 4.35, 0.25), loc=(0, 0, 0.68), mat=mat_red, col=col, bevel=0.02); plinth.parent = parent
    body = create_mesh_box(f"{name}_body", (6.3, 4.1, 6.4), loc=(0, 0, 0.85), mat=mat_stucco, col=col, bevel=0.05); body.parent = parent
    band = create_mesh_box(f"{name}_khemar", (6.55, 4.35, 0.66), loc=(0, 0, 6.55), mat=mat_red, col=col, bevel=0.03); band.parent = parent
    gband = create_mesh_box(f"{name}_gtrim", (6.65, 4.42, 0.18), loc=(0, 0, 6.45), mat=mat_gold, col=col, bevel=0.02); gband.parent = parent
    r1 = create_mesh_box(f"{name}_rf1", (7.6, 5.4, 0.34), loc=(0, 0, 7.35), mat=mat_roof, col=col, bevel=0.06); r1.parent = parent
    r2 = create_mesh_box(f"{name}_rf2", (5.4, 3.8, 0.56), loc=(0, 0, 7.78), mat=mat_roof, col=col, bevel=0.06); r2.parent = parent
    fin = create_mesh_cylinder(f"{name}_fin", 0.14, 0.68, segments=8, loc=(0, 0, 8.32), mat=mat_gold, col=col, radius_top=0.03); fin.parent = parent
    create_mesh_box(f"{name}_dfr", (1.35, 0.18, 1.95), loc=(0, -2.06, 0.85), mat=mat_red, col=col, bevel=0.02).parent = parent
    create_mesh_box(f"{name}_door", (1.06, 0.12, 1.78), loc=(0, -2.10, 0.85), mat=mat_wood, col=col, bevel=0.02).parent = parent
    create_mesh_box(f"{name}_awn", (2.15, 0.72, 0.14), loc=(0, -2.35, 2.72), rot=(math.radians(22), 0, 0), mat=mat_teal, col=col, bevel=0.02).parent = parent

    for f_idx, floor_z in enumerate((1.55, 3.35, 4.95)):
        if f_idx >= 1:
            create_mesh_box(f"{name}_rabsel_{f_idx}", (5.2, 0.44, 1.18), loc=(0, -2.12, floor_z - 0.05), mat=mat_red if f_idx == 2 else mat_teal, col=col, bevel=0.03).parent = parent
        for wx in (-1.85, 0.0, 1.85):
            if f_idx == 0 and wx == 0.0:
                continue
            y_win = -2.30 if f_idx >= 1 else -2.06
            create_mesh_box(f"{name}_wf_{f_idx}_{wx}", (1.08, 0.18, 1.08), loc=(wx, y_win, floor_z), mat=mat_teal if f_idx == 1 else mat_red, col=col, bevel=0.02).parent = parent
            create_mesh_box(f"{name}_wc_{f_idx}_{wx}", (1.36, 0.28, 0.24), loc=(wx, y_win - 0.05, floor_z + 1.05), mat=mat_gold, col=col, bevel=0.02).parent = parent
            create_mesh_box(f"{name}_wg_{f_idx}_{wx}", (0.76, 0.09, 0.76), loc=(wx, y_win - 0.06, floor_z + 0.14), mat=mat_glass, col=col, bevel=0.01).parent = parent
    return parent


# ============================================================================
# SD_THIMPHU STUDIO SHADERS & ARCHITECTURAL BUILDERS (100% REVERSIBLE!)
# ============================================================================

def _make_sd_thimphu_asphalt_material(name="SD_NorzinAsphaltMat"):
    """
    Tugas 1 — Stylized Norzin Lam Damp-Sheen Asphalt:
      - Calm mid-dark slate asphalt (#3E4654..#4D5666) with narrow +/-8% tonal range (never pure black, never noisy!)
      - 2-scale variation: broad gentle tire/weathering wear + distance-faded fine aggregate micro-grit
      - Subtle hairline cracks (Voronoi DISTANCE_TO_EDGE) & low micro bump (0.09)
      - Organic light dampness patches (Roughness 0.24..0.38 + soft Coat=0.24 vs dry 0.78..0.88) for painterly sky/pavilion reflections!
      - Grounded AO (1.25m) under gazebo plinth, curbs & wheels!
    """
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    tc = nt.nodes.new("ShaderNodeTexCoord")

    # Distance fade so micro aggregate stays clean without moire in far lane
    cam_d = nt.nodes.new("ShaderNodeCameraData")
    far_fade = nt.nodes.new("ShaderNodeMapRange"); far_fade.clamp = True
    far_fade.inputs["From Min"].default_value = 6.0; far_fade.inputs["From Max"].default_value = 22.0
    far_fade.inputs["To Min"].default_value = 1.0; far_fade.inputs["To Max"].default_value = 0.25
    nt.links.new(cam_d.outputs["View Z Depth"], far_fade.inputs["Value"])

    # 1) Large organic wear/stain patches (scale=0.35) + fine asphalt micro-aggregate (scale=16.0)
    n_mac = nt.nodes.new("ShaderNodeTexNoise")
    n_mac.inputs["Scale"].default_value = 0.35; n_mac.inputs["Detail"].default_value = 3.5; n_mac.inputs["Roughness"].default_value = 0.56
    nt.links.new(tc.outputs["Object"], n_mac.inputs["Vector"])

    n_mic = nt.nodes.new("ShaderNodeTexNoise")
    n_mic.inputs["Scale"].default_value = 16.0; n_mic.inputs["Detail"].default_value = 3.0; n_mic.inputs["Roughness"].default_value = 0.62
    nt.links.new(tc.outputs["Object"], n_mic.inputs["Vector"])

    # Concentric subtle tire-track darkening along Lane A (r=3.95m) & Lane B (r=6.95m)
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    sep_p = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(geom.outputs["Position"], sep_p.inputs["Vector"])
    v_xy = nt.nodes.new("ShaderNodeCombineXYZ")
    nt.links.new(sep_p.outputs["X"], v_xy.inputs["X"]); nt.links.new(sep_p.outputs["Y"], v_xy.inputs["Y"])
    r_len = nt.nodes.new("ShaderNodeVectorMath"); r_len.operation = "LENGTH"; nt.links.new(v_xy.outputs["Vector"], r_len.inputs[0])

    # Distance to Lane A (3.95) and Lane B (6.95)
    d_la = nt.nodes.new("ShaderNodeMath"); d_la.operation = "SUBTRACT"; d_la.inputs[1].default_value = 3.95; nt.links.new(r_len.outputs["Value"], d_la.inputs[0])
    ad_la = nt.nodes.new("ShaderNodeMath"); ad_la.operation = "ABSOLUTE"; nt.links.new(d_la.outputs["Value"], ad_la.inputs[0])
    m_la = nt.nodes.new("ShaderNodeMapRange"); m_la.clamp = True; m_la.inputs["From Min"].default_value = 0.20; m_la.inputs["From Max"].default_value = 1.05; m_la.inputs["To Min"].default_value = 0.14; m_la.inputs["To Max"].default_value = 0.0
    nt.links.new(ad_la.outputs["Value"], m_la.inputs["Value"])

    d_lb = nt.nodes.new("ShaderNodeMath"); d_lb.operation = "SUBTRACT"; d_lb.inputs[1].default_value = 6.95; nt.links.new(r_len.outputs["Value"], d_lb.inputs[0])
    ad_lb = nt.nodes.new("ShaderNodeMath"); ad_lb.operation = "ABSOLUTE"; nt.links.new(d_lb.outputs["Value"], ad_lb.inputs[0])
    m_lb = nt.nodes.new("ShaderNodeMapRange"); m_lb.clamp = True; m_lb.inputs["From Min"].default_value = 0.20; m_lb.inputs["From Max"].default_value = 1.05; m_lb.inputs["To Min"].default_value = 0.14; m_lb.inputs["To Max"].default_value = 0.0
    nt.links.new(ad_lb.outputs["Value"], m_lb.inputs["Value"])
    tire_mask = nt.nodes.new("ShaderNodeMath"); tire_mask.operation = "MAXIMUM"
    nt.links.new(m_la.outputs["Result"], tire_mask.inputs[0]); nt.links.new(m_lb.outputs["Result"], tire_mask.inputs[1])

    # Subtle hairline asphalt cracks (Voronoi DISTANCE_TO_EDGE)
    vor_c = nt.nodes.new("ShaderNodeTexVoronoi")
    vor_c.feature = "DISTANCE_TO_EDGE"; vor_c.inputs["Scale"].default_value = 0.68
    nt.links.new(tc.outputs["Object"], vor_c.inputs["Vector"])
    crk_r = nt.nodes.new("ShaderNodeValToRGB")
    crk_r.color_ramp.elements[0].position = 0.000; crk_r.color_ramp.elements[0].color = (0.64, 0.66, 0.70, 1.0)
    crk_r.color_ramp.elements[1].position = 0.012; crk_r.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(vor_c.outputs["Distance"], crk_r.inputs["Fac"])

    # Base cool-slate asphalt palette (calm stylized mid-dark, zero crushed black!)
    base_r = nt.nodes.new("ShaderNodeValToRGB")
    base_r.color_ramp.elements[0].position = 0.22; base_r.color_ramp.elements[0].color = _hex_to_rgba("#3D4554")
    base_r.color_ramp.elements[1].position = 0.78; base_r.color_ramp.elements[1].color = _hex_to_rgba("#4E5768")
    nt.links.new(n_mac.outputs["Fac"], base_r.inputs["Fac"])

    # Subtle darkening along tire tracks + damp spots + fine hairline cracks
    n_damp = nt.nodes.new("ShaderNodeTexNoise")
    n_damp.inputs["Scale"].default_value = 0.26; n_damp.inputs["Detail"].default_value = 3.0; n_damp.inputs["Distortion"].default_value = 0.35
    nt.links.new(tc.outputs["Object"], n_damp.inputs["Vector"])
    damp_mask = nt.nodes.new("ShaderNodeMapRange"); damp_mask.clamp = True
    damp_mask.inputs["From Min"].default_value = 0.46; damp_mask.inputs["From Max"].default_value = 0.68
    nt.links.new(n_damp.outputs["Fac"], damp_mask.inputs["Value"])

    m_tire = nt.nodes.new("ShaderNodeMix"); m_tire.data_type = "RGBA"; m_tire.inputs[7].default_value = _hex_to_rgba("#2D333F")
    nt.links.new(tire_mask.outputs["Value"], m_tire.inputs["Factor"]); nt.links.new(base_r.outputs["Color"], m_tire.inputs[6])

    m_damp_c = nt.nodes.new("ShaderNodeMix"); m_damp_c.data_type = "RGBA"; m_damp_c.blend_type = "MULTIPLY"; m_damp_c.inputs[7].default_value = (0.82, 0.85, 0.90, 1.0)
    nt.links.new(damp_mask.outputs["Result"], m_damp_c.inputs["Factor"]); nt.links.new(m_tire.outputs[2], m_damp_c.inputs[6])

    m_crk = nt.nodes.new("ShaderNodeMix"); m_crk.data_type = "RGBA"; m_crk.blend_type = "MULTIPLY"; m_crk.inputs["Factor"].default_value = 0.40
    nt.links.new(m_damp_c.outputs[2], m_crk.inputs[6]); nt.links.new(crk_r.outputs["Color"], m_crk.inputs[7])

    # Grounded Ambient Occlusion (cool Himalayan slate shadow under pavilion, curbs & vehicles!)
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion"); ao.samples = 8; ao.inputs["Distance"].default_value = 1.35
    ao_r = nt.nodes.new("ShaderNodeValToRGB")
    ao_r.color_ramp.elements[0].position = 0.14; ao_r.color_ramp.elements[0].color = (0.28, 0.31, 0.42, 1.0)
    ao_r.color_ramp.elements[1].position = 0.88; ao_r.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(ao.outputs["AO"], ao_r.inputs["Fac"])
    m_ao = nt.nodes.new("ShaderNodeMix"); m_ao.data_type = "RGBA"; m_ao.blend_type = "MULTIPLY"; m_ao.inputs["Factor"].default_value = 0.58
    nt.links.new(m_crk.outputs[2], m_ao.inputs[6]); nt.links.new(ao_r.outputs["Color"], m_ao.inputs[7])

    # Light damp reflection roughness (dry 0.82 -> gentle damp sheen 0.28!) + subtle damp Coat (0.0 -> 0.24)
    r_mix = nt.nodes.new("ShaderNodeMix"); r_mix.data_type = "FLOAT"
    r_mix.inputs["A"].default_value = 0.82
    r_mix.inputs["B"].default_value = 0.28
    nt.links.new(damp_mask.outputs["Result"], r_mix.inputs["Factor"])

    coat_mix = nt.nodes.new("ShaderNodeMix"); coat_mix.data_type = "FLOAT"
    coat_mix.inputs["A"].default_value = 0.0
    coat_mix.inputs["B"].default_value = 0.24
    nt.links.new(damp_mask.outputs["Result"], coat_mix.inputs["Factor"])

    # Gentle aggregate + crack bump flattened slightly in damp patches (strength <= 0.09!)
    b_raw = nt.nodes.new("ShaderNodeMath"); b_raw.operation = "MULTIPLY_ADD"; b_raw.inputs[1].default_value = 0.65
    nt.links.new(n_mic.outputs["Fac"], b_raw.inputs[0])
    b_crk = nt.nodes.new("ShaderNodeMath"); b_crk.operation = "MULTIPLY"; b_crk.inputs[1].default_value = 0.35
    nt.links.new(crk_r.outputs["Color"], b_crk.inputs[0]); nt.links.new(b_crk.outputs["Value"], b_raw.inputs[2])

    b_str_base = nt.nodes.new("ShaderNodeMix"); b_str_base.data_type = "FLOAT"
    b_str_base.inputs["A"].default_value = 0.09
    b_str_base.inputs["B"].default_value = 0.03
    nt.links.new(damp_mask.outputs["Result"], b_str_base.inputs["Factor"])
    b_str = nt.nodes.new("ShaderNodeMath"); b_str.operation = "MULTIPLY"
    nt.links.new(b_str_base.outputs["Result"], b_str.inputs[0]); nt.links.new(far_fade.outputs["Result"], b_str.inputs[1])

    bump = nt.nodes.new("ShaderNodeBump"); bump.inputs["Distance"].default_value = 0.010
    nt.links.new(b_str.outputs["Value"], bump.inputs["Strength"]); nt.links.new(b_raw.outputs["Value"], bump.inputs["Height"])

    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Specular IOR Level"].default_value = 0.36
    bsdf.inputs["Coat Roughness"].default_value = 0.16
    nt.links.new(m_ao.outputs[2], bsdf.inputs["Base Color"])
    nt.links.new(r_mix.outputs["Result"], bsdf.inputs["Roughness"])
    nt.links.new(coat_mix.outputs["Result"], bsdf.inputs["Coat Weight"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _make_sd_road_marking_material(name="SD_RoadMarkingPaintMat", paint_hex="#EBE6DA"):
    """Weathered painted road-marking stripe with subtle asphalt texture wear & realistic matte roughness."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    n1 = nt.nodes.new("ShaderNodeTexNoise"); n1.inputs["Scale"].default_value = 6.5; n1.inputs["Detail"].default_value = 3.5
    nt.links.new(tc.outputs["Object"], n1.inputs["Vector"])
    wear = nt.nodes.new("ShaderNodeMapRange"); wear.clamp = True; wear.inputs["From Min"].default_value = 0.25; wear.inputs["From Max"].default_value = 0.72
    nt.links.new(n1.outputs["Fac"], wear.inputs["Value"])
    m_c = nt.nodes.new("ShaderNodeMix"); m_c.data_type = "RGBA"
    m_c.inputs[6].default_value = _hex_to_rgba("#9B9A94")  # Scuffed worn paint
    m_c.inputs[7].default_value = _hex_to_rgba(paint_hex)
    nt.links.new(wear.outputs["Result"], m_c.inputs["Factor"])

    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.70
    bsdf.inputs["Specular IOR Level"].default_value = 0.24
    nt.links.new(m_c.outputs[2], bsdf.inputs["Base Color"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _make_sd_sidewalk_stone_material(name="SD_SidewalkStoneMat"):
    """Warm Himalayan dressed sandstone sidewalk paving with calm mortar lines, subtle dirt & curb AO."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1.35, 1.35, 1.0)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    brick = nt.nodes.new("ShaderNodeTexBrick")
    brick.offset = 0.5; brick.inputs["Scale"].default_value = 1.0
    brick.inputs["Mortar Size"].default_value = 0.014; brick.inputs["Mortar Smooth"].default_value = 0.25
    brick.inputs["Brick Width"].default_value = 1.0; brick.inputs["Row Height"].default_value = 0.72
    brick.inputs["Color1"].default_value = _hex_to_rgba("#C8BEB0")
    brick.inputs["Color2"].default_value = _hex_to_rgba("#BAB0A0")
    brick.inputs["Mortar"].default_value = _hex_to_rgba("#7A7268")
    nt.links.new(mp.outputs["Vector"], brick.inputs["Vector"])

    n_d = nt.nodes.new("ShaderNodeTexNoise"); n_d.inputs["Scale"].default_value = 1.2; n_d.inputs["Detail"].default_value = 3.0
    nt.links.new(tc.outputs["Object"], n_d.inputs["Vector"])
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion"); ao.samples = 8; ao.inputs["Distance"].default_value = 1.05
    ao_r = nt.nodes.new("ShaderNodeValToRGB")
    ao_r.color_ramp.elements[0].position = 0.16; ao_r.color_ramp.elements[0].color = (0.36, 0.34, 0.38, 1.0)
    ao_r.color_ramp.elements[1].position = 0.88; ao_r.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(ao.outputs["AO"], ao_r.inputs["Fac"])
    m_ao = nt.nodes.new("ShaderNodeMix"); m_ao.data_type = "RGBA"; m_ao.blend_type = "MULTIPLY"; m_ao.inputs["Factor"].default_value = 0.52
    nt.links.new(brick.outputs["Color"], m_ao.inputs[6]); nt.links.new(ao_r.outputs["Color"], m_ao.inputs[7])

    bump = nt.nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.09; bump.inputs["Distance"].default_value = 0.010
    nt.links.new(n_d.outputs["Fac"], bump.inputs["Height"])

    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.86
    bsdf.inputs["Specular IOR Level"].default_value = 0.14
    nt.links.new(m_ao.outputs[2], bsdf.inputs["Base Color"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _make_sd_bhutan_red_wood_material(name="SD_BhutanRedWoodMat", base_hex="#A4281E", dark_hex="#681612", wear_hex="#CE6C46"):
    """Tugas 2 — Authentic Bhutanese Painted Vermilion Timber with Wood Grain, Sun-Wear on Edges & Strong Joint AO!"""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    geom = nt.nodes.new("ShaderNodeNewGeometry")

    mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1.6, 1.6, 5.2)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.wave_type = "BANDS"; wave.bands_direction = "X"; wave.wave_profile = "SIN"
    wave.inputs["Scale"].default_value = 2.4; wave.inputs["Distortion"].default_value = 2.2; wave.inputs["Detail"].default_value = 2.5
    nt.links.new(mp.outputs["Vector"], wave.inputs["Vector"])
    n_f = nt.nodes.new("ShaderNodeTexNoise"); n_f.inputs["Scale"].default_value = 7.0; n_f.inputs["Detail"].default_value = 3.5
    nt.links.new(mp.outputs["Vector"], n_f.inputs["Vector"])

    # Combine wood grain
    g_m = nt.nodes.new("ShaderNodeMath"); g_m.operation = "MULTIPLY_ADD"; g_m.inputs[1].default_value = 0.55
    nt.links.new(wave.outputs["Fac"], g_m.inputs[0])
    gn = nt.nodes.new("ShaderNodeMath"); gn.operation = "MULTIPLY"; gn.inputs[1].default_value = 0.45
    nt.links.new(n_f.outputs["Fac"], gn.inputs[0]); nt.links.new(gn.outputs["Value"], g_m.inputs[2])

    pal = nt.nodes.new("ShaderNodeValToRGB")
    pal.color_ramp.elements[0].position = 0.22; pal.color_ramp.elements[0].color = _hex_to_rgba(dark_hex)
    pal.color_ramp.elements[1].position = 0.80; pal.color_ramp.elements[1].color = _hex_to_rgba(base_hex)
    nt.links.new(g_m.outputs["Value"], pal.inputs["Fac"])

    # Subtle weathered edge wear via Pointiness + micro-noise (never chalky white!)
    pt = nt.nodes.new("ShaderNodeMapRange"); pt.clamp = True; pt.inputs["From Min"].default_value = 0.52; pt.inputs["From Max"].default_value = 0.64
    nt.links.new(geom.outputs["Pointiness"], pt.inputs["Value"])
    ew = nt.nodes.new("ShaderNodeMath"); ew.operation = "MULTIPLY"
    nt.links.new(pt.outputs["Result"], ew.inputs[0]); nt.links.new(n_f.outputs["Fac"], ew.inputs[1])
    ew_s = nt.nodes.new("ShaderNodeMath"); ew_s.operation = "MULTIPLY"; ew_s.inputs[1].default_value = 0.52
    nt.links.new(ew.outputs["Value"], ew_s.inputs[0])

    m_wear = nt.nodes.new("ShaderNodeMix"); m_wear.data_type = "RGBA"
    m_wear.inputs[7].default_value = _hex_to_rgba(wear_hex)
    nt.links.new(ew_s.outputs["Value"], m_wear.inputs["Factor"]); nt.links.new(pal.outputs["Color"], m_wear.inputs[6])

    # Strong AO at pillar-to-rail, bracket-to-eave & step joints!
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion"); ao.samples = 8; ao.inputs["Distance"].default_value = 0.85
    ao_r = nt.nodes.new("ShaderNodeValToRGB")
    ao_r.color_ramp.elements[0].position = 0.14; ao_r.color_ramp.elements[0].color = (0.24, 0.14, 0.16, 1.0)
    ao_r.color_ramp.elements[1].position = 0.88; ao_r.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(ao.outputs["AO"], ao_r.inputs["Fac"])
    m_ao = nt.nodes.new("ShaderNodeMix"); m_ao.data_type = "RGBA"; m_ao.blend_type = "MULTIPLY"; m_ao.inputs["Factor"].default_value = 0.62
    nt.links.new(m_wear.outputs[2], m_ao.inputs[6]); nt.links.new(ao_r.outputs["Color"], m_ao.inputs[7])

    # Painted wood satin roughness variation (0.44..0.64) + fine grain bump (0.14)
    r_r = nt.nodes.new("ShaderNodeValToRGB")
    r_r.color_ramp.elements[0].position = 0.25; r_r.color_ramp.elements[0].color = (0.44, 0.44, 0.44, 1.0)
    r_r.color_ramp.elements[1].position = 0.78; r_r.color_ramp.elements[1].color = (0.64, 0.64, 0.64, 1.0)
    nt.links.new(n_f.outputs["Fac"], r_r.inputs["Fac"])

    bump = nt.nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.14; bump.inputs["Distance"].default_value = 0.008
    nt.links.new(g_m.outputs["Value"], bump.inputs["Height"])

    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Specular IOR Level"].default_value = 0.40
    bsdf.inputs["Coat Weight"].default_value = 0.12
    bsdf.inputs["Coat Roughness"].default_value = 0.36
    nt.links.new(m_ao.outputs[2], bsdf.inputs["Base Color"])
    nt.links.new(r_r.outputs["Color"], bsdf.inputs["Roughness"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _make_sd_bhutan_gold_material(name="SD_BhutanSoftGoldMat", base_hex="#DAA232", dark_hex="#A8741E"):
    """Tugas 2 — Soft Satin Metallic Antique Bhutanese Gold (Roughness 0.30..0.44, Metallic 0.78, subtle AO & patina!)."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    tc = nt.nodes.new("ShaderNodeTexCoord")

    n1 = nt.nodes.new("ShaderNodeTexNoise"); n1.inputs["Scale"].default_value = 4.5; n1.inputs["Detail"].default_value = 3.5
    nt.links.new(tc.outputs["Object"], n1.inputs["Vector"])
    pal = nt.nodes.new("ShaderNodeValToRGB")
    pal.color_ramp.elements[0].position = 0.25; pal.color_ramp.elements[0].color = _hex_to_rgba(dark_hex)
    pal.color_ramp.elements[1].position = 0.78; pal.color_ramp.elements[1].color = _hex_to_rgba(base_hex)
    nt.links.new(n1.outputs["Fac"], pal.inputs["Fac"])

    ao = nt.nodes.new("ShaderNodeAmbientOcclusion"); ao.samples = 8; ao.inputs["Distance"].default_value = 0.65
    ao_r = nt.nodes.new("ShaderNodeValToRGB")
    ao_r.color_ramp.elements[0].position = 0.15; ao_r.color_ramp.elements[0].color = (0.34, 0.24, 0.14, 1.0)
    ao_r.color_ramp.elements[1].position = 0.88; ao_r.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(ao.outputs["AO"], ao_r.inputs["Fac"])
    m_ao = nt.nodes.new("ShaderNodeMix"); m_ao.data_type = "RGBA"; m_ao.blend_type = "MULTIPLY"; m_ao.inputs["Factor"].default_value = 0.52
    nt.links.new(pal.outputs["Color"], m_ao.inputs[6]); nt.links.new(ao_r.outputs["Color"], m_ao.inputs[7])

    r_r = nt.nodes.new("ShaderNodeValToRGB")
    r_r.color_ramp.elements[0].position = 0.22; r_r.color_ramp.elements[0].color = (0.30, 0.30, 0.30, 1.0)
    r_r.color_ramp.elements[1].position = 0.80; r_r.color_ramp.elements[1].color = (0.44, 0.44, 0.44, 1.0)
    nt.links.new(n1.outputs["Fac"], r_r.inputs["Fac"])

    bump = nt.nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.06; bump.inputs["Distance"].default_value = 0.005
    nt.links.new(n1.outputs["Fac"], bump.inputs["Height"])

    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Metallic"].default_value = 0.78
    bsdf.inputs["Specular IOR Level"].default_value = 0.62
    nt.links.new(m_ao.outputs[2], bsdf.inputs["Base Color"])
    nt.links.new(r_r.outputs["Color"], bsdf.inputs["Roughness"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _make_sd_bhutan_stucco_material(name="SD_BhutanStuccoWarm", base_hex="#E4D9C4", shadow_hex="#CEC0A6"):
    """Calm hand-troweled Himalayan lime-plaster stucco (replaces flat glaring white boxes; stays behind Tashi in value hierarchy!)."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    tc = nt.nodes.new("ShaderNodeTexCoord")

    n_lg = nt.nodes.new("ShaderNodeTexNoise"); n_lg.inputs["Scale"].default_value = 0.55; n_lg.inputs["Detail"].default_value = 3.0
    nt.links.new(tc.outputs["Object"], n_lg.inputs["Vector"])
    n_sm = nt.nodes.new("ShaderNodeTexNoise"); n_sm.inputs["Scale"].default_value = 7.5; n_sm.inputs["Detail"].default_value = 3.0
    nt.links.new(tc.outputs["Object"], n_sm.inputs["Vector"])

    pal = nt.nodes.new("ShaderNodeValToRGB")
    pal.color_ramp.elements[0].position = 0.20; pal.color_ramp.elements[0].color = _hex_to_rgba(shadow_hex)
    pal.color_ramp.elements[1].position = 0.82; pal.color_ramp.elements[1].color = _hex_to_rgba(base_hex)
    nt.links.new(n_lg.outputs["Fac"], pal.inputs["Fac"])

    ao = nt.nodes.new("ShaderNodeAmbientOcclusion"); ao.samples = 8; ao.inputs["Distance"].default_value = 1.40
    ao_r = nt.nodes.new("ShaderNodeValToRGB")
    ao_r.color_ramp.elements[0].position = 0.14; ao_r.color_ramp.elements[0].color = (0.42, 0.39, 0.42, 1.0)
    ao_r.color_ramp.elements[1].position = 0.88; ao_r.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(ao.outputs["AO"], ao_r.inputs["Fac"])
    m_ao = nt.nodes.new("ShaderNodeMix"); m_ao.data_type = "RGBA"; m_ao.blend_type = "MULTIPLY"; m_ao.inputs["Factor"].default_value = 0.55
    nt.links.new(pal.outputs["Color"], m_ao.inputs[6]); nt.links.new(ao_r.outputs["Color"], m_ao.inputs[7])

    bump = nt.nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.08; bump.inputs["Distance"].default_value = 0.010
    nt.links.new(n_sm.outputs["Fac"], bump.inputs["Height"])

    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.88
    bsdf.inputs["Specular IOR Level"].default_value = 0.12
    nt.links.new(m_ao.outputs[2], bsdf.inputs["Base Color"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _make_sd_radial_decal_material(name="SD_ThimphuShadowMat", hex_col="#121622", max_alpha=0.52):
    """Soft radial ground contact shadow decal (zero hard polygon border!)."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    mat.surface_render_method = "BLENDED"
    nt = mat.node_tree; nt.nodes.clear()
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


def _make_sd_solid_car_material(name, base_hex, kind="paint"):
    """
    Tugas 3 — Solid Stylized-Toon / Painted Vehicle Shader (matching 2.5D character aesthetic, ZERO wireframe!).
    Supports distinct material roles: 'paint' (satin painted car body), 'rubber' (matte tires),
    'alloy' (brushed rims/bumpers), 'glass' (deep sky-tinted stylized windshield), 'headlight', 'taillight'.
    """
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    tc = nt.nodes.new("ShaderNodeTexCoord")

    n_p = nt.nodes.new("ShaderNodeTexNoise"); n_p.inputs["Scale"].default_value = 3.2; n_p.inputs["Detail"].default_value = 2.5
    nt.links.new(tc.outputs["Object"], n_p.inputs["Vector"])

    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    rgba = _hex_to_rgba(base_hex)
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion"); ao.samples = 8; ao.inputs["Distance"].default_value = 0.65
    ao_r = nt.nodes.new("ShaderNodeValToRGB")
    ao_r.color_ramp.elements[0].position = 0.14; ao_r.color_ramp.elements[0].color = (0.35, 0.36, 0.46, 1.0)
    ao_r.color_ramp.elements[1].position = 0.88; ao_r.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(ao.outputs["AO"], ao_r.inputs["Fac"])

    if kind == "paint":
        # Stylized hand-painted car enamel: gentle brushstroke tonal modulation + soft satin clearcoat + AO!
        darker = (rgba[0] * 0.84, rgba[1] * 0.85, rgba[2] * 0.90, 1.0)
        m_v = nt.nodes.new("ShaderNodeMix"); m_v.data_type = "RGBA"; m_v.inputs[6].default_value = darker; m_v.inputs[7].default_value = rgba
        nt.links.new(n_p.outputs["Fac"], m_v.inputs["Factor"])
        m_ao = nt.nodes.new("ShaderNodeMix"); m_ao.data_type = "RGBA"; m_ao.blend_type = "MULTIPLY"; m_ao.inputs["Factor"].default_value = 0.45
        nt.links.new(m_v.outputs[2], m_ao.inputs[6]); nt.links.new(ao_r.outputs["Color"], m_ao.inputs[7])
        nt.links.new(m_ao.outputs[2], bsdf.inputs["Base Color"])
        bsdf.inputs["Roughness"].default_value = 0.36
        bsdf.inputs["Specular IOR Level"].default_value = 0.52
        bsdf.inputs["Coat Weight"].default_value = 0.30
        bsdf.inputs["Coat Roughness"].default_value = 0.18
    elif kind == "glass":
        bsdf.inputs["Base Color"].default_value = _hex_to_rgba("#294B66")
        bsdf.inputs["Roughness"].default_value = 0.14
        bsdf.inputs["Specular IOR Level"].default_value = 0.78
        bsdf.inputs["Coat Weight"].default_value = 0.60
        bsdf.inputs["Coat Roughness"].default_value = 0.08
    elif kind == "rubber":
        bsdf.inputs["Base Color"].default_value = _hex_to_rgba("#232730")
        bsdf.inputs["Roughness"].default_value = 0.84
        bsdf.inputs["Specular IOR Level"].default_value = 0.14
    elif kind == "alloy":
        bsdf.inputs["Base Color"].default_value = _hex_to_rgba("#9AA2AE")
        bsdf.inputs["Metallic"].default_value = 0.72
        bsdf.inputs["Roughness"].default_value = 0.32
    elif kind == "headlight":
        bsdf.inputs["Base Color"].default_value = _hex_to_rgba("#FFF4CE")
        bsdf.inputs["Emission Color"].default_value = _hex_to_rgba("#FFEAB0")
        bsdf.inputs["Emission Strength"].default_value = 0.85
        bsdf.inputs["Roughness"].default_value = 0.16
    elif kind == "taillight":
        bsdf.inputs["Base Color"].default_value = _hex_to_rgba("#D62820")
        bsdf.inputs["Emission Color"].default_value = _hex_to_rgba("#E02820")
        bsdf.inputs["Emission Strength"].default_value = 0.75
        bsdf.inputs["Roughness"].default_value = 0.18
    else:
        bsdf.inputs["Base Color"].default_value = rgba
        bsdf.inputs["Roughness"].default_value = 0.50

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _upgrade_sd_textured_car_material(orig_mat, suffix_tag: str, tint_hex: str | None = None):
    """Preserve embedded atlas texture of GLB pickup/van while converting to smooth stylized painted Principled + AO!"""
    src_img = None
    if orig_mat and orig_mat.use_nodes:
        for nd in orig_mat.node_tree.nodes:
            if nd.type == "TEX_IMAGE" and nd.image:
                src_img = nd.image
                break
    mat = bpy.data.materials.new(f"SD_VehTex_{suffix_tag}")
    mat.use_nodes = True
    nt = mat.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")

    if src_img is not None:
        ti = nt.nodes.new("ShaderNodeTexImage"); ti.image = src_img
        col_out = ti.outputs["Color"]
    else:
        rgb = nt.nodes.new("ShaderNodeRGB"); rgb.outputs["Color"].default_value = _hex_to_rgba(tint_hex or "#D8D2C6")
        col_out = rgb.outputs["Color"]

    if tint_hex:
        mt = nt.nodes.new("ShaderNodeMix"); mt.data_type = "RGBA"; mt.inputs["Factor"].default_value = 0.24
        mt.inputs[7].default_value = _hex_to_rgba(tint_hex)
        nt.links.new(col_out, mt.inputs[6]); col_out = mt.outputs[2]

    ao = nt.nodes.new("ShaderNodeAmbientOcclusion"); ao.samples = 8; ao.inputs["Distance"].default_value = 0.65
    ao_r = nt.nodes.new("ShaderNodeValToRGB")
    ao_r.color_ramp.elements[0].position = 0.14; ao_r.color_ramp.elements[0].color = (0.36, 0.37, 0.46, 1.0)
    ao_r.color_ramp.elements[1].position = 0.88; ao_r.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(ao.outputs["AO"], ao_r.inputs["Fac"])
    m_ao = nt.nodes.new("ShaderNodeMix"); m_ao.data_type = "RGBA"; m_ao.blend_type = "MULTIPLY"; m_ao.inputs["Factor"].default_value = 0.44
    nt.links.new(col_out, m_ao.inputs[6]); nt.links.new(ao_r.outputs["Color"], m_ao.inputs[7])

    bsdf.inputs["Roughness"].default_value = 0.42
    bsdf.inputs["Specular IOR Level"].default_value = 0.48
    bsdf.inputs["Coat Weight"].default_value = 0.22
    bsdf.inputs["Coat Roughness"].default_value = 0.22
    nt.links.new(m_ao.outputs[2], bsdf.inputs["Base Color"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _build_catenary_cord(name, p0, p1, sag, radius, mat, col):
    curve_data = bpy.data.curves.new(f"{name}_c", type="CURVE")
    curve_data.dimensions = "3D"
    curve_data.bevel_depth = radius
    curve_data.bevel_resolution = 3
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


def _build_sd_octagonal_pavilion(booth_z, mats, col_sd):
    """
    Tugas 2 — Authentic Open 4-Pillar Bhutanese Octagonal Traffic Pavilion (`SD_Booth_*`):
      - HOLLOW interior floor deck at EXACT `z = booth_z = 0.520m` (ZERO leg burial!)
      - 8 beveled perimeter balustrade walls (`r = 1.34m`, >1.0m air gap around Tashi!)
      - 4 chamfered corner pillars at `45, 135, 225, 315 deg` (`r = 1.34m`, >= 26 deg clear of camera-to-face at @36.2s & @38.3s, >0.58m clear of gesturing arms!)
      - Layered beveled two-tier Bhutanese pagoda roof starting at `z = 3.24m` (>0.78m above Tashi's peaked cap!)
      - Preserves EXACT buildup timing (`start_f=1004, total_dur_f=28`)!
    """
    m_stone, m_red, m_cream, m_gold, m_teal, m_deck, m_roof_tile = (
        mats["stone"], mats["red"], mats["cream"], mats["gold"], mats["teal"], mats["deck"], mats["roof_tile"],
    )
    fnd, walls, roof, fac = [], [], [], []

    # 1) Beveled Two-Tier Octagonal Granite & Red-Timber Plinth + EXACT z=0.520m Interior Floor Deck!
    s1 = create_mesh_cylinder("SD_BoothStep1", 1.92, 0.26, segments=8, loc=(0, 0, 0.00), mat=m_stone, col=col_sd, smooth=False)
    add_chunky_bevel(s1, width=0.025, segments=2); fnd.append(s1)
    s2 = create_mesh_cylinder("SD_BoothStep2", 1.64, 0.24, segments=8, loc=(0, 0, 0.26), mat=m_red, col=col_sd, smooth=False)
    add_chunky_bevel(s2, width=0.020, segments=2); fnd.append(s2)
    # Recessed teak-wood floor deck whose top sits at EXACTLY 0.520m = booth_z (Tashi stands cleanly on top!)
    deck = create_mesh_cylinder("SD_BoothFloorDeck", 1.50, 0.02, segments=8, loc=(0, 0, booth_z - 0.02), mat=m_deck, col=col_sd, smooth=False)
    add_chunky_bevel(deck, width=0.004, segments=1); fnd.append(deck)
    # Gold plinth accent molding ring around step transition
    trim_b = create_mesh_cylinder("SD_BoothBaseGoldRing", 1.67, 0.045, segments=8, loc=(0, 0, 0.46), mat=m_gold, col=col_sd, smooth=False)
    add_chunky_bevel(trim_b, width=0.008, segments=2); fnd.append(trim_b)

    # 2) REAL HOLLOW 8-Panel Octagonal Balustrade (r = 1.34m -> inner clear radius = 1.28m, ZERO leg clipping!)
    r_wall = 1.34
    seg_w = 2.0 * r_wall * math.tan(math.pi / 8.0) + 0.04  # ~1.15m per side
    for i in range(8):
        ang = (i / 8.0) * math.tau
        wx, wy = math.cos(ang) * r_wall, math.sin(ang) * r_wall
        rz = ang + math.pi * 0.5
        # Leave small rear entrance step notch on panel 5 (225 deg? No, panel 6 = 270 deg rear-south away from 2A/2B!)
        if i == 6:
            # Low entrance threshold sill so Tashi could step into the booth naturally
            sill = create_mesh_box(f"SD_BoothWallSill_{i}", (seg_w * 0.92, 0.14, 0.10), loc=(wx, wy, booth_z), rot=(0, 0, rz), mat=m_red, col=col_sd, bevel=0.012)
            walls.append(sill)
            continue
        # Cream stucco recessed waist wall
        wp = create_mesh_box(f"SD_BoothWall_{i}", (seg_w, 0.11, 0.58), loc=(wx, wy, booth_z), rot=(0, 0, rz), mat=m_cream, col=col_sd, bevel=0.014)
        walls.append(wp)
        # Carved teal Bhutanese horizontal decorative band on exterior face
        tx, ty = math.cos(ang) * (r_wall + 0.055), math.sin(ang) * (r_wall + 0.055)
        wt = create_mesh_box(f"SD_BoothTealBand_{i}", (seg_w * 0.88, 0.036, 0.13), loc=(tx, ty, booth_z + 0.23), rot=(0, 0, rz), mat=m_teal, col=col_sd, bevel=0.008)
        walls.append(wt)
        # Gold lotus medallion centered on each exterior wall panel
        mx, my = math.cos(ang) * (r_wall + 0.075), math.sin(ang) * (r_wall + 0.075)
        wm = create_mesh_cylinder(f"SD_BoothWallMedallion_{i}", 0.085, 0.025, segments=12, loc=(mx, my, booth_z + 0.295), rot=(math.radians(90), 0, rz), mat=m_gold, col=col_sd, pivot_bottom=False)
        fac.append(wm)
        # Beveled weathered red-wood top handrail capping the balustrade
        wr = create_mesh_box(f"SD_BoothRail_{i}", (seg_w + 0.08, 0.19, 0.10), loc=(wx, wy, booth_z + 0.56), rot=(0, 0, rz), mat=m_red, col=col_sd, bevel=0.016)
        walls.append(wr)
        # Fine antique-gold trim bead right beneath red rail
        wg = create_mesh_box(f"SD_BoothRailGold_{i}", (seg_w + 0.03, 0.145, 0.035), loc=(wx, wy, booth_z + 0.525), rot=(0, 0, rz), mat=m_gold, col=col_sd, bevel=0.006)
        walls.append(wg)

    # 3) 4 Authentic Bhutanese Corner Pillars at 45°, 135°, 225°, 315° (r = 1.34m -> WIDE OPEN view of Tashi's face, cap & arms!)
    col_h = 2.08  # z = 1.18 .. 3.26m (well above Tashi top ~2.44m!)
    for ci, deg in enumerate((45.0, 135.0, 225.0, 315.0)):
        ang = math.radians(deg)
        cx, cy = math.cos(ang) * 1.34, math.sin(ang) * 1.34
        # Gold-banded octagonal pedestal collar seated cleanly on rail top (strong joint AO!)
        base_c = create_mesh_cylinder(f"SD_BoothColBase_{ci}", 0.115, 0.11, segments=8, loc=(cx, cy, booth_z + 0.62), mat=m_gold, col=col_sd, smooth=False)
        add_chunky_bevel(base_c, width=0.012, segments=2); walls.append(base_c)
        # Tapered chamfered red timber pillar shaft
        col_m = create_mesh_cylinder(f"SD_BoothCol_{ci}", 0.072, col_h, segments=8, loc=(cx, cy, booth_z + 0.70), mat=m_red, col=col_sd, radius_top=0.062, smooth=False)
        add_chunky_bevel(col_m, width=0.008, segments=2); walls.append(col_m)
        # Gold decorative mid-collar & carved Bhutanese stepped Kapchu capital bracket at pillar top!
        ring_m = create_mesh_cylinder(f"SD_BoothColRing_{ci}", 0.082, 0.055, segments=8, loc=(cx, cy, booth_z + 1.55), mat=m_gold, col=col_sd, smooth=False)
        fac.append(ring_m)
        cap_1 = create_mesh_box(f"SD_BoothCapitalA_{ci}", (0.28, 0.28, 0.10), loc=(cx, cy, booth_z + 2.54), rot=(0, 0, ang), mat=m_teal, col=col_sd, bevel=0.014)
        cap_2 = create_mesh_box(f"SD_BoothCapitalB_{ci}", (0.42, 0.24, 0.11), loc=(cx, cy, booth_z + 2.63), rot=(0, 0, ang + math.pi * 0.25), mat=m_gold, col=col_sd, bevel=0.014)
        fac.extend([cap_1, cap_2])

    # 4) Layered Two-Tier Bhutanese Pagoda Roof (starts cleanly at z = booth_z + 2.72 = 3.24m -> >0.78m headroom above Tashi's cap!)
    z_eave = booth_z + 2.72  # 3.24m
    # Carved lintel beam ring + red-gold cornice fascia
    lintel = create_mesh_cylinder("SD_BoothRoofLintel", 1.52, 0.16, segments=8, loc=(0, 0, z_eave), mat=m_red, col=col_sd, smooth=False)
    add_chunky_bevel(lintel, width=0.016, segments=2); roof.append(lintel)
    frieze = create_mesh_cylinder("SD_BoothRoofFrieze", 1.58, 0.08, segments=8, loc=(0, 0, z_eave + 0.14), mat=m_gold, col=col_sd, smooth=False)
    add_chunky_bevel(frieze, width=0.012, segments=2); roof.append(frieze)
    # Lower tiered sloped octagonal roof with beveled shingle ribs
    r_tier1 = create_mesh_cylinder("SD_BoothRoofTier1", 2.24, 0.44, segments=8, loc=(0, 0, z_eave + 0.20), mat=m_roof_tile, col=col_sd, radius_top=1.28, smooth=False)
    add_chunky_bevel(r_tier1, width=0.024, segments=2); roof.append(r_tier1)
    # 8 Golden upturned corner eave ribs + sculptural corner scroll brackets
    for i in range(8):
        ang = (i / 8.0) * math.tau + math.pi / 8.0
        bx, by = math.cos(ang) * 1.72, math.sin(ang) * 1.72
        rib = create_mesh_box(f"SD_BoothRoofRib_{i}", (0.96, 0.085, 0.095), loc=(bx, by, z_eave + 0.40), rot=(0, math.radians(-24.0), ang), mat=m_gold, col=col_sd, bevel=0.014, pivot_bottom=False)
        roof.append(rib)
        ex, ey = math.cos(ang) * 2.18, math.sin(ang) * 2.18
        tip = create_mesh_ellipsoid(f"SD_BoothEaveScroll_{i}", (0.10, 0.065, 0.11), subdiv=1, loc=(ex, ey, z_eave + 0.24), rot=(0, math.radians(26), ang), mat=m_gold, col=col_sd)
        fac.append(tip)
    # Decorative teal & gold upper clerestory drum
    clere = create_mesh_cylinder("SD_BoothRoofClerestory", 1.24, 0.22, segments=8, loc=(0, 0, z_eave + 0.62), mat=m_teal, col=col_sd, smooth=False)
    add_chunky_bevel(clere, width=0.014, segments=2); roof.append(clere)
    clere_g = create_mesh_cylinder("SD_BoothRoofClereGold", 1.30, 0.055, segments=8, loc=(0, 0, z_eave + 0.80), mat=m_gold, col=col_sd, smooth=False)
    roof.append(clere_g)
    # Upper golden cupola tier + authentic Bhutanese Sertog lotus finial!
    r_tier2 = create_mesh_cylinder("SD_BoothRoofTier2", 1.46, 0.56, segments=8, loc=(0, 0, z_eave + 0.84), mat=m_gold, col=col_sd, radius_top=0.22, smooth=False)
    add_chunky_bevel(r_tier2, width=0.022, segments=2); roof.append(r_tier2)
    fin_base = create_mesh_cylinder("SD_BoothFinialBase", 0.24, 0.14, segments=12, loc=(0, 0, z_eave + 1.38), mat=m_red, col=col_sd, radius_top=0.16)
    fin_orb = create_mesh_ellipsoid("SD_BoothFinialOrb", (0.16, 0.16, 0.18), subdiv=2, loc=(0, 0, z_eave + 1.62), mat=m_gold, col=col_sd)
    fin_spire = create_mesh_cylinder("SD_BoothFinialSpire", 0.11, 0.42, segments=12, loc=(0, 0, z_eave + 1.74), mat=m_gold, col=col_sd, radius_top=0.018)
    roof.extend([fin_base, fin_orb, fin_spire])

    # Apply IDENTICAL architectural buildup timing (`start_f=1004, total_dur_f=28`)!
    animate_architectural_buildup(fnd, walls, roof, fac, start_f=1004, total_dur_f=28)
    return deck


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
        zenith_hex="#1452A4",
        mid_hex="#4A9AE0",
        horizon_hex="#D6EEFF",
        cloud_hex="#FFFFFF",
        sun_hex="#FFF4D4",
        sun_energy=4.6,
        sun_rot_deg=(67, 14, -36),
        fill_hex="#6AAAE8",
        fill_energy=0.34,
        ambient_hex="#5A88C4",
        ambient_strength=0.20,
        mist_start=20.0,
        mist_depth=78.0,
        mist_strength=0.28,
        mist_hex="#CBE3F8",
        add_3d_clouds=True,
        cloud_col=col_env,
    )

    mat_asphalt = make_toon_material("NorzinAsphaltClean", "#39404E", tex_type="painted", tex_scale=2.0, tex_contrast=0.06, shadow_factor=0.30, shadow_blue=0.52, ao_strength=0.28)
    mat_curb = make_toon_material("StoneCurb", "#DDD6C8", tex_type="stone", tex_scale=2.6, tex_contrast=0.12, shadow_factor=0.38)
    mat_line = make_toon_material("RoadStripe", "#F8F7F2", tex_type="painted", tex_contrast=0.03)
    mat_booth_r = make_toon_material("BoothRedWood", "#B8281E", tex_type="wood", tex_scale=2.2, shadow_factor=0.28)
    mat_booth_w = make_toon_material("BoothWhitePanel", "#F8F4EA", tex_type="painted", tex_contrast=0.04, shadow_factor=0.40)
    mat_booth_g = make_toon_material("BoothGold", "#F2B22A", tex_type="metal", highlight_boost=0.32)
    mat_booth_t = make_toon_material("BoothTealCarve", "#28807E", tex_type="painted", tex_contrast=0.08)
    mat_lamp_m = make_toon_material("BhutanLampIron", "#262B34", tex_type="metal")
    mat_lamp_g = make_toon_material("BhutanLampGlow", "#FFE8A4", emit_strength=2.2)
    mat_tl_r = make_toon_material("TLRedX", "#FF3328", emit_strength=3.0)

    # 1) CLEAN NORZIN LAM ROUNDABOUT + WHITE STOP LINES + 360° HIMALAYAN MOUNTAINS
    road = create_mesh_cylinder("RoundaboutAsphalt", 15.0, 0.20, segments=48, loc=(0, 0, -0.20), mat=mat_asphalt, col=col_env)
    sidewalk_objs = []
    road_dashes = []
    stop_lines = []
    for i in range(24):
        ang = (i / 24.0) * math.tau
        sw = create_mesh_box(f"SidewalkSeg_{i}", (3.4, 3.2, 0.22), loc=(math.cos(ang) * 10.2, math.sin(ang) * 10.2, 0.0), rot=(0, 0, ang + math.pi * 0.5), mat=mat_curb, col=col_env, bevel=0.03)
        sidewalk_objs.append(sw)
        rd = create_mesh_box(f"RoadDash_{i}", (0.88, 0.15, 0.02), loc=(math.cos(ang) * 5.3, math.sin(ang) * 5.3, 0.006), rot=(0, 0, ang + math.pi * 0.5), mat=mat_line, col=col_env, bevel=0.0)
        road_dashes.append(rd)

    for ang_d in (0, 90, 180, 270):
        a = math.radians(ang_d)
        stop_lines.append(create_mesh_box(f"StopLineA_{ang_d}", (0.28, 2.2, 0.02), loc=(math.cos(a) * 4.4, math.sin(a) * 4.4, 0.008), rot=(0, 0, a + math.pi * 0.5), mat=mat_line, col=col_env, bevel=0.0))
        stop_lines.append(create_mesh_box(f"StopLineB_{ang_d}", (0.28, 2.2, 0.02), loc=(math.cos(a) * 6.3, math.sin(a) * 6.3, 0.008), rot=(0, 0, a + math.pi * 0.5), mat=mat_line, col=col_env, bevel=0.0))

    for idx in range(8):
        a = math.radians(idx * 45.0)
        dist = 46.0 + (idx % 2) * 6.0
        mh = 26.0 + (idx % 3) * 4.0
        build_sculpted_mountain_range(f"HimalayaRidge_{idx}", (math.sin(a) * dist, math.cos(a) * dist, -0.5), 48.0, 24.0, mh, "#345E50", "#22463A", seed=60 + idx, col=col_env, cap_ratio=0.35)

    # 2) LAYER 1 HERO PROP: AUTHENTIC OPEN NORZIN LAM OCTAGONAL TRAFFIC PAVILION (TASHI STANDS INSIDE!)
    booth_z = 0.52
    booth_fnd, booth_walls, booth_roof, booth_fac = [], [], [], []
    booth_fnd.append(create_mesh_cylinder("BoothStep1", 1.88, 0.26, segments=8, loc=(0, 0, 0.0), mat=mat_curb, col=col_hero, smooth=False))
    booth_fnd.append(create_mesh_cylinder("BoothStep2", 1.54, 0.26, segments=8, loc=(0, 0, 0.26), mat=mat_booth_r, col=col_hero, smooth=False))
    booth_walls.append(create_mesh_cylinder("BoothBalustrade", 1.24, 0.60, segments=8, loc=(0, 0, booth_z), mat=mat_booth_w, col=col_hero, smooth=False))
    booth_walls.append(create_mesh_cylinder("BoothRailRed", 1.32, 0.11, segments=8, loc=(0, 0, booth_z + 0.56), mat=mat_booth_r, col=col_hero, smooth=False))
    booth_walls.append(create_mesh_cylinder("BoothCarveTeal", 1.27, 0.12, segments=8, loc=(0, 0, booth_z + 0.24), mat=mat_booth_t, col=col_hero, smooth=False))
    for i in range(8):
        ang = (i / 8.0) * math.tau + math.pi / 8.0
        booth_walls.append(create_mesh_cylinder(f"BoothCol_{i}", 0.052, 2.38, segments=8, loc=(math.cos(ang) * 1.18, math.sin(ang) * 1.18, booth_z + 0.64), mat=mat_booth_r, col=col_hero))
    booth_roof.append(create_mesh_cylinder("BoothRoofEave", 2.12, 0.36, segments=8, loc=(0, 0, booth_z + 3.00), mat=mat_booth_r, col=col_hero, radius_top=1.22, smooth=False))
    booth_roof.append(create_mesh_cylinder("BoothRoofTier2", 1.34, 0.52, segments=8, loc=(0, 0, booth_z + 3.40), mat=mat_booth_g, col=col_hero, radius_top=0.22, smooth=False))
    booth_roof.append(create_mesh_cylinder("BoothFinial", 0.13, 0.56, segments=8, loc=(0, 0, booth_z + 3.90), mat=mat_booth_g, col=col_hero, radius_top=0.02))
    for i in range(8):
        ang = (i / 8.0) * math.tau
        booth_fac.append(create_mesh_box(f"BoothBracket_{i}", (0.24, 0.32, 0.22), loc=(math.cos(ang) * 1.48, math.sin(ang) * 1.48, booth_z + 2.88), rot=(0, 0, ang), mat=mat_booth_g, col=col_hero, bevel=0.03))
    animate_architectural_buildup(booth_fnd, booth_walls, booth_roof, booth_fac, start_f=1004, total_dur_f=28)

    # REAL GLB COMEDY TRAFFIC LIGHT (`traffic_light`) popping up (@914) then yanked out cleanly (@1004)!
    tl_grp = bpy.data.objects.new("ComedyTrafficLight", None)
    tl_grp.location = (-3.6, -2.5, 0.0)
    col_hero.objects.link(tl_grp)
    tl_mesh = import_asset("traffic_light", loc=(0, 0, 0), rot_z=0.0, target_height_m=3.8, col=col_hero, apply_cel_shade=True, name="GLB_TrafficLight")
    tl_mesh.parent = tl_grp
    create_mesh_box("TLX1", (1.25, 0.10, 0.18), loc=(0, -0.32, 2.85), rot=(0, math.radians(45), 0), mat=mat_tl_r, col=col_fx, bevel=0.02).parent = tl_grp
    create_mesh_box("TLX2", (1.25, 0.10, 0.18), loc=(0, -0.32, 2.85), rot=(0, math.radians(-45), 0), mat=mat_tl_r, col=col_fx, bevel=0.02).parent = tl_grp
    set_visibility_window(tl_grp, show_frame=914, hide_frame=1025)
    for f, z, rz, sc in [(914, -3.5, 0.0, 0.01), (928, 0.0, 0.0, 1.05), (934, 0.0, 0.0, 1.0), (998, 0.0, 0.0, 1.0), (1006, 0.4, 0.25, 1.08), (1024, 18.0, 2.2, 0.2)]:
        tl_grp.location.z = z; tl_grp.rotation_euler = (0, 0, rz); tl_grp.scale = (sc, sc, sc)
        tl_grp.keyframe_insert("location", frame=f); tl_grp.keyframe_insert("rotation_euler", frame=f); tl_grp.keyframe_insert("scale", frame=f)

    # 3) CLOSED 360° CITY HORIZON: 12 Bhutanese Rabsel Buildings + REAL GLB Skyline Buildings + Instanced Real GLB Pines & Street Furniture!
    wall_pal = ["#F4EDE0", "#EFE3CE", "#F2E9DB", "#E8DFCE"]
    bhutan_bldgs = []
    for i in range(12):
        ang = math.radians(15 + i * 30)
        bx, by = math.cos(ang) * 14.5, math.sin(ang) * 14.5
        bp = _build_bhutan_building(f"BhutanBldg_{i}", (bx, by, 0.0), ang + math.pi * 0.5, col_ctx, wall_hex=wall_pal[i % 4], height_scale=0.95 + (i % 3) * 0.10)
        bhutan_bldgs.append((i, ang, bp))

    skyline_keys = ["big_building", "brown_building", "building_green", "building_red", "building_red_corner"]
    for i in range(10):
        ang = math.radians(i * 36.0)
        bx, by = math.cos(ang) * 23.5, math.sin(ang) * 23.5
        import_asset(
            skyline_keys[i % len(skyline_keys)], loc=(bx, by, 0.0), rot_z=ang + math.pi * 0.5,
            scale_mult=0.95 + (i % 3) * 0.12, col=col_env, apply_cel_shade=True, name=f"SkylineGLB_{i}",
        )

    pine_keys = ["pine", "pine_2", "pine_3", "pine_4", "pine_5"]
    pine_rng = random.Random(305)
    for idx in range(16):
        ang = math.radians(idx * 22.5 + pine_rng.uniform(-4, 4))
        r_t = 12.2 if idx % 2 == 0 else 18.8
        import_asset(
            pine_keys[idx % len(pine_keys)],
            loc=(math.cos(ang) * r_t, math.sin(ang) * r_t, 0.20),
            rot_z=pine_rng.uniform(0, math.tau),
            target_height_m=6.4,
            scale_mult=pine_rng.uniform(0.85, 1.15),
            col=col_env if r_t > 14 else col_ctx,
            apply_cel_shade=True,
            name=f"HimalayaGLBPine_{idx}",
        )

    old_lamps = []
    for li in range(8):
        ang = math.radians(22.5 + li * 45.0)
        lx, ly = math.cos(ang) * 8.9, math.sin(ang) * 8.9
        old_lamps.append(create_mesh_cylinder(f"StreetLamp_{li}", 0.065, 3.8, segments=8, loc=(lx, ly, 0.22), mat=mat_lamp_m, col=col_ctx))
        old_lamps.append(create_mesh_box(f"StreetLampHead_{li}", (0.34, 0.34, 0.40), loc=(lx, ly, 3.95), mat=mat_lamp_g, col=col_fx, bevel=0.04))
        old_lamps.append(create_mesh_cylinder(f"StreetLampCap_{li}", 0.30, 0.18, segments=6, loc=(lx, ly, 4.35), mat=mat_booth_r, col=col_ctx, radius_top=0.05))

    for bi, ang_d in enumerate((50, 140, 230, 320)):
        a = math.radians(ang_d)
        import_asset("bench", loc=(math.cos(a) * 9.5, math.sin(a) * 9.5, 0.22), rot_z=a + math.pi * 0.5, target_height_m=0.88, col=col_ctx, apply_cel_shade=True, name=f"ThimphuBench_{bi}")
        import_asset("trash_can", loc=(math.cos(a + 0.18) * 9.3, math.sin(a + 0.18) * 9.3, 0.22), rot_z=a, target_height_m=0.90, col=col_ctx, apply_cel_shade=True, name=f"ThimphuTrash_{bi}")
    for hi, ang_d in enumerate((15, 195)):
        a = math.radians(ang_d)
        import_asset("fire_hydrant", loc=(math.cos(a) * 8.6, math.sin(a) * 8.6, 0.22), rot_z=a, target_height_m=0.80, col=col_ctx, apply_cel_shade=True, name=f"ThimphuHydrant_{hi}")
    for mi, (mx, my) in enumerate([(-2.8, 4.6), (3.4, -4.2)]):
        import_asset("manhole_cover", loc=(mx, my, 0.005), rot_z=0.4 * mi, target_height_m=0.04, col=col_clut, apply_cel_shade=True, name=f"ThimphuManhole_{mi}")

    pots = []
    pot_keys = ["flower_pot", "flower_pot_2", "planter_bushes"]
    for i in range(10):
        ang = (i / 10.0) * math.tau
        px, py = math.cos(ang) * 8.4, math.sin(ang) * 8.4
        p_obj = import_asset(pot_keys[i % 3], loc=(px, py, 0.22), rot_z=ang, target_height_m=0.72, scale_mult=0.95 + (i % 3) * 0.08, col=col_ctx, apply_cel_shade=True, name=f"GLBPlanter_{i}")
        pots.append(p_obj)
    animate_procedural_wave(pots, start_f=925, stagger_f=2, dur_f=14, drop_z=0.7)

    old_flags = []
    flag_cols = ["#2563EB", "#F8FAFC", "#DC2626", "#16A34A", "#FACC15"]
    for row in range(2):
        for i in range(14):
            u = i / 13.0
            fx = -9.0 + u * 18.0
            fy = 5.4 + row * 4.2
            fz = 6.2 - math.sin(u * math.pi) * 1.15
            fmat = make_toon_material(f"LungtaFlag_{i % 5}", flag_cols[i % 5], tex_type="fabric")
            fl = create_mesh_box(f"LungtaFlag_{row}_{i}", (0.48, 0.03, 0.56), loc=(fx, fy, fz), mat=fmat, col=col_fx, bevel=0.0)
            for f in range(START_F, END_F + 1, 10):
                fl.rotation_euler = (math.sin(f * 0.26 + i) * 0.38, 0, 0)
                fl.keyframe_insert("rotation_euler", frame=f)
            old_flags.append(fl)

    scatter_asset_instances(
        ["grass", "pebble_round", "pebble_round_2"], None,
        cluster_centers=[(math.cos(math.radians(i * 45)) * 8.85, math.sin(math.radians(i * 45)) * 8.85) for i in range(8)],
        per_cluster=5, cluster_radius=0.80, scale_range=(0.85, 1.15), target_height_m=0.14,
        col=col_clut, apply_cel_shade=True, seed=33, z_fallback=0.22, name_prefix="CurbClutterGLB",
    )

    # 4) INTERACTION #2 TRAFFIC SYNC: 6 REAL GLB VEHICLES (Cars, SUVs, Pickup, Van) SYNCED TO TASHI'S HANDS!
    veh_specs = [
        ("car",          "#F5BE18", ["lightblue"], 1.48, 0),   # Bhutan Yellow-Top Taxi (Lane A)
        ("car_2",        "#D94436", None,          1.48, 1),   # Crimson Sedan (Lane B)
        ("suv",          "#2E6A9E", ["white"],     1.68, 0),   # Blue SUV (Lane A)
        ("pickup_truck", None,      None,          1.72, 1),   # Utility Pickup (Lane B)
        ("car",          "#388A5C", ["lightblue"], 1.48, 0),   # Green Sedan (Lane A)
        ("van",          None,      None,          1.88, 1),   # City Van (Lane B)
    ]
    old_cars = []
    for idx, (vkey, vtint, vfilt, vh, lane) in enumerate(veh_specs):
        car = import_asset(
            vkey, loc=(0, 0, 0.0), rot_z=0.0, target_height_m=vh,
            col=col_hero, apply_cel_shade=True,
            tint_hex=vtint, tint_strength=0.72 if vtint else 0.0, tint_material_filter=vfilt,
            name=f"BhutanVeh_{idx}",
        )
        lane_idx = idx // 2
        base_ang = (lane_idx / 3.0) * math.tau + (0.45 if lane == 1 else 0.0)
        radius = 4.4 if lane == 0 else 6.3
        for f in range(START_F, END_F + 1, 4):
            if lane == 0:
                if f < 1052:
                    prog = (f - START_F) * 0.015; pitch = 0.0
                elif f < 1120:
                    prog = (1052 - START_F) * 0.015 + min(0.05, (f - 1052) * 0.004)
                    pitch = math.sin(min(1.0, (f - 1052) / 12.0) * math.pi) * 0.06
                else:
                    prog = (1052 - START_F) * 0.015 + 0.05 + (f - 1120) * 0.019; pitch = 0.0
            else:
                if f < 1122:
                    prog = (f - START_F) * 0.016; pitch = 0.0
                elif f < 1180:
                    prog = (1122 - START_F) * 0.016 + min(0.05, (f - 1122) * 0.004)
                    pitch = math.sin(min(1.0, (f - 1122) / 12.0) * math.pi) * 0.06
                else:
                    prog = (1122 - START_F) * 0.016 + 0.05 + (f - 1180) * 0.018; pitch = 0.0

            ang = base_ang + prog
            car.location = (math.cos(ang) * radius, math.sin(ang) * radius, 0.0)
            car.rotation_euler = (pitch, 0.0, ang + math.pi)
            car.keyframe_insert("location", frame=f)
            car.keyframe_insert("rotation_euler", frame=f)
        old_cars.append((idx, car, lane))

    # ========================================================================
    # SD_THIMPHU TECHNICAL ARTIST UPGRADE PASS (100% REVERSIBLE, ZERO TIMING CHANGE!)
    # ========================================================================
    if enable_sd_upgrade:
        col_sd = ensure_collection("SD_Thimphu")

        # --- 0. EEVEE NEXT LIGHTING, CRISP SHADOWS, HORIZON SCAN AO & FILTER 1.0 ---
        scene.render.filter_size = 1.0
        ee = scene.eevee
        ee.use_shadows = True
        ee.use_soft_shadows = True
        ee.shadow_resolution_scale = 1.0
        ee.shadow_ray_count = 2
        ee.shadow_step_count = 6
        ee.use_gtao = True
        ee.gtao_distance = 1.15
        ee.gtao_quality = 0.65
        ee.use_raytracing = True
        ee.ray_tracing_method = "PROBE"
        ee.fast_gi_method = "AMBIENT_OCCLUSION_ONLY"
        ee.fast_gi_distance = 1.35

        # Gentle warm interior pavilion fill so Tashi & carved gold/red timber stay crisp under roof eave!
        pb_d = bpy.data.lights.new("SD_PavilionWarmBounce", type="AREA")
        pb_d.energy = 44.0; pb_d.color = (1.0, 0.90, 0.72); pb_d.size = 1.8
        pb_d.use_shadow = False
        pb_o = bpy.data.objects.new("SD_PavilionWarmBounce", pb_d)
        pb_o.location = (0.0, 0.0, booth_z + 2.55)
        pb_o.rotation_euler = (0.0, 0.0, 0.0)
        col_sd.objects.link(pb_o)

        # --- 1. TUGAS 1: UPGRADED DAMP-SHEEN ASPHALT, SIDEWALK PAVING, MARKINGS & ZEBRA CROSSWALKS ---
        sd_asphalt_mat = _make_sd_thimphu_asphalt_material("SD_NorzinAsphaltMat")
        sd_mark_w_mat = _make_sd_road_marking_material("SD_RoadMarkWhiteMat", "#EBE6DA")
        sd_mark_y_mat = _make_sd_road_marking_material("SD_RoadMarkYellowMat", "#E0B642")
        sd_sidewalk_mat = _make_sd_sidewalk_stone_material("SD_SidewalkStoneMat")
        sd_contact_mat = _make_sd_radial_decal_material("SD_ThimphuContactShadowMat", "#121622", max_alpha=0.52)
        sd_oil_mat = _make_sd_radial_decal_material("SD_AsphaltOilStainMat", "#1B1F28", max_alpha=0.22)

        road.data.materials.clear(); road.data.materials.append(sd_asphalt_mat)
        for sw in sidewalk_objs:
            sw.data.materials.clear(); sw.data.materials.append(sd_sidewalk_mat)

        # Reversibly hide old cramped lane dashes & stop lines (aligned to old 4.4/6.3m colliding lanes!)
        for ob in road_dashes + stop_lines:
            _hide_reversible(ob)

        # New crisp road markings aligned cleanly to collision-free Lane A (r=3.95m) & Lane B (r=6.95m)!
        # Inner red-white painted traffic island apron curb ring (r = 2.18m)
        for i in range(32):
            ang = (i / 32.0) * math.tau
            rm = sd_mark_w_mat if i % 2 == 0 else _make_sd_road_marking_material("SD_CurbPaintRedMat", "#A83028") if i == 1 else bpy.data.materials["SD_CurbPaintRedMat"]
            create_mesh_box(f"SD_RoadMarkingCurb_{i}", (0.40, 0.14, 0.012), loc=(math.cos(ang) * 2.16, math.sin(ang) * 2.16, 0.002), rot=(0, 0, ang + math.pi * 0.5), mat=rm, col=col_sd, bevel=0.0)
        # Center dashed lane-divider ring between Lane A (3.80) & Lane B (6.80) -> r = 5.30m!
        for i in range(28):
            ang = (i / 28.0) * math.tau
            create_mesh_box(f"SD_RoadMarkingDash_{i}", (0.76, 0.14, 0.010), loc=(math.cos(ang) * 5.30, math.sin(ang) * 5.30, 0.002), rot=(0, 0, ang + math.pi * 0.5), mat=sd_mark_w_mat, col=col_sd, bevel=0.0)
        # Outer solid yellow no-parking curb edge ring (r = 8.32m)
        for i in range(48):
            ang = (i / 48.0) * math.tau
            create_mesh_box(f"SD_RoadMarkingOuter_{i}", (1.10, 0.11, 0.010), loc=(math.cos(ang) * 8.32, math.sin(ang) * 8.32, 0.002), rot=(0, 0, ang + math.pi * 0.5), mat=sd_mark_y_mat, col=col_sd, bevel=0.0)
        # 4 Pairs of crisp STOP bars + painted directional lane arrows at 0°, 90°, 180°, 270°
        for ang_d in (0, 90, 180, 270):
            a = math.radians(ang_d)
            create_mesh_box(f"SD_RoadMarkingStopA_{ang_d}", (0.28, 2.05, 0.011), loc=(math.cos(a) * 3.80, math.sin(a) * 3.80, 0.003), rot=(0, 0, a + math.pi * 0.5), mat=sd_mark_w_mat, col=col_sd, bevel=0.0)
            create_mesh_box(f"SD_RoadMarkingStopB_{ang_d}", (0.28, 2.15, 0.011), loc=(math.cos(a) * 6.80, math.sin(a) * 6.80, 0.003), rot=(0, 0, a + math.pi * 0.5), mat=sd_mark_w_mat, col=col_sd, bevel=0.0)
            # Painted CCW flow chevron arrow ahead of each lane
            a_arr = a + math.radians(20.0)
            for ltag, lr in (("A", 3.80), ("B", 6.80)):
                ax, ay = math.cos(a_arr) * lr, math.sin(a_arr) * lr
                create_mesh_box(f"SD_RoadMarkingArrow_{ltag}_{ang_d}", (0.72, 0.16, 0.010), loc=(ax, ay, 0.002), rot=(0, 0, a_arr + math.pi * 0.5), mat=sd_mark_w_mat, col=col_sd, bevel=0.0)
                create_mesh_box(f"SD_RoadMarkingTipL_{ltag}_{ang_d}", (0.34, 0.14, 0.010), loc=(ax - math.sin(a_arr) * 0.28 + math.cos(a_arr) * 0.10, ay + math.cos(a_arr) * 0.28 + math.sin(a_arr) * 0.10, 0.002), rot=(0, 0, a_arr + math.pi * 0.5 - 0.55), mat=sd_mark_w_mat, col=col_sd, bevel=0.0)
                create_mesh_box(f"SD_RoadMarkingTipR_{ltag}_{ang_d}", (0.34, 0.14, 0.010), loc=(ax - math.sin(a_arr) * 0.28 - math.cos(a_arr) * 0.10, ay + math.cos(a_arr) * 0.28 - math.sin(a_arr) * 0.10, 0.002), rot=(0, 0, a_arr + math.pi * 0.5 + 0.55), mat=sd_mark_w_mat, col=col_sd, bevel=0.0)

        # 4 Crisp Zebra Crosswalks across the roundabout outer approaches (35°, 125°, 215°, 305°)
        for cwi, ang_d in enumerate((35, 125, 215, 305)):
            a = math.radians(ang_d)
            for si in range(5):
                sr = 2.75 + si * 1.18  # Spans r = 2.75..7.47 cleanly across both lanes!
                create_mesh_box(f"SD_Crosswalk_{cwi}_{si}", (0.44, 1.35, 0.010), loc=(math.cos(a) * sr, math.sin(a) * sr, 0.002), rot=(0, 0, a + math.pi * 0.5), mat=sd_mark_w_mat, col=col_sd, bevel=0.0)

        # Subtle asphalt oil stains & grounded pavilion shadow ring
        for oi, (ox, oy, orx, ory) in enumerate([(3.8, 1.2, 0.72, 0.45), (-3.9, 0.9, 0.68, 0.42), (1.4, -3.7, 0.65, 0.40), (-5.8, 2.8, 0.80, 0.48), (5.5, -3.6, 0.76, 0.46)]):
            od = create_mesh_box(f"SD_AsphaltDecal_Oil{oi}", (orx * 2.0, ory * 2.0, 0.002), loc=(ox, oy, 0.002), rot=(0, 0, oi * 0.7), mat=sd_oil_mat, col=col_sd, bevel=0.0)
            od.visible_shadow = False

        # --- 2. TUGAS 2: BEVELED HOLLOW 4-PILLAR BHUTANESE GAZEBO (`SD_Booth_*`) ---
        for old_b in booth_fnd + booth_walls + booth_roof + booth_fac:
            _hide_reversible(old_b)

        sd_red_wood = _make_sd_bhutan_red_wood_material("SD_BhutanRedWoodMat", "#A6281E", "#6B1712", "#CC6B46")
        sd_gold_mat = _make_sd_bhutan_gold_material("SD_BhutanSoftGoldMat", "#DAA234", "#A4721E")
        sd_stucco_pav = _make_sd_bhutan_stucco_material("SD_PavilionCreamStuccoMat", "#EAE0CC", "#D2C4AA")
        sd_teal_wood = _make_sd_bhutan_red_wood_material("SD_BhutanTealWoodMat", "#247270", "#164A4A", "#4D9A94")
        sd_deck_wood = _make_sd_bhutan_red_wood_material("SD_PavilionTeakDeckMat", "#6E462C", "#482B18", "#966A46")
        sd_roof_tile = _make_sd_bhutan_red_wood_material("SD_PavilionRoofTileMat", "#8E221A", "#56120E", "#BA563B")
        sd_stone_granite = _make_sd_sidewalk_stone_material("SD_PavilionGraniteMat")

        _build_sd_octagonal_pavilion(
            booth_z,
            {
                "stone": sd_stone_granite, "red": sd_red_wood, "cream": sd_stucco_pav,
                "gold": sd_gold_mat, "teal": sd_teal_wood, "deck": sd_deck_wood, "roof_tile": sd_roof_tile,
            },
            col_sd,
        )

        # Grounded radial contact shadow right beneath Tashi's boots on SD_BoothFloorDeck (z = 0.522m)!
        t_sh = create_mesh_box("SD_ContactShadow_Tashi", (0.76, 0.62, 0.002), loc=(0.0, 0.0, booth_z + 0.002), mat=sd_contact_mat, col=col_sd, bevel=0.0)
        t_sh.visible_shadow = False
        set_visibility_window(t_sh, show_frame=1020)

        # Grounded contact shadow beneath Raka at (5.10, -1.78, 0.002)
        r_sh = create_mesh_box("SD_ContactShadow_Raka", (0.74, 0.58, 0.002), loc=(5.10, -1.78, 0.002), mat=sd_contact_mat, col=col_sd, bevel=0.0)
        r_sh.visible_shadow = False
        set_visibility_window(r_sh, show_frame=1070)

        # --- 3. TUGAS 3: SOLID STYLIZED-TOON VEHICLES (`SD_BhutanVeh_0..5`) — ZERO WIREFRAME, ZERO CAR COLLISIONS! ---
        sd_veh_paints = [
            "#E6AE24",  # 0: Bhutan Yellow-Top Taxi (Lane A)
            "#BD3C30",  # 1: Crimson Sedan (Lane B)
            "#2E6292",  # 2: Himalayan Cobalt SUV (Lane A)
            "#C86238",  # 3: Outback/Himalayan Terracotta Pickup (Lane B)
            "#357E58",  # 4: Pine Forest Sedan (Lane A)
            "#DDD4C2",  # 5: Warm Ivory City Van (Lane B)
        ]
        m_v_rubber = _make_sd_solid_car_material("SD_VehTireRubberMat", "#232730", kind="rubber")
        m_v_alloy = _make_sd_solid_car_material("SD_VehAlloyRimMat", "#9AA2AE", kind="alloy")
        m_v_glass = _make_sd_solid_car_material("SD_VehTintedGlassMat", "#294B66", kind="glass")
        m_v_head = _make_sd_solid_car_material("SD_VehHeadlightMat", "#FFF4CE", kind="headlight")
        m_v_tail = _make_sd_solid_car_material("SD_VehTaillightMat", "#D62820", kind="taillight")

        for idx, old_car, lane in old_cars:
            _hide_reversible(old_car)
            sd_mesh = old_car.data.copy()
            sd_mesh.name = f"SD_BhutanVeh_{idx}_Mesh"
            # Smooth curved car body & wheels (zero faceted flat polygons!)
            for p in sd_mesh.polygons:
                p.use_smooth = True

            paint_mat = _make_sd_solid_car_material(f"SD_VehPaint_{idx}", sd_veh_paints[idx], kind="paint")
            for mi, m_orig in enumerate(sd_mesh.materials):
                mn = (m_orig.name.lower() if m_orig else "")
                if "black" in mn:
                    sd_mesh.materials[mi] = m_v_rubber
                elif "window" in mn:
                    sd_mesh.materials[mi] = m_v_glass
                elif "headlight" in mn:
                    sd_mesh.materials[mi] = m_v_head
                elif "taillight" in mn or "brakelight" in mn:
                    sd_mesh.materials[mi] = m_v_tail
                elif "grey" in mn or "gray" in mn or "material." in mn:
                    sd_mesh.materials[mi] = m_v_alloy
                elif "atlas" in mn or mn == "mat":
                    sd_mesh.materials[mi] = _upgrade_sd_textured_car_material(m_orig, f"{idx}_{mi}", tint_hex=sd_veh_paints[idx])
                else:
                    sd_mesh.materials[mi] = paint_mat

            sd_car = bpy.data.objects.new(f"SD_BhutanVeh_{idx}", sd_mesh)
            # Authentic compact Himalayan hill-town vehicle scale (0.88x) -> >0.55m clear between lanes & >0.45m clear of sidewalks!
            sd_car.scale = old_car.scale * 0.88
            col_sd.objects.link(sd_car)
            # Clean EdgeSplit at 48 deg keeps crisp window/roof creases without any low-poly faceting or wireframe lines!
            es_mod = sd_car.modifiers.new("SmoothBodySplit", "EDGE_SPLIT")
            es_mod.use_edge_angle = True
            es_mod.split_angle = math.radians(48.0)

            # Grounded soft shadow disc parented beneath every vehicle (compensated by inverse car scale so shadow fits tightly!)
            sx_i = max(0.1, float(sd_car.scale.x))
            sy_i = max(0.1, float(sd_car.scale.y))
            sz_i = max(0.1, float(sd_car.scale.z))
            v_sh = create_mesh_box(f"SD_ContactShadow_Veh{idx}", (1.90 / sx_i, 3.80 / sy_i, 0.002 / sz_i), loc=(0.0, 0.0, 0.006 / sz_i), mat=sd_contact_mat, col=col_sd, bevel=0.0)
            v_sh.visible_shadow = False
            v_sh.parent = sd_car

            # Apply EXACT SAME STOP A (f=1052..1120) / GO B (f=1122..1180) & swap keyframes with collision-free 3.80m / 6.80m lanes!
            lane_idx = idx // 2
            base_ang = (lane_idx / 3.0) * math.tau + (0.45 if lane == 1 else 0.0)
            radius = 3.80 if lane == 0 else 6.80
            for f in range(START_F, END_F + 1, 4):
                if lane == 0:
                    if f < 1052:
                        prog = (f - START_F) * 0.015; pitch = 0.0
                    elif f < 1120:
                        prog = (1052 - START_F) * 0.015 + min(0.05, (f - 1052) * 0.004)
                        pitch = math.sin(min(1.0, (f - 1052) / 12.0) * math.pi) * 0.06
                    else:
                        prog = (1052 - START_F) * 0.015 + 0.05 + (f - 1120) * 0.019; pitch = 0.0
                else:
                    if f < 1122:
                        prog = (f - START_F) * 0.016; pitch = 0.0
                    elif f < 1180:
                        prog = (1122 - START_F) * 0.016 + min(0.05, (f - 1122) * 0.004)
                        pitch = math.sin(min(1.0, (f - 1122) / 12.0) * math.pi) * 0.06
                    else:
                        prog = (1122 - START_F) * 0.016 + 0.05 + (f - 1180) * 0.018; pitch = 0.0
                ang = base_ang + prog
                sd_car.location = (math.cos(ang) * radius, math.sin(ang) * radius, 0.0)
                sd_car.rotation_euler = (pitch, 0.0, ang + math.pi)
                sd_car.keyframe_insert("location", frame=f)
                sd_car.keyframe_insert("rotation_euler", frame=f)

        # --- 4. TUGAS 4: RICH BHUTANESE FACADE ORNAMENTS ON ALL 12 BUILDINGS (ELIMINATES EMPTY WHITE BOXES!) ---
        sd_bldg_stucco_a = _make_sd_bhutan_stucco_material("SD_BldgStuccoWarmA", "#E6DAC3", "#CFC0A6")
        sd_bldg_stucco_b = _make_sd_bhutan_stucco_material("SD_BldgStuccoWarmB", "#DFD1B8", "#C6B69A")
        sd_awning_mats = [
            make_toon_material("SD_ShopAwningCrimson", "#982B24", tex_type="fabric", tex_scale=5.0, shadow_factor=0.30, roughness=0.84),
            make_toon_material("SD_ShopAwningIndigo",  "#2B4A6E", tex_type="fabric", tex_scale=5.0, shadow_factor=0.30, roughness=0.84),
            make_toon_material("SD_ShopAwningSaffron", "#C68422", tex_type="fabric", tex_scale=5.0, shadow_factor=0.32, roughness=0.84),
            make_toon_material("SD_ShopAwningTeal",    "#266A68", tex_type="fabric", tex_scale=5.0, shadow_factor=0.30, roughness=0.84),
        ]
        sd_iron_mat = _make_sd_solid_car_material("SD_BhutanWroughtIronMat", "#2E333E", kind="alloy")
        sd_iron_mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = _hex_to_rgba("#2E3440")
        sd_iron_mat.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.42

        for bi, bang, b_parent in bhutan_bldgs:
            # Replace flat pale white stucco body with warm hand-troweled Himalayan plaster + AO
            for ch in b_parent.children:
                if ch.name.endswith("_body") and ch.type == "MESH":
                    ch.data.materials.clear()
                    ch.data.materials.append(sd_bldg_stucco_a if bi % 2 == 0 else sd_bldg_stucco_b)
                elif ch.name.endswith("_khemar") and ch.type == "MESH":
                    ch.data.materials.clear(); ch.data.materials.append(sd_red_wood)
                elif ch.name.endswith("_gtrim") and ch.type == "MESH":
                    ch.data.materials.clear(); ch.data.materials.append(sd_gold_mat)

            # Add Bhutanese facade medallions, Horzing carved timber pilasters, lotus wall plaques, & colorful shop signs!
            # All parented to b_parent in local space (front wall faces local -Y at y = -2.05m!)
            for px in (-2.92, -0.94, 0.94, 2.92):
                pil = create_mesh_box(f"SD_BldgPilaster_{bi}_{px:.1f}", (0.24, 0.16, 5.75), loc=(px, -2.04, 0.85), mat=sd_red_wood, col=col_sd, bevel=0.015)
                pil.parent = b_parent
            # Alternating Kemar gold lotus discs under the crimson roof band (z = 6.86m)
            for di in range(7):
                dx = -2.64 + di * 0.88
                disc = create_mesh_cylinder(f"SD_BldgKemarDisc_{bi}_{di}", 0.16, 0.08, segments=12, loc=(dx, -2.18, 6.86), rot=(math.radians(90), 0, 0), mat=sd_gold_mat, col=col_sd, pivot_bottom=False)
                disc.parent = b_parent
            # Painted Bhutanese horizontal floor stringcourses (teal & gold timber beams breaking up white walls!)
            for fi, fz in enumerate((2.92, 4.55)):
                beam = create_mesh_box(f"SD_BldgFloorBand_{bi}_{fi}", (6.46, 0.22, 0.18), loc=(0.0, -2.08, fz), mat=sd_teal_wood if fi == 0 else sd_red_wood, col=col_sd, bevel=0.014)
                beam.parent = b_parent
                gline = create_mesh_box(f"SD_BldgFloorGold_{bi}_{fi}", (6.52, 0.25, 0.055), loc=(0.0, -2.08, fz + 0.16), mat=sd_gold_mat, col=col_sd, bevel=0.008)
                gline.parent = b_parent
            # Sculpted Bhutanese auspicious knot / lotus facade plaques flanking ground-floor entrance
            for s_tag, sx in (("L", -2.52), ("R", 2.52)):
                plq = create_mesh_box(f"SD_BldgPlaque_{bi}_{s_tag}", (0.58, 0.08, 0.58), loc=(sx, -2.08, 2.32), mat=sd_red_wood, col=col_sd, bevel=0.014, pivot_bottom=False)
                plq.parent = b_parent
                plq_in = create_mesh_box(f"SD_BldgPlaqueIn_{bi}_{s_tag}", (0.38, 0.06, 0.38), loc=(sx, -2.12, 2.32), rot=(0, math.radians(45), 0), mat=sd_gold_mat, col=col_sd, bevel=0.010, pivot_bottom=False)
                plq_in.parent = b_parent
            # Ground-floor colorful Bhutanese shop signboard + canopy awning
            s_mat = sd_awning_mats[bi % len(sd_awning_mats)]
            sign_b = create_mesh_box(f"SD_BldgShopSign_{bi}", (2.45, 0.12, 0.44), loc=(0.0, -2.14, 3.04), mat=s_mat, col=col_sd, bevel=0.014, pivot_bottom=False)
            sign_b.parent = b_parent
            sign_g = create_mesh_box(f"SD_BldgShopSignTrim_{bi}", (2.25, 0.05, 0.10), loc=(0.0, -2.20, 3.04), mat=sd_gold_mat, col=col_sd, bevel=0.006, pivot_bottom=False)
            sign_g.parent = b_parent

        # --- 4B. 6 FULL-ORBIT CATENARY LUNGTA PRAYER FLAG GARLANDS (VISIBLE AT BOTH @36.2s & @38.3s!) ---
        for fl in old_flags:
            _hide_reversible(fl)

        sd_flag_mats = [
            make_toon_material("SD_LungtaBlue",   "#2659B8", tex_type="fabric", tex_scale=4.0, shadow_factor=0.35, roughness=0.86),
            make_toon_material("SD_LungtaWhite",  "#ECE7DA", tex_type="fabric", tex_scale=4.0, shadow_factor=0.40, roughness=0.88),
            make_toon_material("SD_LungtaRed",    "#C42B24", tex_type="fabric", tex_scale=4.0, shadow_factor=0.34, roughness=0.86),
            make_toon_material("SD_LungtaGreen",  "#1E824C", tex_type="fabric", tex_scale=4.0, shadow_factor=0.34, roughness=0.86),
            make_toon_material("SD_LungtaYellow", "#E2AC22", tex_type="fabric", tex_scale=4.0, shadow_factor=0.36, roughness=0.86),
        ]
        # 6 high garlands spanning between buildings across the West, East, North & South arcs (z = 5.4..6.9m -> well above gazebo & camera!)
        flag_spans = [
            ((-11.8, -5.8, 6.4), (-11.8,  5.8, 6.4), 1.05),  # West facade canopy (directly behind pavilion at @36.2s!)
            ((-10.8, -6.5, 5.5), ( -8.8,  7.2, 5.8), 0.90),  # West diagonal lower line (@36.2s!)
            (( 11.8, -5.8, 6.4), ( 11.8,  5.8, 6.4), 1.05),  # East facade canopy (directly behind pavilion at @38.3s!)
            (( 10.6, -6.8, 5.6), (  9.0,  6.5, 5.8), 0.90),  # East diagonal lower line (@38.3s!)
            (( -6.8, 10.8, 6.3), (  6.8, 10.8, 6.3), 1.00),  # North street canopy
            (( -6.8,-10.8, 6.5), (  6.8,-10.8, 6.5), 0.95),  # South street canopy
        ]
        for gi, (p0, p1, sag) in enumerate(flag_spans):
            _build_catenary_cord(f"SD_PrayerCord_{gi}", p0, p1, sag, 0.012, sd_iron_mat, col_sd)
            v0, v1 = Vector(p0), Vector(p1)
            dir_v = (v1 - v0)
            yaw = math.atan2(dir_v.y, dir_v.x)
            n_flags = 15
            for fi in range(n_flags):
                u = (fi + 0.5) / float(n_flags)
                pt = v0.lerp(v1, u)
                pt.z -= sag * 4.0 * u * (1.0 - u) + 0.24
                fl = create_mesh_box(
                    f"SD_PrayerFlag_{gi}_{fi}", (0.44, 0.025, 0.50),
                    loc=(pt.x, pt.y, pt.z), rot=(0.0, 0.0, yaw),
                    mat=sd_flag_mats[(fi + gi) % 5], col=col_sd, bevel=0.0, pivot_bottom=False,
                )
                for f in range(START_F, END_F + 1, 12):
                    fl.rotation_euler = (math.sin(f * 0.24 + fi * 0.8 + gi) * 0.34, 0.0, yaw)
                    fl.keyframe_insert("rotation_euler", frame=f)

        # --- 4C. LOW BHUTANESE SIDEWALK RAILINGS (`SD_LowFence_*` at r = 8.68m, open at crosswalks, >=0.75m clear of Lane B cars!) ---
        crosswalk_degs = (35.0, 125.0, 215.0, 305.0)
        n_fence = 24
        for fi in range(n_fence):
            deg = (fi / float(n_fence)) * 360.0
            # Keep generous 26-degree open pedestrian openings at all 4 zebra crosswalks!
            if any(min(abs(deg - cd), 360.0 - abs(deg - cd)) < 14.0 for cd in crosswalk_degs):
                continue
            a = math.radians(deg)
            fx, fy = math.cos(a) * 8.68, math.sin(a) * 8.68
            rz = a + math.pi * 0.5
            # Low sculpted Bhutanese stone/cream bollard post + red lotus cap + twin iron-and-red safety rails (h = 0.86m)
            create_mesh_box(f"SD_LowFencePost_{fi}", (0.16, 0.16, 0.84), loc=(fx, fy, 0.22), rot=(0, 0, rz), mat=sd_stucco_pav, col=col_sd, bevel=0.016)
            create_mesh_box(f"SD_LowFenceCap_{fi}", (0.21, 0.21, 0.08), loc=(fx, fy, 1.04), rot=(0, 0, rz), mat=sd_red_wood, col=col_sd, bevel=0.012)
            # Span rails to next non-crosswalk post
            next_deg = ((fi + 1) % n_fence) * (360.0 / n_fence)
            if not any(min(abs(next_deg - cd), 360.0 - abs(next_deg - cd)) < 14.0 for cd in crosswalk_degs):
                a_mid = math.radians((deg + 7.5) % 360.0)
                mx, my = math.cos(a_mid) * 8.68, math.sin(a_mid) * 8.68
                span_len = 2.0 * 8.68 * math.sin(math.radians(7.5))
                create_mesh_box(f"SD_LowFenceRailTop_{fi}", (span_len, 0.055, 0.065), loc=(mx, my, 0.92), rot=(0, 0, a_mid + math.pi * 0.5), mat=sd_red_wood, col=col_sd, bevel=0.008)
                create_mesh_box(f"SD_LowFenceRailMid_{fi}", (span_len, 0.040, 0.045), loc=(mx, my, 0.58), rot=(0, 0, a_mid + math.pi * 0.5), mat=sd_iron_mat, col=col_sd, bevel=0.006)

        # --- 4D. ORNATE BHUTANESE STREET LAMPS (`SD_StreetLamp_*` at r = 9.02m — ZERO camera intrusion & ZERO pedestrian overlap!) ---
        for ol in old_lamps:
            _hide_reversible(ol)

        sd_lamp_glow = make_toon_material("SD_BhutanLanternGlowMat", "#FFE6A2", emit_strength=1.45)
        lamp_degs = (28.0, 73.0, 118.0, 163.0, 208.0, 292.0, 326.0, 352.0)  # Wide open corridor 215..285 deg for entry camera (f=862..930)!
        for li, deg in enumerate(lamp_degs):
            a = math.radians(deg)
            lx, ly = math.cos(a) * 9.02, math.sin(a) * 9.02
            # Tapered wrought-iron Bhutanese lamppost + red-gold plinth + curved bracket arm + tiered pagoda lantern!
            create_mesh_cylinder(f"SD_StreetLampBase_{li}", 0.14, 0.48, segments=8, loc=(lx, ly, 0.22), mat=sd_red_wood, col=col_sd, radius_top=0.09, smooth=False)
            create_mesh_cylinder(f"SD_StreetLampPost_{li}", 0.065, 3.65, segments=10, loc=(lx, ly, 0.68), mat=sd_iron_mat, col=col_sd, radius_top=0.045)
            # Inward bracket arm toward street (r = 8.68m, well clear of cars r<=8.14m!)
            ax, ay = math.cos(a) * 8.68, math.sin(a) * 8.68
            create_mesh_box(f"SD_StreetLampArm_{li}", (0.72, 0.055, 0.065), loc=((lx + ax) * 0.5, (ly + ay) * 0.5, 4.18), rot=(0, 0, a), mat=sd_gold_mat, col=col_sd, bevel=0.008)
            create_mesh_box(f"SD_StreetLampGlass_{li}", (0.28, 0.28, 0.36), loc=(ax, ay, 3.80), rot=(0, 0, a), mat=sd_lamp_glow, col=col_sd, bevel=0.025)
            create_mesh_cylinder(f"SD_StreetLampRoof_{li}", 0.30, 0.22, segments=6, loc=(ax, ay, 4.14), mat=sd_red_wood, col=col_sd, radius_top=0.04, smooth=False)
            create_mesh_cylinder(f"SD_StreetLampFin_{li}", 0.045, 0.14, segments=6, loc=(ax, ay, 4.34), mat=sd_gold_mat, col=col_sd, radius_top=0.01)

        # --- 4E. ROUNDABOUT & CROSSWALK ROAD SIGNS (`SD_RoadSign_*` grounded cleanly on sidewalk r = 8.98m!) ---
        sd_sign_blue = make_toon_material("SD_SignRoundaboutBlueMat", "#1E58A8", tex_type="painted", roughness=0.40)
        sd_sign_white = make_toon_material("SD_SignWhiteMat", "#F2EFE6", tex_type="painted", roughness=0.45)
        for si, deg in enumerate((172.0, 202.0, 336.0, 8.0)):  # Placed right inside @36.2s & @38.3s street backdrops!
            a = math.radians(deg)
            sx, sy = math.cos(a) * 8.98, math.sin(a) * 8.98
            rz = a + math.pi * 0.5
            create_mesh_cylinder(f"SD_RoadSignPost_{si}", 0.036, 2.35, segments=8, loc=(sx, sy, 0.22), mat=sd_iron_mat, col=col_sd)
            create_mesh_cylinder(f"SD_RoadSignBase_{si}", 0.11, 0.10, segments=8, loc=(sx, sy, 0.22), mat=sd_stone_granite, col=col_sd)
            # Round blue Bhutan roundabout traffic disc sign with white border & inner ring
            create_mesh_cylinder(f"SD_RoadSignRim_{si}", 0.34, 0.04, segments=16, loc=(sx, sy, 2.38), rot=(math.radians(90), 0, rz), mat=sd_sign_white, col=col_sd, pivot_bottom=False)
            create_mesh_cylinder(f"SD_RoadSignFace_{si}", 0.30, 0.05, segments=16, loc=(sx, sy, 2.38), rot=(math.radians(90), 0, rz), mat=sd_sign_blue, col=col_sd, pivot_bottom=False)
            create_mesh_cylinder(f"SD_RoadSignArrow_{si}", 0.17, 0.06, segments=12, loc=(sx, sy, 2.38), rot=(math.radians(90), 0, rz), mat=sd_sign_white, col=col_sd, pivot_bottom=False)
            create_mesh_cylinder(f"SD_RoadSignCore_{si}", 0.10, 0.07, segments=12, loc=(sx, sy, 2.38), rot=(math.radians(90), 0, rz), mat=sd_sign_blue, col=col_sd, pivot_bottom=False)

        # Crisp beveled Bhutanese Yield & Pedestrian-Crossing Warning Signs on outer sidewalk (zero untracked GLB deps!)
        sd_sign_red = make_toon_material("SD_SignWarnRedMat", "#C82824", tex_type="painted", roughness=0.42)
        for wsi, gdeg in enumerate((154.0, 356.0)):
            ga = math.radians(gdeg)
            wx, wy = math.cos(ga) * 9.10, math.sin(ga) * 9.10
            wrz = ga + math.pi * 0.5
            create_mesh_cylinder(f"SD_WarnSignPost_{wsi}", 0.036, 2.35, segments=8, loc=(wx, wy, 0.22), mat=sd_iron_mat, col=col_sd)
            create_mesh_cylinder(f"SD_WarnSignBase_{wsi}", 0.11, 0.10, segments=8, loc=(wx, wy, 0.22), mat=sd_stone_granite, col=col_sd)
            create_mesh_cylinder(f"SD_WarnSignBorder_{wsi}", 0.36, 0.038, segments=3, loc=(wx, wy, 2.38), rot=(math.radians(90), math.radians(30), wrz), mat=sd_sign_red, col=col_sd, pivot_bottom=False)
            create_mesh_cylinder(f"SD_WarnSignInner_{wsi}", 0.25, 0.048, segments=3, loc=(wx, wy, 2.38), rot=(math.radians(90), math.radians(30), wrz), mat=sd_sign_white, col=col_sd, pivot_bottom=False)

        # --- 4F. GROUNDED FLOWER PLANTERS & MARIGOLD/RHODODENDRON BOXES (REVERSIBLY REPLACE OVERHANGING LEGACY PLANTERS!) ---
        for old_p in pots:
            _hide_reversible(old_p)

        sd_foliage_mat = make_toon_material("SD_PlanterFoliageMat", "#2E6E42", tex_type="painted", tex_scale=4.0, shadow_factor=0.30, roughness=0.78)
        sd_marigold_mat = make_toon_material("SD_MarigoldFlowerMat", "#E89224", tex_type="painted", tex_scale=5.0, shadow_factor=0.32, roughness=0.68)
        sd_rhodo_mat = make_toon_material("SD_RhododendronFlowerMat", "#C8384C", tex_type="painted", tex_scale=5.0, shadow_factor=0.30, roughness=0.68)

        sd_planters = []
        planter_degs = (6.0, 52.0, 96.0, 146.0, 178.0, 210.0, 256.0, 294.0, 328.0, 354.0)
        for pi, deg in enumerate(planter_degs):
            a = math.radians(deg)
            px, py = math.cos(a) * 9.05, math.sin(a) * 9.05  # Strictly ON sidewalk (r=8.60..11.80, z=0.22)!
            # Real GLB flower pot + vibrant Bhutanese marigold/rhododendron floral box alternating around sidewalk!
            if pi % 2 == 0:
                p_o = import_asset(pot_keys[pi % 2], loc=(px, py, 0.22), rot_z=a, target_height_m=0.76, col=col_sd, apply_cel_shade=True, name=f"SD_PlanterGLB_{pi}")
                sd_planters.append(p_o)
            else:
                rz = a + math.pi * 0.5
                box_p = create_mesh_box(f"SD_FlowerBox_{pi}", (0.86, 0.38, 0.36), loc=(px, py, 0.22), rot=(0, 0, rz), mat=sd_red_wood, col=col_sd, bevel=0.016)
                trim_p = create_mesh_box(f"SD_FlowerBoxTrim_{pi}", (0.90, 0.42, 0.06), loc=(px, py, 0.54), rot=(0, 0, rz), mat=sd_gold_mat, col=col_sd, bevel=0.008)
                bush_p = create_mesh_ellipsoid(f"SD_FlowerBush_{pi}", (0.38, 0.19, 0.22), subdiv=2, loc=(px, py, 0.64), rot=(0, 0, rz), mat=sd_foliage_mat, col=col_sd)
                sd_planters.extend([box_p, trim_p, bush_p])
                f_mat = sd_marigold_mat if pi % 4 == 1 else sd_rhodo_mat
                for bi in range(4):
                    off = -0.24 + bi * 0.16
                    fx = px + math.cos(rz) * off
                    fy = py + math.sin(rz) * off
                    bl = create_mesh_ellipsoid(f"SD_FlowerBloom_{pi}_{bi}", (0.075, 0.075, 0.065), subdiv=1, loc=(fx, fy, 0.78 + (bi % 2) * 0.04), mat=f_mat, col=col_sd)
                    sd_planters.append(bl)

    # 5) THIN GREASE PENCIL LINE ART (Targets col_hero & col_ctx ONLY -> SD_BhutanVeh_* in SD_Thimphu have ZERO wireframe lines!)
    setup_grease_pencil_line_art(scene, col_hero, col_ctx, hero_thickness=3, ctx_thickness=1)

    # 6) CONTINUOUS 3D CAMERA RIG (UNCHANGED!)
    cam_obj, _ = build_animated_camera(scene, CAMERA_KEYFRAMES, START_F, END_F)

    # 7) UNIFORM 2.5D PYTHON CHARACTERS & BHUTANESE GHO/KIRA PEDESTRIANS (GROUNDED 0.000m!)
    lipsync = load_vo_lipsync(fps=30)

    def tashi_state(f: int):
        t = f / 30.0
        if 1052 <= f <= 1118:
            sw = math.sin(t * 5.2)
            return {"pos": (0.0, 0.0, booth_z), "facing_yaw": 0.0, "visible": True, "animation": "free", "pelvis_y": math.sin(t * 4.2) * 2.4, "torso_lean_deg": -3.0 + sw * 3.0, "right_hand_target": (96, 152, 44), "left_hand_target": (-92 + sw * 28, 208 + sw * 24, 42), "eyes": "honey_oval"}
        elif 1120 <= f <= 1182:
            sw = math.sin(t * 5.5)
            return {"pos": (0.0, 0.0, booth_z), "facing_yaw": 0.0, "visible": True, "animation": "free", "pelvis_y": math.sin(t * 4.5) * 2.5, "torso_lean_deg": 3.0 + sw * 3.0, "right_hand_target": (92 + sw * 26, 206 - sw * 24, 44), "left_hand_target": (-96, 154, 44), "eyes": "happy"}
        elif f >= 1183:
            u = min(1.0, (f - 1183) / 16.0)
            return {"pos": (0.0, 0.0, booth_z), "facing_yaw": 0.0, "visible": True, "animation": "free", "torso_lean_deg": -5.0 + u * 12.0, "right_hand_target": (96 - u * 165, 194, 44), "left_hand_target": (-78, 224, 34), "eyes": "happy"}
        sw = math.sin(t * 4.8)
        return {"pos": (0.0, 0.0, booth_z), "facing_yaw": 0.0, "visible": f >= 1020, "animation": "free", "pelvis_y": math.sin(t * 4.8) * 2.8, "torso_lean_deg": sw * 4.0, "right_hand_target": (90 + sw * 18, 184 - abs(sw) * 20, 42), "left_hand_target": (-86 + sw * 20, 204 + sw * 20, 40), "eyes": "honey_oval"}

    def raka_state(f: int):
        t = f / 30.0
        mo = lipsync[f] if f < len(lipsync) else 0.0
        jerk = 1.0 if int(t * 4) % 2 == 0 else -1.0
        # In SD mode ground Raka precisely at z=0.00m on wide r=5.42m lane refuge stripe (>=0.55m clear of Lane A & B cars!)
        r_pos = (5.10, -1.78, 0.0) if enable_sd_upgrade else (4.7, -1.65, 0.22)
        return {"pos": r_pos, "facing_yaw": -32.0, "visible": f >= 1070, "animation": "free", "pelvis_y": 6.0 if jerk > 0 else -2.0, "torso_lean_deg": jerk * 9.0, "head_tilt_deg": -jerk * 11.0, "eyes": "asymmetric", "sweat_drop": True, "mouth_open": mo, "right_hand_target": (94 * jerk, 185, 36), "left_hand_target": (-84 * jerk, 232, 34)}

    def gho1_state(f: int):
        u = (f - START_F) / max(1.0, float(END_F - START_F))
        pos = (9.35, -3.55 + u * 1.1, 0.22) if enable_sd_upgrade else (7.8, -3.2 + u * 1.4, 0.22)
        return {"pos": pos, "facing_yaw": -125.0, "animation": "walk", "eyes": "happy"}

    def kira1_state(f: int):
        pos = (9.80, -0.95, 0.22) if enable_sd_upgrade else (8.0, -0.8, 0.22)
        return {"pos": pos, "facing_yaw": -105.0, "animation": "idle", "eyes": "happy"}

    def gho2_state(f: int):
        u = (f - START_F) / max(1.0, float(END_F - START_F))
        pos = (-10.15, 3.10 - u * 1.0, 0.22) if enable_sd_upgrade else (-7.8, 3.2 - u * 1.6, 0.22)
        return {"pos": pos, "facing_yaw": 55.0, "animation": "walk", "eyes": "honey_oval"}

    # Extra small distant background pedestrians on West & East Norzin Lam sidewalks (SD_Thimphu only, clear of lamps & planters!)
    def bg_kira2_state(f: int):
        u = (f - START_F) / max(1.0, float(END_F - START_F))
        return {"pos": (-10.25, -0.75 + u * 0.9, 0.22), "facing_yaw": 38.0, "animation": "walk", "eyes": "happy"}

    def bg_gho3_state(f: int):
        return {"pos": (-9.95, -2.95, 0.22), "facing_yaw": 18.0, "animation": "idle", "eyes": "honey_oval"}

    def bg_kira3_state(f: int):
        u = (f - START_F) / max(1.0, float(END_F - START_F))
        return {"pos": (10.15, -2.55 + u * 0.65, 0.22), "facing_yaw": -145.0, "animation": "walk", "eyes": "happy"}

    frames = list(frames_for_sprites) if frames_for_sprites is not None else list(range(START_F, END_F + 1))
    char_defs = [
        ("tashi", TashiCharacter, tashi_state, 1.92, col_chars),
        ("raka", RakaCharacter, raka_state, 1.74, col_chars),
        ("npc_b1", NPC_Bhutan_Gho1, gho1_state, 1.72, col_chars),
        ("npc_b2", NPC_Bhutan_Kira1, kira1_state, 1.62, col_chars),
        ("npc_b3", NPC_Bhutan_Gho2, gho2_state, 1.76, col_chars),
    ]
    if enable_sd_upgrade:
        col_sd = ensure_collection("SD_Thimphu")
        char_defs.extend([
            ("SD_npc_b4", NPC_Bhutan_Kira1, bg_kira2_state, 1.56, col_sd),
            ("SD_npc_b5", NPC_Bhutan_Gho1,  bg_gho3_state,  1.62, col_sd),
            ("SD_npc_b6", NPC_Bhutan_Kira1, bg_kira3_state, 1.54, col_sd),
        ])

    char_map = {}
    for cid, ccls, sfn, hm, target_col in char_defs:
        sdir = render_character_frames_for_scene(SCENE_NAME, cid, ccls, frames, CAMERA_KEYFRAMES, sfn)
        obj, tex = create_character_billboard_in_blender(cid, sdir, START_F, END_F, cam_obj, sfn, height_m=hm, tint_hex="#FFF8E8", tint_strength=0.06, col=target_col, single_frame_override=single_frame_override)
        char_map[cid] = (obj, tex, sdir)

    return scene, char_map
