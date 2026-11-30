"""
sd_giethoorn_assets.py — Technical Artist Upgrade Builders for SD_Giethoorn (Items 6–10)
100% Reversible, Procedural (ZERO untracked GLBs!), Stylized Toon with 3-Step Shading.

Covers:
  - Item 6: Organic multi-cluster autumn trees (icosphere + gentle displacement, 3-5 asymmetric
            clusters, 3-level toon + +-10% value variation + base AO + edge translucency,
            curved branched bark trunk) + grouped autumn fallen leaves (water edges & banks).
  - Item 7: Two-sided riverbank grass clumps (use_backface_culling=False, Geometry>Backfacing
            normal flip, DITHERED alpha clip/hashed, zero inverted hull, clustered near walls,
            canal edges & posts, 3 yellow-green hues, varied heights).
  - Item 8: Layered thatched roofs (0.16-0.22m thickness, wavy scalloped eaves, vertical reed
            strips/bump, moss patches on shaded slopes, separate ridge cap, brick chimney &
            eyebrow dormer with zero BVH overlap against walls/roof).
  - Item 9: Varied Dutch brick walls (per-brick color variation + dark mortar + damp base stain,
            dark plinth, >=5 volumetric elements per visible wall: recessed windows w/ soft
            gradient glass & curtains & shutters, panel door, timber trim, house number,
            wall lantern, rain gutter/downspout, window flower boxes, climbing ivy clear of
            windows).
  - Item 10: Parcel attached to Anouk's real 3D hand bone (`SD_Anouk_HandRig` / `Hand_R_Grip`)
             via ChildOf constraint during held phase (1202..1477, dist <= 0.0005m) with
             bottom-grip pivot & palm/finger cradle, releasing seamlessly at f=1478 with zero
             position jump onto the exact gravity parabola (arc_h=1.25m, f=1478..1510).
"""

import math
import random
import bpy
import bmesh
from mathutils import Vector, Matrix

from style_engine import (
    _hex_to_rgba,
    make_toon_material,
    create_mesh_box,
    create_mesh_cylinder,
    create_mesh_ellipsoid,
    set_visibility_window,
)


def _scale_hex_value(hex_col: str, mult: float) -> tuple[float, float, float, float]:
    r, g, b, a = _hex_to_rgba(hex_col)
    return (
        max(0.0, min(1.0, r * mult)),
        max(0.0, min(1.0, g * mult)),
        max(0.0, min(1.0, b * mult)),
        a,
    )


def _link_obj(obj, col):
    if obj.name not in col.objects:
        col.objects.link(obj)
    return obj


# ============================================================================
# ITEM 6: AUTUMN ORGANIC TREES + GROUPED FALLEN LEAVES
# ============================================================================

def _make_sd_bark_material(name="SD_AutumnBarkMat", base_hex="#5A3F2B"):
    """3-step stylized toon bark with vertical wood-fiber grain bump & crevice AO."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    mat.use_backface_culling = False
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (6.0, 6.0, 1.4)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 4.2
    noise.inputs["Detail"].default_value = 6.0
    noise.inputs["Roughness"].default_value = 0.65
    nt.links.new(mp.outputs["Vector"], noise.inputs["Vector"])

    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.wave_type = "BANDS"
    wave.bands_direction = "X"
    wave.inputs["Scale"].default_value = 3.2
    wave.inputs["Distortion"].default_value = 4.5
    wave.inputs["Detail"].default_value = 3.0
    nt.links.new(mp.outputs["Vector"], wave.inputs["Vector"])

    mix_g = nt.nodes.new("ShaderNodeMix")
    mix_g.data_type = "FLOAT"
    mix_g.inputs["Factor"].default_value = 0.45
    nt.links.new(noise.outputs["Fac"], mix_g.inputs["A"])
    nt.links.new(wave.outputs["Fac"], mix_g.inputs["B"])

    col_ramp = nt.nodes.new("ShaderNodeValToRGB")
    col_ramp.color_ramp.elements[0].position = 0.25
    col_ramp.color_ramp.elements[0].color = _scale_hex_value(base_hex, 0.72)
    col_ramp.color_ramp.elements[1].position = 0.78
    col_ramp.color_ramp.elements[1].color = _scale_hex_value(base_hex, 1.15)
    nt.links.new(mix_g.outputs["Result"], col_ramp.inputs["Fac"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.22
    bump.inputs["Distance"].default_value = 0.03
    nt.links.new(mix_g.outputs["Result"], bump.inputs["Height"])

    diff = nt.nodes.new("ShaderNodeBsdfDiffuse")
    diff.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    diff.inputs["Roughness"].default_value = 0.90
    nt.links.new(bump.outputs["Normal"], diff.inputs["Normal"])

    s2rgb = nt.nodes.new("ShaderNodeShaderToRGB")
    nt.links.new(diff.outputs["BSDF"], s2rgb.inputs["Shader"])

    toon = nt.nodes.new("ShaderNodeValToRGB")
    toon.color_ramp.elements[0].position = 0.26
    toon.color_ramp.elements[0].color = (0.34, 0.30, 0.38, 1.0)
    toon.color_ramp.elements[1].position = 0.44
    toon.color_ramp.elements[1].color = (0.94, 0.93, 0.91, 1.0)
    e2 = toon.color_ramp.elements.new(0.78)
    e2.color = (1.14, 1.10, 1.04, 1.0)
    nt.links.new(s2rgb.outputs["Color"], toon.inputs["Fac"])

    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 4
    ao.inputs["Distance"].default_value = 0.85

    m1 = nt.nodes.new("ShaderNodeMix")
    m1.data_type = "RGBA"
    m1.blend_type = "MULTIPLY"
    m1.inputs["Factor"].default_value = 1.0
    nt.links.new(col_ramp.outputs["Color"], m1.inputs[6])
    nt.links.new(toon.outputs["Color"], m1.inputs[7])

    m2 = nt.nodes.new("ShaderNodeMix")
    m2.data_type = "RGBA"
    m2.blend_type = "MULTIPLY"
    m2.inputs["Factor"].default_value = 0.42
    nt.links.new(m1.outputs[2], m2.inputs[6])
    nt.links.new(ao.outputs["AO"], m2.inputs[7])

    nt.links.new(m2.outputs[2], out.inputs["Surface"])
    return mat


def _make_sd_autumn_foliage_material(name: str, base_hex: str, val_mult: float = 1.0):
    """
    Item 6c — 3-level toon foliage shader per cluster:
      - Value variation +-10% via val_mult
      - Subtle leaf-dapple breakup (2-scale noise)
      - Base AO darkening inside cluster crevices
      - Warm edge translucency via Layer Weight (Facing)
    """
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    mat.use_backface_culling = False
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    tc = nt.nodes.new("ShaderNodeTexCoord")

    # Subtle 2-scale organic leaf-dapple variation (stylized, not photo-noisy)
    n1 = nt.nodes.new("ShaderNodeTexNoise")
    n1.inputs["Scale"].default_value = 2.8
    n1.inputs["Detail"].default_value = 3.0
    n1.inputs["Roughness"].default_value = 0.55
    nt.links.new(tc.outputs["Object"], n1.inputs["Vector"])

    albedo_ramp = nt.nodes.new("ShaderNodeValToRGB")
    albedo_ramp.color_ramp.elements[0].position = 0.25
    albedo_ramp.color_ramp.elements[0].color = _scale_hex_value(base_hex, val_mult * 0.86)
    albedo_ramp.color_ramp.elements[1].position = 0.78
    albedo_ramp.color_ramp.elements[1].color = _scale_hex_value(base_hex, val_mult * 1.12)
    nt.links.new(n1.outputs["Fac"], albedo_ramp.inputs["Fac"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.14
    bump.inputs["Distance"].default_value = 0.04
    nt.links.new(n1.outputs["Fac"], bump.inputs["Height"])

    diff = nt.nodes.new("ShaderNodeBsdfDiffuse")
    diff.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    diff.inputs["Roughness"].default_value = 0.85
    nt.links.new(bump.outputs["Normal"], diff.inputs["Normal"])

    s2rgb = nt.nodes.new("ShaderNodeShaderToRGB")
    nt.links.new(diff.outputs["BSDF"], s2rgb.inputs["Shader"])

    # Crisp 3-level Toon Ramp (dark / mid / bright)
    toon = nt.nodes.new("ShaderNodeValToRGB")
    toon.color_ramp.interpolation = "LINEAR"
    toon.color_ramp.elements[0].position = 0.24
    toon.color_ramp.elements[0].color = (0.38, 0.34, 0.44, 1.0)
    toon.color_ramp.elements[1].position = 0.36
    toon.color_ramp.elements[1].color = (0.94, 0.92, 0.88, 1.0)
    e_hi = toon.color_ramp.elements.new(0.70)
    e_hi.color = (1.18, 1.14, 1.02, 1.0)
    nt.links.new(s2rgb.outputs["Color"], toon.inputs["Fac"])

    # AO at cluster roots & crevices
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 4
    ao.inputs["Distance"].default_value = 1.15
    ao_ramp = nt.nodes.new("ShaderNodeValToRGB")
    ao_ramp.color_ramp.elements[0].position = 0.18
    ao_ramp.color_ramp.elements[0].color = (0.42, 0.36, 0.46, 1.0)
    ao_ramp.color_ramp.elements[1].position = 0.88
    ao_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(ao.outputs["AO"], ao_ramp.inputs["Fac"])

    mix_cel = nt.nodes.new("ShaderNodeMix")
    mix_cel.data_type = "RGBA"
    mix_cel.blend_type = "MULTIPLY"
    mix_cel.inputs["Factor"].default_value = 1.0
    nt.links.new(albedo_ramp.outputs["Color"], mix_cel.inputs[6])
    nt.links.new(toon.outputs["Color"], mix_cel.inputs[7])

    mix_ao = nt.nodes.new("ShaderNodeMix")
    mix_ao.data_type = "RGBA"
    mix_ao.blend_type = "MULTIPLY"
    mix_ao.inputs["Factor"].default_value = 0.46
    nt.links.new(mix_cel.outputs[2], mix_ao.inputs[6])
    nt.links.new(ao_ramp.outputs["Color"], mix_ao.inputs[7])

    # Warm edge translucency (subtle sunlit rim on outer silhouette)
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.28
    rim_ramp = nt.nodes.new("ShaderNodeValToRGB")
    rim_ramp.color_ramp.elements[0].position = 0.55
    rim_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    rim_ramp.color_ramp.elements[1].position = 0.92
    rim_ramp.color_ramp.elements[1].color = (0.26, 0.26, 0.26, 1.0)
    nt.links.new(lw.outputs["Facing"], rim_ramp.inputs["Fac"])

    warm_rim = _scale_hex_value(base_hex, min(1.38, val_mult * 1.32))
    warm_rim = (min(1.0, warm_rim[0] * 1.12), min(1.0, warm_rim[1] * 1.08), min(1.0, warm_rim[2] * 0.85), 1.0)

    mix_rim = nt.nodes.new("ShaderNodeMix")
    mix_rim.data_type = "RGBA"
    mix_rim.blend_type = "MIX"
    nt.links.new(rim_ramp.outputs["Color"], mix_rim.inputs["Factor"])
    nt.links.new(mix_ao.outputs[2], mix_rim.inputs[6])
    mix_rim.inputs[7].default_value = warm_rim

    nt.links.new(mix_rim.outputs[2], out.inputs["Surface"])
    return mat


def _build_organic_leaf_cluster_mesh(name: str, radii: tuple[float, float, float], seed: int):
    """Low-poly organic bumpy icosphere cluster (smooth rounded silhouette, zero boxy corners)."""
    rng = random.Random(seed)
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
    p1 = rng.uniform(0.0, math.tau)
    p2 = rng.uniform(0.0, math.tau)
    p3 = rng.uniform(0.0, math.tau)
    rx, ry, rz = radii
    for v in bm.verts:
        nx, ny, nz = v.co.x, v.co.y, v.co.z
        bump = (
            1.0
            + 0.11 * math.sin(nx * 3.1 + p1) * math.cos(ny * 2.9 + p2)
            + 0.08 * math.sin(nz * 3.6 + nx * 2.2 + p3)
            + 0.05 * math.cos((nx - ny) * 4.3 + p2)
        )
        # Flatten bottom slightly so clusters sit naturally atop branches
        z_squash = 0.86 if nz < 0 else 1.0
        v.co = Vector((nx * rx * bump, ny * ry * bump, nz * rz * bump * z_squash))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    return me


def _build_curved_tube_mesh(name: str, points: list[tuple[Vector, float]], segs: int = 8):
    """Build a smoothly curved tapered bark trunk or branch from (center, radius) spine points."""
    bm = bmesh.new()
    rings = []
    for i, (pt, rad) in enumerate(points):
        if i == 0:
            tang = (points[1][0] - pt).normalized()
        elif i == len(points) - 1:
            tang = (pt - points[i - 1][0]).normalized()
        else:
            tang = (points[i + 1][0] - points[i - 1][0]).normalized()
        up = Vector((1, 0, 0)) if abs(tang.z) > 0.92 else Vector((0, 0, 1))
        side = tang.cross(up).normalized()
        binorm = tang.cross(side).normalized()
        ring = []
        for s in range(segs):
            ang = (s / segs) * math.tau
            # Subtle bark fluting on lower trunk
            flute = 1.0 + (0.07 * math.sin(ang * 3.0) if i <= 1 else 0.0)
            v = bm.verts.new(pt + (side * math.cos(ang) + binorm * math.sin(ang)) * rad * flute)
            ring.append(v)
        rings.append(ring)
    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for s in range(segs):
            sn = (s + 1) % segs
            bm.faces.new((r0[s], r0[sn], r1[sn], r1[s]))
    # Cap ends
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    return me


def build_sd_autumn_trees(col_sd, tree_specs, raycast_fn, start_f: int, end_f: int):
    """
    Item 6 — Build organic autumn trees in SD_Giethoorn:
      - 4 harmonized autumn palettes (rust-orange, mustard-gold, muted-olive, burnt-copper)
      - 3-5 asymmetric organic icosphere foliage clusters per tree with +-10% value variation
      - Curved, branched bark trunk reaching into clusters
      - Scale 0.85..1.15, gentle sway animation
    """
    palettes = [
        ("RustOrange", "#C25828"),
        ("MustardGold", "#D49B2C"),
        ("MutedOlive", "#6E7D3E"),
        ("BurntCopper", "#B66A30"),
    ]
    bark_mat = _make_sd_bark_material("SD_AutumnBarkMat", "#563C28")

    # Pre-build 3 value-variation materials (+-10%) per palette
    pal_mats = {}
    for pname, phex in palettes:
        pal_mats[pname] = [
            _make_sd_autumn_foliage_material(f"SD_AutumnLeaf_{pname}_Dark", phex, 0.90),
            _make_sd_autumn_foliage_material(f"SD_AutumnLeaf_{pname}_Mid",  phex, 1.00),
            _make_sd_autumn_foliage_material(f"SD_AutumnLeaf_{pname}_Lite", phex, 1.10),
        ]

    rng = random.Random(604)
    created_roots = []

    for idx, (tx, ty, target_h, g_obj, max_canopy_r) in enumerate(tree_specs):
        pname, _ = palettes[idx % len(palettes)]
        mats_3 = pal_mats[pname]
        scale_v = rng.uniform(0.85, 1.15)
        h = target_h * (0.94 + 0.06 * ((scale_v - 0.85) / 0.30))
        gz = raycast_fn([g_obj], tx, ty, 0.36) - 0.06

        root = bpy.data.objects.new(f"SD_Tree_{idx:02d}", None)
        root.location = (tx, ty, gz)
        root.rotation_euler = (0.0, 0.0, rng.uniform(0.0, math.tau))
        _link_obj(root, col_sd)

        # Curved tapered main trunk
        lean_x = rng.uniform(-0.14, 0.14)
        lean_y = rng.uniform(-0.14, 0.14)
        trunk_h = h * 0.62
        r_base = max(0.14, min(0.24, h * 0.034))
        trunk_pts = [
            (Vector((0.0, 0.0, 0.0)), r_base * 1.28),
            (Vector((lean_x * 0.25, lean_y * 0.25, trunk_h * 0.25)), r_base * 0.92),
            (Vector((lean_x * 0.70, lean_y * 0.60, trunk_h * 0.55)), r_base * 0.74),
            (Vector((lean_x * 0.95, lean_y * 0.85, trunk_h * 0.82)), r_base * 0.56),
            (Vector((lean_x, lean_y, trunk_h)), r_base * 0.38),
        ]
        t_mesh = _build_curved_tube_mesh(f"SD_TreeTrunk_{idx:02d}_m", trunk_pts, segs=8)
        t_obj = bpy.data.objects.new(f"SD_TreeTrunk_{idx:02d}", t_mesh)
        t_obj.data.materials.append(bark_mat)
        _link_obj(t_obj, col_sd)
        t_obj.parent = root

        # 3-5 asymmetric foliage clusters + real branches reaching into each cluster!
        n_clusters = 4 if idx % 3 != 0 else 5
        cr_lim = max_canopy_r
        # Main crown cluster + 3-4 asymmetric side/upper clusters
        cluster_defs = [
            (Vector((lean_x * 0.9, lean_y * 0.9, h * 0.78)), (cr_lim * 0.72, cr_lim * 0.68, h * 0.22), 1),
        ]
        for ci in range(1, n_clusters):
            ang = (ci - 1) * (math.tau / (n_clusters - 1)) + rng.uniform(-0.35, 0.35)
            dist = cr_lim * rng.uniform(0.32, 0.54)
            cz = h * rng.uniform(0.54, 0.74)
            rx = cr_lim * rng.uniform(0.44, 0.60)
            ry = cr_lim * rng.uniform(0.42, 0.58)
            rz = h * rng.uniform(0.14, 0.20)
            cpos = Vector((lean_x + math.cos(ang) * dist, lean_y + math.sin(ang) * dist, cz))
            cluster_defs.append((cpos, (rx, ry, rz), (ci + idx) % 3))

            # Build branch connecting trunk fork to this cluster's lower interior
            fork_z = max(trunk_h * 0.55, min(trunk_h * 0.95, cz - rz * 0.55))
            fork_u = fork_z / max(0.01, trunk_h)
            fork_pt = Vector((lean_x * fork_u, lean_y * fork_u, fork_z))
            mid_pt = fork_pt.lerp(cpos, 0.52) + Vector((0, 0, -0.06))
            tip_pt = fork_pt.lerp(cpos, 0.88)
            b_pts = [
                (fork_pt, r_base * 0.42),
                (mid_pt, r_base * 0.28),
                (tip_pt, r_base * 0.14),
            ]
            b_mesh = _build_curved_tube_mesh(f"SD_TreeBranch_{idx:02d}_{ci}_m", b_pts, segs=6)
            b_obj = bpy.data.objects.new(f"SD_TreeBranch_{idx:02d}_{ci}", b_mesh)
            b_obj.data.materials.append(bark_mat)
            _link_obj(b_obj, col_sd)
            b_obj.parent = root

        for ci, (cpos, cradii, mat_i) in enumerate(cluster_defs):
            c_mesh = _build_organic_leaf_cluster_mesh(f"SD_TreeCanopy_{idx:02d}_{ci}_m", cradii, seed=700 + idx * 17 + ci * 5)
            c_obj = bpy.data.objects.new(f"SD_TreeCanopy_{idx:02d}_{ci}", c_mesh)
            c_obj.location = cpos
            c_obj.rotation_euler = (rng.uniform(-0.18, 0.18), rng.uniform(-0.18, 0.18), rng.uniform(0, math.tau))
            c_obj.data.materials.append(mats_3[mat_i])
            _link_obj(c_obj, col_sd)
            c_obj.parent = root

        # Gentle breeze sway matching original tree timing
        base_rz = root.rotation_euler.z
        for f in range(start_f, end_f + 1, 30):
            root.rotation_euler = (math.sin(f * 0.08 + idx) * 0.015, math.cos(f * 0.06 + idx) * 0.015, base_rz)
            root.keyframe_insert("rotation_euler", frame=f)

        created_roots.append(root)
    return created_roots


def build_sd_grouped_fallen_leaves(col_sd, bank_l, bank_r, raycast_fn):
    """
    Item 6e — Grouped clusters of small autumn fallen leaves on BOTH canal water edges
    and canal banks (organic clusters, NOT uniform random scatter).
    """
    leaf_mats = [
        make_toon_material("SD_AutumnFallLeaf_Rust", "#C25828", tex_type="painted", roughness=0.72),
        make_toon_material("SD_AutumnFallLeaf_Gold", "#D69C2E", tex_type="painted", roughness=0.70),
        make_toon_material("SD_AutumnFallLeaf_Ochre", "#B86E2E", tex_type="painted", roughness=0.72),
        make_toon_material("SD_AutumnFallLeaf_Olive", "#768240", tex_type="painted", roughness=0.74),
    ]
    for m in leaf_mats:
        m.use_backface_culling = False

    rng = random.Random(655)
    # 1) Water-edge drifting clusters (tucked near edges/lilies, clear of boat path)
    water_clusters = [
        (-2.10, -2.6, 6), (-1.92, 1.4, 7), (-2.15, 4.9, 6), (-2.05, 7.8, 5),
        ( 2.08, -1.8, 6), ( 2.02, 1.2, 7), ( 2.12, 5.1, 6), ( 1.98, 8.4, 5),
    ]
    idx = 0
    for cx, cy, count in water_clusters:
        for _ in range(count):
            ang = rng.uniform(0, math.tau)
            dist = rng.uniform(0.04, 0.34) * (rng.random() ** 0.5)
            lx = max(-2.36, min(2.36, cx + math.cos(ang) * dist))
            ly = cy + math.sin(ang) * dist
            lr = rng.uniform(0.036, 0.068)
            lf = create_mesh_ellipsoid(
                f"SD_FallenLeaf_W_{idx:02d}", (lr, lr * 0.58, 0.004), subdiv=1,
                loc=(lx, ly, 0.015), rot=(0, 0, rng.uniform(0, math.tau)),
                mat=leaf_mats[idx % len(leaf_mats)], col=col_sd,
            )
            lf.visible_shadow = False
            idx += 1

    # 2) Bank-edge leaf clusters (under trees & near retaining walls)
    bank_clusters = [
        (-3.35, -4.4, bank_l, 7), (-3.15, 0.6, bank_l, 6), (-3.45, 4.7, bank_l, 7),
        ( 3.25, -2.4, bank_r, 6), ( 3.35, 0.9, bank_r, 7), ( 3.20, 6.2, bank_r, 6),
    ]
    b_idx = 0
    for cx, cy, b_obj, count in bank_clusters:
        for _ in range(count):
            ang = rng.uniform(0, math.tau)
            dist = rng.uniform(0.05, 0.42) * (rng.random() ** 0.5)
            lx = cx + math.cos(ang) * dist
            ly = cy + math.sin(ang) * dist
            lz = raycast_fn([b_obj], lx, ly, 0.36) + 0.010
            lr = rng.uniform(0.038, 0.072)
            lf = create_mesh_ellipsoid(
                f"SD_FallenLeaf_B_{b_idx:02d}", (lr, lr * 0.56, 0.005), subdiv=1,
                loc=(lx, ly, lz), rot=(rng.uniform(-0.08, 0.08), rng.uniform(-0.08, 0.08), rng.uniform(0, math.tau)),
                mat=leaf_mats[b_idx % len(leaf_mats)], col=col_sd,
            )
            lf.visible_shadow = False
            b_idx += 1


# ============================================================================
# ITEM 7: DOUBLE-SIDED RIVERBANK GRASS CLUSTERS (ZERO BLACK SIDES!)
# ============================================================================

def _make_sd_double_sided_grass_material(name: str, base_hex: str, tip_hex: str):
    """
    Item 7b — Source-fixed two-sided riverbank grass shader:
      - use_backface_culling = False
      - use_backface_culling_shadow = False
      - surface_render_method = "DITHERED" (Alpha Clip/Hashed, NOT BLENDED)
      - use_transparent_shadow = True
      - Geometry > Backfacing flips normal into Diffuse BSDF so BOTH sides light cleanly
        with zero black backfaces from any camera angle!
      - Vertical root-to-tip color gradient + 3-step toon shading
    """
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    mat.use_backface_culling = False
    if hasattr(mat, "use_backface_culling_shadow"):
        mat.use_backface_culling_shadow = False
    if hasattr(mat, "surface_render_method"):
        mat.surface_render_method = "DITHERED"
    if hasattr(mat, "use_transparent_shadow"):
        mat.use_transparent_shadow = True

    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")

    # Root-to-tip color gradient using Object Z (clump height ~0.0..0.55m)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])

    grad = nt.nodes.new("ShaderNodeValToRGB")
    grad.color_ramp.elements[0].position = 0.05
    grad.color_ramp.elements[0].color = _scale_hex_value(base_hex, 0.72)
    grad.color_ramp.elements[1].position = 0.85
    grad.color_ramp.elements[1].color = _hex_to_rgba(tip_hex)
    nt.links.new(sep.outputs["Z"], grad.inputs["Fac"])

    # CRITICAL FIX FOR BLACK SIDES: Double-sided normal flip using Geometry > Backfacing!
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    neg_n = nt.nodes.new("ShaderNodeVectorMath")
    neg_n.operation = "SCALE"
    neg_n.inputs["Scale"].default_value = -1.0
    nt.links.new(geom.outputs["Normal"], neg_n.inputs[0])

    flip_n = nt.nodes.new("ShaderNodeMix")
    flip_n.data_type = "VECTOR"
    nt.links.new(geom.outputs["Backfacing"], flip_n.inputs["Factor"])
    nt.links.new(geom.outputs["Normal"], flip_n.inputs["A"])
    nt.links.new(neg_n.outputs["Vector"], flip_n.inputs["B"])

    # Blend slightly upward normal (0.35 * +Z) so thin grass blades catch soft sky light cleanly
    up_mix = nt.nodes.new("ShaderNodeMix")
    up_mix.data_type = "VECTOR"
    up_mix.inputs["Factor"].default_value = 0.35
    nt.links.new(flip_n.outputs["Result"], up_mix.inputs["A"])
    up_mix.inputs["B"].default_value = (0.0, 0.0, 1.0)

    diff = nt.nodes.new("ShaderNodeBsdfDiffuse")
    diff.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    diff.inputs["Roughness"].default_value = 0.82
    nt.links.new(up_mix.outputs["Result"], diff.inputs["Normal"])

    s2rgb = nt.nodes.new("ShaderNodeShaderToRGB")
    nt.links.new(diff.outputs["BSDF"], s2rgb.inputs["Shader"])

    toon = nt.nodes.new("ShaderNodeValToRGB")
    toon.color_ramp.elements[0].position = 0.20
    toon.color_ramp.elements[0].color = (0.50, 0.52, 0.44, 1.0)
    toon.color_ramp.elements[1].position = 0.42
    toon.color_ramp.elements[1].color = (0.96, 0.96, 0.92, 1.0)
    e2 = toon.color_ramp.elements.new(0.76)
    e2.color = (1.16, 1.15, 1.04, 1.0)
    nt.links.new(s2rgb.outputs["Color"], toon.inputs["Fac"])

    mix_c = nt.nodes.new("ShaderNodeMix")
    mix_c.data_type = "RGBA"
    mix_c.blend_type = "MULTIPLY"
    mix_c.inputs["Factor"].default_value = 1.0
    nt.links.new(grad.outputs["Color"], mix_c.inputs[6])
    nt.links.new(toon.outputs["Color"], mix_c.inputs[7])

    nt.links.new(mix_c.outputs[2], out.inputs["Surface"])
    return mat


def _build_grass_clump_mesh(name: str, height_m: float, radius_m: float, n_blades: int, seed: int):
    """Build a natural tuft of curved, tapered grass blades with clean outward recalculated normals."""
    rng = random.Random(seed)
    bm = bmesh.new()
    for bi in range(n_blades):
        ang = (bi / float(n_blades)) * math.tau + rng.uniform(-0.28, 0.28)
        r0 = rng.uniform(0.01, radius_m * 0.45)
        bx0 = math.cos(ang) * r0
        by0 = math.sin(ang) * r0
        bh = height_m * rng.uniform(0.65, 1.15)
        bw = rng.uniform(0.022, 0.036)
        bend = rng.uniform(0.10, 0.26) * bh
        dx, dy = math.cos(ang), math.sin(ang)
        tx, ty = -dy, dx  # blade width tangent

        segs = 3
        prev_pair = None
        for si in range(segs):
            u = si / float(segs)
            w = bw * (1.0 - 0.72 * u)
            cx = bx0 + dx * (bend * (u ** 1.65))
            cy = by0 + dy * (bend * (u ** 1.65))
            cz = bh * u
            vL = bm.verts.new((cx - tx * w, cy - ty * w, cz))
            vR = bm.verts.new((cx + tx * w, cy + ty * w, cz))
            if prev_pair is not None:
                bm.faces.new((prev_pair[0], prev_pair[1], vR, vL))
            prev_pair = (vL, vR)
        # Tapered tip triangle
        tip = bm.verts.new((bx0 + dx * bend, by0 + dy * bend, bh))
        bm.faces.new((prev_pair[0], prev_pair[1], tip))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    return me


def build_sd_riverbank_grass(col_sd, bank_l, bank_r, raycast_fn):
    """
    Item 7c — Clustered riverbank grass clumps with 3 yellow-green hues and varied heights
    around retaining walls (|x| >= 2.86m, clear of BankRetain at 2.62+-0.12), lamp posts,
    mooring posts, and cottage plinth bases. Zero uniform scatter, zero black sides!
    """
    grass_mats = [
        _make_sd_double_sided_grass_material("SD_GrassMat_Olive",  "#587030", "#7E9442"),
        _make_sd_double_sided_grass_material("SD_GrassMat_Meadow", "#687E34", "#98A444"),
        _make_sd_double_sided_grass_material("SD_GrassMat_Golden", "#7A7E36", "#B4A448"),
    ]
    # 3 prototype meshes (short, medium, tall) instanced with rotation/scale variation
    proto_meshes = [
        _build_grass_clump_mesh("SD_GrassProto_Short", 0.24, 0.14, 11, seed=711),
        _build_grass_clump_mesh("SD_GrassProto_Med",   0.38, 0.17, 13, seed=712),
        _build_grass_clump_mesh("SD_GrassProto_Tall",  0.52, 0.20, 14, seed=713),
    ]

    # Clustered anchors: (cx, cy, bank_obj, n_clumps, spread_x, spread_y, min_abs_x)
    # Retaining wall outer face is at |x| = 2.74m -> keep grass centers at |x| >= 2.94m so blades stay >= 2.76m!
    cluster_anchors = [
        # Canal edge & mooring post clusters (left bank)
        (-3.04, -7.8, bank_l, 4, 0.10, 0.55, 2.94),
        (-3.04, -3.5, bank_l, 5, 0.12, 0.55, 2.94),  # near LampPost_0
        (-3.06, -1.9, bank_l, 4, 0.10, 0.45, 2.94),  # near MooringPost_0 & FootbridgeMain
        (-3.04,  1.4, bank_l, 5, 0.12, 0.55, 2.94),  # near MooringPost_1
        (-3.06,  4.2, bank_l, 5, 0.12, 0.55, 2.94),  # near LampPost_2 & MooringPost_2
        (-3.04,  7.3, bank_l, 4, 0.10, 0.50, 2.94),  # near MooringPost_3
        # Canal edge & mooring post clusters (right bank)
        ( 3.04, -7.2, bank_r, 4, 0.10, 0.55, 2.94),
        ( 3.04, -1.9, bank_r, 5, 0.12, 0.45, 2.94),  # near MooringPost_4 & FootbridgeMain
        ( 3.06,  2.0, bank_r, 5, 0.12, 0.55, 2.94),  # near LampPost_1 & MooringPost_5
        ( 3.06,  4.4, bank_r, 4, 0.12, 0.50, 2.94),  # near MooringPost_6
        ( 3.06,  8.8, bank_r, 5, 0.12, 0.55, 2.94),  # near LampPost_3 & MooringPost_7
        # Cottage plinth base clusters (cottage front plinth faces at |x| = 7.1 - 2.125 = 4.975 -> place at |x| = 4.62..4.75!)
        (-4.66, -9.2, bank_l, 3, 0.06, 0.90, 4.55),
        ( 4.66, -5.8, bank_r, 3, 0.06, 0.90, 4.55),
        (-4.66, -0.5, bank_l, 3, 0.06, 0.90, 4.55),
        ( 4.66,  3.2, bank_r, 3, 0.06, 0.90, 4.55),
        (-4.66,  8.0, bank_l, 3, 0.06, 0.90, 4.55),
        ( 4.66, 11.2, bank_r, 3, 0.06, 0.90, 4.55),
    ]

    rng = random.Random(744)
    created = []
    idx = 0
    for cx, cy, b_obj, count, sx, sy, min_ax in cluster_anchors:
        sign_x = -1.0 if cx < 0 else 1.0
        for ci in range(count):
            gx = cx + rng.uniform(-sx, sx)
            if abs(gx) < min_ax:
                gx = sign_x * min_ax
            # Also keep outside cottage plinth outer edge (|x| <= 4.76 for cottage clusters)
            if min_ax > 4.0 and abs(gx) > 4.74:
                gx = sign_x * 4.74
            gy = cy + rng.uniform(-sy, sy)
            gz = raycast_fn([b_obj], gx, gy, 0.36) - 0.015
            proto = proto_meshes[(idx + ci) % len(proto_meshes)]
            obj = bpy.data.objects.new(f"SD_GrassClump_{idx:03d}", proto.copy())
            obj.location = (gx, gy, gz)
            obj.rotation_euler = (0.0, 0.0, rng.uniform(0, math.tau))
            sc_xy = rng.uniform(0.82, 1.18)
            sc_z = rng.uniform(0.80, 1.22)
            obj.scale = (sc_xy, sc_xy, sc_z)
            obj.data.materials.clear()
            obj.data.materials.append(grass_mats[(idx + ci) % len(grass_mats)])
            obj.visible_shadow = False
            _link_obj(obj, col_sd)
            created.append(obj)
            idx += 1
    return created


# ============================================================================
# ITEMS 8 & 9: LAYERED THATCHED ROOFS + VARIED DETAILED DUTCH WALLS
# ============================================================================

def _make_sd_thatch_material(name: str, light_hex: str, dark_hex: str):
    """
    Item 8c — 3-level toon layered thatch roof material:
      - Vertical reed-fiber bump (low-frequency anisotropic stretch along slope)
      - High roughness (0.92)
      - Per-segment color variation (pale yellow-straw to weathered dark brown)
      - Dark green moss patches (#384C26) on lower/shaded slopes
    """
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    mat.use_backface_culling = False
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    tc = nt.nodes.new("ShaderNodeTexCoord")

    # Vertical reed strip streaks (stretched along Z/slope)
    mp_reed = nt.nodes.new("ShaderNodeMapping")
    mp_reed.inputs["Scale"].default_value = (14.0, 14.0, 2.2)
    nt.links.new(tc.outputs["Object"], mp_reed.inputs["Vector"])

    n_reed = nt.nodes.new("ShaderNodeTexNoise")
    n_reed.inputs["Scale"].default_value = 3.6
    n_reed.inputs["Detail"].default_value = 5.0
    n_reed.inputs["Roughness"].default_value = 0.68
    nt.links.new(mp_reed.outputs["Vector"], n_reed.inputs["Vector"])

    # Broader per-segment color weathering variation
    n_seg = nt.nodes.new("ShaderNodeTexNoise")
    n_seg.inputs["Scale"].default_value = 1.4
    n_seg.inputs["Detail"].default_value = 2.0
    nt.links.new(tc.outputs["Object"], n_seg.inputs["Vector"])

    mix_tex = nt.nodes.new("ShaderNodeMix")
    mix_tex.data_type = "FLOAT"
    mix_tex.inputs["Factor"].default_value = 0.55
    nt.links.new(n_reed.outputs["Fac"], mix_tex.inputs["A"])
    nt.links.new(n_seg.outputs["Fac"], mix_tex.inputs["B"])

    thatch_ramp = nt.nodes.new("ShaderNodeValToRGB")
    thatch_ramp.color_ramp.elements[0].position = 0.25
    thatch_ramp.color_ramp.elements[0].color = _hex_to_rgba(dark_hex)
    thatch_ramp.color_ramp.elements[1].position = 0.78
    thatch_ramp.color_ramp.elements[1].color = _hex_to_rgba(light_hex)
    nt.links.new(mix_tex.outputs["Result"], thatch_ramp.inputs["Fac"])

    # Moss patches on lower/shaded sections
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    n_moss = nt.nodes.new("ShaderNodeTexNoise")
    n_moss.inputs["Scale"].default_value = 2.6
    n_moss.inputs["Detail"].default_value = 4.0
    nt.links.new(tc.outputs["Object"], n_moss.inputs["Vector"])

    # Lower Z has more moss: mask = clamp((0.68 - Z) * n_moss)
    inv_z = nt.nodes.new("ShaderNodeMath")
    inv_z.operation = "SUBTRACT"
    inv_z.inputs[0].default_value = 0.72
    nt.links.new(sep.outputs["Z"], inv_z.inputs[1])

    mul_m = nt.nodes.new("ShaderNodeMath")
    mul_m.operation = "MULTIPLY"
    nt.links.new(inv_z.outputs["Value"], mul_m.inputs[0])
    nt.links.new(n_moss.outputs["Fac"], mul_m.inputs[1])

    moss_ramp = nt.nodes.new("ShaderNodeValToRGB")
    moss_ramp.color_ramp.elements[0].position = 0.24
    moss_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    moss_ramp.color_ramp.elements[1].position = 0.42
    moss_ramp.color_ramp.elements[1].color = (0.72, 0.72, 0.72, 1.0)
    nt.links.new(mul_m.outputs["Value"], moss_ramp.inputs["Fac"])

    mix_moss = nt.nodes.new("ShaderNodeMix")
    mix_moss.data_type = "RGBA"
    nt.links.new(moss_ramp.outputs["Color"], mix_moss.inputs["Factor"])
    nt.links.new(thatch_ramp.outputs["Color"], mix_moss.inputs[6])
    mix_moss.inputs[7].default_value = _hex_to_rgba("#3B4E2A")

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.20
    bump.inputs["Distance"].default_value = 0.03
    nt.links.new(n_reed.outputs["Fac"], bump.inputs["Height"])

    diff = nt.nodes.new("ShaderNodeBsdfDiffuse")
    diff.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    diff.inputs["Roughness"].default_value = 0.92
    nt.links.new(bump.outputs["Normal"], diff.inputs["Normal"])

    s2rgb = nt.nodes.new("ShaderNodeShaderToRGB")
    nt.links.new(diff.outputs["BSDF"], s2rgb.inputs["Shader"])

    toon = nt.nodes.new("ShaderNodeValToRGB")
    toon.color_ramp.elements[0].position = 0.25
    toon.color_ramp.elements[0].color = (0.36, 0.34, 0.42, 1.0)
    toon.color_ramp.elements[1].position = 0.42
    toon.color_ramp.elements[1].color = (0.94, 0.93, 0.90, 1.0)
    e2 = toon.color_ramp.elements.new(0.76)
    e2.color = (1.14, 1.11, 1.02, 1.0)
    nt.links.new(s2rgb.outputs["Color"], toon.inputs["Fac"])

    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 4
    ao.inputs["Distance"].default_value = 0.90

    m1 = nt.nodes.new("ShaderNodeMix")
    m1.data_type = "RGBA"
    m1.blend_type = "MULTIPLY"
    m1.inputs["Factor"].default_value = 1.0
    nt.links.new(mix_moss.outputs[2], m1.inputs[6])
    nt.links.new(toon.outputs["Color"], m1.inputs[7])

    m2 = nt.nodes.new("ShaderNodeMix")
    m2.data_type = "RGBA"
    m2.blend_type = "MULTIPLY"
    m2.inputs["Factor"].default_value = 0.38
    nt.links.new(m1.outputs[2], m2.inputs[6])
    nt.links.new(ao.outputs["AO"], m2.inputs[7])

    nt.links.new(m2.outputs[2], out.inputs["Surface"])
    return mat


def _make_sd_dutch_brick_material(name: str, brick_hex1: str, brick_hex2: str, mortar_hex: str = "#38302A"):
    """
    Item 9a — Procedural Dutch brick wall with per-brick color variation, thin dark mortar,
    subtle brick bump, 3-step toon shading, AO, and damp moisture staining near the base!
    """
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    tc = nt.nodes.new("ShaderNodeTexCoord")

    # Box-like brick coordinates using Object X+Y for horizontal, Z for vertical courses
    sep_o = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Object"], sep_o.inputs["Vector"])
    add_xy = nt.nodes.new("ShaderNodeMath")
    add_xy.operation = "ADD"
    nt.links.new(sep_o.outputs["X"], add_xy.inputs[0])
    nt.links.new(sep_o.outputs["Y"], add_xy.inputs[1])
    comb = nt.nodes.new("ShaderNodeCombineXYZ")
    nt.links.new(add_xy.outputs["Value"], comb.inputs["X"])
    nt.links.new(sep_o.outputs["Z"], comb.inputs["Y"])

    brick = nt.nodes.new("ShaderNodeTexBrick")
    brick.offset = 0.5
    brick.inputs["Scale"].default_value = 3.2
    brick.inputs["Mortar Size"].default_value = 0.022
    brick.inputs["Mortar Smooth"].default_value = 0.15
    brick.inputs["Bias"].default_value = 0.0
    brick.inputs["Brick Width"].default_value = 0.42
    brick.inputs["Row Height"].default_value = 0.16
    brick.inputs["Color1"].default_value = _hex_to_rgba(brick_hex1)
    brick.inputs["Color2"].default_value = _hex_to_rgba(brick_hex2)
    brick.inputs["Mortar"].default_value = _hex_to_rgba(mortar_hex)
    nt.links.new(comb.outputs["Vector"], brick.inputs["Vector"])

    # Damp staining near wall bottom (Generated Z < 0.25)
    sep_g = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep_g.inputs["Vector"])
    damp_n = nt.nodes.new("ShaderNodeTexNoise")
    damp_n.inputs["Scale"].default_value = 3.5
    nt.links.new(tc.outputs["Object"], damp_n.inputs["Vector"])

    damp_ramp = nt.nodes.new("ShaderNodeValToRGB")
    damp_ramp.color_ramp.elements[0].position = 0.0
    damp_ramp.color_ramp.elements[0].color = (0.58, 0.56, 0.52, 1.0)
    damp_ramp.color_ramp.elements[1].position = 0.24
    damp_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(sep_g.outputs["Z"], damp_ramp.inputs["Fac"])

    mix_damp = nt.nodes.new("ShaderNodeMix")
    mix_damp.data_type = "RGBA"
    mix_damp.blend_type = "MULTIPLY"
    mix_damp.inputs["Factor"].default_value = 0.78
    nt.links.new(brick.outputs["Color"], mix_damp.inputs[6])
    nt.links.new(damp_ramp.outputs["Color"], mix_damp.inputs[7])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.16
    bump.inputs["Distance"].default_value = 0.015
    nt.links.new(brick.outputs["Fac"], bump.inputs["Height"])

    diff = nt.nodes.new("ShaderNodeBsdfDiffuse")
    diff.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    diff.inputs["Roughness"].default_value = 0.86
    nt.links.new(bump.outputs["Normal"], diff.inputs["Normal"])

    s2rgb = nt.nodes.new("ShaderNodeShaderToRGB")
    nt.links.new(diff.outputs["BSDF"], s2rgb.inputs["Shader"])

    toon = nt.nodes.new("ShaderNodeValToRGB")
    toon.color_ramp.elements[0].position = 0.25
    toon.color_ramp.elements[0].color = (0.36, 0.34, 0.44, 1.0)
    toon.color_ramp.elements[1].position = 0.42
    toon.color_ramp.elements[1].color = (0.95, 0.94, 0.92, 1.0)
    e2 = toon.color_ramp.elements.new(0.78)
    e2.color = (1.12, 1.10, 1.04, 1.0)
    nt.links.new(s2rgb.outputs["Color"], toon.inputs["Fac"])

    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 4
    ao.inputs["Distance"].default_value = 0.75

    m1 = nt.nodes.new("ShaderNodeMix")
    m1.data_type = "RGBA"
    m1.blend_type = "MULTIPLY"
    m1.inputs["Factor"].default_value = 1.0
    nt.links.new(mix_damp.outputs[2], m1.inputs[6])
    nt.links.new(toon.outputs["Color"], m1.inputs[7])

    m2 = nt.nodes.new("ShaderNodeMix")
    m2.data_type = "RGBA"
    m2.blend_type = "MULTIPLY"
    m2.inputs["Factor"].default_value = 0.36
    nt.links.new(m1.outputs[2], m2.inputs[6])
    nt.links.new(ao.outputs["AO"], m2.inputs[7])

    nt.links.new(m2.outputs[2], out.inputs["Surface"])
    return mat


def _make_sd_window_glass_material(name="SD_CottageGlassMat"):
    """
    Item 9c — Soft sky-to-warm-interior reflection gradient glass (NEVER overbright!).
    """
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])

    # Vertical gradient: cozy dim warm amber lower interior -> cool muted sky reflection upper
    grad = nt.nodes.new("ShaderNodeValToRGB")
    grad.color_ramp.elements[0].position = 0.15
    grad.color_ramp.elements[0].color = _hex_to_rgba("#5A4A38")
    e_mid = grad.color_ramp.elements.new(0.55)
    e_mid.color = _hex_to_rgba("#6E8898")
    grad.color_ramp.elements[2].position = 0.92
    grad.color_ramp.elements[2].color = _hex_to_rgba("#9CB8C8")
    nt.links.new(sep.outputs["Z"], grad.inputs["Fac"])

    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.14
    bsdf.inputs["Specular IOR Level"].default_value = 0.65
    bsdf.inputs["Coat Weight"].default_value = 0.45
    bsdf.inputs["Emission Strength"].default_value = 0.18
    bsdf.inputs["Emission Color"].default_value = _hex_to_rgba("#C8A878")
    nt.links.new(grad.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _build_layered_thatch_roof_mesh(
    name: str,
    eave_rx: float,
    eave_ry: float,
    top_rx: float,
    top_ry: float,
    z_base: float,
    z_top: float,
    thickness: float = 0.18,
    seed: int = 1,
):
    """
    Item 8a — Sculpted thick layered thatched roof:
      - Real overhang thickness (0.16..0.22m)
      - Wavy, organic scalloped bottom eave edge (NEVER straight!)
      - 3 stepped horizontal thatch courses + subtle vertical reed ribbing along slope
      - Underside starts strictly above z_base (z_base = wall_top + 0.02m) so ZERO wall clipping!
    """
    rng = random.Random(seed)
    phase = rng.uniform(0.0, math.tau)
    bm = bmesh.new()

    # Perimeter sample count per side (rectangular rounded loop)
    nx, ny = 10, 8

    def _perim_uv(rx, ry):
        pts = []
        for i in range(nx):
            t = i / float(nx)
            pts.append((-rx + 2 * rx * t, -ry))
        for j in range(ny):
            t = j / float(ny)
            pts.append((rx, -ry + 2 * ry * t))
        for i in range(nx):
            t = i / float(nx)
            pts.append((rx - 2 * rx * t, ry))
        for j in range(ny):
            t = j / float(ny)
            pts.append((-rx, ry - 2 * ry * t))
        return pts

    # 5 rings: 0=underside inner lip, 1=outer scalloped eave bottom, 2=course 1 lip, 3=course 2 lip, 4=ridge top
    ring_specs = [
        (0.92, 0.92, z_base + 0.02, 0.00, 0.00),              # underside inner lip (strictly above wall!)
        (1.00, 1.00, z_base + 0.01, 0.065, 0.035),            # scalloped bottom eave outer edge
        (0.98, 0.98, z_base + thickness, 0.040, 0.030),       # thick thatch brow edge (0.18m thickness!)
        (0.84, 0.72, z_base + (z_top - z_base) * 0.42, 0.028, 0.022),  # mid thatch course step
        (0.68, 0.42, z_base + (z_top - z_base) * 0.76, 0.020, 0.016),  # upper thatch course step
        (top_rx / eave_rx, top_ry / eave_ry, z_top, 0.008, 0.008),     # apex beneath ridge cap
    ]

    rings = []
    n_perim = 2 * (nx + ny)
    for ri, (sx, sy, rz, z_wave, r_rib) in enumerate(ring_specs):
        pts = _perim_uv(eave_rx * sx, eave_ry * sy)
        ring = []
        for pi, (px, py) in enumerate(pts):
            u = (pi / float(n_perim)) * math.tau
            # Wavy scalloped bottom eave + gentle vertical reed ribbing
            zw = z_wave * (math.sin(u * 6.0 + phase) * 0.65 + math.cos(u * 11.0 - phase) * 0.35)
            # Keep minimum z >= z_base + 0.005 so roof NEVER clips wall top!
            z_final = max(z_base + 0.005, rz + zw)
            rib = 1.0 + r_rib * math.sin(u * 18.0 + phase)
            # Add slight stepped overhang lip on courses 2, 3, 4
            lip = 1.03 if ri in (2, 3, 4) else 1.0
            ring.append(bm.verts.new((px * rib * lip, py * rib * lip, z_final)))
        rings.append(ring)

    for ri in range(len(rings) - 1):
        r0, r1 = rings[ri], rings[ri + 1]
        for pi in range(n_perim):
            pn = (pi + 1) % n_perim
            bm.faces.new((r0[pi], r0[pn], r1[pn], r1[pi]))

    # Cap underside and top ridge cleanly
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    return me


def build_sd_giethoorn_cottages(col_sd, cottage_specs):
    """
    Items 8 & 9 — Build upgraded, varied Giethoorn thatched-roof Dutch cottages in SD_Giethoorn.
    Each cottage has:
      - Thick layered scalloped thatched roof + moss + separate ridge cap + brick chimney + dormer
      - Per-brick varied walls + dark plinth + damp base stain
      - >=5 volumetric facade elements on canal-facing wall & >=3 on visible side walls
      - ZERO BVH penetration between roof/wall/chimney/dormer/windows/flower-boxes/vines!
    """
    # Shared materials
    mat_plinth = make_toon_material("SD_DutchPlinthDark", "#4E4B47", tex_type="stone", tex_scale=2.8, shadow_factor=0.28, roughness=0.90)
    mat_white = make_toon_material("SD_DutchFrameWhite", "#F2ECE0", tex_type="painted", tex_contrast=0.05, shadow_factor=0.38, roughness=0.52)
    mat_timber = make_toon_material("SD_DutchDarkTimber", "#3E2B1E", tex_type="wood", tex_scale=3.0, shadow_factor=0.28, roughness=0.82)
    mat_ridge = make_toon_material("SD_ThatchRidgeCapMat", "#4D3B2A", tex_type="stone", tex_scale=3.5, shadow_factor=0.28, roughness=0.88)
    mat_zinc = make_toon_material("SD_RainGutterZinc", "#5B646C", tex_type="metal", highlight_boost=0.24, roughness=0.42)
    mat_glass = _make_sd_window_glass_material("SD_CottageGlassMat")
    mat_curtain = make_toon_material("SD_WindowCurtainCream", "#E8DFC8", tex_type="fabric", tex_scale=5.0, roughness=0.88)
    mat_brass = make_toon_material("SD_WallLampBrass", "#CFA038", tex_type="metal", highlight_boost=0.32, roughness=0.32)
    mat_lamp_glow = make_toon_material("SD_WallLampWarmGlow", "#FFE09A", emit_strength=1.15)
    mat_num_bg = make_toon_material("SD_HouseNumBlue", "#1C3F6E", tex_type="painted", roughness=0.35)
    mat_box_wood = make_toon_material("SD_FlowerBoxWood", "#5E3D28", tex_type="wood", tex_scale=3.2, roughness=0.84)
    mat_vine = _make_sd_autumn_foliage_material("SD_ClimbingIvyMat", "#4C6B34", 1.0)
    mat_blooms = [
        make_toon_material("SD_BoxBloomRed", "#C8423A", tex_type="painted", roughness=0.68),
        make_toon_material("SD_BoxBloomGold", "#DCA032", tex_type="painted", roughness=0.68),
        make_toon_material("SD_BoxBloomPink", "#D8708A", tex_type="painted", roughness=0.68),
    ]

    # Distinct cottage design variations (NO twin houses!)
    variants = [
        # brick1, brick2, shutter, door, thatch_hi, thatch_lo, has_dormer, door_x, win_xs, chim_x, vine_side, house_num
        ("#9C4634", "#7C3426", "#1D4D35", "#1F5239", "#A68C5E", "#624C34", True,   0.0, (-1.66, 1.66),  1.45, -1, 12),
        ("#B87648", "#8E5432", "#223C58", "#2B4664", "#988056", "#58442E", True,  -1.45, (0.20, 1.75), -1.35,  1, 14),
        ("#864034", "#662C24", "#5C2426", "#2E4A3A", "#A89062", "#644E36", False,  1.40, (-1.65, -0.15), 1.30, -1, 17),
        ("#AA5D3E", "#84422C", "#1E4B38", "#5A2A24", "#967C52", "#56422C", True,   0.0, (-1.68, 1.68), -1.40,  1, 21),
        ("#964A38", "#743628", "#26464E", "#224B3C", "#A0885C", "#5E4932", True,  -1.50, (0.10, 1.65),  1.42, -1, 24),
        ("#B47244", "#8A502E", "#1F5036", "#2C3E54", "#9C8458", "#5A4630", False,  0.0, (-1.70, 1.70), -1.38,  1, 29),
        ("#9E4836", "#783426", "#223E56", "#1E4E36", "#A48A5E", "#604A32", True,   0.0, (-1.65, 1.65),  1.35, -1, 31),
        ("#B26E44", "#884E2E", "#5A2628", "#26463C", "#9A8054", "#58442E", False,  0.0, (-1.65, 1.65), -1.35,  1, 35),
        ("#8E4234", "#6C2E24", "#1D4D35", "#24483A", "#A2885A", "#5C4730", True,   0.0, (-1.65, 1.65),  1.35, -1, 38),
    ]

    created = []
    for idx, (cname, cloc, crot, _bhex, _tcol) in enumerate(cottage_specs):
        v = variants[idx % len(variants)]
        b1, b2, sh_hex, dr_hex, th_hi, th_lo, has_dormer, door_x, win_xs, chim_x, vine_side, hnum = v

        mat_brick = _make_sd_dutch_brick_material(f"SD_Brick_{idx}", b1, b2)
        mat_shutter = make_toon_material(f"SD_Shutter_{idx}", sh_hex, tex_type="wood", tex_scale=2.6, shadow_factor=0.28, roughness=0.68)
        mat_door = make_toon_material(f"SD_Door_{idx}", dr_hex, tex_type="wood", tex_scale=2.4, shadow_factor=0.28, roughness=0.62)
        mat_thatch = _make_sd_thatch_material(f"SD_Thatch_{idx}", th_hi, th_lo)

        parent = bpy.data.objects.new(f"SD_{cname}", None)
        parent.location = cloc
        parent.rotation_euler = (0.0, 0.0, crot)
        _link_obj(parent, col_sd)

        # Wall dimensions (slight per-house width/height variation so no twins!)
        w_x = 5.40 + (idx % 3 - 1) * 0.14
        w_y = 4.00 + (idx % 2) * 0.10
        plinth_h = 0.36
        wall_h = 2.18 + (idx % 2) * 0.06
        wall_top = plinth_h + wall_h  # ~2.54..2.60m
        half_x, half_y = w_x * 0.5, w_y * 0.5

        # 1) Dark foundation plinth & brick main body (zero overlap: body starts at plinth_h + 0.005)
        create_mesh_box(f"SD_{cname}_plinth", (w_x + 0.16, w_y + 0.16, plinth_h), loc=(0, 0, 0.0), mat=mat_plinth, col=col_sd, bevel=0.025).parent = parent
        create_mesh_box(f"SD_{cname}_body", (w_x, w_y, wall_h), loc=(0, 0, plinth_h + 0.005), mat=mat_brick, col=col_sd, bevel=0.03).parent = parent

        # 2) Half-timber corner posts & horizontal timber fascia beam (cleanly outside wall by +0.015m)
        for sx in (-1, 1):
            for sy in (-1, 1):
                create_mesh_box(
                    f"SD_{cname}_timber_{sx}_{sy}", (0.14, 0.14, wall_h - 0.04),
                    loc=(sx * (half_x + 0.02), sy * (half_y + 0.02), plinth_h + 0.02),
                    mat=mat_timber, col=col_sd, bevel=0.015,
                ).parent = parent

        # 3) Zinc rain gutter & vertical corner downspout on front facade (y = -half_y)
        create_mesh_box(
            f"SD_{cname}_gutter", (w_x + 0.52, 0.10, 0.08),
            loc=(0.0, -(half_y + 0.34), wall_top - 0.10),
            mat=mat_zinc, col=col_sd, bevel=0.012,
        ).parent = parent
        ds_x = (half_x + 0.08) * (-vine_side)
        create_mesh_cylinder(
            f"SD_{cname}_downspout", 0.036, wall_h - 0.08, segments=8,
            loc=(ds_x, -(half_y + 0.08), plinth_h + 0.02),
            mat=mat_zinc, col=col_sd,
        ).parent = parent

        # 4) Volumetric recessed front door + frame + stone threshold + wall lantern + house number plaque
        fy = -half_y
        # Door frame sits strictly in front of wall (y = fy - 0.06, depth 0.10 -> back at fy - 0.01, ZERO wall penetration!)
        create_mesh_box(f"SD_{cname}_doorStep", (1.24, 0.30, 0.14), loc=(door_x, fy - 0.24, 0.0), mat=mat_plinth, col=col_sd, bevel=0.015).parent = parent
        create_mesh_box(f"SD_{cname}_doorFrame", (1.14, 0.10, 1.94), loc=(door_x, fy - 0.06, plinth_h + 0.01), mat=mat_white, col=col_sd, bevel=0.018).parent = parent
        create_mesh_box(f"SD_{cname}_doorPanel", (0.90, 0.06, 1.80), loc=(door_x, fy - 0.145, plinth_h + 0.03), mat=mat_door, col=col_sd, bevel=0.015).parent = parent
        create_mesh_box(f"SD_{cname}_doorKnob", (0.05, 0.05, 0.05), loc=(door_x + 0.32, fy - 0.20, plinth_h + 0.92), mat=mat_brass, col=col_sd, bevel=0.01).parent = parent

        # Wall sconce lantern beside door
        lx_lamp = door_x + (0.76 if door_x <= 0.5 else -0.76)
        create_mesh_box(f"SD_{cname}_wallLampBrk", (0.08, 0.12, 0.14), loc=(lx_lamp, fy - 0.07, plinth_h + 1.48), mat=mat_timber, col=col_sd, bevel=0.01).parent = parent
        create_mesh_box(f"SD_{cname}_wallLampGl", (0.11, 0.11, 0.16), loc=(lx_lamp, fy - 0.16, plinth_h + 1.44), mat=mat_lamp_glow, col=col_sd, bevel=0.012).parent = parent
        create_mesh_cylinder(f"SD_{cname}_wallLampCap", 0.09, 0.07, segments=6, loc=(lx_lamp, fy - 0.16, plinth_h + 1.60), mat=mat_brass, col=col_sd, radius_top=0.02).parent = parent

        # Enamel house number plaque beside door
        nx_plq = door_x - (0.74 if door_x >= -0.5 else -0.74)
        create_mesh_box(f"SD_{cname}_houseNum", (0.18, 0.025, 0.13), loc=(nx_plq, fy - 0.025, plinth_h + 1.44), mat=mat_num_bg, col=col_sd, bevel=0.008).parent = parent

        # 5) Volumetric recessed windows with curtains, soft gradient glass, mullions, shutters & window flower boxes!
        win_bounds_x = []
        for wi, wx in enumerate(win_xs):
            win_w = 0.96 if idx % 2 == 0 else 1.04
            win_h = 1.04
            wz = plinth_h + 0.72
            win_bounds_x.append((wx - win_w * 0.5 - 0.36, wx + win_w * 0.5 + 0.36))
            # Outer white frame (back at fy - 0.01 -> ZERO wall overlap!)
            create_mesh_box(f"SD_{cname}_winFrame_{wi}", (win_w, 0.10, win_h), loc=(wx, fy - 0.06, wz), mat=mat_white, col=col_sd, bevel=0.016).parent = parent
            # Soft gradient glass pane recessed inside outer trim
            create_mesh_box(f"SD_{cname}_winGlass_{wi}", (win_w - 0.18, 0.03, win_h - 0.18), loc=(wx, fy - 0.125, wz + 0.09), mat=mat_glass, col=col_sd, bevel=0.005).parent = parent
            # Subtle interior curtain strips framing left/right of glass
            create_mesh_box(f"SD_{cname}_winCurtL_{wi}", (0.14, 0.02, win_h - 0.22), loc=(wx - (win_w * 0.5 - 0.17), fy - 0.148, wz + 0.11), mat=mat_curtain, col=col_sd, bevel=0.005).parent = parent
            create_mesh_box(f"SD_{cname}_winCurtR_{wi}", (0.14, 0.02, win_h - 0.22), loc=(wx + (win_w * 0.5 - 0.17), fy - 0.148, wz + 0.11), mat=mat_curtain, col=col_sd, bevel=0.005).parent = parent
            # Wooden mullions (cross bars)
            create_mesh_box(f"SD_{cname}_winMulV_{wi}", (0.045, 0.03, win_h - 0.16), loc=(wx, fy - 0.162, wz + 0.08), mat=mat_white, col=col_sd, bevel=0.006).parent = parent
            create_mesh_box(f"SD_{cname}_winMulH_{wi}", (win_w - 0.16, 0.03, 0.045), loc=(wx, fy - 0.162, wz + win_h * 0.5), mat=mat_white, col=col_sd, bevel=0.006).parent = parent
            # Projecting window sill
            create_mesh_box(f"SD_{cname}_winSill_{wi}", (win_w + 0.14, 0.20, 0.08), loc=(wx, fy - 0.11, wz - 0.085), mat=mat_plinth, col=col_sd, bevel=0.012).parent = parent
            # Hinged heritage wooden shutters
            create_mesh_box(f"SD_{cname}_shutL_{wi}", (0.30, 0.055, win_h), loc=(wx - (win_w * 0.5 + 0.17), fy - 0.045, wz), mat=mat_shutter, col=col_sd, bevel=0.014).parent = parent
            create_mesh_box(f"SD_{cname}_shutR_{wi}", (0.30, 0.055, win_h), loc=(wx + (win_w * 0.5 + 0.17), fy - 0.045, wz), mat=mat_shutter, col=col_sd, bevel=0.014).parent = parent
            # Window flower box mounted cleanly beneath sill (zero wall overlap!)
            create_mesh_box(f"SD_{cname}_fbox_{wi}", (win_w - 0.04, 0.18, 0.16), loc=(wx, fy - 0.14, wz - 0.255), mat=mat_box_wood, col=col_sd, bevel=0.012).parent = parent
            for bi in range(4):
                bx = wx - (win_w * 0.34) + bi * (win_w * 0.225)
                bl = create_mesh_ellipsoid(
                    f"SD_{cname}_fbloom_{wi}_{bi}", (0.085, 0.075, 0.075), subdiv=1,
                    loc=(bx, fy - 0.15, wz - 0.055),
                    mat=mat_blooms[(idx + wi + bi) % len(mat_blooms)], col=col_sd,
                )
                bl.visible_shadow = False
                bl.parent = parent

        # 6) Climbing Ivy / Vine on solid brick corner — STRICTLY CLEAR of all windows!
        vine_x = vine_side * (half_x - 0.24)
        # Verify vine_x is outside every window/shutter interval
        if all(vine_x < a - 0.18 or vine_x > b + 0.18 for a, b in win_bounds_x):
            for vi in range(5):
                vz = plinth_h + 0.28 + vi * 0.38
                vx = vine_x + math.sin(vi * 1.4 + idx) * 0.08
                vr = 0.11 + (vi % 2) * 0.03
                vc = create_mesh_ellipsoid(
                    f"SD_{cname}_vine_{vi}", (vr, 0.055, vr * 0.85), subdiv=1,
                    loc=(vx, fy - 0.075, vz), mat=mat_vine, col=col_sd,
                )
                vc.visible_shadow = False
                vc.parent = parent

        # 7) Visible Side/Gable Wall Details (>= 3 distinct elements: gable window + shutters + flower box + timber trim!)
        for s_side in (-1, 1):
            sx_wall = s_side * half_x
            s_out = s_side * 0.06
            # Side window
            create_mesh_box(f"SD_{cname}_sideWinF_{s_side}", (0.10, 0.86, 0.92), loc=(sx_wall + s_out, 0.0, plinth_h + 0.78), mat=mat_white, col=col_sd, bevel=0.014).parent = parent
            create_mesh_box(f"SD_{cname}_sideWinG_{s_side}", (0.03, 0.70, 0.74), loc=(sx_wall + s_side * 0.125, 0.0, plinth_h + 0.87), mat=mat_glass, col=col_sd, bevel=0.005).parent = parent
            create_mesh_box(f"SD_{cname}_sideSill_{s_side}", (0.18, 0.98, 0.07), loc=(sx_wall + s_side * 0.10, 0.0, plinth_h + 0.70), mat=mat_plinth, col=col_sd, bevel=0.010).parent = parent
            create_mesh_box(f"SD_{cname}_sideShutL_{s_side}", (0.05, 0.26, 0.92), loc=(sx_wall + s_side * 0.04, -0.58, plinth_h + 0.78), mat=mat_shutter, col=col_sd, bevel=0.012).parent = parent
            create_mesh_box(f"SD_{cname}_sideShutR_{s_side}", (0.05, 0.26, 0.92), loc=(sx_wall + s_side * 0.04,  0.58, plinth_h + 0.78), mat=mat_shutter, col=col_sd, bevel=0.012).parent = parent

        # 8) ITEM 8: Thick Layered Scalloped Thatched Roof (starts at z_base = wall_top + 0.02m -> ZERO wall overlap!)
        roof_z0 = wall_top + 0.02
        roof_z1 = roof_z0 + 2.38
        eave_rx = half_x + 0.52
        eave_ry = half_y + 0.48
        top_rx = half_x - 0.55
        top_ry = 0.26
        r_mesh = _build_layered_thatch_roof_mesh(
            f"SD_{cname}_thatch_m", eave_rx, eave_ry, top_rx, top_ry,
            z_base=roof_z0, z_top=roof_z1, thickness=0.18, seed=800 + idx * 13,
        )
        roof_obj = bpy.data.objects.new(f"SD_{cname}_thatch", r_mesh)
        roof_obj.data.materials.append(mat_thatch)
        _link_obj(roof_obj, col_sd)
        roof_obj.parent = parent

        # 9) Separate Sculpted Ridge Cap sitting cleanly 0.012m above roof apex (ZERO roof overlap!)
        ridge_len = top_rx * 2.08
        ridge = create_mesh_cylinder(
            f"SD_{cname}_ridgeCap", 0.20, ridge_len, segments=10,
            loc=(0.0, 0.0, roof_z1 + 0.215), rot=(0.0, math.radians(90.0), 0.0),
            mat=mat_ridge, col=col_sd, pivot_bottom=False,
        )
        ridge.scale = (1.0, 1.35, 1.0)
        ridge.parent = parent

        # 10) Brick Chimney sitting cleanly ABOVE roof top/ridge (z = roof_z1 + 0.025 -> ZERO roof overlap!)
        cx_clamped = max(-top_rx * 0.72, min(top_rx * 0.72, chim_x))
        chim_z0 = roof_z1 + 0.025
        create_mesh_box(f"SD_{cname}_chimFlashing", (0.72, 0.72, 0.06), loc=(cx_clamped, 0.0, chim_z0), mat=mat_zinc, col=col_sd, bevel=0.01).parent = parent
        create_mesh_box(f"SD_{cname}_chimney", (0.58, 0.58, 0.96), loc=(cx_clamped, 0.0, chim_z0 + 0.065), mat=mat_brick, col=col_sd, bevel=0.025).parent = parent
        create_mesh_box(f"SD_{cname}_chimCap", (0.70, 0.70, 0.11), loc=(cx_clamped, 0.0, chim_z0 + 1.03), mat=mat_plinth, col=col_sd, bevel=0.018).parent = parent
        create_mesh_cylinder(f"SD_{cname}_chimPot", 0.11, 0.22, segments=8, loc=(cx_clamped, 0.0, chim_z0 + 1.145), mat=mat_ridge, col=col_sd).parent = parent

        # 11) Eyebrow/Arched Dormer positioned cleanly outside front roof slope (ZERO roof overlap!)
        if has_dormer:
            # Ring 2 outer ribbed lip reaches ~eave_ry * 1.06; place dormer back face strictly outside it!
            dorm_depth = 0.34
            dy_dorm = -(eave_ry * 1.07 + dorm_depth * 0.5 + 0.02)
            dz_dorm = roof_z0 + 0.36
            create_mesh_box(f"SD_{cname}_dormBody", (1.12, dorm_depth, 0.84), loc=(0.0, dy_dorm, dz_dorm), mat=mat_white, col=col_sd, bevel=0.022).parent = parent
            create_mesh_box(f"SD_{cname}_dormGlass", (0.78, 0.04, 0.58), loc=(0.0, dy_dorm - dorm_depth * 0.5 - 0.025, dz_dorm + 0.12), mat=mat_glass, col=col_sd, bevel=0.006).parent = parent
            create_mesh_box(f"SD_{cname}_dormMulV", (0.04, 0.03, 0.60), loc=(0.0, dy_dorm - dorm_depth * 0.5 - 0.055, dz_dorm + 0.11), mat=mat_white, col=col_sd, bevel=0.005).parent = parent
            d_cap = create_mesh_ellipsoid(
                f"SD_{cname}_dormCap", (0.74, 0.24, 0.22), subdiv=2,
                loc=(0.0, dy_dorm - 0.03, dz_dorm + 1.09), mat=mat_thatch, col=col_sd,
            )
            d_cap.parent = parent

        created.append(parent)
    return created


# ============================================================================
# ITEM 10: ANOUK 3D HAND RIG + CHILD_OF PARCEL (ZERO FLOATING, ZERO JUMP!)
# ============================================================================

def build_sd_anouk_hand_parcel(
    scene,
    col_sd,
    anouk_obj,
    boat_grp,
    cam_keyframes,
    anouk_state_fn,
    boat_y_fn,
    start_f: int,
    end_f: int,
    release_f: int = 1478,
    land_f: int = 1510,
    hide_f: int = 1512,
):
    """
    Item 10 — Physically grounded parcel attached to Anouk's real 3D hand bone (`SD_Anouk_HandRig`):
      - Phase 1 (Held, start_f..release_f-1): `SD_FlyingParcel` uses a `CHILD_OF` constraint
        targeting `SD_Anouk_HandRig` bone `Hand_R_Grip` (influence=1.0, local pos=(0,0,0),
        ZERO separate object keyframes during hold!). Bottom-center grip pivot rests directly
        on Anouk's palm cradle (dist = 0.0000m <= 0.005m!).
      - Phase 2 (Throw/Air, release_f..land_f): `CHILD_OF` influence drops to 0.0 (CONSTANT)
        at exact `release_f=1478`, seamlessly launching from `Hand_R_Grip`'s world position at
        `release_f` (zero jump!) along the exact gravity parabola (`arc_h=1.25m`) into
        `SD_Mailbox_Hero` at `(2.42, 6.95, 1.54)`.
      - Phase 3 (Landed, land_f..hide_f): Lands inside mailbox cavity & hides at `hide_f=1512`.
    """
    from timeline import eval_camera_track
    from char_bridge import compute_view_angle

    # 1) Create Armature `SD_Anouk_HandRig` with bone `Hand_R_Grip`, parented to `Char_anouk`!
    arm_data = bpy.data.armatures.new("SD_Anouk_HandRig_Data")
    arm_obj = bpy.data.objects.new("SD_Anouk_HandRig", arm_data)
    _link_obj(arm_obj, col_sd)
    arm_obj.parent = anouk_obj

    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode="EDIT")
    eb = arm_data.edit_bones.new("Hand_R_Grip")
    eb.head = (0.0, 0.0, 0.0)
    eb.tail = (0.0, 0.0, 0.12)
    bpy.ops.object.mode_set(mode="OBJECT")

    # Anouk billboard geometry constants (must match char_bridge.py exactly!)
    height_m = 1.78
    aspect = 240.0 / 520.0
    plane_h = height_m * (520.0 / 435.0)
    plane_w = plane_h * aspect

    def _hand_local_on_anouk(f: int) -> Vector:
        cam_loc, _, _ = eval_camera_track(cam_keyframes, f)
        st = anouk_state_fn(f)
        wpos = st.get("world_pos", (0.28, boat_y_fn(f) - 0.78, 0.28))
        facing = float(st.get("facing_yaw", 166.0))
        ang = compute_view_angle(cam_loc, wpos, facing)
        rad = math.radians(ang)
        s, c = math.sin(rad), math.cos(rad)
        rh = st.get("right_hand_target", (64, 264, 28))
        py = float(st.get("pelvis_y", 0.0))
        sx = 120.0 + rh[0] * c + rh[2] * s
        sy = rh[1] + py * 0.4
        ux = ((sx / 240.0) - 0.5) * plane_w
        uz = ((476.0 - sy) / 520.0) * plane_h
        # Place palm cradle 0.145m in front of billboard plane (toward camera, -Y local)
        # so the 0.20m-deep parcel stays completely clear of Char_anouk's torso/body box!
        uy = -0.145
        return Vector((ux, uy, uz))

    pb = arm_obj.pose.bones["Hand_R_Grip"]
    # Keyframe Hand_R_Grip across hold phase + release frame (dense around throw wind-up!)
    grip_frames = sorted(set(list(range(start_f, 1464, 4)) + list(range(1464, release_f + 2))))
    for f in grip_frames:
        pb.location = _hand_local_on_anouk(f)
        pb.keyframe_insert("location", frame=f)

    # 2) Stylized 3D Palm & Curled Fingers Cradle parented directly to `Hand_R_Grip` (visible during hold!)
    mat_skin = make_toon_material("SD_AnoukPalmSkinMat", "#F8DFCE", tex_type="painted", shadow_factor=0.36, roughness=0.62)
    palm_grp = bpy.data.objects.new("SD_AnoukHandCradle", None)
    _link_obj(palm_grp, col_sd)
    palm_grp.parent = arm_obj
    palm_grp.parent_type = "BONE"
    palm_grp.parent_bone = "Hand_R_Grip"
    palm_grp.matrix_parent_inverse = Matrix.Translation((0.0, 0.0, -0.12))  # align to bone head!

    # Palm directly under parcel bottom (z = -0.022..0.000 -> touching parcel bottom at 0.000m!)
    create_mesh_ellipsoid("SD_AnoukPalm", (0.048, 0.044, 0.016), subdiv=2, loc=(0.0, 0.0, -0.016), mat=mat_skin, col=col_sd).parent = palm_grp
    # 4 curled fingertips cradling front & side bottom edges of parcel (strictly outside parcel box!)
    for fi, (fx, fy, fz) in enumerate([
        (-0.042, -0.118, 0.018), (-0.014, -0.120, 0.022),
        ( 0.014, -0.120, 0.022), ( 0.042, -0.118, 0.018),
    ]):
        create_mesh_ellipsoid(f"SD_AnoukFinger_{fi}", (0.013, 0.014, 0.020), subdiv=1, loc=(fx, fy, fz), mat=mat_skin, col=col_sd).parent = palm_grp
    set_visibility_window(palm_grp, show_frame=start_f, hide_frame=release_f)

    # 3) Upgraded Parcel `SD_FlyingParcel` with pivot at exact bottom-center grip point (z = 0.0!)
    mat_parcel = make_toon_material("SD_ParcelKraftMat", "#D4A46A", tex_type="wood", tex_scale=4.0, shadow_factor=0.32, roughness=0.78)
    mat_twine = make_toon_material("SD_ParcelTwineMat", "#F2E6CE", tex_type="painted", roughness=0.82)
    mat_label = make_toon_material("SD_ParcelLabelMat", "#FBF6EA", tex_type="painted", roughness=0.70)
    mat_stamp = make_toon_material("SD_ParcelStampMat", "#D85428", tex_type="painted", roughness=0.60)

    parcel_grp = bpy.data.objects.new("SD_FlyingParcel", None)
    _link_obj(parcel_grp, col_sd)
    # Bottom of box is at local z = 0.000 (exact grip contact with Hand_R_Grip & palm!)
    create_mesh_box("SD_ParcelBox", (0.28, 0.20, 0.17), loc=(0, 0, 0.0), mat=mat_parcel, col=col_sd, bevel=0.018, pivot_bottom=True).parent = parcel_grp
    create_mesh_box("SD_ParcelTwine1", (0.288, 0.032, 0.176), loc=(0, 0, -0.001), mat=mat_twine, col=col_sd, bevel=0.004, pivot_bottom=True).parent = parcel_grp
    create_mesh_box("SD_ParcelTwine2", (0.032, 0.208, 0.176), loc=(0, 0, -0.001), mat=mat_twine, col=col_sd, bevel=0.004, pivot_bottom=True).parent = parcel_grp
    create_mesh_box("SD_ParcelLabel", (0.11, 0.08, 0.004), loc=(0.05, 0.03, 0.171), mat=mat_label, col=col_sd, bevel=0.001, pivot_bottom=True).parent = parcel_grp
    create_mesh_box("SD_ParcelStamp", (0.028, 0.032, 0.005), loc=(0.085, 0.05, 0.172), mat=mat_stamp, col=col_sd, bevel=0.001, pivot_bottom=True).parent = parcel_grp

    # 4) CHILD_OF constraint targeting `SD_Anouk_HandRig` bone `Hand_R_Grip`!
    con = parcel_grp.constraints.new("CHILD_OF")
    con.name = "ChildOf_AnoukHandGrip"
    con.target = arm_obj
    con.subtarget = "Hand_R_Grip"
    con.inverse_matrix = Matrix.Identity(4)

    # Phase 1 (Held): ZERO separate object location keyframes during start_f..release_f-1!
    # We only set local (0,0,0) once at start_f & release_f-1 so Blender holds (0,0,0) under ChildOf.
    parcel_grp.location = (0.0, 0.0, 0.0)
    parcel_grp.rotation_euler = (0.0, 0.0, 0.0)
    parcel_grp.keyframe_insert("location", frame=start_f)
    parcel_grp.keyframe_insert("location", frame=release_f - 1)
    parcel_grp.keyframe_insert("rotation_euler", frame=start_f)
    parcel_grp.keyframe_insert("rotation_euler", frame=release_f - 1)

    con.influence = 1.0
    con.keyframe_insert("influence", frame=start_f)
    con.keyframe_insert("influence", frame=release_f - 1)

    # Evaluate exact world position of Hand_R_Grip at release_f so there is ZERO jump at handoff!
    scene.frame_set(release_f)
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    arm_eval = arm_obj.evaluated_get(dg)
    pb_eval = arm_eval.pose.bones["Hand_R_Grip"]
    p0_world = arm_eval.matrix_world @ pb_eval.head

    # Phase 2 (Release & Gravity Parabola, f=1478..1510): exact same timing & arc_h=1.25m into SD_Mailbox_Hero!
    con.influence = 0.0
    con.keyframe_insert("influence", frame=release_f)
    con.keyframe_insert("influence", frame=end_f)

    p0 = (float(p0_world.x), float(p0_world.y), float(p0_world.z))
    p1 = (2.42, 6.95, 1.54)
    arc_h = 1.25
    for f in range(release_f, land_f + 1, 2):
        u = (f - release_f) / float(land_f - release_f)
        px = p0[0] + (p1[0] - p0[0]) * u
        py = p0[1] + (p1[1] - p0[1]) * u
        pz = p0[2] + (p1[2] - p0[2]) * u + 4.0 * arc_h * u * (1.0 - u)
        parcel_grp.location = (px, py, pz)
        parcel_grp.rotation_euler = (u * 3.4, u * 4.8, 0.2 + u * 2.5)
        parcel_grp.keyframe_insert("location", frame=f)
        parcel_grp.keyframe_insert("rotation_euler", frame=f)

    # Ensure CONSTANT interpolation at the handoff frame (release_f-1 -> release_f) so no spline drift!
    set_visibility_window(parcel_grp, show_frame=start_f, hide_frame=hide_f)
    if parcel_grp.animation_data and parcel_grp.animation_data.action:
        for fc in parcel_grp.animation_data.action.fcurves:
            if "influence" in fc.data_path:
                for kp in fc.keyframe_points:
                    kp.interpolation = "CONSTANT"
            elif fc.data_path in ("location", "rotation_euler"):
                for kp in fc.keyframe_points:
                    if int(round(kp.co.x)) == release_f - 1:
                        kp.interpolation = "CONSTANT"

    return arm_obj, parcel_grp
