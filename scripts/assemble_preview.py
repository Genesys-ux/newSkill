"""
assemble_preview.py — Stitch 5 rendered Blender scene clips + VO + Procedural SFX into final 9:16 MP4.
Works on both Windows & Ubuntu GitHub Actions runners!
"""

import argparse
import array
import math
import os
import random
import shutil
import subprocess
import sys
import wave

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "blender_project"))
from timeline import FPS, SCENES, TOTAL_FRAMES

SCENE_ORDER = [
    "scene_01_diomede",
    "scene_02_coober",
    "scene_03_thimphu",
    "scene_04_giethoorn",
    "scene_05_nara",
]


def synthesize_sfx_bed(out_wav: str, duration_sec: float, sr: int = 44100):
    """Synthesize clean subtle transition whooshes, chimes, & ambient accents synced to scene cues."""
    n = int(round(duration_sec * sr))
    buf = [0.0] * n
    rng = random.Random(75)

    def add_whoosh(t_sec: float, dur: float = 0.55, amp: float = 0.16):
        i0 = max(0, int(t_sec * sr))
        i1 = min(n, int((t_sec + dur) * sr))
        prev = 0.0
        for i in range(i0, i1):
            u = (i - i0) / max(1, (i1 - i0))
            env = math.sin(u * math.pi) ** 1.5
            raw = rng.uniform(-1.0, 1.0)
            # Sweeping low-pass noise for cinematic whoosh
            alpha = 0.04 + 0.22 * math.sin(u * math.pi)
            prev = prev * (1.0 - alpha) + raw * alpha
            buf[i] += prev * env * amp

    def add_chime(t_sec: float, freq: float = 660.0, dur: float = 0.50, amp: float = 0.12):
        i0 = max(0, int(t_sec * sr))
        i1 = min(n, int((t_sec + dur) * sr))
        for i in range(i0, i1):
            dt = (i - i0) / sr
            env = math.exp(-dt * 6.5)
            buf[i] += (math.sin(math.tau * freq * dt) + 0.35 * math.sin(math.tau * freq * 2.0 * dt)) * env * amp

    # Opening globe shatter whoosh & pop
    add_whoosh(0.15, 0.75, 0.20)
    add_chime(1.35, 880.0, 0.45, 0.12)
    # Date Line neon swoosh + SENIN/SELASA digital beeps
    add_whoosh(12.4, 0.65, 0.18)
    add_chime(14.7, 1046.5, 0.25, 0.11)
    add_chime(16.2, 1318.5, 0.25, 0.11)
    # Match-cut 1 -> Coober Pedy steam/desert whoosh + 45C sizzle + dive whoosh
    add_whoosh(16.8, 0.85, 0.22)
    add_chime(18.7, 523.2, 0.35, 0.12)
    add_whoosh(23.2, 0.85, 0.20)
    # Match-cut 2 -> Thimphu opal sparkle chime + orchestral chimes
    add_whoosh(28.3, 0.70, 0.18)
    add_chime(28.7, 784.0, 0.55, 0.14)
    add_chime(33.5, 440.0, 0.30, 0.12)
    add_chime(35.2, 659.2, 0.55, 0.13)
    # Match-cut 3 -> Giethoorn canal sweep + gentle splash
    add_whoosh(39.7, 0.75, 0.19)
    add_chime(48.8, 587.3, 0.45, 0.10)
    # Match-cut 4 -> Nara Park torii whoosh + bowing boing + koto pluck + outro pop!
    add_whoosh(51.1, 0.75, 0.19)
    add_chime(60.1, 740.0, 0.40, 0.11)
    add_chime(61.5, 392.0, 0.38, 0.14)
    add_chime(61.8, 523.2, 0.38, 0.13)
    add_chime(68.4, 1046.5, 0.45, 0.16)

    pcm = array.array("h", [max(-32767, min(32767, int(v * 32767))) for v in buf])
    os.makedirs(os.path.dirname(os.path.abspath(out_wav)), exist_ok=True)
    with wave.open(out_wav, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())
    return out_wav


def encode_scene_clip(sname: str, frames_dir: str, out_mp4: str, src_fps: float):
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError("FFmpeg not found in PATH.")
    pattern = os.path.join(frames_dir, "frame_%05d.png")
    cmd = [
        ffmpeg, "-y", "-v", "warning",
        "-framerate", f"{src_fps:.4f}",
        "-i", pattern,
        "-r", str(FPS),
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "19", "-preset", "medium",
        out_mp4,
    ]
    subprocess.run(cmd, check=True)
    return out_mp4


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--frames-root", default=os.path.join(ROOT, "build", "frames"))
    parser.add_argument("--step", type=int, default=2, help="Frame step used during render (1=30fps, 2=15fps)")
    parser.add_argument("--out", default=os.path.join(ROOT, "dist", "preview_75s_9x16.mp4"))
    parser.add_argument("--sfx-only", action="store_true")
    args = parser.parse_args()

    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    total_dur = TOTAL_FRAMES / float(FPS)
    sfx_wav = os.path.join(ROOT, "build", "sfx_bed.wav")
    synthesize_sfx_bed(sfx_wav, total_dur)
    print(f"[Audio] Synthesized SFX bed: {sfx_wav} ({total_dur:.2f}s)")
    if args.sfx_only:
        return

    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError("FFmpeg not found in PATH.")

    clips_dir = os.path.join(ROOT, "build", "clips")
    os.makedirs(clips_dir, exist_ok=True)
    src_fps = FPS / float(max(1, args.step))

    clip_paths = []
    for sname in SCENE_ORDER:
        fdir = os.path.join(args.frames_root, sname)
        if not os.path.isdir(fdir):
            raise RuntimeError(f"Missing rendered frames directory: {fdir}")
        clip_mp4 = os.path.join(clips_dir, f"{sname}.mp4")
        encode_scene_clip(sname, fdir, clip_mp4, src_fps)
        clip_paths.append(clip_mp4)
        print(f"[Clip] Encoded {clip_mp4}")

    concat_list = os.path.join(clips_dir, "concat.txt")
    with open(concat_list, "w", encoding="utf-8") as fh:
        for cp in clip_paths:
            safe_p = os.path.abspath(cp).replace("\\", "/")
            fh.write(f"file '{safe_p}'\n")

    vo_mp3 = os.path.join(ROOT, "audio", "vo_raka_75s.mp3")
    cmd = [
        ffmpeg, "-y", "-v", "warning",
        "-f", "concat", "-safe", "0", "-i", concat_list,
        "-i", vo_mp3,
        "-i", sfx_wav,
        "-filter_complex", "[1:a]volume=1.05[vo];[2:a]volume=0.85[sfx];[vo][sfx]amix=inputs=2:duration=longest:dropout_transition=2[aout]",
        "-map", "0:v:0", "-map", "[aout]",
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", "-preset", "medium",
        "-c:a", "aac", "-b:a", "192k",
        "-shortest",
        args.out,
    ]
    subprocess.run(cmd, check=True)
    print(f"[DONE] Final preview video assembled: {args.out}")


if __name__ == "__main__":
    main()
