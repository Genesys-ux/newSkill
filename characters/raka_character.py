"""
RakaCharacter — Komponen Karakter 2.5D Ringan (Shared Engine • ~65 baris)
Character : Raka (Host Penjelajah)
Prompt    : Raka penjelajah 23 tahun super energik, rambut hitam pendek berantakan dengan jambul dinamis, jaket windbreaker modular kuning kunyit #F4B41A aksen abu-abu tua, celana kargo gelap, ransel kecil berpatch bendera dunia, jam pintar hologram
Requires  : character_engine_25d.py (simpan 1x di folder proyek yang sama)

Cara pakai (Free-Rig terbuka — tidak mengunci pose/ekspresi!):
    from raka_character import RakaCharacter
    char = RakaCharacter(scale=3, fps=30)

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
    "name": "Raka (Host Penjelajah)",
    "prompt": "Raka penjelajah 23 tahun super energik, rambut hitam pendek berantakan dengan jambul dinamis, jaket windbreaker modular kuning kunyit #F4B41A aksen abu-abu tua, celana kargo gelap, ransel kecil berpatch bendera dunia, jam pintar hologram",
    "headShape": "chubby_oval",
    "ears": True,
    "earPencil": False,
    "skinColor": "#F2C6A0",
    "blushColor": "#DC997E",
    "irisColor": "#5B371C",
    "eyes": "honey_oval",
    "eyebrows": "thick_arch",
    "nose": "upturned_tiny",
    "mouth": "happy_open",
    "beard": "none",
    "faceAccessory": "none",
    "sweatDrop": False,
    "blush": False,
    "angerVein": False,
    "eyeGazeX": 0.08,
    "eyeGazeY": -0.02,
    "hat": "none",
    "hatPrimary": "#343942",
    "hatAccent": "#22C7E5",
    "hatTilt": 0,
    "hatLiftY": 0,
    "loupeOpen": True,
    "backHair": "windswept_bolt",
    "hairColor": "#1B171E",
    "outfit": "cyber_jacket",
    "robeColor": "#F4B41A",
    "innerColor": "#22C7E5",
    "sashColor": "#343942",
    "trimColor": "#343942",
    "beltStyle": "utility_belt",
    "cape": "backpack",
    "capeColor": "#3A414E",
    "emblem": "none",
    "pose": "point",
    "prop": "none",
    "limbColor": "#262A33",
    "groundShadow": True,
    "outlineShadow": 1.35,
    "outlineLit": 1,
    "rimIntensity": 0.45,
    "shadowDepth": 1.5,
    "customLayers": [],
}


class RakaCharacter(BaseCharacter25D):
    """Karakter 2.5D Raka (Host Penjelajah) — Open Free-Rig, Layered IK, 360° Turntable."""

    DEFAULT_CONFIG: Dict[str, Any] = CHARACTER_CONFIG
    DEFAULT_ANIMATION = "free"
    DEFAULT_ANGLE: float = 0.0
    DEFAULT_FPS: int = 30
    DEFAULT_SCALE: float = 3.0
    DEFAULT_TIME_OFFSET: float = 3.58  # Fase unik otomatis agar multi-karakter tidak bergerak seragam

    def _render_ctx(self, **kwargs):
        import math
        from character_engine_25d import OX, rot3D
        ctx, pose = super()._render_ctx(**kwargs)
        active_scale = float(self.scale if kwargs.get("scale") is None else kwargs["scale"])
        flip_x = bool(kwargs.get("flip_x", False))
        deg = ((float(self.default_angle if kwargs.get("angle") is None else kwargs["angle"]) % 360.0) + 360.0) % 360.0
        rad = math.radians(deg)
        s, c = math.sin(rad), math.cos(rad)
        sh_dx = 110.0 * math.sin(pose.torsoLeanZ)
        sh_dy = 110.0 * (1.0 - math.cos(pose.torsoLeanZ))

        ctx.save()
        ctx.setTransform(active_scale, 0, 0, active_scale, 0, 0)
        if flip_x:
            ctx.translate(240, 0)
            ctx.scale(-1, 1)
        ctx.translate(OX, 476)
        ctx.scale(pose.squashX, pose.squashY)
        ctx.translate(-OX, -476)

        # 1) Glowing cyan holographic smartwatch on left wrist (360-tracked IK)
        p_elb = rot3D(pose.laElb.x, pose.laElb.y, pose.laElb.z, s, c)
        p_hnd = rot3D(pose.laHnd.x, pose.laHnd.y, pose.laHnd.z, s, c)
        p_elb.x += sh_dx * 0.65; p_elb.y += sh_dy * 0.65
        p_hnd.x += sh_dx * 0.35; p_hnd.y += sh_dy * 0.35
        wx = p_elb.x + (p_hnd.x - p_elb.x) * 0.78
        wy = p_elb.y + (p_hnd.y - p_elb.y) * 0.78
        ang = math.atan2(p_hnd.y - p_elb.y, p_hnd.x - p_elb.x)
        ctx.save()
        ctx.translate(wx, wy)
        ctx.rotate(ang)
        ctx.fillStyle = "#1E2430"; ctx.strokeStyle = "#14101A"; ctx.lineWidth = 1.6
        ctx.beginPath(); ctx.roundRect(-4.5, -5.8, 9.0, 11.6, 2.5); ctx.fill(); ctx.stroke()
        ctx.fillStyle = "#22E8FF"
        ctx.beginPath(); ctx.roundRect(-2.4, -3.6, 4.8, 7.2, 1.4); ctx.fill()
        hg = ctx.createRadialGradient(0, -1, 0.5, 0, -1, 9.5)
        hg.addColorStop(0, "rgba(70, 245, 255, 0.55)")
        hg.addColorStop(1, "rgba(34, 199, 229, 0.0)")
        ctx.fillStyle = hg
        ctx.beginPath(); ctx.arc(0, -1, 9.5, 0, math.pi * 2); ctx.fill()
        ctx.restore()

        # 2) World-flag travel patches centered on backpack pocket (rear view)
        if c < -0.15:
            bx = OX - s * 46.0
            scx = max(0.32, abs(c) * 0.75 + 0.3)
            ctx.save()
            ctx.translate(bx, 250.0 + pose.pelvisY)
            ctx.scale(scx, 1.0)
            for px, py, c1, c2 in [(-15, 14, "#E63946", "#FFFFFF"), (4, 14, "#1D4ED8", "#FACC15"), (-5.5, 22, "#16A34A", "#F97316")]:
                ctx.fillStyle = c1; ctx.strokeStyle = "#1E1520"; ctx.lineWidth = 1.1
                ctx.beginPath(); ctx.roundRect(px, py, 11, 6.5, 1.2); ctx.fill(); ctx.stroke()
                ctx.fillStyle = c2; ctx.fillRect(px + 0.8, py + 3.2, 9.4, 2.6)
            ctx.restore()

        ctx.restore()
        return ctx, pose


def render_demo_scene(output_path: str = "demo.mp4", width: int = 720, height: int = 1280, fps: int = 30, scale: float = 2.5, audio_path: str | None = None) -> str:
    return render_character_demo(RakaCharacter, output_path=output_path, width=width, height=height, fps=fps, scale=scale, audio_path=audio_path)


if __name__ == "__main__":
    run_character_cli(RakaCharacter)
