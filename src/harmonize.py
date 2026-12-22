"""Harmonization: cocokkan mean dan deviasi standar per kanal Lab (Reinhard dkk., 2001).

Untuk tiap kanal c di {L, a, b}:
    F'_c = (F_c - mu_F) * (sigma_B / sigma_F) + mu_B
Lab dipilih karena kanal-kanalnya hampir tidak berkorelasi, jadi tiap kanal bisa
diubah sendiri-sendiri tanpa merusak kanal lain.
"""
import cv2
import numpy as np


def rgb2lab(img):
    # float32 RGB [0,1] -> Lab dengan L in [0,100], a,b kira-kira [-127,127]
    return cv2.cvtColor(img.astype(np.float32), cv2.COLOR_RGB2LAB)


def lab2rgb(lab):
    return np.clip(cv2.cvtColor(lab.astype(np.float32), cv2.COLOR_LAB2RGB), 0, 1)


def lab_stats(img, mask):
    lab = rgb2lab(img)[mask]
    return lab.mean(0), lab.std(0) + 1e-6


def harmonize(fg, bg, fg_mask, bg_mask, strength=1.0):
    """Ubah warna fg supaya statistik Lab-nya sama dengan bg.

    fg_mask: piksel objek (alpha > 0.5). bg_mask: wilayah latar acuan
    (misalnya sekitar lokasi tempel, bukan seluruh citra).
    strength in [0,1] menginterpolasi antara warna asli dan hasil transfer.
    """
    mu_f, sd_f = lab_stats(fg, fg_mask)
    mu_b, sd_b = lab_stats(bg, bg_mask)
    lab = rgb2lab(fg)
    target = (lab - mu_f) * (sd_b / sd_f) + mu_b
    out = (1 - strength) * lab + strength * target
    return lab2rgb(out)


def surround_mask(alpha, width=60):
    """Cincin di sekitar objek, dipakai sebagai acuan statistik latar."""
    m = (alpha > 0.5).astype(np.uint8)
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * width + 1, 2 * width + 1))
    return (cv2.dilate(m, k) == 1) & (m == 0)
