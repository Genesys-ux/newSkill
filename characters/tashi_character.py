"""
TashiCharacter — Komponen Karakter 2.5D Ringan (Shared Engine • ~65 baris)
Character : Tashi (Polisi Lalu Lintas Bhutan)
Prompt    : Tashi polisi lalu lintas Thimphu 34 tahun Bhutan, tegap simetris gestur anggun konduktor, seragam biru langit cerah #5DA9E9 celana biru dongker, selempang putih menyilang, topi pet berlogo emas, sarung tangan putih bersih, peluit perak di bahu
Requires  : character_engine_25d.py (simpan 1x di folder proyek yang sama)

Cara pakai (Free-Rig terbuka — tidak mengunci pose/ekspresi!):
    from tashi_character import TashiCharacter
    char = TashiCharacter(scale=3, fps=30)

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
    "name": "Tashi (Polisi Lalu Lintas Bhutan)",
    "prompt": "Tashi polisi lalu lintas Thimphu 34 tahun Bhutan, tegap simetris gestur anggun konduktor, seragam biru langit cerah #5DA9E9 celana biru dongker, selempang putih menyilang, topi pet berlogo emas, sarung tangan putih bersih, peluit perak di bahu",
    "headShape": "tall",
    "ears": True,
    "earPencil": False,
    "skinColor": "#EBBE98",
    "blushColor": "#D69480",
    "irisColor": "#2D211B",
    "eyes": "honey_oval",
    "eyebrows": "thick_arch",
    "nose": "upturned_tiny",
    "mouth": "smirk",
    "beard": "none",
    "faceAccessory": "none",
    "sweatDrop": False,
    "blush": False,
    "angerVein": False,
    "eyeGazeX": 0,
    "eyeGazeY": 0,
    "hat": "cap",
    "hatPrimary": "#1D3456",
    "hatAccent": "#E8B84B",
    "hatTilt": 0,
    "hatLiftY": 0,
    "loupeOpen": True,
    "backHair": "short",
    "hairColor": "#19161D",
    "outfit": "royal_uniform",
    "robeColor": "#5DA9E9",
    "innerColor": "#FFFFFF",
    "sashColor": "#FFFFFF",
    "trimColor": "#F2C84B",
    "beltStyle": "buckle",
    "cape": "none",
    "capeColor": "#1D3456",
    "emblem": "none",
    "pose": "heroic",
    "prop": "none",
    "limbColor": "#1B2B4B",
    "groundShadow": True,
    "outlineShadow": 1.35,
    "outlineLit": 1,
    "rimIntensity": 0.45,
    "shadowDepth": 1.5,
    "customLayers": [],
}


class TashiCharacter(BaseCharacter25D):
    """Karakter 2.5D Tashi (Polisi Lalu Lintas Bhutan) — Open Free-Rig, Layered IK, 360° Turntable."""

    DEFAULT_CONFIG: Dict[str, Any] = CHARACTER_CONFIG
    DEFAULT_ANIMATION = "free"
    DEFAULT_ANGLE: float = 0.0
    DEFAULT_FPS: int = 30
    DEFAULT_SCALE: float = 3.0
    DEFAULT_TIME_OFFSET: float = 0.25  # Fase unik otomatis agar multi-karakter tidak bergerak seragam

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

        # 1) Crisp white diagonal Bhutanese traffic-police cross-sash + silver shoulder whistle
        if c > 0.14:
            ctx.save()
            ctx.globalAlpha = min(1.0, (c - 0.14) * 3.0)
            ctx.translate(OX, 323.0 + pose.pelvisY)
            ctx.rotate(pose.torsoLeanZ)
            ctx.translate(-104.0, -323.0)
            ctx.translate(104.0 + 48.0 * s, 0.0)
            ctx.scale(max(0.14, c), 1.0)
            ctx.translate(-104.0, 0.0)
            ctx.fillStyle = "#F9FBFF"; ctx.strokeStyle = "#1E1620"; ctx.lineWidth = 2.0
            ctx.beginPath()
            ctx.moveTo(78, 206); ctx.lineTo(88, 204); ctx.lineTo(130, 263); ctx.lineTo(120, 264); ctx.closePath()
            ctx.fill(); ctx.stroke()
            ctx.fillStyle = "#E6EFF8"; ctx.strokeStyle = "#1E1620"; ctx.lineWidth = 1.5
            ctx.beginPath(); ctx.ellipse(118, 230, 4.6, 2.9, 0.4, 0, math.pi * 2); ctx.fill(); ctx.stroke()
            ctx.restore()

        # 2) Signature crisp WHITE CONDUCTOR GLOVES tracked 100% to both 2-Bone IK hands!
        for elb_pt, hnd_pt in ((pose.laElb, pose.laHnd), (pose.raElb, pose.raHnd)):
            pe = rot3D(elb_pt.x, elb_pt.y, elb_pt.z, s, c)
            ph = rot3D(hnd_pt.x, hnd_pt.y, hnd_pt.z, s, c)
            pe.x += sh_dx * 0.65; pe.y += sh_dy * 0.65
            ph.x += sh_dx * 0.35; ph.y += sh_dy * 0.35
            ang = math.atan2(ph.y - pe.y, ph.x - pe.x)
            ctx.save()
            ctx.translate(ph.x, ph.y)
            ctx.rotate(ang)
            ctx.fillStyle = "#EAF1F8"; ctx.strokeStyle = "#1D1520"; ctx.lineWidth = 2.0
            ctx.beginPath()
            ctx.moveTo(-12.5, -5.2); ctx.lineTo(-2.5, -4.4); ctx.lineTo(-2.5, 4.4); ctx.lineTo(-12.5, 5.2); ctx.closePath()
            ctx.fill(); ctx.stroke()
            gg = ctx.createRadialGradient(2.0, -2.0, 1.0, 0.0, 0.0, 8.5)
            gg.addColorStop(0, "#FFFFFF"); gg.addColorStop(0.7, "#F2F6FA"); gg.addColorStop(1, "#CBD6E4")
            ctx.fillStyle = gg
            ctx.beginPath(); ctx.ellipse(1.5, 0.0, 7.2, 6.2, 0.0, 0, math.pi * 2); ctx.fill(); ctx.stroke()
            ctx.beginPath(); ctx.ellipse(-1.2, -5.4, 3.2, 2.2, -0.5, 0, math.pi * 2); ctx.fill(); ctx.stroke()
            ctx.restore()

        ctx.restore()
        return ctx, pose


def render_demo_scene(output_path: str = "demo.mp4", width: int = 720, height: int = 1280, fps: int = 30, scale: float = 2.5, audio_path: str | None = None) -> str:
    return render_character_demo(TashiCharacter, output_path=output_path, width=width, height=height, fps=fps, scale=scale, audio_path=audio_path)


if __name__ == "__main__":
    run_character_cli(TashiCharacter)
