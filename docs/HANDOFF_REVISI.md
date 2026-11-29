# HANDOFF — Revisi Set Dressing 5 Lokasi + Outro (Blender 4.2 EEVEE Next, 9:16)

> Baca file ini PERTAMA di percakapan baru. Ini pengganti riwayat chat panjang.

## Status
| # | Lokasi | File | Frame | Status | Commit |
|---|---|---|---|---|---|
| 1 | Diomede | `blender_project/scene_01_diomede.py` | 0..512 | ✅ Approved | `050a33f`, `add5fc2` |
| 2 | Coober Bar (Opal Cafe) | `blender_project/scene_02_coober.py` | 720..862 | ✅ Approved | `65dba79`, `c65072c`, `7a35c10` |
| 3 | Thimphu | `blender_project/scene_03_thimphu.py` | 862..1202 | ✅ Approved | `c72ddb8`, `dea7d1d` |
| 4 | Giethoorn | `blender_project/scene_04_giethoorn.py` | 1202..1542 | ⏳ Menunggu approval render CI | `110f0b3` |
| 5 | Nara | `blender_project/scene_05_nara.py` | 1542..2115 | ⬜ Berikutnya | — |
| 6 | Outro | (tentukan saat giliran) | — | ⬜ | — |

Repo: https://github.com/Genesys-ux/newSkill (branch `main`). 30 fps, total 2115 frame (VO 68.8s).

## Aturan Keras (semua lokasi)
1. SATU lokasi per giliran. Jangan sentuh file scene lokasi lain.
2. JANGAN ubah timing, keyframe aksi utama, kamera/cut, durasi. Hanya: material, set dressing, lighting, AO/shadow, koreksi clipping.
3. Gaya stylized-toon halus selaras karakter (kuning/hitam). Jangan campur noise realistis dengan low-poly datar. "Budget kontras": karakter > signage > props > latar.
4. Aset baru → collection `SD_<Lokasi>`, nama berprefix `SD_`.
5. Reversibel: jangan hapus objek lama → `_hide_reversible(obj)` (hide_render+hide_viewport) + parameter `build_scene(..., enable_sd_upgrade=True)`.
6. HANYA GLB yang di-track Git (cek: `python scripts/check_tracked_glbs.py <scene.py>`). GLB untracked = CI gagal `FileNotFoundError`.
7. Standar material: base color + noise 2 skala, bump kecil, roughness variation (ColorRamp), edge wear ringan (Bevel/Pointiness), AO.
8. Font signage: preset satu font rounded-bold OFL (sudah dipakai di Diomede/Coober; preset "FAKTA GILA DUNIA!" untuk Outro sudah disiapkan — terapkan saat Outro).
9. Laporan: apa yang diubah, tabel clipping BEFORE/AFTER (angka nyata dari Blender), link Actions. Lalu TUNGGU approval.

## Lingkungan
- Windows, PowerShell 5.1 (tanpa `&&` → pakai `; if ($LASTEXITCODE -eq 0) { ... }`). Skrip panjang → tulis file `.py`, jangan inline.
- Blender lokal: `C:\Program Files\Blender Foundation\Blender 4.2\blender.exe` — TIDAK bisa render (tanpa OpenGL). Lokal hanya build + audit BVH/raycast.
- Render PNG lewat GitHub Actions (`.github/workflows/render_preview.yml`, job `audit_keyframes`, artefak `audit-keyframes-5-locations`). Push ke `main` memicu workflow. Jangan pasang timer polling.

## Perintah Standar (HEMAT TOKEN — selalu pakai wrapper)
```powershell
# Audit clipping (log penuh ke file, yang tampil hanya ringkasan PASS/FAIL)
python scripts/quiet_blender.py --log build/logs/clip_<loc>.log -- --python scripts/check_clipping.py -- --scene scene_05_nara --step 2 --label AFTER --out-json build/logs/<loc>_after.json
# Baseline BEFORE: tambahkan --no-sd dan --label BEFORE
# Cek GLB tracked
python scripts/check_tracked_glbs.py blender_project/scene_05_nara.py
# Contact sheet (lokal smoke test / CI)
python scripts/stitch_before_after.py --scene <scene> --frames <f1,f2> --dir <png_dir> --clipping-json <json>
```
- `check_clipping.py` punya `run_<lokasi>_audit` untuk diomede/coober/thimphu/giethoorn. **Nara belum ada** → tambahkan `run_nara_audit` (pola sama dengan `run_giethoorn_audit`, baris ~1279) + dispatch di `main`.
- `stitch_before_after.py` perlu cabang `scene_05_nara` (contoh: `_build_giethoorn_clipping_rows`).
- Workflow: ganti langkah "Render Giethoorn Verification Frames" menjadi Nara (`--mode verify_location --scene scene_05_nara --frames <...>`).
- Dry-run BEFORE reversibilitas (butuh `single_frame_override` agar tak butuh sprite lengkap):
  `blender -b --python-expr "import sys; sys.path.insert(0,'blender_project'); import scene_05_nara as m; m.build_scene(frames_for_sprites=[F], single_frame_override=F, enable_sd_upgrade=False); print('BEFORE_REVERSIBLE_OK')"`

## Pelajaran Penting
- Giethoorn: audit BEFORE menemukan bug nyata (kaki menembus bangku, NPC tenggelam 4 cm, bebek tumpuk, paket menyerempet kotak pos) → selalu jalankan baseline BEFORE dulu.
- Grounding karakter: snap via raycast ke mesh permukaan (`_raycast_z`), jangan hardcode z.
- Thimphu CI pernah gagal karena GLB untracked (`Stop sign.glb`) → solusi: properti prosedural.

## Tips Hemat Token untuk Agent
- Jangan baca seluruh file scene (60–90 KB); pakai `Select-String` untuk lokasi baris, lalu baca rentang sempit.
- Jangan jalankan Blender tanpa `quiet_blender.py`.
- Buka gambar contact sheet hanya bila perlu.
- Laporan ringkas: daftar perubahan + tabel A–E.
