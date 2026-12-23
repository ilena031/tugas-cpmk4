# Logbook

Format: tanggal · yang dicoba · hasil singkat · keputusan berikutnya.

## 2026-12-12
- Dicoba: menghitung penugasan NRP (5054241003 → Track M, Laplacian pyramid, closed-form matting).
  Menyiapkan struktur repositori dan pipeline (dibantu Claude, lihat AI_DECLARATION.md).
  Tes pipeline pada data sintetis.
- Hasil:
- Keputusan berikutnya: tulis HIPOTESIS.md, lalu potret 10 foto + frame NRP + foto acuan.

## 2026-12-15 dan 2026-12-16
- Dicoba: memotret 11 objek + frame NRP + latar kosong; malam (15 Des, lampu kamar) dan siang (16 Des).
- Hasil: 26 foto HEIC dengan EXIF utuh. Belum ada foto acuan yang sah (objek yang sama di lokasi target).
- Keputusan berikutnya: potret foto acuan.

## 2026-12-22
- Dicoba: memotret foto acuan. Percobaan 1 (pompom di karpet 2030/2031, lego di meja 2033/2034)
  tidak dipakai: kamera bergeser, bayangan berubah, pose lego diputar 90°. Percobaan 2: lego di
  depan dinding (2039) + dinding kosong (2040), sumber lego 2032.
- Dicoba: registrasi acuan ke latar (SIFT + afin RANSAC), draf mask GrabCut, adegan s07.
  Hipotesis ditulis dan di-commit (24e9128) sebelum menjalankan run_all.py.
- Hasil: run_all.py berjalan untuk 6 adegan. Ditemukan mask pompom menutup celah anyaman
  (latar asal ikut terpotong) -> mask dibuat ulang dengan --hole-frac 0, run_all.py diulang.
- Keputusan berikutnya: anotasi alpha GT 2 crop, sebar survei (>= 5 responden), analisis kasus gagal.
- Dicoba (revisi setup, setelah run pertama): komposit run pertama terlihat tidak wajar karena
  sudut kamera FG dan latar berbeda (objek difoto dari atas ditempel ke latar yang difoto dari
  depan) dan posisi default menaruh objek di plint/melayang. Latar diganti: s02 -> 1890, s05 -> 2034,
  s06 -> 2031 (semua dari atas); x, y, scale s02-s06 diatur supaya objek duduk di permukaan.
  Hipotesis TIDAK diubah.
- Dicoba: ablation tambahan harm_strength {0, 0.25, 0.5, 0.75, 1} (Laplacian + harmonization),
  karena harmonization strength 1.0 membuat objek di latar polos hampir hilang.
- Hasil: tabel/gambar ada di outputs/ (python run_all.py).
- Keputusan berikutnya: anotasi alpha GT, buat Google Form dari gambar survei baru, tulis kasus gagal.


## 2026-12-23
- Dicoba: anotasi alpha GT 2 crop (Photopea, kanvas 4x, diturunkan ke 200x200 dengan scripts/finish_gt.py).
- Ditemukan: ablation_band crash ("Trimap did not contain background values") karena matting
  hanya di crop 200x200 dan band (satuan px resolusi kerja) dipakai di resolusi asli.
  -> matte_crop(): band dikonversi ke px asli (x3.94), matting di crop yang diperluas.
- Ditemukan: draf mask pompom (selisih dengan latar kosong 1916) ikut memasukkan BAYANGAN objek
  (bayangan tidak ada di latar kosong) -> trimap crop hampir semua "objek pasti", error GT jadi
  rendah semu. Mask dibuat ulang: bobot selisih L 0.15 (--l-weight), ujung tali dikembalikan
  dengan --fg-line, bayangan sela tali-bulu dibuang dengan --bg-poly (lihat scripts/make_masks.sh).
- Hasil: outputs/tables/matte.csv dan ablation_band.csv diperbarui (python run_all.py).
- Dicoba: melengkapi dokumen repositori (izin foto & keterangan frame NRP 22 Des di README.md,
  deklarasi lengkap + 3 contoh kesalahan AI di AI_DECLARATION.md), membuat visualisasi 3 kasus gagal
  + zoom (`scripts/make_failure_cases.py`) dan kolase 10 foto + frame NRP (`scripts/make_collage.py`),
  serta memverifikasi EXIF (`scripts/check_exif.py`: 34 foto utuh) dan CLI live demo (`composite.py`).
- Keputusan berikutnya: isi tabel Hipotesis vs. hasil di HIPOTESIS.md, commit & push ke repo private,
  buat presentasi (.pptx/.pdf) dan video demo <= 8 menit.
