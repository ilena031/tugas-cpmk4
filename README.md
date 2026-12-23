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
demo_cpmk4.ipynb      notebook interaktif untuk live demo, visualisasi pyramid, & rekap hasil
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
  make_failure_cases.py  visualisasi + zoom 3 kasus gagal ke outputs/figures/
  make_collage.py     kolase 10 foto objek + frame NRP ke outputs/figures/data_collage.png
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
- Mask = draf GrabCut dari `scripts/make_masks.sh`, diperiksa di `outputs/mask_check/`; trimap dibuat
  sendiri dari mask oleh `trimap_from_mask` (erosi/dilasi, lebar `band`).
- Alpha GT: crop 200x200 dari `scripts/make_crop.py`, dianotasi manual (`data/gt_alpha/`).

## Survei subjektif

`run_all.py` membuat `outputs/survey/form/Gambar_<n>.jpg` (4 versi A-D per adegan, urutan diacak dengan
seed tetap; kunci di `KUNCI_jangan_dibagikan.csv`, jangan dibagikan). Form dibuat dengan
`scripts/survey_form.gs` (Google Apps Script; petunjuk di kepala file). Jawaban diekspor sebagai CSV ke
`data/survey/responses.csv`; `run_all.py` lalu menulis `outputs/tables/survey_votes.csv`.
- Foto mengandung EXIF (termasuk GPS jika aktif), jadi repositori ini **private** dan
  hanya dibagikan ke dosen.

## Pernyataan izin

Tidak ada orang lain di foto (semua foto hanya berisi benda/objek pribadi).

## Daftar foto

Malam = 15 Des 2026 ±22.25 WIB (lampu kamar, kekuningan); siang = 16 Des 2026 ±11.50 WIB;
22 Des 2026 ±11.51–12.01 WIB. Waktu dan GPS tercatat di EXIF (`python scripts/check_exif.py`).

| File | Isi | Kondisi sulit / peran | Frame NRP |
|---|---|---|---|
| IMG_1886 | Buku NLC (malam) | — | IMG_1887 |
| IMG_1890 | Jepit rambut bersayap, kain kotak-kotak (malam) | detail berlubang, latar bermotif; FG s05, BG s02 | IMG_1889 |
| IMG_1892 | Case earbuds, latar anyaman (malam) | latar bertekstur | IMG_1893 |
| IMG_1894 / 1896 | Pengharum / latar kosong (malam) | beda pencahayaan: FG s04, BG s03 | IMG_1895 |
| IMG_1898 | Kabel charger, latar biru (malam) | objek tipis | IMG_1899 |
| IMG_1902 / 1905 | Tanaman artifisial / latar kosong (siang) | daun; FG s03, BG s04 | IMG_1904 |
| IMG_1907 | Dinding kosong (siang) | tambahan, tidak dipakai di adegan | IMG_1904 (lokasi sama) |
| IMG_1910 | Stik diffuser + remote (siang) | objek tipis | IMG_1909 |
| IMG_1911 / 1912 | Sisir / latar kosong (siang) | gigi sisir tipis | IMG_1913 |
| IMG_1915 / 1916 | Pompom berbulu + lanyard / latar kosong (siang) | **tepi halus (bulu)**; FG s02, GT alpha | IMG_1914 |
| IMG_1917 / 1919 | Botol micellar transparan / latar kosong (siang) | transparan; FG s06 | IMG_1918 |
| IMG_2030 / 2031 | Pompom di karpet / karpet kosong (22 Des) | 2031: BG s06 | Tidak ada (lupa dipotret pada sesi 22 Des; lokasi dan waktu tetap tercatat di EXIF) |
| IMG_2032 | Lego, di atas kain daun, redup (22 Des) | FG s07 | Tidak ada (lupa dipotret pada sesi 22 Des; lokasi dan waktu tetap tercatat di EXIF) |
| IMG_2033 / 2034, 2035 | Lego di meja putih / meja kosong (22 Des) | 2034: BG s05 | Tidak ada (lupa dipotret pada sesi 22 Des; lokasi dan waktu tetap tercatat di EXIF) |
| IMG_2039 / 2040 | Lego di depan dinding / dinding kosong (22 Des) | **foto acuan** s07 | Tidak ada (lupa dipotret pada sesi 22 Des; lokasi dan waktu tetap tercatat di EXIF) |
