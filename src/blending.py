"""Compositing: alpha blending (feathering) dan Laplacian pyramid blending.

Persamaan compositing (Porter-Duff "over"):   I = alpha * F + (1 - alpha) * B

Laplacian pyramid blending (Burt & Adelson, 1983) diimplementasikan sendiri di sini,
termasuk konvolusi Gaussian, downsample, upsample, dan rekonstruksi.
"""
import numpy as np

# Kernel binomial 5-tap (aproksimasi Gaussian) dari paper Burt & Adelson.
_K = np.array([1, 4, 6, 4, 1], np.float32) / 16.0


# ---------------------------------------------------------------- feathering
def gaussian_blur(img, sigma):
    """Blur Gaussian separable, implementasi numpy (dipakai untuk feathering)."""
    if sigma <= 0:
        return img
    r = int(3 * sigma)
    x = np.arange(-r, r + 1, dtype=np.float32)
    k = np.exp(-x ** 2 / (2 * sigma ** 2))
    k /= k.sum()
    return _sep_conv(img, k)


def alpha_blend(fg, bg, alpha, feather_sigma=0.0):
    """Baseline: alpha blending. feather_sigma > 0 menghaluskan tepi alpha (feathering)."""
    a = gaussian_blur(alpha, feather_sigma)[..., None]
    return a * fg + (1 - a) * bg


# ---------------------------------------------------------------- pyramids
def _sep_conv(img, k):
    """Konvolusi separable (baris lalu kolom) dengan padding reflect."""
    r = len(k) // 2
    out = img.astype(np.float32)
    for axis in (0, 1):
        pad = [(0, 0)] * out.ndim
        pad[axis] = (r, r)
        p = np.pad(out, pad, mode="reflect")
        acc = np.zeros_like(out)
        n = out.shape[axis]
        for i, w in enumerate(k):
            sl = [slice(None)] * out.ndim
            sl[axis] = slice(i, i + n)
            acc += w * p[tuple(sl)]
        out = acc
    return out


def reduce_(img):
    """REDUCE: blur lalu ambil tiap piksel kedua -> ukuran setengah."""
    return _sep_conv(img, _K)[::2, ::2]


def expand(img, shape):
    """EXPAND: sisipkan nol (upsample 2x), blur, kali 4 untuk menjaga energi."""
    h, w = shape[:2]
    up = np.zeros((h, w) + img.shape[2:], np.float32)
    up[::2, ::2] = img[: (h + 1) // 2, : (w + 1) // 2]
    return 4.0 * _sep_conv(up, _K)


def gaussian_pyramid(img, levels):
    g = [img.astype(np.float32)]
    for _ in range(levels - 1):
        g.append(reduce_(g[-1]))
    return g


def laplacian_pyramid(img, levels):
    """L_i = G_i - EXPAND(G_{i+1}); level terakhir = residu Gaussian (frekuensi rendah)."""
    g = gaussian_pyramid(img, levels)
    lap = [g[i] - expand(g[i + 1], g[i].shape) for i in range(levels - 1)]
    lap.append(g[-1])
    return lap


def reconstruct(lap):
    img = lap[-1]
    for l in reversed(lap[:-1]):
        img = expand(img, l.shape) + l
    return img


def max_levels(shape, min_size=8):
    n, s = 1, min(shape[:2])
    while s // 2 >= min_size:
        s //= 2
        n += 1
    return n


def laplacian_blend(fg, bg, alpha, levels=5):
    """Blend tiap level:  L_out_i = G(alpha)_i * L(F)_i + (1 - G(alpha)_i) * L(B)_i.

    Frekuensi rendah dicampur di zona transisi yang lebar, frekuensi tinggi di zona
    yang sempit -> sambungan tidak terlihat, tapi detail tepi tetap tajam.
    """
    levels = min(levels, max_levels(fg.shape))
    lf = laplacian_pyramid(fg, levels)
    lb = laplacian_pyramid(bg, levels)
    ga = gaussian_pyramid(alpha, levels)
    blended = [a[..., None] * f + (1 - a[..., None]) * b for f, b, a in zip(lf, lb, ga)]
    return np.clip(reconstruct(blended), 0, 1)
