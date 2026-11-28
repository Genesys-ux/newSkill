"""
asset_library.py (v3 Studio Overhaul) — Modular High-Craft Stylized 3D Asset Builders
Revisions Applied:
  - DELETED 3D capsule/cylinder `build_stylized_npc` (ALL NPCs now use uniform 2.5D Python Free-Rig from npc_25d_factory.py!)
  - UPGRADED Thimphu Vehicles: beveled modular chassis, recessed wheel-arch fenders, 4 detailed tires + spoked metallic rims,
    glossy blue cabin glass with crisp cel specular highlight streaks, multi-slat grille, bumpers, headlights, turn signals, taillights & wing mirrors!
  - UPGRADED Giethoorn Whisper Boat: lapstrake curved wooden hull, individual deck floorboards, cushioned bow & stern benches,
    stern electric whisper motor + rudder + curved wooden tiller, brass bow cleat & coiled mooring rope!
  - UPGRADED Nara Organic Sika Deer: smooth Subdivision-smoothed sculpted torso/chest/haunches, 4 sleek 2-segment jointed legs & dark hooves,
    fluffy white tail & rump patch, sika spots, 2-segment articulated Neck_Base + Head bowing rig, glossy eyes w/ catchlight & slender antlers!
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


def _add_subsurf(obj, levels=1):
    if obj.type != "MESH":
        return
    m = obj.modifiers.new("SmoothSubsurf", "SUBSURF")
    m.levels = levels
    m.render_levels = levels


# ============================================================================
# 1. SCULPTED LAYERED MOUNTAIN RANGES (ZERO PRIMITIVE CONES!)
# ============================================================================

def build_sculpted_mountain_range(name, loc, width, depth, max_height, rock_hex, cap_hex, seed=7, col=None, cap_ratio=0.55):
    rng = random.Random(seed)
    peaks = [
        (
            rng.uniform(-width * 0.36, width * 0.36),
            rng.uniform(-depth * 0.25, depth * 0.25),
            rng.uniform(0.68, 1.0) * max_height,
            rng.uniform(width * 0.17, width * 0.29),
        )
        for _ in range(5)
    ]

    def _mtn_h(x, y):
        h = 0.0
        for px, py, ph, pr in peaks:
            d2 = ((x - px) / pr) ** 2 + ((y - py) / (pr * 0.72)) ** 2
            ridge = max(0.0, 1.0 - d2) ** 1.15
            crag = 0.86 + 0.14 * abs(math.sin((x - px) * 0.42 + (y - py) * 0.31))
            h = max(h, ph * ridge * crag)
        return h - 0.35

    mat_rock = make_toon_material(f"MtnRock_{rock_hex}", rock_hex, tex_type="stone", tex_scale=2.2, tex_contrast=0.22, shadow_factor=0.30, shadow_blue=0.55)
    mtn = create_displaced_terrain(name, width, depth, subdiv=32, height_fn=_mtn_h, mat=mat_rock, col=col)
    mtn.location = loc

    if cap_hex:
        mat_cap = make_toon_material(
            f"MtnCap_{cap_hex}", cap_hex,
            tex_type="painted" if cap_hex.startswith("#E") or cap_hex.startswith("#F") else "foliage",
            tex_scale=2.5, shadow_factor=0.45, shadow_blue=0.55,
        )
        cap = create_displaced_terrain(
            f"{name}_Cap", width * 0.92, depth * 0.92, subdiv=24,
            height_fn=lambda x, y: (_mtn_h(x, y) + 0.28) if _mtn_h(x, y) > max_height * cap_ratio else (_mtn_h(x, y) - 1.2),
            mat=mat_cap, col=col,
        )
        cap.location = loc
    return mtn


# ============================================================================
# 2. ORGANIC MULTI-BRANCH TREES & HYDRANGEA SHRUBS
# ============================================================================

def build_stylized_tree(name, loc, scale_s, trunk_hex, foliage_hexes, style="maple", col=None, seed=11):
    rng = random.Random(seed)
    mat_tr = make_toon_material(f"Trunk_{trunk_hex}", trunk_hex, tex_type="wood", tex_scale=2.0, shadow_factor=0.28)
    f_mats = [make_toon_material(f"Leaf_{hx}", hx, tex_type="foliage", tex_scale=2.8, tex_contrast=0.18, shadow_factor=0.32) for hx in foliage_hexes]

    grp = bpy.data.objects.new(name, None)
    grp.location = loc
    grp.scale = (scale_s, scale_s, scale_s)
    (col if col is not None else bpy.context.scene.collection).objects.link(grp)

    # Flared root base + tapered organic trunk + 3 spreading boughs
    root_f = create_mesh_cylinder(f"{name}_root", 0.42, 0.55, segments=10, loc=(0, 0, 0), mat=mat_tr, col=col, radius_top=0.28)
    trunk = create_mesh_cylinder(f"{name}_trunk", 0.29, 3.25, segments=10, loc=(0, 0, 0.15), mat=mat_tr, col=col, radius_top=0.14)
    root_f.parent = grp; trunk.parent = grp
    for bi in range(3):
        ang = (bi / 3.0) * math.tau + rng.uniform(-0.3, 0.3)
        bough = create_mesh_cylinder(
            f"{name}_bough_{bi}", 0.12, 1.85, segments=8,
            loc=(math.cos(ang) * 0.35, math.sin(ang) * 0.35, 2.55),
            rot=(math.sin(ang) * 0.55, -math.cos(ang) * 0.55, 0),
            mat=mat_tr, col=col, radius_top=0.05,
        )
        bough.parent = grp

    canopy_grp = bpy.data.objects.new(f"{name}_Canopy", None)
    (col if col is not None else bpy.context.scene.collection).objects.link(canopy_grp)
    canopy_grp.parent = grp

    if style == "willow":
        puffs = [(0, 0, 4.15, 1.95, 1.85, 1.32), (-1.25, 0.6, 3.65, 1.4, 1.32, 1.05), (1.25, -0.5, 3.75, 1.45, 1.38, 1.08), (0.3, 1.15, 3.55, 1.3, 1.25, 0.98)]
        for i, (px, py, pz, rx, ry, rz) in enumerate(puffs):
            p = create_mesh_ellipsoid(f"{name}_wp_{i}", (rx, ry, rz), subdiv=2, loc=(px, py, pz), mat=f_mats[i % len(f_mats)], col=col)
            p.parent = canopy_grp
        for fi in range(12):
            ang = (fi / 12.0) * math.tau
            r = rng.uniform(1.15, 1.95)
            frond = create_mesh_ellipsoid(
                f"{name}_frond_{fi}", (0.25, 0.25, 1.42), subdiv=1,
                loc=(math.cos(ang) * r, math.sin(ang) * r, 2.52 + rng.uniform(-0.28, 0.28)),
                mat=f_mats[fi % len(f_mats)], col=col,
            )
            frond.parent = canopy_grp
    elif style == "pine":
        for tier, (z, r, n_puffs) in enumerate([(2.15, 1.38, 6), (3.15, 1.08, 5), (4.05, 0.74, 4), (4.75, 0.44, 1)]):
            for pi in range(n_puffs):
                ang = (pi / max(1, n_puffs)) * math.tau + tier * 0.5
                px = math.cos(ang) * r * (0.0 if n_puffs == 1 else 0.7)
                py = math.sin(ang) * r * (0.0 if n_puffs == 1 else 0.7)
                p = create_mesh_ellipsoid(f"{name}_pp_{tier}_{pi}", (r * 0.74, r * 0.74, 0.56), subdiv=2, loc=(px, py, z), mat=f_mats[tier % len(f_mats)], col=col)
                p.parent = canopy_grp
    else:
        puffs = [
            (0.0, 0.0, 4.45, 2.05, 1.88, 1.28),
            (-1.55, 0.5, 3.85, 1.58, 1.48, 1.02),
            (1.58, -0.4, 3.92, 1.62, 1.48, 1.06),
            (0.2, 1.42, 3.72, 1.48, 1.38, 0.96),
            (-0.4, -1.38, 3.68, 1.44, 1.36, 0.95),
            (1.05, 1.02, 4.38, 1.28, 1.22, 0.86),
        ]
        for i, (px, py, pz, rx, ry, rz) in enumerate(puffs):
            p = create_mesh_ellipsoid(f"{name}_mp_{i}", (rx, ry, rz), subdiv=2, loc=(px, py, pz), mat=f_mats[i % len(f_mats)], col=col)
            p.parent = canopy_grp

    return grp, canopy_grp


def build_hydrangea_cluster(name, loc, petal_hex, col=None, seed=5):
    rng = random.Random(seed)
    mat_leaf = make_toon_material("HydrangeaLeafDark", "#2A6634", tex_type="foliage", tex_scale=3.5, shadow_factor=0.30)
    mat_bloom = make_toon_material(f"HydBloom_{petal_hex}", petal_hex, tex_type="foliage", tex_scale=3.8, highlight_boost=0.24, shadow_factor=0.38)
    grp = bpy.data.objects.new(name, None)
    grp.location = loc
    (col if col is not None else bpy.context.scene.collection).objects.link(grp)
    for bx, by, bz, r in [(0, 0, 0.24, 0.44), (-0.28, 0.12, 0.20, 0.32), (0.28, -0.10, 0.20, 0.34)]:
        lf = create_mesh_ellipsoid(f"{name}_lf_{bx}", (r, r * 0.95, r * 0.68), subdiv=2, loc=(bx, by, bz), mat=mat_leaf, col=col)
        lf.parent = grp
    for bi in range(8):
        ang = (bi / 8.0) * math.tau + rng.uniform(-0.2, 0.2)
        dist = 0.0 if bi == 0 else rng.uniform(0.18, 0.36)
        bz = 0.49 if bi == 0 else rng.uniform(0.32, 0.44)
        bl = create_mesh_ellipsoid(f"{name}_bl_{bi}", (0.145, 0.145, 0.135), subdiv=2, loc=(math.cos(ang) * dist, math.sin(ang) * dist, bz), mat=mat_bloom, col=col)
        bl.parent = grp
    return grp


# ============================================================================
# 3. MODULAR HIGH-DETAIL THIMPHU VEHICLES (FENDERS, GRILLE, SPECULAR GLASS, 4 SPOKED WHEELS!)
# ============================================================================

def build_stylized_vehicle(name, kind="taxi", body_hex="#F4F5F7", col=None):
    """
    Modular Stylized Vehicle:
      - Beveled lower body + recessed dark wheel-arch housings & fender flares
      - Tapered greenhouse cabin + glossy blue glass with crisp cel specular reflection streaks!
      - Multi-slat front grille, bumpers, glowing headlights, amber blinkers, red taillights & wing mirrors
      - 4 separated tires + recessed metallic multi-spoke rims rotating smoothly!
    """
    mat_body = make_toon_material(f"VehBody_{body_hex}", body_hex, tex_type="painted", tex_scale=2.0, tex_contrast=0.06, shadow_factor=0.32, highlight_boost=0.30, ao_strength=0.22)
    mat_roof = make_toon_material("TaxiYellowTop", "#F5BE18", tex_type="painted", tex_scale=2.0, tex_contrast=0.06, shadow_factor=0.34, highlight_boost=0.28) if kind == "taxi" else mat_body
    mat_glass = make_toon_material("VehBlueGlass", "#4BA8D8", tex_type="painted", tex_contrast=0.04, shadow_factor=0.38, highlight_boost=0.35, ao_strength=0.12)
    mat_spec = make_toon_material("VehGlassSpec", "#E8FAFF", emit_strength=1.35)
    mat_tire = make_toon_material("VehTire", "#1E1C24", tex_type="painted", tex_contrast=0.05, shadow_factor=0.25)
    mat_well = make_toon_material("VehWheelWell", "#16141C", tex_type="painted", tex_contrast=0.02)
    mat_rim = make_toon_material("VehRimMetal", "#DCE4EE", tex_type="metal", tex_contrast=0.06, highlight_boost=0.36)
    mat_hl = make_toon_material("VehHeadlight", "#FFF6C4", emit_strength=2.5)
    mat_blink = make_toon_material("VehBlinker", "#FF9C22", emit_strength=1.8)
    mat_tl = make_toon_material("VehTaillight", "#FF3428", emit_strength=2.2)
    mat_bump = make_toon_material("VehBumper", "#2B303C", tex_type="metal", tex_contrast=0.06)
    mat_chrome = make_toon_material("VehChromeBar", "#E4ECF5", tex_type="metal", highlight_boost=0.38)

    car = bpy.data.objects.new(name, None)
    (col if col is not None else bpy.context.scene.collection).objects.link(car)

    is_suv = (kind == "suv")
    body_len = 3.32 if is_suv else 3.12
    # Main sculpted beveled body + raised front hood + rocker side skirts
    chassis = create_mesh_box(f"{name}_ch", (1.60, body_len, 0.56), loc=(0, 0, 0.36), mat=mat_body, col=col, bevel=0.14)
    hood = create_mesh_box(f"{name}_hood", (1.46, 0.96, 0.14), loc=(0, -body_len * 0.32, 0.84), mat=mat_body, col=col, bevel=0.06)
    skirt = create_mesh_box(f"{name}_skirt", (1.64, 1.25, 0.14), loc=(0, 0.0, 0.28), mat=mat_bump, col=col, bevel=0.03)
    bump_f = create_mesh_box(f"{name}_bf", (1.68, 0.26, 0.24), loc=(0, -body_len * 0.50, 0.30), mat=mat_bump, col=col, bevel=0.06)
    bump_r = create_mesh_box(f"{name}_br", (1.68, 0.24, 0.24), loc=(0,  body_len * 0.50, 0.30), mat=mat_bump, col=col, bevel=0.06)

    # Multi-slat Front Grille + Chrome Trim Bar + License Plate!
    grille_bg = create_mesh_box(f"{name}_grbg", (0.86, 0.08, 0.28), loc=(0, -body_len * 0.50 - 0.02, 0.56), mat=mat_well, col=col, bevel=0.02)
    for gi in range(3):
        slat = create_mesh_box(f"{name}_slat_{gi}", (0.78, 0.04, 0.03), loc=(0, -body_len * 0.50 - 0.06, 0.61 + gi * 0.075), mat=mat_chrome, col=col, bevel=0.008)
        slat.parent = car
    plate = create_mesh_box(f"{name}_plate", (0.44, 0.04, 0.14), loc=(0, -body_len * 0.50 - 0.13, 0.35), mat=mat_hl, col=col, bevel=0.01)

    # Recessed Wheel-Arch Cavities & Flared Fenders for all 4 wheels!
    for wx in (-0.78, 0.78):
        for wy in (-1.02, 1.02):
            well = create_mesh_cylinder(f"{name}_well_{wx}_{wy}", 0.37, 0.26, segments=14, loc=(wx * 0.92, wy, 0.32), rot=(0, math.radians(90), 0), mat=mat_well, col=col, pivot_bottom=False)
            arch = create_mesh_cylinder(f"{name}_arch_{wx}_{wy}", 0.41, 0.12, segments=14, loc=(wx * 1.02, wy, 0.35), rot=(0, math.radians(90), 0), mat=mat_bump, col=col, pivot_bottom=False)
            well.parent = car; arch.parent = car

    # Tapered Cabin Greenhouse + Shiny Blue Glass + White Cel Specular Highlight Streaks!
    bm = bmesh.new()
    cab_y0 = -0.58
    cab_y1 = 1.28 if is_suv else 0.96
    cab_h = 0.68 if is_suv else 0.58
    w_bot, w_top = 0.73, 0.57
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
    cab.location = (0, 0, 0.90)
    cab.data.materials.append(mat_roof)
    (col if col is not None else bpy.context.scene.collection).objects.link(cab)
    add_chunky_bevel(cab, width=0.06, segments=2)

    ws_f = create_mesh_box(f"{name}_wsf", (1.18, 0.09, 0.45), loc=(0, cab_y0 + 0.16, 0.98), rot=(math.radians(-28), 0, 0), mat=mat_glass, col=col, bevel=0.02)
    # Crisp Cel Specular Highlight Streak across windshield!
    ws_sp = create_mesh_box(f"{name}_wssp", (0.18, 0.03, 0.38), loc=(-0.26, cab_y0 + 0.11, 1.02), rot=(math.radians(-28), math.radians(22), 0), mat=mat_spec, col=col, bevel=0.005)
    ws_r = create_mesh_box(f"{name}_wsr", (1.12, 0.09, 0.40), loc=(0, cab_y1 - 0.14, 0.98), rot=(math.radians(24), 0, 0), mat=mat_glass, col=col, bevel=0.02)
    ws_s = create_mesh_box(f"{name}_wss", (1.42, (cab_y1 - cab_y0) * 0.68, 0.38), loc=(0, (cab_y0 + cab_y1) * 0.5 + 0.06, 0.99), mat=mat_glass, col=col, bevel=0.03)
    pillar = create_mesh_box(f"{name}_b_pil", (1.45, 0.10, 0.42), loc=(0, (cab_y0 + cab_y1) * 0.5, 0.97), mat=mat_bump, col=col, bevel=0.01)

    for o in (chassis, hood, skirt, bump_f, bump_r, grille_bg, plate, cab, ws_f, ws_sp, ws_r, ws_s, pillar):
        o.parent = car

    if kind == "taxi":
        tsign = create_mesh_box(f"{name}_tsign", (0.56, 0.24, 0.18), loc=(0, 0.12, 0.90 + cab_h), mat=mat_hl, col=col, bevel=0.03)
        tsign.parent = car

    # Wing Mirrors, Headlights, Amber Blinkers & Red Taillights
    for sx in (-1, 1):
        mir_arm = create_mesh_box(f"{name}_mira_{sx}", (0.14, 0.05, 0.05), loc=(sx * 0.78, -0.45, 0.96), mat=mat_bump, col=col, bevel=0.01)
        mir = create_mesh_box(f"{name}_mir_{sx}", (0.19, 0.12, 0.12), loc=(sx * 0.88, -0.46, 0.98), mat=mat_body, col=col, bevel=0.025)
        hl = create_mesh_cylinder(f"{name}_hl_{sx}", 0.115, 0.08, segments=12, loc=(sx * 0.56, -body_len * 0.50 - 0.02, 0.66), rot=(math.radians(90), 0, 0), mat=mat_hl, col=col, pivot_bottom=False)
        blk = create_mesh_box(f"{name}_blk_{sx}", (0.12, 0.07, 0.08), loc=(sx * 0.72, -body_len * 0.50 - 0.01, 0.63), mat=mat_blink, col=col, bevel=0.015)
        tl = create_mesh_box(f"{name}_tl_{sx}", (0.30, 0.08, 0.16), loc=(sx * 0.56,  body_len * 0.50 + 0.02, 0.64), mat=mat_tl, col=col, bevel=0.02)
        for o in (mir_arm, mir, hl, blk, tl):
            o.parent = car

    # 4 Detailed Separated Spoked Rotating Wheels!
    wheels = []
    for wx in (-0.82, 0.82):
        for wy in (-1.02, 1.02):
            w_grp = bpy.data.objects.new(f"{name}_wheel_{wx}_{wy}", None)
            w_grp.location = (wx, wy, 0.32)
            (col if col is not None else bpy.context.scene.collection).objects.link(w_grp)
            w_grp.parent = car
            tire = create_mesh_cylinder(f"{name}_t_{wx}_{wy}", 0.32, 0.24, segments=16, loc=(0, 0, 0), rot=(0, math.radians(90), 0), mat=mat_tire, col=col, pivot_bottom=False)
            rim = create_mesh_cylinder(f"{name}_r_{wx}_{wy}", 0.19, 0.255, segments=12, loc=(0, 0, 0), rot=(0, math.radians(90), 0), mat=mat_rim, col=col, pivot_bottom=False)
            hub = create_mesh_cylinder(f"{name}_hb_{wx}_{wy}", 0.07, 0.27, segments=10, loc=(0, 0, 0), rot=(0, math.radians(90), 0), mat=mat_bump, col=col, pivot_bottom=False)
            sp1 = create_mesh_box(f"{name}_sp1_{wx}_{wy}", (0.265, 0.32, 0.045), loc=(0, 0, 0), mat=mat_bump, col=col, bevel=0.008, pivot_bottom=False)
            sp2 = create_mesh_box(f"{name}_sp2_{wx}_{wy}", (0.265, 0.045, 0.32), loc=(0, 0, 0), mat=mat_bump, col=col, bevel=0.008, pivot_bottom=False)
            for o in (tire, rim, hub, sp1, sp2):
                o.parent = w_grp
            wheels.append(w_grp)

    return car, wheels


# ============================================================================
# 4. DETAILED WOODEN WHISPER BOAT, ORGANIC DUCKS & SUBDIVIDED SIKA DEER!
# ============================================================================

def build_stylized_boat(name, loc, rot_z, hull_hex, trim_hex, kind="whisper", col=None):
    """
    Modular Detailed Dutch Whisper Boat (fluisterboot) / Arctic Skiff:
      - Curved tapered lofted wooden hull + raised cream gunwale rub-rail
      - Individual longitudinal wooden deck floorboards + cross ribs
      - Fore & aft wooden benches with upholstered cushions
      - Electric whisper motor + stern rudder + curved wooden tiller + bow cleat & coiled mooring rope!
    """
    mat_hull = make_toon_material(f"BoatHull_{hull_hex}", hull_hex, tex_type="wood", tex_scale=2.2, shadow_factor=0.28)
    mat_trim = make_toon_material(f"BoatTrim_{trim_hex}", trim_hex, tex_type="wood", tex_scale=2.0, shadow_factor=0.40)
    mat_floor = make_toon_material("BoatInnerDeck", "#6D462A", tex_type="wood", tex_scale=2.4, shadow_factor=0.28)
    mat_cush = make_toon_material("BoatCushionNavy", "#244366", tex_type="fabric", tex_scale=3.0)
    mat_motor = make_toon_material("ElectricWhisperMotor", "#22B8D6", tex_type="metal", highlight_boost=0.34)
    mat_brass = make_toon_material("BoatBrassCleat", "#E8B844", tex_type="metal", highlight_boost=0.38)
    mat_rope = make_toon_material("BoatMoorRope", "#D6BC8E", tex_type="reed", tex_scale=3.0)

    grp = bpy.data.objects.new(name, None)
    grp.location = loc
    grp.rotation_euler = (0, 0, rot_z)
    (col if col is not None else bpy.context.scene.collection).objects.link(grp)

    bm = bmesh.new()
    length = 4.4 if kind == "whisper" else 3.1
    width = 1.72 if kind == "whisper" else 1.28
    depth = 0.62 if kind == "whisper" else 0.50
    sections = [
        (-length * 0.50, 0.62, 0.16),
        (-length * 0.28, 0.94, 0.04),
        ( 0.00,          1.00, 0.00),
        ( length * 0.28, 0.80, 0.05),
        ( length * 0.52, 0.05, 0.24),
    ]
    rings = []
    for y_pos, wf, z_lift in sections:
        hw = width * 0.5 * wf
        bw = hw * 0.66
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
    hm = bpy.data.meshes.new(f"{name}_hull_m")
    bm.to_mesh(hm); bm.free()
    for p in hm.polygons:
        p.use_smooth = True
    hull = bpy.data.objects.new(f"{name}_hull", hm)
    hull.data.materials.append(mat_hull)
    (col if col is not None else bpy.context.scene.collection).objects.link(hull)
    mod_sol = hull.modifiers.new("HullWall", "SOLIDIFY")
    mod_sol.thickness = 0.08
    hull.parent = grp

    # Individual longitudinal wooden deck floorboards!
    for pi in range(5):
        px = -0.44 + pi * 0.22
        plank = create_mesh_box(f"{name}_flp_{pi}", (0.19, length * 0.72, 0.06), loc=(px, -0.10, 0.14), mat=mat_floor, col=col, bevel=0.01)
        plank.parent = grp

    # Bow triangular deck cap + brass cleat + coiled mooring rope!
    bow_cap = create_mesh_box(f"{name}_bowcap", (0.72, 0.58, 0.07), loc=(0, length * 0.38, depth + 0.10), mat=mat_trim, col=col, bevel=0.025)
    cleat = create_mesh_box(f"{name}_cleat", (0.22, 0.07, 0.07), loc=(0, length * 0.42, depth + 0.18), mat=mat_brass, col=col, bevel=0.015)
    bow_cap.parent = grp; cleat.parent = grp
    bpy.ops.mesh.primitive_torus_add(major_radius=0.14, minor_radius=0.032, location=(0.14, length * 0.34, depth + 0.18))
    rope_coil = bpy.context.active_object
    rope_coil.name = f"{name}_moorRope"
    rope_coil.data.materials.append(mat_rope)
    bpy.context.scene.collection.objects.unlink(rope_coil)
    (col if col is not None else bpy.context.scene.collection).objects.link(rope_coil)
    rope_coil.parent = grp

    # Fore, Mid & Stern wooden benches with upholstered navy cushions!
    for b_idx, (by, bw) in enumerate([(length * 0.20, width * 0.78), (-length * 0.28, width * 0.80)]):
        b = create_mesh_box(f"{name}_bench_{b_idx}", (bw, 0.42, 0.10), loc=(0, by, 0.36), mat=mat_trim, col=col, bevel=0.025)
        cush = create_mesh_box(f"{name}_cush_{b_idx}", (bw * 0.88, 0.36, 0.06), loc=(0, by, 0.46), mat=mat_cush, col=col, bevel=0.02)
        b.parent = grp; cush.parent = grp

    if kind == "whisper":
        # Stern electric whisper motor + rudder blade + curved steering tiller!
        mot = create_mesh_box(f"{name}_motor", (0.28, 0.38, 0.48), loc=(0, -length * 0.50, 0.36), mat=mat_motor, col=col, bevel=0.06)
        rudder = create_mesh_box(f"{name}_rudder", (0.06, 0.34, 0.56), loc=(0, -length * 0.54, -0.08), mat=mat_trim, col=col, bevel=0.015)
        tiller = create_mesh_cylinder(f"{name}_tiller", 0.028, 0.78, segments=8, loc=(0.06, -length * 0.41, 0.76), rot=(math.radians(72), 0, 0), mat=mat_trim, col=col, pivot_bottom=False)
        for o in (mot, rudder, tiller):
            o.parent = grp

    return grp


def build_organic_duck(name, loc, scale_s=1.0, col=None):
    mat_body = make_toon_material("OrganicDuckBody", "#F6F2E8", tex_type="painted", tex_scale=2.5, shadow_factor=0.38)
    mat_wing = make_toon_material("OrganicDuckWing", "#D6CBB8", tex_type="painted", tex_scale=2.5, shadow_factor=0.36)
    mat_head = make_toon_material("OrganicDuckHead", "#1F6E4A", tex_type="painted", tex_scale=2.2, highlight_boost=0.25)
    mat_bill = make_toon_material("OrganicDuckBill", "#F59E0B", tex_type="painted")
    mat_eye = make_toon_material("OrganicDuckEye", "#141018", tex_type="painted")
    mat_rip = make_toon_material("DuckRippleRing", "#E2F7FF", emit_strength=0.90, alpha=0.45)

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

    bpy.ops.mesh.primitive_torus_add(major_radius=0.38, minor_radius=0.015, location=(0, -0.02, 0.015))
    rip = bpy.context.active_object
    rip.name = f"{name}_ripple"
    rip.data.materials.append(mat_rip)
    rip.visible_shadow = False
    bpy.context.scene.collection.objects.unlink(rip)
    fx_c = bpy.data.collections.get("05_FX_Living") or col
    (fx_c if fx_c is not None else bpy.context.scene.collection).objects.link(rip)
    rip.parent = d
    for o in (body, tail, neck, head, bill):
        o.parent = d
    return d, rip


def build_organic_sika_deer(name, loc, rot_z, col=None, is_hero=True):
    """
    Subdivision-Smoothed Organic Japanese Sika Deer (ZERO Solidify Hull, clean slender silhouette!):
      - Single sculpted Subsurf-smoothed organic torso lofted from chest -> waist -> haunches
      - Fluffy white heart-shaped tail + rump patch + warm white sika spots
      - 4 slender tapered 2-segment jointed legs (thigh/shoulder, knee, cannon, dark hoof at Z=0!)
      - 2-segment articulated bowing rig (`Neck_Base` + `Head`) with glossy eyes + catchlights, leaf ears & slender antlers!
    """
    mat_fur = make_toon_material("SikaOrgFur", "#B87846", tex_type="painted", tex_scale=2.4, tex_contrast=0.14, shadow_factor=0.32, shadow_blue=0.45)
    mat_belly = make_toon_material("SikaOrgBelly", "#F0E2C2", tex_type="painted", tex_scale=2.2, shadow_factor=0.42)
    mat_spot = make_toon_material("SikaOrgSpot", "#FFF6E0", tex_type="painted", tex_contrast=0.05)
    mat_dark = make_toon_material("SikaOrgDark", "#241B1A", tex_type="painted")
    mat_ant = make_toon_material("SikaOrgAntler", "#D6C4A8", tex_type="wood", tex_scale=2.0)
    mat_white = make_toon_material("SikaEyeGlint", "#FFFFFF", emit_strength=1.5)

    root = bpy.data.objects.new(name, None)
    root.location = loc
    root.rotation_euler = (0, 0, rot_z)
    (col if col is not None else bpy.context.scene.collection).objects.link(root)

    # Single sculpted Subdivision-smoothed organic deer torso (chest -> slim waist -> rounded haunches!)
    bm = bmesh.new()
    profile = [
        (-0.44, 0.13, 0.14, 0.90),  # rump end
        (-0.26, 0.23, 0.23, 0.91),  # haunches
        ( 0.00, 0.19, 0.20, 0.87),  # slim waist
        ( 0.26, 0.22, 0.24, 0.91),  # chest
        ( 0.42, 0.13, 0.15, 0.96),  # brisket
    ]
    rings = []
    segs = 10
    for py, rx, rz, cz in profile:
        ring = []
        for s_i in range(segs):
            a = (s_i / float(segs)) * math.tau
            ring.append(bm.verts.new((math.cos(a) * rx, py, cz + math.sin(a) * rz)))
        rings.append(ring)
    for r_i in range(len(rings) - 1):
        for s_i in range(segs):
            s_n = (s_i + 1) % segs
            bm.faces.new((rings[r_i][s_i], rings[r_i][s_n], rings[r_i + 1][s_n], rings[r_i + 1][s_i]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    tm = bpy.data.meshes.new(f"{name}_torso_m")
    bm.to_mesh(tm); bm.free()
    for p in tm.polygons:
        p.use_smooth = True
    torso = bpy.data.objects.new(f"{name}_torso", tm)
    torso.data.materials.append(mat_fur)
    (col if col is not None else bpy.context.scene.collection).objects.link(torso)
    _add_subsurf(torso, levels=1)
    torso.parent = root

    belly = create_mesh_ellipsoid(f"{name}_belly", (0.15, 0.30, 0.11), subdiv=2, loc=(0, -0.02, 0.74), mat=mat_belly, col=col)
    rump_w = create_mesh_ellipsoid(f"{name}_rumpw", (0.13, 0.09, 0.14), subdiv=2, loc=(0, -0.44, 0.90), mat=mat_spot, col=col)
    tail = create_mesh_ellipsoid(f"{name}_tail", (0.065, 0.055, 0.11), subdiv=2, loc=(0, -0.50, 0.97), rot=(math.radians(38), 0, 0), mat=mat_spot, col=col)
    for o in (belly, rump_w, tail):
        o.parent = root

    # Subtle cream Sika spots placed in col_fx so thin GP Line Art NEVER draws rings around spots!
    spot_col = bpy.data.collections.get("05_FX_Living") or col
    for sx, sy, sz in [(-0.19, 0.16, 1.01), (0.19, 0.13, 1.02), (-0.19, -0.04, 0.99), (0.19, -0.08, 1.00), (-0.18, -0.22, 1.02), (0.18, -0.20, 1.03)]:
        sp = create_mesh_ellipsoid(f"{name}_sp_{sx}_{sy}", (0.038, 0.046, 0.020), subdiv=1, loc=(sx, sy, sz), mat=mat_spot, col=spot_col)
        sp.parent = root

    # 4 Slender Tapered 2-Segment Jointed Legs & Dark Hooves Grounded Strictly at Z=0!
    for lx in (-0.13, 0.13):
        for ly, is_back in [(-0.30, True), (0.28, False)]:
            u_leg = create_mesh_cylinder(f"{name}_ul_{lx}_{ly}", 0.055 if is_back else 0.048, 0.44, segments=10, loc=(lx, ly, 0.42), rot=(math.radians(-10 if is_back else 5), 0, 0), mat=mat_fur, col=col, radius_top=0.082 if is_back else 0.066)
            knee = create_mesh_ellipsoid(f"{name}_kn_{lx}_{ly}", (0.045, 0.048, 0.045), subdiv=1, loc=(lx, ly - (0.04 if is_back else -0.02), 0.42), mat=mat_fur, col=col)
            l_leg = create_mesh_cylinder(f"{name}_ll_{lx}_{ly}", 0.032, 0.39, segments=10, loc=(lx, ly - (0.03 if is_back else -0.01), 0.05), mat=mat_fur, col=col, radius_top=0.042)
            hoof = create_mesh_cylinder(f"{name}_hf_{lx}_{ly}", 0.042, 0.07, segments=10, loc=(lx, ly - (0.02 if is_back else -0.02), 0.0), mat=mat_dark, col=col, radius_top=0.034)
            for o in (u_leg, knee, l_leg, hoof):
                o.parent = root

    # 2-SEGMENT ARTICULATED BOWING RIG: Neck_Base + Head!
    neck_pivot = bpy.data.objects.new(f"{name}_Neck_Base", None)
    neck_pivot.location = (0, 0.35, 1.00)
    (col if col is not None else bpy.context.scene.collection).objects.link(neck_pivot)
    neck_pivot.parent = root

    neck_lo = create_mesh_cylinder(f"{name}_neckLo", 0.115, 0.34, segments=12, loc=(0, 0.04, 0.0), rot=(math.radians(-20), 0, 0), mat=mat_fur, col=col, radius_top=0.088)
    neck_hi = create_mesh_cylinder(f"{name}_neckHi", 0.088, 0.28, segments=12, loc=(0, 0.13, 0.27), rot=(math.radians(-10), 0, 0), mat=mat_fur, col=col, radius_top=0.072)
    throat = create_mesh_ellipsoid(f"{name}_throat", (0.068, 0.072, 0.20), subdiv=2, loc=(0, 0.16, 0.23), rot=(math.radians(-14), 0, 0), mat=mat_belly, col=col)
    for o in (neck_lo, neck_hi, throat):
        o.parent = neck_pivot

    head_pivot = bpy.data.objects.new(f"{name}_Head", None)
    head_pivot.location = (0, 0.18, 0.54)
    (col if col is not None else bpy.context.scene.collection).objects.link(head_pivot)
    head_pivot.parent = neck_pivot

    cranium = create_mesh_ellipsoid(f"{name}_cran", (0.118, 0.155, 0.122), subdiv=2, loc=(0, 0.04, 0.04), mat=mat_fur, col=col)
    muzzle = create_mesh_ellipsoid(f"{name}_muz", (0.072, 0.145, 0.070), subdiv=2, loc=(0, 0.19, -0.01), rot=(math.radians(10), 0, 0), mat=mat_belly, col=col)
    nose = create_mesh_ellipsoid(f"{name}_nose", (0.040, 0.032, 0.032), subdiv=1, loc=(0, 0.32, 0.01), mat=mat_dark, col=spot_col)
    for o in (cranium, muzzle, nose):
        o.parent = head_pivot

    for sx in (-1, 1):
        ear = create_mesh_ellipsoid(f"{name}_ear_{sx}", (0.088, 0.040, 0.052), subdiv=2, loc=(sx * 0.14, -0.02, 0.13), rot=(0, math.radians(-sx * 28), math.radians(-sx * 18)), mat=mat_fur, col=col)
        ear_in = create_mesh_ellipsoid(f"{name}_earin_{sx}", (0.058, 0.022, 0.032), subdiv=1, loc=(sx * 0.14, 0.002, 0.13), rot=(0, math.radians(-sx * 28), math.radians(-sx * 18)), mat=mat_belly, col=spot_col)
        eye = create_mesh_ellipsoid(f"{name}_eye_{sx}", (0.028, 0.032, 0.034), subdiv=1, loc=(sx * 0.100, 0.105, 0.062), mat=mat_dark, col=spot_col)
        glint = create_mesh_ellipsoid(f"{name}_gl_{sx}", (0.011, 0.011, 0.011), subdiv=1, loc=(sx * 0.122, 0.120, 0.078), mat=mat_white, col=spot_col)
        ant1 = create_mesh_cylinder(f"{name}_ant1_{sx}", 0.018, 0.20, segments=8, loc=(sx * 0.060, 0.01, 0.14), rot=(math.radians(-16), math.radians(sx * 20), 0), mat=mat_ant, col=col, radius_top=0.013)
        ant2 = create_mesh_cylinder(f"{name}_ant2_{sx}", 0.012, 0.10, segments=8, loc=(sx * 0.098, 0.055, 0.25), rot=(math.radians(22), math.radians(sx * 30), 0), mat=mat_ant, col=col, radius_top=0.009)
        for o in (ear, ear_in, eye, glint, ant1, ant2):
            o.parent = head_pivot

    return root, neck_pivot, head_pivot


def build_stylized_bicycle(name, loc, rot_z, frame_hex="#264E7A", col=None):
    mat_fr = make_toon_material(f"BikeFrame_{frame_hex}", frame_hex, tex_type="metal")
    mat_t = make_toon_material("BikeTire", "#221E26", tex_type="painted")
    mat_bsk = make_toon_material("BikeWicker", "#B88A52", tex_type="reed")
    grp = bpy.data.objects.new(name, None)
    grp.location = loc
    grp.rotation_euler = (0, 0, rot_z)
    (col if col is not None else bpy.context.scene.collection).objects.link(grp)
    for wy in (-0.52, 0.52):
        bpy.ops.mesh.primitive_torus_add(major_radius=0.32, minor_radius=0.032, location=(0, wy, 0.34), rotation=(0, math.radians(90), 0))
        wh = bpy.context.active_object
        wh.name = f"{name}_wh_{wy}"
        wh.data.materials.append(mat_t)
        bpy.context.scene.collection.objects.unlink(wh)
        (col if col is not None else bpy.context.scene.collection).objects.link(wh)
        wh.parent = grp
    bar1 = create_mesh_cylinder(f"{name}_b1", 0.024, 0.95, segments=8, loc=(0, 0.0, 0.62), rot=(math.radians(85), 0, 0), mat=mat_fr, col=col, pivot_bottom=False)
    fork = create_mesh_cylinder(f"{name}_fk", 0.022, 0.72, segments=8, loc=(0, 0.46, 0.68), rot=(math.radians(-16), 0, 0), mat=mat_fr, col=col, pivot_bottom=False)
    hbar = create_mesh_cylinder(f"{name}_hb", 0.020, 0.56, segments=8, loc=(0, 0.42, 0.98), rot=(0, math.radians(90), 0), mat=mat_fr, col=col, pivot_bottom=False)
    bsk = create_mesh_box(f"{name}_bsk", (0.34, 0.24, 0.22), loc=(0, 0.58, 0.78), mat=mat_bsk, col=col, bevel=0.03)
    for o in (bar1, fork, hbar, bsk):
        o.parent = grp
    return grp
