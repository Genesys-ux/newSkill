"""
asset_loader.py — Production Blender 4.2 glTF/GLB Asset Importer, Cel-Shade Overrider & Instancer
Reads `assets/catalog.json` and provides:
  - `import_asset(...)` with `apply_cel_shade=True` (converts imported PBR/Principled materials to
    deep anime Cel-Shade + Ambient Occlusion contact shadows while preserving textures & colors!)
  - Automatic bounding-box normalization (centered X/Y, grounded precisely at min Z = 0.0, scaled to `default_height_m`)
  - True Blender mesh-data instancing via prototype caching (zero duplicate geometry on repeated trees/rocks/bushes!)
  - Precision `ray_cast` ground snapping onto terrain meshes (ZERO floating or clipping!)
  - `scatter_asset_instances(...)` for repeating trees, rocks, shrubs, grass & pebbles with random Z rotation
    and `0.85..1.15` scale variation!
  - Full support for rigged/animated `.glb` models (`keep_armature=True`, e.g., `deer`, `stag`, `husky`)!
"""

from __future__ import annotations

import json
import math
import os
import random
import bpy
from mathutils import Vector

from style_engine import _hex_to_rgba, _shade_rgba, ensure_collection, ground_object_raycast

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CATALOG_PATH = os.path.join(ROOT, "assets", "catalog.json")

_CATALOG_CACHE: dict | None = None
# Per-scene prototype cache (reset automatically whenever Blender scene/file resets!)
_PROTO_CACHE: dict[tuple, dict] = {}
_LAST_SCENE_ID: int | None = None


def _ensure_cache_fresh():
    global _PROTO_CACHE, _LAST_SCENE_ID
    sc_id = bpy.context.scene.as_pointer() if bpy.context.scene else None
    if sc_id != _LAST_SCENE_ID:
        _PROTO_CACHE = {}
        _LAST_SCENE_ID = sc_id
    else:
        # Also prune any stale references if scene was reset via read_factory_settings
        if "_AssetPrototypes" not in bpy.data.collections and _PROTO_CACHE:
            _PROTO_CACHE = {}


def load_catalog() -> dict:
    global _CATALOG_CACHE
    if _CATALOG_CACHE is None:
        if not os.path.exists(CATALOG_PATH):
            raise FileNotFoundError(f"Asset catalog not found: {CATALOG_PATH}")
        with open(CATALOG_PATH, "r", encoding="utf-8") as fh:
            _CATALOG_CACHE = json.load(fh)
    return _CATALOG_CACHE


def get_asset_info(key: str) -> dict:
    cat = load_catalog()
    by_key = cat.get("by_key", {})
    if key in by_key:
        return by_key[key]
    # Fallback: search variants_grouped
    vg = cat.get("variants_grouped", {})
    if key in vg and vg[key]:
        return by_key[vg[key][0]]
    raise KeyError(f"Asset key '{key}' not found in {CATALOG_PATH}")


def get_variant_keys(base_slug: str) -> list[str]:
    cat = load_catalog()
    vg = cat.get("variants_grouped", {})
    if base_slug in vg:
        return list(vg[base_slug])
    if base_slug in cat.get("by_key", {}):
        return [base_slug]
    return []


# ============================================================================
# 1. CEL-SHADE MATERIAL OVERRIDE (PRESERVES GLTF TEXTURES & BASE COLORS!)
# ============================================================================

def convert_material_to_cel_shade(
    mat,
    tint_hex: str | None = None,
    tint_strength: float = 0.0,
    shadow_factor: float = 0.30,
    shadow_blue: float = 0.52,
    highlight_boost: float = 0.22,
    ao_strength: float = 0.34,
):
    """
    Convert any imported glTF Principled BSDF material into our studio Stylized Cel-Shaded shader
    (Diffuse BSDF -> ShaderToRGB -> Deep Cool Blue-Violet 3-step ColorRamp + Ambient Occlusion),
    preserving any embedded Image Texture or original Base Color RGBA!
    """
    if mat is None:
        return None
    mat.use_nodes = True
    nt = mat.node_tree

    # Extract original Base Color value or Image Texture from existing Principled BSDF
    base_rgba = (0.72, 0.72, 0.72, 1.0)
    src_image = None
    alpha_val = 1.0
    is_emissive = False
    emit_rgba = (0.0, 0.0, 0.0, 1.0)
    emit_strength = 0.0

    for node in nt.nodes:
        if node.type == "BSDF_PRINCIPLED":
            bc_in = node.inputs.get("Base Color")
            if bc_in:
                if bc_in.is_linked:
                    from_node = bc_in.links[0].from_node
                    if from_node.type == "TEX_IMAGE" and from_node.image:
                        src_image = from_node.image
                    else:
                        # Walk one hop back if connected via Mix/Multiply/VertexColor
                        for inp in from_node.inputs:
                            if inp.is_linked and inp.links[0].from_node.type == "TEX_IMAGE":
                                src_image = inp.links[0].from_node.image
                                break
                else:
                    base_rgba = tuple(bc_in.default_value)
            al_in = node.inputs.get("Alpha")
            if al_in and not al_in.is_linked:
                alpha_val = float(al_in.default_value)
            em_s = node.inputs.get("Emission Strength")
            em_c = node.inputs.get("Emission Color")
            if em_s and not em_s.is_linked and float(em_s.default_value) > 0.4:
                is_emissive = True
                emit_strength = float(em_s.default_value)
                if em_c and not em_c.is_linked:
                    emit_rgba = tuple(em_c.default_value)
            break

    if src_image is None:
        for node in nt.nodes:
            if node.type == "TEX_IMAGE" and node.image and "normal" not in node.image.name.lower() and "rough" not in node.image.name.lower():
                src_image = node.image
                break

    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (960, 0)

    if is_emissive and max(emit_rgba[:3]) > 0.1:
        em = nt.nodes.new("ShaderNodeEmission")
        em.inputs["Color"].default_value = emit_rgba
        em.inputs["Strength"].default_value = min(3.2, max(1.2, emit_strength))
        nt.links.new(em.outputs[0], out.inputs["Surface"])
        return mat

    # Base Albedo Source (Image Texture or solid Base Color) + optional artistic scene tint
    if src_image is not None:
        tex_img = nt.nodes.new("ShaderNodeTexImage")
        tex_img.image = src_image
        albedo_out = tex_img.outputs["Color"]
        tex_alpha_out = tex_img.outputs["Alpha"]
    else:
        rgb_node = nt.nodes.new("ShaderNodeRGB")
        rgb_node.outputs["Color"].default_value = base_rgba
        albedo_out = rgb_node.outputs["Color"]
        tex_alpha_out = None

    if tint_hex and tint_strength > 0.001:
        mix_tint = nt.nodes.new("ShaderNodeMix")
        mix_tint.data_type = "RGBA"
        mix_tint.blend_type = "MIX"
        mix_tint.inputs["Factor"].default_value = min(1.0, max(0.0, tint_strength))
        mix_tint.inputs[7].default_value = _hex_to_rgba(tint_hex)
        nt.links.new(albedo_out, mix_tint.inputs[6])
        albedo_out = mix_tint.outputs[2]

    # Subtle color vibrancy boost so imported glTF assets stay rich & saturated!
    hsv = nt.nodes.new("ShaderNodeHueSaturation")
    hsv.inputs["Saturation"].default_value = 1.12
    hsv.inputs["Value"].default_value = 1.02
    nt.links.new(albedo_out, hsv.inputs["Color"])
    albedo_out = hsv.outputs["Color"]

    # Diffuse BSDF -> ShaderToRGB -> Deep Cool Blue-Violet 3-Step Anime Cel Ramp
    diff = nt.nodes.new("ShaderNodeBsdfDiffuse")
    diff.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    diff.inputs["Roughness"].default_value = 0.72

    s2rgb = nt.nodes.new("ShaderNodeShaderToRGB")
    nt.links.new(diff.outputs["BSDF"], s2rgb.inputs["Shader"])

    toon_ramp = nt.nodes.new("ShaderNodeValToRGB")
    toon_ramp.color_ramp.interpolation = "LINEAR"
    el0 = toon_ramp.color_ramp.elements[0]
    el0.position = 0.28
    sf = max(0.18, min(0.55, shadow_factor))
    el0.color = (
        sf * (1.0 - shadow_blue * 0.38),
        sf * (1.0 - shadow_blue * 0.22),
        min(0.85, sf * 1.15 + shadow_blue * 0.16),
        1.0,
    )
    el1 = toon_ramp.color_ramp.elements[1]
    el1.position = 0.38
    el1.color = (0.98, 0.98, 0.98, 1.0)
    el2 = toon_ramp.color_ramp.elements.new(0.76)
    el2.color = (1.0 + highlight_boost, 1.0 + highlight_boost * 0.94, 1.0 + highlight_boost * 0.80, 1.0)
    nt.links.new(s2rgb.outputs["Color"], toon_ramp.inputs["Fac"])

    # Real Ambient Occlusion contact shadows & crevice depth
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 8
    ao.inputs["Distance"].default_value = 0.85
    ao_ramp = nt.nodes.new("ShaderNodeValToRGB")
    ao_ramp.color_ramp.elements[0].position = 0.18
    ao_ramp.color_ramp.elements[0].color = (0.24, 0.22, 0.38, 1.0)
    ao_ramp.color_ramp.elements[1].position = 0.92
    ao_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(ao.outputs["AO"], ao_ramp.inputs["Fac"])

    mix_cel = nt.nodes.new("ShaderNodeMix")
    mix_cel.data_type = "RGBA"
    mix_cel.blend_type = "MULTIPLY"
    mix_cel.inputs["Factor"].default_value = 1.0
    nt.links.new(albedo_out, mix_cel.inputs[6])
    nt.links.new(toon_ramp.outputs["Color"], mix_cel.inputs[7])

    mix_ao = nt.nodes.new("ShaderNodeMix")
    mix_ao.data_type = "RGBA"
    mix_ao.blend_type = "MULTIPLY"
    mix_ao.inputs["Factor"].default_value = ao_strength
    nt.links.new(mix_cel.outputs[2], mix_ao.inputs[6])
    nt.links.new(ao_ramp.outputs["Color"], mix_ao.inputs[7])

    # Handle alpha cutout cleanly if alpha < 0.98 or image alpha-clipped foliage
    if alpha_val < 0.98:
        em_out = nt.nodes.new("ShaderNodeEmission")
        em_out.inputs["Strength"].default_value = 1.0
        nt.links.new(mix_ao.outputs[2], em_out.inputs["Color"])
        tr = nt.nodes.new("ShaderNodeBsdfTransparent")
        mix_a = nt.nodes.new("ShaderNodeMixShader")
        mix_a.inputs["Fac"].default_value = alpha_val
        nt.links.new(tr.outputs[0], mix_a.inputs[1])
        nt.links.new(em_out.outputs[0], mix_a.inputs[2])
        nt.links.new(mix_a.outputs[0], out.inputs["Surface"])
        mat.surface_render_method = "BLENDED"
    else:
        nt.links.new(mix_ao.outputs[2], out.inputs["Surface"])

    return mat


def _apply_cel_to_objects(objs, tint_hex=None, tint_strength=0.0, tint_material_filter=None, shadow_factor=0.30, shadow_blue=0.52, ao_strength=0.34):
    """Apply cel-shade override to every material slot on imported mesh objects (duplicating shared materials when tinted)."""
    converted = {}
    for obj in objs:
        if obj.type != "MESH" or not obj.data:
            continue
        for idx, slot in enumerate(obj.material_slots):
            mat = slot.material
            if mat is None:
                continue
            use_tint = tint_hex
            use_str = tint_strength
            if tint_material_filter and use_tint:
                if not any(kw in mat.name.lower() for kw in tint_material_filter):
                    use_tint = None
                    use_str = 0.0
            ckey = (mat.name, use_tint, round(use_str, 3))
            if ckey not in converted:
                target_mat = mat.copy() if (use_tint and use_str > 0.001) else mat
                if use_tint and use_str > 0.001:
                    target_mat.name = f"{mat.name}_Cel_{use_tint.lstrip('#')}"
                convert_material_to_cel_shade(
                    target_mat,
                    tint_hex=use_tint,
                    tint_strength=use_str,
                    shadow_factor=shadow_factor,
                    shadow_blue=shadow_blue,
                    ao_strength=ao_strength,
                )
                converted[ckey] = target_mat
            obj.data.materials[idx] = converted[ckey]


def _world_bbox_of_meshes(mesh_objs) -> tuple[Vector, Vector]:
    """Compute tight evaluated world-space min/max bounding box across all mesh objects."""
    dg = bpy.context.evaluated_depsgraph_get()
    min_v = Vector((float("inf"), float("inf"), float("inf")))
    max_v = Vector((float("-inf"), float("-inf"), float("-inf")))
    for o in mesh_objs:
        eo = o.evaluated_get(dg)
        mw = eo.matrix_world
        for corner in eo.bound_box:
            wc = mw @ Vector(corner)
            min_v.x = min(min_v.x, wc.x); min_v.y = min(min_v.y, wc.y); min_v.z = min(min_v.z, wc.z)
            max_v.x = max(max_v.x, wc.x); max_v.y = max(max_v.y, wc.y); max_v.z = max(max_v.z, wc.z)
    if min_v.x == float("inf"):
        return Vector((0, 0, 0)), Vector((1, 1, 1))
    return min_v, max_v


def _load_static_prototype(key: str, tint_hex=None, tint_strength=0.0, tint_material_filter=None, apply_cel_shade=True):
    """
    Import a static .glb/.gltf ONCE into a hidden prototype collection, join/normalize it into a
    single clean mesh centered on X/Y with min_z = 0.0 and height = 1.0m (unit height), and cache it
    for instant zero-overhead instancing!
    """
    _ensure_cache_fresh()
    filt_key = tuple(tint_material_filter) if tint_material_filter else None
    cache_key = (key, tint_hex, round(tint_strength, 3), filt_key, bool(apply_cel_shade))
    if cache_key in _PROTO_CACHE:
        return _PROTO_CACHE[cache_key]

    info = get_asset_info(key)
    abs_path = os.path.join(ROOT, info["path"])
    if not os.path.exists(abs_path):
        raise FileNotFoundError(f"GLB asset missing on disk: {abs_path}")

    proto_col = ensure_collection("_AssetPrototypes")
    proto_col.hide_render = True
    proto_col.hide_viewport = True

    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=abs_path)
    imported = [o for o in bpy.data.objects if o not in before]
    mesh_objs = [o for o in imported if o.type == "MESH"]
    other_objs = [o for o in imported if o.type != "MESH"]

    if not mesh_objs:
        raise RuntimeError(f"No mesh objects found inside {abs_path}")

    # Bake every mesh's world transform directly into its mesh data so instancing is 100% pure!
    bpy.context.view_layer.update()
    if apply_cel_shade:
        _apply_cel_to_objects(mesh_objs, tint_hex=tint_hex, tint_strength=tint_strength, tint_material_filter=tint_material_filter)

    # Clear parents keeping transform, apply world transforms, and join into ONE clean prototype mesh!
    for o in mesh_objs:
        mw = o.matrix_world.copy()
        o.parent = None
        o.matrix_world = mw
        # Strip any leftover glTF animation data on static props
        if o.animation_data:
            o.animation_data_clear()

    # Remove unneeded empties/cameras/lights/armatures for static props
    for o in other_objs:
        bpy.data.objects.remove(o, do_unlink=True)

    # Ensure active selection is clean for join
    for o in bpy.context.selected_objects:
        o.select_set(False)
    for o in mesh_objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = mesh_objs[0]
    if len(mesh_objs) > 1:
        bpy.ops.object.join()
    proto = bpy.context.view_layer.objects.active
    proto.name = f"Proto_{key}"

    # Apply rotation & scale cleanly into mesh vertices, then center X/Y and snap bottom to Z=0 at unit height (1.0m)!
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    verts = proto.data.vertices
    if len(verts) > 0:
        xs = [v.co.x for v in verts]
        ys = [v.co.y for v in verts]
        zs = [v.co.z for v in verts]
        cx = (min(xs) + max(xs)) * 0.5
        cy = (min(ys) + max(ys)) * 0.5
        min_z = min(zs)
        h = max(1e-4, max(zs) - min_z)
        inv_h = 1.0 / h
        for v in verts:
            v.co.x = (v.co.x - cx) * inv_h
            v.co.y = (v.co.y - cy) * inv_h
            v.co.z = (v.co.z - min_z) * inv_h
        proto.data.update()

    # Smooth shading only on organic/curved assets? Preserve glTF imported normals cleanly!
    # Move prototype to hidden prototype collection (excluded from render & GP Line Art!)
    for c in list(proto.users_collection):
        c.objects.unlink(proto)
    proto_col.objects.link(proto)
    proto.hide_render = True
    proto.hide_viewport = True

    entry = {"proto": proto, "mesh": proto.data, "default_height_m": float(info.get("default_height_m", 1.2))}
    _PROTO_CACHE[cache_key] = entry
    return entry


# ============================================================================
# 2. PUBLIC API: IMPORT STATIC INSTANCED ASSETS, RIGGED ASSETS & SCATTERING
# ============================================================================

def import_asset(
    key: str,
    loc=(0.0, 0.0, 0.0),
    rot_z: float = 0.0,
    target_height_m: float | None = None,
    scale_mult: float = 1.0,
    col=None,
    apply_cel_shade: bool = True,
    tint_hex: str | None = None,
    tint_strength: float = 0.0,
    tint_material_filter: list[str] | None = None,
    ground_obj=None,
    embed: float = 0.015,
    name: str | None = None,
    keep_armature: bool = False,
    action_name: str | None = None,
    action_start_frame: int = 0,
):
    """
    Import a 3D asset from `assets/catalog.json` by short key:
      - `apply_cel_shade=True` (default): converts all materials to studio Cel-Shade + AO contact shadows!
      - Static assets use true Blender mesh-data instancing (fast, lightweight, normalized bottom at Z=0)!
      - Rigged assets (`keep_armature=True`): imports full armature + skinned meshes normalized to `target_height_m`,
        grounded at Z=0, optionally activating a named glTF animation clip (e.g. `action_name="Eating"` or `"Idle"`)!
      - Automatically snaps cleanly to `ground_obj` via `ray_cast` if provided!
    """
    info = get_asset_info(key)
    h_m = float(target_height_m if target_height_m is not None else info.get("default_height_m", 1.2)) * float(scale_mult)
    target_col = col if col is not None else bpy.context.scene.collection

    if not keep_armature:
        pinfo = _load_static_prototype(
            key, tint_hex=tint_hex, tint_strength=tint_strength,
            tint_material_filter=tint_material_filter, apply_cel_shade=apply_cel_shade,
        )
        obj_name = name or f"Asset_{key}"
        inst = bpy.data.objects.new(obj_name, pinfo["mesh"])
        inst.location = (float(loc[0]), float(loc[1]), float(loc[2]))
        inst.rotation_euler = (0.0, 0.0, float(rot_z))
        inst.scale = (h_m, h_m, h_m)
        target_col.objects.link(inst)
        if ground_obj is not None:
            ground_object_raycast(inst, ground_obj, embed=embed)
        return inst

    # Rigged / Animated GLB Import (e.g., Deer.glb, Stag.glb, Husky.glb!)
    abs_path = os.path.join(ROOT, info["path"])
    before_objs = set(bpy.data.objects)
    before_acts = set(bpy.data.actions)
    bpy.ops.import_scene.gltf(filepath=abs_path)
    imported = [o for o in bpy.data.objects if o not in before_objs]
    new_acts = [a for a in bpy.data.actions if a not in before_acts]

    mesh_objs = [o for o in imported if o.type == "MESH"]
    arm_objs = [o for o in imported if o.type == "ARMATURE"]
    if apply_cel_shade:
        _apply_cel_to_objects(mesh_objs, tint_hex=tint_hex, tint_strength=tint_strength, tint_material_filter=tint_material_filter)

    # Create clean normalized wrapper root empty so caller can position, rotate & animate freely!
    root = bpy.data.objects.new(name or f"RigAsset_{key}", None)
    target_col.objects.link(root)

    top_imported = [o for o in imported if o.parent is None]
    bpy.context.view_layer.update()
    bmin, bmax = _world_bbox_of_meshes(mesh_objs)
    raw_h = max(1e-4, bmax.z - bmin.z)
    norm_s = h_m / raw_h
    cx = (bmin.x + bmax.x) * 0.5
    cy = (bmin.y + bmax.y) * 0.5

    # Wrap imported top-level nodes inside an inner offset empty that normalizes height & grounds feet to Z=0!
    norm_empty = bpy.data.objects.new(f"{root.name}_Norm", None)
    norm_empty.scale = (norm_s, norm_s, norm_s)
    norm_empty.location = (-cx * norm_s, -cy * norm_s, -bmin.z * norm_s)
    target_col.objects.link(norm_empty)
    norm_empty.parent = root

    for o in imported:
        for c in list(o.users_collection):
            c.objects.unlink(o)
        target_col.objects.link(o)
    for o in top_imported:
        o.parent = norm_empty

    root.location = (float(loc[0]), float(loc[1]), float(loc[2]))
    root.rotation_euler = (0.0, 0.0, float(rot_z))
    if ground_obj is not None:
        ground_object_raycast(root, ground_obj, embed=embed)

    # Optionally select a specific glTF animation clip on the armature (e.g. "Eating", "Idle_2", "Walk")!
    arm = arm_objs[0] if arm_objs else None
    if arm is not None:
        if action_name:
            chosen = None
            for act in new_acts:
                if act.name == action_name or action_name.lower() in act.name.lower():
                    chosen = act
                    break
            if chosen is not None:
                if not arm.animation_data:
                    arm.animation_data_create()
                # Clear existing NLA tracks & push clean looped NLA strip starting at action_start_frame!
                for tr in list(arm.animation_data.nla_tracks):
                    arm.animation_data.nla_tracks.remove(tr)
                arm.animation_data.action = None
                trk = arm.animation_data.nla_tracks.new()
                trk.name = f"Track_{chosen.name}"
                strip = trk.strips.new(chosen.name, int(action_start_frame), chosen)
                strip.repeat = 40.0
        else:
            # Clear default glTF NLA tracks if caller wants pure manual bone posing!
            if arm.animation_data:
                for tr in list(arm.animation_data.nla_tracks):
                    arm.animation_data.nla_tracks.remove(tr)
                arm.animation_data.action = None

    return root, arm, new_acts


def set_rig_action_sequence(arm, actions_list, segments: list[tuple[int, int, str]]):
    """
    Schedule sequential NLA animation clips on a rigged GLB armature (e.g., Deer.glb):
      segments = [(start_f, end_f, "Idle_Animal"), (1822, 1876, "Idle_Headlow"), (1876, 1926, "Eating")]
    Uses one clean NLA track per segment with `extrapolation='NOTHING'` so strips never collide!
    """
    if arm is None or not actions_list:
        return
    if not arm.animation_data:
        arm.animation_data_create()
    for tr in list(arm.animation_data.nla_tracks):
        arm.animation_data.nla_tracks.remove(tr)
    arm.animation_data.action = None

    for idx, (sf, ef, clip_kw) in enumerate(segments):
        chosen = None
        for act in actions_list:
            if clip_kw.lower() in act.name.lower() and "|" in act.name:
                chosen = act
                break
        if chosen is None:
            for act in actions_list:
                if clip_kw.lower() in act.name.lower():
                    chosen = act
                    break
        if chosen is None:
            continue
        trk = arm.animation_data.nla_tracks.new()
        trk.name = f"Seq_{idx}_{clip_kw}"
        act_len = max(2.0, float(chosen.frame_range[1] - chosen.frame_range[0]))
        dur = max(2.0, float(ef - sf))
        strip = trk.strips.new(f"{clip_kw}_{sf}", int(sf), chosen)
        strip.extrapolation = "NOTHING"
        strip.repeat = max(1.0, dur / act_len)
        strip.frame_end = int(ef)
        if idx > 0:
            strip.blend_in = min(5.0, dur * 0.12)


def scatter_asset_instances(
    keys: list[str],
    ground_obj,
    cluster_centers: list[tuple[float, float]],
    per_cluster: int = 6,
    cluster_radius: float = 1.8,
    scale_range: tuple[float, float] = (0.85, 1.15),
    target_height_m: float | None = None,
    col=None,
    apply_cel_shade: bool = True,
    tint_hex: str | None = None,
    tint_strength: float = 0.0,
    tint_material_filter: list[str] | None = None,
    path_exclusion_fn=None,
    seed: int = 42,
    embed: float = 0.02,
    z_fallback: float = 0.0,
    name_prefix: str = "Inst",
):
    """
    Scatter true mesh-data instanced GLB assets (trees, rocks, bushes, pebbles, tall grass)
    with random Z rotation (0..360°), random scale variation (0.85..1.15), and precision
    ray_cast ground-snapping onto `ground_obj`!
    """
    rng = random.Random(seed)
    created = []
    idx = 0
    for cx, cy in cluster_centers:
        for _ in range(per_cluster):
            ang = rng.uniform(0.0, math.tau)
            dist = rng.uniform(0.10, cluster_radius) * (rng.random() ** 0.5)
            px = cx + math.cos(ang) * dist
            py = cy + math.sin(ang) * dist
            if path_exclusion_fn and path_exclusion_fn(px, py):
                continue
            key = rng.choice(keys)
            sc = rng.uniform(scale_range[0], scale_range[1])
            rz = rng.uniform(0.0, math.tau)
            obj = import_asset(
                key,
                loc=(px, py, z_fallback),
                rot_z=rz,
                target_height_m=target_height_m,
                scale_mult=sc,
                col=col,
                apply_cel_shade=apply_cel_shade,
                tint_hex=tint_hex,
                tint_strength=tint_strength,
                tint_material_filter=tint_material_filter,
                ground_obj=ground_obj,
                embed=embed,
                name=f"{name_prefix}_{key}_{idx:03d}",
            )
            created.append(obj)
            idx += 1
    return created
