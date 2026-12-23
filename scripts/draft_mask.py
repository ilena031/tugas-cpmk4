"""Draf mask biner objek (putih = objek) dengan GrabCut, untuk DIPERIKSA dan dirapikan
manual sebelum dipakai. Mask ini kasar; tepi halusnya dikerjakan closed-form matting
lewat trimap (band unknown) — mask tidak perlu sempurna di rambut/bulu.

Dua mode inisialisasi GrabCut:
  1. --plate FOTO_LATAR_KOSONG  (framing sama): latar kosong disejajarkan ke foto objek,
     selisih warna besar -> "mungkin objek", selisih sangat kecil -> "pasti latar".
  2. --rect x y w h  (koordinat citra yang sudah diperkecil ke --work px): di luar kotak
     = pasti latar.

    python scripts/draft_mask.py IMG_1915 --plate IMG_1916
    python scripts/draft_mask.py IMG_1890 --rect 120 60 560 600

Hasil: data/mask/<nama>.png (resolusi penuh) + outputs/mask_check/<nama>.jpg (overlay
merah untuk diperiksa). Rapikan di Photopea/GIMP bila ada bagian yang salah.
"""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.pycache_prefix = str(Path.home() / ".cache" / "cpmk4-pycache")
sys.path.insert(0, str(ROOT))

import cv2  # noqa: E402
import numpy as np  # noqa: E402

from src.align import align_to  # noqa: E402
from src.io_utils import read_rgb, write_rgb  # noqa: E402

RAW = ROOT / "data" / "raw"


def find(name):
    return next(RAW.glob(f"{name}.*"))


def init_from_plate(img, plate, hi, lo, l_weight=1.0):
    plate, _, info = align_to(plate, img)
    print(f"  registrasi latar kosong: {info}")
    lab = lambda x: cv2.cvtColor(x, cv2.COLOR_RGB2LAB)
    diff = lab(img) - lab(plate)
    # bayangan yang dijatuhkan objek (tidak ada di latar kosong) terutama menurunkan L,
    # warna a,b nyaris tetap -> l_weight < 1 supaya bayangan tidak dianggap objek
    diff[..., 0] *= l_weight
    d = np.linalg.norm(diff, axis=2)                          # Delta E kasar
    d = cv2.GaussianBlur(d, (0, 0), 1.5)
    m = np.full(d.shape, cv2.GC_PR_BGD, np.uint8)
    m[d > hi] = cv2.GC_PR_FGD
    m[d > 2 * hi] = cv2.GC_FGD
    m[d < lo] = cv2.GC_BGD
    return m


def keep_large(mask, min_frac):
    n, lab, st, _ = cv2.connectedComponentsWithStats(mask, connectivity=8)
    keep = np.zeros_like(mask)
    for i in range(1, n):
        if st[i, cv2.CC_STAT_AREA] >= min_frac * mask.size:
            keep[lab == i] = 1
    return keep


def keep_small_holes(mask, max_frac):
    inv = (1 - mask).astype(np.uint8)
    n, lab, st, _ = cv2.connectedComponentsWithStats(inv, connectivity=4)
    h, w = mask.shape
    out = np.zeros_like(mask)
    for i in range(1, n):
        x, y, bw, bh, area = st[i]
        touches = x == 0 or y == 0 or x + bw == w or y + bh == h
        if not touches and area < max_frac * mask.size:
            out[lab == i] = 1
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("name")
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--plate")
    g.add_argument("--rect", type=int, nargs=4)
    ap.add_argument("--fg-line", type=float, nargs="+", default=None,
                    help="koreksi: polyline x y x y ... (resolusi kerja) di atas bagian objek yang terlewat")
    ap.add_argument("--bg-poly", type=float, nargs="+", default=None,
                    help="x1 y1 x2 y2 ...: poligon yang DIPAKSA latar (koreksi manual)")
    ap.add_argument("--work", type=int, default=1024, help="resolusi kerja GrabCut")
    ap.add_argument("--hi", type=float, default=18, help="Delta E -> mungkin objek")
    ap.add_argument("--lo", type=float, default=6, help="Delta E -> pasti latar")
    ap.add_argument("--l-weight", type=float, default=1.0, help="bobot selisih kecerahan L (<1: abaikan bayangan)")
    ap.add_argument("--hole-frac", type=float, default=0.003, help="isi lubang lebih kecil dari ini")
    ap.add_argument("--min-frac", type=float, default=0.002, help="buang komponen lebih kecil dari ini")
    a = ap.parse_args()

    full = read_rgb(find(a.name))
    H, W = full.shape[:2]
    s = a.work / max(H, W)
    img = cv2.resize(full, (round(W * s), round(H * s)), interpolation=cv2.INTER_AREA)
    img8 = (img * 255).astype(np.uint8)

    if a.plate:
        plate = cv2.resize(read_rgb(find(a.plate)), img.shape[1::-1], interpolation=cv2.INTER_AREA)
        gc = init_from_plate(img, plate, a.hi, a.lo, a.l_weight)
        mode = cv2.GC_INIT_WITH_MASK
        rect = None
    else:
        gc = np.zeros(img.shape[:2], np.uint8)
        rect = tuple(a.rect)
        mode = cv2.GC_INIT_WITH_RECT
    bgd, fgd = np.zeros((1, 65), np.float64), np.zeros((1, 65), np.float64)
    bgr = cv2.cvtColor(img8, cv2.COLOR_RGB2BGR)
    cv2.grabCut(bgr, gc, rect, bgd, fgd, 8, mode)
    if a.fg_line:
        # koreksi: bagian objek yang terlewat -> coretan pasti-objek, ulangi GrabCut
        line = np.int32(np.array(a.fg_line).reshape(-1, 2))
        cv2.polylines(gc, [line], False, cv2.GC_FGD, thickness=5)
        cv2.grabCut(bgr, gc, None, bgd, fgd, 4, cv2.GC_INIT_WITH_MASK)
    if a.bg_poly:
        # koreksi: wilayah yang jelas latar tapi ikut terambil -> paksa latar, ulangi GrabCut
        poly = np.int32(np.array(a.bg_poly).reshape(-1, 2))
        cv2.fillPoly(gc, [poly], cv2.GC_BGD)
        cv2.grabCut(bgr, gc, None, bgd, fgd, 4, cv2.GC_INIT_WITH_MASK)
    m = np.isin(gc, (cv2.GC_FGD, cv2.GC_PR_FGD)).astype(np.uint8)

    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, k)
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, k)
    m = keep_large(m, a.min_frac)
    # isi lubang KECIL di dalam objek (mis. pantulan di botol); lubang besar (latar di
    # dalam lingkaran tali) dibiarkan
    holes = keep_small_holes(m, a.hole_frac)
    filled = m | holes

    big = cv2.resize(filled * 255, (W, H), interpolation=cv2.INTER_LINEAR)
    big = (big > 127).astype(np.uint8) * 255
    (ROOT / "data" / "mask").mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(ROOT / "data" / "mask" / f"{a.name}.png"), big)

    ov = img.copy()
    ov[filled == 1] = 0.55 * ov[filled == 1] + 0.45 * np.array([1, 0, 0])
    edge = cv2.morphologyEx(filled, cv2.MORPH_GRADIENT, np.ones((3, 3), np.uint8)) > 0
    ov[edge] = (1, 1, 0)
    out = ROOT / "outputs" / "mask_check"
    out.mkdir(parents=True, exist_ok=True)
    write_rgb(out / f"{a.name}.jpg", np.hstack([img, ov]))
    print(f"  {a.name}: objek {filled.mean() * 100:.1f}% citra -> data/mask/{a.name}.png")


if __name__ == "__main__":
    main()
