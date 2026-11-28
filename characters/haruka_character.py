"""
HarukaCharacter — Komponen Karakter 2.5D Ringan (Shared Engine • ~65 baris)
Character : Haruka (Penjual Kerupuk Rusa)
Prompt    : Haruka penjual kerupuk rusa 65 tahun Jepang, tubuh mungil ramah, garis tawa lembut, rambut abu-abu disanggul rapi dengan jepit kayu, rompi kain katun tenun hijau lumut #4F6D52 di atas blus krem, celemek tradisional maekake biru indigo dengan sabuk kain
Requires  : character_engine_25d.py (simpan 1x di folder proyek yang sama)

Cara pakai (Free-Rig terbuka — tidak mengunci pose/ekspresi!):
    from haruka_character import HarukaCharacter
    char = HarukaCharacter(scale=3, fps=30)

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
    "name": "Haruka (Penjual Kerupuk Rusa)",
    "prompt": "Haruka penjual kerupuk rusa 65 tahun Jepang, tubuh mungil ramah, garis tawa lembut, rambut abu-abu disanggul rapi dengan jepit kayu, rompi kain katun tenun hijau lumut #4F6D52 di atas blus krem, celemek tradisional maekake biru indigo dengan sabuk kain",
    "headShape": "round",
    "ears": True,
    "earPencil": False,
    "skinColor": "#F5DEC8",
    "blushColor": "#E5A199",
    "irisColor": "#312520",
    "eyes": "happy",
    "eyebrows": "happy",
    "nose": "upturned_tiny",
    "mouth": "smirk",
    "beard": "none",
    "faceAccessory": "none",
    "sweatDrop": False,
    "blush": True,
    "angerVein": False,
    "eyeGazeX": 0,
    "eyeGazeY": 0,
    "hat": "none",
    "hatPrimary": "#B4B9C4",
    "hatAccent": "#8C5A32",
    "hatTilt": 0,
    "hatLiftY": 0,
    "loupeOpen": True,
    "backHair": "short",
    "hairColor": "#B4B9C4",
    "outfit": "hanbok_kimono",
    "robeColor": "#4F6D52",
    "innerColor": "#F3E8D2",
    "sashColor": "#253B66",
    "trimColor": "#253B66",
    "beltStyle": "bow",
    "cape": "none",
    "capeColor": "#253B66",
    "emblem": "none",
    "pose": "ready",
    "prop": "none",
    "limbColor": "#3A343A",
    "groundShadow": True,
    "outlineShadow": 1.35,
    "outlineLit": 1,
    "rimIntensity": 0.45,
    "shadowDepth": 1.5,
    "customLayers": [
        {
            "layer": "hat",
            "type": "line",
            "x": 76,
            "y": 74,
            "x2": 132,
            "y2": 64,
            "stroke": "#1E1520",
            "lineWidth": 6.2,
        },
        {
            "layer": "hat",
            "type": "line",
            "x": 76,
            "y": 74,
            "x2": 132,
            "y2": 64,
            "stroke": "#9B6236",
            "lineWidth": 3,
        },
        {
            "layer": "hat",
            "type": "circle",
            "x": 133,
            "y": 63.5,
            "r": 4.4,
            "fill": "#B87B49",
            "stroke": "#1E1520",
            "lineWidth": 2,
        },
        {
            "layer": "hat",
            "type": "ellipse",
            "x": 104,
            "y": 70,
            "rx": 19,
            "ry": 13,
            "fill": "#B4B9C4",
            "stroke": "#1B131C",
            "lineWidth": 3.2,
        },
        {
            "layer": "hat",
            "type": "ellipse",
            "x": 109,
            "y": 66,
            "rx": 10,
            "ry": 5,
            "fill": "#DCE0E8",
            "opacity": 0.65,
        },
    ],
}


class HarukaCharacter(BaseCharacter25D):
    """Karakter 2.5D Haruka (Penjual Kerupuk Rusa) — Open Free-Rig, Layered IK, 360° Turntable."""

    DEFAULT_CONFIG: Dict[str, Any] = CHARACTER_CONFIG
    DEFAULT_ANIMATION = "free"
    DEFAULT_ANGLE: float = 0.0
    DEFAULT_FPS: int = 30
    DEFAULT_SCALE: float = 3.0
    DEFAULT_TIME_OFFSET: float = 1  # Fase unik otomatis agar multi-karakter tidak bergerak seragam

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

        # Traditional Japanese indigo Maekake apron lower panel neatly beneath obi bow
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

        ap_g = ctx.createLinearGradient(74, 282, 136, 324)
        ap_g.addColorStop(0, "#314E82"); ap_g.addColorStop(0.55, "#233963"); ap_g.addColorStop(1, "#172644")
        ctx.fillStyle = ap_g; ctx.strokeStyle = "#1D1520"; ctx.lineWidth = 2.0
        ctx.beginPath(); ctx.roundRect(75, 282, 58, 41, [2, 2, 12, 12]); ctx.fill(); ctx.stroke()
        ctx.strokeStyle = "rgba(245, 238, 224, 0.72)"; ctx.lineWidth = 1.6
        ctx.beginPath(); ctx.moveTo(85, 312); ctx.lineTo(123, 312); ctx.stroke()
        ctx.beginPath(); ctx.arc(104, 299, 5.8, 0, math.pi * 2); ctx.stroke()
        ctx.restore()
        return ctx, pose


def render_demo_scene(output_path: str = "demo.mp4", width: int = 720, height: int = 1280, fps: int = 30, scale: float = 2.5, audio_path: str | None = None) -> str:
    return render_character_demo(HarukaCharacter, output_path=output_path, width=width, height=height, fps=fps, scale=scale, audio_path=audio_path)


if __name__ == "__main__":
    run_character_cli(HarukaCharacter)
