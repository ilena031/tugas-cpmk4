"""Baca/tulis citra. Semua citra di dalam pipeline: float32 RGB rentang [0, 1].

Foto iPhone berformat HEIC dibaca lewat pillow-heif; jika paket itu tidak ada,
dikonversi sekali ke JPEG dengan `sips` (bawaan macOS) ke outputs/cache/.
Orientasi EXIF diterapkan (exif_transpose) supaya koordinat sama dengan yang
terlihat di aplikasi foto/editor saat menggambar mask.
"""
import shutil
import subprocess
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageOps

try:
    from pillow_heif import register_heif_opener

    register_heif_opener()
    HEIF_NATIVE = True
except ImportError:
    HEIF_NATIVE = False

CACHE = Path(__file__).resolve().parents[1] / "outputs" / "cache"


def open_pil(path):
    """Buka file apa pun (JPEG/PNG/HEIC) sebagai PIL Image, EXIF tetap terbaca."""
    path = Path(path)
    if path.suffix.lower() in {".heic", ".heif"} and not HEIF_NATIVE:
        if not shutil.which("sips"):
            raise RuntimeError("Baca HEIC butuh `pip install pillow-heif` (atau macOS sips)")
        CACHE.mkdir(parents=True, exist_ok=True)
        jpg = CACHE / (path.stem + ".jpg")
        if not jpg.exists() or jpg.stat().st_mtime < path.stat().st_mtime:
            # kualitas maksimum supaya artefak kompresi tidak memengaruhi metrik
            subprocess.run(["sips", "-s", "format", "jpeg", "-s", "formatOptions", "100",
                            str(path), "--out", str(jpg)], check=True, capture_output=True)
        path = jpg
    return Image.open(path)


def _load(path, mode):
    im = ImageOps.exif_transpose(open_pil(path)).convert(mode)
    return np.asarray(im).astype(np.float32) / 255.0


def read_rgb(path, max_side=None):
    return resize_max(_load(path, "RGB"), max_side)


def read_gray(path, max_side=None):
    return resize_max(_load(path, "L"), max_side, nearest=True)


def resize_max(img, max_side, nearest=False):
    """Perkecil supaya sisi terpanjang <= max_side (foto HP 12MP terlalu berat untuk closed-form)."""
    if max_side is None:
        return img
    h, w = img.shape[:2]
    s = max_side / max(h, w)
    if s >= 1:
        return img
    interp = cv2.INTER_NEAREST if nearest else cv2.INTER_AREA
    return cv2.resize(img, (round(w * s), round(h * s)), interpolation=interp)


def write_rgb(path, img):
    img8 = (np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8)
    if img8.ndim == 3:
        img8 = cv2.cvtColor(img8, cv2.COLOR_RGB2BGR)
    cv2.imwrite(str(path), img8)
