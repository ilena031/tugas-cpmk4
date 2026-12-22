"""Metrik evaluasi."""
import numpy as np
from skimage.metrics import peak_signal_noise_ratio, structural_similarity

from .harmonize import lab_stats

_LPIPS = None


def matte_errors(alpha, gt, trimap):
    """SAD dan MSE alpha, hanya di wilayah unknown trimap (sesuai ketentuan tugas).
    SAD dilaporkan dalam ribuan (konvensi benchmark alphamatting.com)."""
    u = np.isclose(trimap, 0.5)
    if not u.any():
        return np.nan, np.nan
    d = alpha[u] - gt[u]
    return np.abs(d).sum() / 1000.0, (d ** 2).mean()


def psnr(a, b):
    return peak_signal_noise_ratio(b, a, data_range=1.0)


def ssim(a, b):
    return structural_similarity(b, a, channel_axis=2, data_range=1.0)


def lpips_dist(a, b):
    """LPIPS (AlexNet). Lebih rendah = lebih mirip secara persepsi. NaN jika lpips tidak terpasang."""
    global _LPIPS
    try:
        import lpips
        import torch
    except ImportError:
        return np.nan
    if _LPIPS is None:
        _LPIPS = lpips.LPIPS(net="alex", verbose=False).eval()
    t = lambda x: torch.from_numpy(x).permute(2, 0, 1)[None].float() * 2 - 1
    with torch.no_grad():
        return float(_LPIPS(t(a), t(b)))


def lab_gap(img, fg_mask, bg_mask):
    """Selisih absolut mean dan std Lab antara wilayah FG dan BG pada satu citra."""
    mu_f, sd_f = lab_stats(img, fg_mask)
    mu_b, sd_b = lab_stats(img, bg_mask)
    return {
        **{f"dmean_{c}": float(abs(x)) for c, x in zip("Lab", mu_f - mu_b)},
        **{f"dstd_{c}": float(abs(x)) for c, x in zip("Lab", sd_f - sd_b)},
    }
