import base64
import json
import os
import subprocess
import sys

SEGMENTS = [
    (
        "01_opening_diomede",
        "00:00-00:06",
        "Siap keliling lima tempat paling nggak masuk akal di Bumi? Mulai—dari tempat kamu bisa melihat hari esok!",
    ),
    (
        "02_selat_bering",
        "00:06-00:19",
        "Ini Pulau Diomede di Selat Bering. Jarak pulau Amerika dan Rusia di depan sana cuma 3,8 kilometer, tapi terbelah Garis Tanggal Internasional! Jadi saat di sini masih hari Senin, di seberang sana sudah hari Selasa!",
    ),
    (
        "03_coober_pedy",
        "00:19-00:32",
        "Dari beku, terjun ke panas ekstrem 45 derajat di Coober Pedy, Australia! Di permukaan cuma gurun merah kosong, tapi lihat ke bawah tanah—seluruh kota, dari rumah sampai kafe, digali di dalam gua tambang opal biar tetap sejuk!",
    ),
    (
        "04_thimphu_bhutan",
        "00:32-00:45",
        "Pindah ke Thimphu, ibu kota Bhutan. Coba cari lampu merah—nggak ada! Mereka pernah memasangnya, tapi dicopot lagi karena warga lebih suka polisi lalu lintas yang mengatur jalan dengan gerakan tangan elegan seperti konduktor orkestra!",
    ),
    (
        "05_giethoorn_belanda",
        "00:45-00:58",
        "Kalau benci macet, mampir ke Desa Giethoorn di Belanda. Di kawasan intinya sama sekali nggak ada jalan aspal atau mobil! Semua warga, termasuk tukang pos, mengantar paket melintasi jembatan kayu naik perahu listrik super senyap.",
    ),
    (
        "06_taman_nara",
        "00:58-01:10",
        "Terakhir, Taman Nara di Jepang! Lebih dari seribu rusa liar hidup bebas di tengah kota sebagai harta nasional. Uniknya, mereka belajar tata krama lokal—kalau kamu pegang kerupuk khusus, mereka bakal membungkuk sopan dulu sebelum makan!",
    ),
    (
        "07_outro_nara",
        "01:10-01:15",
        "Dunia kita ternyata jauh lebih ajaib dari fiksi, kan? Tempat mana yang paling ingin kamu kunjungi?",
    ),
]

VOICE_ID = "fbWrPiTR3TJJxRSdqryZ"  # Vidi - Energetic Indonesian
MODEL_ID = "eleven_multilingual_v2"

def main():
    speed = float(sys.argv[1]) if len(sys.argv) > 1 else 1.0
    prefix = sys.argv[2] if len(sys.argv) > 2 else "vo_raka_full"

    os.makedirs("audio", exist_ok=True)
    full_text = "\n\n".join(text for _, _, text in SEGMENTS)

    payload = {
        "text": full_text,
        "model_id": MODEL_ID,
        "voice_settings": {
            "stability": 0.42,
            "similarity_boost": 0.80,
            "style": 0.35,
            "use_speaker_boost": True,
            "speed": speed,
        },
    }

    cmd = [
        "npx.cmd",
        "-y",
        "@elevenlabs/cli@latest",
        "text-to-speech",
        "convert_with_timestamps",
        "--voice-id",
        VOICE_ID,
        "--output-format",
        "mp3_44100_128",
        "--format",
        "json",
        "--json",
        "-",
    ]

    print(f"Generating VO with voice={VOICE_ID} ({MODEL_ID})...")
    proc = subprocess.run(
        cmd,
        input=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )

    if proc.returncode != 0:
        print("ERROR:", proc.stderr.decode("utf-8", errors="replace"), file=sys.stderr)
        print("STDOUT:", proc.stdout.decode("utf-8", errors="replace")[:1000], file=sys.stderr)
        sys.exit(proc.returncode)

    data = json.loads(proc.stdout.decode("utf-8"))
    audio_b64 = data.get("audio_base64")
    if not audio_b64:
        print("Missing audio_base64 in response:", list(data.keys()), file=sys.stderr)
        sys.exit(1)

    mp3_path = os.path.join("audio", f"{prefix}.mp3")
    with open(mp3_path, "wb") as f:
        f.write(base64.b64decode(audio_b64))

    alignment = data.get("alignment") or data.get("normalized_alignment") or {}
    chars = alignment.get("characters", [])
    starts = alignment.get("character_start_times_seconds", [])
    ends = alignment.get("character_end_times_seconds", [])
    aligned_str = "".join(chars)

    # Locate each segment in aligned string
    segment_timings = []
    search_pos = 0
    for seg_id, target_range, text in SEGMENTS:
        # Match first 20 chars and last 15 chars to be resilient to normalization (e.g. 3,8 / 45)
        seg_prefix = text[:18]
        seg_suffix = text[-15:]
        idx_start = aligned_str.find(seg_prefix, search_pos)
        if idx_start == -1:
            idx_start = search_pos
        idx_end = aligned_str.find(seg_suffix, idx_start)
        if idx_end != -1:
            idx_end = idx_end + len(seg_suffix) - 1
        else:
            idx_end = min(len(chars) - 1, idx_start + len(text))

        t_start = starts[idx_start] if idx_start < len(starts) else 0.0
        t_end = ends[idx_end] if idx_end < len(ends) else (ends[-1] if ends else 0.0)
        search_pos = idx_end + 1
        segment_timings.append(
            {
                "id": seg_id,
                "target": target_range,
                "start_sec": round(t_start, 3),
                "end_sec": round(t_end, 3),
                "duration_sec": round(t_end - t_start, 3),
                "text": text,
            }
        )

    total_duration = round(ends[-1], 3) if ends else 0.0
    ts_out = {
        "voice_id": VOICE_ID,
        "voice_name": "Vidi - Energetic Indonesian",
        "model_id": MODEL_ID,
        "total_duration_sec": total_duration,
        "segments": segment_timings,
        "alignment": alignment,
    }
    ts_path = os.path.join("audio", f"{prefix}_timestamps.json")
    with open(ts_path, "w", encoding="utf-8") as f:
        json.dump(ts_out, f, ensure_ascii=False, indent=2)

    print(f"Saved MP3: {os.path.abspath(mp3_path)} ({os.path.getsize(mp3_path)} bytes)")
    print(f"Saved Timestamps: {os.path.abspath(ts_path)}")
    print(f"Total Audio Duration: {total_duration:.2f}s")
    print("\n--- Segment Timings ---")
    for seg in segment_timings:
        print(
            f"{seg['id']:22s} | target {seg['target']} | actual {seg['start_sec']:6.2f}s - {seg['end_sec']:6.2f}s ({seg['duration_sec']:5.2f}s)"
        )

if __name__ == "__main__":
    main()
