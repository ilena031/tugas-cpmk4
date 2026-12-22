# Tugas CPMK 4 — Matting & Compositing

EA234503 Visi Komputer · Track M · Tenggat 23 Des 2026, 23.59 WIB

## Penugasan NRP

NRP **5054241003** → D1 = 3, D2 = 0, D3 = 0

| Digit | Aturan | Metode |
|---|---|---|
| D1 = 3 | ganjil | Track M: Matting & Compositing |
| D2 = 0 | 0 mod 3 = 0 | Laplacian pyramid blending, implementasi sendiri (`src/blending.py`) |
| D3 = 0 | 0 mod 2 = 0 | Closed-form matting (pymatting) dengan trimap buatan sendiri |

Yang dibandingkan: alpha blending/feathering (baseline) vs. Laplacian pyramid blending,
masing-masing dengan dan tanpa harmonization Lab (mean + std per kanal).

## Struktur

```
composite.py          CLI live demo: path foto + mask/trimap + latar sebagai argumen
run_all.py            reproduksi semua tabel dan gambar ke outputs/
configs/scenes.json   daftar adegan: fg, mask/trimap, bg, posisi, foto acuan, crop GT
src/
  align.py            registrasi foto acuan ke latar kosong (SIFT + afin RANSAC)
  matting.py          trimap dari mask, closed-form matting, estimasi foreground
  blending.py         alpha blending + Laplacian pyramid (REDUCE/EXPAND/rekonstruksi sendiri)
  harmonize.py        transfer statistik Lab
  pipeline.py         matting -> tempel -> harmonization -> blending
  metrics.py          SAD/MSE alpha, PSNR/SSIM/LPIPS, selisih statistik Lab
  viz.py              grid + zoom, grafik ablation
scripts/
  check_exif.py       verifikasi EXIF foto di data/raw/
  make_crop.py        potong crop 200x200 untuk anotasi alpha manual
  draft_mask.py       draf mask GrabCut (dari latar kosong atau kotak), untuk diperiksa manual
  make_masks.sh       perintah draft_mask untuk semua foreground di config
data/
  raw/                foto asli + frame NRP (EXIF utuh)
  mask/, trimap/      mask/trimap buatan sendiri (ukuran sama dengan foto asli)
  gt_alpha/           anotasi alpha manual crop 200x200
  reference/          foto objek yang benar-benar dipotret di lokasi target
  ext/                data eksternal (berawalan ext_), hanya pembanding
```

## Menjalankan

```bash
# venv di LUAR folder yang disinkron iCloud/Drive (sinkronisasi bikin import macet)
python3 -m venv ~/.venvs/cpmk4 && source ~/.venvs/cpmk4/bin/activate
pip install -r requirements.txt
python scripts/check_exif.py
PY=python bash scripts/make_masks.sh      # draf mask -> data/mask/, periksa outputs/mask_check/
python run_all.py
```

Foto asli berformat HEIC (iPhone 11) dibaca lewat `pillow-heif`; di macOS tanpa paket itu
otomatis dikonversi dengan `sips` ke `outputs/cache/`.

Bobot LPIPS (AlexNet) diunduh otomatis oleh paket `lpips`/torchvision saat pertama
dijalankan; tidak di-commit. Seed: 4003.

Demo dengan input baru:

```bash
python composite.py --fg FOTO.jpg --mask MASK.png --bg LATAR.jpg --method laplacian --levels 6 --harmonize --compare
```

Parameter yang bisa diubah: `--levels`, `--band`, `--feather`, `--strength`, `--scale`, `--angle`, `--x/--y`,
`--max-side`. Hasil ada di `outputs/demo/`.

## Data

- Foto acuan (`data/reference/`) harus satu framing dengan foto latar kosong: tripod/HP
  tidak digeser, potret latar kosong lalu potret lagi dengan objek di tempatnya.
  Atur `x, y, scale` di config supaya posisi objek di komposit cocok dengan foto acuan.
- Mask/trimap dibuat di resolusi foto asli. Trimap: hitam = latar, putih = objek, abu = unknown.
- Foto mengandung EXIF (termasuk GPS jika aktif), jadi repositori ini **private** dan
  hanya dibagikan ke dosen.

## Pernyataan izin

<!-- Isi jika ada orang lain di foto: nama/inisial, foto mana, izin diberikan tanggal berapa. -->
Tidak ada orang lain di foto. / Orang di foto `...` sudah memberi izin pada tanggal `...`.

## Daftar foto

| File | Isi | Kondisi sulit | Frame NRP |
|---|---|---|---|
| | | tepi halus / beda pencahayaan | |
