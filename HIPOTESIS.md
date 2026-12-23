# Hipotesis

> Tulis SENDIRI dan commit SEBELUM menjalankan eksperimen pada data personal.
> Tanggal commit file ini jadi bukti (rubrik K3). Jangan diedit setelah ada hasil;
> perbandingan dengan hasil ditulis di bagian bawah atau di laporan.

Tanggal ditulis: 2026-12-22

## H1 — Feathering vs. Laplacian pyramid blending

Laplacian pyramid blending diprediksi unggul dibanding feathering, terutama pada kondisi perbedaan pencahayaan atau warna latar yang cukup jauh (misalnya siang ke malam atau lampu malam ke siang) serta latar bertekstur. Alasannya, Laplacian pyramid memisahkan citra ke beberapa pita frekuensi sehingga komponen frekuensi rendah (pencahayaan/warna) dicampur secara perlahan, sementara frekuensi tinggi (detail tepi) tetap tajam dan tidak ikut kabur. Sebaliknya, pada latar yang sangat polos, perbedaan Laplacian dengan feathering diprediksi tidak terlalu mencolok, dan jika jumlah level piramida terlalu kecil, objek tetap akan terlihat seperti ditempel (cut-out).

## H2 — Pengaruh harmonization Lab

Harmonization Lab (pencocokan mean dan std per kanal) diprediksi paling menaikkan realisme ketika perbedaan pencahayaan atau suhu warna (tint) antara foreground dan background sangat kontras—seperti objek malam dengan lampu kekuningan ke latar siang (`s04_pengharum_malam_ke_siang`) atau objek siang ke latar malam (`s02`, `s03`)—serta membantu sedikit menyelaraskan tone saat pencahayaan hampir sama (`s07_lego_acuan`).
Namun, harmonization diprediksi justru merusak hasil pada kondisi:

- warna dominan latar menarik warna asli objek secara tidak wajar (*color shift*), terutama pada objek yang memang seharusnya mencolok/kontras dari latar;
- latar sangat polos/homogen dengan deviasi standar (`std`) kecil (seperti dinding), sehingga kontras warna objek ikut menyusut menjadi pucat/flat;
- latar terlalu gelap (adegan malam), sehingga objek ikut menjadi terlalu gelap dan kehilangan detail.

## H3 — Closed-form matting pada tepi halus

Closed-form matting diprediksi menghasilkan alpha matte yang baik pada objek bertepi halus seperti bulu pompom (`s02_pompom_siang_ke_malam`) dan daun tanaman (`s03_tanaman_siang_ke_malam`) selama warna foreground dan background asal cukup kontras.
Asumsi *color line* (warna FG dan BG masing-masing membentuk satu garis lurus di jendela lokal 3×3) diprediksi gagal pada:

- objek transparan/refraktif seperti botol transparan (`s06_botol_transparan`) dan bagian bulan transparan pada lego (`s07_lego_acuan`), karena warna latar belakang menembus objek sehingga tidak memenuhi model komposit linear standar;
- latar asal yang bermotif/ramai seperti pada `s05_jepit_malam_ke_siang`, karena variasi warna latar dalam jendela 3×3 terlalu kompleks untuk direpresentasikan oleh satu garis warna.

## H4 — Ablation (parameter yang divariasikan: `levels` Laplacian dan `band` trimap)

- **`levels` (`2, 4, 6, 8`):** Kurva metrik (PSNR/SSIM) diprediksi berbentuk U terbalik atau naik lalu melandai. Pada `levels=2`, hasilnya masih kasar mendekati feathering; pada nilai menengah (`4`–`6`), transisi pencahayaan makin mulus sehingga metrik optimal; sedangkan pada `levels=8`, metrik mulai melandai atau menurun karena potensi *color bleeding* warna latar ke dalam objek atau sudah mentok oleh ukuran citra.
- **`band` trimap (`5, 10, 20, 40` px):** Kurva error alpha (SAD/MSE) diprediksi berbentuk huruf U. Pada `band=5`, area *unknown* terlalu sempit sehingga detail tepi halus (bulu/daun) berisiko terpotong; pada `band=10`–`20`, error mencapai titik optimal; sedangkan pada `band=40`, area *unknown* terlalu luas sehingga solver *closed-form* lebih rentan bocor/noise.

---

## Hipotesis vs. hasil 


| Hipotesis | Benar/Salah | Bukti (tabel/gambar) | Mengapa |
|---|---|---|---|
| H1 | Sebagian benar | `outputs/tables/methods.csv`, `outputs/tables/survey_votes.csv`, `outputs/scenes/s07_lego_acuan/grid.png` | Secara kuantitatif di `s07`, Laplacian unggul dari Feathering (PSNR 23.65 vs 22.98, LPIPS 0.232 vs 0.245). Namun secara subjektif responden justru memilih Feathering (31 vs 10 suara) karena Laplacian menimbulkan halo/blur tipis di tepi objek. |
| H2 | Sebagian benar (efek merusak terbukti kuat) | `outputs/tables/lab_gap.csv`, `outputs/tables/ablation_harm.csv`, `outputs/tables/survey_votes.csv`, `outputs/scenes/s07_lego_acuan/grid.png` | Selisih statistik Lab turun mendekati 0, tetapi di `strength=1.0` objek di latar polos/gelap menjadi pudar/abu-abu (PSNR `s07` turun ke 20.61, LPIPS 0.279, survei hanya 1/42 suara). Harmonization baru menaikkan PSNR saat parsial (`strength=0.25` -> PSNR 25.06). |
| H3 | Sebagian benar | `outputs/tables/matte.csv`, `outputs/scenes/s02_pompom_siang_ke_malam/gtcrop_IMG_1915_crop1.png`, `outputs/scenes/s03_tanaman_siang_ke_malam/gtcrop_IMG_1902_crop1.png` | Pada tepi daun (`s03`) alpha cukup baik (MSE 0.048, SAD 3.86k), tetapi pada pompom (`s02`, MSE 0.218, SAD 7.84k) error besar muncul di tali toska yang masuk wilayah *unknown* trimap, ditambah efek kotak-kotak akibat upscale dari resolusi kerja 1024 px. |
| H4 | Sebagian salah | `outputs/figures/ablation_levels.png`, `outputs/figures/ablation_band.png` | (1) `levels` tidak berbentuk U terbalik: PSNR/SSIM naik terus sampai `levels=8` (22.94 -> 24.38), sementara LPIPS melandai di 6 -> 8. (2) `band` tidak berbentuk U: SAD naik terus karena jumlah piksel *unknown* bertambah saat band melebar, sedangkan MSE terbaik justru di `band=5` (`s02`) atau `band=40` (`s03`). |
