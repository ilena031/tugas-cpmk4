"""Buat kolase 10 foto objek + frame NRP pendamping ke outputs/figures/data_collage.png (Slide 3)."""
import os
import sys

sys.pycache_prefix = os.path.expanduser("~/.cache/cpmk4-pycache")

from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.io_utils import read_rgb

PAIRS = [
    ("IMG_1886.HEIC", "IMG_1887.HEIC", "1. Buku (malam)"),
    ("IMG_1890.HEIC", "IMG_1889.HEIC", "2. Jepit (malam)"),
    ("IMG_1892.HEIC", "IMG_1893.HEIC", "3. Earbuds (malam)"),
    ("IMG_1894.HEIC", "IMG_1895.HEIC", "4. Pengharum (malam)"),
    ("IMG_1898.HEIC", "IMG_1899.HEIC", "5. Kabel (malam)"),
    ("IMG_1902.HEIC", "IMG_1904.HEIC", "6. Tanaman (siang)"),
    ("IMG_1910.HEIC", "IMG_1909.HEIC", "7. Diffuser (siang)"),
    ("IMG_1911.HEIC", "IMG_1913.HEIC", "8. Sisir (siang)"),
    ("IMG_1915.HEIC", "IMG_1914.HEIC", "9. Pompom (siang)"),
    ("IMG_1917.HEIC", "IMG_1918.HEIC", "10. Botol (siang)"),
]


def center_square(im):
    h, w = im.shape[:2]
    m = min(h, w)
    y0, x0 = (h - m) // 2, (w - m) // 2
    return im[y0:y0 + m, x0:x0 + m]


def main():
    raw = ROOT / "data" / "raw"
    out = ROOT / "outputs" / "figures" / "data_collage.png"
    out.parent.mkdir(parents=True, exist_ok=True)

    fig, axes = plt.subplots(4, 5, figsize=(13, 10.5))
    fig.suptitle(
        "Data Personal: 10 Foto Objek + Frame NRP Pendamping (NRP 5054241003, EXIF Utuh)",
        fontsize=13, fontweight="bold", y=0.985
    )

    for idx, (fg_name, nrp_name, label) in enumerate(PAIRS):
        row_pair = (idx // 5) * 2
        col = idx % 5
        im_fg = center_square(read_rgb(raw / fg_name, max_side=360))
        im_nrp = center_square(read_rgb(raw / nrp_name, max_side=360))

        ax1 = axes[row_pair, col]
        ax1.imshow(im_fg)
        ax1.set_title(f"{label}\n{fg_name[:-5]}", fontsize=8.5, fontweight="bold")
        ax1.axis("off")

        ax2 = axes[row_pair + 1, col]
        ax2.imshow(im_nrp)
        ax2.set_title(f"Frame NRP ({nrp_name[:-5]})", fontsize=8, color="#374151")
        ax2.axis("off")

    plt.tight_layout(rect=[0, 0, 1, 0.96])
    fig.savefig(out, dpi=170, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print("Saved:", out)


if __name__ == "__main__":
    main()
