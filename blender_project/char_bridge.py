"""
char_bridge.py — 2.5D Hybrid Character Integration Bridge (Python Free-Rig -> Blender 4.2 EEVEE)
Computes per-frame camera-relative 360° azimuth so 2.5D characters genuinely turn in 3D space
as the Blender camera orbits, cranes, and tracks around them, while casting real 3D shadows!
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
    # Angle from character to camera where -Y (0, -1) is 0 deg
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
    Pre-render crisp transparent RGBA PNG frames for one 2.5D character for the given frame list.
    Automatically delegates rasterization to system python (resvg_py) if Blender's bundled Python lacks it!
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
        pos = st.pop("pos", (0.0, 0.0, 0.0))
        facing = float(st.pop("facing_yaw", 0.0))
        st.pop("visible", True)
        st.pop("height", 1.72)
        angle = compute_view_angle(cam_loc, pos, facing)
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
    tint_strength: float = 0.10,
    col=None,
    single_frame_override: int = None,
):
    """
    Mount a 2.5D Python character sequence on a real 3D Blender plane with:
      - Exact bottom-center feet anchor on ground Z (zero floating!)
      - Horizontal Z-locked cylindrical billboard facing the 3D camera
      - Real Alpha-Clipped EEVEE Next material casting TRUE 3D shadows on floors/props!
      - Real 3D Z-depth occlusion behind/in front of foreground & midground props!
    """
    # Character sprite aspect ratio is 240:520 (width:height), feet sit around y=476/520 (8.5% from bottom)
    aspect = 240.0 / 520.0
    plane_h = height_m * (520.0 / 435.0)
    plane_w = plane_h * aspect
    foot_margin = plane_h * (44.0 / 520.0)

    # Create vertical quad with origin at feet bottom-center!
    mesh = bpy.data.meshes.new(f"CharMesh_{name}")
    verts = [
        (-plane_w * 0.5, 0.0, -foot_margin),
        (plane_w * 0.5, 0.0, -foot_margin),
        (plane_w * 0.5, 0.0, plane_h - foot_margin),
        (-plane_w * 0.5, 0.0, plane_h - foot_margin),
    ]
    mesh.from_pydata(verts, [], [(0, 1, 2, 3)])
    uv_layer = mesh.uv_layers.new(name="UVMap")
    uvs = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
    for loop_idx, uv in enumerate(uvs):
        uv_layer.data[loop_idx].uv = uv
    mesh.update()

    obj = bpy.data.objects.new(f"Char_{name}", mesh)
    if col is not None:
        col.objects.link(obj)
    else:
        bpy.context.scene.collection.objects.link(obj)

    # Cylindrical billboard: rotates ONLY around Z so character stays strictly upright on floor!
    con = obj.constraints.new(type="LOCKED_TRACK")
    con.target = cam_obj
    con.track_axis = "TRACK_NEGATIVE_Y"
    con.lock_axis = "LOCK_Z"

    # Build crisp Alpha-Clipped 2.5D Hybrid Shader with real 3D shadow casting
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

    # Subtle ambient environment color harmony (keeps <0.5s Value Separation intact!)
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

    # Hard crisp alpha clip (> 0.35) so outlines stay razor-sharp & shadows are clean!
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

    # Animate world position & visibility across scene frames
    step = 1 if single_frame_override is not None else 2
    frames_iter = [single_frame_override] if single_frame_override is not None else list(range(start_frame, end_frame + 1, step))
    if single_frame_override is None and frames_iter[-1] != end_frame:
        frames_iter.append(end_frame)

    for f in frames_iter:
        st = actor_state_fn(f)
        pos = st.get("pos", (0.0, 0.0, 0.0))
        vis = st.get("visible", True)
        obj.location = pos
        obj.keyframe_insert("location", frame=f)
        obj.hide_render = not vis
        obj.hide_viewport = not vis
        obj.keyframe_insert("hide_render", frame=f)

    return obj, tex
