"""Potong crop 200x200 dari foto ASLI (resolusi penuh) untuk dianotasi alpha-nya secara manual.

    python scripts/make_crop.py data/raw/IMG_1915.HEIC 1560 1220 --name IMG_1915_crop1

Dibaca dengan src.io_utils.read_rgb (HEIC + orientasi EXIF), jadi koordinatnya sama dengan
yang dipakai run_all.py saat mengevaluasi crop.

Hasil: data/gt_alpha/<name>_src.png -> anotasi alpha manual (putih = objek, hitam = latar,
abu = semi-transparan), simpan grayscale 200x200 sebagai data/gt_alpha/<name>.png.
Lalu tulis {"gt": ..., "box": [x, y, 200, 200]} di gt_crops adegan di configs/scenes.json.
"""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.pycache_prefix = str(Path.home() / ".cache" / "cpmk4-pycache")
sys.path.insert(0, str(ROOT))
from src.io_utils import read_rgb, write_rgb  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("image")
ap.add_argument("x", type=int)
ap.add_argument("y", type=int)
ap.add_argument("--size", type=int, default=200)
ap.add_argument("--name", required=True)
a = ap.parse_args()

img = read_rgb(a.image)
crop = img[a.y:a.y + a.size, a.x:a.x + a.size]
assert crop.shape[:2] == (a.size, a.size), "crop keluar batas foto"
out = ROOT / "data" / "gt_alpha" / f"{a.name}_src.png"
write_rgb(out, crop)
print(f"{out}  |  box untuk config: [{a.x}, {a.y}, {a.size}, {a.size}]")
