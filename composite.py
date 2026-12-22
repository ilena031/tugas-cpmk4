"""CLI untuk live demo: satu foreground + satu latar -> komposit.

Contoh:
  python composite.py --fg data/raw/boneka.jpg --mask data/mask/boneka.png \
      --bg data/raw/rektorat.jpg --method laplacian --levels 6 --harmonize
  python composite.py --fg in.jpg --trimap tri.png --bg bg.jpg --compare

Ganti satu parameter (permintaan dosen) cukup lewat flag: --levels, --band,
--feather, --strength, --scale, --x/--y.
"""
import os
import sys

# Repo ada di ~/Documents yang disinkron iCloud; cache .pyc di sana bisa "terkunci"
# saat disinkron sehingga import macet. Simpan cache bytecode di luar iCloud.
sys.pycache_prefix = os.path.expanduser("~/.cache/cpmk4-pycache")

import argparse
import time
from pathlib import Path

import numpy as np

from src.io_utils import read_gray, read_rgb, write_rgb
from src.pipeline import composite, matte, place
from src.viz import grid


def parse():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--fg", required=True, help="foto foreground")
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--trimap", help="trimap (hitam=BG, putih=FG, abu=unknown)")
    g.add_argument("--mask", help="mask biner kasar; trimap dibuat otomatis dengan --band")
    p.add_argument("--bg", required=True, help="foto latar target")
    p.add_argument("--band", type=int, default=10, help="lebar unknown (px) jika pakai --mask")
    p.add_argument("--method", choices=["feather", "laplacian"], default="laplacian")
    p.add_argument("--levels", type=int, default=5, help="jumlah level pyramid Laplacian")
    p.add_argument("--feather", type=float, default=2.0, help="sigma feathering (px)")
    p.add_argument("--harmonize", action="store_true", help="aktifkan harmonization Lab")
    p.add_argument("--strength", type=float, default=1.0, help="kekuatan harmonization 0..1")
    p.add_argument("--scale", type=float, default=1.0, help="skala foreground di latar")
    p.add_argument("--angle", type=float, default=0.0, help="putar foreground (derajat, + = CCW)")
    p.add_argument("--x", type=int, help="posisi kiri (default: tengah)")
    p.add_argument("--y", type=int, help="posisi atas (default: menempel bawah)")
    p.add_argument("--max-side", type=int, default=1024, help="perkecil input (closed-form O(N) memori besar)")
    p.add_argument("--compare", action="store_true", help="simpan grid 4 varian (feather/laplacian x harmonize)")
    p.add_argument("--out", default="outputs/demo")
    return p.parse_args()


def main():
    a = parse()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)

    img = read_rgb(a.fg, a.max_side)
    tri_in = read_gray(a.trimap, a.max_side) if a.trimap else None
    mask_in = read_gray(a.mask, a.max_side) if a.mask else None
    for m in (tri_in, mask_in):
        if m is not None and m.shape != img.shape[:2]:
            raise SystemExit(f"Ukuran mask/trimap {m.shape} != foto {img.shape[:2]}")
    bg = read_rgb(a.bg, a.max_side)

    t0 = time.perf_counter()
    alpha, fg_est, tri = matte(img, tri_in, mask_in, a.band)
    t_matte = time.perf_counter() - t0

    h, w = alpha.shape
    x = a.x if a.x is not None else (bg.shape[1] - round(w * a.scale)) // 2
    y = a.y if a.y is not None else bg.shape[0] - round(h * a.scale)
    F, A = place(fg_est, alpha, bg.shape, x, y, a.scale, a.angle)

    kw = dict(levels=a.levels, feather_sigma=a.feather, harm_strength=a.strength)
    t0 = time.perf_counter()
    res = composite(F, A, bg, a.method, a.harmonize, **kw)
    t_comp = time.perf_counter() - t0

    write_rgb(out / "trimap.png", tri)
    write_rgb(out / "alpha.png", alpha)
    write_rgb(out / "composite.png", res)
    unk = np.isclose(tri, 0.5)
    print(f"matting {t_matte:.2f}s | {a.method} harmonize={a.harmonize} {t_comp:.2f}s -> {out}/composite.png")
    print(f"wilayah unknown = {unk.mean() * 100:.1f}% piksel")

    if a.compare:
        imgs, titles = [], []
        for m in ("feather", "laplacian"):
            for hz in (False, True):
                imgs.append(composite(F, A, bg, m, hz, **kw))
                titles.append(f"{m}{' +harm' if hz else ''}")
        # kotak zoom 200x200 di pojok kiri-atas objek (koordinat kanvas latar)
        ys, xs = np.nonzero(A > 0.05)
        x0, y0 = int(xs.min()), int(ys.min())
        zb = (x0, y0, min(200, bg.shape[1] - x0), min(200, bg.shape[0] - y0))
        grid(imgs, titles, out / "compare.png", zoom_box=zb)
        grid([img, tri, alpha], ["input", "trimap", "alpha"], out / "matte.png")
        print(f"grid -> {out}/compare.png, {out}/matte.png")


if __name__ == "__main__":
    main()
