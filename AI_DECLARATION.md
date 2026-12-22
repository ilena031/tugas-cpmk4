# AI Usage Declaration

| Alat | Tujuan | Prompt utama | Bagian dari AI | Yang saya ubah |
|---|---|---|---|---|
| Claude Opus 5.5 (Claude Code), 12 Des 2026 | Membaca soal, merangkum penugasan NRP, membuat kerangka repositori dan kode awal | "siapin struktur repo nya" (setelah meminta rincian tugas CPMK 4) | `src/*.py`, `composite.py`, `run_all.py`, `scripts/*.py`, kerangka README/LOGBOOK/HIPOTESIS | _isi: bagian mana yang Anda baca ulang, tes, ubah, dan alasannya_ |
| Claude Opus 5.5 (Claude Code), 22 Des 2026 | Cek kelengkapan data foto; registrasi foto acuan; draf mask; adegan acuan lego | "cobaa cek lagii" (cek data), "skrgg kerjainn yaaa" | `src/align.py`, `scripts/draft_mask.py`, `scripts/make_masks.sh`, parameter `angle` di `src/pipeline.py`/`composite.py`/`run_all.py`, registrasi di `run_all.py`, adegan `s07_lego_acuan` di `configs/scenes.json`, draf `data/mask/*.png` | _isi sendiri_ |
| Claude Opus 5.5 (Claude Code), 22 Des 2026 (lanjutan) | Memasukkan teks hipotesis saya ke HIPOTESIS.md; perbaikan mask pompom; crop GT; survei | "cobaa kamu tanya tanyaa aja ... nnti kamu tuliss", "ayokk coba selesaiin yang masih belum nnti sama siapinn gform" | `HIPOTESIS.md` (teks dari saya, disalin tanpa diubah; catatan kritik Claude tidak diterapkan), `scripts/make_crop.py` (baca HEIC), `scripts/survey_form.gs`, `src/survey.py`, `make_survey`/`survey_sheet` di `run_all.py`, `--hole-frac 0` untuk IMG_1915, pemilihan latar + x/y/scale baru s02-s06 di `configs/scenes.json`, `ablation_harm` di `run_all.py` | _isi sendiri_ |

## Contoh saran AI yang salah atau kurang tepat (wajib ≥ 1)

> Isi berdasarkan pengalaman Anda sendiri saat memeriksa/menjalankan kode di atas pada data asli.

- **Saran AI:**
- **Cara saya mendeteksi** (tes, visualisasi, dokumentasi):
- **Cara saya memperbaiki:**

## Bagian yang TIDAK dibantu AI

- Foto data (dipotret sendiri).
- Isi HIPOTESIS.md (prediksi dan alasannya; Claude hanya menyalin teks ke file).
- Anotasi alpha GT (data/gt_alpha/*.png), analisis kasus gagal, perbandingan hipotesis vs. hasil.
<!-- Jika teks hipotesis disusun dengan bantuan AI lain, PINDAHKAN baris HIPOTESIS ke tabel di atas. -->
