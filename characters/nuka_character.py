"""
NukaCharacter — Komponen Karakter 2.5D Ringan (Shared Engine • ~65 baris)
Character : Nuka (Pemandu Inupiat)
Prompt    : Nuka nelayan dan pemandu muda Inupiat 26 tahun Alaska, bahu tegap bulat pakaian musim dingin tebal, wajah ramah pipi frost blush, parka biru tua arktik #1F3A5F dengan trim bulu tebal alami di tudung, sarung tangan kulit tebal, sepatu bot salju tinggi
Requires  : character_engine_25d.py (simpan 1x di folder proyek yang sama)

Cara pakai (Free-Rig terbuka — tidak mengunci pose/ekspresi!):
    from nuka_character import NukaCharacter
    char = NukaCharacter(scale=3, fps=30)

    # 1) Bebas atur badan, kepala, tangan IK, mulut & ekspresi sendiri (tanpa preset terkunci):
    img = char.render_pil(
        frame=15, animation="free", angle=20,
        pelvis_y=10, torso_lean_deg=6, head_tilt_deg=-5,
        right_hand_target=(82, 175, 34), mouth_open=0.65, eyes="suspicious",
    )

    # 2) Campur layer bebas (mis. lari sambil panik / jalan sambil bicara & bersedekap):
    img = char.render_pil(frame=15, animation="walk", arm_pose="crossed", mouth_open=0.5, eyes="smug")
    img = char.render_pil(frame=15, animation="talk", pose="think", gesture_energy=0.8)
"""

from __future__ import annotations

from typing import Any, Dict

from character_engine_25d import (
    BaseCharacter25D,
    Easing,
    StoryboardScene,
    Vec3,
    extract_lipsync_curve,
    interpolate,
    render_character_demo,
    run_character_cli,
    spring,
)

CHARACTER_CONFIG: Dict[str, Any] = {
    "name": "Nuka (Pemandu Inupiat)",
    "prompt": "Nuka nelayan dan pemandu muda Inupiat 26 tahun Alaska, bahu tegap bulat pakaian musim dingin tebal, wajah ramah pipi frost blush, parka biru tua arktik #1F3A5F dengan trim bulu tebal alami di tudung, sarung tangan kulit tebal, sepatu bot salju tinggi",
    "headShape": "wide",
    "ears": False,
    "earPencil": False,
    "skinColor": "#E9BC96",
    "blushColor": "#E68484",
    "irisColor": "#332219",
    "eyes": "honey_oval",
    "eyebrows": "happy",
    "nose": "upturned_tiny",
    "mouth": "smirk",
    "beard": "none",
    "faceAccessory": "none",
    "sweatDrop": False,
    "blush": True,
    "angerVein": False,
    "eyeGazeX": -0.05,
    "eyeGazeY": 0,
    "hat": "hood",
    "hatPrimary": "#1F3A5F",
    "hatAccent": "#F2E6D2",
    "hatTilt": 0,
    "hatLiftY": 0,
    "loupeOpen": True,
    "backHair": "short",
    "hairColor": "#19161D",
    "outfit": "hoodie",
    "robeColor": "#1F3A5F",
    "innerColor": "#CFE0EE",
    "sashColor": "#5B3A24",
    "trimColor": "#F2E6D2",
    "beltStyle": "buckle",
    "cape": "none",
    "capeColor": "#1F3A5F",
    "emblem": "none",
    "pose": "wave",
    "prop": "none",
    "limbColor": "#4B2E1E",
    "groundShadow": True,
    "outlineShadow": 1.35,
    "outlineLit": 1,
    "rimIntensity": 0.45,
    "shadowDepth": 1.5,
    "customLayers": [],
}


class NukaCharacter(BaseCharacter25D):
    """Karakter 2.5D Nuka (Pemandu Inupiat) — Open Free-Rig, Layered IK, 360° Turntable."""

    DEFAULT_CONFIG: Dict[str, Any] = CHARACTER_CONFIG
    DEFAULT_ANIMATION = "free"
    DEFAULT_ANGLE: float = 0.0
    DEFAULT_FPS: int = 30
    DEFAULT_SCALE: float = 3.0
    DEFAULT_TIME_OFFSET: float = 1.94  # Fase unik otomatis agar multi-karakter tidak bergerak seragam

    def _render_ctx(self, **kwargs):
        import math
        from character_engine_25d import OX
        ctx, pose = super()._render_ctx(**kwargs)
        active_scale = float(self.scale if kwargs.get("scale") is None else kwargs["scale"])
        flip_x = bool(kwargs.get("flip_x", False))
        hide_hat = bool(kwargs.get("hide_hat", False))
        deg = ((float(self.default_angle if kwargs.get("angle") is None else kwargs["angle"]) % 360.0) + 360.0) % 360.0
        rad = math.radians(deg)
        c = math.cos(rad)
        if hide_hat or c <= -0.25:
            return ctx, pose

        neck_dx = 118.0 * math.sin(pose.torsoLeanZ)
        neck_dy = 118.0 * (1.0 - math.cos(pose.torsoLeanZ))
        rel_hb = max(0.0, min(4.5, pose.headBobY - pose.pelvisY))

        ctx.save()
        ctx.setTransform(active_scale, 0, 0, active_scale, 0, 0)
        if flip_x:
            ctx.translate(240, 0)
            ctx.scale(-1, 1)
        ctx.translate(OX, 476)
        ctx.scale(pose.squashX, pose.squashY)
        ctx.translate(-OX, -476)
        ctx.translate(OX + neck_dx, 200.0 + pose.pelvisY + neck_dy + rel_hb)
        ctx.rotate(pose.headTilt)
        ctx.translate(-104.0, -200.0)

        # Seamless fluffy natural arctic fur ruff framing parka hood opening
        ctx.globalAlpha = min(1.0, (c + 0.25) * 2.2)
        puffs = [
            (46, 166, 9.2), (41, 150, 10.2), (41, 132, 10.8), (47, 114, 11.2),
            (59, 98, 11.5), (76, 88, 11.8), (95, 83, 12.0), (113, 83, 12.0),
            (132, 88, 11.8), (149, 98, 11.5), (161, 114, 11.2), (167, 132, 10.8),
            (167, 150, 10.2), (162, 166, 9.2),
        ]
        # Pass 1: unified ink outer silhouette
        ctx.fillStyle = "#1E1620"
        for fx, fy, fr in puffs:
            ctx.beginPath(); ctx.arc(fx, fy, fr + 2.5, 0, math.pi * 2); ctx.fill()
        # Pass 2: shaded fur base cloud (seamless merged volume)
        ctx.fillStyle = "#CDB89B"
        for fx, fy, fr in puffs:
            ctx.beginPath(); ctx.arc(fx, fy, fr, 0, math.pi * 2); ctx.fill()
        # Pass 3: warm sunlit creamy fur loft highlights
        for fx, fy, fr in puffs:
            fg = ctx.createRadialGradient(fx + 2.5, fy - 2.5, 1.0, fx + 1.0, fy - 1.0, fr * 0.92)
            fg.addColorStop(0, "#FDF8EE")
            fg.addColorStop(0.68, "#EFE2CC")
            fg.addColorStop(1, "rgba(205, 184, 155, 0.0)")
            ctx.fillStyle = fg
            ctx.beginPath(); ctx.arc(fx + 1.0, fy - 1.0, fr * 0.92, 0, math.pi * 2); ctx.fill()
        # Pass 4: delicate fur tuft wisps
        ctx.strokeStyle = "rgba(120, 96, 70, 0.42)"; ctx.lineWidth = 1.25; ctx.lineCap = "round"
        for fx, fy, fr in puffs[::2]:
            ang = math.atan2(fy - 140.0, fx - 104.0)
            ctx.beginPath()
            ctx.moveTo(fx - math.cos(ang) * 2.5, fy - math.sin(ang) * 2.5)
            ctx.lineTo(fx + math.cos(ang) * (fr * 0.55), fy + math.sin(ang) * (fr * 0.55))
            ctx.stroke()
        ctx.restore()
        return ctx, pose


def render_demo_scene(output_path: str = "demo.mp4", width: int = 720, height: int = 1280, fps: int = 30, scale: float = 2.5, audio_path: str | None = None) -> str:
    return render_character_demo(NukaCharacter, output_path=output_path, width=width, height=height, fps=fps, scale=scale, audio_path=audio_path)


if __name__ == "__main__":
    run_character_cli(NukaCharacter)
