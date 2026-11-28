# 75 Detik Keliling Fakta Gila Dunia — 2.5D Hybrid + 3D Blender EEVEE Next

Produksi animasi vertikal **9:16** mengikuti standar skill `3d-cinematic-animation-director`:
- **Audio VO:** `audio/vo_raka_75s.mp3` (68,22s, *Vidi - Energetic Indonesian*, `eleven_multilingual_v2`) + *character-level timestamps* (`vo_raka_75s_timestamps.json`) → timeline penuh **2115 frame @ 30fps (70,50 detik)**.
- **6 Karakter 2.5D Shared Engine + Free-Rig (`characters/`):** Raka, Nuka, Jack, Tashi, Anouk, Haruka — otomatis berotasi 360° mengikuti azimuth kamera 3D Blender dan menghasilkan bayangan 3D nyata.
- **5 Lokasi 3D Real-Reference (`blender_project/`):**
  1. `scene_01_diomede.py` — Little & Big Diomede, Selat Bering, Alaska (Globe Hologram Hook, rumah panggung tebing, Garis Tanggal Internasional neon, SENIN/SELASA, transisi uap termos)
  2. `scene_02_coober.py` — Coober Pedy, Australia Selatan (Gurun 45°C, pipa ventilasi PVC putih, bor opal, *dive-shot* menembus *cutaway* ke kafe gua batu pasir, opal neon melayang)
  3. `scene_03_thimphu.py` — Persimpangan Norzin Lam, Thimphu, Bhutan (Lampu merah komedi dicopot, orbit 360° gardu oktagon kayu berukir, taksi mengerem serempak, bendera doa, Raka kaku meniru)
  4. `scene_04_giethoorn.py` — Desa Giethoorn, Belanda (Kanal bebas mobil, rumah atap jerami *rietdak*, jembatan lengkung kayu, *fluisterboot* listrik, keluarga bebek, lempar paket ke kotak surat)
  5. `scene_05_nara.py` — Taman Nara, Jepang + Outro (Gerbang Torii merah, pagoda Kofuku-ji 5 tingkat, lentera *ishidoro*, gerobak *shika-senbei* Haruka, 3 rusa sika membungkuk serempak, outro rusa iseng menarik jaket Raka)

## Render Otomatis via GitHub Actions
Workflow `.github/workflows/render_preview.yml` merender **5 lokasi secara paralel** di Blender 4.2 LTS (EEVEE Next + Mesa LLVMpipe/Xvfb), lalu menggabungkan video + VO + SFX menjadi:
- `audit-keyframes-5-locations` (12 keyframe HD + *contact sheet* `audit_contact_sheet.png`)
- `preview-75s-9x16-video` (`preview_75s_9x16.mp4`)
