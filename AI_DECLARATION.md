# AI Usage Declaration

| Alat | Tujuan | Prompt utama | Bagian dari AI | Yang saya ubah |
|---|---|---|---|---|
| Claude Opus 5.5 (Claude Code), 12 Des 2026 | Membaca soal, merangkum penugasan NRP, membuat kerangka repositori dan kode awal | "siapin struktur repo nya" (setelah meminta rincian tugas CPMK 4) | `src/*.py`, `composite.py`, `run_all.py`, `scripts/*.py`, kerangka README/LOGBOOK/HIPOTESIS | Membaca ulang struktur kode, menjalankan pengecekan EXIF & pipeline pada data pribadi, serta menyusun sendiri isi hipotesis dan analisis |
| Claude Opus 5.5 (Claude Code), 22 Des 2026 | Cek kelengkapan data foto; registrasi foto acuan; draf mask; adegan acuan lego | "cobaa cek lagii" (cek data), "skrgg kerjainn yaaa" | `src/align.py`, `scripts/draft_mask.py`, `scripts/make_masks.sh`, parameter `angle` di `src/pipeline.py`/`composite.py`/`run_all.py`, registrasi di `run_all.py`, adegan `s07_lego_acuan` di `configs/scenes.json`, draf `data/mask/*.png` | Memeriksa visualisasi registrasi dan `outputs/mask_check/`, mendeteksi error registrasi homography & bayangan pada mask pompom, lalu meminta perbaikan metode ke affine RANSAC dan penyesuaian mask |
| Claude Opus 5.5 (Claude Code), 22 Des 2026 (lanjutan) | Memasukkan teks hipotesis saya ke HIPOTESIS.md; perbaikan mask pompom; crop GT; survei | "cobaa kamu tanya tanyaa aja ... nnti kamu tuliss", "ayokk coba selesaiin yang masih belum nnti sama siapinn gform" | `HIPOTESIS.md` (teks dari saya, disalin tanpa diubah; catatan kritik Claude tidak diterapkan), `scripts/make_crop.py` (baca HEIC), `scripts/survey_form.gs`, `src/survey.py`, `make_survey`/`survey_sheet` di `run_all.py`, `--hole-frac 0` untuk IMG_1915, pemilihan latar + x/y/scale baru s02-s06 di `configs/scenes.json`, `ablation_harm` di `run_all.py` | Membuat anotasi alpha GT manual (`data/gt_alpha/*.png`), memeriksa trimap/crop di `outputs/gt_check/`, menyebarkan survei ke 7 responden, mengekspor `responses.csv`, dan memverifikasi `outputs/tables/survey_votes.csv` |
| Antigravity (Gemini), 22–23 Des 2026 | Diskusi pemahaman materi teori (blending, harmonization, matting, ablation), merangkum angka mentah dari `outputs/tables/`, membuat skrip visualisasi zoom 3 kasus gagal (`scripts/make_failure_cases.py`) & kolase data (`scripts/make_collage.py`), serta merapikan `README.md`, `LOGBOOK.md`, & `AI_DECLARATION.md` | "cobaa bantu aku untuk bikin hipotesisnyaa dongg", "cobaa kamu kasihh aku pertanyaan...", "minta toong bantuu lengkapi repositorii dlu" | Panduan teori, galeri visual hasil untuk ditinjau, `scripts/make_failure_cases.py`, `scripts/make_collage.py`, pembaruan `README.md`, `LOGBOOK.md`, dan `AI_DECLARATION.md` | Memilih sendiri prediksi hipotesis (H1–H4), menentukan sendiri kesimpulan hipotesis vs. hasil, memilih & menganalisis 3 kasus gagal, serta memverifikasi isi `README.md`, `LOGBOOK.md`, `AI_DECLARATION.md`, dan gambar visualisasi |

## Contoh saran AI yang salah atau kurang tepat (wajib ≥ 1)

1. **Registrasi foto acuan dengan homography meleset jauh**
   - **Saran AI:** Menggunakan estimasi homography untuk mensejajarkan foto acuan (`IMG_2039`) ke latar kosong (`IMG_2040`).
   - **Cara saya mendeteksi:** Memeriksa visualisasi hasil registrasi dan residual posisi; terlihat hasil meleset hingga ~318 px.
   - **Cara saya memperbaiki:** Mengganti metode registrasi di `src/align.py` dari homography menjadi estimasi transformasi **affine RANSAC**, lalu memverifikasi ulang hasil kesejajarannya.

2. **Mask GrabCut pada pompom ikut memasukkan bayangan**
   - **Saran AI:** Draf mask otomatis GrabCut untuk `IMG_1915` (pompom).
   - **Cara saya mendeteksi:** Memeriksa tampilan trimap pada `outputs/scenes/s02_pompom_siang_ke_malam/gtcrop_IMG_1915_crop1.png` dan `outputs/mask_check/IMG_1915.jpg`.
   - **Cara saya memperbaiki:** Menyesuaikan parameter pembuatan mask (`--hole-frac 0` untuk `IMG_1915`) dan mengecek ulang hasilnya di `outputs/mask_check/`.

3. **`scripts/make_crop.py` tidak bisa membaca foto asli berformat HEIC**
   - **Saran AI:** Skrip awal `scripts/make_crop.py` menggunakan pembacaan citra standar yang gagal membuka file `.HEIC` dari iPhone.
   - **Cara saya mendeteksi:** Terjadi error saat menjalankan `scripts/make_crop.py` langsung pada foto asli di `data/raw/`.
   - **Cara saya memperbaiki:** Memperbarui `scripts/make_crop.py` agar menggunakan loader HEIC (`pillow-heif` / konversi `sips` di macOS) seperti modul `src/io_utils.py`.

## Bagian yang TIDAK dibantu AI

- Foto data (dipotret sendiri).
- Anotasi alpha GT manual (`data/gt_alpha/*.png`) dan penyebaran survei responden.
- Keputusan & penulisan akhir hipotesis (`HIPOTESIS.md`), analisis 3 kasus gagal, perbandingan hipotesis vs. hasil, dan interpretasi ablation.
