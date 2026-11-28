"""
style_engine.py — Blender 4.2 EEVEE Next NPR Engine
Implements ALL Art Direction, Set Dressing (10-30-60), Ink Outlines, Painterly Sky,
Volumetric God Rays, Dynamic Reveal Rules, Raycast Grounding & Camera Motion from SKILL.md v2.
"""

import math
import random
import bpy
import bmesh
from mathutils import Vector, Euler

from timeline import ease_out_back, ease_out_expo, ease_in_out_expo, eval_camera_track


def reset_scene():
    """Clear all objects, meshes, materials, and collections cleanly."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE_NEXT"
    return scene


def configure_render(scene, width=720, height=1280, fps=30, samples=12, start_frame=0, end_frame=100):
    """Configure Blender 4.2 EEVEE Next for crisp 9:16 Stylized Cel-Shaded NPR rendering."""
    scene.render.engine = "BLENDER_EEVEE_NEXT"
    scene.render.resolution_x = int(width)
    scene.render.resolution_y = int(height)
    scene.render.resolution_percentage = 100
    scene.render.fps = int(fps)
    scene.frame_start = int(start_frame)
    scene.frame_end = int(end_frame)
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.use_motion_blur = True
    scene.render.motion_blur_shutter = 0.28

    ee = scene.eevee
    ee.taa_render_samples = int(samples)
    ee.use_shadows = True
    ee.use_soft_shadows = True
    ee.use_raytracing = False  # Pure crisp cel-shaded NPR + fast CPU/software-GL render
    ee.use_gtao = True
    ee.gtao_distance = 0.85
    ee.use_volumetric_lights = True
    ee.volumetric_tile_size = "8"
    ee.volumetric_samples = 24
    ee.volumetric_start = 0.5
    ee.volumetric_end = 90.0

    # Color management: Standard with gentle punch so stylized cel colors stay vivid & crisp!
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "Medium High Contrast"
    scene.view_settings.exposure = 0.05
    scene.view_settings.gamma = 1.0


def ensure_collection(name, parent=None):
    if name in bpy.data.collections:
        return bpy.data.collections[name]
    col = bpy.data.collections.new(name)
    if parent is None:
        bpy.context.scene.collection.children.link(col)
    else:
        parent.children.link(col)
    return col


def link_to_collection(obj, col):
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col.objects.link(obj)


# ============================================================================
# 1. STYLIZED CEL-SHADED + HAND-PAINTED PROCEDURAL TEXTURE MATERIALS (ZERO FLAT!)
# ============================================================================

def _hex_to_rgba(h, a=1.0):
    h = h.lstrip("#")
    r = int(h[0:2], 16) / 255.0
    g = int(h[2:4], 16) / 255.0
    b = int(h[4:6], 16) / 255.0
    # sRGB to linear
    def s2l(c):
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    return (s2l(r), s2l(g), s2l(b), a)


def _shade_rgba(rgba, factor, blue_shift=0.0):
    r, g, b, a = rgba
    return (
        max(0.0, min(1.0, r * factor * (1.0 - blue_shift * 0.25))),
        max(0.0, min(1.0, g * factor * (1.0 - blue_shift * 0.08))),
        max(0.0, min(1.0, b * factor + blue_shift * 0.06)),
        a,
    )


def _tint_rgba(rgba, amount):
    r, g, b, a = rgba
    return (
        r + (1.0 - r) * amount,
        g + (1.0 - g) * amount,
        b + (1.0 - b) * amount,
        a,
    )


def make_toon_material(
    name: str,
    base_hex: str,
    tex_type: str = "painted",
    tex_scale: float = 6.0,
    tex_contrast: float = 0.22,
    shadow_factor: float = 0.42,
    shadow_blue: float = 0.35,
    highlight_boost: float = 0.16,
    roughness: float = 0.75,
    emit_strength: float = 0.0,
    alpha: float = 1.0,
):
    """
    Create a 3D Stylized Cel-Shaded material:
    Procedural Hand-Painted/Inked Texture -> Diffuse BSDF -> Shader to RGB -> 3-Step ColorRamp!
    Guarantees NO flat untextured surfaces and crisp cel-shaded light/shadow separation.
    """
    if name in bpy.data.materials:
        return bpy.data.materials[name]

    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    base = _hex_to_rgba(base_hex, 1.0)
    dark = _shade_rgba(base, max(0.18, 1.0 - tex_contrast * 1.4), blue_shift=0.12)
    light = _tint_rgba(base, min(0.35, tex_contrast * 0.8))

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (800, 0)

    if emit_strength > 0.0:
        em = nt.nodes.new("ShaderNodeEmission")
        em.inputs["Color"].default_value = base
        em.inputs["Strength"].default_value = emit_strength
        em.location = (450, 0)
        if alpha < 0.99:
            tr = nt.nodes.new("ShaderNodeBsdfTransparent")
            mix_a = nt.nodes.new("ShaderNodeMixShader")
            mix_a.inputs["Fac"].default_value = alpha
            nt.links.new(tr.outputs[0], mix_a.inputs[1])
            nt.links.new(em.outputs[0], mix_a.inputs[2])
            nt.links.new(mix_a.outputs[0], out.inputs["Surface"])
            mat.surface_render_method = "BLENDED"
        else:
            nt.links.new(em.outputs[0], out.inputs["Surface"])
        return mat

    # Texture coordinates
    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-950, 0)
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.location = (-750, 0)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])

    # Build procedural tactile hand-painted texture per material category
    if tex_type == "wood":
        mp.inputs["Scale"].default_value = (tex_scale * 0.4, tex_scale * 2.6, tex_scale * 0.4)
        tex = nt.nodes.new("ShaderNodeTexWave")
        tex.wave_type = "BANDS"
        tex.bands_direction = "X"
        tex.inputs["Scale"].default_value = 3.2
        tex.inputs["Distortion"].default_value = 6.5
        tex.inputs["Detail"].default_value = 4.0
        nt.links.new(mp.outputs["Vector"], tex.inputs["Vector"])
        fac_out = tex.outputs["Fac"]
    elif tex_type == "sandstone":
        # Coober Pedy horizontal layered sandstone + drill grooves
        mp.inputs["Scale"].default_value = (tex_scale * 0.5, tex_scale * 0.5, tex_scale * 2.8)
        tex = nt.nodes.new("ShaderNodeTexWave")
        tex.wave_type = "BANDS"
        tex.bands_direction = "Z"
        tex.inputs["Scale"].default_value = 4.2
        tex.inputs["Distortion"].default_value = 4.8
        tex.inputs["Detail"].default_value = 5.0
        nt.links.new(mp.outputs["Vector"], tex.inputs["Vector"])
        fac_out = tex.outputs["Fac"]
    elif tex_type == "brick":
        tex = nt.nodes.new("ShaderNodeTexBrick")
        tex.inputs["Scale"].default_value = tex_scale
        tex.inputs["Mortar Size"].default_value = 0.028
        tex.inputs["Color1"].default_value = base
        tex.inputs["Color2"].default_value = _shade_rgba(base, 0.82)
        tex.inputs["Mortar"].default_value = _shade_rgba(base, 0.38, blue_shift=0.25)
        nt.links.new(mp.outputs["Vector"], tex.inputs["Vector"])
        fac_out = None
        tex_color_out = tex.outputs["Color"]
    elif tex_type == "reed":
        # Thick Giethoorn thatched reed roof vertical striations
        mp.inputs["Scale"].default_value = (tex_scale * 2.4, tex_scale * 2.4, tex_scale * 0.45)
        tex = nt.nodes.new("ShaderNodeTexNoise")
        tex.inputs["Scale"].default_value = 6.0
        tex.inputs["Detail"].default_value = 8.0
        tex.inputs["Roughness"].default_value = 0.72
        nt.links.new(mp.outputs["Vector"], tex.inputs["Vector"])
        fac_out = tex.outputs["Fac"]
    elif tex_type == "stone":
        tex = nt.nodes.new("ShaderNodeTexVoronoi")
        tex.feature = "F1"
        tex.inputs["Scale"].default_value = tex_scale
        nt.links.new(mp.outputs["Vector"], tex.inputs["Vector"])
        fac_out = tex.outputs["Distance"]
    elif tex_type == "water":
        tex = nt.nodes.new("ShaderNodeTexNoise")
        tex.inputs["Scale"].default_value = tex_scale * 1.4
        tex.inputs["Detail"].default_value = 5.0
        tex.inputs["Distortion"].default_value = 1.6
        nt.links.new(mp.outputs["Vector"], tex.inputs["Vector"])
        fac_out = tex.outputs["Fac"]
    else:
        # 'painted' / 'snow' / 'foliage' / 'metal' / 'fabric' — expressive brushed stroke noise
        tex = nt.nodes.new("ShaderNodeTexNoise")
        tex.inputs["Scale"].default_value = tex_scale
        tex.inputs["Detail"].default_value = 6.0
        tex.inputs["Roughness"].default_value = 0.62
        tex.inputs["Distortion"].default_value = 0.45 if tex_type in ("painted", "foliage") else 0.15
        nt.links.new(mp.outputs["Vector"], tex.inputs["Vector"])
        fac_out = tex.outputs["Fac"]

    if tex_type != "brick":
        tex_ramp = nt.nodes.new("ShaderNodeValToRGB")
        tex_ramp.location = (-350, 120)
        tex_ramp.color_ramp.elements[0].position = 0.25
        tex_ramp.color_ramp.elements[0].color = dark
        tex_ramp.color_ramp.elements[1].position = 0.78
        tex_ramp.color_ramp.elements[1].color = light
        nt.links.new(fac_out, tex_ramp.inputs["Fac"])
        tex_color_out = tex_ramp.outputs["Color"]

    # Diffuse BSDF receiving real scene lights & long shadows
    diff = nt.nodes.new("ShaderNodeBsdfDiffuse")
    diff.location = (-120, 40)
    diff.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    diff.inputs["Roughness"].default_value = roughness

    # Shader to RGB -> 3-Step Stylized Toon Lighting Ramp (blue-tinted shade -> mid -> sunlit highlight)
    s2rgb = nt.nodes.new("ShaderNodeShaderToRGB")
    s2rgb.location = (60, 40)
    nt.links.new(diff.outputs["BSDF"], s2rgb.inputs["Shader"])

    toon_ramp = nt.nodes.new("ShaderNodeValToRGB")
    toon_ramp.location = (240, 40)
    toon_ramp.color_ramp.interpolation = "LINEAR"
    el0 = toon_ramp.color_ramp.elements[0]
    el0.position = 0.16
    el0.color = (
        shadow_factor * (1.0 - shadow_blue * 0.35),
        shadow_factor * (1.0 - shadow_blue * 0.12),
        min(1.0, shadow_factor + shadow_blue * 0.22),
        1.0,
    )
    el1 = toon_ramp.color_ramp.elements[1]
    el1.position = 0.34
    el1.color = (0.96, 0.96, 0.96, 1.0)
    el2 = toon_ramp.color_ramp.elements.new(0.76)
    el2.color = (1.0 + highlight_boost, 1.0 + highlight_boost * 0.95, 1.0 + highlight_boost * 0.82, 1.0)
    nt.links.new(s2rgb.outputs["Color"], toon_ramp.inputs["Fac"])

    # Multiply Hand-Painted Albedo Texture * Toon Cel Lighting!
    mix_mul = nt.nodes.new("ShaderNodeMix")
    mix_mul.data_type = "RGBA"
    mix_mul.blend_type = "MULTIPLY"
    mix_mul.inputs["Factor"].default_value = 1.0
    mix_mul.location = (520, 80)
    nt.links.new(tex_color_out, mix_mul.inputs[6])   # A
    nt.links.new(toon_ramp.outputs["Color"], mix_mul.inputs[7])  # B

    if alpha < 0.99:
        em_out = nt.nodes.new("ShaderNodeEmission")
        em_out.inputs["Strength"].default_value = 1.0
        nt.links.new(mix_mul.outputs[2], em_out.inputs["Color"])
        tr = nt.nodes.new("ShaderNodeBsdfTransparent")
        mix_a = nt.nodes.new("ShaderNodeMixShader")
        mix_a.inputs["Fac"].default_value = alpha
        nt.links.new(tr.outputs[0], mix_a.inputs[1])
        nt.links.new(em_out.outputs[0], mix_a.inputs[2])
        nt.links.new(mix_a.outputs[0], out.inputs["Surface"])
        mat.surface_render_method = "BLENDED"
    else:
        nt.links.new(mix_mul.outputs[2], out.inputs["Surface"])

    return mat


def make_outline_material(name="InkOutline_Hero", hex_color="#1A141E", fade_start=18.0, fade_end=48.0):
    """
    Distance-fading Ink Outline material for Inverted-Hull Solidify.
    Automatically thins/fades far away so background never turns into black blobs!
    """
    if name in bpy.data.materials:
        return bpy.data.materials[name]

    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    mat.use_backface_culling = True
    mat.use_backface_culling_shadow = True
    mat.surface_render_method = "DITHERED"
    mat.use_transparent_shadow = False

    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    cam_data = nt.nodes.new("ShaderNodeCameraData")
    map_r = nt.nodes.new("ShaderNodeMapRange")
    map_r.clamp = True
    map_r.inputs["From Min"].default_value = fade_start
    map_r.inputs["From Max"].default_value = fade_end
    map_r.inputs["To Min"].default_value = 1.0
    map_r.inputs["To Max"].default_value = 0.0

    ink = nt.nodes.new("ShaderNodeEmission")
    ink.inputs["Color"].default_value = _hex_to_rgba(hex_color)
    ink.inputs["Strength"].default_value = 1.0
    trans = nt.nodes.new("ShaderNodeBsdfTransparent")

    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(cam_data.outputs["View Z Depth"], map_r.inputs["Value"])
    nt.links.new(map_r.outputs["Result"], mix.inputs["Fac"])
    nt.links.new(trans.outputs[0], mix.inputs[1])
    nt.links.new(ink.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])
    return mat


def add_ink_outline(obj, tier: str = "hero", custom_thickness: float = None):
    """
    Apply strict outline thickness hierarchy (SKILL.md Section 4):
      - 'hero':    medium-bold structural outlines (-0.024), fades 28m..65m
      - 'context': crisp thin outlines (-0.013), fades 16m..38m
      - 'clutter': ultra-light or skipped (-0.006), fades 9m..20m
    """
    if obj.type != "MESH" or tier == "none":
        return
    if tier == "hero":
        thick = custom_thickness if custom_thickness is not None else -0.024
        omat = make_outline_material("InkOutline_Hero", "#1A131F", fade_start=26.0, fade_end=68.0)
    elif tier == "context":
        thick = custom_thickness if custom_thickness is not None else -0.013
        omat = make_outline_material("InkOutline_Context", "#221A28", fade_start=15.0, fade_end=38.0)
    else:
        thick = custom_thickness if custom_thickness is not None else -0.006
        omat = make_outline_material("InkOutline_Clutter", "#2A2230", fade_start=8.0, fade_end=18.0)

    if len(obj.data.materials) == 0:
        return
    if omat.name not in [m.name for m in obj.data.materials if m]:
        obj.data.materials.append(omat)
    mat_idx = [m.name for m in obj.data.materials].index(omat.name)

    mod = obj.modifiers.new(name="InkOutline", type="SOLIDIFY")
    mod.thickness = abs(thick)
    mod.offset = 1.0
    mod.use_flip_normals = True
    mod.use_rim = False
    mod.material_offset = mat_idx


def add_chunky_bevel(obj, width=0.04, segments=2):
    """Add chunky readable bevels so 9:16 mobile silhouettes stay bold and tactile."""
    if obj.type != "MESH":
        return
    mod = obj.modifiers.new(name="ChunkyBevel", type="BEVEL")
    mod.width = width
    mod.segments = segments
    mod.limit_method = "ANGLE"
    mod.angle_limit = math.radians(32.0)


# ============================================================================
# 2. PAINTERLY SKY + LOW SUN + LONG SHADOWS + GOD RAYS + HAZE/MIST
# ============================================================================

def setup_painterly_world(
    scene,
    zenith_hex="#234B82",
    mid_hex="#5A8FC4",
    horizon_hex="#F4C78D",
    cloud_hex="#FFF5E6",
    sun_hex="#FFE2B0",
    sun_energy=4.2,
    sun_rot_deg=(68, 12, -38),
    fill_hex="#6D96D4",
    fill_energy=1.1,
    fog_density=0.006,
    fog_hex="#B8CDE0",
):
    """Build Painterly Sky with stylized clouds + Low Sun + Blue Shade fill + Volumetric Haze."""
    world = bpy.data.worlds.new("PainterlySkyWorld")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 1.05

    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])

    # Painterly multi-stop sky gradient (horizon -> mid -> zenith)
    sky_ramp = nt.nodes.new("ShaderNodeValToRGB")
    sky_ramp.color_ramp.elements[0].position = 0.0
    sky_ramp.color_ramp.elements[0].color = _hex_to_rgba(horizon_hex)
    sky_ramp.color_ramp.elements[1].position = 0.62
    sky_ramp.color_ramp.elements[1].color = _hex_to_rgba(zenith_hex)
    e_mid = sky_ramp.color_ramp.elements.new(0.22)
    e_mid.color = _hex_to_rgba(mid_hex)
    nt.links.new(sep.outputs["Z"], sky_ramp.inputs["Fac"])

    # Stylized painterly wispy clouds
    cloud_map = nt.nodes.new("ShaderNodeMapping")
    cloud_map.inputs["Scale"].default_value = (1.6, 1.6, 5.5)
    nt.links.new(tc.outputs["Generated"], cloud_map.inputs["Vector"])
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 2.8
    noise.inputs["Detail"].default_value = 5.0
    noise.inputs["Distortion"].default_value = 0.65
    nt.links.new(cloud_map.outputs["Vector"], noise.inputs["Vector"])

    c_ramp = nt.nodes.new("ShaderNodeValToRGB")
    c_ramp.color_ramp.elements[0].position = 0.56
    c_ramp.color_ramp.elements[0].color = (0, 0, 0, 1)
    c_ramp.color_ramp.elements[1].position = 0.72
    c_ramp.color_ramp.elements[1].color = (0.75, 0.75, 0.75, 1)
    nt.links.new(noise.outputs["Fac"], c_ramp.inputs["Fac"])

    # Mask clouds only above horizon
    mask_h = nt.nodes.new("ShaderNodeMapRange")
    mask_h.clamp = True
    mask_h.inputs["From Min"].default_value = 0.06
    mask_h.inputs["From Max"].default_value = 0.28
    nt.links.new(sep.outputs["Z"], mask_h.inputs["Value"])

    mul_c = nt.nodes.new("ShaderNodeMath")
    mul_c.operation = "MULTIPLY"
    nt.links.new(c_ramp.outputs["Color"], mul_c.inputs[0])
    nt.links.new(mask_h.outputs["Result"], mul_c.inputs[1])

    mix_sky = nt.nodes.new("ShaderNodeMix")
    mix_sky.data_type = "RGBA"
    mix_sky.inputs[7].default_value = _hex_to_rgba(cloud_hex)
    nt.links.new(mul_c.outputs["Value"], mix_sky.inputs["Factor"])
    nt.links.new(sky_ramp.outputs["Color"], mix_sky.inputs[6])

    nt.links.new(mix_sky.outputs[2], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    # Subtle volumetric haze & god rays scatter (clamped density so distant sky stays visible!)
    if fog_density > 0.0:
        vol = nt.nodes.new("ShaderNodeVolumeScatter")
        vol.inputs["Color"].default_value = _hex_to_rgba(fog_hex)
        vol.inputs["Density"].default_value = fog_density
        vol.inputs["Anisotropy"].default_value = 0.62
        nt.links.new(vol.outputs["Volume"], out.inputs["Volume"])

    # Low Sun (dramatic long shadows!)
    sun_data = bpy.data.lights.new(name="LowSun", type="SUN")
    sun_data.energy = sun_energy
    sun_data.color = _hex_to_rgba(sun_hex)[:3]
    sun_data.angle = math.radians(1.8)
    sun_obj = bpy.data.objects.new(name="LowSun", object_data=sun_data)
    scene.collection.objects.link(sun_obj)
    sun_obj.rotation_euler = tuple(math.radians(a) for a in sun_rot_deg)

    # Cool Blue Shade directional fill light (from opposite sky dome!)
    fill_data = bpy.data.lights.new(name="BlueShadeFill", type="SUN")
    fill_data.energy = fill_energy
    fill_data.color = _hex_to_rgba(fill_hex)[:3]
    fill_data.use_shadow = False
    fill_obj = bpy.data.objects.new(name="BlueShadeFill", object_data=fill_data)
    scene.collection.objects.link(fill_obj)
    fill_obj.rotation_euler = (math.radians(48), math.radians(-18), math.radians(sun_rot_deg[2] + 165))

    return world, sun_obj, fill_obj


def add_god_ray_shafts(col, origin, direction_deg, count=4, length=18.0, width=1.6, hex_color="#FFD48A", strength=0.35):
    """Add stylized volumetric god-ray light shafts cutting through canopies/landmarks."""
    mat = make_toon_material(f"GodRay_{hex_color}", hex_color, emit_strength=strength, alpha=0.14)
    shafts = []
    for i in range(count):
        bpy.ops.mesh.primitive_cone_add(vertices=12, radius1=width * (1.2 + i * 0.2), radius2=width * 0.25, depth=length)
        obj = bpy.context.active_object
        obj.name = f"GodRayShaft_{i}"
        obj.data.materials.append(mat)
        obj.visible_shadow = False
        obj.location = (
            origin[0] + (i - count * 0.5) * 2.1,
            origin[1] + (i % 2) * 1.4,
            origin[2],
        )
        obj.rotation_euler = tuple(math.radians(a) for a in direction_deg)
        link_to_collection(obj, col)
        shafts.append(obj)
    return shafts


# ============================================================================
# 3. GEOMETRY HELPERS, RAYCAST GROUNDING & 10-30-60 SCATTERING
# ============================================================================

def create_mesh_box(name, size, loc=(0, 0, 0), rot=(0, 0, 0), mat=None, col=None, bevel=0.03, outline_tier="context", pivot_bottom=True):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    sx, sy, sz = size
    for v in bm.verts:
        v.co.x *= sx
        v.co.y *= sy
        v.co.z = (v.co.z + 0.5) * sz if pivot_bottom else v.co.z * sz
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = loc
    obj.rotation_euler = rot
    if col is not None:
        col.objects.link(obj)
    else:
        bpy.context.scene.collection.objects.link(obj)
    if mat is not None:
        obj.data.materials.append(mat)
    if bevel > 0:
        add_chunky_bevel(obj, width=min(bevel, min(sx, sy, sz) * 0.22), segments=2)
    if outline_tier and outline_tier != "none":
        add_ink_outline(obj, tier=outline_tier)
    return obj


def create_mesh_cylinder(name, radius, height, segments=12, loc=(0, 0, 0), rot=(0, 0, 0), mat=None, col=None, outline_tier="context", pivot_bottom=True, radius_top=None):
    bm = bmesh.new()
    r2 = radius if radius_top is None else radius_top
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segments, radius1=radius, radius2=r2, depth=height)
    if pivot_bottom:
        for v in bm.verts:
            v.co.z += height * 0.5
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = loc
    obj.rotation_euler = rot
    if col is not None:
        col.objects.link(obj)
    else:
        bpy.context.scene.collection.objects.link(obj)
    if mat is not None:
        obj.data.materials.append(mat)
    if outline_tier and outline_tier != "none":
        add_ink_outline(obj, tier=outline_tier)
    return obj


def create_displaced_terrain(name, size_x, size_y, subdiv=44, height_fn=None, mat=None, col=None):
    """Anti-Flat Surface terrain mesh with micro-height variation."""
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=subdiv, y_segments=subdiv, size=0.5)
    for v in bm.verts:
        v.co.x *= size_x
        v.co.y *= size_y
        v.co.z = height_fn(v.co.x, v.co.y) if height_fn else 0.0
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True
    obj = bpy.data.objects.new(name, mesh)
    if col is not None:
        col.objects.link(obj)
    else:
        bpy.context.scene.collection.objects.link(obj)
    if mat is not None:
        obj.data.materials.append(mat)
    return obj


def ground_object_raycast(obj, ground_obj, embed=0.01):
    """Snap object Z accurately onto ground surface mesh using ray_cast (zero floating!)."""
    depsgraph = bpy.context.evaluated_depsgraph_get()
    eval_g = ground_obj.evaluated_get(depsgraph)
    inv_m = ground_obj.matrix_world.inverted()
    origin_w = Vector((obj.location.x, obj.location.y, 40.0))
    dir_w = Vector((0.0, 0.0, -1.0))
    hit, loc, _, _ = eval_g.ray_cast(inv_m @ origin_w, (inv_m.to_3x3() @ dir_w).normalized())
    if hit:
        world_hit = ground_obj.matrix_world @ loc
        obj.location.z = world_hit.z - embed
        return world_hit.z
    return obj.location.z


def scatter_micro_clutter(
    name_prefix,
    template_meshes,
    ground_obj,
    cluster_centers,
    per_cluster=8,
    cluster_radius=1.8,
    path_exclusion_fn=None,
    col=None,
    seed=42,
    embed=0.02,
):
    """
    Layer 3 Micro Clutter scatter (Anti-Copy-Paste Rule):
    Uses instanced mesh data-blocks with random Z rotation (0..360), scale (0.85..1.15),
    cluster grouping along edges/walls, ray_cast grounding, and navigable path clearance!
    """
    rng = random.Random(seed)
    created = []
    idx = 0
    for cx, cy in cluster_centers:
        for _ in range(per_cluster):
            ang = rng.uniform(0, math.tau)
            dist = rng.uniform(0.12, cluster_radius) * (rng.random() ** 0.5)
            px = cx + math.cos(ang) * dist
            py = cy + math.sin(ang) * dist
            if path_exclusion_fn and path_exclusion_fn(px, py):
                continue
            tmpl = rng.choice(template_meshes)
            inst = bpy.data.objects.new(f"{name_prefix}_{idx:03d}", tmpl.data)
            inst.location = (px, py, 0.0)
            sc = rng.uniform(0.85, 1.15)
            inst.scale = (sc, sc, sc * rng.uniform(0.88, 1.14))
            inst.rotation_euler = (
                math.radians(rng.uniform(-5.0, 5.0)),
                math.radians(rng.uniform(-5.0, 5.0)),
                rng.uniform(0.0, math.tau),
            )
            if col is not None:
                col.objects.link(inst)
            else:
                bpy.context.scene.collection.objects.link(inst)
            if ground_obj is not None:
                ground_object_raycast(inst, ground_obj, embed=embed)
            created.append(inst)
            idx += 1
    return created


# ============================================================================
# 4. DYNAMIC REVEAL ANIMATORS (4 RULES — EXPONENTIAL EASE-OUT + HARD LOCK!)
# ============================================================================

def _sample_keyframe_curve(obj, start_f, dur_f, eval_fn, steps=12):
    """Bake smooth non-linear ease curve keyframes + Hard Lock final keyframe."""
    start_f = int(round(start_f))
    dur_f = max(4, int(round(dur_f)))
    # Hidden before reveal
    eval_fn(obj, 0.0)
    obj.keyframe_insert(data_path="location", frame=max(0, start_f - 1))
    obj.keyframe_insert(data_path="scale", frame=max(0, start_f - 1))
    obj.keyframe_insert(data_path="rotation_euler", frame=max(0, start_f - 1))

    for i in range(steps + 1):
        u = i / float(steps)
        f = start_f + int(round(u * dur_f))
        eval_fn(obj, u)
        obj.keyframe_insert(data_path="location", frame=f)
        obj.keyframe_insert(data_path="scale", frame=f)
        obj.keyframe_insert(data_path="rotation_euler", frame=f)

    # Hard Lock: ensure zero drift after reveal completes
    eval_fn(obj, 1.0)
    obj.keyframe_insert(data_path="location", frame=start_f + dur_f + 2)
    obj.keyframe_insert(data_path="scale", frame=start_f + dur_f + 2)
    obj.keyframe_insert(data_path="rotation_euler", frame=start_f + dur_f + 2)


def animate_popup(obj, start_f: int, dur_f: int = 18, drop_z: float = 1.6):
    """Dynamic Reveal #1: 3D Diorama Pop-up (from ground with subtle overshoot & hard lock)."""
    final_loc = obj.location.copy()
    final_sc = obj.scale.copy()
    final_rot = obj.rotation_euler.copy()

    def _fn(o, u):
        if u <= 0.001:
            o.location = (final_loc.x, final_loc.y, final_loc.z - drop_z)
            o.scale = (final_sc.x * 0.01, final_sc.y * 0.01, final_sc.z * 0.01)
            o.rotation_euler = final_rot
        elif u >= 0.999:
            o.location = final_loc
            o.scale = final_sc
            o.rotation_euler = final_rot
        else:
            w = ease_out_back(u, s=1.45)
            o.location = (final_loc.x, final_loc.y, final_loc.z - drop_z * max(0.0, 1.0 - ease_out_expo(u)))
            o.scale = (
                final_sc.x * max(0.01, min(1.08, ease_out_expo(u) * 1.02)),
                final_sc.y * max(0.01, min(1.08, ease_out_expo(u) * 1.02)),
                final_sc.z * max(0.01, w),
            )
            o.rotation_euler = final_rot

    _sample_keyframe_curve(obj, start_f, dur_f, _fn, steps=10)


def animate_assembly(parts, start_f: int, dur_f: int = 22, stagger_f: int = 2):
    """Dynamic Reveal #2: Build-up / Assembly (components fly in from directions & snappy lock)."""
    dirs = [(0, 0, 3.2), (2.4, 0, 1.8), (-2.4, 0, 1.8), (0, 2.2, 2.2), (0, -2.2, 2.2)]
    for idx, obj in enumerate(parts):
        final_loc = obj.location.copy()
        final_sc = obj.scale.copy()
        final_rot = obj.rotation_euler.copy()
        off = dirs[idx % len(dirs)]
        sf = start_f + idx * stagger_f

        def _make_fn(fl, fs, fr, d_off):
            def _fn(o, u):
                if u <= 0.001:
                    o.location = (fl.x + d_off[0], fl.y + d_off[1], fl.z + d_off[2])
                    o.scale = (0.01, 0.01, 0.01)
                    o.rotation_euler = (fr.x + 0.35, fr.y - 0.35, fr.z + 0.5)
                elif u >= 0.999:
                    o.location = fl
                    o.scale = fs
                    o.rotation_euler = fr
                else:
                    w = ease_out_expo(u)
                    o.location = (fl.x + d_off[0] * (1 - w), fl.y + d_off[1] * (1 - w), fl.z + d_off[2] * (1 - w))
                    s_w = ease_out_back(u, s=1.25)
                    o.scale = (fs.x * max(0.01, s_w), fs.y * max(0.01, s_w), fs.z * max(0.01, s_w))
                    o.rotation_euler = (fr.x + 0.35 * (1 - w), fr.y - 0.35 * (1 - w), fr.z + 0.5 * (1 - w))
            return _fn

        _sample_keyframe_curve(obj, sf, dur_f, _make_fn(final_loc, final_sc, final_rot, off), steps=10)


def animate_procedural_wave(objs, start_f: int, stagger_f: int = 3, dur_f: int = 16, drop_z: float = 1.0):
    """Dynamic Reveal #3: Procedural Staggered Wave (0.05-0.15s delay per item)."""
    for idx, obj in enumerate(objs):
        animate_popup(obj, start_f + idx * stagger_f, dur_f=dur_f, drop_z=drop_z)


def animate_architectural_buildup(foundation_objs, wall_objs, roof_objs, facade_objs, start_f: int, total_dur_f: int = 48):
    """
    Dynamic Reveal #4: 4-Stage Architectural Construction Animation (mandatory bottom-up order):
      1) Foundation & base floor
      2) Structural columns & walls
      3) Roof & upper truss
      4) Facade details (windows, doors, signage, trim)
    """
    step = max(6, total_dur_f // 4)
    for o in foundation_objs:
        animate_popup(o, start_f, dur_f=step + 4, drop_z=0.6)
    for o in wall_objs:
        animate_popup(o, start_f + step, dur_f=step + 4, drop_z=0.9)
    animate_assembly(roof_objs, start_f + step * 2, dur_f=step + 4, stagger_f=2)
    animate_procedural_wave(facade_objs, start_f + step * 3, stagger_f=1, dur_f=max(8, step), drop_z=0.35)


# ============================================================================
# 5. CONTINUOUS 3D VIRTUAL CAMERA RIG (WIDE-ANGLE + SPEED-RAMP + OVERSHOOT)
# ============================================================================

def build_animated_camera(scene, keyframes, start_frame: int, end_frame: int):
    """Create a tracked wide-angle 3D camera animated cleanly across the scene frame range."""
    cam_data = bpy.data.cameras.new(name="MainCamera")
    cam_data.lens = keyframes[0][3]
    cam_data.clip_start = 0.1
    cam_data.clip_end = 400.0
    cam_obj = bpy.data.objects.new(name="MainCamera", object_data=cam_data)
    scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj

    tgt = bpy.data.objects.new(name="CameraTarget", object_data=None)
    scene.collection.objects.link(tgt)

    track = cam_obj.constraints.new(type="TRACK_TO")
    track.target = tgt
    track.track_axis = "TRACK_NEGATIVE_Z"
    track.up_axis = "UP_Y"

    # Bake every 2 frames for rock-solid smooth exponential ease-in-out + overshoot curves
    for f in range(start_frame, end_frame + 1, 2):
        loc, tloc, lens = eval_camera_track(keyframes, f)
        cam_obj.location = loc
        tgt.location = tloc
        cam_data.lens = lens
        cam_obj.keyframe_insert("location", frame=f)
        tgt.keyframe_insert("location", frame=f)
        cam_data.keyframe_insert("lens", frame=f)

    # Ensure exact end frame keyframe
    loc, tloc, lens = eval_camera_track(keyframes, end_frame)
    cam_obj.location = loc
    tgt.location = tloc
    cam_data.lens = lens
    cam_obj.keyframe_insert("location", frame=end_frame)
    tgt.keyframe_insert("location", frame=end_frame)
    cam_data.keyframe_insert("lens", frame=end_frame)

    return cam_obj, tgt
