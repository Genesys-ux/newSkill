"""
signage_presets.py — Shared High-Contrast 3D Stylized Signage System (Blender 4.2 EEVEE Next)
Single unified OFL display font across the entire project: Lilita One (`assets/fonts/LilitaOne-Regular.ttf`).

Implements every studio typography rule (Butir 8a–8h):
  - Single OFL rounded-bold display font (Lilita One) — zero mixed fonts!
  - True 3D `Text -> Mesh` conversion (extrude 0.016m + smooth bevel) catching real EEVEE highlights
  - Warm cream-yellow vertical gradient fill + thick dark outline mesh + soft drop shadow (WCAG contrast > 10:1!)
  - Framed beveled timber/metal board with distinct roughness per surface (frame vs board vs glossy 3D text)
  - Subtle controlled text emission (0.22) for cold-weather readability without bloom blowout
  - Pop-in animation strictly within existing time window: scale 0 -> 1.15 -> 1.0 (~9 frames) + smooth fade-in
  - Prepared presets for Diomede ("SENIN 09:00", "SELASA 09:00"), Coober ("OPAL CAFE"), and Outro ("FAKTA GILA DUNIA!")
"""

from __future__ import annotations

import math
import os
import bpy
from mathutils import Vector

from style_engine import (
    _hex_to_rgba,
    create_mesh_box,
    create_mesh_cylinder,
    set_visibility_window,
)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROJECT_FONT_PATH = os.path.join(ROOT, "assets", "fonts", "LilitaOne-Regular.ttf")

# Unified Project Signage Presets (Applied ONE LOCATION AT A TIME per schedule!)
SIGNAGE_PRESETS = {
    "diomede_senin": {
        "text": "SENIN\n09:00",
        "text_top_hex": "#FFF6C2",      # Warm sunlit cream-yellow top
        "text_bot_hex": "#F2B622",      # Rich golden honey bottom
        "outline_hex": "#0B1628",       # Deep Arctic navy thick outline (contrast > 11:1)
        "board_hex": "#132948",         # Deep slate-navy enameled board (contrast > 10:1)
        "frame_hex": "#6E4B32",         # Warm weathered timber bevel frame
        "rivet_hex": "#D8A642",         # Brushed brass corner studs
        "board_roughness": 0.62,
        "frame_roughness": 0.78,
        "text_roughness": 0.24,
        "text_emit": 0.22,
    },
    "diomede_selasa": {
        "text": "SELASA\n09:00",
        "text_top_hex": "#FFF6C2",
        "text_bot_hex": "#F2B622",
        "outline_hex": "#1A0D1E",       # Deep dark plum-navy outline
        "board_hex": "#3B182E",         # Deep plum-slate board (contrast > 10:1)
        "frame_hex": "#5E483C",         # Aged timber-iron frame
        "rivet_hex": "#58DDF0",         # Cool frost-cyan corner accents
        "board_roughness": 0.62,
        "frame_roughness": 0.76,
        "text_roughness": 0.24,
        "text_emit": 0.22,
    },
    # Prepared preset for Location 2 (Coober Bar) — DO NOT apply until Coober's turn!
    "coober_opal_cafe": {
        "text": "OPAL CAFE",
        "text_top_hex": "#FFF5BA",
        "text_bot_hex": "#F5A623",
        "outline_hex": "#221108",       # Deep espresso outline
        "board_hex": "#2F1B12",         # Warm ironstone timber board
        "frame_hex": "#B56A36",         # Brushed copper/outback metal frame
        "rivet_hex": "#E2B24E",
        "board_roughness": 0.66,
        "frame_roughness": 0.36,
        "text_roughness": 0.22,
        "text_emit": 0.28,
    },
    # Prepared preset for Location 6 (Outro) — DO NOT apply until Outro's turn!
    "outro_fakta_gila": {
        "text": "FAKTA GILA\nDUNIA!",
        "text_top_hex": "#FFF8C8",
        "text_bot_hex": "#FFBA26",
        "outline_hex": "#0B1428",
        "board_hex": "#152344",
        "frame_hex": "#D89D28",         # Warm satin gold beveled frame
        "rivet_hex": "#FFF0B0",
        "board_roughness": 0.56,
        "frame_roughness": 0.32,
        "text_roughness": 0.22,
        "text_emit": 0.24,
    },
}


def load_project_font():
    """Load the single project-wide OFL rounded-bold font (Lilita One)."""
    abs_path = os.path.abspath(PROJECT_FONT_PATH)
    if not os.path.exists(abs_path):
        raise FileNotFoundError(f"Project OFL font missing: {abs_path}")
    for fnt in bpy.data.fonts:
        if os.path.abspath(bpy.path.abspath(fnt.filepath)) == abs_path:
            return fnt
    return bpy.data.fonts.load(abs_path, check_existing=True)


def _convert_font_curve_to_mesh(name: str, curve_data, col) -> bpy.types.Object:
    """Convert a Blender FONT curve reliably into a clean real 3D MESH object (Text -> Mesh)."""
    tmp_obj = bpy.data.objects.new(f"_tmp_{name}", curve_data)
    col.objects.link(tmp_obj)
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    eo = tmp_obj.evaluated_get(dg)
    mesh = bpy.data.meshes.new_from_object(eo, preserve_all_data_layers=True, depsgraph=dg)
    mesh.name = f"{name}_Mesh"
    # Clean smooth shading on curved bevels while crisp flat caps stay sharp
    for poly in mesh.polygons:
        poly.use_smooth = True
    col.objects.unlink(tmp_obj)
    bpy.data.objects.remove(tmp_obj)
    bpy.data.curves.remove(curve_data)

    mobj = bpy.data.objects.new(name, mesh)
    col.objects.link(mobj)
    return mobj


def _make_sign_text_gradient_material(
    name: str,
    top_hex: str,
    bot_hex: str,
    roughness: float = 0.24,
    emit_strength: float = 0.22,
):
    """
    3D Text Material:
      - Smooth vertical top->bottom warm cream-yellow gradient (Generated Y in font-local -> world Z!)
      - Principled BSDF with glossy bevel catchlight + subtle low emission (readable, zero bloom)
      - Dithered alpha Value node for clean pop-in fade (100% depth-tested opaque once settled!)
    """
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    mat.surface_render_method = "DITHERED"
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    # Font mesh lies in XY plane rotated +90 deg X -> local Y is vertical UP!
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])

    grad = nt.nodes.new("ShaderNodeValToRGB")
    grad.color_ramp.interpolation = "LINEAR"
    grad.color_ramp.elements[0].position = 0.08
    grad.color_ramp.elements[0].color = _hex_to_rgba(bot_hex)
    grad.color_ramp.elements[1].position = 0.92
    grad.color_ramp.elements[1].color = _hex_to_rgba(top_hex)
    nt.links.new(sep.outputs["Y"], grad.inputs["Fac"])

    fade_val = nt.nodes.new("ShaderNodeValue")
    fade_val.name = "FadeAlpha"
    fade_val.outputs[0].default_value = 1.0

    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Specular IOR Level"].default_value = 0.65
    bsdf.inputs["Coat Weight"].default_value = 0.25
    bsdf.inputs["Coat Roughness"].default_value = 0.14
    bsdf.inputs["Emission Strength"].default_value = emit_strength
    nt.links.new(grad.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(grad.outputs["Color"], bsdf.inputs["Emission Color"])
    nt.links.new(fade_val.outputs[0], bsdf.inputs["Alpha"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat, fade_val


def _make_sign_solid_material(
    name: str,
    base_hex: str,
    roughness: float = 0.60,
    metallic: float = 0.0,
    bump_strength: float = 0.08,
    emit_strength: float = 0.04,
    tex_scale: float = 4.5,
    edge_wear_hex: str | None = None,
    alpha_mult: float = 1.0,
    render_method: str = "DITHERED",
):
    """PBR Stylized-Toon board/frame/outline/shadow material with distinct roughness, subtle micro bump & fade support."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    mat.surface_render_method = render_method
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    tc = nt.nodes.new("ShaderNodeTexCoord")

    n_mac = nt.nodes.new("ShaderNodeTexNoise")
    n_mac.inputs["Scale"].default_value = tex_scale
    n_mac.inputs["Detail"].default_value = 3.5
    nt.links.new(tc.outputs["Object"], n_mac.inputs["Vector"])

    n_mic = nt.nodes.new("ShaderNodeTexNoise")
    n_mic.inputs["Scale"].default_value = tex_scale * 4.2
    n_mic.inputs["Detail"].default_value = 2.5
    nt.links.new(tc.outputs["Object"], n_mic.inputs["Vector"])

    var_r = nt.nodes.new("ShaderNodeValToRGB")
    var_r.color_ramp.elements[0].position = 0.25
    var_r.color_ramp.elements[0].color = (0.86, 0.86, 0.88, 1.0)
    var_r.color_ramp.elements[1].position = 0.78
    var_r.color_ramp.elements[1].color = (1.10, 1.09, 1.06, 1.0)
    nt.links.new(n_mac.outputs["Fac"], var_r.inputs["Fac"])

    mix_col = nt.nodes.new("ShaderNodeMix")
    mix_col.data_type = "RGBA"
    mix_col.blend_type = "MULTIPLY"
    mix_col.inputs["Factor"].default_value = 0.45
    mix_col.inputs[6].default_value = _hex_to_rgba(base_hex)
    nt.links.new(var_r.outputs["Color"], mix_col.inputs[7])
    col_out = mix_col.outputs[2]

    if edge_wear_hex:
        geom = nt.nodes.new("ShaderNodeNewGeometry")
        pt_r = nt.nodes.new("ShaderNodeValToRGB")
        pt_r.color_ramp.elements[0].position = 0.51; pt_r.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
        pt_r.color_ramp.elements[1].position = 0.62; pt_r.color_ramp.elements[1].color = (0.28, 0.28, 0.28, 1.0)
        nt.links.new(geom.outputs["Pointiness"], pt_r.inputs["Fac"])
        mix_ew = nt.nodes.new("ShaderNodeMix"); mix_ew.data_type = "RGBA"; mix_ew.blend_type = "SCREEN"
        mix_ew.inputs[7].default_value = _hex_to_rgba(edge_wear_hex)
        nt.links.new(pt_r.outputs["Color"], mix_ew.inputs["Factor"])
        nt.links.new(col_out, mix_ew.inputs[6])
        col_out = mix_ew.outputs[2]

    # AO contact shadow inside frame bevel & behind 3D letters
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 8; ao.inputs["Distance"].default_value = 0.45
    ao_r = nt.nodes.new("ShaderNodeValToRGB")
    ao_r.color_ramp.elements[0].position = 0.15; ao_r.color_ramp.elements[0].color = (0.35, 0.38, 0.52, 1.0)
    ao_r.color_ramp.elements[1].position = 0.88; ao_r.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(ao.outputs["AO"], ao_r.inputs["Fac"])
    mix_ao = nt.nodes.new("ShaderNodeMix"); mix_ao.data_type = "RGBA"; mix_ao.blend_type = "MULTIPLY"; mix_ao.inputs["Factor"].default_value = 0.42
    nt.links.new(col_out, mix_ao.inputs[6]); nt.links.new(ao_r.outputs["Color"], mix_ao.inputs[7])

    # Roughness variation around target roughness
    r_lo = max(0.08, roughness - 0.10)
    r_hi = min(0.95, roughness + 0.10)
    rr = nt.nodes.new("ShaderNodeValToRGB")
    rr.color_ramp.elements[0].position = 0.25; rr.color_ramp.elements[0].color = (r_lo, r_lo, r_lo, 1.0)
    rr.color_ramp.elements[1].position = 0.78; rr.color_ramp.elements[1].color = (r_hi, r_hi, r_hi, 1.0)
    nt.links.new(n_mac.outputs["Fac"], rr.inputs["Fac"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = bump_strength
    bump.inputs["Distance"].default_value = 0.015
    nt.links.new(n_mic.outputs["Fac"], bump.inputs["Height"])

    fade_val = nt.nodes.new("ShaderNodeValue")
    fade_val.name = "FadeAlpha"
    fade_val.outputs[0].default_value = 1.0

    alpha_mul = nt.nodes.new("ShaderNodeMath")
    alpha_mul.operation = "MULTIPLY"
    alpha_mul.inputs[1].default_value = alpha_mult
    nt.links.new(fade_val.outputs[0], alpha_mul.inputs[0])

    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Specular IOR Level"].default_value = 0.48
    bsdf.inputs["Emission Strength"].default_value = emit_strength
    nt.links.new(mix_ao.outputs[2], bsdf.inputs["Base Color"])
    nt.links.new(mix_ao.outputs[2], bsdf.inputs["Emission Color"])
    nt.links.new(rr.outputs["Color"], bsdf.inputs["Roughness"])
    if bump_strength > 0.0:
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(alpha_mul.outputs["Value"], bsdf.inputs["Alpha"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat, fade_val


def build_sd_3d_sign(
    name: str,
    preset_key: str,
    loc: tuple[float, float, float],
    col,
    scale: float = 1.0,
    rot_euler: tuple[float, float, float] = (0.0, 0.0, 0.0),
    font_size: float = 0.42,
    text_override: str | None = None,
):
    """
    Build a complete 3D framed signage assembly with prefix `SD_` inside `col`:
      - `<name>` (Empty root at `loc`, scaled to `scale`)
      - `<name>_Board` (deep beveled enameled backing plate)
      - `<name>_FrameTop/Bot/Left/Right` + 4 `<name>_Rivet_*` (beveled timber/metal frame!)
      - `<name>_DropShadow` (soft translucent drop shadow mesh `z_gap >= 0.004m` ahead of board)
      - `<name>_OutlineMesh` (bold 3D dark outline mesh `z_gap >= 0.012m` ahead of board)
      - `<name>_TextMesh` (beveled 3D warm-gradient text mesh `z_gap >= 0.022m` ahead of board)

    Returns `(root_obj, fade_value_nodes)` for clean pop-in animation (`0 -> 1.15 -> 1.0` + fade-in).
    """
    cfg = SIGNAGE_PRESETS[preset_key]
    text_str = text_override if text_override is not None else cfg["text"]
    fnt = load_project_font()

    root = bpy.data.objects.new(name, None)
    root.location = loc
    root.rotation_euler = rot_euler
    root.scale = (scale, scale, scale)
    col.objects.link(root)

    # 1) Create the 3 true-3D Text->Mesh layers (Fill, Bold Outline, Soft Drop Shadow)
    def _make_font_curve(tag, extrude, bevel_d, bevel_res, offset):
        fc = bpy.data.curves.new(type="FONT", name=f"{name}_{tag}_fc")
        fc.font = fnt
        fc.body = text_str
        fc.align_x = "CENTER"
        fc.align_y = "CENTER"
        fc.space_line = 1.08
        fc.space_character = 1.03
        fc.size = font_size
        fc.resolution_u = 12
        fc.extrude = extrude
        fc.bevel_depth = bevel_d
        fc.bevel_resolution = bevel_res
        fc.offset = offset
        return fc

    # Extrude 0.016m + smooth bevel 0.0045m (strictly inside 0.01-0.02m spec!)
    fc_fill = _make_font_curve("fill", extrude=0.016, bevel_d=0.0045, bevel_res=4, offset=0.0)
    txt_obj = _convert_font_curve_to_mesh(f"{name}_TextMesh", fc_fill, col)

    # Bold dark outline wrapping the exact same Lilita One curves!
    fc_out = _make_font_curve("out", extrude=0.014, bevel_d=0.0035, bevel_res=3, offset=0.028)
    out_obj = _convert_font_curve_to_mesh(f"{name}_OutlineMesh", fc_out, col)

    # Soft drop shadow layer resting cleanly above board surface
    fc_sh = _make_font_curve("sh", extrude=0.002, bevel_d=0.001, bevel_res=2, offset=0.032)
    sh_obj = _convert_font_curve_to_mesh(f"{name}_DropShadow", fc_sh, col)
    sh_obj.visible_shadow = False

    # Measure exact local mesh bounds of OutlineMesh (before rotation, X=width, Y=height)
    xs = [v.co.x for v in out_obj.data.vertices]
    ys = [v.co.y for v in out_obj.data.vertices]
    cx = (min(xs) + max(xs)) * 0.5
    cy = (min(ys) + max(ys)) * 0.5
    txt_w = max(xs) - min(xs)
    txt_h = max(ys) - min(ys)

    # Recenter all 3 text meshes symmetrically around (0, 0) in local XY so board wraps evenly!
    for m_o in (txt_obj, out_obj, sh_obj):
        for v in m_o.data.vertices:
            v.co.x -= cx
            v.co.y -= cy
        m_o.data.update()

    # 2) Compute clean board & 4-bar beveled frame dimensions with generous breathing room
    pad_x = max(0.24, font_size * 0.55)
    pad_z = max(0.20, font_size * 0.48)
    board_w = txt_w + pad_x * 2.0
    board_h = txt_h + pad_z * 2.0
    board_th = 0.085       # Board thickness along Y (front surface at y = -0.0425)
    frame_bar = 0.085      # Width of surrounding wooden/metal frame bars
    frame_depth = 0.125    # Frame slightly deeper than board for 3D recessed shadow pocket!

    # Materials with distinct roughness & controlled emission
    mat_txt, fv_txt = _make_sign_text_gradient_material(
        f"{name}_TextMat", cfg["text_top_hex"], cfg["text_bot_hex"],
        roughness=cfg["text_roughness"], emit_strength=cfg["text_emit"],
    )
    mat_out, fv_out = _make_sign_solid_material(
        f"{name}_OutlineMat", cfg["outline_hex"],
        roughness=0.52, bump_strength=0.03, emit_strength=0.04,
    )
    mat_sh, fv_sh = _make_sign_solid_material(
        f"{name}_DropShadowMat", "#050A14",
        roughness=0.95, bump_strength=0.0, emit_strength=0.0,
        alpha_mult=0.45, render_method="BLENDED",
    )
    mat_board, fv_board = _make_sign_solid_material(
        f"{name}_BoardMat", cfg["board_hex"],
        roughness=cfg["board_roughness"], bump_strength=0.08, emit_strength=0.05,
        tex_scale=3.8, edge_wear_hex="#3C5880",
    )
    mat_frame, fv_frame = _make_sign_solid_material(
        f"{name}_FrameMat", cfg["frame_hex"],
        roughness=cfg["frame_roughness"],
        metallic=0.35 if cfg["frame_roughness"] < 0.45 else 0.0,
        bump_strength=0.14, emit_strength=0.03,
        tex_scale=5.2, edge_wear_hex="#BFA482",
    )
    mat_rivet, fv_rivet = _make_sign_solid_material(
        f"{name}_RivetMat", cfg["rivet_hex"],
        roughness=0.28, metallic=0.65, bump_strength=0.04, emit_strength=0.08,
    )

    fade_nodes = [fv_txt, fv_out, fv_sh, fv_board, fv_frame, fv_rivet]

    # 3) Backing board + 4-rail beveled frame + 4 corner rivets
    board = create_mesh_box(
        f"{name}_Board", (board_w, board_th, board_h),
        loc=(0.0, 0.0, 0.0), mat=mat_board, col=col, bevel=0.012, pivot_bottom=False,
    )
    board.parent = root

    hw = board_w * 0.5
    hh = board_h * 0.5
    fb = frame_bar
    rails = [
        (f"{name}_FrameTop",   (board_w + fb * 2.0, frame_depth, fb), (0.0, 0.008,  hh + fb * 0.5)),
        (f"{name}_FrameBot",   (board_w + fb * 2.0, frame_depth, fb), (0.0, 0.008, -hh - fb * 0.5)),
        (f"{name}_FrameLeft",  (fb, frame_depth, board_h),            (-hw - fb * 0.5, 0.008, 0.0)),
        (f"{name}_FrameRight", (fb, frame_depth, board_h),            ( hw + fb * 0.5, 0.008, 0.0)),
    ]
    for rname, rsz, rloc in rails:
        ro = create_mesh_box(rname, rsz, loc=rloc, mat=mat_frame, col=col, bevel=0.018, pivot_bottom=False)
        ro.parent = root

    for ri, (rx, rz) in enumerate([(-hw - fb * 0.5, hh + fb * 0.5), (hw + fb * 0.5, hh + fb * 0.5), (-hw - fb * 0.5, -hh - fb * 0.5), (hw + fb * 0.5, -hh - fb * 0.5)]):
        rv = create_mesh_cylinder(
            f"{name}_Rivet_{ri}", 0.026, 0.025, segments=10,
            loc=(rx, -frame_depth * 0.5 + 0.002, rz),
            rot=(math.radians(90), 0.0, 0.0),
            mat=mat_rivet, col=col, pivot_bottom=False,
        )
        rv.parent = root

    # 4) Position 3D Text Meshes strictly IN FRONT of board front face (y_board_front = -0.0425)!
    # Font mesh rotated (+90, 0, 0): local +Z maps to parent -Y (toward camera), local -Z maps to parent +Y (toward board)!
    # So each layer's back face sits strictly ahead of the board surface (minimum gap >= 0.006m >> 0.002m!):
    y_board_front = -board_th * 0.5  # -0.0425

    # Drop shadow: half-thickness = 0.003 -> center at y_board_front - 0.009 -> gap = 0.006m (zero clip!)
    sh_obj.location = (0.024, y_board_front - 0.009, -0.028)
    sh_obj.rotation_euler = (math.radians(90), 0.0, 0.0)
    sh_obj.data.materials.append(mat_sh)
    sh_obj.parent = root

    # Bold dark outline: extrude=0.014, bevel=0.0035 -> half-thickness=0.0175 -> center at y_board_front - 0.032 -> back gap = 0.0145m!
    out_obj.location = (0.0, y_board_front - 0.032, 0.0)
    out_obj.rotation_euler = (math.radians(90), 0.0, 0.0)
    out_obj.data.materials.append(mat_out)
    out_obj.parent = root

    # Warm-gradient beveled 3D text: extrude=0.016, bevel=0.0045 -> half-thickness=0.0205 -> center at y_board_front - 0.056 -> clearly proud of outline & board!
    txt_obj.location = (0.0, y_board_front - 0.056, 0.0)
    txt_obj.rotation_euler = (math.radians(90), 0.0, 0.0)
    txt_obj.data.materials.append(mat_txt)
    txt_obj.parent = root

    return root, fade_nodes


def animate_sign_pop_in(root_obj, fade_nodes, start_f: int, dur_f: int = 9, overshoot: float = 1.15):
    """
    Pop-in animation strictly inside the existing signage window (Butir 8g):
      - Scale: 0 -> 1.15 (overshoot peak) -> 1.00 across `dur_f` (~8-10 frames)
      - Smooth alpha fade-in: 0.0 -> 1.0 across the same pop-in window
      - Strictly hidden (`hide_render=True`) before `start_f` -> zero floating artifacts!
    """
    start_f = int(round(start_f))
    dur_f = max(8, min(10, int(round(dur_f))))
    base_scale = root_obj.scale.copy()
    set_visibility_window(root_obj, show_frame=start_f)

    peak_f = start_f + int(round(dur_f * 0.56))  # e.g., +5 frames for 9-frame pop
    end_f = start_f + dur_f

    # Scale keyframes: 0 -> 1.15 -> 1.00
    scale_keys = [
        (max(0, start_f - 1), 0.001),
        (start_f, 0.01),
        (peak_f, overshoot),
        (end_f, 1.0),
    ]
    for f, mult in scale_keys:
        root_obj.scale = (base_scale.x * mult, base_scale.y * mult, base_scale.z * mult)
        root_obj.keyframe_insert("scale", frame=f)

    # Smooth bezier easing on scale curve
    if root_obj.animation_data and root_obj.animation_data.action:
        for fc in root_obj.animation_data.action.fcurves:
            if fc.data_path == "scale":
                for kp in fc.keyframe_points:
                    kp.interpolation = "BEZIER"
                    kp.handle_left_type = "AUTO_CLAMPED"
                    kp.handle_right_type = "AUTO_CLAMPED"

    # Fade-in alpha keyframes across all signage materials
    for fv in fade_nodes:
        for f, a_val in [(max(0, start_f - 1), 0.0), (start_f, 0.05), (peak_f, 0.92), (end_f, 1.0)]:
            fv.outputs[0].default_value = a_val
            fv.outputs[0].keyframe_insert("default_value", frame=f)
