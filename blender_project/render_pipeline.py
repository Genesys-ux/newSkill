"""
render_pipeline.py — Master Blender 4.2 EEVEE Next Build & Render Orchestrator
Usage inside Blender:
  blender -b --python blender_project/render_pipeline.py -- --mode keyframes --width 540 --height 960 --samples 8
  blender -b --python blender_project/render_pipeline.py -- --mode scene --scene scene_01_diomede --width 540 --height 960 --samples 8 --step 2
"""

import argparse
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BP_DIR = os.path.join(ROOT, "blender_project")
CHAR_DIR = os.path.join(ROOT, "characters")
for p in (BP_DIR, CHAR_DIR):
    if p not in sys.path:
        sys.path.insert(0, p)

import bpy
from timeline import SCENES

import scene_01_diomede
import scene_02_coober
import scene_03_thimphu
import scene_04_giethoorn
import scene_05_nara

SCENE_MODULES = {
    "scene_01_diomede": scene_01_diomede,
    "scene_02_coober": scene_02_coober,
    "scene_03_thimphu": scene_03_thimphu,
    "scene_04_giethoorn": scene_04_giethoorn,
    "scene_05_nara": scene_05_nara,
}

# 12 High-Res Audit Keyframes containing ALL 8 Mandatory Interaction Verification Frames (2 per interaction!) + 4 Hero Establishing/Outro Frames!
AUDIT_KEYFRAMES = {
    "scene_01_diomede":   [16, 462],                 # 1A Hook + 1B 2 Islands & Nuka
    "scene_02_coober":    [766, 808],                # INTERACTION 1A (Jack pushing glass) & 1B (Raka catching glass at bar!)
    "scene_03_thimphu":   [1085, 1148],              # INTERACTION 2A (Tashi visible in open booth STOP Lane A) & 2B (Tashi conducting swap!)
    "scene_04_giethoorn": [1342, 1492],              # INTERACTION 3A (Raka+Anouk locked on Boat_Root under bridge) & 3B (Anouk parcel parabola into open mailbox!)
    "scene_05_nara":      [1600, 1852, 1894, 2065],  # Torii + INTERACTION 4A (3 spaced deer bowing politely) & 4B (Leader deer nibbling cracker!) + Safe Outro!
}


def _swap_character_textures(char_map, frame_num: int):
    """Guarantee exact frame_XXXX.png sprite match on every rendered frame (zero offset drift!)."""
    for _, (_, tex_node, sdir) in char_map.items():
        png_path = os.path.join(sdir, f"frame_{frame_num:04d}.png")
        if os.path.exists(png_path):
            old_img = tex_node.image
            new_img = bpy.data.images.load(png_path, check_existing=False)
            tex_node.image = new_img
            if old_img and old_img.users == 0:
                bpy.data.images.remove(old_img)


def render_keyframes(width=540, height=960, samples=8, scenes_filter=None):
    out_dir = os.path.join(ROOT, "build", "keyframes")
    os.makedirs(out_dir, exist_ok=True)
    targets = scenes_filter or list(SCENE_MODULES.keys())
    for sname in targets:
        mod = SCENE_MODULES[sname]
        kfs = AUDIT_KEYFRAMES[sname]
        print(f"\n=== Building & Auditing {sname} keyframes {kfs} ===", flush=True)
        scene, char_map = mod.build_scene(
            width=width, height=height, samples=samples,
            frames_for_sprites=kfs, single_frame_override=kfs[0],
        )
        for f in kfs:
            scene.frame_set(f)
            _swap_character_textures(char_map, f)
            out_png = os.path.join(out_dir, f"{sname}_f{f:04d}.png")
            scene.render.filepath = out_png
            bpy.ops.render.render(write_still=True)
            print(f"[Keyframe] Saved {out_png}", flush=True)


def render_full_scene(sname: str, width=540, height=960, samples=8, step=1, save_blend=False, shard_index=0, num_shards=1):
    mod = SCENE_MODULES[sname]
    sf = SCENES[sname]["start"]
    ef = SCENES[sname]["end"]
    all_frames = list(range(sf, ef, step))
    if all_frames[-1] != ef - 1:
        all_frames.append(ef - 1)

    num_shards = max(1, int(num_shards))
    shard_index = max(0, min(num_shards - 1, int(shard_index)))
    n_total = len(all_frames)
    i0 = (n_total * shard_index) // num_shards
    i1 = (n_total * (shard_index + 1)) // num_shards
    shard_pairs = [(idx, all_frames[idx]) for idx in range(i0, i1)]
    if not shard_pairs:
        print(f"[{sname}] Shard {shard_index}/{num_shards} has 0 frames, skipping.", flush=True)
        return
    frames = [f for _, f in shard_pairs]

    print(
        f"\n=== Building {sname} [shard {shard_index + 1}/{num_shards}]: "
        f"{len(frames)}/{n_total} frames (idx {i0}..{i1 - 1}, scene {frames[0]}..{frames[-1]}, step={step}) @ {width}x{height} ===",
        flush=True,
    )
    scene, char_map = mod.build_scene(
        width=width, height=height, samples=samples,
        frames_for_sprites=frames, single_frame_override=frames[0],
    )
    if save_blend:
        bdir = os.path.join(ROOT, "build", "blends")
        os.makedirs(bdir, exist_ok=True)
        bpath = os.path.join(bdir, f"{sname}.blend")
        bpy.ops.wm.save_as_mainfile(filepath=bpath)
        print(f"[Blend] Saved {bpath}", flush=True)

    out_dir = os.path.join(ROOT, "build", "frames", sname)
    os.makedirs(out_dir, exist_ok=True)
    for local_i, (idx, f) in enumerate(shard_pairs):
        scene.frame_set(f)
        _swap_character_textures(char_map, f)
        out_png = os.path.join(out_dir, f"frame_{idx:05d}.png")
        scene.render.filepath = out_png
        bpy.ops.render.render(write_still=True)
        if local_i % 15 == 0 or local_i == len(shard_pairs) - 1:
            print(f"[{sname} s{shard_index}/{num_shards}] Rendered {local_i + 1}/{len(shard_pairs)} (idx {idx}, frame {f})", flush=True)


def verify_all_builds(width=540, height=960, samples=8, save_blend=False):
    """Build all 5 scenes & step through audit frames (no OpenGL needed) to verify 0 errors."""
    for sname, mod in SCENE_MODULES.items():
        kfs = AUDIT_KEYFRAMES[sname]
        print(f"\n=== Verifying build: {sname} (audit frames {kfs}) ===", flush=True)
        scene, char_map = mod.build_scene(
            width=width, height=height, samples=samples,
            frames_for_sprites=kfs, single_frame_override=kfs[0],
        )
        for f in kfs:
            scene.frame_set(f)
            _swap_character_textures(char_map, f)
        if save_blend:
            bdir = os.path.join(ROOT, "build", "blends")
            os.makedirs(bdir, exist_ok=True)
            bpath = os.path.join(bdir, f"{sname}.blend")
            bpy.ops.wm.save_as_mainfile(filepath=bpath)
        print(f"[OK] {sname}: {len(scene.objects)} objects, {len(bpy.data.materials)} materials verified!", flush=True)


def render_location_before_after(sname: str, frames_list, width=720, height=1280, samples=10):
    """Render ONLY the requested verification frames (BEFORE vs AFTER) for a single location."""
    out_dir = os.path.join(ROOT, "build", "keyframes")
    os.makedirs(out_dir, exist_ok=True)
    mod = SCENE_MODULES[sname]
    for tag, sd_flag in [("before", False), ("after", True)]:
        print(f"\n=== Rendering {sname} [{tag.upper()}] frames {frames_list} @ {width}x{height} ===", flush=True)
        scene, char_map = mod.build_scene(
            width=width, height=height, samples=samples,
            frames_for_sprites=frames_list, single_frame_override=frames_list[0],
            enable_sd_upgrade=sd_flag,
        )
        for f in frames_list:
            scene.frame_set(f)
            _swap_character_textures(char_map, f)
            out_png = os.path.join(out_dir, f"{sname}_{tag}_f{f:04d}.png")
            scene.render.filepath = out_png
            bpy.ops.render.render(write_still=True)
            print(f"[Verify-{tag.upper()}] Saved {out_png}", flush=True)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=["keyframes", "scene", "verify", "verify_location"], default="keyframes")
    parser.add_argument("--scene", default="scene_01_diomede")
    parser.add_argument("--frames", default="16,462")
    parser.add_argument("--width", type=int, default=540)
    parser.add_argument("--height", type=int, default=960)
    parser.add_argument("--samples", type=int, default=8)
    parser.add_argument("--step", type=int, default=1)
    parser.add_argument("--shard-index", type=int, default=0)
    parser.add_argument("--num-shards", type=int, default=1)
    parser.add_argument("--save-blend", action="store_true")
    args = parser.parse_args(argv)

    if args.mode == "verify":
        verify_all_builds(width=args.width, height=args.height, samples=args.samples, save_blend=args.save_blend)
    elif args.mode == "verify_location":
        flist = [int(x.strip()) for x in args.frames.split(",") if x.strip()]
        render_location_before_after(args.scene, flist, width=args.width, height=args.height, samples=args.samples)
    elif args.mode == "keyframes":
        render_keyframes(width=args.width, height=args.height, samples=args.samples)
    else:
        render_full_scene(
            args.scene, width=args.width, height=args.height,
            samples=args.samples, step=args.step, save_blend=args.save_blend,
            shard_index=args.shard_index, num_shards=args.num_shards,
        )


if __name__ == "__main__":
    main()
