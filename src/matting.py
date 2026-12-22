"""Ekstraksi alpha matte: closed-form matting (Levin dkk., 2008) via pymatting.

Trimap: 0 = background pasti, 1 = foreground pasti, 0.5 = unknown.
Closed-form meminimalkan  J(alpha) = alpha^T L alpha  dengan L = matting Laplacian,
dengan asumsi "color line": di jendela kecil, warna F dan B masing-masing terletak
pada satu garis di ruang RGB -> alpha adalah fungsi affine dari warna lokal.
"""
import cv2
import numpy as np
from pymatting import estimate_alpha_cf, estimate_foreground_ml


def trimap_from_mask(mask, band):
    """Trimap buatan sendiri dari mask biner kasar.

    band = lebar (px) wilayah unknown di tiap sisi tepi mask.
    Erosi -> foreground pasti, dilasi -> batas luar; di antaranya unknown.
    """
    m = (mask > 0.5).astype(np.uint8)
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * band + 1, 2 * band + 1))
    fg = cv2.erode(m, k)
    maybe = cv2.dilate(m, k)
    tri = np.zeros(m.shape, np.float32)
    tri[maybe == 1] = 0.5
    tri[fg == 1] = 1.0
    return tri


def clean_trimap(tri):
    """Trimap gambar tangan sering punya nilai abu-abu antara (anti-aliasing kuas).
    Kuantisasi ke {0, 0.5, 1} supaya pymatting tidak salah baca."""
    out = np.full(tri.shape, 0.5, np.float32)
    out[tri < 0.1] = 0.0
    out[tri > 0.9] = 1.0
    return out


def closed_form_matte(img, trimap):
    """Kembalikan (alpha, foreground_terestimasi).

    Foreground diestimasi ulang (multi-level, Germer dkk.) supaya warna latar lama
    tidak ikut terbawa di piksel semi-transparan (mengurangi color bleeding).
    """
    img64 = img.astype(np.float64)
    alpha = estimate_alpha_cf(img64, trimap.astype(np.float64))
    alpha = np.clip(alpha, 0, 1)
    fg = estimate_foreground_ml(img64, alpha)
    return alpha.astype(np.float32), np.clip(fg, 0, 1).astype(np.float32)
