"""Buat visualisasi 3 kasus gagal (+ zoom) untuk slide 11-12 ke outputs/figures/.

Menghasilkan:
  outputs/figures/failure_case1_alpha_tali.png
  outputs/figures/failure_case2_harm_pudar.png
  outputs/figures/failure_case3_lego_meleset.png
"""
import os
import sys

sys.pycache_prefix = os.path.expanduser("~/.cache/cpmk4-pycache")

from pathlib import Path
import json
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.align import align_to
from src.io_utils import read_rgb

OUT_FIG = ROOT / "outputs" / "figures"
OUT_FIG.mkdir(parents=True, exist_ok=True)


def load_img(path):
    return np.asarray(Image.open(path).convert("RGB"))


def draw_zoom_panel(panels, box, out_path, suptitle, dpi=180):
    """panels: list of (title, rgb_uint8_array). box: (x, y, w, h)."""
    n = len(panels)
    bx, by, bw, bh = box
    fig, axes = plt.subplots(2, n, figsize=(3.4 * n, 6.2), gridspec_kw={"height_ratios": [1.1, 1.0]})
    fig.suptitle(suptitle, fontsize=13, fontweight="bold", y=0.98)
    for i, (title, im) in enumerate(panels):
        ax_top = axes[0, i]
        ax_bot = axes[1, i]
        ax_top.imshow(im)
        ax_top.set_title(title, fontsize=10.5)
        ax_top.add_patch(
            patches.Rectangle((bx, by), bw, bh, linewidth=2.0, edgecolor="#ef4444", facecolor="none")
        )
        ax_top.axis("off")

        crop = im[by:by + bh, bx:bx + bw]
        ax_bot.imshow(crop, interpolation="nearest")
        ax_bot.set_title("Zoom", fontsize=9.5, color="#b91c1c")
        ax_bot.axis("off")

    plt.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(out_path, dpi=dpi, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def make_case1():
    """Kasus 1: Error alpha di tali toska + pola kotak-kotak di alpha (s02_pompom)."""
    gt_strip = load_img(ROOT / "outputs/scenes/s02_pompom_siang_ke_malam/gtcrop_IMG_1915_crop1.png")
    # Also load raw crop, alpha, GT directly for crisp zoom of strap & blocky alpha
    alpha_full = np.asarray(Image.open(ROOT / "outputs/scenes/s02_pompom_siang_ke_malam/alpha.png").convert("L"))
    cfg = json.loads((ROOT / "configs/scenes.json").read_text())
    s02 = next(s for s in cfg["scenes"] if s["id"] == "s02_pompom_siang_ke_malam")
    gt_info = s02["gt_crops"][0]
    x, y, w, h = gt_info["box"]

    # Read original FG at full res and upscale alpha to match crop (same as eval)
    fg_raw = read_rgb(ROOT / s02["fg"], max_side=None)
    fg_u8 = (np.clip(fg_raw, 0, 1) * 255).astype(np.uint8)
    H_raw, W_raw = fg_u8.shape[:2]
    alpha_up = np.asarray(
        Image.fromarray(alpha_full).resize((W_raw, H_raw), Image.NEAREST)
    )
    gt_alpha = np.asarray(Image.open(ROOT / gt_info["gt"]).convert("L"))

    crop_rgb = fg_u8[y:y + h, x:x + w]
    crop_alpha = alpha_up[y:y + h, x:x + w]
    crop_err = np.abs(crop_alpha.astype(np.float32) - gt_alpha.astype(np.float32)).astype(np.uint8)

    # Zoom box on strap + blocky pompom boundary
    bx, by, bw, bh = 15, 25, 110, 110

    fig = plt.figure(figsize=(12.5, 6.4))
    gs = fig.add_gridspec(2, 4, height_ratios=[1.0, 1.15], hspace=0.25, wspace=0.12)
    fig.suptitle(
        "Kasus Gagal 1: Error Alpha Tali Toska & Pola Kotak-Kotak (s02_pompom, IMG_1915_crop1)",
        fontsize=12.5, fontweight="bold", y=0.98
    )

    ax_strip = fig.add_subplot(gs[0, :])
    ax_strip.imshow(gt_strip)
    ax_strip.set_title("Perbandingan crop 200x200: Input | Trimap | Alpha | GT Manual | |Error|", fontsize=10)
    ax_strip.axis("off")

    zoom_items = [
        ("Zoom Input (tali toska + bulu)", crop_rgb, None),
        ("Zoom Alpha (tali gelap + kotak)", crop_alpha, "gray"),
        ("Zoom GT Manual", gt_alpha, "gray"),
        ("Zoom |Error| (terang = error besar)", crop_err, "magma"),
    ]
    for i, (title, im, cmap) in enumerate(zoom_items):
        ax = fig.add_subplot(gs[1, i])
        sub = im[by:by + bh, bx:bx + bw]
        ax.imshow(sub, cmap=cmap, interpolation="nearest")
        ax.set_title(title, fontsize=9.5)
        ax.axis("off")

    out = OUT_FIG / "failure_case1_alpha_tali.png"
    fig.savefig(out, dpi=180, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print("Saved:", out)


def load_s07_ref():
    cfg = json.loads((ROOT / "configs/scenes.json").read_text())
    s07 = next(s for s in cfg["scenes"] if s["id"] == "s07_lego_acuan")
    bg = read_rgb(ROOT / s07["bg"], cfg["max_side"])
    ref = read_rgb(ROOT / s07["reference"], cfg["max_side"])
    ref_aligned, _, _ = align_to(ref, bg)
    return (np.clip(ref_aligned, 0, 1) * 255).astype(np.uint8)


def make_case2(ref_u8):
    """Kasus 2: Objek pudar/abu-abu setelah harmonization Lab di latar polos (s07_lego_acuan)."""
    d = ROOT / "outputs/scenes/s07_lego_acuan"
    lap = load_img(d / "laplacian.png")
    lap_h = load_img(d / "laplacian+harm.png")
    # Zoom box covering lego body & moon
    h, w = lap.shape[:2]
    box = (int(w * 0.24), int(h * 0.42), int(w * 0.46), int(h * 0.36))
    draw_zoom_panel(
        [
            ("Laplacian (tanpa harm)\nPSNR 23.65 | LPIPS 0.232", lap),
            ("Laplacian + Harm (strength=1.0)\nPSNR 20.61 | LPIPS 0.279", lap_h),
            ("Foto Acuan (ground truth)\nObjek asli di dinding", ref_u8),
        ],
        box,
        OUT_FIG / "failure_case2_harm_pudar.png",
        "Kasus Gagal 2: Objek Pudar / Kehilangan Kontras Setelah Harmonization Lab (s07_lego_acuan)",
    )
    print("Saved:", OUT_FIG / "failure_case2_harm_pudar.png")


def make_case3(ref_u8):
    """Kasus 3: Ujung bulan lego meleset (paralaks 3D) & halo tipis Laplacian (s07_lego_acuan)."""
    d = ROOT / "outputs/scenes/s07_lego_acuan"
    fea = load_img(d / "feather.png")
    lap = load_img(d / "laplacian.png")
    diff = np.clip(np.abs(lap.astype(np.float32) - ref_u8.astype(np.float32)) * 2.5, 0, 255).astype(np.uint8)

    # Zoom box on the left tip of the translucent yellow moon
    h, w = lap.shape[:2]
    box = (int(w * 0.14), int(h * 0.43), int(w * 0.28), int(h * 0.28))
    draw_zoom_panel(
        [
            ("Feathering", fea),
            ("Laplacian (halo tipis di tepi)", lap),
            ("Foto Acuan (posisi asli)", ref_u8),
            ("|Laplacian - Acuan| (2.5x)", diff),
        ],
        box,
        OUT_FIG / "failure_case3_lego_meleset.png",
        "Kasus Gagal 3: Ujung Bulan Lego Meleset (Beda Sudut Kamera) & Halo Tipis (s07_lego_acuan)",
    )
    print("Saved:", OUT_FIG / "failure_case3_lego_meleset.png")


if __name__ == "__main__":
    make_case1()
    ref_u8 = load_s07_ref()
    make_case2(ref_u8)
    make_case3(ref_u8)
