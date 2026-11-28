"""
char_bridge.py (v3) — 2.5D Hybrid Character Integration Bridge (Python Free-Rig -> Blender 4.2 EEVEE)
Fixes CRITICAL v2 Bug:
  - ALWAYS keyframes location, hide_render & hide_viewport across ALL scene frames (NEVER skips when
    single_frame_override is set for texture swapping!). Guarantees Tashi, Nuka, Raka, Anouk, Haruka &
    all 2.5D NPCs appear, move & hide at their exact intended frames!
  - Adds TRUE Blender `parent_obj` support (e.g., parenting Raka & Anouk directly to `Boat_Root` in
    Giethoorn!) while still computing accurate world-space 360° camera azimuth for turntable rendering!
"""

import math
import os
import sys
from concurrent.futures import ThreadPoolExecutor

import bpy

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CHAR_DIR = os.path.join(ROOT, "characters")
if CHAR_DIR not in sys.path:
    sys.path.insert(0, CHAR_DIR)

from character_engine_25d import extract_lipsync_curve
from timeline import FPS, eval_camera_track


def load_vo_lipsync(fps=FPS):
    vo_path = os.path.join(ROOT, "audio", "vo_raka_75s.mp3")
    if os.path.exists(vo_path):
        try:
            return extract_lipsync_curve(vo_path, fps=fps, smooth=0.30, gain=2.2)
        except Exception as exc:
            print(f"[char_bridge] Lip-sync extraction warning: {exc}")
    return []


def compute_view_angle(cam_loc, char_loc, char_facing_yaw_deg: float) -> float:
    """
    Compute 2.5D character turntable angle (0°=facing camera, 90°=profile, 180°=back)
    from Blender world camera position & character facing yaw (0° = facing -Y toward front).
    """
    dx = cam_loc[0] - char_loc[0]
    dy = cam_loc[1] - char_loc[1]
    cam_az_deg = math.degrees(math.atan2(dx, -dy))
    return (cam_az_deg - char_facing_yaw_deg) % 360.0


def render_character_frames_for_scene(
    scene_name: str,
    actor_id: str,
    char_cls,
    frames_to_render,
    cam_keyframes,
    actor_state_fn,
    sprite_scale: float = 2.0,
    workers: int = 4,
):
    """
    Pre-render crisp transparent RGBA PNG frames for one 2.5D character or NPC.
    Supports `world_pos` (for parented actors like Boat_Root passengers) or `pos`.
    """
    import json
    import shutil
    import subprocess

    out_dir = os.path.join(ROOT, "build", "sprites", scene_name, actor_id)
    os.makedirs(out_dir, exist_ok=True)

    items = []
    for f in frames_to_render:
        out_png = os.path.join(out_dir, f"frame_{f:04d}.png")
        cam_loc, _, _ = eval_camera_track(cam_keyframes, f)
        st = dict(actor_state_fn(f))
        world_pos = st.pop("world_pos", None)
        pos = st.pop("pos", (0.0, 0.0, 0.0))
        st.pop("local_pos", None)
        facing = float(st.pop("facing_yaw", 0.0))
        st.pop("visible", True)
        st.pop("height", 1.72)
        angle = compute_view_angle(cam_loc, world_pos if world_pos is not None else pos, facing)
        st.setdefault("frame", f)
        st.setdefault("fps", FPS)
        st.setdefault("animation", "free")
        st.setdefault("ground_shadow", False)
        st["angle"] = angle
        items.append({"frame": int(f), "kwargs": st, "out_png": out_png})

    has_resvg = False
    try:
        import resvg_py  # noqa: F401
        has_resvg = True
    except ImportError:
        has_resvg = False

    if has_resvg:
        char = char_cls(scale=sprite_scale, fps=FPS)
        def _render_one(it):
            char.save_frame(it["out_png"], **it["kwargs"])
        if workers > 1 and len(items) > 2:
            with ThreadPoolExecutor(max_workers=min(workers, len(items))) as pool:
                list(pool.map(_render_one, items))
        else:
            for it in items:
                _render_one(it)
    else:
        py_bin = os.environ.get("SYSTEM_PYTHON")
        if not py_bin:
            for cand in ("python", "python3"):
                p = shutil.which(cand)
                if p and "WindowsApps" not in p:
                    py_bin = p
                    break
        if not py_bin:
            py_bin = shutil.which("python3") or shutil.which("python")
        if not py_bin:
            raise RuntimeError("System python/python3 with resvg-py required to rasterize character sprites.")
        job_path = os.path.join(out_dir, "_sprite_job.json")
        with open(job_path, "w", encoding="utf-8") as fh:
            json.dump({
                "class_name": char_cls.__name__,
                "out_dir": out_dir,
                "scale": sprite_scale,
                "fps": FPS,
                "workers": workers,
                "items": [{"frame": it["frame"], "kwargs": it["kwargs"]} for it in items],
            }, fh)
        helper = os.path.join(ROOT, "scripts", "render_sprites_helper.py")
        subprocess.run([py_bin, helper, job_path], check=True)
    return out_dir


def create_character_billboard_in_blender(
    name: str,
    sprite_dir: str,
    start_frame: int,
    end_frame: int,
    cam_obj,
    actor_state_fn,
    height_m: float = 1.72,
    tint_hex: str = "#FFFFFF",
    tint_strength: float = 0.08,
    col=None,
    single_frame_override: int = None,
    parent_obj=None,
):
    """
    Mount a 2.5D Python character/NPC sequence on a real 3D Blender plane:
      - Exact bottom-center feet anchor on ground Z (zero floating!)
      - Optional real Blender `parent_obj` (e.g., Boat_Root!) so passenger rides 100% locked with hull!
      - Cylindrical Z-locked billboard facing 3D camera + casting real 3D shadows!
      - ALWAYS keyframes location & visibility across EVERY scene frame (step=2) so characters never freeze or vanish!
    """
    aspect = 240.0 / 520.0
    plane_h = height_m * (520.0 / 435.0)
    plane_w = plane_h * aspect
    foot_margin = plane_h * (44.0 / 520.0)

    mesh = bpy.data.meshes.new(f"CharMesh_{name}")
    verts = [
        (-plane_w * 0.5, 0.0, -foot_margin),
        ( plane_w * 0.5, 0.0, -foot_margin),
        ( plane_w * 0.5, 0.0, plane_h - foot_margin),
        (-plane_w * 0.5, 0.0, plane_h - foot_margin),
    ]
    mesh.from_pydata(verts, [], [(0, 1, 2, 3)])
    uv_layer = mesh.uv_layers.new(name="UVMap")
    for loop_idx, uv in enumerate([(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]):
        uv_layer.data[loop_idx].uv = uv
    mesh.update()

    obj = bpy.data.objects.new(f"Char_{name}", mesh)
    (col if col is not None else bpy.context.scene.collection).objects.link(obj)
    if parent_obj is not None:
        obj.parent = parent_obj

    # Cylindrical billboard facing 3D camera while staying strictly upright!
    con = obj.constraints.new(type="LOCKED_TRACK")
    con.target = cam_obj
    con.track_axis = "TRACK_NEGATIVE_Y"
    con.lock_axis = "LOCK_Z"

    # Crisp Alpha-Clipped 2.5D Hybrid Shader with real 3D shadow casting
    mat = bpy.data.materials.new(name=f"CharMat_{name}")
    mat.use_nodes = True
    mat.surface_render_method = "DITHERED"
    mat.use_transparent_shadow = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    tex = nt.nodes.new("ShaderNodeTexImage")
    first_f = single_frame_override if single_frame_override is not None else start_frame
    first_path = os.path.join(sprite_dir, f"frame_{first_f:04d}.png")
    img = bpy.data.images.load(first_path, check_existing=False)
    if single_frame_override is None:
        img.source = "SEQUENCE"
        tex.image_user.frame_duration = max(1, end_frame - start_frame + 1)
        tex.image_user.frame_start = start_frame
        tex.image_user.frame_offset = start_frame - 1
        tex.image_user.use_auto_refresh = True
    tex.image = img
    tex.extension = "CLIP"

    from style_engine import _hex_to_rgba
    tint_mix = nt.nodes.new("ShaderNodeMix")
    tint_mix.data_type = "RGBA"
    tint_mix.blend_type = "MULTIPLY"
    tint_mix.inputs["Factor"].default_value = tint_strength
    tint_mix.inputs[7].default_value = _hex_to_rgba(tint_hex)
    nt.links.new(tex.outputs["Color"], tint_mix.inputs[6])

    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Strength"].default_value = 1.02
    nt.links.new(tint_mix.outputs[2], em.inputs["Color"])

    alpha_gt = nt.nodes.new("ShaderNodeMath")
    alpha_gt.operation = "GREATER_THAN"
    alpha_gt.inputs[1].default_value = 0.35
    nt.links.new(tex.outputs["Alpha"], alpha_gt.inputs[0])

    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix_sh = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(alpha_gt.outputs["Value"], mix_sh.inputs["Fac"])
    nt.links.new(tr.outputs[0], mix_sh.inputs[1])
    nt.links.new(em.outputs[0], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs[0], out.inputs["Surface"])
    obj.data.materials.append(mat)

    # CRITICAL FIX: ALWAYS keyframe position & visibility across the ENTIRE scene timeline!
    # Never collapse to [single_frame_override], even when textures are swapped per-frame!
    frames_iter = list(range(start_frame, end_frame + 1, 2))
    if frames_iter[-1] != end_frame:
        frames_iter.append(end_frame)
    if single_frame_override is not None and single_frame_override not in frames_iter:
        frames_iter.append(single_frame_override)
        frames_iter.sort()

    prev_vis = None
    for f in frames_iter:
        st = actor_state_fn(f)
        pos = st.get("local_pos", st.get("pos", (0.0, 0.0, 0.0))) if parent_obj is not None else st.get("pos", (0.0, 0.0, 0.0))
        vis = bool(st.get("visible", True))
        obj.location = pos
        obj.keyframe_insert("location", frame=f)
        if prev_vis is None or vis != prev_vis or f == frames_iter[-1]:
            obj.hide_render = not vis
            obj.hide_viewport = not vis
            obj.keyframe_insert("hide_render", frame=f)
            obj.keyframe_insert("hide_viewport", frame=f)
            prev_vis = vis

    # Make hide_render & hide_viewport interpolation CONSTANT (sharp on/off, never accidental!)
    if obj.animation_data and obj.animation_data.action:
        for fc in obj.animation_data.action.fcurves:
            if fc.data_path in ("hide_render", "hide_viewport"):
                for kp in fc.keyframe_points:
                    kp.interpolation = "CONSTANT"

    return obj, tex
