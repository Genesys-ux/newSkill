"""
JackCharacter — Komponen Karakter 2.5D Ringan (Shared Engine • ~65 baris)
Character : Jack (Penambang & Barista Opal)
Prompt    : Jack penambang opal dan barista gua 42 tahun Australia, postur sedikit gempal santai, kulit kecokelatan terpanggang matahari gurun, kumis tebal melengkung ramah, senyum lebar, kemeja flanel kotak-kotak terakota #A84A28, celemek kanvas barista berdebu, topi koboi slouch hat
Requires  : character_engine_25d.py (simpan 1x di folder proyek yang sama)

Cara pakai (Free-Rig terbuka — tidak mengunci pose/ekspresi!):
    from jack_character import JackCharacter
    char = JackCharacter(scale=3, fps=30)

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
    "name": "Jack (Penambang & Barista Opal)",
    "prompt": "Jack penambang opal dan barista gua 42 tahun Australia, postur sedikit gempal santai, kulit kecokelatan terpanggang matahari gurun, kumis tebal melengkung ramah, senyum lebar, kemeja flanel kotak-kotak terakota #A84A28, celemek kanvas barista berdebu, topi koboi slouch hat",
    "headShape": "pear",
    "ears": True,
    "earPencil": False,
    "skinColor": "#DA9F70",
    "blushColor": "#C27E5A",
    "irisColor": "#557E8F",
    "eyes": "honey_oval",
    "eyebrows": "thick_arch",
    "nose": "upturned_tiny",
    "mouth": "happy_open",
    "beard": "handlebar",
    "faceAccessory": "none",
    "sweatDrop": False,
    "blush": False,
    "angerVein": False,
    "eyeGazeX": 0.04,
    "eyeGazeY": 0,
    "hat": "cowboy",
    "hatPrimary": "#6D4B30",
    "hatAccent": "#3D2719",
    "hatTilt": -4,
    "hatLiftY": 0,
    "loupeOpen": True,
    "backHair": "side_part",
    "hairColor": "#4E3420",
    "outfit": "plaid_suspenders",
    "robeColor": "#A84A28",
    "innerColor": "#C9B79C",
    "sashColor": "#4C2E1B",
    "trimColor": "#3FE2C2",
    "beltStyle": "buckle",
    "cape": "none",
    "capeColor": "#6D4B30",
    "emblem": "none",
    "pose": "akimbo",
    "prop": "none",
    "limbColor": "#452C1D",
    "groundShadow": True,
    "outlineShadow": 1.35,
    "outlineLit": 1,
    "rimIntensity": 0.45,
    "shadowDepth": 1.5,
    "customLayers": [],
}


class JackCharacter(BaseCharacter25D):
    """Karakter 2.5D Jack (Penambang & Barista Opal) — Open Free-Rig, Layered IK, 360° Turntable."""

    DEFAULT_CONFIG: Dict[str, Any] = CHARACTER_CONFIG
    DEFAULT_ANIMATION = "free"
    DEFAULT_ANGLE: float = 0.0
    DEFAULT_FPS: int = 30
    DEFAULT_SCALE: float = 3.0
    DEFAULT_TIME_OFFSET: float = 3.37  # Fase unik otomatis agar multi-karakter tidak bergerak seragam

    def _render_ctx(self, **kwargs):
        import math
        from character_engine_25d import OX
        ctx, pose = super()._render_ctx(**kwargs)
        active_scale = float(self.scale if kwargs.get("scale") is None else kwargs["scale"])
        flip_x = bool(kwargs.get("flip_x", False))
        deg = ((float(self.default_angle if kwargs.get("angle") is None else kwargs["angle"]) % 360.0) + 360.0) % 360.0
        rad = math.radians(deg)
        s, c = math.sin(rad), math.cos(rad)
        if c <= 0.12:
            return ctx, pose

        ctx.save()
        ctx.setTransform(active_scale, 0, 0, active_scale, 0, 0)
        if flip_x:
            ctx.translate(240, 0)
            ctx.scale(-1, 1)
        ctx.translate(OX, 476)
        ctx.scale(pose.squashX, pose.squashY)
        ctx.translate(-OX, -476)
        ctx.translate(OX, 323.0 + pose.pelvisY)
        ctx.rotate(pose.torsoLeanZ)
        ctx.translate(-104.0, -323.0)
        ctx.translate(104.0 + 46.0 * s, 0.0)
        ctx.scale(max(0.12, c), 1.0)
        ctx.translate(-104.0, 0.0)

        # Dusty barista canvas apron neatly below belt + neon blue-green opal & pocket magnifier!
        ap_g = ctx.createLinearGradient(76, 282, 132, 324)
        ap_g.addColorStop(0, "#D8C8AE")
        ap_g.addColorStop(0.55, "#BEA888")
        ap_g.addColorStop(1, "#8C7456")
        ctx.fillStyle = ap_g; ctx.strokeStyle = "#1F161E"; ctx.lineWidth = 2.0
        ctx.beginPath(); ctx.roundRect(76, 282, 56, 40, [3, 3, 10, 10]); ctx.fill(); ctx.stroke()
        ctx.strokeStyle = "rgba(80, 56, 36, 0.45)"; ctx.lineWidth = 1.2
        ctx.strokeRect(86, 293, 36, 18)
        # Neon blue-green opal sample + brass pocket loupe
        ctx.fillStyle = "#2CEAD0"; ctx.strokeStyle = "#1A141E"; ctx.lineWidth = 1.5
        ctx.beginPath()
        ctx.moveTo(95, 293); ctx.lineTo(100, 284); ctx.lineTo(106, 287); ctx.lineTo(103, 293); ctx.closePath()
        ctx.fill(); ctx.stroke()
        ctx.fillStyle = "#C4FFF5"
        ctx.beginPath(); ctx.arc(100, 288, 1.5, 0, math.pi * 2); ctx.fill()
        ctx.fillStyle = "#D8A444"; ctx.strokeStyle = "#1A141E"; ctx.lineWidth = 1.5
        ctx.beginPath(); ctx.arc(114, 289, 4.0, 0, math.pi * 2); ctx.fill(); ctx.stroke()
        ctx.fillStyle = "#E8F8FF"
        ctx.beginPath(); ctx.arc(114, 289, 2.2, 0, math.pi * 2); ctx.fill()
        ctx.restore()
        return ctx, pose


def render_demo_scene(output_path: str = "demo.mp4", width: int = 720, height: int = 1280, fps: int = 30, scale: float = 2.5, audio_path: str | None = None) -> str:
    return render_character_demo(JackCharacter, output_path=output_path, width=width, height=height, fps=fps, scale=scale, audio_path=audio_path)


if __name__ == "__main__":
    run_character_cli(JackCharacter)
