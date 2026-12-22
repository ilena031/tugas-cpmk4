"""Grid perbandingan dan potongan zoom."""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


def grid(images, titles, path, zoom_box=None):
    """Baris atas: citra penuh. Baris bawah (jika zoom_box=(x,y,w,h)): potongan zoom."""
    n = len(images)
    rows = 2 if zoom_box else 1
    fig, ax = plt.subplots(rows, n, figsize=(3.2 * n, 3.2 * rows), squeeze=False)
    for i, (im, t) in enumerate(zip(images, titles)):
        cmap = "gray" if im.ndim == 2 else None
        ax[0, i].imshow(np.clip(im, 0, 1), cmap=cmap, vmin=0, vmax=1)
        ax[0, i].set_title(t, fontsize=9)
        if zoom_box:
            x, y, w, h = zoom_box
            ax[0, i].add_patch(plt.Rectangle((x, y), w, h, fill=False, ec="red", lw=1))
            ax[1, i].imshow(np.clip(im[y : y + h, x : x + w], 0, 1), cmap=cmap,
                            vmin=0, vmax=1, interpolation="nearest")
    for a in ax.ravel():
        a.axis("off")
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def line_plot(xs, series, xlabel, path, title=""):
    """series: {nama_metrik: [nilai per x]}; tiap metrik di subplot sendiri (skala beda)."""
    n = len(series)
    fig, ax = plt.subplots(1, n, figsize=(4 * n, 3.2), squeeze=False)
    for a, (name, ys) in zip(ax[0], series.items()):
        a.plot(xs, ys, "o-")
        a.set_xlabel(xlabel)
        a.set_ylabel(name)
        a.set_xticks(xs)
        a.grid(alpha=0.3)
    fig.suptitle(title)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)
