"""Alat bantu anotasi alpha GT manual.

1) Perbesar crop 4x supaya mudah dicat:
       python scripts/finish_gt.py --prep data/gt_alpha/IMG_1915_crop1_src.png
   -> data/gt_alpha/IMG_1915_crop1_src_x4.png  (800x800, piksel diperbesar tanpa dihaluskan)

2) Setelah mengecat alpha di atasnya (putih = objek, hitam = latar, abu = semi-transparan)
   dan mengekspornya sebagai <nama>_paint.png (800x800):
       python scripts/finish_gt.py data/gt_alpha/IMG_1915_crop1_paint.png
   -> data/gt_alpha/IMG_1915_crop1.png  (200x200 grayscale; INTER_AREA merata-ratakan tiap
      blok 4x4, jadi tepi yang dicat jadi bernilai antara -> alpha pecahan)
   -> outputs/gt_check/IMG_1915_crop1.png  (crop | alpha | overlay, untuk diperiksa)
"""
import argparse
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[1]

ap = argparse.ArgumentParser()
ap.add_argument("path")
ap.add_argument("--prep", action="store_true", help="buat versi 4x dari *_src.png")
a = ap.parse_args()
p = Path(a.path)

if a.prep:
    src = cv2.imread(str(p))
    out = p.with_name(p.stem + "_x4.png")
    cv2.imwrite(str(out), cv2.resize(src, None, fx=4, fy=4, interpolation=cv2.INTER_NEAREST))
    print(out)
else:
    paint = cv2.imread(str(p), cv2.IMREAD_GRAYSCALE)
    assert paint is not None, f"tidak bisa membaca {p}"
    name = p.stem.removesuffix("_paint")
    alpha = cv2.resize(paint, (200, 200), interpolation=cv2.INTER_AREA)
    out = p.with_name(name + ".png")
    cv2.imwrite(str(out), alpha)
    src = cv2.imread(str(p.with_name(name + "_src.png")))
    a3 = cv2.cvtColor(alpha, cv2.COLOR_GRAY2BGR)
    red = np.zeros_like(src)
    red[..., 2] = 255
    ov = (src * (1 - 0.5 * a3 / 255) + red * 0.5 * a3 / 255).astype(np.uint8)
    chk = ROOT / "outputs" / "gt_check"
    chk.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(chk / (name + ".png")), cv2.resize(np.hstack([src, a3, ov]), None, fx=2, fy=2,
                                                       interpolation=cv2.INTER_NEAREST))
    frac = ((alpha > 0) & (alpha < 255)).mean() * 100
    print(f"{out}  |  objek {(alpha > 127).mean() * 100:.1f}%  |  piksel semi-transparan {frac:.1f}%")
    print(f"periksa: {chk / (name + '.png')}")
