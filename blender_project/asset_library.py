"""
asset_library.py — High-Craft Chunky Low-to-Mid Poly Real-Reference 3D Asset Builders
Replaces EVERY primitive placeholder (cone mountains, 2-block cars, cone trees, cube flowers,
box ducks, block deer, cylinder NPCs) with expressive sculpted stylized 3D assets!
"""

import math
import random
import bpy
import bmesh

from style_engine import (
    make_toon_material,
    create_mesh_box,
    create_mesh_cylinder,
    create_mesh_ellipsoid,
    create_displaced_terrain,
    add_chunky_bevel,
)


# ============================================================================
# 1. STYLIZED ARTICULATED 3D NPCs (HARMONIOUS WITH 2.5D BEAN-HEAD CHARACTERS!)
# ============================================================================

def build_stylized_npc(
    name: str,
    loc,
    rot_z: float,
    coat_hex: str,
    pants_hex: str,
    accent_hex: str,
    skin_hex: str = "#F0C8A4",
    hair_hex: str = "#221A22",
    style: str = "casual",   # 'parka' | 'casual' | 'gho' | 'kira' | 'dutch'
    seated: bool = False,
    col=None,
):
    """Stylized bean-head NPC matching our 2.5D hero characters (NEVER a plain cylinder!)."""
    mat_coat = make_toon_material(f"NPC_Coat_{coat_hex}", coat_hex, tex_type="fabric", tex_scale=3.0)
    mat_pants = make_toon_material(f"NPC_Pants_{pants_hex}", pants_hex, tex_type="fabric", tex_scale=3.0)
    mat_acc = make_toon_material(f"NPC_Acc_{accent_hex}", accent_hex, tex_type="fabric", tex_scale=3.0)
    mat_skin = make_toon_material(f"NPC_Skin_{skin_hex}", skin_hex, tex_type="painted", tex_scale=2.0)
    mat_hair = make_toon_material(f"NPC_Hair_{hair_hex}", hair_hex, tex_type="painted", tex_scale=2.5)
    mat_eye = make_toon_material("NPC_EyeDark", "#1A141E", tex_type="painted")

    root = bpy.data.objects.new(name, None)
    root.location = loc
    root.rotation_euler = (0, 0, rot_z)
    (col if col is not None else bpy.context.scene.collection).objects.link(root)

    # Legs (standing grounded at Z=0 or bent seated!)
    hip_z = 0.48 if seated else 0.72
    for sx in (-0.11, 0.11):
        if seated:
            thigh = create_mesh_cylinder(f"{name}_th_{sx}", 0.065, 0.34, segments=8, loc=(sx, 0.12, hip_z), rot=(math.radians(82), 0, 0), mat=mat_pants, col=col, pivot_bottom=False)
            shin = create_mesh_cylinder(f"{name}_sh_{sx}", 0.055, 0.44, segments=8, loc=(sx, 0.28, 0.04), mat=mat_pants, col=col)
            thigh.parent = root; shin.parent = root
        else:
            leg = create_mesh_cylinder(f"{name}_leg_{sx}", 0.062, 0.72, segments=8, loc=(sx, 0.0, 0.0), mat=mat_pants, col=col)
            boot = create_mesh_box(f"{name}_boot_{sx}", (0.14, 0.22, 0.11), loc=(sx, 0.04, 0.0), mat=mat_eye, col=col, bevel=0.03)
            leg.parent = root; boot.parent = root

    # Sculpted capsule torso (Gho robe skirt / Kira long dress / bulky Arctic parka / casual jacket)
    if style == "kira":
        skirt = create_mesh_cylinder(f"{name}_kira", 0.24, 0.75, segments=12, loc=(0, 0, 0.06), mat=mat_coat, col=col, radius_top=0.17)
        skirt.parent = root
        torso = create_mesh_ellipsoid(f"{name}_torso", (0.21, 0.16, 0.28), subdiv=2, loc=(0, 0, hip_z + 0.30), mat=mat_acc, col=col)
    elif style == "gho":
        robe = create_mesh_cylinder(f"{name}_gho", 0.25, 0.46, segments=12, loc=(0, 0, hip_z - 0.18), mat=mat_coat, col=col, radius_top=0.22)
        sash = create_mesh_cylinder(f"{name}_kera", 0.23, 0.08, segments=12, loc=(0, 0, hip_z + 0.18), mat=mat_acc, col=col)
        robe.parent = root; sash.parent = root
        torso = create_mesh_ellipsoid(f"{name}_torso", (0.24, 0.18, 0.30), subdiv=2, loc=(0, 0, hip_z + 0.32), mat=mat_coat, col=col)
    else:
        rx = 0.27 if style == "parka" else 0.21
        torso = create_mesh_ellipsoid(f"{name}_torso", (rx, 0.19, 0.33), subdiv=2, loc=(0, 0, hip_z + 0.31), mat=mat_coat, col=col)
        belt = create_mesh_cylinder(f"{name}_belt", rx * 0.96, 0.07, segments=12, loc=(0, 0, hip_z + 0.14), mat=mat_acc, col=col)
        belt.parent = root
    torso.parent = root

    # Articulated arms
    for sx in (-1, 1):
        arm = create_mesh_cylinder(f"{name}_arm_{sx}", 0.055, 0.48, segments=8, loc=(sx * 0.26, 0.02, hip_z + 0.48), rot=(math.radians(14), math.radians(sx * 16), 0), mat=mat_coat, col=col, pivot_bottom=False)
        hand = create_mesh_ellipsoid(f"{name}_hand_{sx}", (0.055, 0.055, 0.055), subdiv=1, loc=(sx * 0.31, 0.08, hip_z + 0.24), mat=mat_skin if style != "parka" else mat_acc, col=col)
        arm.parent = root; hand.parent = root

    # Bean-head with eyes + hair / Arctic fur parka hood!
    head_z = hip_z + 0.80
    head = create_mesh_ellipsoid(f"{name}_head", (0.21, 0.19, 0.23), subdiv=2, loc=(0, 0, head_z), mat=mat_skin, col=col)
    head.parent = root
    for ex in (-0.07, 0.07):
        eye = create_mesh_ellipsoid(f"{name}_eye_{ex}", (0.028, 0.022, 0.036), subdiv=1, loc=(ex, 0.18, head_z + 0.02), mat=mat_eye, col=col)
        eye.parent = root
    if style == "parka":
        hood = create_mesh_ellipsoid(f"{name}_hood", (0.26, 0.23, 0.27), subdiv=2, loc=(0, -0.04, head_z + 0.01), mat=mat_coat, col=col)
        ruff = create_mesh_cylinder(f"{name}_ruff", 0.23, 0.09, segments=12, loc=(0, 0.08, head_z), rot=(math.radians(90), 0, 0), mat=mat_acc, col=col, pivot_bottom=False)
        hood.parent = root; ruff.parent = root
    else:
        hair = create_mesh_ellipsoid(f"{name}_hair", (0.22, 0.20, 0.16), subdiv=2, loc=(0, -0.02, head_z + 0.12), mat=mat_hair, col=col)
        hair.parent = root

    return root


# ============================================================================
# 2. SCULPTED LAYERED MOUNTAIN RANGES (ZERO PRIMITIVE CONES!)
# ============================================================================

def build_sculpted_mountain_range(name, loc, width, depth, max_height, rock_hex, cap_hex, seed=7, col=None, cap_ratio=0.58):
    """Multi-ridge serrated rocky mountain range with optional snow/pine ridge cap (ZERO cones!)."""
    rng = random.Random(seed)
    peaks = [(rng.uniform(-width * 0.36, width * 0.36), rng.uniform(-depth * 0.25, depth * 0.25), rng.uniform(0.65, 1.0) * max_height, rng.uniform(width * 0.16, width * 0.28)) for _ in range(5)]

    def _mtn_h(x, y):
        h = 0.0
        for px, py, ph, pr in peaks:
            d2 = ((x - px) / pr) ** 2 + ((y - py) / (pr * 0.72)) ** 2
            ridge = max(0.0, 1.0 - d2) ** 1.15
            # Sharp rocky crag ridge modulation
            crag = 0.86 + 0.14 * abs(math.sin((x - px) * 0.42 + (y - py) * 0.31))
            h = max(h, ph * ridge * crag)
        return h - 0.35

    mat_rock = make_toon_material(f"MtnRock_{rock_hex}", rock_hex, tex_type="stone", tex_scale=2.2, tex_contrast=0.25, shadow_blue=0.48)
    mtn = create_displaced_terrain(name, width, depth, subdiv=32, height_fn=_mtn_h, mat=mat_rock, col=col)
    mtn.location = loc

    if cap_hex:
        mat_cap = make_toon_material(f"MtnCap_{cap_hex}", cap_hex, tex_type="snow" if cap_hex.startswith("#E") or cap_hex.startswith("#F") else "foliage", tex_scale=2.5, shadow_blue=0.42)
        cap = create_displaced_terrain(
            f"{name}_Cap", width * 0.92, depth * 0.92, subdiv=24,
            height_fn=lambda x, y: (_mtn_h(x, y) + 0.28) if _mtn_h(x, y) > max_height * cap_ratio else (_mtn_h(x, y) - 1.2),
            mat=mat_cap, col=col,
        )
        cap.location = loc
    return mtn


# ============================================================================
# 3. ORGANIC STYLIZED TREES & HYDRANGEA BUSHES (ZERO CONES OR CUBES!)
# ============================================================================

def build_stylized_tree(name, loc, scale_s, trunk_hex, foliage_hexes, style="maple", col=None, seed=11):
    """Multi-branched organic stylized tree (maple, willow with drooping fronds, or tiered Himalayan pine)."""
    rng = random.Random(seed)
    mat_tr = make_toon_material(f"Trunk_{trunk_hex}", trunk_hex, tex_type="wood", tex_scale=2.2)
    f_mats = [make_toon_material(f"Leaf_{hx}", hx, tex_type="foliage", tex_scale=3.2, tex_contrast=0.22) for hx in foliage_hexes]

    grp = bpy.data.objects.new(name, None)
    grp.location = loc
    grp.scale = (scale_s, scale_s, scale_s)
    (col if col is not None else bpy.context.scene.collection).objects.link(grp)

    # Tapered organic trunk + root flare + 3 splitting boughs
    trunk = create_mesh_cylinder(f"{name}_trunk", 0.30, 3.2, segments=10, loc=(0, 0, 0), mat=mat_tr, col=col, radius_top=0.14)
    trunk.parent = grp
    for bi in range(3):
        ang = (bi / 3.0) * math.tau + rng.uniform(-0.3, 0.3)
        bough = create_mesh_cylinder(
            f"{name}_bough_{bi}", 0.12, 1.8, segments=8,
            loc=(math.cos(ang) * 0.35, math.sin(ang) * 0.35, 2.55),
            rot=(math.sin(ang) * 0.55, -math.cos(ang) * 0.55, 0),
            mat=mat_tr, col=col, radius_top=0.05,
        )
        bough.parent = grp

    canopy_grp = bpy.data.objects.new(f"{name}_Canopy", None)
    canopy_grp.location = (0, 0, 0)
    (col if col is not None else bpy.context.scene.collection).objects.link(canopy_grp)
    canopy_grp.parent = grp

    if style == "willow":
        # Lush multi-puff willow crown + graceful drooping weeping frond curtains!
        puffs = [(0, 0, 4.1, 1.9, 1.8, 1.3), (-1.2, 0.6, 3.6, 1.35, 1.3, 1.05), (1.2, -0.5, 3.7, 1.4, 1.35, 1.05), (0.3, 1.1, 3.5, 1.25, 1.2, 0.95)]
        for i, (px, py, pz, rx, ry, rz) in enumerate(puffs):
            p = create_mesh_ellipsoid(f"{name}_wp_{i}", (rx, ry, rz), subdiv=2, loc=(px, py, pz), mat=f_mats[i % len(f_mats)], col=col)
            p.parent = canopy_grp
        for fi in range(10):
            ang = (fi / 10.0) * math.tau
            r = rng.uniform(1.15, 1.95)
            frond = create_mesh_ellipsoid(
                f"{name}_frond_{fi}", (0.28, 0.28, 1.35), subdiv=1,
                loc=(math.cos(ang) * r, math.sin(ang) * r, 2.55 + rng.uniform(-0.3, 0.3)),
                mat=f_mats[fi % len(f_mats)], col=col,
            )
            frond.parent = canopy_grp
    elif style == "pine":
        # Layered organic tiered Himalayan pine bough puffs (NOT a single smooth cone!)
        for tier, (z, r, n_puffs) in enumerate([(2.1, 1.35, 6), (3.1, 1.05, 5), (4.0, 0.72, 4), (4.7, 0.42, 1)]):
            for pi in range(n_puffs):
                ang = (pi / max(1, n_puffs)) * math.tau + tier * 0.5
                px = math.cos(ang) * r * (0.0 if n_puffs == 1 else 0.7)
                py = math.sin(ang) * r * (0.0 if n_puffs == 1 else 0.7)
                p = create_mesh_ellipsoid(f"{name}_pp_{tier}_{pi}", (r * 0.72, r * 0.72, 0.55), subdiv=2, loc=(px, py, z), mat=f_mats[tier % len(f_mats)], col=col)
                p.parent = canopy_grp
    else:
        # Wide spreading Japanese Autumn Maple (Momiji) layered organic foliage clusters!
        puffs = [
            (0.0, 0.0, 4.4, 2.0, 1.85, 1.25),
            (-1.5, 0.5, 3.8, 1.55, 1.45, 1.0),
            (1.55, -0.4, 3.9, 1.6, 1.45, 1.05),
            (0.2, 1.4, 3.7, 1.45, 1.35, 0.95),
            (-0.4, -1.35, 3.65, 1.4, 1.35, 0.95),
            (1.0, 1.0, 4.35, 1.25, 1.2, 0.85),
        ]
        for i, (px, py, pz, rx, ry, rz) in enumerate(puffs):
            p = create_mesh_ellipsoid(f"{name}_mp_{i}", (rx, ry, rz), subdiv=2, loc=(px, py, pz), mat=f_mats[i % len(f_mats)], col=col)
            p.parent = canopy_grp

    return grp, canopy_grp


def build_hydrangea_cluster(name, loc, petal_hex, col=None, seed=5):
    """Organic lush Giethoorn hydrangea shrub with clustered blossom pom-poms (ZERO cubes!)."""
    rng = random.Random(seed)
    mat_leaf = make_toon_material("HydrangeaLeafDark", "#2E6938", tex_type="foliage", tex_scale=4.0)
    mat_bloom = make_toon_material(f"HydBloom_{petal_hex}", petal_hex, tex_type="foliage", tex_scale=4.5, highlight_boost=0.22)
    grp = bpy.data.objects.new(name, None)
    grp.location = loc
    (col if col is not None else bpy.context.scene.collection).objects.link(grp)

    # Organic leafy bush cushions
    for bx, by, bz, r in [(0, 0, 0.24, 0.42), (-0.28, 0.12, 0.20, 0.30), (0.28, -0.10, 0.20, 0.32)]:
        lf = create_mesh_ellipsoid(f"{name}_lf_{bx}", (r, r * 0.95, r * 0.68), subdiv=2, loc=(bx, by, bz), mat=mat_leaf, col=col)
        lf.parent = grp
    # 7 spherical hydrangea flower heads blooming out of foliage!
    for bi in range(7):
        ang = (bi / 7.0) * math.tau + rng.uniform(-0.2, 0.2)
        dist = 0.0 if bi == 0 else rng.uniform(0.18, 0.34)
        bz = 0.48 if bi == 0 else rng.uniform(0.32, 0.44)
        bl = create_mesh_ellipsoid(f"{name}_bl_{bi}", (0.14, 0.14, 0.13), subdiv=2, loc=(math.cos(ang) * dist, math.sin(ang) * dist, bz), mat=mat_bloom, col=col)
        bl.parent = grp
    return grp


# ============================================================================
# 4. REAL STYLIZED VEHICLES (SEDAN, BHUTAN TAXI, SUV — 4 SPINNING WHEELS!)
# ============================================================================

def build_stylized_vehicle(name, kind="taxi", body_hex="#F4F5F7", col=None):
    """Chunky mid-poly stylized vehicle with sloped windshield, cabin glass, lights, mirrors & 4 spinning spoked wheels!"""
    mat_body = make_toon_material(f"VehBody_{body_hex}", body_hex, tex_type="metal", tex_scale=2.5, highlight_boost=0.28)
    mat_roof = make_toon_material("TaxiYellowTop", "#F4BE1A", tex_type="metal", tex_scale=2.5) if kind == "taxi" else mat_body
    mat_glass = make_toon_material("VehGlass", "#69BCE0", tex_type="metal", highlight_boost=0.35)
    mat_tire = make_toon_material("VehTire", "#221E26", tex_type="painted")
    mat_rim = make_toon_material("VehRim", "#D6DDE6", tex_type="metal", highlight_boost=0.32)
    mat_hl = make_toon_material("VehHeadlight", "#FFF5BD", emit_strength=2.4)
    mat_tl = make_toon_material("VehTaillight", "#FF3B30", emit_strength=2.0)
    mat_bump = make_toon_material("VehBumper", "#2F3440", tex_type="metal")

    car = bpy.data.objects.new(name, None)
    (col if col is not None else bpy.context.scene.collection).objects.link(car)

    is_suv = (kind == "suv")
    # Sculpted beveled lower chassis + raised hood + sloped rear deck
    chassis = create_mesh_box(f"{name}_ch", (1.58, 3.25 if is_suv else 3.05, 0.58), loc=(0, 0, 0.34), mat=mat_body, col=col, bevel=0.14)
    bump_f = create_mesh_box(f"{name}_bf", (1.62, 0.22, 0.22), loc=(0, -1.56 if is_suv else -1.48, 0.32), mat=mat_bump, col=col, bevel=0.05)
    bump_r = create_mesh_box(f"{name}_br", (1.62, 0.20, 0.22), loc=(0, 1.56 if is_suv else 1.48, 0.32), mat=mat_bump, col=col, bevel=0.05)
    grille = create_mesh_box(f"{name}_gr", (0.78, 0.08, 0.24), loc=(0, -1.54 if is_suv else -1.46, 0.56), mat=mat_bump, col=col, bevel=0.02)

    # Tapered cabin greenhouse (sloped front/back windshield via bmesh!)
    bm = bmesh.new()
    cab_y0 = -0.58
    cab_y1 = 1.25 if is_suv else 0.92
    cab_h = 0.68 if is_suv else 0.58
    w_bot, w_top = 0.72, 0.56
    verts = [
        bm.verts.new((-w_bot, cab_y0, 0.0)), bm.verts.new((w_bot, cab_y0, 0.0)),
        bm.verts.new((w_bot, cab_y1, 0.0)),  bm.verts.new((-w_bot, cab_y1, 0.0)),
        bm.verts.new((-w_top, cab_y0 + 0.34, cab_h)), bm.verts.new((w_top, cab_y0 + 0.34, cab_h)),
        bm.verts.new((w_top, cab_y1 - (0.14 if is_suv else 0.30), cab_h)), bm.verts.new((-w_top, cab_y1 - (0.14 if is_suv else 0.30), cab_h)),
    ]
    for f_idx in [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7), (3, 2, 1, 0)]:
        bm.faces.new([verts[k] for k in f_idx])
    cm = bpy.data.meshes.new(f"{name}_cab_m")
    bm.to_mesh(cm); bm.free()
    cab = bpy.data.objects.new(f"{name}_cab", cm)
    cab.location = (0, 0, 0.88)
    cab.data.materials.append(mat_roof)
    (col if col is not None else bpy.context.scene.collection).objects.link(cab)
    add_chunky_bevel(cab, width=0.06, segments=2)

    # Recessed front windshield + side windows
    ws_f = create_mesh_box(f"{name}_wsf", (1.16, 0.10, 0.44), loc=(0, cab_y0 + 0.16, 0.96), rot=(math.radians(-28), 0, 0), mat=mat_glass, col=col, bevel=0.02)
    ws_s = create_mesh_box(f"{name}_wss", (1.38, (cab_y1 - cab_y0) * 0.68, 0.38), loc=(0, (cab_y0 + cab_y1) * 0.5 + 0.06, 0.96), mat=mat_glass, col=col, bevel=0.03)
    for o in (chassis, bump_f, bump_r, grille, cab, ws_f, ws_s):
        o.parent = car

    if kind == "taxi":
        tsign = create_mesh_box(f"{name}_tsign", (0.52, 0.22, 0.16), loc=(0, 0.12, 0.88 + cab_h), mat=mat_hl, col=col, bevel=0.03)
        tsign.parent = car

    # Wing mirrors, headlights & red taillights
    for sx in (-1, 1):
        mir = create_mesh_box(f"{name}_mir_{sx}", (0.18, 0.12, 0.11), loc=(sx * 0.84, -0.45, 0.95), mat=mat_body, col=col, bevel=0.02)
        hl = create_mesh_cylinder(f"{name}_hl_{sx}", 0.11, 0.08, segments=10, loc=(sx * 0.54, -1.54 if is_suv else -1.46, 0.62), rot=(math.radians(90), 0, 0), mat=mat_hl, col=col, pivot_bottom=False)
        tl = create_mesh_box(f"{name}_tl_{sx}", (0.26, 0.08, 0.14), loc=(sx * 0.54, 1.56 if is_suv else 1.48, 0.60), mat=mat_tl, col=col, bevel=0.02)
        for o in (mir, hl, tl):
            o.parent = car

    # 4 Spoked Rotating Wheels!
    wheels = []
    for wx in (-0.78, 0.78):
        for wy in (-0.98, 0.98):
            w_grp = bpy.data.objects.new(f"{name}_wheel_{wx}_{wy}", None)
            w_grp.location = (wx, wy, 0.30)
            (col if col is not None else bpy.context.scene.collection).objects.link(w_grp)
            w_grp.parent = car
            tire = create_mesh_cylinder(f"{name}_t_{wx}_{wy}", 0.30, 0.22, segments=14, loc=(0, 0, 0), rot=(0, math.radians(90), 0), mat=mat_tire, col=col, pivot_bottom=False)
            hub = create_mesh_cylinder(f"{name}_h_{wx}_{wy}", 0.17, 0.24, segments=10, loc=(0, 0, 0), rot=(0, math.radians(90), 0), mat=mat_rim, col=col, pivot_bottom=False)
            spoke = create_mesh_box(f"{name}_sp_{wx}_{wy}", (0.25, 0.26, 0.05), loc=(0, 0, 0), mat=mat_bump, col=col, bevel=0.01, pivot_bottom=False)
            tire.parent = w_grp; hub.parent = w_grp; spoke.parent = w_grp
            wheels.append(w_grp)

    return car, wheels


# ============================================================================
# 5. SCULPTED WOODEN BOATS, ORGANIC DUCKS & ORGANIC SIKA DEER!
# ============================================================================

def build_stylized_boat(name, loc, rot_z, hull_hex, trim_hex, kind="whisper", col=None):
    """Curved tapered wooden boat hull with pointed bow, gunwales, plank benches & whisper motor (ZERO boxes!)."""
    mat_hull = make_toon_material(f"BoatHull_{hull_hex}", hull_hex, tex_type="wood", tex_scale=2.2)
    mat_trim = make_toon_material(f"BoatTrim_{trim_hex}", trim_hex, tex_type="wood", tex_scale=2.0)
    mat_floor = make_toon_material("BoatInnerDeck", "#6B4428", tex_type="wood", tex_scale=2.2)
    mat_motor = make_toon_material("ElectricWhisperMotor", "#22B8D6", tex_type="metal", highlight_boost=0.30)

    grp = bpy.data.objects.new(name, None)
    grp.location = loc
    grp.rotation_euler = (0, 0, rot_z)
    (col if col is not None else bpy.context.scene.collection).objects.link(grp)

    # Sculpt smooth curved tapered hull lofted across 5 cross-sections!
    bm = bmesh.new()
    length = 4.3 if kind == "whisper" else 3.0
    width = 1.65 if kind == "whisper" else 1.25
    depth = 0.62 if kind == "whisper" else 0.50
    sections = [
        (-length * 0.50, 0.58, 0.18),  # stern
        (-length * 0.25, 0.94, 0.04),
        ( 0.00,          1.00, 0.00),  # midship
        ( length * 0.28, 0.78, 0.06),
        ( length * 0.52, 0.06, 0.24),  # pointed bow!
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
    # Cap stern & inner floor deck
    bm.faces.new((rings[0][3], rings[0][2], rings[0][1], rings[0][0]))
    bm.faces.new((rings[-1][0], rings[-1][1], rings[-1][2], rings[-1][3]))
    hm = bpy.data.meshes.new(f"{name}_hull_m")
    bm.to_mesh(hm); bm.free()
    for p in hm.polygons:
        p.use_smooth = True
    hull = bpy.data.objects.new(f"{name}_hull", hm)
    hull.data.materials.append(mat_hull)
    (col if col is not None else bpy.context.scene.collection).objects.link(hull)
    mod_sol = hull.modifiers.new("HullWall", "SOLIDIFY")
    mod_sol.thickness = 0.075
    hull.parent = grp

    # Inner wooden deck & cross benches + gunwale trim
    deck = create_mesh_box(f"{name}_deck", (width * 0.70, length * 0.72, 0.08), loc=(0, -0.1, 0.14), mat=mat_floor, col=col, bevel=0.02)
    b1 = create_mesh_box(f"{name}_benchF", (width * 0.80, 0.42, 0.12), loc=(0, length * 0.22, 0.34), mat=mat_trim, col=col, bevel=0.03)
    b2 = create_mesh_box(f"{name}_benchR", (width * 0.82, 0.44, 0.12), loc=(0, -length * 0.28, 0.34), mat=mat_trim, col=col, bevel=0.03)
    for o in (deck, b1, b2):
        o.parent = grp

    if kind == "whisper":
        mot = create_mesh_box(f"{name}_motor", (0.28, 0.38, 0.46), loc=(0, -length * 0.50, 0.36), mat=mat_motor, col=col, bevel=0.06)
        tiller = create_mesh_cylinder(f"{name}_tiller", 0.03, 0.72, segments=8, loc=(0.06, -length * 0.42, 0.74), rot=(math.radians(72), 0, 0), mat=mat_trim, col=col, pivot_bottom=False)
        mot.parent = grp; tiller.parent = grp

    return grp


def build_organic_duck(name, loc, scale_s=1.0, col=None):
    """Organic stylized swimming canal duck with curved body, S-neck, flat bill & ripple ring!"""
    mat_body = make_toon_material("OrganicDuckBody", "#F6F2E8", tex_type="painted", tex_scale=3.0)
    mat_wing = make_toon_material("OrganicDuckWing", "#D6CBB8", tex_type="painted", tex_scale=3.0)
    mat_head = make_toon_material("OrganicDuckHead", "#1F6E4A", tex_type="painted", tex_scale=2.5, highlight_boost=0.25)
    mat_bill = make_toon_material("OrganicDuckBill", "#F59E0B", tex_type="painted")
    mat_eye = make_toon_material("OrganicDuckEye", "#141018", tex_type="painted")
    mat_rip = make_toon_material("DuckRippleRing", "#E2F7FF", emit_strength=0.95, alpha=0.55)

    d = bpy.data.objects.new(name, None)
    d.location = loc
    d.scale = (scale_s, scale_s, scale_s)
    (col if col is not None else bpy.context.scene.collection).objects.link(d)

    body = create_mesh_ellipsoid(f"{name}_body", (0.19, 0.29, 0.14), subdiv=2, loc=(0, 0, 0.08), mat=mat_body, col=col)
    tail = create_mesh_cylinder(f"{name}_tail", 0.11, 0.18, segments=8, loc=(0, -0.26, 0.14), rot=(math.radians(-58), 0, 0), mat=mat_body, col=col, radius_top=0.02, pivot_bottom=False)
    for sx in (-1, 1):
        wing = create_mesh_ellipsoid(f"{name}_w_{sx}", (0.06, 0.20, 0.09), subdiv=2, loc=(sx * 0.16, -0.02, 0.11), rot=(0, math.radians(sx * 14), 0), mat=mat_wing, col=col)
        wing.parent = d
    neck = create_mesh_cylinder(f"{name}_neck", 0.068, 0.18, segments=10, loc=(0, 0.18, 0.15), rot=(math.radians(-18), 0, 0), mat=mat_head, col=col, radius_top=0.058)
    head = create_mesh_ellipsoid(f"{name}_head", (0.095, 0.11, 0.092), subdiv=2, loc=(0, 0.23, 0.34), mat=mat_head, col=col)
    bill = create_mesh_ellipsoid(f"{name}_bill", (0.062, 0.095, 0.028), subdiv=2, loc=(0, 0.34, 0.32), mat=mat_bill, col=col)
    for ex in (-0.075, 0.075):
        eye = create_mesh_ellipsoid(f"{name}_eye_{ex}", (0.018, 0.018, 0.018), subdiv=1, loc=(ex, 0.27, 0.36), mat=mat_eye, col=col)
        eye.parent = d
    # Concentric water ripple ring beneath duck!
    bpy.ops.mesh.primitive_torus_add(major_radius=0.38, minor_radius=0.018, location=(0, -0.02, 0.015))
    rip = bpy.context.active_object
    rip.name = f"{name}_ripple"
    rip.data.materials.append(mat_rip)
    rip.visible_shadow = False
    bpy.context.scene.collection.objects.unlink(rip)
    (col if col is not None else bpy.context.scene.collection).objects.link(rip)
    rip.parent = d
    for o in (body, tail, neck, head, bill):
        o.parent = d
    return d, rip


def build_organic_sika_deer(name, loc, rot_z, col=None, is_hero=True):
    """
    Sculpted Organic Stylized Japanese Sika Deer (ZERO blocky boxes!):
      - Smooth tapered torso + curved rump + fluffy white heart-tail + white sika spots
      - Articulated slender tapered legs with knee joints & dark hooves grounded at Z=0
      - 2-Joint Bowing Neck (`neck_pivot` + `head_pivot`) for unmistakable polite Japanese bowing!
      - Expressive tapered deer head, dark glossy eyes w/ specular catchlight, leaf ears & blunt antlers!
    """
    mat_fur = make_toon_material("SikaOrgFur", "#B37444", tex_type="painted", tex_scale=2.8, tex_contrast=0.20)
    mat_belly = make_toon_material("SikaOrgBelly", "#EBDCB8", tex_type="painted", tex_scale=2.4)
    mat_spot = make_toon_material("SikaOrgSpot", "#FFF4DA", tex_type="painted")
    mat_dark = make_toon_material("SikaOrgDark", "#241B1A", tex_type="painted")
    mat_ant = make_toon_material("SikaOrgAntler", "#D2C0A4", tex_type="wood", tex_scale=2.0)
    mat_white = make_toon_material("SikaEyeGlint", "#FFFFFF", emit_strength=1.4)

    root = bpy.data.objects.new(name, None)
    root.location = loc
    root.rotation_euler = (0, 0, rot_z)
    (col if col is not None else bpy.context.scene.collection).objects.link(root)

    # Organic tapered torso + chest + rounded rump + cream underbelly + heart tail!
    chest = create_mesh_ellipsoid(f"{name}_chest", (0.24, 0.30, 0.25), subdiv=2, loc=(0, 0.24, 0.90), mat=mat_fur, col=col)
    mid = create_mesh_ellipsoid(f"{name}_mid", (0.22, 0.38, 0.23), subdiv=2, loc=(0, 0.0, 0.88), mat=mat_fur, col=col)
    rump = create_mesh_ellipsoid(f"{name}_rump", (0.24, 0.28, 0.25), subdiv=2, loc=(0, -0.28, 0.91), mat=mat_fur, col=col)
    belly = create_mesh_ellipsoid(f"{name}_belly", (0.18, 0.34, 0.14), subdiv=2, loc=(0, -0.02, 0.76), mat=mat_belly, col=col)
    rump_w = create_mesh_ellipsoid(f"{name}_rumpw", (0.15, 0.11, 0.16), subdiv=2, loc=(0, -0.49, 0.92), mat=mat_spot, col=col)
    tail = create_mesh_ellipsoid(f"{name}_tail", (0.075, 0.06, 0.12), subdiv=1, loc=(0, -0.55, 0.98), rot=(math.radians(35), 0, 0), mat=mat_spot, col=col)
    for o in (chest, mid, rump, belly, rump_w, tail):
        o.parent = root

    # Characteristic Sika Deer white autumn spots along flanks & back!
    for sx, sy, sz in [(-0.19, 0.18, 1.02), (0.19, 0.14, 1.03), (-0.20, -0.02, 1.00), (0.20, -0.06, 1.01), (-0.18, -0.22, 1.03), (0.18, -0.20, 1.04)]:
        sp = create_mesh_ellipsoid(f"{name}_sp_{sx}_{sy}", (0.042, 0.052, 0.025), subdiv=1, loc=(sx, sy, sz), mat=mat_spot, col=col)
        sp.parent = root

    # 4 Articulated Tapered Slender Legs with knee joints & hooves strictly at Z=0!
    for lx in (-0.14, 0.14):
        for ly, is_back in [(-0.32, True), (0.30, False)]:
            u_leg = create_mesh_cylinder(f"{name}_ul_{lx}_{ly}", 0.068 if is_back else 0.058, 0.44, segments=10, loc=(lx, ly, 0.44), rot=(math.radians(-10 if is_back else 5), 0, 0), mat=mat_fur, col=col, radius_top=0.088 if is_back else 0.072)
            knee = create_mesh_ellipsoid(f"{name}_kn_{lx}_{ly}", (0.052, 0.058, 0.052), subdiv=1, loc=(lx, ly - (0.04 if is_back else -0.02), 0.43), mat=mat_fur, col=col)
            l_leg = create_mesh_cylinder(f"{name}_ll_{lx}_{ly}", 0.036, 0.40, segments=10, loc=(lx, ly - (0.03 if is_back else -0.01), 0.06), mat=mat_fur, col=col, radius_top=0.046)
            hoof = create_mesh_cylinder(f"{name}_hf_{lx}_{ly}", 0.046, 0.075, segments=10, loc=(lx, ly - (0.02 if is_back else -0.02), 0.0), mat=mat_dark, col=col, radius_top=0.038)
            for o in (u_leg, knee, l_leg, hoof):
                o.parent = root

    # 2-JOINT ARTICULATED BOWING NECK + HEAD RIG!
    neck_pivot = bpy.data.objects.new(f"{name}_NeckPivot", None)
    neck_pivot.location = (0, 0.36, 1.02)
    (col if col is not None else bpy.context.scene.collection).objects.link(neck_pivot)
    neck_pivot.parent = root

    neck_lo = create_mesh_cylinder(f"{name}_neckLo", 0.125, 0.34, segments=12, loc=(0, 0.04, 0.0), rot=(math.radians(-22), 0, 0), mat=mat_fur, col=col, radius_top=0.095)
    neck_hi = create_mesh_cylinder(f"{name}_neckHi", 0.095, 0.30, segments=12, loc=(0, 0.14, 0.28), rot=(math.radians(-10), 0, 0), mat=mat_fur, col=col, radius_top=0.078)
    throat = create_mesh_ellipsoid(f"{name}_throat", (0.075, 0.08, 0.22), subdiv=2, loc=(0, 0.18, 0.24), rot=(math.radians(-14), 0, 0), mat=mat_belly, col=col)
    for o in (neck_lo, neck_hi, throat):
        o.parent = neck_pivot

    head_pivot = bpy.data.objects.new(f"{name}_HeadPivot", None)
    head_pivot.location = (0, 0.20, 0.56)
    (col if col is not None else bpy.context.scene.collection).objects.link(head_pivot)
    head_pivot.parent = neck_pivot

    cranium = create_mesh_ellipsoid(f"{name}_cran", (0.125, 0.16, 0.13), subdiv=2, loc=(0, 0.04, 0.04), mat=mat_fur, col=col)
    muzzle = create_mesh_ellipsoid(f"{name}_muz", (0.078, 0.15, 0.075), subdiv=2, loc=(0, 0.20, -0.01), rot=(math.radians(10), 0, 0), mat=mat_belly, col=col)
    nose = create_mesh_ellipsoid(f"{name}_nose", (0.045, 0.035, 0.036), subdiv=1, loc=(0, 0.33, 0.01), mat=mat_dark, col=col)
    for o in (cranium, muzzle, nose):
        o.parent = head_pivot

    for sx in (-1, 1):
        # Expressive cupped deer ears + warm dark eyes w/ white highlight catchlight + curved blunt antlers!
        ear = create_mesh_ellipsoid(f"{name}_ear_{sx}", (0.095, 0.045, 0.055), subdiv=2, loc=(sx * 0.15, -0.03, 0.14), rot=(0, math.radians(-sx * 28), math.radians(-sx * 18)), mat=mat_fur, col=col)
        ear_in = create_mesh_ellipsoid(f"{name}_earin_{sx}", (0.065, 0.025, 0.036), subdiv=1, loc=(sx * 0.15, -0.005, 0.14), rot=(0, math.radians(-sx * 28), math.radians(-sx * 18)), mat=mat_belly, col=col)
        eye = create_mesh_ellipsoid(f"{name}_eye_{sx}", (0.032, 0.036, 0.038), subdiv=1, loc=(sx * 0.105, 0.11, 0.065), mat=mat_dark, col=col)
        glint = create_mesh_ellipsoid(f"{name}_gl_{sx}", (0.012, 0.012, 0.012), subdiv=1, loc=(sx * 0.128, 0.125, 0.082), mat=mat_white, col=col)
        ant1 = create_mesh_cylinder(f"{name}_ant1_{sx}", 0.022, 0.22, segments=8, loc=(sx * 0.065, 0.01, 0.15), rot=(math.radians(-18), math.radians(sx * 20), 0), mat=mat_ant, col=col, radius_top=0.016)
        ant2 = create_mesh_cylinder(f"{name}_ant2_{sx}", 0.015, 0.11, segments=8, loc=(sx * 0.105, 0.06, 0.27), rot=(math.radians(22), math.radians(sx * 32), 0), mat=mat_ant, col=col, radius_top=0.012)
        for o in (ear, ear_in, eye, glint, ant1, ant2):
            o.parent = head_pivot

    return root, neck_pivot, head_pivot


def build_stylized_bicycle(name, loc, rot_z, frame_hex="#264E7A", col=None):
    """Authentic parked Dutch canal bicycle beside Giethoorn bridges."""
    mat_fr = make_toon_material(f"BikeFrame_{frame_hex}", frame_hex, tex_type="metal")
    mat_t = make_toon_material("BikeTire", "#221E26", tex_type="painted")
    mat_bsk = make_toon_material("BikeWicker", "#B88A52", tex_type="reed")
    grp = bpy.data.objects.new(name, None)
    grp.location = loc
    grp.rotation_euler = (0, 0, rot_z)
    (col if col is not None else bpy.context.scene.collection).objects.link(grp)
    for wy in (-0.52, 0.52):
        bpy.ops.mesh.primitive_torus_add(major_radius=0.32, minor_radius=0.035, location=(0, wy, 0.34), rotation=(0, math.radians(90), 0))
        wh = bpy.context.active_object
        wh.name = f"{name}_wh_{wy}"
        wh.data.materials.append(mat_t)
        bpy.context.scene.collection.objects.unlink(wh)
        (col if col is not None else bpy.context.scene.collection).objects.link(wh)
        wh.parent = grp
    bar1 = create_mesh_cylinder(f"{name}_b1", 0.025, 0.95, segments=8, loc=(0, 0.0, 0.62), rot=(math.radians(85), 0, 0), mat=mat_fr, col=col, pivot_bottom=False)
    fork = create_mesh_cylinder(f"{name}_fk", 0.024, 0.72, segments=8, loc=(0, 0.46, 0.68), rot=(math.radians(-16), 0, 0), mat=mat_fr, col=col, pivot_bottom=False)
    hbar = create_mesh_cylinder(f"{name}_hb", 0.022, 0.56, segments=8, loc=(0, 0.42, 0.98), rot=(0, math.radians(90), 0), mat=mat_fr, col=col, pivot_bottom=False)
    bsk = create_mesh_box(f"{name}_bsk", (0.34, 0.24, 0.22), loc=(0, 0.58, 0.78), mat=mat_bsk, col=col, bevel=0.03)
    for o in (bar1, fork, hbar, bsk):
        o.parent = grp
    return grp
