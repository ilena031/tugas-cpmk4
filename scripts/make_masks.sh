#!/usr/bin/env bash
# Draf mask GrabCut untuk semua foreground di configs/scenes.json.
# Hasil WAJIB diperiksa di outputs/mask_check/ dan dirapikan manual bila perlu.
# Koordinat --rect / --bg-poly dalam piksel citra yang diperkecil ke 1024 px.
set -e
cd "$(dirname "$0")/.."
PY=${PY:-python}
# dengan foto latar kosong (framing sama) -> selisih warna jadi inisialisasi
$PY scripts/draft_mask.py IMG_1915 --plate IMG_1916 --min-frac 0.01 --hole-frac 0   # pompom: celah anyaman = latar
$PY scripts/draft_mask.py IMG_1894 --plate IMG_1896 --min-frac 0.01   # pengharum
# dinding polos (fitur terlalu sedikit untuk registrasi) / tanpa latar kosong -> kotak
$PY scripts/draft_mask.py IMG_1902 --rect 345 218 350 475 --min-frac 0.01                   # tanaman
$PY scripts/draft_mask.py IMG_1917 --rect 55 360 690 312 --min-frac 0.01 --hole-frac 0.2    # botol
$PY scripts/draft_mask.py IMG_1890 --rect 300 220 520 540                                   # jepit
$PY scripts/draft_mask.py IMG_2032 --rect 50 330 520 470 \
    --bg-poly 452 488 528 486 560 488 560 556 520 556 516 512 500 503 470 503 452 500      # lego
