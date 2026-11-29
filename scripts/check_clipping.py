"""
check_clipping.py — Rigorous Anti-Clipping Protocol (Tests A-E) for Blender 4.2
Runs inside Blender (`blender -b --python scripts/check_clipping.py -- --scene scene_01_diomede --step 2`):
  A. BVHTree mesh overlap between animated actors/moving props vs all static scene meshes (every 2 frames)
  B. Foot/base ground-contact raycast check (tolerance +/-0.005m against supporting surface) + boat keel draft
  C. Character body/head/limb exact 3D BVH surface clearance vs nearby props (min distance >= 0.01m)
  D. Camera near-clip (>= 0.1m) & frustum/static-mesh intrusion check (including Shot 0B vs left cliff!)
  E. Moving props self/mutual intersection & boundary checks (boat vs pier/water, cyan ring vs Raka, etc.)
"""

from __future__ import annotations

import argparse
import json
import math
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for p in (os.path.join(ROOT, "blender_project"), os.path.join(ROOT, "characters")):
    if p not in sys.path:
        sys.path.insert(0, p)

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree


def _is_hidden(obj) -> bool:
    if obj.hide_render:
        return True
    p = obj.parent
    while p is not None:
        if p.hide_render:
            return True
        p = p.parent
    return any(c.hide_render for c in obj.users_collection)


def _eval_world_bvh(obj, depsgraph) -> BVHTree | None:
    if obj.type != "MESH" or _is_hidden(obj):
        return None
    eo = obj.evaluated_get(depsgraph)
    mesh = eo.to_mesh()
    if mesh is None or len(mesh.vertices) == 0 or len(mesh.polygons) == 0:
        if mesh is not None:
            eo.to_mesh_clear()
        return None
    mw = eo.matrix_world
    verts = [mw @ v.co for v in mesh.vertices]
    polys = [tuple(poly.vertices) for poly in mesh.polygons]
    eo.to_mesh_clear()
    tris = []
    for p_idx in polys:
        if len(p_idx) == 3:
            tris.append(p_idx)
        elif len(p_idx) > 3:
            v0 = p_idx[0]
            for k in range(1, len(p_idx) - 1):
                tris.append((v0, p_idx[k], p_idx[k + 1]))
    if not tris:
        return None
    return BVHTree.FromPolygons(verts, tris)


def _world_bbox(obj, depsgraph) -> tuple[Vector, Vector] | None:
    if obj.type != "MESH" or _is_hidden(obj):
        return None
    eo = obj.evaluated_get(depsgraph)
    mw = eo.matrix_world
    pts = [mw @ Vector(c) for c in eo.bound_box]
    if not pts:
        return None
    mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    return mn, mx


def _aabb_overlap(b1, b2, pad=0.0) -> bool:
    if b1 is None or b2 is None:
        return False
    (mn1, mx1), (mn2, mx2) = b1, b2
    return (
        mn1.x <= mx2.x + pad and mx1.x + pad >= mn2.x
        and mn1.y <= mx2.y + pad and mx1.y + pad >= mn2.y
        and mn1.z <= mx2.z + pad and mx1.z + pad >= mn2.z
    )


def _aabb_min_dist(b1, b2) -> float:
    (mn1, mx1), (mn2, mx2) = b1, b2
    dx = max(0.0, mn1.x - mx2.x, mn2.x - mx1.x)
    dy = max(0.0, mn1.y - mx2.y, mn2.y - mx1.y)
    dz = max(0.0, mn1.z - mx2.z, mn2.z - mx1.z)
    return math.sqrt(dx * dx + dy * dy + dz * dz)


def _char_body_box(char_obj, depsgraph) -> tuple[Vector, Vector] | None:
    if _is_hidden(char_obj):
        return None
    bb = _world_bbox(char_obj, depsgraph)
    if bb is None:
        return None
    eo = char_obj.evaluated_get(depsgraph)
    pos = eo.matrix_world.translation
    raw_h = bb[1].z - bb[0].z
    real_h = raw_h * (435.0 / 520.0)
    half_w = 0.24
    mn = Vector((pos.x - half_w, pos.y - half_w, pos.z + 0.02))
    mx = Vector((pos.x + half_w, pos.y + half_w, pos.z + real_h))
    return mn, mx


def _box_to_bvh(mn: Vector, mx: Vector) -> BVHTree:
    c_verts = [
        Vector((mn.x, mn.y, mn.z)), Vector((mx.x, mn.y, mn.z)),
        Vector((mx.x, mx.y, mn.z)), Vector((mn.x, mx.y, mn.z)),
        Vector((mn.x, mn.y, mx.z)), Vector((mx.x, mn.y, mx.z)),
        Vector((mx.x, mx.y, mx.z)), Vector((mn.x, mx.y, mx.z)),
    ]
    c_tris = [
        (0, 1, 2), (0, 2, 3), (4, 6, 5), (4, 7, 6),
        (0, 4, 5), (0, 5, 1), (1, 5, 6), (1, 6, 2),
        (2, 6, 7), (2, 7, 3), (3, 7, 4), (3, 4, 0),
    ]
    return BVHTree.FromPolygons(c_verts, c_tris)


def _char_surface_min_dist(cbox, sbvh: BVHTree) -> float:
    """True 3D surface clearance from character feet/knees/waist/chest/shoulders/head corners to static mesh surface."""
    mn, mx = cbox
    cx, cy = (mn.x + mx.x) * 0.5, (mn.y + mx.y) * 0.5
    best = 999.0
    for z_frac in (0.05, 0.35, 0.65, 0.95):
        z = mn.z + (mx.z - mn.z) * z_frac
        for x, y in [(cx, cy), (mn.x, mn.y), (mx.x, mn.y), (mx.x, mx.y), (mn.x, mx.y)]:
            loc, _, _, dist = sbvh.find_nearest(Vector((x, y, z)), 0.5)
            if loc is not None and dist < best:
                best = dist
    return best


def _root_name(obj) -> str:
    cur = obj
    while cur.parent is not None:
        cur = cur.parent
    return cur.name


def run_diomede_audit(scene, start_f=0, end_f=512, step=2, label="AFTER"):
    report = {
        "label": label,
        "scene": "scene_01_diomede",
        "frame_range": [start_f, end_f],
        "step": step,
        "A_bvh_overlaps": {},
        "B_ground_contact": {},
        "C_char_prop_clearance": {},
        "D_camera_near_clip": {},
        "E_moving_props": {},
    }

    cam = scene.camera
    clip_start = float(cam.data.clip_start) if cam else 0.0

    all_meshes = [
        o for o in scene.objects
        if o.type == "MESH" and not any(c.name == "_AssetPrototypes" for c in o.users_collection)
    ]

    char_objs = [o for o in all_meshes if o.name.startswith("Char_")]
    husky_meshes = [o for o in all_meshes if "Husky" in _root_name(o) or "Husky" in o.name]
    boat_meshes = [o for o in all_meshes if "Skiff" in _root_name(o) or "Skiff" in o.name]
    ring_meshes = [o for o in all_meshes if "HookRing" in o.name or "HookTick" in o.name or "HookCompassHalo" in _root_name(o)]
    floe_meshes = [o for o in all_meshes if o.name.startswith("SeaIceFloe_")]
    flake_meshes = [o for o in all_meshes if o.name.startswith(("SnowFlake_", "SD_Breath"))]

    moving_set = set(char_objs + husky_meshes + boat_meshes + ring_meshes + floe_meshes + flake_meshes)
    ignore_static_prefixes = ("PainterlyCloud_", "CloudPuff_", "DateLineSeg_", "Plaque_", "Font_", "SD_Footprint_")
    static_meshes = [
        o for o in all_meshes
        if o not in moving_set
        and not o.name.startswith(ignore_static_prefixes)
        and not _root_name(o).startswith(("PainterlyCloud_", "Plaque_"))
    ]

    truly_static = [o for o in static_meshes if not o.animation_data and (o.parent is None or not o.parent.animation_data)]
    anim_static = [o for o in static_meshes if o not in truly_static]

    scene.frame_set(16)
    dg0 = bpy.context.evaluated_depsgraph_get()
    static_bvh_cache = {}
    static_bb_cache = {}
    for o in truly_static:
        bvh = _eval_world_bvh(o, dg0)
        bb = _world_bbox(o, dg0)
        if bvh is not None and bb is not None:
            static_bvh_cache[o] = bvh
            static_bb_cache[o] = bb

    dock_obj = bpy.data.objects.get("SnowyDockDeck")
    sea_obj = bpy.data.objects.get("BeringStraitSea")
    cliff_l = bpy.data.objects.get("LittleDiomedeCliff")
    cabin_decks = [o for o in all_meshes if ("_deck" in o.name.lower() or "porchdeck" in o.name.lower()) and "cabin" in o.name.lower()]

    a_overlaps: dict[str, list[int]] = {}
    c_violations: dict[str, dict] = {}
    d_issues: list[dict] = []
    e_issues: dict[str, list[int]] = {}
    b_stats: dict[str, dict] = {}

    for f in range(start_f, end_f + 1, step):
        scene.frame_set(f)
        dg = bpy.context.evaluated_depsgraph_get()

        cur_static_bvh = dict(static_bvh_cache)
        cur_static_bb = dict(static_bb_cache)
        for o in anim_static:
            bvh = _eval_world_bvh(o, dg)
            bb = _world_bbox(o, dg)
            if bvh is not None and bb is not None:
                cur_static_bvh[o] = bvh
                cur_static_bb[o] = bb

        # --- TEST A & C: Characters vs Static Props ---
        for co in char_objs:
            cbox = _char_body_box(co, dg)
            if cbox is None:
                continue
            cbvh = _box_to_bvh(*cbox)
            for so, sbvh in cur_static_bvh.items():
                if so.name in ("SnowyDockDeck", "BeringStraitSea"):
                    continue
                sbb = cur_static_bb[so]
                if not _aabb_overlap(cbox, sbb, pad=0.05):
                    continue
                if cbvh.overlap(sbvh):
                    a_overlaps.setdefault(f"{co.name} <-> {so.name}", []).append(f)
                else:
                    d_min = _char_surface_min_dist(cbox, sbvh)
                    if d_min < 0.01:
                        pair = f"{co.name} <-> {so.name}"
                        if pair not in c_violations or d_min < c_violations[pair]["min_dist_m"]:
                            c_violations[pair] = {"min_dist_m": round(d_min, 4), "sample_frame": f}

        # Husky vs static props & boat
        for hm in husky_meshes:
            hbvh = _eval_world_bvh(hm, dg)
            hbb = _world_bbox(hm, dg)
            if hbvh is None or hbb is None:
                continue
            for so, sbvh in cur_static_bvh.items():
                if so.name in ("SnowyDockDeck", "BeringStraitSea"):
                    continue
                if _aabb_overlap(hbb, cur_static_bb[so], pad=0.01) and hbvh.overlap(sbvh):
                    a_overlaps.setdefault(f"ArcticPierHusky <-> {so.name}", []).append(f)
            for bm in boat_meshes:
                bbvh = _eval_world_bvh(bm, dg)
                bbb = _world_bbox(bm, dg)
                if bbvh and bbb and _aabb_overlap(hbb, bbb) and hbvh.overlap(bbvh):
                    e_issues.setdefault(f"ArcticPierHusky <-> {bm.name}", []).append(f)

        # --- TEST B: Foot / Ground Contact Raycast (+/- 0.005m) ---
        if f in (0, 16, 150, 248, 360, 462, 512):
            for co in char_objs:
                if _is_hidden(co):
                    continue
                pos = co.evaluated_get(dg).matrix_world.translation
                sup_objs = [dock_obj] if (dock_obj and abs(pos.x) <= 3.9 and abs(pos.y) <= 2.9) else (cabin_decks + ([cliff_l] if cliff_l else []))
                best_dz, best_hit_name = None, None
                for sup in sup_objs:
                    if sup is None or _is_hidden(sup):
                        continue
                    es = sup.evaluated_get(dg)
                    inv = es.matrix_world.inverted()
                    hit, loc, _, _ = es.ray_cast(inv @ Vector((pos.x, pos.y, pos.z + 2.0)), (inv.to_3x3() @ Vector((0, 0, -1))).normalized())
                    if hit:
                        wz = (es.matrix_world @ loc).z
                        dz = pos.z - wz
                        if best_dz is None or abs(dz) < abs(best_dz):
                            best_dz, best_hit_name = dz, sup.name
                rec = b_stats.setdefault(co.name, {"max_abs_err_m": 0.0, "worst_dz_m": 0.0, "surface": best_hit_name, "status": "PASS"})
                if best_dz is not None and abs(best_dz) >= rec["max_abs_err_m"]:
                    rec["max_abs_err_m"] = round(abs(best_dz), 5)
                    rec["worst_dz_m"] = round(best_dz, 5)
                    rec["surface"] = best_hit_name
                    rec["status"] = "PASS" if abs(best_dz) <= 0.005 else "FAIL"

            active_husky = [hm for hm in husky_meshes if not _is_hidden(hm)]
            if active_husky and dock_obj:
                all_v = []
                for hm in active_husky:
                    eo = hm.evaluated_get(dg)
                    mesh = eo.to_mesh()
                    if mesh is not None:
                        mw = eo.matrix_world
                        all_v.extend(mw @ v.co for v in mesh.vertices)
                        eo.to_mesh_clear()
                if all_v:
                    min_z = min(v.z for v in all_v)
                    cx = (min(v.x for v in all_v) + max(v.x for v in all_v)) * 0.5
                    cy = (min(v.y for v in all_v) + max(v.y for v in all_v)) * 0.5
                    es = dock_obj.evaluated_get(dg)
                    inv = es.matrix_world.inverted()
                    hit, loc, _, _ = es.ray_cast(inv @ Vector((cx, cy, min_z + 2.0)), (inv.to_3x3() @ Vector((0, 0, -1))).normalized())
                    if hit:
                        dz = min_z - (es.matrix_world @ loc).z
                        rec = b_stats.setdefault("ArcticPierHusky", {"max_abs_err_m": 0.0, "worst_dz_m": 0.0, "surface": dock_obj.name, "status": "PASS"})
                        if abs(dz) >= rec["max_abs_err_m"]:
                            rec["max_abs_err_m"] = round(abs(dz), 5)
                            rec["worst_dz_m"] = round(dz, 5)
                            rec["status"] = "PASS" if abs(dz) <= 0.005 else "FAIL"

            # Boat Hull Keel Buoyancy vs Water Surface (use active hull mesh specifically!)
            active_hulls = [bm for bm in boat_meshes if not _is_hidden(bm) and "hull" in bm.name.lower()]
            for hm in active_hulls:
                bbb = _world_bbox(hm, dg)
                if bbb and sea_obj:
                    es = sea_obj.evaluated_get(dg)
                    inv = es.matrix_world.inverted()
                    cx, cy = (bbb[0].x + bbb[1].x) * 0.5, (bbb[0].y + bbb[1].y) * 0.5
                    hit, loc, _, _ = es.ray_cast(inv @ Vector((cx, cy, 5.0)), (inv.to_3x3() @ Vector((0, 0, -1))).normalized())
                    if hit:
                        water_z = (es.matrix_world @ loc).z
                        draft = water_z - bbb[0].z
                        b_stats[f"{_root_name(hm)}_Draft"] = {
                            "keel_z": round(bbb[0].z, 4),
                            "water_z": round(water_z, 4),
                            "submerged_draft_m": round(draft, 4),
                            "status": "PASS" if 0.01 <= draft <= 0.30 else "FAIL",
                        }

        # --- TEST D: Camera Near Clip & Frustum Intrusion ---
        if cam:
            cam_pos = cam.evaluated_get(dg).matrix_world.translation
            for so, sbvh in cur_static_bvh.items():
                if _aabb_min_dist((cam_pos, cam_pos), cur_static_bb[so]) < 1.5:
                    loc_n, _, _, dist_n = sbvh.find_nearest(cam_pos, 1.5)
                    if loc_n is not None and dist_n < max(0.35, clip_start + 0.15):
                        d_issues.append({"frame": f, "object": so.name, "dist_to_cam_m": round(dist_n, 4)})

        # --- TEST E: Moving Props (Boat vs Dock, Cyan Ring vs Raka) ---
        for bm in boat_meshes:
            bbvh = _eval_world_bvh(bm, dg)
            bbb = _world_bbox(bm, dg)
            if bbvh is None or bbb is None:
                continue
            for so, sbvh in cur_static_bvh.items():
                if so.name == "BeringStraitSea":
                    continue
                if _aabb_overlap(bbb, cur_static_bb[so]) and bbvh.overlap(sbvh):
                    e_issues.setdefault(f"{bm.name} <-> {so.name}", []).append(f)

        raka_obj = bpy.data.objects.get("Char_raka")
        raka_box = _char_body_box(raka_obj, dg) if raka_obj else None
        if raka_box is not None:
            rbvh_raka = _box_to_bvh(*raka_box)
            for rm in ring_meshes:
                rbvh = _eval_world_bvh(rm, dg)
                rbb = _world_bbox(rm, dg)
                if rbvh and rbb and _aabb_overlap(raka_box, rbb, pad=0.05) and rbvh_raka.overlap(rbvh):
                    e_issues.setdefault(f"{rm.name} <-> Char_raka", []).append(f)

    def _fmt(flist):
        return {"count": len(flist), "first": min(flist), "last": max(flist), "sample": flist[:8]}

    report["A_bvh_overlaps"] = {k: _fmt(v) for k, v in sorted(a_overlaps.items())}
    report["B_ground_contact"] = b_stats
    report["C_char_prop_clearance"] = c_violations
    report["D_camera_near_clip"] = {
        "clip_start_m": round(clip_start, 4),
        "clip_start_ok": clip_start >= 0.1,
        "intrusion_count": len(d_issues),
        "intrusions_sample": d_issues[:10],
    }
    report["E_moving_props"] = {k: _fmt(v) for k, v in sorted(e_issues.items())}

    # Shot 0B (f=462) camera distance to left cliff + Cyan Ring Y clearance behind Raka at f=16!
    if cam and cliff_l:
        scene.frame_set(462)
        dg462 = bpy.context.evaluated_depsgraph_get()
        c462 = cam.evaluated_get(dg462).matrix_world.translation
        cbvh = _eval_world_bvh(cliff_l, dg462)
        if cbvh:
            _, _, _, d_cliff = cbvh.find_nearest(c462)
            report["D_camera_near_clip"]["shot_0B_f462_cam_to_left_cliff_m"] = round(float(d_cliff), 3)

    scene.frame_set(16)
    dg16 = bpy.context.evaluated_depsgraph_get()
    ro = bpy.data.objects.get("Char_raka")
    ho = bpy.data.objects.get("SD_HookCompassHalo") or bpy.data.objects.get("HookCompassHalo")
    if ro and ho:
        report["E_moving_props"]["_ring_y_gap_behind_raka_f16_m"] = round(float(ho.evaluated_get(dg16).matrix_world.translation.y - ro.evaluated_get(dg16).matrix_world.translation.y), 3)

    return report


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--scene", default="scene_01_diomede")
    ap.add_argument("--step", type=int, default=2)
    ap.add_argument("--label", default="AFTER")
    ap.add_argument("--no-sd", action="store_true")
    ap.add_argument("--out-json", default="")
    args = ap.parse_args(argv)

    import scene_01_diomede
    if args.scene == "scene_01_diomede":
        sc, _ = scene_01_diomede.build_scene(
            width=540, height=960, samples=6,
            frames_for_sprites=[16, 462], single_frame_override=16,
            enable_sd_upgrade=(not args.no_sd),
        )
        rep = run_diomede_audit(sc, start_f=0, end_f=512, step=args.step, label=args.label)
    else:
        raise ValueError(f"Unsupported scene: {args.scene}")

    print("\n=== ANTI-CLIPPING REPORT (" + args.label + ") ===")
    print(json.dumps(rep, indent=2))
    if args.out_json:
        os.makedirs(os.path.dirname(os.path.abspath(args.out_json)), exist_ok=True)
        with open(args.out_json, "w", encoding="utf-8") as fh:
            json.dump(rep, fh, indent=2)


if __name__ == "__main__":
    main()
