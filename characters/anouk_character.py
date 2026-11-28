"""
AnoukCharacter — Komponen Karakter 2.5D Ringan (Shared Engine • ~65 baris)
Character : Anouk (Tukang Pos Kanal)
Prompt    : Anouk tukang pos kanal 29 tahun Belanda, tinggi lincah, rambut pirang stroberi dikepang satu ke samping yang berkibar, jaket anti-angin oranye cerah khas pos Belanda #FF6B00, celana chino biru tua, syal rajut krem, sepatu loafers anti-slip
Requires  : character_engine_25d.py (simpan 1x di folder proyek yang sama)

Cara pakai (Free-Rig terbuka — tidak mengunci pose/ekspresi!):
    from anouk_character import AnoukCharacter
    char = AnoukCharacter(scale=3, fps=30)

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
    "name": "Anouk (Tukang Pos Kanal)",
    "prompt": "Anouk tukang pos kanal 29 tahun Belanda, tinggi lincah, rambut pirang stroberi dikepang satu ke samping yang berkibar, jaket anti-angin oranye cerah khas pos Belanda #FF6B00, celana chino biru tua, syal rajut krem, sepatu loafers anti-slip",
    "headShape": "tall",
    "ears": True,
    "earPencil": False,
    "skinColor": "#FCE6D6",
    "blushColor": "#F0ACA0",
    "irisColor": "#3B89BA",
    "eyes": "honey_oval",
    "eyebrows": "happy",
    "nose": "upturned_tiny",
    "mouth": "smirk",
    "beard": "none",
    "faceAccessory": "none",
    "sweatDrop": False,
    "blush": True,
    "angerVein": False,
    "eyeGazeX": 0.05,
    "eyeGazeY": -0.02,
    "hat": "none",
    "hatPrimary": "#E08B52",
    "hatAccent": "#FF6B00",
    "hatTilt": 0,
    "hatLiftY": 0,
    "loupeOpen": True,
    "backHair": "side_part",
    "hairColor": "#E08B52",
    "outfit": "safari_explorer",
    "robeColor": "#FF6B00",
    "innerColor": "#F5E8CF",
    "sashColor": "#1E3356",
    "trimColor": "#F5E8CF",
    "beltStyle": "buckle",
    "cape": "scarf",
    "capeColor": "#F3E5CA",
    "emblem": "none",
    "pose": "wave",
    "prop": "none",
    "limbColor": "#1E3150",
    "groundShadow": True,
    "outlineShadow": 1.35,
    "outlineLit": 1,
    "rimIntensity": 0.45,
    "shadowDepth": 1.5,
    "customLayers": [],
}


class AnoukCharacter(BaseCharacter25D):
    """Karakter 2.5D Anouk (Tukang Pos Kanal) — Open Free-Rig, Layered IK, 360° Turntable."""

    DEFAULT_CONFIG: Dict[str, Any] = CHARACTER_CONFIG
    DEFAULT_ANIMATION = "free"
    DEFAULT_ANGLE: float = 0.0
    DEFAULT_FPS: int = 30
    DEFAULT_SCALE: float = 3.0
    DEFAULT_TIME_OFFSET: float = 2.36  # Fase unik otomatis agar multi-karakter tidak bergerak seragam

    def _render_ctx(self, **kwargs):
        import math
        from character_engine_25d import OX, rot3D
        ctx, pose = super()._render_ctx(**kwargs)
        active_scale = float(self.scale if kwargs.get("scale") is None else kwargs["scale"])
        flip_x = bool(kwargs.get("flip_x", False))
        deg = ((float(self.default_angle if kwargs.get("angle") is None else kwargs["angle"]) % 360.0) + 360.0) % 360.0
        rad = math.radians(deg)
        s, c = math.sin(rad), math.cos(rad)
        neck_dx = 118.0 * math.sin(pose.torsoLeanZ)
        neck_dy = 118.0 * (1.0 - math.cos(pose.torsoLeanZ))
        rel_hb = max(0.0, min(4.5, pose.headBobY - pose.pelvisY))
        sway = (pose.braidSway or 0.0) * 0.55 + (pose.capeSway or 0.0) * 0.45

        ctx.save()
        ctx.setTransform(active_scale, 0, 0, active_scale, 0, 0)
        if flip_x:
            ctx.translate(240, 0)
            ctx.scale(-1, 1)
        ctx.translate(OX, 476)
        ctx.scale(pose.squashX, pose.squashY)
        ctx.translate(-OX, -476)

        # 1) Soft strawberry-blonde face-framing bangs swoop on front/3-4 view
        if c > -0.15:
            ctx.save()
            ctx.globalAlpha = min(1.0, (c + 0.15) * 2.0)
            ctx.translate(OX + neck_dx, 200.0 + pose.pelvisY + neck_dy + rel_hb)
            ctx.rotate(pose.headTilt)
            ctx.translate(-104.0, -200.0)
            fg = ctx.createLinearGradient(36, 95, 174, 155)
            fg.addColorStop(0, "#B46431"); fg.addColorStop(0.55, "#E39054"); fg.addColorStop(1, "#F4BA86")
            ctx.fillStyle = fg; ctx.strokeStyle = "#1D141E"; ctx.lineWidth = 2.6; ctx.lineJoin = "round"
            # Left soft temple lock
            ctx.beginPath()
            ctx.moveTo(43, 108); ctx.quadraticCurveTo(34, 128, 39, 148); ctx.quadraticCurveTo(47, 134, 52, 114); ctx.closePath()
            ctx.fill(); ctx.stroke()
            # Right soft temple lock flowing smoothly into side braid
            ctx.beginPath()
            ctx.moveTo(165, 108); ctx.quadraticCurveTo(175, 130, 169, 154); ctx.quadraticCurveTo(161, 136, 156, 114); ctx.closePath()
            ctx.fill(); ctx.stroke()
            ctx.restore()

        # 2) Unified sculpted 360-tracked strawberry-blonde SIDE BRAID with chevron plait weave!
        b_top = rot3D(58.0, 176.0 + pose.pelvisY, -4.0, s, c)
        b_top.x += neck_dx; b_top.y += neck_dy + rel_hb
        pts = []
        for i in range(7):
            u = i / 6.0
            bx = b_top.x + u * (14.0 + sway * 0.55) + math.sin(u * 2.6) * 2.5
            by = b_top.y + u * 84.0
            pts.append((bx, by, 8.6 - u * 3.0))

        # Unified dark ink silhouette pass (no separated bead gaps!)
        ctx.fillStyle = "#1D141E"
        for bx, by, br in pts:
            ctx.beginPath(); ctx.ellipse(bx, by, br + 2.3, br * 1.15 + 2.1, 0.12, 0, math.pi * 2); ctx.fill()
        # Seamless shaded strawberry-blonde braid body
        for i, (bx, by, br) in enumerate(pts):
            bg = ctx.createRadialGradient(bx + 2.0, by - 2.0, 0.8, bx, by, br * 1.1)
            bg.addColorStop(0, "#F9C896"); bg.addColorStop(0.55, "#E08B52"); bg.addColorStop(1, "#A8592A")
            ctx.fillStyle = bg
            ctx.beginPath(); ctx.ellipse(bx, by, br, br * 1.1, 0.12, 0, math.pi * 2); ctx.fill()
        # Crisp diagonal woven chevron plait creases
        ctx.strokeStyle = "rgba(92, 42, 16, 0.62)"; ctx.lineWidth = 1.6; ctx.lineCap = "round"
        for i in range(len(pts) - 1):
            bx, by, br = pts[i]
            ctx.beginPath()
            if i % 2 == 0:
                ctx.moveTo(bx - br * 0.72, by - 2.0); ctx.lineTo(bx + br * 0.65, by + 5.5)
            else:
                ctx.moveTo(bx + br * 0.72, by - 2.0); ctx.lineTo(bx - br * 0.65, by + 5.5)
            ctx.stroke()

        # Dutch navy hair tie + tapered blonde braid tassel tip
        tx, ty, _ = pts[-1]
        ctx.fillStyle = "#E08B52"; ctx.strokeStyle = "#1D141E"; ctx.lineWidth = 2.0
        ctx.beginPath()
        ctx.moveTo(tx - 3.5, ty + 4); ctx.quadraticCurveTo(tx + 2 + sway * 0.2, ty + 19, tx + 6 + sway * 0.25, ty + 23)
        ctx.quadraticCurveTo(tx + 9, ty + 13, tx + 4.5, ty + 4); ctx.closePath()
        ctx.fill(); ctx.stroke()
        ctx.fillStyle = "#1E3356"; ctx.strokeStyle = "#1D141E"; ctx.lineWidth = 1.8
        ctx.beginPath(); ctx.roundRect(tx - 6.0, ty + 1.5, 12.0, 5.2, 2.4); ctx.fill(); ctx.stroke()

        ctx.restore()
        return ctx, pose


def render_demo_scene(output_path: str = "demo.mp4", width: int = 720, height: int = 1280, fps: int = 30, scale: float = 2.5, audio_path: str | None = None) -> str:
    return render_character_demo(AnoukCharacter, output_path=output_path, width=width, height=height, fps=fps, scale=scale, audio_path=audio_path)


if __name__ == "__main__":
    run_character_cli(AnoukCharacter)
