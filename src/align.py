"""Registrasi foto acuan ke foto latar kosong.

Foto acuan dan latar kosong dipotret tanpa tripod, jadi kamera sedikit bergeser di
antara dua jepretan. Tanpa disejajarkan, PSNR/SSIM/LPIPS ikut menghukum pergeseran
kamera, bukan kesalahan komposit.

Cara: titik fitur SIFT di kedua foto -> pasangkan (uji rasio Lowe) -> transformasi afin
dengan RANSAC. Objek hanya ada di foto acuan, jadi titik di objek tidak punya pasangan
yang konsisten dan dibuang RANSAC sebagai outlier; transformasi ditentukan oleh latar.
Foto acuan lalu di-warp ke bingkai latar kosong.
"""
import cv2
import numpy as np


def _gray8(img):
    return cv2.cvtColor((np.clip(img, 0, 1) * 255).astype(np.uint8), cv2.COLOR_RGB2GRAY)


def register(moving, fixed, ratio=0.8, ransac_px=3.0, min_inliers=10):
    """Matriks 3x3 H yang memetakan koordinat `moving` ke `fixed`, plus jumlah inlier."""
    sift = cv2.SIFT_create(8000)
    k1, d1 = sift.detectAndCompute(_gray8(moving), None)
    k2, d2 = sift.detectAndCompute(_gray8(fixed), None)
    if d1 is None or d2 is None:
        raise RuntimeError("registrasi gagal: tidak ada titik fitur")
    pairs = cv2.BFMatcher().knnMatch(d1, d2, k=2)
    good = [m for m, n in (p for p in pairs if len(p) == 2) if m.distance < ratio * n.distance]
    if len(good) < min_inliers:
        raise RuntimeError(f"registrasi gagal: hanya {len(good)} pasangan fitur")
    src = np.float32([k1[m.queryIdx].pt for m in good])
    dst = np.float32([k2[m.trainIdx].pt for m in good])
    # Afin (6 parameter), bukan homografi (8): kamera hanya bergeser sedikit di antara dua
    # jepretan, dan dengan inlier sedikit (dinding polos) homografi mudah "melenceng".
    A, inl = cv2.estimateAffine2D(src, dst, method=cv2.RANSAC, ransacReprojThreshold=ransac_px)
    n = 0 if inl is None else int(inl.sum())
    if A is None or n < min_inliers:
        raise RuntimeError(f"registrasi gagal: hanya {n} inlier")
    return np.vstack([A, [0, 0, 1]]), n


def align_to(moving, fixed, **kw):
    """Warp `moving` ke bingkai `fixed`.

    Kembalikan (citra_tersejajar, box_valid, info). box_valid = (slice_y, slice_x):
    persegi di dalam citra yang seluruhnya berisi piksel asli (bukan isian tepi hasil
    warp); metrik "full" dihitung di dalam box ini saja.
    """
    H, n = register(moving, fixed, **kw)
    h, w = fixed.shape[:2]
    out = cv2.warpPerspective(moving, H, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    valid = cv2.warpPerspective(np.ones(moving.shape[:2], np.uint8), H, (w, h), flags=cv2.INTER_NEAREST)
    # kecilkan box dari tepi sampai semua baris/kolom di dalamnya valid
    y0, y1, x0, x1 = 0, h, 0, w
    while not valid[y0:y1, x0:x1].all():
        rows, cols = valid[y0:y1, x0:x1].min(1), valid[y0:y1, x0:x1].min(0)
        if not rows[0]: y0 += 1
        if not rows[-1]: y1 -= 1
        if not cols[0]: x0 += 1
        if not cols[-1]: x1 -= 1
    corners = cv2.perspectiveTransform(np.float32([[[0, 0], [w, 0], [w, h], [0, h]]]), H)[0]
    shift = float(np.abs(corners - np.float32([[0, 0], [w, 0], [w, h], [0, h]])).max())
    info = {"inliers": n, "max_corner_shift_px": round(shift, 1), "valid_box": [x0, y0, x1 - x0, y1 - y0]}
    return out.astype(np.float32), (slice(y0, y1), slice(x0, x1)), info
