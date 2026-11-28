"""
timeline.py — Master VO-Synced Timeline (30 FPS) for "75 Detik Keliling Fakta Gila Dunia"
Synced 100% to audio/vo_raka_75s.mp3 (68.22s spoken + 2.28s outro freeze-frame = 70.50s / 2115 frames).
"""

FPS = 30
TOTAL_FRAMES = 2115  # 70.50 seconds

# Scene frame windows (inclusive start, exclusive end)
SCENES = {
    "scene_01_diomede": {
        "index": 1,
        "title": "Little & Big Diomede, Alaska",
        "start": 0,
        "end": 512,      # 0.00s .. 17.07s (Opening Hook + Bering Strait + Thermos Steam Match-Cut)
    },
    "scene_02_coober": {
        "index": 2,
        "title": "Coober Pedy, Australia Selatan",
        "start": 512,
        "end": 862,      # 17.07s .. 28.73s (Desert 45C + Cutaway Dive + Opal Cafe + Opal Toss Match-Cut)
    },
    "scene_03_thimphu": {
        "index": 3,
        "title": "Persimpangan Norzin Lam, Thimphu, Bhutan",
        "start": 862,
        "end": 1202,     # 28.73s .. 40.07s (Traffic Light Pop-Out + 360 Orbit Octagon Booth + Hand Sweep Match-Cut)
    },
    "scene_04_giethoorn": {
        "index": 4,
        "title": "Desa Giethoorn, Belanda",
        "start": 1202,
        "end": 1542,     # 40.07s .. 51.40s (Low Canal Tracking + Footbridges + Whisper Boat + Mailbox Match-Cut)
    },
    "scene_05_nara": {
        "index": 5,
        "title": "Taman Nara, Jepang (+ Outro)",
        "start": 1542,
        "end": 2115,     # 51.40s .. 70.50s (Torii Pan + Shika-Senbei + 3 Bowing Deer + Jacket Tug Outro)
    },
}

# Exact Word-Level VO Cues (extracted from audio/vo_raka_75s_timestamps.json)
CUES = {
    # Scene 1: Diomede
    "vo_start": 0,
    "bumi": 65,
    "mulai": 86,
    "hari_esok": 149,
    "pulau_diomede": 184,
    "selat_bering": 213,
    "amerika_rusia": 258,
    "km_3_8": 314,
    "garis_tanggal": 381,
    "hari_senin": 447,
    "hari_selasa": 493,
    # Scene 2: Coober Pedy
    "dari_beku": 512,
    "derajat_45": 565,
    "coober_pedy": 603,
    "gurun_merah": 669,
    "bawah_tanah": 715,
    "rumah_kafe": 762,
    "tambang_opal": 817,
    # Scene 3: Thimphu
    "thimphu": 874,
    "lampu_merah": 926,
    "dicopot": 1008,
    "polisi_lalu_lintas": 1056,
    "konduktor_orkestra": 1165,
    # Scene 4: Giethoorn
    "desa_giethoorn": 1249,
    "aspal_mobil": 1351,
    "tukang_pos": 1418,
    "jembatan_kayu": 1468,
    "perahu_listrik": 1501,
    # Scene 5: Nara & Outro
    "taman_nara": 1558,
    "seribu_rusa": 1616,
    "tata_krama": 1749,
    "kerupuk_khusus": 1804,
    "membungkuk_sopan": 1847,
    "dunia_kita": 1908,
    "tempat_mana": 1989,
    "outro_freeze": 2055,
}


def clamp01(t: float) -> float:
    return 0.0 if t < 0.0 else (1.0 if t > 1.0 else t)


def ease_out_expo(t: float) -> float:
    t = clamp01(t)
    return 1.0 if t >= 1.0 else 1.0 - (2.0 ** (-10.0 * t))


def ease_in_out_expo(t: float) -> float:
    t = clamp01(t)
    if t <= 0.0:
        return 0.0
    if t >= 1.0:
        return 1.0
    if t < 0.5:
        return (2.0 ** (20.0 * t - 10.0)) / 2.0
    return (2.0 - (2.0 ** (-20.0 * t + 10.0))) / 2.0


def ease_out_back(t: float, s: float = 1.55) -> float:
    t = clamp01(t)
    u = t - 1.0
    return 1.0 + (s + 1.0) * (u ** 3) + s * (u ** 2)


def smoothstep(t: float) -> float:
    t = clamp01(t)
    return t * t * (3.0 - 2.0 * t)


def eval_camera_track(keyframes, frame: float):
    """
    Evaluate piecewise smooth camera track with exponential ease-in-out + subtle overshoot.
    Each keyframe: (frame, (cx, cy, cz), (tx, ty, tz), lens_mm, mode)
    mode: 'expo' | 'snap' | 'overshoot' | 'linear'
    Returns: ((cx, cy, cz), (tx, ty, tz), lens_mm)
    """
    if frame <= keyframes[0][0]:
        _, loc, tgt, lens, *_ = keyframes[0]
        return loc, tgt, lens
    if frame >= keyframes[-1][0]:
        _, loc, tgt, lens, *_ = keyframes[-1]
        return loc, tgt, lens

    for i in range(len(keyframes) - 1):
        f0, loc0, tgt0, lens0, *rest0 = keyframes[i]
        f1, loc1, tgt1, lens1, *rest1 = keyframes[i + 1]
        if f0 <= frame <= f1:
            mode = rest1[0] if rest1 else "expo"
            u = (frame - f0) / max(1e-6, (f1 - f0))
            if mode == "snap":
                w = ease_out_expo(u)
            elif mode == "overshoot":
                w = ease_out_back(u, s=0.9)
            elif mode == "linear":
                w = u
            else:
                w = ease_in_out_expo(u)
            loc = tuple(loc0[k] + (loc1[k] - loc0[k]) * w for k in range(3))
            tgt = tuple(tgt0[k] + (tgt1[k] - tgt0[k]) * w for k in range(3))
            lens = lens0 + (lens1 - lens0) * smoothstep(u)
            return loc, tgt, lens
    _, loc, tgt, lens, *_ = keyframes[-1]
    return loc, tgt, lens
