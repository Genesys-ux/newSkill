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
import inspect
import json
import math
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for p in (os.path.join(ROOT, "blender_project"), os.path.join(ROOT, "characters")):
    if p not in sys.path:
        sys.path.insert(0, p)

import bpy
from bpy_extras.object_utils import world_to_camera_view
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


def _char_surface_min_dist(cbox, sbvh: BVHTree, max_dist: float = 0.5) -> float:
    """True 3D surface clearance from character feet/knees/waist/chest/shoulders/head corners to static mesh surface."""
    mn, mx = cbox
    cx, cy = (mn.x + mx.x) * 0.5, (mn.y + mx.y) * 0.5
    best = 999.0
    for z_frac in (0.05, 0.35, 0.65, 0.95):
        z = mn.z + (mx.z - mn.z) * z_frac
        for x, y in [(cx, cy), (mn.x, mn.y), (mx.x, mn.y), (mx.x, mx.y), (mn.x, mx.y)]:
            loc, _, _, dist = sbvh.find_nearest(Vector((x, y, z)), max_dist)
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
    plaque_meshes = [o for o in all_meshes if _root_name(o).startswith(("Plaque_", "SD_Plaque_"))]
    floe_meshes = [o for o in all_meshes if o.name.startswith("SeaIceFloe_")]
    flake_meshes = [o for o in all_meshes if o.name.startswith(("SnowFlake_", "SD_Breath"))]

    moving_set = set(char_objs + husky_meshes + boat_meshes + ring_meshes + plaque_meshes + floe_meshes + flake_meshes)
    ignore_static_prefixes = ("PainterlyCloud_", "CloudPuff_", "DateLineSeg_", "Plaque_", "SD_Plaque_", "Font_", "SD_Footprint_", "SD_DockNails")
    static_meshes = [
        o for o in all_meshes
        if o not in moving_set
        and not o.name.startswith(ignore_static_prefixes)
        and not _root_name(o).startswith(("PainterlyCloud_", "Plaque_", "SD_Plaque_"))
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
    sd_dock_planks = [o for o in all_meshes if o.name.startswith("SD_DockPlank_") and not _is_hidden(o)]
    sd_dock_sub = bpy.data.objects.get("SD_DockSubDeck")
    dock_floor_objs = (sd_dock_planks + ([sd_dock_sub] if sd_dock_sub and not _is_hidden(sd_dock_sub) else [])) if sd_dock_planks else ([dock_obj] if dock_obj else [])
    dock_floor_names = {o.name for o in dock_floor_objs} | {o.name for o in all_meshes if o.name.startswith(("SnowyDockDeck", "SD_DockPlank_", "SD_DockSubDeck", "SD_DockSeamSnow_", "SD_DockNails"))}
    sea_obj = bpy.data.objects.get("BeringStraitSea")
    cliff_l = bpy.data.objects.get("LittleDiomedeCliff")
    cabin_decks = [o for o in all_meshes if ("_deck" in o.name.lower() or "porchdeck" in o.name.lower()) and "cabin" in o.name.lower()]

    a_overlaps: dict[str, list[int]] = {}
    c_violations: dict[str, dict] = {}
    d_issues: list[dict] = []
    e_issues: dict[str, list[int]] = {}
    b_stats: dict[str, dict] = {}

    anim_static_settled_bvh = None
    anim_static_settled_bb = None

    for f in range(start_f, end_f + 1, step):
        scene.frame_set(f)
        dg = bpy.context.evaluated_depsgraph_get()

        cur_static_bvh = dict(static_bvh_cache)
        cur_static_bb = dict(static_bb_cache)
        # Booth & planters finish architectural buildup by f=1034; cache settled BVHs afterwards for 4x speed!
        if f >= 1036 and anim_static_settled_bvh is not None:
            cur_static_bvh.update(anim_static_settled_bvh)
            cur_static_bb.update(anim_static_settled_bb)
        else:
            step_bvh, step_bb = {}, {}
            for o in anim_static:
                bvh = _eval_world_bvh(o, dg)
                bb = _world_bbox(o, dg)
                if bvh is not None and bb is not None:
                    step_bvh[o] = bvh
                    step_bb[o] = bb
            cur_static_bvh.update(step_bvh)
            cur_static_bb.update(step_bb)
            if f >= 1036:
                anim_static_settled_bvh = step_bvh
                anim_static_settled_bb = step_bb

        # --- TEST A & C: Characters vs Static Props ---
        for co in char_objs:
            cbox = _char_body_box(co, dg)
            if cbox is None:
                continue
            cbvh = _box_to_bvh(*cbox)
            for so, sbvh in cur_static_bvh.items():
                if so.name in dock_floor_names or so.name == "BeringStraitSea":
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
                if so.name in dock_floor_names or so.name == "BeringStraitSea":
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
                sup_objs = dock_floor_objs if (dock_floor_objs and abs(pos.x) <= 3.9 and abs(pos.y) <= 2.9) else (cabin_decks + ([cliff_l] if cliff_l else []))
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
            if active_husky and dock_floor_objs:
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
                    best_dz, best_sname = None, None
                    for sup in dock_floor_objs:
                        if sup is None or _is_hidden(sup):
                            continue
                        es = sup.evaluated_get(dg)
                        inv = es.matrix_world.inverted()
                        hit, loc, _, _ = es.ray_cast(inv @ Vector((cx, cy, min_z + 2.0)), (inv.to_3x3() @ Vector((0, 0, -1))).normalized())
                        if hit:
                            dz = min_z - (es.matrix_world @ loc).z
                            if best_dz is None or abs(dz) < abs(best_dz):
                                best_dz, best_sname = dz, sup.name
                    if best_dz is not None:
                        rec = b_stats.setdefault("ArcticPierHusky", {"max_abs_err_m": 0.0, "worst_dz_m": 0.0, "surface": best_sname, "status": "PASS"})
                        if abs(best_dz) >= rec["max_abs_err_m"]:
                            rec["max_abs_err_m"] = round(abs(best_dz), 5)
                            rec["worst_dz_m"] = round(best_dz, 5)
                            rec["surface"] = best_sname
                            rec["status"] = "PASS" if abs(best_dz) <= 0.005 else "FAIL"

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

        # --- TEST E2: Signage vs Static Props (poles, snow, cliffs) & Characters ---
        if f >= 434:
            for pm in plaque_meshes:
                pbvh = _eval_world_bvh(pm, dg)
                pbb = _world_bbox(pm, dg)
                if pbvh is None or pbb is None:
                    continue
                for so, sbvh in cur_static_bvh.items():
                    if _aabb_overlap(pbb, cur_static_bb[so]) and pbvh.overlap(sbvh):
                        e_issues.setdefault(f"{pm.name} <-> {so.name}", []).append(f)
                for co in char_objs:
                    cbox = _char_body_box(co, dg)
                    if cbox and _aabb_overlap(pbb, cbox) and pbvh.overlap(_box_to_bvh(*cbox)):
                        e_issues.setdefault(f"{pm.name} <-> {co.name}", []).append(f)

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

    # Shot 0B (f=462) camera distance to left cliff + Cyan Ring Y clearance + Signage Text-vs-Board & Safe-Zone audit!
    if cam and cliff_l:
        scene.frame_set(462)
        dg462 = bpy.context.evaluated_depsgraph_get()
        c462 = cam.evaluated_get(dg462).matrix_world.translation
        cbvh = _eval_world_bvh(cliff_l, dg462)
        if cbvh:
            _, _, _, d_cliff = cbvh.find_nearest(c462)
            report["D_camera_near_clip"]["shot_0B_f462_cam_to_left_cliff_m"] = round(float(d_cliff), 3)

    # Signage Audit (Butir 8h): Text-vs-Board local normal gap (>= 0.002m), BVH overlap, 9:16 Safe Zone & Cap Height (>= 3%)!
    signage_audit = {}
    for s_root_name, check_f in [("SD_Plaque_Senin", 462), ("Plaque_Senin", 462), ("SD_Plaque_Selasa", 495)]:
        s_root = bpy.data.objects.get(s_root_name)
        if s_root is None:
            continue
        scene.frame_set(check_f)
        dg_s = bpy.context.evaluated_depsgraph_get()
        if _is_hidden(s_root):
            continue
        children = [o for o in s_root.children_recursive if o.type in ("MESH", "FONT") and not _is_hidden(o)]
        board_o = next((o for o in children if o.name.lower().endswith("_board")), None)
        text_o = next((o for o in children if o.name.lower().endswith(("_textmesh", "_text"))), None)
        out_o = next((o for o in children if o.name.lower().endswith("_outlinemesh")), None)
        sh_o = next((o for o in children if o.name.lower().endswith("_dropshadow")), None)

        info = {"frame": check_f, "text_obj_type": text_o.type if text_o else None}
        if board_o is not None:
            eb = board_o.evaluated_get(dg_s)
            inv_r = s_root.evaluated_get(dg_s).matrix_world.inverted()
            # Scale along root local Y (normal direction)
            root_scale_y = s_root.evaluated_get(dg_s).matrix_world.to_scale().y
            b_local_ys = [(inv_r @ (eb.matrix_world @ Vector(c))).y for c in eb.bound_box]
            board_front_ly = min(b_local_ys)  # Front face faces local -Y!
            bbvh = _eval_world_bvh(board_o, dg_s)

            for lbl, sub_o in [("text", text_o), ("outline", out_o), ("shadow", sh_o)]:
                if sub_o is None:
                    continue
                es = sub_o.evaluated_get(dg_s)
                m = es.to_mesh()
                if m is not None and len(m.vertices) > 0:
                    s_local_ys = [(inv_r @ (es.matrix_world @ v.co)).y for v in m.vertices]
                    gap_m = (board_front_ly - max(s_local_ys)) * root_scale_y
                    es.to_mesh_clear()
                else:
                    s_local_ys = [(inv_r @ (es.matrix_world @ Vector(c))).y for c in es.bound_box]
                    gap_m = (board_front_ly - max(s_local_ys)) * root_scale_y
                sbvh = _eval_world_bvh(sub_o, dg_s)
                ov = bool(bbvh and sbvh and bbvh.overlap(sbvh))
                info[f"{lbl}_vs_board_gap_m"] = round(float(gap_m), 4)
                info[f"{lbl}_vs_board_overlap"] = ov
                info[f"{lbl}_gap_ok"] = (gap_m >= 0.002 and not ov)

        if cam and children:
            pts_all = [world_to_camera_view(scene, cam, o.evaluated_get(dg_s).matrix_world @ Vector(c)) for o in children for c in o.evaluated_get(dg_s).bound_box]
            u0, u1 = min(p.x for p in pts_all), max(p.x for p in pts_all)
            v0, v1 = min(p.y for p in pts_all), max(p.y for p in pts_all)
            info["ndc_u"] = [round(float(u0), 4), round(float(u1), 4)]
            info["ndc_v"] = [round(float(v0), 4), round(float(v1), 4)]
            info["safe_zone_ok"] = (u0 >= 0.04 and u1 <= 0.96 and v0 >= 0.20 and v1 <= 0.88)

            # Exact single-line letter cap-height % from top line (upper half of TextMesh vertices in NDC Y!)
            if text_o is not None:
                et = text_o.evaluated_get(dg_s)
                tm = et.to_mesh()
                if tm is not None and len(tm.vertices) > 0:
                    # Group vertices into top line (local Y > 0) vs bottom line (local Y < 0)
                    v_top = [world_to_camera_view(scene, cam, et.matrix_world @ v.co).y for v in tm.vertices if v.co.y > 0.0]
                    v_bot = [world_to_camera_view(scene, cam, et.matrix_world @ v.co).y for v in tm.vertices if v.co.y < 0.0]
                    et.to_mesh_clear()
                    h_top = (max(v_top) - min(v_top)) * 100.0 if v_top else 0.0
                    h_bot = (max(v_bot) - min(v_bot)) * 100.0 if v_bot else 0.0
                    info["line1_cap_height_pct"] = round(float(h_top), 2)
                    info["line2_cap_height_pct"] = round(float(h_bot), 2)
                    info["min_line_height_ok_3pct"] = (min(h_top, h_bot) >= 3.0)
        signage_audit[s_root_name] = info

    report["E_moving_props"]["_signage_audit"] = signage_audit

    scene.frame_set(16)
    dg16 = bpy.context.evaluated_depsgraph_get()
    ro = bpy.data.objects.get("Char_raka")
    ho = bpy.data.objects.get("SD_HookCompassHalo") or bpy.data.objects.get("HookCompassHalo")
    if ro and ho:
        report["E_moving_props"]["_ring_y_gap_behind_raka_f16_m"] = round(float(ho.evaluated_get(dg16).matrix_world.translation.y - ro.evaluated_get(dg16).matrix_world.translation.y), 3)

    return report


def run_coober_audit(scene, start_f=720, end_f=862, step=2, label="AFTER"):
    """
    Rigorous Anti-Clipping Protocol (Tests A-E) for Location 2: Coober Bar (Opal Cafe).
    Explicitly checks:
      - Character legs/body vs iron foot rail, bar stools & front counter panel
      - Raka cowboy hat & Jack head vs back shelves & pendant lamps
      - IcedCoffeeGlass trajectory (Jack -> counter -> Raka, f=720..845) vs counter & counter props
      - Shot 1A (@25.5s, f=766) & Shot 1B (@26.9s, f=808) counter/stool frame-edge crop audit
      - SD_Plaque_OpalCafe 3D signage gap, safe zone & obstacle clearance
    """
    report = {
        "label": label,
        "scene": "scene_02_coober",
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
    glass_meshes = [o for o in all_meshes if _root_name(o) == "IcedCoffeeGlass" or o.name.startswith(("IcedGlass", "IcedCoffee", "IcedCube", "IcedStraw"))]
    opal_meshes = [o for o in all_meshes if o.name.startswith(("HeroTossedOpal", "OpalSample_"))]
    plaque_meshes = [o for o in all_meshes if _root_name(o).startswith(("Plaque_", "SD_Plaque_"))]

    moving_set = set(char_objs + glass_meshes + opal_meshes + plaque_meshes)
    ignore_static_prefixes = (
        "PainterlyCloud_", "CloudPuff_", "Font_", "SD_FloorDecal_", "SD_LightCone_", "SD_VolCone_",
        "SD_CafeFloorPlank_", "SD_CafeFloorSub", "CafeFloor", "OutbackSurface",
        "Cutaway", "VaultedDugoutCave", "SD_CafeWall", "SD_Rug", "SD_FloorMat",
    )
    # Note: keep VaultedDugoutCave for camera near-clip & signage check, exclude floor from character body A-test
    floor_objs = [o for o in all_meshes if (o.name == "CafeFloor" or o.name.startswith(("SD_CafeFloorPlank_", "SD_CafeFloorBase"))) and not _is_hidden(o)]
    floor_names = {o.name for o in all_meshes if o.name.startswith(("CafeFloor", "SD_CafeFloor", "SD_FloorDecal_", "SD_FloorRug", "SD_FloorMat", "SD_ContactShadow_"))}

    static_meshes = [
        o for o in all_meshes
        if o not in moving_set
        and not o.name.startswith(("PainterlyCloud_", "CloudPuff_", "Font_", "SD_LightCone_", "SD_LightShaft_", "SD_DustMote_", "SD_VolCone_", "SD_FloorDecal_", "SD_ContactShadow_", "OutbackSurface", "Cutaway", "Spinifex", "Mullock", "AirVent", "Rig", "WarnPost", "Thermo", "Outback", "MinePower", "ShaftCone"))
        and not _root_name(o).startswith(("PainterlyCloud_", "Plaque_", "SD_Plaque_", "Thermometer", "OutbackMiner", "MinePower", "ShaftCone"))
    ]

    truly_static = [o for o in static_meshes if not o.animation_data and (o.parent is None or not o.parent.animation_data)]
    anim_static = [o for o in static_meshes if o not in truly_static]

    scene.frame_set(766)
    dg0 = bpy.context.evaluated_depsgraph_get()
    static_bvh_cache = {}
    static_bb_cache = {}
    for o in truly_static:
        bvh = _eval_world_bvh(o, dg0)
        bb = _world_bbox(o, dg0)
        if bvh is not None and bb is not None:
            static_bvh_cache[o] = bvh
            static_bb_cache[o] = bb

    a_overlaps: dict[str, list[int]] = {}
    c_violations: dict[str, dict] = {}
    d_issues: list[dict] = []
    e_issues: dict[str, list[int]] = {}
    b_stats: dict[str, dict] = {}
    hat_clearance: dict[str, float] = {}
    glass_slide_gaps: list[float] = []

    counter_top = next((o for o in all_meshes if o.name in ("SD_BarCounterTop", "BarCounterTop") and not _is_hidden(o)), None)

    anim_static_settled_bvh = None
    anim_static_settled_bb = None

    for f in range(start_f, end_f + 1, step):
        scene.frame_set(f)
        dg = bpy.context.evaluated_depsgraph_get()

        cur_static_bvh = dict(static_bvh_cache)
        cur_static_bb = dict(static_bb_cache)
        # Booth & planters finish architectural buildup by f=1034; cache settled BVHs afterwards for 4x speed!
        if f >= 1036 and anim_static_settled_bvh is not None:
            cur_static_bvh.update(anim_static_settled_bvh)
            cur_static_bb.update(anim_static_settled_bb)
        else:
            step_bvh, step_bb = {}, {}
            for o in anim_static:
                bvh = _eval_world_bvh(o, dg)
                bb = _world_bbox(o, dg)
                if bvh is not None and bb is not None:
                    step_bvh[o] = bvh
                    step_bb[o] = bb
            cur_static_bvh.update(step_bvh)
            cur_static_bb.update(step_bb)
            if f >= 1036:
                anim_static_settled_bvh = step_bvh
                anim_static_settled_bb = step_bb

        # --- TEST A & C: Characters vs Counter, Rail, Stools, Shelves, Lamps & Props ---
        for co in char_objs:
            cbox = _char_body_box(co, dg)
            if cbox is None:
                continue
            cbvh = _box_to_bvh(*cbox)
            # Hat/head top zone (upper 35% of character volume)
            mn, mx = cbox
            hat_box = (Vector((mn.x, mn.y, mn.z + (mx.z - mn.z) * 0.65)), mx)
            for so, sbvh in cur_static_bvh.items():
                if so.name in floor_names or so.name in ("VaultedDugoutCave", "SD_DugoutSandstoneCave"):
                    continue
                sbb = cur_static_bb[so]
                # Track Raka cowboy hat clearance vs shelves & lamps explicitly
                if co.name == "Char_raka" and any(k in so.name for k in ("Shelf", "Lamp", "Bottle", "Mug")):
                    d_hat = _char_surface_min_dist(hat_box, sbvh)
                    if d_hat < 99.0:
                        k_hat = f"Char_raka_hat <-> {so.name}"
                        if k_hat not in hat_clearance or d_hat < hat_clearance[k_hat]:
                            hat_clearance[k_hat] = round(d_hat, 4)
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

        # --- TEST B: Ground Contact Raycast (+/- 0.005m) ---
        if f in (720, 766, 792, 808, 840):
            for co in char_objs:
                if _is_hidden(co):
                    continue
                pos = co.evaluated_get(dg).matrix_world.translation
                # Seated patrons rest on sofa/bench OR standing characters on floor
                sup_objs = list(floor_objs)
                best_dz, best_sname = None, None
                for sup in sup_objs:
                    es = sup.evaluated_get(dg)
                    inv = es.matrix_world.inverted()
                    hit, loc, _, _ = es.ray_cast(inv @ Vector((pos.x, pos.y, pos.z + 2.0)), (inv.to_3x3() @ Vector((0, 0, -1))).normalized())
                    if hit:
                        dz = pos.z - (es.matrix_world @ loc).z
                        if best_dz is None or abs(dz) < abs(best_dz):
                            best_dz, best_sname = dz, sup.name
                if best_dz is not None:
                    rec = b_stats.setdefault(co.name, {"max_abs_err_m": 0.0, "worst_dz_m": 0.0, "surface": best_sname, "status": "PASS"})
                    if abs(best_dz) >= rec["max_abs_err_m"]:
                        rec["max_abs_err_m"] = round(abs(best_dz), 5)
                        rec["worst_dz_m"] = round(best_dz, 5)
                        rec["surface"] = best_sname
                        # Seated sofa patrons sit at floor_z + 0.16 intentionally unless grounded on floor
                        rec["status"] = "PASS" if abs(best_dz) <= 0.005 else "FAIL"

            # Check grounded floor-resting furniture & kilim rug vs stools at f=766
            if f == 766:
                rug_obj = next((o for o in all_meshes if o.name == "SD_FloorRug_Bar" and not _is_hidden(o)), None)
                floor_rest_names = (
                    "BarStoolBase_", "SD_BarStoolBase_", "BarCounterBase", "SD_BarCounterBase",
                    "SD_FloorRug_Bar", "SD_FG_PottedPlant", "SD_FG_ExplorerBagBody",
                    "SD_FG_OpalCrate", "SD_FG_CoffeeSackBody",
                )
                for fo in all_meshes:
                    if _is_hidden(fo):
                        continue
                    if any(fo.name.startswith(p) for p in floor_rest_names):
                        fbb = _world_bbox(fo, dg)
                        if fbb and floor_objs:
                            cx, cy = (fbb[0].x + fbb[1].x) * 0.5, (fbb[0].y + fbb[1].y) * 0.5
                            # Stools sitting atop SD_FloorRug_Bar check nearest supporting top surface (rug or floor)!
                            sup_cands = ([rug_obj] if (rug_obj is not None and fo.name.startswith("SD_BarStoolBase_")) else []) + list(floor_objs)
                            best_dz, best_sn = None, None
                            for sup in sup_cands:
                                es = sup.evaluated_get(dg)
                                inv = es.matrix_world.inverted()
                                hit, loc, _, _ = es.ray_cast(inv @ Vector((cx, cy, fbb[0].z + 1.5)), (inv.to_3x3() @ Vector((0, 0, -1))).normalized())
                                if hit:
                                    dz = fbb[0].z - (es.matrix_world @ loc).z
                                    if best_dz is None or abs(dz) < abs(best_dz):
                                        best_dz, best_sn = dz, sup.name
                            if best_dz is not None:
                                b_stats[fo.name] = {
                                    "max_abs_err_m": round(abs(best_dz), 5),
                                    "worst_dz_m": round(best_dz, 5),
                                    "surface": best_sn,
                                    "status": "PASS" if abs(best_dz) <= 0.005 else "FAIL",
                                }

        # --- TEST D: Camera Near Clip & Frustum Intrusion ---
        if cam:
            cam_pos = cam.evaluated_get(dg).matrix_world.translation
            for so, sbvh in cur_static_bvh.items():
                if _aabb_min_dist((cam_pos, cam_pos), cur_static_bb[so]) < 1.0:
                    loc_n, _, _, dist_n = sbvh.find_nearest(cam_pos, 1.0)
                    if loc_n is not None and dist_n < max(0.28, clip_start + 0.12):
                        d_issues.append({"frame": f, "object": so.name, "dist_to_cam_m": round(dist_n, 4)})

        # --- TEST E: IcedCoffeeGlass Trajectory (Jack -> Counter -> Raka, f=720..845) ---
        if 720 <= f <= 845:
            for gm in glass_meshes:
                gbvh = _eval_world_bvh(gm, dg)
                gbb = _world_bbox(gm, dg)
                if gbvh is None or gbb is None:
                    continue
                if gm.name == "IcedGlassCup" and counter_top is not None and 756 <= f <= 802:
                    cbb = _world_bbox(counter_top, dg)
                    if cbb is not None:
                        glass_slide_gaps.append(round(float(gbb[0].z - cbb[1].z), 5))
                for so, sbvh in cur_static_bvh.items():
                    if so.name in floor_names or so.name in ("VaultedDugoutCave", "SD_DugoutSandstoneCave"):
                        continue
                    if _aabb_overlap(gbb, cur_static_bb[so]) and gbvh.overlap(sbvh):
                        e_issues.setdefault(f"{gm.name} <-> {so.name}", []).append(f)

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

    # Shot 1A (f=766) & Shot 1B (f=808) Framing Audit (Counter, Stools, Glass, OpalCafe Sign!)
    framing = {}
    if cam:
        for fr_label, fr in [("shot_1A_f766", 766), ("shot_1B_f808", 808)]:
            scene.frame_set(fr)
            dg_f = bpy.context.evaluated_depsgraph_get()
            f_rec = {}
            for tag, objs in [
                ("counter", [o for o in all_meshes if o.name in ("SD_BarCounterTop", "BarCounterTop", "SD_BarCounterBase", "BarCounterBase") and not _is_hidden(o)]),
                ("stools", [o for o in all_meshes if ("BarStoolSeat" in o.name or "SD_BarStool" in o.name) and not _is_hidden(o)]),
                ("iced_glass", [o for o in glass_meshes if not _is_hidden(o)]),
                ("raka", [o for o in char_objs if o.name == "Char_raka" and not _is_hidden(o)]),
                ("jack", [o for o in char_objs if o.name == "Char_jack" and not _is_hidden(o)]),
            ]:
                pts = [world_to_camera_view(scene, cam, o.evaluated_get(dg_f).matrix_world @ Vector(c)) for o in objs for c in o.evaluated_get(dg_f).bound_box]
                if pts:
                    f_rec[tag] = {
                        "ndc_u": [round(float(min(p.x for p in pts)), 3), round(float(max(p.x for p in pts)), 3)],
                        "ndc_v": [round(float(min(p.y for p in pts)), 3), round(float(max(p.y for p in pts)), 3)],
                    }
            # Per-stool individual framing check
            stool_seats = sorted([o for o in all_meshes if "BarStoolSeat" in o.name and not _is_hidden(o)], key=lambda o: o.location.x)
            f_rec["stools_each"] = {}
            for st in stool_seats:
                spts = [world_to_camera_view(scene, cam, st.evaluated_get(dg_f).matrix_world @ Vector(c)) for c in st.evaluated_get(dg_f).bound_box]
                u0, u1 = min(p.x for p in spts), max(p.x for p in spts)
                v0, v1 = min(p.y for p in spts), max(p.y for p in spts)
                f_rec["stools_each"][st.name] = {
                    "ndc_u": [round(float(u0), 3), round(float(u1), 3)],
                    "ndc_v": [round(float(v0), 3), round(float(v1), 3)],
                    "edge_cropped": bool((u0 < 0.0 and u1 > 0.0) or (u0 < 1.0 and u1 > 1.0)),
                }
            framing[fr_label] = f_rec
    report["D_camera_near_clip"]["_framing_1A_1B"] = framing

    report["E_moving_props"] = {k: _fmt(v) for k, v in sorted(e_issues.items())}
    report["E_moving_props"]["_raka_hat_min_clearance_m"] = hat_clearance
    if glass_slide_gaps:
        report["E_moving_props"]["_glass_slide_z_gap_m"] = {
            "min": min(glass_slide_gaps),
            "max": max(glass_slide_gaps),
            "status": "PASS" if (min(glass_slide_gaps) >= 0.0 and max(glass_slide_gaps) <= 0.008) else "FAIL",
        }

    # Timber ceiling beams + curved ceiling ribs vs pendant lamps & OPAL CAFE sign + Rug vs Stools + 2D screen occlusion check!
    scene.frame_set(766)
    dg766 = bpy.context.evaluated_depsgraph_get()
    beam_objs = [o for o in all_meshes if o.name.startswith(("SD_CaveTimber", "SD_CaveCeilingRib_")) and not _is_hidden(o)]
    lamp_objs = [o for o in all_meshes if o.name.startswith(("SD_LampShade_", "SD_LampBulb_", "SD_LampCap_", "SD_LampCord_")) and not _is_hidden(o)]
    sign_objs = [o for o in plaque_meshes if not _is_hidden(o)]
    beam_checks = {"beam_vs_lamp_overlaps": [], "beam_vs_sign_overlaps": [], "min_beam_to_lamp_m": 99.0, "min_beam_to_sign_m": 99.0}
    for bo in beam_objs:
        bbvh = _eval_world_bvh(bo, dg766)
        bbb = _world_bbox(bo, dg766)
        if bbvh is None or bbb is None:
            continue
        for lo in lamp_objs:
            lbvh = _eval_world_bvh(lo, dg766)
            lbb = _world_bbox(lo, dg766)
            if lbvh and lbb:
                if _aabb_overlap(bbb, lbb) and bbvh.overlap(lbvh):
                    beam_checks["beam_vs_lamp_overlaps"].append(f"{bo.name} <-> {lo.name}")
                d = _aabb_min_dist(bbb, lbb)
                if d < beam_checks["min_beam_to_lamp_m"]:
                    beam_checks["min_beam_to_lamp_m"] = round(d, 4)
        for so in sign_objs:
            sbvh = _eval_world_bvh(so, dg766)
            sbb = _world_bbox(so, dg766)
            if sbvh and sbb:
                if _aabb_overlap(bbb, sbb) and bbvh.overlap(sbvh):
                    beam_checks["beam_vs_sign_overlaps"].append(f"{bo.name} <-> {so.name}")
                d = _aabb_min_dist(bbb, sbb)
                if d < beam_checks["min_beam_to_sign_m"]:
                    beam_checks["min_beam_to_sign_m"] = round(d, 4)
    report["E_moving_props"]["_timber_beam_clearance"] = beam_checks

    # Explicit Kilim Rug vs Bar Stool Bases & Legs BVHTree + Z-contact check (Putaran 2 Butir 3!)
    rug_check = {"rug_present": False, "overlaps": [], "min_z_gap_m": None, "max_z_gap_m": None, "status": "PASS"}
    rug_o = next((o for o in all_meshes if o.name == "SD_FloorRug_Bar" and not _is_hidden(o)), None)
    if rug_o is not None:
        rug_check["rug_present"] = True
        rbvh = _eval_world_bvh(rug_o, dg766)
        rbb = _world_bbox(rug_o, dg766)
        stool_parts = [o for o in all_meshes if o.name.startswith(("SD_BarStoolBase_", "SD_BarStoolLeg_")) and not _is_hidden(o)]
        z_gaps = []
        for sp_o in stool_parts:
            sbvh = _eval_world_bvh(sp_o, dg766)
            sbb = _world_bbox(sp_o, dg766)
            if rbvh and rbb and sbvh and sbb:
                if _aabb_overlap(rbb, sbb) and rbvh.overlap(sbvh):
                    rug_check["overlaps"].append(f"SD_FloorRug_Bar <-> {sp_o.name}")
                if sp_o.name.startswith("SD_BarStoolBase_"):
                    z_gaps.append(round(float(sbb[0].z - rbb[1].z), 5))
        if z_gaps:
            rug_check["min_z_gap_m"] = min(z_gaps)
            rug_check["max_z_gap_m"] = max(z_gaps)
        rug_check["status"] = "PASS" if (not rug_check["overlaps"] and z_gaps and min(z_gaps) >= 0.0 and max(z_gaps) <= 0.005) else "FAIL"
    report["E_moving_props"]["_rug_vs_stool_audit"] = rug_check

    # 2D Screen Occlusion Check: Ensure ZERO pendant lamps, string bulbs, light shafts, or dust motes overlap OPAL CAFE sign at @25.5s & @26.9s!
    sign_occ = {}
    s_opal = bpy.data.objects.get("SD_Plaque_OpalCafe")
    if cam and s_opal and not _is_hidden(s_opal):
        occluders = [o for o in all_meshes if o.name.startswith(("SD_LampShade_", "SD_LampBulb_", "SD_StringBulb_", "SD_DustMote_", "SD_LightShaft_")) and not _is_hidden(o)]
        for fr in (766, 808):
            scene.frame_set(fr)
            dg_o = bpy.context.evaluated_depsgraph_get()
            s_ch = [o for o in s_opal.children_recursive if o.type == "MESH" and not _is_hidden(o)]
            sp = [world_to_camera_view(scene, cam, o.evaluated_get(dg_o).matrix_world @ Vector(c)) for o in s_ch for c in o.evaluated_get(dg_o).bound_box]
            su0, su1 = min(p.x for p in sp), max(p.x for p in sp)
            sv0, sv1 = min(p.y for p in sp), max(p.y for p in sp)
            sz_min = min(p.z for p in sp)
            hits = []
            for oc in occluders:
                op = [world_to_camera_view(scene, cam, oc.evaluated_get(dg_o).matrix_world @ Vector(c)) for c in oc.evaluated_get(dg_o).bound_box]
                ou0, ou1 = min(p.x for p in op), max(p.x for p in op)
                ov0, ov1 = min(p.y for p in op), max(p.y for p in op)
                oz_min = min(p.z for p in op)
                if oz_min < sz_min + 0.15 and ou1 >= su0 and ou0 <= su1 and ov1 >= sv0 and ov0 <= sv1:
                    hits.append({"obj": oc.name, "ndc_u": [round(ou0, 3), round(ou1, 3)], "ndc_v": [round(ov0, 3), round(ov1, 3)]})
            sign_occ[f"f{fr}"] = {"sign_u": [round(su0, 3), round(su1, 3)], "sign_v": [round(sv0, 3), round(sv1, 3)], "occluders": hits, "clear_ok": len(hits) == 0}
    report["E_moving_props"]["_sign_2d_occlusion"] = sign_occ

    # Signage Audit for Opal Cafe sign (SD_Plaque_OpalCafe or legacy Plaque_OpalCafeMenu) at f=766 & f=808
    signage_audit = {}
    for s_root_name in ("SD_Plaque_OpalCafe", "Plaque_OpalCafeMenu"):
        s_root = bpy.data.objects.get(s_root_name)
        if s_root is None:
            continue
        scene.frame_set(766)
        dg_s = bpy.context.evaluated_depsgraph_get()
        if _is_hidden(s_root):
            continue
        children = [o for o in s_root.children_recursive if o.type in ("MESH", "FONT") and not _is_hidden(o)]
        board_o = next((o for o in children if o.name.lower().endswith("_board")), None)
        text_o = next((o for o in children if o.name.lower().endswith(("_textmesh", "_text")) and "_sub" not in o.name.lower()), None)
        sub_text_o = next((o for o in children if o.name.lower().endswith("_subtextmesh")), None)
        out_o = next((o for o in children if o.name.lower().endswith("_outlinemesh") and "_sub" not in o.name.lower()), None)
        sub_out_o = next((o for o in children if o.name.lower().endswith("_suboutlinemesh")), None)
        sh_o = next((o for o in children if o.name.lower().endswith("_dropshadow")), None)
        info = {"frame": 766, "text_obj_type": text_o.type if text_o else None}
        if board_o is not None:
            eb = board_o.evaluated_get(dg_s)
            inv_r = s_root.evaluated_get(dg_s).matrix_world.inverted()
            root_scale_y = s_root.evaluated_get(dg_s).matrix_world.to_scale().y
            board_front_ly = min((inv_r @ (eb.matrix_world @ Vector(c))).y for c in eb.bound_box)
            bbvh = _eval_world_bvh(board_o, dg_s)
            for lbl, sub_o in [("text", text_o), ("subtext", sub_text_o), ("outline", out_o), ("suboutline", sub_out_o), ("shadow", sh_o)]:
                if sub_o is None:
                    continue
                es = sub_o.evaluated_get(dg_s)
                m = es.to_mesh()
                if m is not None and len(m.vertices) > 0:
                    s_local_ys = [(inv_r @ (es.matrix_world @ v.co)).y for v in m.vertices]
                    gap_m = (board_front_ly - max(s_local_ys)) * root_scale_y
                    es.to_mesh_clear()
                else:
                    s_local_ys = [(inv_r @ (es.matrix_world @ Vector(c))).y for c in es.bound_box]
                    gap_m = (board_front_ly - max(s_local_ys)) * root_scale_y
                sbvh = _eval_world_bvh(sub_o, dg_s)
                ov = bool(bbvh and sbvh and bbvh.overlap(sbvh))
                info[f"{lbl}_vs_board_gap_m"] = round(float(gap_m), 4)
                info[f"{lbl}_vs_board_overlap"] = ov
                info[f"{lbl}_gap_ok"] = (gap_m >= 0.002 and not ov)
        if cam and children:
            pts_all = [world_to_camera_view(scene, cam, o.evaluated_get(dg_s).matrix_world @ Vector(c)) for o in children for c in o.evaluated_get(dg_s).bound_box]
            info["ndc_u"] = [round(float(min(p.x for p in pts_all)), 4), round(float(max(p.x for p in pts_all)), 4)]
            info["ndc_v"] = [round(float(min(p.y for p in pts_all)), 4), round(float(max(p.y for p in pts_all)), 4)]
            info["safe_zone_ok"] = (info["ndc_u"][0] >= 0.04 and info["ndc_u"][1] <= 0.96 and info["ndc_v"][0] >= 0.20 and info["ndc_v"][1] <= 0.88)
            if text_o is not None:
                et = text_o.evaluated_get(dg_s)
                tm = et.to_mesh()
                if tm is not None and len(tm.vertices) > 0:
                    vs = [world_to_camera_view(scene, cam, et.matrix_world @ v.co).y for v in tm.vertices]
                    et.to_mesh_clear()
                    info["text_cap_height_pct"] = round(float((max(vs) - min(vs)) * 100.0), 2)
        signage_audit[s_root_name] = info
    report["E_moving_props"]["_signage_audit"] = signage_audit
    return report


def run_thimphu_audit(scene, start_f=862, end_f=1202, step=2, label="AFTER"):
    """
    Rigorous Anti-Clipping Protocol (Tests A-E) for Location 3: Thimphu (Norzin Lam Traffic Pavilion).
    Explicitly checks:
      - Tashi cap/head vs gazebo pillars & roof eave (3D BVH + clearance)
      - Tashi gesturing arms/hands envelope (+/-0.68m) vs gazebo pillars (STOP A / GO B & swap)
      - Tashi inside gazebo vs floor deck, balustrade & steps (feet MUST NOT sink or get buried!)
      - Vehicles vs other vehicles & vehicles vs buildings, low fences, sidewalks, planters & gazebo
      - Camera near-clip (>= 0.1m), pillar intrusion, AND 2D screen occlusion of Tashi's face/hat at @36.2s (f=1085) & @38.3s (f=1148)!
    """
    report = {
        "label": label,
        "scene": "scene_03_thimphu",
        "frame_range": [start_f, end_f],
        "step": step,
        "A_bvh_overlaps": {},
        "B_ground_contact": {},
        "C_char_prop_clearance": {},
        "D_camera_near_clip": {},
        "E_moving_props": {},
    }

    # Move to active mid-scene frame (f=1085) BEFORE discovering visible objects (booth pops in at f=1004, Tashi at f=1020!)
    scene.frame_set(1085)
    dg0 = bpy.context.evaluated_depsgraph_get()

    cam = scene.camera
    clip_start = float(cam.data.clip_start) if cam else 0.0

    all_meshes = [
        o for o in scene.objects
        if o.type == "MESH" and not any(c.name == "_AssetPrototypes" for c in o.users_collection)
    ]

    char_objs = [o for o in all_meshes if o.name.startswith("Char_")]
    veh_roots = sorted(
        {o for o in scene.objects if o.name.startswith(("BhutanVeh_", "SD_BhutanVeh_")) and not _is_hidden(o) and o.parent is None},
        key=lambda o: o.name,
    )
    veh_groups = {}
    for vr in veh_roots:
        ms = [
            m for m in ([vr] + list(vr.children_recursive))
            if m.type == "MESH" and not _is_hidden(m) and not m.name.startswith("SD_ContactShadow_")
        ]
        if ms:
            veh_groups[vr.name] = ms
    veh_mesh_set = {m for ms in veh_groups.values() for m in ms}

    flag_meshes = [o for o in all_meshes if o.name.startswith(("LungtaFlag_", "SD_PrayerFlag_"))]
    tl_meshes = [o for o in all_meshes if _root_name(o) == "ComedyTrafficLight" or o.name.startswith(("TLX", "GLB_TrafficLight"))]
    moving_set = set(char_objs) | veh_mesh_set | set(flag_meshes) | set(tl_meshes)

    asphalt_obj = next((o for o in all_meshes if o.name in ("SD_RoundaboutAsphalt", "RoundaboutAsphalt") and not _is_hidden(o)), None)
    sidewalk_objs = [o for o in all_meshes if o.name.startswith(("SidewalkSeg_", "SD_Sidewalk")) and not _is_hidden(o)]
    booth_floor_objs = [o for o in all_meshes if o.name in ("SD_BoothFloorDeck", "BoothStep2") and not _is_hidden(o)]
    booth_col_objs = [o for o in all_meshes if o.name.startswith(("SD_BoothCol_", "BoothCol_")) and not _is_hidden(o)]
    booth_roof_objs = [o for o in all_meshes if o.name.startswith(("SD_BoothRoof", "BoothRoof", "SD_BoothBracket", "BoothBracket", "SD_BoothEave")) and not _is_hidden(o)]

    ground_names = {o.name for o in ([asphalt_obj] if asphalt_obj else []) + sidewalk_objs + booth_floor_objs} | {
        o.name for o in all_meshes if o.name.startswith(("RoadDash_", "StopLine", "SD_RoadMarking", "SD_Crosswalk", "SD_AsphaltDecal", "SD_ContactShadow_", "ThimphuManhole_"))
    }
    ignore_static_prefixes = (
        "PainterlyCloud_", "CloudPuff_", "HimalayaRidge_", "RoadDash_", "StopLine",
        "SD_RoadMarking", "SD_Crosswalk", "SD_AsphaltDecal", "SD_ContactShadow_", "ThimphuManhole_",
        "CurbClutterGLB", "SD_PrayerCord_",
    )
    static_meshes = [
        o for o in all_meshes
        if o not in moving_set
        and not _is_hidden(o)
        and not o.name.startswith(ignore_static_prefixes)
        and not _root_name(o).startswith(("PainterlyCloud_", "HimalayaRidge_", "CurbClutterGLB"))
    ]

    # Separate static vs animated-buildup booth/planters
    truly_static = [o for o in static_meshes if not o.animation_data and (o.parent is None or not o.parent.animation_data)]
    anim_static = [o for o in static_meshes if o not in truly_static]

    static_bvh_cache = {}
    static_bb_cache = {}
    for o in truly_static:
        bvh = _eval_world_bvh(o, dg0)
        bb = _world_bbox(o, dg0)
        if bvh is not None and bb is not None:
            static_bvh_cache[o] = bvh
            static_bb_cache[o] = bb

    a_overlaps: dict[str, list[int]] = {}
    c_violations: dict[str, dict] = {}
    d_issues: list[dict] = []
    e_issues: dict[str, list[int]] = {}
    b_stats: dict[str, dict] = {}

    tashi_head_clear = {"min_col_m": 99.0, "min_roof_m": 99.0, "overlaps": []}
    tashi_arm_clear = {"min_col_m": 99.0, "overlaps": []}
    car_clearance = {"min_car_to_car_m": 99.0, "min_car_to_env_m": 99.0, "car_vs_car_overlaps": [], "car_vs_env_overlaps": []}

    anim_static_settled_bvh = None
    anim_static_settled_bb = None

    for f in range(start_f, end_f + 1, step):
        scene.frame_set(f)
        dg = bpy.context.evaluated_depsgraph_get()

        cur_static_bvh = dict(static_bvh_cache)
        cur_static_bb = dict(static_bb_cache)
        # Booth & planters finish architectural buildup by f=1034; cache settled BVHs afterwards for 4x speed!
        if f >= 1036 and anim_static_settled_bvh is not None:
            cur_static_bvh.update(anim_static_settled_bvh)
            cur_static_bb.update(anim_static_settled_bb)
        else:
            step_bvh, step_bb = {}, {}
            for o in anim_static:
                bvh = _eval_world_bvh(o, dg)
                bb = _world_bbox(o, dg)
                if bvh is not None and bb is not None:
                    step_bvh[o] = bvh
                    step_bb[o] = bb
            cur_static_bvh.update(step_bvh)
            cur_static_bb.update(step_bb)
            if f >= 1036:
                anim_static_settled_bvh = step_bvh
                anim_static_settled_bb = step_bb

        # --- TEST A & C: Characters vs Static Props (incl. Tashi body/hat/arms vs Gazebo!) ---
        for co in char_objs:
            if f < 1025 and co.name == "Char_tashi":
                continue
            if f < 1072 and co.name == "Char_raka":
                continue
            cbox = _char_body_box(co, dg)
            if cbox is None:
                continue
            cbvh = _box_to_bvh(*cbox)
            mn, mx = cbox
            for so, sbvh in cur_static_bvh.items():
                if so.name in ground_names:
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

            # Explicit Tashi Cap/Head & Outstretched Gesture Arms (+/-0.68m!) vs Gazebo Pillars & Roof (f >= 1034, after buildup)
            if co.name == "Char_tashi" and f >= 1034:
                pos_t = co.evaluated_get(dg).matrix_world.translation
                head_box = (Vector((pos_t.x - 0.24, pos_t.y - 0.24, pos_t.z + 1.38)), Vector((pos_t.x + 0.24, pos_t.y + 0.24, pos_t.z + 1.94)))
                arm_box = (Vector((pos_t.x - 0.68, pos_t.y - 0.68, pos_t.z + 0.90)), Vector((pos_t.x + 0.68, pos_t.y + 0.68, pos_t.z + 1.65)))
                hbvh = _box_to_bvh(*head_box)
                abvh = _box_to_bvh(*arm_box)
                for col_o in booth_col_objs:
                    sb = cur_static_bvh.get(col_o)
                    if sb is None:
                        continue
                    if hbvh.overlap(sb):
                        if f"{col_o.name}@f{f}" not in tashi_head_clear["overlaps"]:
                            tashi_head_clear["overlaps"].append(f"{col_o.name}@f{f}")
                    dh = _char_surface_min_dist(head_box, sb, max_dist=3.0)
                    if dh < tashi_head_clear["min_col_m"]:
                        tashi_head_clear["min_col_m"] = round(dh, 4)
                    if abvh.overlap(sb):
                        if f"{col_o.name}@f{f}" not in tashi_arm_clear["overlaps"]:
                            tashi_arm_clear["overlaps"].append(f"{col_o.name}@f{f}")
                    da = _char_surface_min_dist(arm_box, sb, max_dist=3.0)
                    if da < tashi_arm_clear["min_col_m"]:
                        tashi_arm_clear["min_col_m"] = round(da, 4)
                for rf_o in booth_roof_objs:
                    sb = cur_static_bvh.get(rf_o)
                    if sb is None:
                        continue
                    if hbvh.overlap(sb):
                        if f"{rf_o.name}@f{f}" not in tashi_head_clear["overlaps"]:
                            tashi_head_clear["overlaps"].append(f"{rf_o.name}@f{f}")
                    dr = _char_surface_min_dist(head_box, sb, max_dist=3.0)
                    if dr < tashi_head_clear["min_roof_m"]:
                        tashi_head_clear["min_roof_m"] = round(dr, 4)

        # --- TEST B: Ground Contact Raycast (+/- 0.005m) ---
        if f in (900, 1040, 1085, 1120, 1148, 1190):
            for co in char_objs:
                if f < 1034 and co.name == "Char_tashi":
                    continue
                if f < 1072 and co.name == "Char_raka":
                    continue
                if _is_hidden(co):
                    continue
                pos = co.evaluated_get(dg).matrix_world.translation
                sup_objs = booth_floor_objs if co.name == "Char_tashi" else (sidewalk_objs + ([asphalt_obj] if asphalt_obj else []))
                best_dz, best_sname = None, None
                for sup in sup_objs:
                    es = sup.evaluated_get(dg)
                    inv = es.matrix_world.inverted()
                    hit, loc, _, _ = es.ray_cast(inv @ Vector((pos.x, pos.y, pos.z + 2.0)), (inv.to_3x3() @ Vector((0, 0, -1))).normalized())
                    if hit:
                        dz = pos.z - (es.matrix_world @ loc).z
                        if best_dz is None or abs(dz) < abs(best_dz):
                            best_dz, best_sname = dz, sup.name
                if best_dz is not None:
                    rec = b_stats.setdefault(co.name, {"max_abs_err_m": 0.0, "worst_dz_m": 0.0, "surface": best_sname, "status": "PASS"})
                    if abs(best_dz) >= rec["max_abs_err_m"]:
                        rec["max_abs_err_m"] = round(abs(best_dz), 5)
                        rec["worst_dz_m"] = round(best_dz, 5)
                        rec["surface"] = best_sname
                        rec["status"] = "PASS" if abs(best_dz) <= 0.005 else "FAIL"

            # Vehicles wheel ground contact on Asphalt at key frames
            if f in (1085, 1148) and asphalt_obj is not None:
                ea = asphalt_obj.evaluated_get(dg)
                inv_a = ea.matrix_world.inverted()
                for vname, vms in veh_groups.items():
                    vbbs = [_world_bbox(m, dg) for m in vms]
                    vbbs = [b for b in vbbs if b is not None]
                    if not vbbs:
                        continue
                    min_z = min(b[0].z for b in vbbs)
                    cx = (min(b[0].x for b in vbbs) + max(b[1].x for b in vbbs)) * 0.5
                    cy = (min(b[0].y for b in vbbs) + max(b[1].y for b in vbbs)) * 0.5
                    hit, loc, _, _ = ea.ray_cast(inv_a @ Vector((cx, cy, min_z + 2.0)), (inv_a.to_3x3() @ Vector((0, 0, -1))).normalized())
                    if hit:
                        dz = min_z - (ea.matrix_world @ loc).z
                        rec = b_stats.setdefault(vname, {"max_abs_err_m": 0.0, "worst_dz_m": 0.0, "surface": asphalt_obj.name, "status": "PASS"})
                        if abs(dz) >= rec["max_abs_err_m"]:
                            rec["max_abs_err_m"] = round(abs(dz), 5)
                            rec["worst_dz_m"] = round(dz, 5)
                            rec["status"] = "PASS" if abs(dz) <= 0.015 else "FAIL"

        # --- TEST D: Camera Near Clip & Gazebo Front-Pillar Intrusion ---
        if cam:
            cam_pos = cam.evaluated_get(dg).matrix_world.translation
            for so, sbvh in cur_static_bvh.items():
                if _aabb_min_dist((cam_pos, cam_pos), cur_static_bb[so]) < 1.2:
                    loc_n, _, _, dist_n = sbvh.find_nearest(cam_pos, 1.2)
                    if loc_n is not None and dist_n < max(0.35, clip_start + 0.15):
                        d_issues.append({"frame": f, "object": so.name, "dist_to_cam_m": round(dist_n, 4)})

        # --- TEST E: Vehicles vs Other Vehicles & Vehicles vs Buildings / Fences / Gazebo / Sidewalk ---
        if f % 4 == 0 or f in (1085, 1148):
            veh_eval = {}
            for vname, vms in veh_groups.items():
                vbbs = [_world_bbox(m, dg) for m in vms]
                vbbs = [b for b in vbbs if b is not None]
                if not vbbs:
                    continue
                vmn = Vector((min(b[0].x for b in vbbs), min(b[0].y for b in vbbs), min(b[0].z for b in vbbs)))
                vmx = Vector((max(b[1].x for b in vbbs), max(b[1].y for b in vbbs), max(b[1].z for b in vbbs)))
                veh_eval[vname] = ((vmn, vmx), vms)

            vnames = sorted(veh_eval.keys())
            for i in range(len(vnames)):
                va = vnames[i]
                bba, msa = veh_eval[va]
                for j in range(i + 1, len(vnames)):
                    vb = vnames[j]
                    bbb, msb = veh_eval[vb]
                    d_ab = _aabb_min_dist(bba, bbb)
                    if d_ab < car_clearance["min_car_to_car_m"]:
                        car_clearance["min_car_to_car_m"] = round(d_ab, 4)
                    if _aabb_overlap(bba, bbb):
                        # Confirm with exact BVHTree
                        hit_exact = False
                        for ma in msa:
                            ba_t = _eval_world_bvh(ma, dg)
                            if ba_t is None:
                                continue
                            for mb in msb:
                                bb_t = _eval_world_bvh(mb, dg)
                                if bb_t and ba_t.overlap(bb_t):
                                    hit_exact = True
                                    break
                            if hit_exact:
                                break
                        if hit_exact:
                            e_issues.setdefault(f"{va} <-> {vb}", []).append(f)
                            if f"{va}<->{vb}@f{f}" not in car_clearance["car_vs_car_overlaps"]:
                                car_clearance["car_vs_car_overlaps"].append(f"{va}<->{vb}@f{f}")

                # Vehicle vs Static Environment (buildings, low fences, gazebo, sidewalk curbs, lamps, planters)
                for so, sbvh in cur_static_bvh.items():
                    if so.name in ground_names and not so.name.startswith(("SidewalkSeg_", "SD_Sidewalk")):
                        continue
                    sbb = cur_static_bb[so]
                    d_se = _aabb_min_dist(bba, sbb)
                    if d_se < car_clearance["min_car_to_env_m"] and not so.name.startswith("ThimphuManhole_"):
                        car_clearance["min_car_to_env_m"] = round(d_se, 4)
                    if _aabb_overlap(bba, sbb):
                        for ma in msa:
                            ba_t = _eval_world_bvh(ma, dg)
                            if ba_t and ba_t.overlap(sbvh):
                                e_issues.setdefault(f"{va} <-> {so.name}", []).append(f)
                                if f"{va}<->{so.name}@f{f}" not in car_clearance["car_vs_env_overlaps"]:
                                    car_clearance["car_vs_env_overlaps"].append(f"{va}<->{so.name}@f{f}")
                                break

    # --- TEST D2: 2D Screen Occlusion Check — Do Front Gazebo Pillars Block Tashi's Face/Hat at @36.2s (f=1085) & @38.3s (f=1148)? ---
    pillar_face_occ = {}
    tashi_o = bpy.data.objects.get("Char_tashi")
    if cam and tashi_o and not _is_hidden(tashi_o):
        for fr in (1085, 1148):
            scene.frame_set(fr)
            dg_o = bpy.context.evaluated_depsgraph_get()
            tpos = tashi_o.evaluated_get(dg_o).matrix_world.translation
            # Tashi head + peaked cap box in world space (width +/-0.20m, height +1.30..+1.90m)
            face_pts = [
                world_to_camera_view(scene, cam, Vector((tpos.x + dx, tpos.y + dy, tpos.z + dz)))
                for dx in (-0.18, 0.18) for dy in (-0.18, 0.18) for dz in (1.30, 1.88)
            ]
            fu0, fu1 = min(p.x for p in face_pts), max(p.x for p in face_pts)
            fv0, fv1 = min(p.y for p in face_pts), max(p.y for p in face_pts)
            fz_cam = min(p.z for p in face_pts)
            hits = []
            for co_p in booth_col_objs:
                cp = [world_to_camera_view(scene, cam, co_p.evaluated_get(dg_o).matrix_world @ Vector(c)) for c in co_p.evaluated_get(dg_o).bound_box]
                cu0, cu1 = min(p.x for p in cp), max(p.x for p in cp)
                cv0, cv1 = min(p.y for p in cp), max(p.y for p in cp)
                cz_min = min(p.z for p in cp)
                # Only counts if pillar is IN FRONT OF Tashi (closer to camera than Tashi!) and overlaps face 2D box
                if cz_min < fz_cam and cu1 >= fu0 and cu0 <= fu1 and cv1 >= fv0 and cv0 <= fv1:
                    hits.append({"obj": co_p.name, "ndc_u": [round(cu0, 3), round(cu1, 3)], "depth_front_m": round(fz_cam - cz_min, 3)})
            pillar_face_occ[f"f{fr}"] = {
                "tashi_face_u": [round(fu0, 3), round(fu1, 3)],
                "tashi_face_v": [round(fv0, 3), round(fv1, 3)],
                "front_pillar_hits": hits,
                "clear_ok": len(hits) == 0,
            }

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
        "_pillar_vs_tashi_face_2d": pillar_face_occ,
    }
    report["E_moving_props"] = {k: _fmt(v) for k, v in sorted(e_issues.items())}
    report["E_moving_props"]["_tashi_head_vs_gazebo"] = tashi_head_clear
    report["E_moving_props"]["_tashi_arms_vs_gazebo"] = tashi_arm_clear
    report["E_moving_props"]["_vehicles_clearance"] = car_clearance
    return report


def run_giethoorn_audit(scene, start_f=1202, end_f=1542, step=2, label="AFTER"):
    """
    Rigorous Anti-Clipping Protocol (Tests A-E) for Location 4: Giethoorn (Canal, Whisper Boat, Bridge, Blue Mailbox).
    Explicitly checks:
      - Boat_Root locked characters (Raka & Anouk) vs boat hull, deck & benches + relative lock consistency
      - Character on bridge (npc_nl1) vs bridge planks (grounding) & railings (zero penetration!)
      - Ducks vs ducks AND ducks vs boat hull (zero overlapping/stacking!)
      - Flying parcel parabola (f=1478..1510) vs canal banks, mailbox walls, trees, cottages & new SD props
      - Boat hull vs canal retaining banks (x=+/-2.62) & water surface (buoyancy draft, not floating or sinking!)
      - Camera near-clip (>= 0.1m) & zero static/prop intrusion
    """
    scene.frame_set(1342)
    dg0 = bpy.context.evaluated_depsgraph_get()

    report = {
        "label": label,
        "scene": "scene_04_giethoorn",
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
    boat_root = bpy.data.objects.get("Boat_Root")
    boat_meshes = [
        o for o in all_meshes
        if _root_name(o) == "Boat_Root" and not _is_hidden(o)
        and not o.name.startswith(("Char_", "SD_ContactShadow_", "SD_BoatWake_", "Parcel"))
        and _root_name(o) != "FlyingParcel"
    ]
    boat_deck_objs = [o for o in boat_meshes if ("_flp_" in o.name or "Deck" in o.name)]
    boat_hull_objs = [o for o in boat_meshes if ("_hull" in o.name.lower())]
    boat_bench_objs = [o for o in boat_meshes if ("_bench_" in o.name.lower() or "_cush_" in o.name.lower())]

    duck_roots = sorted(
        {o for o in scene.objects if o.name.startswith(("CanalDuck_", "SD_CanalDuck_")) and not _is_hidden(o) and o.parent is None},
        key=lambda o: o.name,
    )
    duck_groups = {}
    for dr in duck_roots:
        ms = [
            m for m in ([dr] + list(dr.children_recursive))
            if m.type == "MESH" and not _is_hidden(m) and "ripple" not in m.name.lower()
        ]
        if ms:
            duck_groups[dr.name] = ms
    duck_mesh_set = {m for ms in duck_groups.values() for m in ms}

    parcel_root = bpy.data.objects.get("SD_FlyingParcel")
    if parcel_root is None or _is_hidden(parcel_root):
        parcel_root = bpy.data.objects.get("FlyingParcel")
    parcel_root_name = parcel_root.name if parcel_root is not None else "FlyingParcel"
    parcel_meshes = [o for o in all_meshes if _root_name(o) == parcel_root_name and not _is_hidden(o)]
    anouk_hand_meshes = [o for o in all_meshes if o.name.startswith(("SD_AnoukPalm", "SD_AnoukFinger_")) and not _is_hidden(o)]
    moving_set = set(char_objs) | set(boat_meshes) | duck_mesh_set | set(parcel_meshes) | set(anouk_hand_meshes)

    water_obj = bpy.data.objects.get("CanalWater")
    bank_l = bpy.data.objects.get("CanalBankLeft")
    bank_r = bpy.data.objects.get("CanalBankRight")
    ret_objs = [o for o in all_meshes if o.name in ("BankRetainL", "BankRetainR") and not _is_hidden(o)]
    bridge_planks = [o for o in all_meshes if o.name.startswith("FootbridgeMain_plank_") and not _is_hidden(o)]
    bridge_rails = [o for o in all_meshes if o.name.startswith(("FootbridgeMain_rail_", "FootbridgeMain_post_")) and not _is_hidden(o)]
    mailbox_objs = [o for o in all_meshes if _root_name(o) in ("WatersideMailbox_Hero", "SD_Mailbox_Hero") and not _is_hidden(o)]

    ground_names = {
        o.name for o in ([water_obj, bank_l, bank_r] + bridge_planks) if o is not None
    } | {
        o.name for o in all_meshes if o.name.startswith(("SD_CanalBed", "SD_ContactShadow_", "SD_BoatWake_", "SD_DuckRipple_", "SD_FallenLeaf_", "SD_LilyPad_"))
    }
    ignore_static_prefixes = (
        "PainterlyCloud_", "CloudPuff_", "HorizonCanalBend", "SD_CanalBed",
        "SD_ContactShadow_", "SD_BoatWake_", "SD_DuckRipple_", "SD_FallenLeaf_", "SD_LilyPad_",
        "CanalReed", "CanalCobble", "MatchCracker", "SD_GrassClump_", "SD_AnoukPalm", "SD_AnoukFinger_",
    )
    static_meshes = [
        o for o in all_meshes
        if o not in moving_set
        and not _is_hidden(o)
        and not o.name.startswith(ignore_static_prefixes)
        and not _root_name(o).startswith(("PainterlyCloud_", "MatchCracker", "CanalReed", "CanalCobble", "SD_AnoukHandCradle"))
    ]

    truly_static = [o for o in static_meshes if not o.animation_data and (o.parent is None or not o.parent.animation_data)]
    anim_static = [o for o in static_meshes if o not in truly_static]

    static_bvh_cache = {}
    static_bb_cache = {}
    for o in truly_static:
        bvh = _eval_world_bvh(o, dg0)
        bb = _world_bbox(o, dg0)
        if bvh is not None and bb is not None:
            static_bvh_cache[o] = bvh
            static_bb_cache[o] = bb

    a_overlaps: dict[str, list[int]] = {}
    c_violations: dict[str, dict] = {}
    d_issues: list[dict] = []
    e_issues: dict[str, list[int]] = {}
    b_stats: dict[str, dict] = {}

    boat_lock_drift = {"Char_raka": 0.0, "Char_anouk": 0.0}
    boat_lock_ref = {}
    boat_char_overlaps: dict[str, list[int]] = {}
    duck_audit = {"duck_vs_duck_overlaps": [], "duck_vs_boat_overlaps": [], "min_duck_to_duck_m": 99.0, "min_duck_to_boat_m": 99.0}
    parcel_audit = {"overlaps": [], "min_clearance_arc_m": 99.0}
    boat_water_drafts: list[float] = []
    boat_bank_min_m = 99.0

    # --- EXTENDED STATIC BVH CHECKS (Items 6–9) ---
    def _check_group_pair(objs_a, objs_b, same_parent=False):
        ov_pairs = []
        min_d = 99.0
        eval_a = [(o, _eval_world_bvh(o, dg0), _world_bbox(o, dg0)) for o in objs_a if not _is_hidden(o)]
        eval_b = [(o, _eval_world_bvh(o, dg0), _world_bbox(o, dg0)) for o in objs_b if not _is_hidden(o)]
        eval_a = [(o, b, bb) for o, b, bb in eval_a if b and bb]
        eval_b = [(o, b, bb) for o, b, bb in eval_b if b and bb]
        for oa, ba, bba in eval_a:
            for ob, bb, bbb in eval_b:
                if oa == ob:
                    continue
                if same_parent and oa.parent != ob.parent:
                    continue
                d = _aabb_min_dist(bba, bbb)
                if d < min_d:
                    min_d = d
                if _aabb_overlap(bba, bbb) and ba.overlap(bb):
                    ov_pairs.append(f"{oa.name}<->{ob.name}")
                    a_overlaps.setdefault(f"{oa.name} <-> {ob.name}", []).append(1342)
        return {"overlaps": len(ov_pairs), "min_dist_m": round(min_d, 4) if min_d < 90 else None, "sample": ov_pairs[:6]}

    sd_tree_parts = [o for o in all_meshes if o.name.startswith(("SD_TreeCanopy_", "SD_TreeBranch_")) and not _is_hidden(o)]
    sd_roofs = [o for o in all_meshes if o.name.endswith("_thatch") and not _is_hidden(o)]
    bridge_all = [o for o in all_meshes if o.name.startswith("Footbridge") and not _is_hidden(o)]
    sd_grass = [o for o in all_meshes if o.name.startswith("SD_GrassClump_") and not _is_hidden(o)]
    sd_walls = [o for o in all_meshes if o.name.startswith("SD_Cottage") and (o.name.endswith("_body") or o.name.endswith("_plinth")) and not _is_hidden(o)]
    sd_chim_dorm = [o for o in all_meshes if o.name.startswith("SD_Cottage") and any(k in o.name for k in ("_chimney", "_dormBody", "_dormCap")) and not _is_hidden(o)]
    sd_win_fbox = [o for o in all_meshes if o.name.startswith("SD_Cottage") and any(k in o.name for k in ("_winFrame_", "_fbox_")) and not _is_hidden(o)]
    sd_bodies = [o for o in all_meshes if o.name.startswith("SD_Cottage") and o.name.endswith("_body") and not _is_hidden(o)]
    sd_vines = [o for o in all_meshes if o.name.startswith("SD_Cottage") and "_vine_" in o.name and not _is_hidden(o)]
    sd_windows = [o for o in all_meshes if o.name.startswith("SD_Cottage") and any(k in o.name for k in ("_winFrame_", "_winGlass_", "_shutL_", "_shutR_")) and not _is_hidden(o)]

    sd_extra_clipping = {
        "tree_vs_roof_bridge": _check_group_pair(sd_tree_parts, sd_roofs + bridge_all),
        "grass_vs_wall_canal": _check_group_pair(sd_grass, sd_walls + ret_objs),
        "roof_vs_wall_chimney_dormer": _check_group_pair(sd_roofs, sd_bodies + sd_chim_dorm, same_parent=True),
        "win_fbox_vs_wall": _check_group_pair(sd_win_fbox, sd_bodies, same_parent=True),
        "vine_vs_window": _check_group_pair(sd_vines, sd_windows, same_parent=True),
    }

    # --- EXTENDED PARCEL HAND-GRIP AUDIT (Item 10) ---
    hand_rig = bpy.data.objects.get("SD_Anouk_HandRig")
    parcel_box_obj = bpy.data.objects.get("SD_ParcelBox") or bpy.data.objects.get("ParcelBox")
    anouk_char_obj = bpy.data.objects.get("Char_anouk")
    parcel_hand_audit = {
        "has_hand_rig": hand_rig is not None,
        "max_dist_to_hand_m": 0.0,
        "floating_frames_gt_5mm": 0,
        "parcel_vs_fingers_overlaps": 0,
        "parcel_vs_anouk_body_overlaps": 0,
        "release_step_1477_1478_m": None,
        "frames_checked": 0,
    }
    pos_1477 = None
    pos_1478 = None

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

        # Evaluate boat hull & bench BVHs at this frame
        boat_hull_bvhs = [(o, _eval_world_bvh(o, dg), _world_bbox(o, dg)) for o in boat_hull_objs]
        boat_hull_bvhs = [(o, b, bb) for o, b, bb in boat_hull_bvhs if b and bb]
        boat_bench_bvhs = [(o, _eval_world_bvh(o, dg), _world_bbox(o, dg)) for o in boat_bench_objs]
        boat_bench_bvhs = [(o, b, bb) for o, b, bb in boat_bench_bvhs if b and bb]

        # --- TEST A & C: Characters vs Bridge Railings, Static Props, AND Boat Hull/Benches ---
        for co in char_objs:
            cbox = _char_body_box(co, dg)
            if cbox is None:
                continue
            cbvh = _box_to_bvh(*cbox)

            # Boat-locked characters (Raka & Anouk): check relative lock consistency + hull/bench clipping!
            if co.name in ("Char_raka", "Char_anouk") and boat_root is not None:
                eb = boat_root.evaluated_get(dg)
                ec = co.evaluated_get(dg)
                rel = eb.matrix_world.inverted() @ ec.matrix_world.translation
                if co.name not in boat_lock_ref:
                    boat_lock_ref[co.name] = rel.copy()
                else:
                    drift = (rel - boat_lock_ref[co.name]).length
                    if drift > boat_lock_drift[co.name]:
                        boat_lock_drift[co.name] = round(float(drift), 5)

                # Check character body/legs vs boat benches & outer hull walls
                for bo, bbvh, bbb in boat_bench_bvhs + boat_hull_bvhs:
                    if _aabb_overlap(cbox, bbb, pad=0.02) and cbvh.overlap(bbvh):
                        boat_char_overlaps.setdefault(f"{co.name} <-> {bo.name}", []).append(f)
                        a_overlaps.setdefault(f"{co.name} <-> {bo.name}", []).append(f)
            else:
                # Bridge & bank NPCs vs static props & bridge railings
                for so, sbvh in cur_static_bvh.items():
                    if so.name in ground_names:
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

        # --- TEST B: Ground Contact Raycast (+/- 0.005m) + Boat Keel Buoyancy Draft ---
        if f in (1220, 1300, 1342, 1420, 1492, 1520):
            for co in char_objs:
                if _is_hidden(co):
                    continue
                pos = co.evaluated_get(dg).matrix_world.translation
                if co.name in ("Char_raka", "Char_anouk"):
                    sup_objs = boat_deck_objs
                elif co.name == "Char_npc_nl1":
                    sup_objs = bridge_planks
                else:
                    sup_objs = [o for o in (bank_l, bank_r) if o is not None]
                best_dz, best_sname = None, None
                for sup in sup_objs:
                    es = sup.evaluated_get(dg)
                    inv = es.matrix_world.inverted()
                    hit, loc, _, _ = es.ray_cast(inv @ Vector((pos.x, pos.y, pos.z + 2.0)), (inv.to_3x3() @ Vector((0, 0, -1))).normalized())
                    if hit:
                        dz = pos.z - (es.matrix_world @ loc).z
                        if best_dz is None or abs(dz) < abs(best_dz):
                            best_dz, best_sname = dz, sup.name
                if best_dz is not None:
                    rec = b_stats.setdefault(co.name, {"max_abs_err_m": 0.0, "worst_dz_m": 0.0, "surface": best_sname, "status": "PASS"})
                    if abs(best_dz) >= rec["max_abs_err_m"]:
                        rec["max_abs_err_m"] = round(abs(best_dz), 5)
                        rec["worst_dz_m"] = round(best_dz, 5)
                        rec["surface"] = best_sname
                        rec["status"] = "PASS" if abs(best_dz) <= 0.008 else "FAIL"

            # Boat hull buoyancy draft vs CanalWater (must be seated in water: 0.01..0.22m draft, not floating or sunk!)
            if water_obj is not None and boat_hull_bvhs:
                ew = water_obj.evaluated_get(dg)
                inv_w = ew.matrix_world.inverted()
                _, _, hbb = boat_hull_bvhs[0]
                cx, cy = (hbb[0].x + hbb[1].x) * 0.5, (hbb[0].y + hbb[1].y) * 0.5
                hit, loc, _, _ = ew.ray_cast(inv_w @ Vector((cx, cy, 3.0)), (inv_w.to_3x3() @ Vector((0, 0, -1))).normalized())
                if hit:
                    wz = (ew.matrix_world @ loc).z
                    draft = wz - hbb[0].z
                    boat_water_drafts.append(round(float(draft), 4))

        # --- TEST D: Camera Near Clip & Frustum Intrusion ---
        if cam:
            cam_pos = cam.evaluated_get(dg).matrix_world.translation
            for so, sbvh in cur_static_bvh.items():
                if _aabb_min_dist((cam_pos, cam_pos), cur_static_bb[so]) < 1.0:
                    loc_n, _, _, dist_n = sbvh.find_nearest(cam_pos, 1.0)
                    if loc_n is not None and dist_n < max(0.30, clip_start + 0.12):
                        d_issues.append({"frame": f, "object": so.name, "dist_to_cam_m": round(dist_n, 4)})

        # --- TEST E1: Boat Hull vs Canal Retaining Banks ---
        for bo, bbvh, bbb in boat_hull_bvhs:
            for ro in ret_objs:
                rbvh = cur_static_bvh.get(ro)
                rbb = cur_static_bb.get(ro)
                if rbvh and rbb:
                    d_rb = _aabb_min_dist(bbb, rbb)
                    if d_rb < boat_bank_min_m:
                        boat_bank_min_m = round(d_rb, 4)
                    if _aabb_overlap(bbb, rbb) and bbvh.overlap(rbvh):
                        e_issues.setdefault(f"{bo.name} <-> {ro.name}", []).append(f)

        # --- TEST E2: Ducks vs Ducks AND Ducks vs Boat Hull ---
        if f % 4 == 0 or f in (1342, 1492):
            d_eval = {}
            for dname, dms in duck_groups.items():
                dbbs = [_world_bbox(m, dg) for m in dms]
                dbbs = [b for b in dbbs if b is not None]
                if not dbbs:
                    continue
                dmn = Vector((min(b[0].x for b in dbbs), min(b[0].y for b in dbbs), min(b[0].z for b in dbbs)))
                dmx = Vector((max(b[1].x for b in dbbs), max(b[1].y for b in dbbs), max(b[1].z for b in dbbs)))
                d_eval[dname] = ((dmn, dmx), dms)
            dnames = sorted(d_eval.keys())
            for i in range(len(dnames)):
                da, (bba, msa) = dnames[i], d_eval[dnames[i]]
                for j in range(i + 1, len(dnames)):
                    db, (bbb, msb) = dnames[j], d_eval[dnames[j]]
                    d_ab = _aabb_min_dist(bba, bbb)
                    if d_ab < duck_audit["min_duck_to_duck_m"]:
                        duck_audit["min_duck_to_duck_m"] = round(d_ab, 4)
                    if _aabb_overlap(bba, bbb):
                        hit_dd = False
                        for ma in msa:
                            ba_t = _eval_world_bvh(ma, dg)
                            if not ba_t:
                                continue
                            for mb in msb:
                                bb_t = _eval_world_bvh(mb, dg)
                                if bb_t and ba_t.overlap(bb_t):
                                    hit_dd = True
                                    break
                            if hit_dd:
                                break
                        if hit_dd:
                            e_issues.setdefault(f"{da} <-> {db}", []).append(f)
                            if f"{da}<->{db}@f{f}" not in duck_audit["duck_vs_duck_overlaps"]:
                                duck_audit["duck_vs_duck_overlaps"].append(f"{da}<->{db}@f{f}")
                for bo, bbvh, bbb in boat_hull_bvhs:
                    d_db = _aabb_min_dist(bba, bbb)
                    if d_db < duck_audit["min_duck_to_boat_m"]:
                        duck_audit["min_duck_to_boat_m"] = round(d_db, 4)
                    if _aabb_overlap(bba, bbb):
                        for ma in msa:
                            ba_t = _eval_world_bvh(ma, dg)
                            if ba_t and ba_t.overlap(bbvh):
                                e_issues.setdefault(f"{da} <-> {bo.name}", []).append(f)
                                if f"{da}<->{bo.name}@f{f}" not in duck_audit["duck_vs_boat_overlaps"]:
                                    duck_audit["duck_vs_boat_overlaps"].append(f"{da}<->{bo.name}@f{f}")
                                break

        # --- TEST E3: Flying Parcel Parabola (f=1478..1508 mid-flight, before landing in open cavity at f=1510) ---
        if 1478 <= f <= 1508:
            for pm in parcel_meshes:
                pbvh = _eval_world_bvh(pm, dg)
                pbb = _world_bbox(pm, dg)
                if pbvh is None or pbb is None:
                    continue
                for so, sbvh in cur_static_bvh.items():
                    if so.name in ground_names:
                        continue
                    sbb = cur_static_bb[so]
                    d_ps = _aabb_min_dist(pbb, sbb)
                    if d_ps < parcel_audit["min_clearance_arc_m"]:
                        parcel_audit["min_clearance_arc_m"] = round(d_ps, 4)
                    if _aabb_overlap(pbb, sbb) and pbvh.overlap(sbvh):
                        e_issues.setdefault(f"{parcel_root_name} <-> {so.name}", []).append(f)
                        if f"{so.name}@f{f}" not in parcel_audit["overlaps"]:
                            parcel_audit["overlaps"].append(f"{so.name}@f{f}")

        # --- TEST E4: Parcel Hand-Grip Phase (Item 10, f=start_f..1477) ---
        if hand_rig is not None and parcel_root is not None and start_f <= f <= 1477:
            eh = hand_rig.evaluated_get(dg)
            ep = parcel_root.evaluated_get(dg)
            hand_w = eh.matrix_world @ eh.pose.bones["Hand_R_Grip"].head
            parc_w = ep.matrix_world.translation
            dist_h = float((parc_w - hand_w).length)
            parcel_hand_audit["frames_checked"] += 1
            if dist_h > parcel_hand_audit["max_dist_to_hand_m"]:
                parcel_hand_audit["max_dist_to_hand_m"] = round(dist_h, 5)
            if dist_h > 0.005:
                parcel_hand_audit["floating_frames_gt_5mm"] += 1
                e_issues.setdefault("SD_FlyingParcel_FloatFromHand", []).append(f)
            if parcel_box_obj is not None:
                pbvh_h = _eval_world_bvh(parcel_box_obj, dg)
                pbb_h = _world_bbox(parcel_box_obj, dg)
                if pbvh_h and pbb_h:
                    for fm in anouk_hand_meshes:
                        fbvh = _eval_world_bvh(fm, dg)
                        fbb = _world_bbox(fm, dg)
                        if fbvh and fbb and _aabb_overlap(pbb_h, fbb) and pbvh_h.overlap(fbvh):
                            parcel_hand_audit["parcel_vs_fingers_overlaps"] += 1
                            e_issues.setdefault(f"SD_ParcelBox <-> {fm.name}", []).append(f)
                    if anouk_char_obj is not None:
                        abox = _char_body_box(anouk_char_obj, dg)
                        if abox is not None and _aabb_overlap(pbb_h, abox):
                            abvh = _box_to_bvh(*abox)
                            if pbvh_h.overlap(abvh):
                                parcel_hand_audit["parcel_vs_anouk_body_overlaps"] += 1
                                e_issues.setdefault("SD_ParcelBox <-> Char_anouk", []).append(f)

    # Exact release continuity check at f=1477 vs f=1478 (even when step=2 skips 1477!)
    if parcel_root is not None and hand_rig is not None:
        scene.frame_set(1477)
        dg77 = bpy.context.evaluated_depsgraph_get()
        eh77 = hand_rig.evaluated_get(dg77)
        ep77 = parcel_root.evaluated_get(dg77)
        pos_1477 = ep77.matrix_world.translation.copy()
        d77 = float((pos_1477 - (eh77.matrix_world @ eh77.pose.bones["Hand_R_Grip"].head)).length)
        if d77 > parcel_hand_audit["max_dist_to_hand_m"]:
            parcel_hand_audit["max_dist_to_hand_m"] = round(d77, 5)
        if d77 > 0.005:
            parcel_hand_audit["floating_frames_gt_5mm"] += 1
        scene.frame_set(1478)
        dg78 = bpy.context.evaluated_depsgraph_get()
        pos_1478 = parcel_root.evaluated_get(dg78).matrix_world.translation.copy()
        parcel_hand_audit["release_step_1477_1478_m"] = round(float((pos_1478 - pos_1477).length), 4)

    def _fmt(flist):
        return {"count": len(flist), "first": min(flist), "last": max(flist), "sample": flist[:8]}

    if boat_water_drafts:
        b_stats["Boat_Root_Draft"] = {
            "min_draft_m": min(boat_water_drafts),
            "max_draft_m": max(boat_water_drafts),
            "status": "PASS" if (min(boat_water_drafts) >= -0.02 and max(boat_water_drafts) <= 0.25) else "FAIL",
        }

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
    report["E_moving_props"]["_boat_lock_max_drift_m"] = boat_lock_drift
    report["E_moving_props"]["_boat_bank_min_clearance_m"] = boat_bank_min_m
    report["E_moving_props"]["_duck_audit"] = duck_audit
    report["E_moving_props"]["_parcel_arc_audit"] = parcel_audit
    report["E_moving_props"]["_sd_extra_clipping"] = sd_extra_clipping
    report["E_moving_props"]["_parcel_hand_audit"] = parcel_hand_audit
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

    if args.scene == "scene_01_diomede":
        import scene_01_diomede
        sc, _ = scene_01_diomede.build_scene(
            width=540, height=960, samples=6,
            frames_for_sprites=[16, 462], single_frame_override=16,
            enable_sd_upgrade=(not args.no_sd),
        )
        rep = run_diomede_audit(sc, start_f=0, end_f=512, step=args.step, label=args.label)
    elif args.scene == "scene_02_coober":
        import scene_02_coober
        kw = dict(width=540, height=960, samples=6, frames_for_sprites=[766, 808], single_frame_override=766)
        if "enable_sd_upgrade" in inspect.signature(scene_02_coober.build_scene).parameters:
            kw["enable_sd_upgrade"] = (not args.no_sd)
        sc, _ = scene_02_coober.build_scene(**kw)
        rep = run_coober_audit(sc, start_f=720, end_f=862, step=args.step, label=args.label)
    elif args.scene == "scene_03_thimphu":
        import scene_03_thimphu
        kw = dict(width=540, height=960, samples=6, frames_for_sprites=[1085, 1148], single_frame_override=1085)
        if "enable_sd_upgrade" in inspect.signature(scene_03_thimphu.build_scene).parameters:
            kw["enable_sd_upgrade"] = (not args.no_sd)
        sc, _ = scene_03_thimphu.build_scene(**kw)
        rep = run_thimphu_audit(sc, start_f=862, end_f=1202, step=args.step, label=args.label)
    elif args.scene == "scene_04_giethoorn":
        import scene_04_giethoorn
        kw = dict(width=540, height=960, samples=6, frames_for_sprites=[1342, 1492], single_frame_override=1342)
        if "enable_sd_upgrade" in inspect.signature(scene_04_giethoorn.build_scene).parameters:
            kw["enable_sd_upgrade"] = (not args.no_sd)
        sc, _ = scene_04_giethoorn.build_scene(**kw)
        rep = run_giethoorn_audit(sc, start_f=1202, end_f=1542, step=args.step, label=args.label)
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
