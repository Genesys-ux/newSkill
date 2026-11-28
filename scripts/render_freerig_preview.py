import math
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CHAR_DIR = os.path.join(ROOT, "characters")
PREV_DIR = os.path.join(CHAR_DIR, "previews")
os.makedirs(PREV_DIR, exist_ok=True)
sys.path.insert(0, CHAR_DIR)

from character_engine_25d import StoryboardScene, Easing, interpolate
from raka_character import RakaCharacter
from nuka_character import NukaCharacter
from jack_character import JackCharacter
from tashi_character import TashiCharacter
from anouk_character import AnoukCharacter
from haruka_character import HarukaCharacter


def main():
    fps = 30
    total_frames = 120  # 4 seconds: 0-2.2s Free-Rig signature acting, 2.2-4.0s smooth 360° turntable
    w, h = 1440, 720
    scene = StoryboardScene(width=w, height=h, fps=fps, background="studio")

    raka = RakaCharacter(scale=1.5, fps=fps)
    nuka = NukaCharacter(scale=1.5, fps=fps)
    jack = JackCharacter(scale=1.5, fps=fps)
    tashi = TashiCharacter(scale=1.5, fps=fps)
    anouk = AnoukCharacter(scale=1.5, fps=fps)
    haruka = HarukaCharacter(scale=1.5, fps=fps)

    xs = [130, 366, 602, 838, 1074, 1310]
    cy = 370

    def turn_angle(frame: int, base: float = 0.0) -> float:
        if frame < 66:
            return base
        return base + interpolate(frame, [66, 118], [0.0, 360.0], easing=Easing.in_out_cubic)

    # 1. Raka: enthusiastic talking + pointing + holographic watch check
    def track_raka(frame, cur_fps):
        t = frame / cur_fps
        return {
            "x": xs[0], "y": cy, "angle": turn_angle(frame, 10.0),
            "animation": "free",
            "pelvis_y": math.sin(t * 4.2) * 4.0,
            "torso_lean_deg": 4.0 + math.sin(t * 3.0) * 2.5,
            "head_tilt_deg": math.sin(t * 2.6) * 4.5,
            "right_hand_target": (92 + math.sin(t * 5.0) * 8, 198 + math.cos(t * 5.0) * 10, 36),
            "left_hand_target": (-58, 258 + math.sin(t * 4.2) * 5, 32),
            "mouth_open": max(0.0, math.sin(t * 14.0) * 0.55) if frame < 66 else 0.0,
        }

    # 2. Nuka: warm friendly wave across Bering Strait
    def track_nuka(frame, cur_fps):
        t = frame / cur_fps
        return {
            "x": xs[1], "y": cy, "angle": turn_angle(frame, -8.0),
            "animation": "free",
            "pelvis_y": math.sin(t * 2.8) * 3.0,
            "head_tilt_deg": -3.0 + math.sin(t * 2.4) * 3.0,
            "right_hand_target": (88 + math.sin(t * 9.0) * 14, 168 + math.cos(t * 9.0) * 6, 30),
            "left_hand_target": (-48, 286, 24),
        }

    # 3. Jack: hearty Aussie barista laugh + tossing opal motion
    def track_jack(frame, cur_fps):
        t = frame / cur_fps
        toss = math.sin(t * 6.0)
        return {
            "x": xs[2], "y": cy, "angle": turn_angle(frame, 6.0),
            "animation": "free",
            "pelvis_y": abs(toss) * 4.5,
            "head_tilt_deg": 3.0 + math.sin(t * 3.2) * 3.5,
            "right_hand_target": (76, 224 - max(0.0, toss) * 34, 38),
            "left_hand_target": (-52, 284, 24),
        }

    # 4. Tashi: graceful orchestral traffic conductor sweep (white gloves!)
    def track_tashi(frame, cur_fps):
        t = frame / cur_fps
        sw = math.sin(t * 4.5)
        return {
            "x": xs[3], "y": cy, "angle": turn_angle(frame, 0.0),
            "animation": "free",
            "pelvis_y": math.sin(t * 4.5) * 2.5,
            "torso_lean_deg": sw * 3.5,
            "right_hand_target": (86 + sw * 14, 192 - sw * 18, 38),
            "left_hand_target": (-82 + sw * 16, 214 + sw * 18, 36),
        }

    # 5. Anouk: agile mail toss + breezy scarf & braid sway
    def track_anouk(frame, cur_fps):
        t = frame / cur_fps
        sw = math.sin(t * 5.2)
        return {
            "x": xs[4], "y": cy, "angle": turn_angle(frame, -10.0),
            "animation": "free",
            "pelvis_y": math.sin(t * 3.8) * 3.5,
            "torso_lean_deg": 2.5 + sw * 2.5,
            "cape_sway": 14.0 + math.sin(t * 6.0) * 8.0,
            "right_hand_target": (84 + sw * 14, 186 - sw * 16, 36),
            "left_hand_target": (-52, 274, 28),
        }

    # 6. Haruka: polite welcoming Japanese bow offering shika-senbei
    def track_haruka(frame, cur_fps):
        t = frame / cur_fps
        bow = max(0.0, math.sin(t * 3.2))
        return {
            "x": xs[5], "y": cy, "angle": turn_angle(frame, 8.0),
            "animation": "free",
            "pelvis_y": bow * 8.0,
            "torso_lean_deg": 3.0 + bow * 9.0,
            "head_tilt_deg": 3.0 + bow * 8.0,
            "left_hand_target": (-34, 272 + bow * 10, 36),
            "right_hand_target": (36, 272 + bow * 10, 36),
        }

    scene.add_actor("raka", raka, track_raka)
    scene.add_actor("nuka", nuka, track_nuka)
    scene.add_actor("jack", jack, track_jack)
    scene.add_actor("tashi", tashi, track_tashi)
    scene.add_actor("anouk", anouk, track_anouk)
    scene.add_actor("haruka", haruka, track_haruka)

    out_mp4 = os.path.join(PREV_DIR, "cast_freerig_preview.mp4")
    scene.render_video(total_frames=total_frames, output_path=out_mp4, workers=6, progress=True)
    print("Saved Free-Rig Preview Video:", out_mp4)


if __name__ == "__main__":
    main()
