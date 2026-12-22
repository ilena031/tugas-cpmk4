"""Pipeline satu adegan: matting -> tempel ke latar -> (harmonization) -> blending."""
import cv2
import numpy as np

from .blending import alpha_blend, laplacian_blend
from .harmonize import harmonize, surround_mask
from .matting import clean_trimap, closed_form_matte, trimap_from_mask


def make_trimap(trimap=None, mask=None, band=10):
    if trimap is not None:
        return clean_trimap(trimap)
    if mask is not None:
        return trimap_from_mask(mask, band)
    raise ValueError("Butuh trimap atau mask")


def place(fg, alpha, bg_shape, x, y, scale, angle=0.0):
    """(Putar) lalu skala fg+alpha, taruh di kanvas seukuran bg dengan pojok kiri-atas (x, y).

    angle (derajat, positif = berlawanan arah jarum jam): rotasi terhadap pusat foto fg,
    sebelum diskala. Dipakai supaya pose objek cocok dengan foto acuan.

    Kanvas fg di luar objek diisi 0; alpha=0 di sana sehingga tidak berpengaruh pada
    alpha blending. Untuk Laplacian, isi kanvas di luar objek ikut terlihat di level
    kasar -> lihat argumen fill_bg di composite().
    """
    H, W = bg_shape[:2]
    if angle:
        h0, w0 = alpha.shape
        R = cv2.getRotationMatrix2D((w0 / 2, h0 / 2), angle, 1.0)
        fg = cv2.warpAffine(fg, R, (w0, h0), flags=cv2.INTER_LINEAR, borderValue=0)
        alpha = cv2.warpAffine(alpha, R, (w0, h0), flags=cv2.INTER_LINEAR, borderValue=0)
    if scale != 1.0:
        size = (round(fg.shape[1] * scale), round(fg.shape[0] * scale))
        fg = cv2.resize(fg, size, interpolation=cv2.INTER_AREA)
        alpha = cv2.resize(alpha, size, interpolation=cv2.INTER_LINEAR)
    h, w = alpha.shape
    F = np.zeros((H, W, 3), np.float32)
    A = np.zeros((H, W), np.float32)
    # potong bagian yang keluar kanvas
    x0, y0, x1, y1 = max(x, 0), max(y, 0), min(x + w, W), min(y + h, H)
    if x1 <= x0 or y1 <= y0:
        raise ValueError("Posisi tempel di luar citra latar")
    F[y0:y1, x0:x1] = fg[y0 - y : y1 - y, x0 - x : x1 - x]
    A[y0:y1, x0:x1] = alpha[y0 - y : y1 - y, x0 - x : x1 - x]
    return F, A


def composite(F, A, bg, method="feather", harmonize_on=False, levels=5,
              feather_sigma=2.0, harm_strength=1.0, fill_bg=True):
    """Gabungkan F (sudah di kanvas) ke bg.

    fill_bg=True: piksel kanvas F di luar objek diisi bg, supaya level kasar pyramid
    Laplacian tidak mencampur warna hitam/latar lama ke sekitar objek (halo).
    """
    if harmonize_on:
        F = harmonize(F, bg, A > 0.5, surround_mask(A), harm_strength)
    if fill_bg:
        F = np.where((A > 0)[..., None], F, bg)
    if method == "feather":
        return alpha_blend(F, bg, A, feather_sigma)
    if method == "laplacian":
        return laplacian_blend(F, bg, A, levels)
    raise ValueError(method)


def matte(img, trimap=None, mask=None, band=10):
    tri = make_trimap(trimap, mask, band)
    alpha, fg = closed_form_matte(img, tri)
    return alpha, fg, tri
