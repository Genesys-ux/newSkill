"""
scene_04_giethoorn.py (v5 Technical Artist SD_Giethoorn Upgrade) — Desa Giethoorn, Belanda
Frames 1202..1542 (40.07s .. 51.40s @ 30fps)
100% Reversible Upgrade (`enable_sd_upgrade=True`, collection `SD_Giethoorn`, prefix `SD_`):
  - ZERO changes to animation timing, Boat_Root lock, parcel parabola (3A -> 3B), camera track, or duration!
  - Tugas 1: Fresnel reflective & edge-transparent canal water (`SD_GiethoornCanalWaterMat`) over a real
             sandy/pebble canal bed (`SD_CanalBed`), fine multi-scale ripples (zero marble pattern!),
             soft sky/bridge reflections, plus boat V-wake & duck water ripple rings!
  - Tugas 2: Wet-wood whisper boat (`SD_Boat_*` parented to `Boat_Root`) with darker glistening waterline,
             interior & keel AO, exact `z=0.240m` floorboards matching Raka & Anouk (0.000m contact!),
             and repositioned fore/stern benches eliminating Raka leg-vs-bench clipping!
  - Tugas 3: Rich 360° canal & bank set dressing (`SD_Giethoorn`): floating water-lily pads & lotus blooms,
             golden fallen leaves on water, Dutch garden clothesline, waterside flower pots & tulip boxes,
             wooden mooring bollards & coiled ropes, parked Dutch bicycles & benches, miniature glowing
             footbridge lanterns, and well-spaced organic ducks (`SD_CanalDuck_0..2`, zero stacking!) —
             keeping the parcel throw parabola 100% unobstructed!
  - Tugas 4: Beveled Royal-Blue weathered Dutch hero mailbox (`SD_Mailbox_Hero`) with paint edge wear,
             brass hinges, interior AO, grounded contact shadow & identical open-lid timing!
"""

import math
import random
import bpy
import bmesh
from mathutils import Matrix, Vector

from timeline import SCENES, CUES
from style_engine import (
    reset_scene, configure_render, ensure_collection, make_toon_material,
    setup_painterly_world, setup_grease_pencil_line_art,
    create_mesh_box, create_mesh_cylinder, create_mesh_ellipsoid,
    create_displaced_terrain, set_visibility_window,
    build_animated_camera, add_chunky_bevel, _hex_to_rgba,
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


# ============================================================================
# SD_GIETHOORN STUDIO SHADERS & BUILDERS (100% REVERSIBLE!)
# ============================================================================

def _make_sd_giethoorn_water_material(name="SD_GiethoornCanalWaterMat"):
    """
    Tugas 1 — Fresnel Reflective & Edge-Transparent Dutch Canal Water (NO marble swirls!):
      - Deep teal-emerald canal center (#1A4F54) shifting via Fresnel (IOR 1.333) to soft sky/bridge reflection (#8DC4E0)
      - Edge transparency (`abs(X) > 1.65m` -> Alpha 0.44..0.90) revealing submerged canal bed & retaining timber!
      - Fine 2-scale small gentle ripples (Scale 8.5 & 22.0, distance-faded, Bump <= 0.075)
      - Low roughness (0.07) + Specular (0.72) + Coat (0.45) for crisp EEVEE bridge & sky reflections!
    """
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    mat.surface_render_method = "BLENDED"
    nt = mat.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    geom = nt.nodes.new("ShaderNodeNewGeometry")

    # Distance fade for fine ripples
    cam_d = nt.nodes.new("ShaderNodeCameraData")
    far_fade = nt.nodes.new("ShaderNodeMapRange"); far_fade.clamp = True
    far_fade.inputs["From Min"].default_value = 5.0; far_fade.inputs["From Max"].default_value = 26.0
    far_fade.inputs["To Min"].default_value = 1.0; far_fade.inputs["To Max"].default_value = 0.22
    nt.links.new(cam_d.outputs["View Z Depth"], far_fade.inputs["Value"])

    # Fine 2-scale gentle water ripples (stretched slightly across canal X -> calm wind ripples!)
    mp1 = nt.nodes.new("ShaderNodeMapping"); mp1.inputs["Scale"].default_value = (1.6, 0.9, 1.0)
    nt.links.new(tc.outputs["Object"], mp1.inputs["Vector"])
    n_r1 = nt.nodes.new("ShaderNodeTexNoise"); n_r1.inputs["Scale"].default_value = 8.5; n_r1.inputs["Detail"].default_value = 3.5; n_r1.inputs["Roughness"].default_value = 0.48
    nt.links.new(mp1.outputs["Vector"], n_r1.inputs["Vector"])

    n_r2 = nt.nodes.new("ShaderNodeTexNoise"); n_r2.inputs["Scale"].default_value = 22.0; n_r2.inputs["Detail"].default_value = 2.5
    nt.links.new(mp1.outputs["Vector"], n_r2.inputs["Vector"])

    r_mix = nt.nodes.new("ShaderNodeMath"); r_mix.operation = "MULTIPLY_ADD"; r_mix.inputs[1].default_value = 0.68
    nt.links.new(n_r1.outputs["Fac"], r_mix.inputs[0])
    r_m2 = nt.nodes.new("ShaderNodeMath"); r_m2.operation = "MULTIPLY"; r_m2.inputs[1].default_value = 0.32
    nt.links.new(n_r2.outputs["Fac"], r_m2.inputs[0]); nt.links.new(r_m2.outputs["Value"], r_mix.inputs[2])

    b_str = nt.nodes.new("ShaderNodeMath"); b_str.operation = "MULTIPLY"; b_str.inputs[1].default_value = 0.075
    nt.links.new(far_fade.outputs["Result"], b_str.inputs[0])
    bump = nt.nodes.new("ShaderNodeBump"); bump.inputs["Distance"].default_value = 0.015
    nt.links.new(b_str.outputs["Value"], bump.inputs["Strength"])
    nt.links.new(r_mix.outputs["Value"], bump.inputs["Height"])

    # True Fresnel reflection blend (deep canal green-teal -> soft sky/golden-hour reflection tint)
    fres = nt.nodes.new("ShaderNodeFresnel"); fres.inputs["IOR"].default_value = 1.333
    nt.links.new(bump.outputs["Normal"], fres.inputs["Normal"])
    f_cl = nt.nodes.new("ShaderNodeMapRange"); f_cl.clamp = True; f_cl.inputs["From Min"].default_value = 0.02; f_cl.inputs["From Max"].default_value = 0.65
    nt.links.new(fres.outputs["Fac"], f_cl.inputs["Value"])

    # Edge-shallowness mask: |X| near retaining walls (1.65..2.55m) turns shallower/warmer & semi-transparent!
    sep_w = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(geom.outputs["Position"], sep_w.inputs["Vector"])
    abs_x = nt.nodes.new("ShaderNodeMath"); abs_x.operation = "ABSOLUTE"; nt.links.new(sep_w.outputs["X"], abs_x.inputs[0])
    edge_t = nt.nodes.new("ShaderNodeMapRange"); edge_t.clamp = True
    edge_t.inputs["From Min"].default_value = 1.55; edge_t.inputs["From Max"].default_value = 2.55
    nt.links.new(abs_x.outputs["Value"], edge_t.inputs["Value"])

    # Deep water vs shallow shore color
    m_sh = nt.nodes.new("ShaderNodeMix"); m_sh.data_type = "RGBA"
    m_sh.inputs[6].default_value = _hex_to_rgba("#1A4E54")  # Deep calm Giethoorn canal teal
    m_sh.inputs[7].default_value = _hex_to_rgba("#2D6B62")  # Shallow mossy shore tint
    nt.links.new(edge_t.outputs["Result"], m_sh.inputs["Factor"])

    # Blend Fresnel sky reflection color over water body
    m_sky = nt.nodes.new("ShaderNodeMix"); m_sky.data_type = "RGBA"
    m_sky.inputs[7].default_value = _hex_to_rgba("#8AC0DE")
    nt.links.new(f_cl.outputs["Result"], m_sky.inputs["Factor"]); nt.links.new(m_sh.outputs[2], m_sky.inputs[6])

    # Bank edge AO darkening right beneath wooden retaining walls & bridges
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion"); ao.samples = 8; ao.inputs["Distance"].default_value = 1.15
    ao_r = nt.nodes.new("ShaderNodeValToRGB")
    ao_r.color_ramp.elements[0].position = 0.14; ao_r.color_ramp.elements[0].color = (0.34, 0.40, 0.46, 1.0)
    ao_r.color_ramp.elements[1].position = 0.88; ao_r.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(ao.outputs["AO"], ao_r.inputs["Fac"])
    m_ao = nt.nodes.new("ShaderNodeMix"); m_ao.data_type = "RGBA"; m_ao.blend_type = "MULTIPLY"; m_ao.inputs["Factor"].default_value = 0.45
    nt.links.new(m_sky.outputs[2], m_ao.inputs[6]); nt.links.new(ao_r.outputs["Color"], m_ao.inputs[7])

    # Alpha: semi-transparent near canal edges (0.46) -> richer opaque center (0.86), boosted by Fresnel at grazing angles!
    a_edge = nt.nodes.new("ShaderNodeMapRange"); a_edge.clamp = True
    a_edge.inputs["From Min"].default_value = 0.0; a_edge.inputs["From Max"].default_value = 1.0
    a_edge.inputs["To Min"].default_value = 0.86; a_edge.inputs["To Max"].default_value = 0.46
    nt.links.new(edge_t.outputs["Result"], a_edge.inputs["Value"])
    a_fin = nt.nodes.new("ShaderNodeMath"); a_fin.operation = "MAXIMUM"
    nt.links.new(a_edge.outputs["Result"], a_fin.inputs[0]); nt.links.new(f_cl.outputs["Result"], a_fin.inputs[1])

    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.07
    bsdf.inputs["IOR"].default_value = 1.333
    bsdf.inputs["Specular IOR Level"].default_value = 0.72
    bsdf.inputs["Coat Weight"].default_value = 0.45
    bsdf.inputs["Coat Roughness"].default_value = 0.05
    nt.links.new(m_ao.outputs[2], bsdf.inputs["Base Color"])
    nt.links.new(a_fin.outputs["Value"], bsdf.inputs["Alpha"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _make_sd_wet_boat_wood_material(name="SD_BoatWetWoodMat", dry_hex="#8C522E", wet_hex="#462412"):
    """
    Tugas 2 — Wet Dutch Oak Boat Hull with Darker Glistening Waterline (`z_local < 0.22m`) & Interior Keel AO!
    """
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    tc = nt.nodes.new("ShaderNodeTexCoord")

    # Clinker wood planks & grain along local Y
    mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (4.8, 0.75, 4.8)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    wave = nt.nodes.new("ShaderNodeTexWave"); wave.wave_type = "BANDS"; wave.bands_direction = "Z"; wave.wave_profile = "SIN"
    wave.inputs["Scale"].default_value = 2.8; wave.inputs["Distortion"].default_value = 1.8; wave.inputs["Detail"].default_value = 3.0
    nt.links.new(mp.outputs["Vector"], wave.inputs["Vector"])
    n_g = nt.nodes.new("ShaderNodeTexNoise"); n_g.inputs["Scale"].default_value = 6.5; n_g.inputs["Detail"].default_value = 3.5
    nt.links.new(mp.outputs["Vector"], n_g.inputs["Vector"])

    # Waterline mask from local Object Z: 0.0 = wet submerged/waterline (<0.18m), 1.0 = dry upper hull (>0.30m)
    sep_o = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(tc.outputs["Object"], sep_o.inputs["Vector"])
    dry_m = nt.nodes.new("ShaderNodeMapRange"); dry_m.clamp = True
    dry_m.inputs["From Min"].default_value = 0.08; dry_m.inputs["From Max"].default_value = 0.28
    nt.links.new(sep_o.outputs["Z"], dry_m.inputs["Value"])

    # Wood tone modulated by grain
    w_pal = nt.nodes.new("ShaderNodeValToRGB")
    w_pal.color_ramp.elements[0].position = 0.20; w_pal.color_ramp.elements[0].color = _hex_to_rgba("#6A3A1E")
    w_pal.color_ramp.elements[1].position = 0.82; w_pal.color_ramp.elements[1].color = _hex_to_rgba(dry_hex)
    nt.links.new(wave.outputs["Fac"], w_pal.inputs["Fac"])

    m_wl = nt.nodes.new("ShaderNodeMix"); m_wl.data_type = "RGBA"
    m_wl.inputs[6].default_value = _hex_to_rgba(wet_hex)  # Darker water-soaked oak at waterline!
    nt.links.new(dry_m.outputs["Result"], m_wl.inputs["Factor"]); nt.links.new(w_pal.outputs["Color"], m_wl.inputs[7])

    # Strong interior & keel AO!
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion"); ao.samples = 8; ao.inputs["Distance"].default_value = 0.95
    ao_r = nt.nodes.new("ShaderNodeValToRGB")
    ao_r.color_ramp.elements[0].position = 0.14; ao_r.color_ramp.elements[0].color = (0.22, 0.16, 0.14, 1.0)
    ao_r.color_ramp.elements[1].position = 0.88; ao_r.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(ao.outputs["AO"], ao_r.inputs["Fac"])
    m_ao = nt.nodes.new("ShaderNodeMix"); m_ao.data_type = "RGBA"; m_ao.blend_type = "MULTIPLY"; m_ao.inputs["Factor"].default_value = 0.62
    nt.links.new(m_wl.outputs[2], m_ao.inputs[6]); nt.links.new(ao_r.outputs["Color"], m_ao.inputs[7])

    # Wet glossy waterline (Roughness 0.18, Coat 0.58) vs satin-matte dry varnished oak above (Roughness 0.50, Coat 0.16)
    r_mix = nt.nodes.new("ShaderNodeMix"); r_mix.data_type = "FLOAT"
    r_mix.inputs["A"].default_value = 0.18; r_mix.inputs["B"].default_value = 0.50
    nt.links.new(dry_m.outputs["Result"], r_mix.inputs["Factor"])

    c_mix = nt.nodes.new("ShaderNodeMix"); c_mix.data_type = "FLOAT"
    c_mix.inputs["A"].default_value = 0.58; c_mix.inputs["B"].default_value = 0.16
    nt.links.new(dry_m.outputs["Result"], c_mix.inputs["Factor"])

    bump = nt.nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.14; bump.inputs["Distance"].default_value = 0.008
    nt.links.new(n_g.outputs["Fac"], bump.inputs["Height"])

    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Specular IOR Level"].default_value = 0.48
    bsdf.inputs["Coat Roughness"].default_value = 0.12
    nt.links.new(m_ao.outputs[2], bsdf.inputs["Base Color"])
    nt.links.new(r_mix.outputs["Result"], bsdf.inputs["Roughness"])
    nt.links.new(c_mix.outputs["Result"], bsdf.inputs["Coat Weight"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _make_sd_blue_mailbox_material(name="SD_DutchBlueMailboxMat", base_hex="#235A9C", dark_hex="#183F70", wear_hex="#8BA8C6"):
    """Tugas 4 — Beveled Dutch Royal-Blue Painted Mailbox with Subtle Chipped Edge Wear & Crevice AO!"""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    geom = nt.nodes.new("ShaderNodeNewGeometry")

    n_p = nt.nodes.new("ShaderNodeTexNoise"); n_p.inputs["Scale"].default_value = 5.5; n_p.inputs["Detail"].default_value = 4.0
    nt.links.new(tc.outputs["Object"], n_p.inputs["Vector"])
    pal = nt.nodes.new("ShaderNodeValToRGB")
    pal.color_ramp.elements[0].position = 0.24; pal.color_ramp.elements[0].color = _hex_to_rgba(dark_hex)
    pal.color_ramp.elements[1].position = 0.78; pal.color_ramp.elements[1].color = _hex_to_rgba(base_hex)
    nt.links.new(n_p.outputs["Fac"], pal.inputs["Fac"])

    # Paint wear along beveled edges (Pointiness * micro-noise)
    pt = nt.nodes.new("ShaderNodeMapRange"); pt.clamp = True; pt.inputs["From Min"].default_value = 0.52; pt.inputs["From Max"].default_value = 0.63
    nt.links.new(geom.outputs["Pointiness"], pt.inputs["Value"])
    ew = nt.nodes.new("ShaderNodeMath"); ew.operation = "MULTIPLY"
    nt.links.new(pt.outputs["Result"], ew.inputs[0]); nt.links.new(n_p.outputs["Fac"], ew.inputs[1])
    ew_s = nt.nodes.new("ShaderNodeMath"); ew_s.operation = "MULTIPLY"; ew_s.inputs[1].default_value = 0.62
    nt.links.new(ew.outputs["Value"], ew_s.inputs[0])

    m_w = nt.nodes.new("ShaderNodeMix"); m_w.data_type = "RGBA"
    m_w.inputs[7].default_value = _hex_to_rgba(wear_hex)
    nt.links.new(ew_s.outputs["Value"], m_w.inputs["Factor"]); nt.links.new(pal.outputs["Color"], m_w.inputs[6])

    ao = nt.nodes.new("ShaderNodeAmbientOcclusion"); ao.samples = 8; ao.inputs["Distance"].default_value = 0.65
    ao_r = nt.nodes.new("ShaderNodeValToRGB")
    ao_r.color_ramp.elements[0].position = 0.14; ao_r.color_ramp.elements[0].color = (0.24, 0.26, 0.36, 1.0)
    ao_r.color_ramp.elements[1].position = 0.88; ao_r.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(ao.outputs["AO"], ao_r.inputs["Fac"])
    m_ao = nt.nodes.new("ShaderNodeMix"); m_ao.data_type = "RGBA"; m_ao.blend_type = "MULTIPLY"; m_ao.inputs["Factor"].default_value = 0.58
    nt.links.new(m_w.outputs[2], m_ao.inputs[6]); nt.links.new(ao_r.outputs["Color"], m_ao.inputs[7])

    r_r = nt.nodes.new("ShaderNodeValToRGB")
    r_r.color_ramp.elements[0].position = 0.25; r_r.color_ramp.elements[0].color = (0.34, 0.34, 0.34, 1.0)
    r_r.color_ramp.elements[1].position = 0.80; r_r.color_ramp.elements[1].color = (0.56, 0.56, 0.56, 1.0)
    nt.links.new(n_p.outputs["Fac"], r_r.inputs["Fac"])

    bump = nt.nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.08; bump.inputs["Distance"].default_value = 0.005
    nt.links.new(n_p.outputs["Fac"], bump.inputs["Height"])

    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Metallic"].default_value = 0.22
    bsdf.inputs["Specular IOR Level"].default_value = 0.54
    bsdf.inputs["Coat Weight"].default_value = 0.26
    bsdf.inputs["Coat Roughness"].default_value = 0.22
    nt.links.new(m_ao.outputs[2], bsdf.inputs["Base Color"])
    nt.links.new(r_r.outputs["Color"], bsdf.inputs["Roughness"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _make_sd_radial_decal_material(name="SD_GiethoornShadowMat", hex_col="#121820", max_alpha=0.48, ring_mode=False):
    """Soft radial contact shadow OR feathered translucent water ripple ring!"""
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

    if ring_mode:
        # Soft bright translucent concentric water ripple ring (peaks at r=0.38, fades cleanly to 0 at 0.20 & 0.49!)
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].position = 0.20; ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
        e1 = ramp.color_ramp.elements.new(0.36); e1.color = (max_alpha, max_alpha, max_alpha, 1.0)
        ramp.color_ramp.elements[1].position = 0.49; ramp.color_ramp.elements[1].color = (0.0, 0.0, 0.0, 1.0)
        nt.links.new(ln.outputs["Value"], ramp.inputs["Fac"])
        a_out = ramp.outputs["Color"]
        sh = nt.nodes.new("ShaderNodeEmission"); sh.inputs["Color"].default_value = _hex_to_rgba(hex_col); sh.inputs["Strength"].default_value = 0.95
    else:
        rm = nt.nodes.new("ShaderNodeMapRange"); rm.clamp = True; rm.inputs["From Min"].default_value = 0.08; rm.inputs["From Max"].default_value = 0.48
        rm.inputs["To Min"].default_value = max_alpha; rm.inputs["To Max"].default_value = 0.0
        nt.links.new(ln.outputs["Value"], rm.inputs["Value"])
        a_out = rm.outputs["Result"]
        sh = nt.nodes.new("ShaderNodeBsdfDiffuse"); sh.inputs["Color"].default_value = _hex_to_rgba(hex_col)

    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(a_out, mix.inputs["Fac"])
    nt.links.new(tr.outputs[0], mix.inputs[1]); nt.links.new(sh.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])
    return mat


def _build_catenary_line(name, p0, p1, sag, radius, mat, col):
    curve_data = bpy.data.curves.new(f"{name}_c", type="CURVE")
    curve_data.dimensions = "3D"
    curve_data.bevel_depth = radius
    curve_data.bevel_resolution = 3
    spl = curve_data.splines.new("POLY")
    steps = 10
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


def _build_sd_wet_whisper_boat(boat_grp, mats, col_sd):
    """
    Tugas 2 — Upgraded Wet-Wood Whisper Boat (`SD_Boat_*`) parented directly to `Boat_Root`:
      - Darker wet waterline hull (`z_local = -0.08 .. +0.62m` -> seated realistically in canal water!)
      - Exact `z_local = 0.240m` teak floorboards matching Raka & Anouk (`0.0000m` contact!)
      - Repositioned bow bench (`y=+1.42m`) & stern bench (`y=-1.38m`) -> ZERO Raka/Anouk leg-vs-bench clipping!
      - Soft feathered V-wake water ripples & interior contact shadows!
    """
    m_hull, m_deck, m_trim, m_cush, m_mot, m_brass, m_rope, m_wake, m_sh = (
        mats["hull"], mats["deck"], mats["trim"], mats["cush"], mats["motor"], mats["brass"], mats["rope"], mats["wake"], mats["shadow"],
    )
    bm = bmesh.new()
    length, width, depth = 4.45, 1.76, 0.64
    sections = [
        (-length * 0.50, 0.64,  0.10),
        (-length * 0.28, 0.96, -0.06),
        ( 0.00,          1.00, -0.08),
        ( length * 0.28, 0.84, -0.05),
        ( length * 0.52, 0.08,  0.18),
    ]
    rings = []
    for y_pos, wf, z_lift in sections:
        hw = width * 0.5 * wf
        bw = hw * 0.68
        pts = [
            bm.verts.new((-hw, y_pos, depth + z_lift)),
            bm.verts.new((-bw, y_pos, z_lift)),
            bm.verts.new(( bw, y_pos, z_lift)),
            bm.verts.new(( hw, y_pos, depth + z_lift)),
        ]
        rings.append(pts)
    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for k in range(3):
            bm.faces.new((r0[k], r0[k + 1], r1[k + 1], r1[k]))
    bm.faces.new((rings[0][3], rings[0][2], rings[0][1], rings[0][0]))
    bm.faces.new((rings[-1][0], rings[-1][1], rings[-1][2], rings[-1][3]))
    hm = bpy.data.meshes.new("SD_Boat_hull_m")
    bm.to_mesh(hm); bm.free()
    for p in hm.polygons:
        p.use_smooth = True
    hull = bpy.data.objects.new("SD_Boat_hull", hm)
    hull.data.materials.append(m_hull)
    col_sd.objects.link(hull)
    mod_sol = hull.modifiers.new("HullWall", "SOLIDIFY")
    mod_sol.thickness = 0.065
    mod_sol.offset = 1.0  # Extrude OUTWARD so interior deck stays wide open & clear of characters!
    hull.parent = boat_grp

    # 5 Beveled longitudinal teak floorboards: top sits at EXACTLY z_local = 0.240m (matches Raka & Anouk!)
    for pi in range(5):
        px = -0.44 + pi * 0.22
        plank = create_mesh_box(f"SD_Boat_flp_{pi}", (0.195, length * 0.72, 0.06), loc=(px, -0.06, 0.18), mat=m_deck, col=col_sd, bevel=0.010)
        plank.parent = boat_grp

    # Repositioned bow bench (`y = +1.44m`) & stern bench (`y = -1.40m`) — 100% clear of Raka (`y=+0.85`) & Anouk (`y=-0.78`)!
    for b_idx, (by, bw) in enumerate([(1.44, 1.08), (-1.40, 1.24)]):
        b = create_mesh_box(f"SD_Boat_bench_{b_idx}", (bw, 0.36, 0.09), loc=(0, by, 0.36), mat=m_trim, col=col_sd, bevel=0.022)
        cush = create_mesh_box(f"SD_Boat_cush_{b_idx}", (bw * 0.88, 0.30, 0.055), loc=(0, by, 0.45), mat=m_cush, col=col_sd, bevel=0.018)
        b.parent = boat_grp; cush.parent = boat_grp

    # Bow triangular deck cap + brass cleat + coiled mooring rope + stern electric motor & tiller
    for o in [
        create_mesh_box("SD_Boat_bowcap", (0.72, 0.56, 0.07), loc=(0, length * 0.40, depth + 0.06), mat=m_trim, col=col_sd, bevel=0.022),
        create_mesh_box("SD_Boat_cleat", (0.22, 0.07, 0.07), loc=(0, length * 0.44, depth + 0.14), mat=m_brass, col=col_sd, bevel=0.014),
        create_mesh_box("SD_Boat_motor", (0.28, 0.36, 0.46), loc=(0, -length * 0.50, 0.34), mat=m_mot, col=col_sd, bevel=0.055),
        create_mesh_box("SD_Boat_rudder", (0.06, 0.32, 0.52), loc=(0, -length * 0.54, -0.10), mat=m_trim, col=col_sd, bevel=0.014),
        create_mesh_cylinder("SD_Boat_tiller", 0.026, 0.72, segments=8, loc=(0.06, -length * 0.42, 0.72), rot=(math.radians(72), 0, 0), mat=m_trim, col=col_sd, pivot_bottom=False),
    ]:
        o.parent = boat_grp

    bpy.ops.mesh.primitive_torus_add(major_radius=0.13, minor_radius=0.030, location=(0.12, length * 0.36, depth + 0.14))
    rc = bpy.context.active_object; rc.name = "SD_Boat_moorRope"; rc.data.materials.append(m_rope)
    bpy.context.scene.collection.objects.unlink(rc); col_sd.objects.link(rc); rc.parent = boat_grp

    # Grounded soft contact shadows under Raka & Anouk on the boat floorboards!
    for sn, sx, sy in [("SD_ContactShadow_RakaBoat", -0.28, 0.85), ("SD_ContactShadow_AnoukBoat", 0.28, -0.78)]:
        cs = create_mesh_box(sn, (0.58, 0.44, 0.002), loc=(sx, sy, 0.242), mat=m_sh, col=col_sd, bevel=0.0)
        cs.visible_shadow = False; cs.parent = boat_grp

    # Soft feathered V-wake water ripples around boat bow & sides (`z_local = -0.02m` right on canal water!)
    for wn, wloc, wsz, wrot in [
        ("SD_BoatWake_Bow",   ( 0.00,  2.18, -0.02), (1.35, 1.35, 0.002), 0.0),
        ("SD_BoatWake_Port",  (-1.12, -0.25, -0.02), (0.88, 3.60, 0.002), math.radians(-10)),
        ("SD_BoatWake_Stbd",  ( 1.12, -0.25, -0.02), (0.88, 3.60, 0.002), math.radians( 10)),
        ("SD_BoatWake_Stern", ( 0.00, -2.55, -0.02), (1.65, 1.65, 0.002), 0.0),
    ]:
        wk = create_mesh_box(wn, wsz, loc=wloc, rot=(0, 0, wrot), mat=m_wake, col=col_sd, bevel=0.0)
        wk.visible_shadow = False; wk.parent = boat_grp


def _build_sd_blue_mailbox(loc, mats, col_sd):
    """
    Tugas 4 — Beveled Royal-Blue Dutch Hero Mailbox (`SD_Mailbox_Hero`) with paint wear, brass hinges & shadow!
    Preserves EXACT cavity dimensions & lid-open animation (`f=1466..1478`, `0 -> 114 deg`) for the flying parcel!
    """
    m_blue, m_post, m_in, m_trim, m_flag, m_brass, m_sh = (
        mats["blue"], mats["post"], mats["interior"], mats["trim"], mats["flag"], mats["brass"], mats["shadow"],
    )
    grp = bpy.data.objects.new("SD_Mailbox_Hero", None)
    grp.location = loc
    col_sd.objects.link(grp)

    create_mesh_cylinder("SD_Mailbox_post", 0.078, 1.50, segments=12, loc=(0, 0, -0.25), mat=m_post, col=col_sd).parent = grp
    create_mesh_box("SD_Mailbox_collar", (0.24, 0.24, 0.08), loc=(0, 0, 0.12), mat=m_brass, col=col_sd, bevel=0.014).parent = grp
    create_mesh_box("SD_Mailbox_corbel", (0.42, 0.14, 0.12), loc=(0, 0, 1.08), mat=m_post, col=col_sd, bevel=0.016).parent = grp
    for o in [
        create_mesh_box("SD_Mailbox_floor", (0.58, 0.90, 0.06), loc=(0.0, 0.0, 1.18), mat=m_in, col=col_sd, bevel=0.015),
        create_mesh_box("SD_Mailbox_back", (0.06, 0.90, 0.45), loc=(0.265, 0.0, 1.18), mat=m_blue, col=col_sd, bevel=0.018),
        create_mesh_box("SD_Mailbox_sideL", (0.58, 0.06, 0.45), loc=(0.0, -0.43, 1.18), mat=m_blue, col=col_sd, bevel=0.018),
        create_mesh_box("SD_Mailbox_sideR", (0.58, 0.06, 0.45), loc=(0.0,  0.43, 1.18), mat=m_blue, col=col_sd, bevel=0.018),
        create_mesh_box("SD_Mailbox_frontLip", (0.06, 0.82, 0.14), loc=(-0.265, 0.0, 1.18), mat=m_blue, col=col_sd, bevel=0.018),
        create_mesh_box("SD_Mailbox_trimBand", (0.60, 0.92, 0.036), loc=(0.0, 0.0, 1.21), mat=m_trim, col=col_sd, bevel=0.008),
        create_mesh_box("SD_Mailbox_flag", (0.04, 0.085, 0.25), loc=(0.02, 0.48, 1.36), mat=m_flag, col=col_sd, bevel=0.010),
        create_mesh_cylinder("SD_Mailbox_hingeL", 0.022, 0.09, segments=8, loc=(0.27, -0.26, 1.62), rot=(math.radians(90), 0, 0), mat=m_brass, col=col_sd, pivot_bottom=False),
        create_mesh_cylinder("SD_Mailbox_hingeR", 0.022, 0.09, segments=8, loc=(0.27,  0.26, 1.62), rot=(math.radians(90), 0, 0), mat=m_brass, col=col_sd, pivot_bottom=False),
    ]:
        o.parent = grp

    lid_pivot = bpy.data.objects.new("SD_Mailbox_Hero_LidPivot", None)
    lid_pivot.location = (0.27, 0.0, 1.63)
    col_sd.objects.link(lid_pivot)
    lid_pivot.parent = grp
    create_mesh_box("SD_Mailbox_lidTop", (0.64, 0.96, 0.075), loc=(-0.28, 0.0, 0.0), mat=m_blue, col=col_sd, bevel=0.024).parent = lid_pivot
    create_mesh_box("SD_Mailbox_lidTrim", (0.66, 0.98, 0.025), loc=(-0.28, 0.0, 0.068), mat=m_trim, col=col_sd, bevel=0.008).parent = lid_pivot
    create_mesh_box("SD_Mailbox_lidFront", (0.055, 0.88, 0.28), loc=(-0.57, 0.0, -0.26), mat=m_blue, col=col_sd, bevel=0.018).parent = lid_pivot

    # Grounded radial contact shadow beneath mailbox post
    msh = create_mesh_box("SD_ContactShadow_Mailbox", (0.72, 0.72, 0.002), loc=(0.0, 0.0, 0.14), mat=m_sh, col=col_sd, bevel=0.0)
    msh.visible_shadow = False; msh.parent = grp
    return grp, lid_pivot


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
    ret_l = create_mesh_box("BankRetainL", (0.24, 80.0, 0.62), loc=(-2.62, -4.0, -0.22), mat=mat_ret, col=col_env, bevel=0.02)
    ret_r = create_mesh_box("BankRetainR", (0.24, 80.0, 0.62), loc=( 2.62, -4.0, -0.22), mat=mat_ret, col=col_env, bevel=0.02)

    bend_hill = create_displaced_terrain("HorizonCanalBend", 46.0, 22.0, subdiv=24, height_fn=lambda x, y: 0.45 + max(0.0, (y + 10.0) * 0.08) + math.sin(x * 0.25) * 0.25, mat=mat_grass, col=col_env)
    bend_hill.location = (1.5, -31.0, 0.0)

    # 2) LAYER 1 HERO PROPS: Solid Grounded Footbridges + Boat_Root + Hollow Open Mailbox + Neighbor GLB Mailboxes + ChildOf Parabola Parcel!
    b1_z_fn = _build_solid_arched_footbridge("FootbridgeMain", -0.8, col_hero)
    _build_solid_arched_footbridge("FootbridgeBack", -11.5, col_ctx)
    _build_solid_arched_footbridge("FootbridgeHorizon", -21.5, col_env)

    boat_grp = build_stylized_boat("Boat_Root", (0.0, boat_y_at(START_F), 0.04), 0.0, "#8C522E", "#F2E9D6", kind="whisper", col=col_hero)
    legacy_boat_children = list(boat_grp.children_recursive)
    for f in range(START_F, END_F + 1, 4):
        by = boat_y_at(f)
        boat_grp.location = (0.0, by, 0.04 + math.sin(f * 0.14) * 0.026)
        boat_grp.rotation_euler = (math.sin(f * 0.14) * 0.016, math.cos(f * 0.11) * 0.020, 0.0)
        boat_grp.keyframe_insert("location", frame=f)
        boat_grp.keyframe_insert("rotation_euler", frame=f)

    # Hero Hollow Open-Cavity Mailbox @ (2.45, 6.95) flanked by REAL GLB Mailboxes (`mailbox`)!
    hero_mbox_grp, hero_lid_pivot = _build_hollow_open_mailbox("WatersideMailbox_Hero", (2.45, 6.95, 0.26), col_hero)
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
    legacy_cottages = []
    for cname, cloc, crot, bhex, tcol in cottage_specs:
        legacy_cottages.append(_build_thatched_cottage(cname, cloc, crot, bhex, tcol))

    import_asset("greenhouse", loc=(-8.8, 4.0, 0.36), rot_z=math.radians(90), target_height_m=3.1, col=col_ctx, apply_cel_shade=True, ground_obj=bank_l, embed=0.02, name="DutchGreenhouse")
    import_asset("bicycle", loc=(-3.9, 0.85, 0.36), rot_z=math.radians(28), target_height_m=1.08, col=col_ctx, apply_cel_shade=True, ground_obj=bank_l, embed=0.01, name="DutchGLBBike_1")
    import_asset("bicycle", loc=( 3.9, -2.55, 0.36), rot_z=math.radians(-145), target_height_m=1.08, col=col_ctx, apply_cel_shade=True, ground_obj=bank_r, embed=0.01, name="DutchGLBBike_2")
    import_asset("bicycle", loc=(-3.8, 6.25, 0.36), rot_z=math.radians(15), target_height_m=1.08, col=col_ctx, apply_cel_shade=True, ground_obj=bank_l, embed=0.01, name="DutchGLBBike_3")
    import_asset("bench", loc=(-3.85, -3.2, 0.36), rot_z=math.radians(90), target_height_m=0.86, col=col_ctx, apply_cel_shade=True, ground_obj=bank_l, embed=0.01, name="CanalBenchL")
    import_asset("bench", loc=( 4.05,  2.6, 0.36), rot_z=math.radians(-90), target_height_m=0.86, col=col_ctx, apply_cel_shade=True, ground_obj=bank_r, embed=0.01, name="CanalBenchR")

    tree_rng = random.Random(402)
    canal_tree_keys = ["twisted_tree", "twisted_tree_2", "twisted_tree_3", "tree_2", "tree_3", "tree_4"]
    tree_locs = [
        (-4.2, -13.5, 6.0, bank_l, col_ctx), (4.4, -8.5, 6.2, bank_r, col_ctx), (-4.4, -4.6, 5.8, bank_l, col_ctx),
        ( 4.5,   0.6, 6.0, bank_r, col_ctx), (-4.3,  4.8, 5.9, bank_l, col_ctx), (4.6, 10.2, 6.2, bank_r, col_ctx),
        (-3.2, -23.5, 7.2, bend_hill, col_env), (3.8, -24.0, 7.5, bend_hill, col_env), (-0.4, -28.5, 8.0, bend_hill, col_env),
        (-7.8, -25.0, 7.6, bend_hill, col_env), (7.5, -26.0, 7.4, bend_hill, col_env),
    ]
    legacy_trees = []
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
        legacy_trees.append(tr)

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
    old_ducks = []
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
        old_ducks.append(duck)

    legacy_reeds = []
    legacy_reeds.extend(scatter_asset_instances(
        ["tall_grass", "fern", "clover"], bank_l,
        cluster_centers=[(-3.0, -8.5), (-3.0, -3.5), (-3.0, -0.8), (-3.0, 2.5), (-3.0, 7.5)],
        per_cluster=5, cluster_radius=0.85, scale_range=(0.85, 1.15), target_height_m=0.52,
        col=col_clut, apply_cel_shade=True, seed=44, embed=0.03, name_prefix="CanalReedL",
    ) or [])
    legacy_reeds.extend(scatter_asset_instances(
        ["tall_grass", "fern", "clover"], bank_r,
        cluster_centers=[(3.0, -7.5), (3.0, -2.0), (3.0, -0.8), (3.0, 3.5), (3.0, 6.9), (3.0, 9.8)],
        per_cluster=5, cluster_radius=0.85, scale_range=(0.85, 1.15), target_height_m=0.52,
        col=col_clut, apply_cel_shade=True, seed=45, embed=0.03, name_prefix="CanalReedR",
    ) or [])
    scatter_asset_instances(
        ["pebble_round", "pebble_round_2"], bank_l,
        cluster_centers=[(-3.5, -0.8), (-3.4, 4.5)],
        per_cluster=5, cluster_radius=0.90, scale_range=(0.85, 1.15), target_height_m=0.08,
        col=col_clut, apply_cel_shade=True, seed=46, embed=0.01, name_prefix="CanalCobbleL",
    )

    # ========================================================================
    # SD_GIETHOORN TECHNICAL ARTIST UPGRADE PASS (100% REVERSIBLE, ZERO TIMING CHANGE!)
    # ========================================================================
    if enable_sd_upgrade:
        col_sd = ensure_collection("SD_Giethoorn")

        # --- 0. EEVEE NEXT FAST SHADOWS & GTAO (OPTIMIZED FOR CPU LLVMPIPE — ZERO 10-MIN/FRAME BOTTLENECK!) ---
        scene.render.filter_size = 1.0
        ee = scene.eevee
        ee.use_shadows = True
        ee.use_soft_shadows = True
        ee.shadow_resolution_scale = 0.75
        ee.shadow_ray_count = 1
        ee.shadow_step_count = 4
        ee.use_gtao = True
        ee.gtao_distance = 1.05
        ee.gtao_quality = 0.30
        ee.use_raytracing = False

        # --- 1. TUGAS 1: FRESNEL REFLECTIVE + EDGE-TRANSPARENT WATER & SUBMERGED CANAL BED ---
        sd_water_mat = _make_sd_giethoorn_water_material("SD_GiethoornCanalWaterMat")
        sd_bed_mat = make_toon_material("SD_CanalBedSandMat", "#4E4535", tex_type="stone", tex_scale=3.2, tex_contrast=0.18, shadow_factor=0.30, roughness=0.92)
        sd_wet_wood = _make_sd_wet_boat_wood_material("SD_BoatWetWoodMat", "#8E542E", "#462412")
        sd_deck_wood = _make_sd_wet_boat_wood_material("SD_BoatDeckTeakMat", "#764B2C", "#4A2A16")
        sd_ret_wood = _make_sd_wet_boat_wood_material("SD_CanalRetainWetWoodMat", "#64422A", "#2F1B10")
        sd_cream_trim = make_toon_material("SD_BoatCreamTrimMat", "#EDE4D0", tex_type="wood", tex_scale=2.4, shadow_factor=0.38, roughness=0.48)
        sd_navy_cush = make_toon_material("SD_BoatNavyCushionMat", "#25456A", tex_type="fabric", tex_scale=4.5, shadow_factor=0.30, roughness=0.82)
        sd_motor_mat = make_toon_material("SD_WhisperMotorMat", "#24A6C4", tex_type="metal", highlight_boost=0.32, roughness=0.34)
        sd_brass_mat = make_toon_material("SD_DutchBrassMat", "#D8A83C", tex_type="metal", highlight_boost=0.34, roughness=0.30)
        sd_rope_mat = make_toon_material("SD_HempMoorRopeMat", "#C8B084", tex_type="reed", tex_scale=4.0, shadow_factor=0.34, roughness=0.88)
        sd_blue_mbox = _make_sd_blue_mailbox_material("SD_DutchBlueMailboxMat", "#235A9C", "#183F70", "#8BA8C6")
        sd_mbox_in = make_toon_material("SD_MailboxInteriorMat", "#2E241C", tex_type="wood", tex_scale=3.0, roughness=0.85)
        sd_flag_orange = make_toon_material("SD_MailboxOrangeFlagMat", "#E86214", tex_type="metal", roughness=0.36)
        sd_contact_mat = _make_sd_radial_decal_material("SD_GiethoornContactShadowMat", "#121820", max_alpha=0.48, ring_mode=False)
        sd_wake_mat = _make_sd_radial_decal_material("SD_WaterRippleWakeMat", "#E6F8FF", max_alpha=0.38, ring_mode=True)

        canal.data.materials.clear(); canal.data.materials.append(sd_water_mat)
        ret_l.data.materials.clear(); ret_l.data.materials.append(sd_ret_wood)
        ret_r.data.materials.clear(); ret_r.data.materials.append(sd_ret_wood)
        # Real submerged canal bed beneath water so edge transparency shows depth!
        bed = create_mesh_box("SD_CanalBed", (6.2, 82.0, 0.16), loc=(0.0, -4.0, -0.68), mat=sd_bed_mat, col=col_sd, bevel=0.0)
        bed.visible_shadow = False

        # --- 2. TUGAS 2: WET-WOOD WHISPER BOAT (`SD_Boat_*` ON `Boat_Root` — ZERO LEG/BENCH CLIPPING!) ---
        for old_bc in legacy_boat_children:
            _hide_reversible(old_bc)
        _build_sd_wet_whisper_boat(
            boat_grp,
            {
                "hull": sd_wet_wood, "deck": sd_deck_wood, "trim": sd_cream_trim, "cush": sd_navy_cush,
                "motor": sd_motor_mat, "brass": sd_brass_mat, "rope": sd_rope_mat, "wake": sd_wake_mat, "shadow": sd_contact_mat,
            },
            col_sd,
        )

        # --- 3. TUGAS 4: BEVELED ROYAL-BLUE WEATHERED HERO MAILBOX (`SD_Mailbox_Hero`, IDENTICAL LID TIMING!) ---
        _hide_reversible(hero_mbox_grp)
        _, sd_lid_pivot = _build_sd_blue_mailbox(
            (2.45, 6.95, 0.26),
            {
                "blue": sd_blue_mbox, "post": sd_ret_wood, "interior": sd_mbox_in,
                "trim": sd_cream_trim, "flag": sd_flag_orange, "brass": sd_brass_mat, "shadow": sd_contact_mat,
            },
            col_sd,
        )
        sd_lid_pivot.rotation_euler = (0.0, 0.0, 0.0)
        sd_lid_pivot.keyframe_insert("rotation_euler", frame=1466)
        sd_lid_pivot.rotation_euler = (0.0, math.radians(114.0), 0.0)
        sd_lid_pivot.keyframe_insert("rotation_euler", frame=1478)
        sd_lid_pivot.keyframe_insert("rotation_euler", frame=END_F)

        # --- 4. TUGAS 3: WELL-SPACED ORGANIC DUCKS (`SD_CanalDuck_0..2` — ZERO OVERLAP/STACKING + RIPPLES!) ---
        for od in old_ducks:
            _hide_reversible(od)

        # Spaced generously (>= 0.85m apart from each other, >= 0.65m clear of boat hull & banks!)
        duck_specs = [
            ( 1.65, 3.05, 0.94),  # Mother duck leading right channel ahead of boat
            ( 1.94, 2.15, 0.60),  # Duckling 1 trailing right-aft (0.94m behind mother!)
            ( 1.48, 1.20, 0.56),  # Duckling 2 trailing cleanly (1.05m behind duckling 1, >0.60m from boat!)
        ]
        for di, (dx, d_off, sc) in enumerate(duck_specs):
            duck, old_rip = build_organic_duck(f"SD_CanalDuck_{di}", (dx, boat_y_at(START_F) + d_off, 0.015), sc, col_sd)
            _hide_reversible(old_rip)
            # Soft feathered translucent ripple ring around each duck!
            d_rip = create_mesh_box(f"SD_DuckRipple_{di}", (0.92, 0.92, 0.002), loc=(0.0, -0.02, 0.005), mat=sd_wake_mat, col=col_sd, bevel=0.0)
            d_rip.visible_shadow = False; d_rip.parent = duck
            for f in range(START_F, END_F + 1, 8):
                by = boat_y_at(f)
                duck.location = (dx + math.sin(f * 0.09 + di * 1.4) * 0.08, by + d_off, 0.015 + math.sin(f * 0.24 + di) * 0.014)
                duck.rotation_euler = (0.0, 0.0, math.sin(f * 0.08 + di) * 0.10)
                duck.keyframe_insert("location", frame=f)
                duck.keyframe_insert("rotation_euler", frame=f)
                rp = 0.88 + 0.28 * ((f * 0.045 + di * 0.33) % 1.0)
                d_rip.scale = (rp, rp, 1.0)
                d_rip.keyframe_insert("scale", frame=f)

        # --- 5. TUGAS 3: SET DRESSING (`SD_Giethoorn`) — LILY PADS, FALLEN LEAVES, CLOTHESLINE, POTS, MOORING, BRIDGE LAMPS! ---
        sd_lily_mat = make_toon_material("SD_LilyPadGreenMat", "#2E7438", tex_type="foliage", tex_scale=4.5, shadow_factor=0.30, roughness=0.58)
        sd_lotus_p = make_toon_material("SD_LotusPinkMat", "#F098B4", tex_type="painted", highlight_boost=0.24, roughness=0.52)
        sd_lotus_w = make_toon_material("SD_LotusCreamMat", "#FBF2DC", tex_type="painted", highlight_boost=0.24, roughness=0.52)
        sd_leaf_mats = [
            make_toon_material("SD_FallenLeafGold",   "#D8962C", tex_type="painted", roughness=0.68),
            make_toon_material("SD_FallenLeafRusset", "#B45628", tex_type="painted", roughness=0.70),
            make_toon_material("SD_FallenLeafOchre",  "#C87C32", tex_type="painted", roughness=0.68),
        ]
        sd_bridge_lamp_glow = make_toon_material("SD_BridgeLanternGlowMat", "#FFE498", emit_strength=1.65)
        sd_iron_dark = make_toon_material("SD_BridgeIronMat", "#262B34", tex_type="metal", roughness=0.40)

        # 5A) Floating Water-Lily Pads & Lotus Blooms along BOTH canal edges (|x| in 1.82..2.42 -> 100% clear of boat & ducks!)
        l_rng = random.Random(447)
        lily_clusters = [
            (-2.12, -3.2), (-2.18, 0.8), (-2.08, 2.2), (-2.15, 3.6), (-2.10, 6.2), (-2.16, 8.2),
            ( 2.15, -2.6), ( 2.12, 0.4), ( 2.18, 2.6), ( 2.14, 4.4), ( 2.16, 8.8),
        ]
        for ci, (cx, cy) in enumerate(lily_clusters):
            for pi in range(3):
                px = cx + l_rng.uniform(-0.24, 0.24)
                py = cy + l_rng.uniform(-0.38, 0.38)
                pr = l_rng.uniform(0.14, 0.24)
                pad = create_mesh_cylinder(f"SD_LilyPad_{ci}_{pi}", pr, 0.014, segments=12, loc=(px, py, 0.006), rot=(0, 0, l_rng.uniform(0, math.tau)), mat=sd_lily_mat, col=col_sd)
                pad.visible_shadow = False
                if pi == 0:
                    bl = create_mesh_ellipsoid(f"SD_LotusBloom_{ci}", (0.075, 0.075, 0.055), subdiv=1, loc=(px, py, 0.036), mat=sd_lotus_p if ci % 2 == 0 else sd_lotus_w, col=col_sd)
                    bl.visible_shadow = False

        # 5B) Item 6e — Grouped Autumn Fallen Leaves on canal water edges & banks (replaces uniform scatter!)
        # (Built below via build_sd_grouped_fallen_leaves after raycast helper is ready)

        # 5C) Wooden Mooring Bollards & Draped/Coiled Hemp Mooring Ropes along both canal retaining walls (`x = +/-2.58`)
        for mi, (mx, my) in enumerate([(-2.58, -2.1), (-2.58, 1.4), (-2.58, 3.8), (-2.58, 7.2), (2.58, -1.9), (2.58, 1.8), (2.58, 4.2), (2.58, 8.9)]):
            create_mesh_cylinder(f"SD_MooringPost_{mi}", 0.082, 0.72, segments=10, loc=(mx, my, 0.05), mat=sd_ret_wood, col=col_sd)
            create_mesh_cylinder(f"SD_MooringPostCap_{mi}", 0.088, 0.05, segments=10, loc=(mx, my, 0.74), mat=sd_brass_mat, col=col_sd)
            bpy.ops.mesh.primitive_torus_add(major_radius=0.105, minor_radius=0.020, location=(mx, my, 0.56))
            mr = bpy.context.active_object; mr.name = f"SD_MooringCoil_{mi}"; mr.data.materials.append(sd_rope_mat)
            bpy.context.scene.collection.objects.unlink(mr); col_sd.objects.link(mr)
            if mi in (1, 5):
                # Short draped mooring line connecting pair of riverside posts along retaining wall!
                _build_catenary_line(f"SD_MooringRope_{mi}", (mx, my, 0.56), (mx, my + 2.4, 0.56), 0.22, 0.015, sd_rope_mat, col_sd)

        # 5D) Charming Dutch Garden Clothesline on Left Bank (`x = -4.95, y = 1.6..4.8` -> clear of canal & parcel arc!)
        cl_p0, cl_p1 = (-4.95, 1.60, 2.05), (-4.95, 4.80, 2.05)
        for pi, (px, py, pz) in enumerate([cl_p0, cl_p1]):
            create_mesh_cylinder(f"SD_ClothesPost_{pi}", 0.055, 2.00, segments=8, loc=(px, py, 0.34), mat=sd_ret_wood, col=col_sd)
            create_mesh_box(f"SD_ClothesCross_{pi}", (0.48, 0.07, 0.07), loc=(px, py, pz), mat=sd_ret_wood, col=col_sd, bevel=0.01)
        _build_catenary_line("SD_ClothesCord", cl_p0, cl_p1, 0.16, 0.008, sd_rope_mat, col_sd)
        cl_cols = ["#F2EFE6", "#7AAAD4", "#E6A6B4", "#F4D478", "#8AB896"]
        for gi in range(5):
            u = (gi + 0.5) / 5.0
            gy = 1.60 + u * 3.20
            gz = 2.05 - 0.16 * 4.0 * u * (1.0 - u) - 0.30
            cm = make_toon_material(f"SD_LaundryCloth_{gi}", cl_cols[gi], tex_type="fabric", tex_scale=5.0, roughness=0.88)
            cloth = create_mesh_box(f"SD_LaundryItem_{gi}", (0.025, 0.42, 0.52), loc=(-4.95, gy, gz), mat=cm, col=col_sd, bevel=0.008, pivot_bottom=False)
            for f in range(START_F, END_F + 1, 16):
                cloth.rotation_euler = (0.0, math.sin(f * 0.20 + gi) * 0.16, 0.0)
                cloth.keyframe_insert("rotation_euler", frame=f)

        # 5E) Waterside Flower Pots (tracked `flower_pot` & `flower_pot_2` GLBs!), Benches & Parked Bicycles along Canal Edges!
        for pi, (px, py, b_obj, pkey) in enumerate([
            (-2.98,  0.45, bank_l, "flower_pot"),
            (-2.98,  2.85, bank_l, "flower_pot_2"),
            ( 2.98,  0.55, bank_r, "flower_pot_2"),
            ( 2.98,  3.45, bank_r, "flower_pot"),
            (-3.05,  5.60, bank_l, "flower_pot"),
            ( 3.05,  9.20, bank_r, "flower_pot_2"),
        ]):
            import_asset(pkey, loc=(px, py, 0.36), rot_z=pi * 0.8, target_height_m=0.62, col=col_sd, apply_cel_shade=True, ground_obj=b_obj, embed=0.01, name=f"SD_BankFlowerPot_{pi}")

        # Additional foreground parked Dutch bicycle & waterside bench (tracked GLBs, clear of parcel arc!)
        import_asset("bicycle", loc=(3.65, 3.95, 0.36), rot_z=math.radians(-115), target_height_m=1.08, col=col_sd, apply_cel_shade=True, ground_obj=bank_r, embed=0.01, name="SD_ParkedBike_R")
        import_asset("bench", loc=(-3.55, 4.10, 0.36), rot_z=math.radians(90), target_height_m=0.86, col=col_sd, apply_cel_shade=True, ground_obj=bank_l, embed=0.01, name="SD_CanalBench_L2")

        # 5F) Miniature Warm Lanterns Mounted Atop FootbridgeMain Outer Newel Posts (100% clear of bridge walker!)
        for bi, (bx, bsy) in enumerate([(-4.2, 0.78), (4.2, 0.78), (-1.8, 0.78), (1.8, 0.78)]):
            bz_top = b1_z_fn(bx) + (1.14 if abs(bx) > 3.5 else 1.03)
            by = -0.8 + bsy
            create_mesh_cylinder(f"SD_BridgeLampBase_{bi}", 0.068, 0.05, segments=8, loc=(bx, by, bz_top), mat=sd_iron_dark, col=col_sd)
            lg = create_mesh_box(f"SD_BridgeLampGlass_{bi}", (0.14, 0.14, 0.20), loc=(bx, by, bz_top + 0.05), mat=sd_bridge_lamp_glow, col=col_sd, bevel=0.018)
            lg.visible_shadow = False
            create_mesh_cylinder(f"SD_BridgeLampCap_{bi}", 0.13, 0.09, segments=6, loc=(bx, by, bz_top + 0.25), mat=sd_iron_dark, col=col_sd, radius_top=0.02)
            # Soft warm reflection point light (use_shadow=False: avoids 24 cube shadow maps/sample on CPU LLVMpipe!)
            bl_d = bpy.data.lights.new(f"SD_BridgeLampLight_{bi}", type="POINT")
            bl_d.energy = 18.0; bl_d.color = (1.0, 0.80, 0.44); bl_d.shadow_soft_size = 0.12; bl_d.use_shadow = False
            bl_o = bpy.data.objects.new(f"SD_BridgeLampLight_{bi}", bl_d)
            bl_o.location = (bx, by, bz_top + 0.16)
            col_sd.objects.link(bl_o)

    # 5) THIN GREASE PENCIL LINE ART
    setup_grease_pencil_line_art(scene, col_hero, col_ctx, hero_thickness=3, ctx_thickness=1)

    # 6) CONTINUOUS BOAT-LOCKED 3D CAMERA RIG (UNCHANGED!)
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

    # Precompute exact surface raycast heights for bridge walker & bank NPC in SD mode (<= 0.005m grounding!)
    bpy.context.view_layer.update()
    _dg_g = bpy.context.evaluated_depsgraph_get()
    _bridge_planks = [o for o in scene.objects if o.name.startswith("FootbridgeMain_plank_")]

    def _raycast_z(objs, x, y, fallback_z):
        best_z = None
        for ob in objs:
            eo = ob.evaluated_get(_dg_g)
            inv = eo.matrix_world.inverted()
            hit, loc, _, _ = eo.ray_cast(inv @ Vector((x, y, 6.0)), (inv.to_3x3() @ Vector((0, 0, -1))).normalized())
            if hit:
                wz = (eo.matrix_world @ loc).z
                if best_z is None or wz > best_z:
                    best_z = wz
        return best_z if best_z is not None else fallback_z

    _nl2_xy = (-4.20, 3.15) if enable_sd_upgrade else (-3.65, 2.25)
    _nl2_z = _raycast_z([bank_l], _nl2_xy[0], _nl2_xy[1], 0.36) if enable_sd_upgrade else 0.36

    def dutch_bridge_state(f: int):
        u = (f - START_F) / max(1.0, float(END_F - START_F))
        nx = -2.6 + u * 5.2
        bz = _raycast_z(_bridge_planks, nx, -0.8, b1_z_fn(nx) + 0.16) if enable_sd_upgrade else (b1_z_fn(nx) + 0.16)
        return {"pos": (nx, -0.8, bz), "facing_yaw": 90.0, "animation": "walk", "eyes": "happy"}

    def dutch_bank_state(f: int):
        return {"pos": (_nl2_xy[0], _nl2_xy[1], _nl2_z), "facing_yaw": 105.0, "animation": "idle", "eyes": "happy"}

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

    # --- 6. ITEMS 6–10 SD_GIETHOORN UPGRADES (100% REVERSIBLE, ZERO TIMING/CAMERA/ARC CHANGE!) ---
    if enable_sd_upgrade:
        from sd_giethoorn_assets import (
            build_sd_autumn_trees,
            build_sd_grouped_fallen_leaves,
            build_sd_riverbank_grass,
            build_sd_giethoorn_cottages,
            build_sd_anouk_hand_parcel,
        )

        # Hide legacy trees, riverbank grass cards, flat cottages & floating parcel reversibly
        for obj in legacy_trees:
            _hide_reversible(obj)
        for obj in legacy_reeds:
            _hide_reversible(obj)
        # Also catch any CanalReedL/R objects by name in case scatter_asset_instances returned None
        for obj in list(scene.objects):
            if obj.name.startswith(("CanalReedL", "CanalReedR")):
                _hide_reversible(obj)
        for obj in legacy_cottages:
            _hide_reversible(obj)
        _hide_reversible(parcel_grp)

        # Item 6: Organic Multi-Cluster Autumn Trees + Grouped Fallen Leaves
        sd_tree_specs = [
            (-3.80, -14.2, 5.8, bank_l, 1.02),
            ( 4.05,  -9.8, 6.0, bank_r, 1.02),
            (-3.85,  -5.0, 5.7, bank_l, 0.98),
            ( 3.55,   1.45, 5.7, bank_r, 0.86),
            (-3.55,   4.10, 5.8, bank_l, 0.88),
            ( 3.55,   9.80, 6.0, bank_r, 0.86),
            (-3.40, -24.2, 7.0, bend_hill, 1.12),
            ( 3.90, -24.5, 7.2, bend_hill, 1.12),
            (-0.40, -29.2, 7.6, bend_hill, 1.22),
            (-8.00, -25.5, 7.4, bend_hill, 1.18),
            ( 7.80, -26.2, 7.2, bend_hill, 1.18),
        ]
        build_sd_autumn_trees(col_sd, sd_tree_specs, _raycast_z, START_F, END_F)
        build_sd_grouped_fallen_leaves(col_sd, bank_l, bank_r, _raycast_z)

        # Item 7: Two-Sided Riverbank Grass Clusters (zero black sides, zero inverted hull!)
        build_sd_riverbank_grass(col_sd, bank_l, bank_r, _raycast_z)

        # Items 8 & 9: Layered Thatched Roofs + Varied Volumetric Dutch Brick Cottages
        build_sd_giethoorn_cottages(col_sd, cottage_specs)

        # Item 10: Parcel Attached to Anouk's 3D Hand Bone (`SD_Anouk_HandRig` / `Hand_R_Grip`)
        build_sd_anouk_hand_parcel(
            scene, col_sd, char_map["anouk"][0], boat_grp,
            CAMERA_KEYFRAMES, anouk_state, boat_y_at,
            START_F, END_F, release_f=1478, land_f=1510, hide_f=1512,
        )

    return scene, char_map
