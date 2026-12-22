"""Potong crop 200x200 dari foto ASLI (resolusi penuh) untuk dianotasi alpha-nya secara manual.

    python scripts/make_crop.py data/raw/boneka.jpg 1200 800 --name s01_crop1

Hasil: data/gt_alpha/s01_crop1_src.png  -> buka di GIMP/Photoshop/Krita, buat layer alpha
       (putih = objek, hitam = latar, abu = semi-transparan), simpan grayscale sebagai
       data/gt_alpha/s01_crop1.png. Lalu tulis box [x, y, 200, 200] di configs/scenes.json.
"""
import argparse
from pathlib import Path

import cv2

ROOT = Path(__file__).resolve().parents[1]

ap = argparse.ArgumentParser()
ap.add_argument("image")
ap.add_argument("x", type=int)
ap.add_argument("y", type=int)
ap.add_argument("--size", type=int, default=200)
ap.add_argument("--name", required=True)
a = ap.parse_args()

img = cv2.imread(a.image)
crop = img[a.y:a.y + a.size, a.x:a.x + a.size]
assert crop.shape[:2] == (a.size, a.size), "crop keluar batas foto"
out = ROOT / "data" / "gt_alpha" / f"{a.name}_src.png"
cv2.imwrite(str(out), crop)
print(f"{out}  |  box untuk config: [{a.x}, {a.y}, {a.size}, {a.size}]")
