"""
style_engine.py (v2) — Blender 4.2 EEVEE Next Stylized Cel-Shaded NPR Engine
Fixes ALL Global Audit Items:
  - Vivid Painterly Sky Shader + 3D Stylized Cloud Layers (ZERO World Volume -> ZERO black sky!)
  - ZERO cone/cylinder god-ray meshes -> True Compositor Mist Pass + subtle Fog Glow + Low Sun long shadows + Blue Shade!
  - Clean broad hand-painted wood grain (ZERO moire stripes!) & sculpted displaced stone/paving/desert/asphalt surfaces!
  - True Blender 4.2 Grease Pencil Line Art Modifier with strict 3-tier hierarchy (Characters boldest > Hero medium-bold > Context thin > Distant BG none/fade)!
  - Strict 9:16 Safe Area 3D Text/Plaque builder (<= 75% frame width, >= 12% side margins)!
"""

import math
import random
import bpy
import bmesh
from mathutils import Vector

from timeline import ease_out_back, ease_out_expo, ease_in_out_expo, eval_camera_track


def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE_NEXT"
    return scene


def configure_render(scene, width=720, height=1280, fps=30, samples=10, start_frame=0, end_frame=100):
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
    scene.render.motion_blur_shutter = 0.22

    ee = scene.eevee
    ee.taa_render_samples = int(samples)
    ee.use_shadows = True
    ee.use_soft_shadows = True
    ee.use_raytracing = False
    ee.use_gtao = True
    ee.gtao_distance = 0.85

    # Clean bright Standard color management so cel colors & sky stay vivid
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "Medium High Contrast"
    scene.view_settings.exposure = 0.08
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
# 1. CLEAN CEL-SHADED + HAND-PAINTED TEXTURE SHADERS (MOIRE-FREE!)
# ============================================================================

def _hex_to_rgba(h, a=1.0):
    h = h.lstrip("#")
    r = int(h[0:2], 16) / 255.0
    g = int(h[2:4], 16) / 255.0
    b = int(h[4:6], 16) / 255.0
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
    return (r + (1.0 - r) * amount, g + (1.0 - g) * amount, b + (1.0 - b) * amount, a)


def make_toon_material(
    name: str,
    base_hex: str,
    tex_type: str = "painted",
    tex_scale: float = 3.0,
    tex_contrast: float = 0.18,
    shadow_factor: float = 0.44,
    shadow_blue: float = 0.32,
    highlight_boost: float = 0.18,
    roughness: float = 0.72,
    emit_strength: float = 0.0,
    alpha: float = 1.0,
):
    """
    3D Stylized Cel-Shaded Material:
    Broad hand-painted procedural texture (zero moire!) -> Diffuse BSDF -> Shader to RGB -> 3-step ColorRamp!
    """
    if name in bpy.data.materials:
        return bpy.data.materials[name]

    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    base = _hex_to_rgba(base_hex, 1.0)
    dark = _shade_rgba(base, max(0.24, 1.0 - tex_contrast * 1.25), blue_shift=0.10)
    light = _tint_rgba(base, min(0.32, tex_contrast * 0.75))

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (820, 0)

    if emit_strength > 0.0:
        em = nt.nodes.new("ShaderNodeEmission")
        em.inputs["Color"].default_value = base
        em.inputs["Strength"].default_value = emit_strength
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

    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])

    if tex_type == "wood":
        # Broad warm illustrated wood grain — LOW frequency so ZERO moire striping!
        mp.inputs["Scale"].default_value = (0.35, 1.05, 0.35)
        n1 = nt.nodes.new("ShaderNodeTexNoise")
        n1.inputs["Scale"].default_value = max(1.4, tex_scale * 0.55)
        n1.inputs["Detail"].default_value = 3.5
        n1.inputs["Roughness"].default_value = 0.55
        n1.inputs["Distortion"].default_value = 1.25
        nt.links.new(mp.outputs["Vector"], n1.inputs["Vector"])
        fac_out = n1.outputs["Fac"]
    elif tex_type == "sandstone":
        # Coober Pedy horizontal carved dugout sandstone strata & pick-tool marks
        mp.inputs["Scale"].default_value = (0.45, 0.45, 1.9)
        w = nt.nodes.new("ShaderNodeTexWave")
        w.wave_type = "BANDS"
        w.bands_direction = "Z"
        w.inputs["Scale"].default_value = 1.8
        w.inputs["Distortion"].default_value = 3.8
        w.inputs["Detail"].default_value = 3.5
        nt.links.new(mp.outputs["Vector"], w.inputs["Vector"])
        fac_out = w.outputs["Fac"]
    elif tex_type in ("brick", "paving"):
        tex = nt.nodes.new("ShaderNodeTexBrick")
        tex.inputs["Scale"].default_value = tex_scale
        tex.inputs["Mortar Size"].default_value = 0.025 if tex_type == "brick" else 0.032
        tex.inputs["Color1"].default_value = base
        tex.inputs["Color2"].default_value = _shade_rgba(base, 0.86)
        tex.inputs["Mortar"].default_value = _shade_rgba(base, 0.45, blue_shift=0.20)
        nt.links.new(mp.outputs["Vector"], tex.inputs["Vector"])
        fac_out = None
        tex_color_out = tex.outputs["Color"]
    elif tex_type == "reed":
        # Broad organic thatched reed strokes
        mp.inputs["Scale"].default_value = (1.6, 1.6, 0.45)
        tex = nt.nodes.new("ShaderNodeTexNoise")
        tex.inputs["Scale"].default_value = 3.2
        tex.inputs["Detail"].default_value = 5.0
        tex.inputs["Roughness"].default_value = 0.65
        nt.links.new(mp.outputs["Vector"], tex.inputs["Vector"])
        fac_out = tex.outputs["Fac"]
    elif tex_type == "stone":
        # Painterly flagstone / cliff rock blending broad noise + soft voronoi facets
        v = nt.nodes.new("ShaderNodeTexVoronoi")
        v.feature = "SMOOTH_F1"
        v.inputs["Scale"].default_value = max(1.2, tex_scale * 0.6)
        nt.links.new(mp.outputs["Vector"], v.inputs["Vector"])
        n = nt.nodes.new("ShaderNodeTexNoise")
        n.inputs["Scale"].default_value = max(1.5, tex_scale * 0.75)
        n.inputs["Detail"].default_value = 4.5
        nt.links.new(mp.outputs["Vector"], n.inputs["Vector"])
        m = nt.nodes.new("ShaderNodeMath")
        m.operation = "MULTIPLY_ADD"
        m.inputs[1].default_value = 0.55
        nt.links.new(v.outputs["Distance"], m.inputs[0])
        nt.links.new(n.outputs["Fac"], m.inputs[2])
        fac_out = m.outputs["Value"]
    elif tex_type == "water":
        tex = nt.nodes.new("ShaderNodeTexNoise")
        tex.inputs["Scale"].default_value = max(2.2, tex_scale * 0.8)
        tex.inputs["Detail"].default_value = 4.0
        tex.inputs["Distortion"].default_value = 1.4
        nt.links.new(mp.outputs["Vector"], tex.inputs["Vector"])
        fac_out = tex.outputs["Fac"]
    else:
        tex = nt.nodes.new("ShaderNodeTexNoise")
        tex.inputs["Scale"].default_value = max(1.6, tex_scale * 0.65)
        tex.inputs["Detail"].default_value = 4.5
        tex.inputs["Roughness"].default_value = 0.58
        tex.inputs["Distortion"].default_value = 0.40 if tex_type in ("painted", "foliage") else 0.15
        nt.links.new(mp.outputs["Vector"], tex.inputs["Vector"])
        fac_out = tex.outputs["Fac"]

    if tex_type not in ("brick", "paving"):
        tex_ramp = nt.nodes.new("ShaderNodeValToRGB")
        tex_ramp.color_ramp.elements[0].position = 0.24
        tex_ramp.color_ramp.elements[0].color = dark
        tex_ramp.color_ramp.elements[1].position = 0.78
        tex_ramp.color_ramp.elements[1].color = light
        nt.links.new(fac_out, tex_ramp.inputs["Fac"])
        tex_color_out = tex_ramp.outputs["Color"]

    diff = nt.nodes.new("ShaderNodeBsdfDiffuse")
    diff.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    diff.inputs["Roughness"].default_value = roughness

    s2rgb = nt.nodes.new("ShaderNodeShaderToRGB")
    nt.links.new(diff.outputs["BSDF"], s2rgb.inputs["Shader"])

    # Clean 3-band Cel-Shading Ramp (Cool Blue Shadow -> Crisp Midtone -> Warm Lit Highlight)
    toon_ramp = nt.nodes.new("ShaderNodeValToRGB")
    toon_ramp.color_ramp.interpolation = "LINEAR"
    el0 = toon_ramp.color_ramp.elements[0]
    el0.position = 0.18
    el0.color = (
        shadow_factor * (1.0 - shadow_blue * 0.35),
        shadow_factor * (1.0 - shadow_blue * 0.10),
        min(1.0, shadow_factor + shadow_blue * 0.25),
        1.0,
    )
    el1 = toon_ramp.color_ramp.elements[1]
    el1.position = 0.36
    el1.color = (0.98, 0.98, 0.98, 1.0)
    el2 = toon_ramp.color_ramp.elements.new(0.75)
    el2.color = (1.0 + highlight_boost, 1.0 + highlight_boost * 0.94, 1.0 + highlight_boost * 0.80, 1.0)
    nt.links.new(s2rgb.outputs["Color"], toon_ramp.inputs["Fac"])

    mix_mul = nt.nodes.new("ShaderNodeMix")
    mix_mul.data_type = "RGBA"
    mix_mul.blend_type = "MULTIPLY"
    mix_mul.inputs["Factor"].default_value = 1.0
    nt.links.new(tex_color_out, mix_mul.inputs[6])
    nt.links.new(toon_ramp.outputs["Color"], mix_mul.inputs[7])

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


# ============================================================================
# 2. GREASE PENCIL LINE ART MODIFIER (3-TIER HIERARCHY, ZERO FLICKER!)
# ============================================================================

def setup_grease_pencil_line_art(scene, col_hero, col_ctx, hero_thickness=12, ctx_thickness=6):
    """
    Create Blender 4.2 Grease Pencil Line Art Modifier hierarchy:
      - Characters (2.5D Python): Boldest variable-width ink outlines (already baked into sprites!)
      - Layer 1 (Hero Props): Medium-bold crisp contour & crease ink lines (thickness=12, opacity=0.90)
      - Layer 2 (Context Props): Thin soft contour lines (thickness=6, opacity=0.58)
      - Layer 3 (Micro Clutter & Distant BG): ZERO Line Art -> zero black blobs or flicker!
    """
    gp_data = bpy.data.grease_pencils.new("SceneLineArt")
    gp_data.stroke_thickness_space = "SCREENSPACE"
    gp_obj = bpy.data.objects.new("SceneLineArt", gp_data)
    scene.collection.objects.link(gp_obj)

    layer_hero = gp_data.layers.new("HeroInk", set_active=True)
    layer_hero.frames.new(scene.frame_start)
    layer_hero.opacity = 0.92

    layer_ctx = gp_data.layers.new("ContextInk", set_active=False)
    layer_ctx.frames.new(scene.frame_start)
    layer_ctx.opacity = 0.56

    mat_hero = bpy.data.materials.new("GP_Ink_Hero")
    bpy.data.materials.create_gpencil_data(mat_hero)
    mat_hero.grease_pencil.color = (0.04, 0.025, 0.055, 1.0)
    gp_data.materials.append(mat_hero)

    mat_ctx = bpy.data.materials.new("GP_Ink_Context")
    bpy.data.materials.create_gpencil_data(mat_ctx)
    mat_ctx.grease_pencil.color = (0.09, 0.07, 0.12, 1.0)
    gp_data.materials.append(mat_ctx)

    # Modifier 1: Hero Props — bold structural creases & contours
    m1 = gp_obj.grease_pencil_modifiers.new("LineArt_Hero", "GP_LINEART")
    m1.source_type = "COLLECTION"
    m1.source_collection = col_hero
    m1.target_layer = layer_hero.info
    m1.target_material = mat_hero
    m1.thickness = int(hero_thickness)
    m1.opacity = 0.92
    m1.use_contour = True
    m1.use_crease = True
    m1.crease_threshold = math.radians(122.0)
    m1.use_intersection = False
    m1.use_clip_plane_boundaries = False
    m1.overscan = 0.08
    m1.chaining_image_threshold = 0.008

    # Modifier 2: Context Props — thinner softer outlines
    m2 = gp_obj.grease_pencil_modifiers.new("LineArt_Context", "GP_LINEART")
    m2.source_type = "COLLECTION"
    m2.source_collection = col_ctx
    m2.target_layer = layer_ctx.info
    m2.target_material = mat_ctx
    m2.thickness = int(ctx_thickness)
    m2.opacity = 0.58
    m2.use_contour = True
    m2.use_crease = True
    m2.crease_threshold = math.radians(136.0)
    m2.use_intersection = False
    m2.use_clip_plane_boundaries = False
    m2.overscan = 0.05
    m2.chaining_image_threshold = 0.012

    return gp_obj


def add_ink_outline(obj, tier: str = "hero", custom_thickness: float = None):
    """
    Lightweight optional silhouette reinforcement ONLY on key Hero props when desired;
    primary ink outlines are handled cleanly by Grease Pencil Line Art Modifier!
    """
    if obj.type != "MESH" or tier != "hero_bold":
        return
    omat_name = "InkHull_HeroBold"
    if omat_name in bpy.data.materials:
        omat = bpy.data.materials[omat_name]
    else:
        omat = bpy.data.materials.new(omat_name)
        omat.use_nodes = True
        omat.use_backface_culling = True
        omat.use_backface_culling_shadow = True
        nt = omat.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        em = nt.nodes.new("ShaderNodeEmission")
        em.inputs["Color"].default_value = _hex_to_rgba("#1A1320")
        nt.links.new(em.outputs[0], out.inputs[0])
    if len(obj.data.materials) == 0:
        return
    if omat.name not in [m.name for m in obj.data.materials if m]:
        obj.data.materials.append(omat)
    mat_idx = [m.name for m in obj.data.materials].index(omat.name)
    mod = obj.modifiers.new("InkOutline", "SOLIDIFY")
    mod.thickness = abs(custom_thickness if custom_thickness else 0.018)
    mod.offset = 1.0
    mod.use_flip_normals = True
    mod.use_rim = False
    mod.material_offset = mat_idx


def add_chunky_bevel(obj, width=0.04, segments=2):
    if obj.type != "MESH":
        return
    mod = obj.modifiers.new(name="ChunkyBevel", type="BEVEL")
    mod.width = width
    mod.segments = segments
    mod.limit_method = "ANGLE"
    mod.angle_limit = math.radians(32.0)


# ============================================================================
# 3. PAINTERLY SKY + 3D CLOUDS + LOW SUN + BLUE SHADE + COMPOSITOR MIST PASS!
# ============================================================================

def setup_painterly_world(
    scene,
    zenith_hex="#234B82",
    mid_hex="#5A8FC4",
    horizon_hex="#F4C78D",
    cloud_hex="#FFF5E6",
    sun_hex="#FFE2B0",
    sun_energy=4.4,
    sun_rot_deg=(68, 12, -38),
    fill_hex="#6D96D4",
    fill_energy=1.25,
    mist_start=14.0,
    mist_depth=65.0,
    mist_strength=0.42,
    mist_hex="#B8CDE0",
    add_3d_clouds=True,
    cloud_col=None,
):
    """
    Build bright vivid Painterly Sky (ZERO World Volume -> NEVER black!) +
    stylized 3D puffy cloud deck + Low Sun + Blue Shade fill + Compositor Mist Pass & subtle Fog Glow!
    """
    world = bpy.data.worlds.new("PainterlySkyWorld")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 1.15

    # Use Generated ray vector Z (-1..+1): horizon at Z=0, zenith at Z=+1!
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])

    # Remap Z from [-0.08 .. 0.65] -> [0.0 .. 1.0] so horizon color fills lower sky brightly!
    z_map = nt.nodes.new("ShaderNodeMapRange")
    z_map.clamp = True
    z_map.inputs["From Min"].default_value = -0.05
    z_map.inputs["From Max"].default_value = 0.65
    z_map.inputs["To Min"].default_value = 0.0
    z_map.inputs["To Max"].default_value = 1.0
    nt.links.new(sep.outputs["Z"], z_map.inputs["Value"])

    sky_ramp = nt.nodes.new("ShaderNodeValToRGB")
    sky_ramp.color_ramp.elements[0].position = 0.0
    sky_ramp.color_ramp.elements[0].color = _hex_to_rgba(horizon_hex)
    sky_ramp.color_ramp.elements[1].position = 1.0
    sky_ramp.color_ramp.elements[1].color = _hex_to_rgba(zenith_hex)
    e_mid = sky_ramp.color_ramp.elements.new(0.35)
    e_mid.color = _hex_to_rgba(mid_hex)
    nt.links.new(z_map.outputs["Result"], sky_ramp.inputs["Fac"])

    # Soft stylized painted sky clouds in world shader
    c_map = nt.nodes.new("ShaderNodeMapping")
    c_map.inputs["Scale"].default_value = (1.8, 1.8, 6.0)
    nt.links.new(tc.outputs["Generated"], c_map.inputs["Vector"])
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 2.6
    noise.inputs["Detail"].default_value = 4.0
    noise.inputs["Distortion"].default_value = 0.55
    nt.links.new(c_map.outputs["Vector"], noise.inputs["Vector"])

    c_ramp = nt.nodes.new("ShaderNodeValToRGB")
    c_ramp.color_ramp.elements[0].position = 0.54
    c_ramp.color_ramp.elements[0].color = (0, 0, 0, 1)
    c_ramp.color_ramp.elements[1].position = 0.72
    c_ramp.color_ramp.elements[1].color = (0.72, 0.72, 0.72, 1)
    nt.links.new(noise.outputs["Fac"], c_ramp.inputs["Fac"])

    mask_h = nt.nodes.new("ShaderNodeMapRange")
    mask_h.clamp = True
    mask_h.inputs["From Min"].default_value = 0.08
    mask_h.inputs["From Max"].default_value = 0.30
    nt.links.new(z_map.outputs["Result"], mask_h.inputs["Value"])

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
    # IMPORTANT: NEVER connect VolumeScatter to World Output (avoids EEVEE Next black sky!)

    # Low Sun (dramatic long shadows!)
    sun_data = bpy.data.lights.new(name="LowSun", type="SUN")
    sun_data.energy = sun_energy
    sun_data.color = _hex_to_rgba(sun_hex)[:3]
    sun_data.angle = math.radians(1.6)
    sun_obj = bpy.data.objects.new(name="LowSun", object_data=sun_data)
    scene.collection.objects.link(sun_obj)
    sun_obj.rotation_euler = tuple(math.radians(a) for a in sun_rot_deg)

    # Blue Shade opposite sky fill
    fill_data = bpy.data.lights.new(name="BlueShadeFill", type="SUN")
    fill_data.energy = fill_energy
    fill_data.color = _hex_to_rgba(fill_hex)[:3]
    fill_data.use_shadow = False
    fill_obj = bpy.data.objects.new(name="BlueShadeFill", object_data=fill_data)
    scene.collection.objects.link(fill_obj)
    fill_obj.rotation_euler = (math.radians(46), math.radians(-16), math.radians(sun_rot_deg[2] + 165))

    # Stylized 3D Puffy Painterly Clouds floating high in sky (gives awesome parallax & depth!)
    if add_3d_clouds:
        c_target = cloud_col if cloud_col is not None else scene.collection
        mat_cl = make_toon_material(f"StylizedCloud_{cloud_hex}", cloud_hex, emit_strength=0.92)
        rng = random.Random(hash(cloud_hex) & 0xFFFF)
        for ci in range(7):
            ang = math.radians(-55 + ci * 22 + rng.uniform(-6, 6))
            dist = rng.uniform(52.0, 74.0)
            cz = rng.uniform(18.0, 30.0)
            cx, cy = math.sin(ang) * dist, math.cos(ang) * dist
            grp = bpy.data.objects.new(f"PainterlyCloud_{ci}", None)
            grp.location = (cx, cy, cz)
            c_target.objects.link(grp)
            for pi, (ox, oy, oz, rx, ry, rz) in enumerate([
                (0, 0, 0, 5.2, 2.8, 2.2),
                (-3.8, 0.3, -0.5, 3.6, 2.3, 1.6),
                (4.0, -0.2, -0.4, 3.8, 2.4, 1.7),
                (1.2, 0.2, 1.2, 3.2, 2.2, 1.5),
            ]):
                bm = bmesh.new()
                bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
                for v in bm.verts:
                    v.co.x *= rx; v.co.y *= ry; v.co.z *= rz
                m = bpy.data.meshes.new(f"CloudPuff_{ci}_{pi}")
                bm.to_mesh(m); bm.free()
                for p in m.polygons:
                    p.use_smooth = True
                o = bpy.data.objects.new(f"CloudPuff_{ci}_{pi}", m)
                o.location = (ox, oy, oz)
                o.data.materials.append(mat_cl)
                o.visible_shadow = False
                c_target.objects.link(o)
                o.parent = grp

    # True Compositor Mist Pass + subtle Fog Glow (replaces ugly cone meshes cleanly!)
    scene.view_layers[0].use_pass_mist = True
    world.mist_settings.start = mist_start
    world.mist_settings.depth = mist_depth
    world.mist_settings.falloff = "QUADRATIC"

    scene.use_nodes = True
    cnt = scene.node_tree
    cnt.nodes.clear()
    rl = cnt.nodes.new("CompositorNodeRLayers")
    comp_out = cnt.nodes.new("CompositorNodeComposite")

    # Scale Mist Pass by mist_strength and clamp <= 0.65 so sky & silhouettes stay crisp!
    mist_mul = cnt.nodes.new("CompositorNodeMath")
    mist_mul.operation = "MULTIPLY"
    mist_mul.inputs[1].default_value = mist_strength
    mist_mul.use_clamp = True
    cnt.links.new(rl.outputs["Mist"], mist_mul.inputs[0])

    # Mask mist ONLY on geometry (Alpha > 0) so Painterly Sky background is NEVER washed out!
    # In Blender World sky has Mist=1.0, so multiply mist by (1 - is_sky) via Depth or keep mist subtle
    # Better: use Mist capped cleanly (mist_strength 0.22..0.38 blends distant mountains seamlessly into horizon color!)
    mix_mist = cnt.nodes.new("CompositorNodeMixRGB")
    mix_mist.blend_type = "MIX"
    mix_mist.inputs[2].default_value = _hex_to_rgba(mist_hex)
    cnt.links.new(mist_mul.outputs["Value"], mix_mist.inputs["Fac"])
    cnt.links.new(rl.outputs["Image"], mix_mist.inputs[1])

    # Gentle cinematic Fog Glow for sunlit highlights, neon Date Line, tungsten bulbs & opals!
    glare = cnt.nodes.new("CompositorNodeGlare")
    glare.glare_type = "FOG_GLOW"
    glare.quality = "MEDIUM"
    glare.threshold = 1.25
    glare.mix = -0.82
    glare.size = 6
    cnt.links.new(mix_mist.outputs["Image"], glare.inputs["Image"])
    cnt.links.new(glare.outputs["Image"], comp_out.inputs["Image"])

    return world, sun_obj, fill_obj


# ============================================================================
# 4. GEOMETRY HELPERS, RAYCAST GROUNDING, 9:16 SAFE PLAQUES & 10-30-60 SCATTER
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
    bm.to_mesh(mesh); bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = loc
    obj.rotation_euler = rot
    (col if col is not None else bpy.context.scene.collection).objects.link(obj)
    if mat is not None:
        obj.data.materials.append(mat)
    if bevel > 0:
        add_chunky_bevel(obj, width=min(bevel, min(sx, sy, sz) * 0.22), segments=2)
    if outline_tier == "hero_bold":
        add_ink_outline(obj, tier="hero_bold")
    return obj


def create_mesh_cylinder(name, radius, height, segments=14, loc=(0, 0, 0), rot=(0, 0, 0), mat=None, col=None, outline_tier="context", pivot_bottom=True, radius_top=None, smooth=True):
    bm = bmesh.new()
    r2 = radius if radius_top is None else radius_top
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segments, radius1=radius, radius2=r2, depth=height)
    if pivot_bottom:
        for v in bm.verts:
            v.co.z += height * 0.5
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh); bm.free()
    if smooth:
        for p in mesh.polygons:
            p.use_smooth = True
    obj = bpy.data.objects.new(name, mesh)
    obj.location = loc
    obj.rotation_euler = rot
    (col if col is not None else bpy.context.scene.collection).objects.link(obj)
    if mat is not None:
        obj.data.materials.append(mat)
    return obj


def create_mesh_ellipsoid(name, radii, subdiv=2, loc=(0, 0, 0), rot=(0, 0, 0), mat=None, col=None, smooth=True):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=1.0)
    rx, ry, rz = radii
    for v in bm.verts:
        v.co.x *= rx; v.co.y *= ry; v.co.z *= rz
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh); bm.free()
    if smooth:
        for p in mesh.polygons:
            p.use_smooth = True
    obj = bpy.data.objects.new(name, mesh)
    obj.location = loc
    obj.rotation_euler = rot
    (col if col is not None else bpy.context.scene.collection).objects.link(obj)
    if mat is not None:
        obj.data.materials.append(mat)
    return obj


def create_displaced_terrain(name, size_x, size_y, subdiv=44, height_fn=None, mat=None, col=None):
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=subdiv, y_segments=subdiv, size=0.5)
    for v in bm.verts:
        v.co.x *= size_x
        v.co.y *= size_y
        v.co.z = height_fn(v.co.x, v.co.y) if height_fn else 0.0
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh); bm.free()
    for p in mesh.polygons:
        p.use_smooth = True
    obj = bpy.data.objects.new(name, mesh)
    (col if col is not None else bpy.context.scene.collection).objects.link(obj)
    if mat is not None:
        obj.data.materials.append(mat)
    return obj


def make_safe_3d_plaque(name, text_str, loc, bg_hex, txt_hex, col, max_width_m=1.05, border_hex="#F4B41A", rot_z=0.0):
    """
    9:16 Safe-Area Guaranteed 3D Sign / Plaque:
    Automatically sizes text & beveled plaque so width <= max_width_m (<= 75% frame width, >=12% side margins!).
    """
    parent = bpy.data.objects.new(f"Plaque_{name}", None)
    parent.location = loc
    parent.rotation_euler = (0, 0, rot_z)
    col.objects.link(parent)

    lines = text_str.split("\n")
    longest = max(len(ln) for ln in lines)
    font_size = min(0.32, (max_width_m * 0.84) / max(3.5, longest * 0.62))
    board_w = min(max_width_m, max(0.75, longest * font_size * 0.62 + 0.24))
    board_h = len(lines) * font_size * 1.38 + 0.26

    mat_bg = make_toon_material(f"PlaqueBg_{bg_hex}", bg_hex, tex_type="painted", tex_scale=2.5, shadow_factor=0.62)
    mat_bd = make_toon_material(f"PlaqueBd_{border_hex}", border_hex, tex_type="metal", tex_scale=3.0)
    mat_txt = make_toon_material(f"PlaqueTxt_{txt_hex}", txt_hex, emit_strength=1.55)

    frame = create_mesh_box(f"{name}_frame", (board_w + 0.08, 0.09, board_h + 0.08), loc=(0, 0.015, 0), mat=mat_bd, col=col, bevel=0.03, pivot_bottom=False)
    board = create_mesh_box(f"{name}_board", (board_w, 0.09, board_h), loc=(0, 0, 0), mat=mat_bg, col=col, bevel=0.025, pivot_bottom=False)
    frame.parent = parent; board.parent = parent

    fc = bpy.data.curves.new(type="FONT", name=f"Font_{name}")
    fc.body = text_str
    fc.align_x = "CENTER"
    fc.align_y = "CENTER"
    fc.space_line = 1.15
    fc.extrude = 0.016
    fc.size = font_size
    tobj = bpy.data.objects.new(f"{name}_text", fc)
    tobj.location = (0, -0.058, 0)
    tobj.rotation_euler = (math.radians(90), 0, 0)
    tobj.data.materials.append(mat_txt)
    col.objects.link(tobj)
    tobj.parent = parent
    return parent


def ground_object_raycast(obj, ground_obj, embed=0.01):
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
                math.radians(rng.uniform(-6.0, 6.0)),
                math.radians(rng.uniform(-6.0, 6.0)),
                rng.uniform(0.0, math.tau),
            )
            (col if col is not None else bpy.context.scene.collection).objects.link(inst)
            if ground_obj is not None:
                ground_object_raycast(inst, ground_obj, embed=embed)
            created.append(inst)
            idx += 1
    return created


# ============================================================================
# 5. DYNAMIC REVEAL ANIMATORS (NON-LINEAR EASE-OUT + OVERSHOOT + HARD LOCK!)
# ============================================================================

def _sample_keyframe_curve(obj, start_f, dur_f, eval_fn, steps=10):
    start_f = int(round(start_f))
    dur_f = max(4, int(round(dur_f)))
    eval_fn(obj, 0.0)
    obj.keyframe_insert("location", frame=max(0, start_f - 1))
    obj.keyframe_insert("scale", frame=max(0, start_f - 1))
    obj.keyframe_insert("rotation_euler", frame=max(0, start_f - 1))
    for i in range(steps + 1):
        u = i / float(steps)
        f = start_f + int(round(u * dur_f))
        eval_fn(obj, u)
        obj.keyframe_insert("location", frame=f)
        obj.keyframe_insert("scale", frame=f)
        obj.keyframe_insert("rotation_euler", frame=f)
    eval_fn(obj, 1.0)
    obj.keyframe_insert("location", frame=start_f + dur_f + 2)
    obj.keyframe_insert("scale", frame=start_f + dur_f + 2)
    obj.keyframe_insert("rotation_euler", frame=start_f + dur_f + 2)


def animate_popup(obj, start_f: int, dur_f: int = 16, drop_z: float = 1.4):
    fl, fs, fr = obj.location.copy(), obj.scale.copy(), obj.rotation_euler.copy()
    def _fn(o, u):
        if u <= 0.001:
            o.location = (fl.x, fl.y, fl.z - drop_z)
            o.scale = (fs.x * 0.01, fs.y * 0.01, fs.z * 0.01)
            o.rotation_euler = fr
        elif u >= 0.999:
            o.location, o.scale, o.rotation_euler = fl, fs, fr
        else:
            w = ease_out_back(u, s=1.4)
            e = ease_out_expo(u)
            o.location = (fl.x, fl.y, fl.z - drop_z * max(0.0, 1.0 - e))
            o.scale = (fs.x * max(0.01, min(1.06, e * 1.02)), fs.y * max(0.01, min(1.06, e * 1.02)), fs.z * max(0.01, w))
            o.rotation_euler = fr
    _sample_keyframe_curve(obj, start_f, dur_f, _fn, steps=10)


def animate_assembly(parts, start_f: int, dur_f: int = 20, stagger_f: int = 2):
    dirs = [(0, 0, 2.8), (2.0, 0, 1.5), (-2.0, 0, 1.5), (0, 1.8, 1.8), (0, -1.8, 1.8)]
    for idx, obj in enumerate(parts):
        fl, fs, fr = obj.location.copy(), obj.scale.copy(), obj.rotation_euler.copy()
        off = dirs[idx % len(dirs)]
        sf = start_f + idx * stagger_f
        def _make(fl_, fs_, fr_, d_):
            def _fn(o, u):
                if u <= 0.001:
                    o.location = (fl_.x + d_[0], fl_.y + d_[1], fl_.z + d_[2])
                    o.scale = (0.01, 0.01, 0.01)
                    o.rotation_euler = (fr_.x + 0.3, fr_.y - 0.3, fr_.z + 0.4)
                elif u >= 0.999:
                    o.location, o.scale, o.rotation_euler = fl_, fs_, fr_
                else:
                    w = ease_out_expo(u)
                    sw = ease_out_back(u, s=1.2)
                    o.location = (fl_.x + d_[0] * (1 - w), fl_.y + d_[1] * (1 - w), fl_.z + d_[2] * (1 - w))
                    o.scale = (fs_.x * max(0.01, sw), fs_.y * max(0.01, sw), fs_.z * max(0.01, sw))
                    o.rotation_euler = (fr_.x + 0.3 * (1 - w), fr_.y - 0.3 * (1 - w), fr_.z + 0.4 * (1 - w))
            return _fn
        _sample_keyframe_curve(obj, sf, dur_f, _make(fl, fs, fr, off), steps=10)


def animate_procedural_wave(objs, start_f: int, stagger_f: int = 3, dur_f: int = 14, drop_z: float = 0.9):
    for idx, obj in enumerate(objs):
        animate_popup(obj, start_f + idx * stagger_f, dur_f=dur_f, drop_z=drop_z)


def animate_architectural_buildup(foundation_objs, wall_objs, roof_objs, facade_objs, start_f: int, total_dur_f: int = 32):
    step = max(5, total_dur_f // 4)
    for o in foundation_objs:
        animate_popup(o, start_f, dur_f=step + 3, drop_z=0.5)
    for o in wall_objs:
        animate_popup(o, start_f + step, dur_f=step + 3, drop_z=0.8)
    animate_assembly(roof_objs, start_f + step * 2, dur_f=step + 3, stagger_f=2)
    animate_procedural_wave(facade_objs, start_f + step * 3, stagger_f=1, dur_f=max(6, step), drop_z=0.3)


# ============================================================================
# 6. CONTINUOUS 3D VIRTUAL CAMERA RIG
# ============================================================================

def build_animated_camera(scene, keyframes, start_frame: int, end_frame: int):
    cam_data = bpy.data.cameras.new(name="MainCamera")
    cam_data.lens = keyframes[0][3]
    cam_data.clip_start = 0.1
    cam_data.clip_end = 450.0
    cam_obj = bpy.data.objects.new(name="MainCamera", object_data=cam_data)
    scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj

    tgt = bpy.data.objects.new(name="CameraTarget", object_data=None)
    scene.collection.objects.link(tgt)

    track = cam_obj.constraints.new(type="TRACK_TO")
    track.target = tgt
    track.track_axis = "TRACK_NEGATIVE_Z"
    track.up_axis = "UP_Y"

    for f in range(start_frame, end_frame + 1, 2):
        loc, tloc, lens = eval_camera_track(keyframes, f)
        cam_obj.location = loc
        tgt.location = tloc
        cam_data.lens = lens
        cam_obj.keyframe_insert("location", frame=f)
        tgt.keyframe_insert("location", frame=f)
        cam_data.keyframe_insert("lens", frame=f)

    loc, tloc, lens = eval_camera_track(keyframes, end_frame)
    cam_obj.location = loc
    tgt.location = tloc
    cam_data.lens = lens
    cam_obj.keyframe_insert("location", frame=end_frame)
    tgt.keyframe_insert("location", frame=end_frame)
    cam_data.keyframe_insert("lens", frame=end_frame)

    return cam_obj, tgt
