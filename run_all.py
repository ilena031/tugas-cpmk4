"""Reproduksi semua tabel dan gambar dari data/raw/ + configs/scenes.json.

    python run_all.py                 # semua adegan
    python run_all.py --only s01      # satu adegan (debug)

Keluaran (outputs/):
  scenes/<id>/        alpha, trimap, 4 varian komposit, grid + zoom
  tables/methods.csv  PSNR/SSIM/LPIPS tiap metode vs foto acuan (+ waktu)
  tables/lab_gap.csv  selisih statistik Lab FG vs BG sebelum/sesudah harmonization
  tables/matte.csv    SAD/MSE alpha di wilayah unknown vs anotasi manual
  tables/ablation_*.csv + figures/ablation_*.png
  survey/             gambar acak untuk responden + kunci jawaban
"""
import os
import sys

# Repo ada di ~/Documents yang disinkron iCloud; cache .pyc di sana bisa "terkunci"
# saat disinkron sehingga import macet. Simpan cache bytecode di luar iCloud.
sys.pycache_prefix = os.path.expanduser("~/.cache/cpmk4-pycache")

import argparse
import json
import random
import time
from pathlib import Path

import cv2
import numpy as np
import pandas as pd

from src.align import align_to
from src.io_utils import read_gray, read_rgb, write_rgb
from src.matting import closed_form_matte
from src.metrics import lab_gap, lpips_dist, matte_errors, psnr, ssim
from src.pipeline import composite, make_trimap, matte, place
from src.harmonize import surround_mask
from src.viz import grid, line_plot

SEED = 4003
ROOT = Path(__file__).parent
OUT = ROOT / "outputs"
VARIANTS = [("feather", False), ("feather", True), ("laplacian", False), ("laplacian", True)]


def set_seed():
    random.seed(SEED)
    np.random.seed(SEED)
    try:
        import torch
        torch.manual_seed(SEED)
    except ImportError:
        pass


def p(rel):
    return ROOT / rel if rel else None


def load_scene(s, max_side):
    img = read_rgb(p(s["fg"]), max_side)
    tri = read_gray(p(s["trimap"]), max_side) if s.get("trimap") else None
    mask = read_gray(p(s["mask"]), max_side) if s.get("mask") else None
    bg = read_rgb(p(s["bg"]), max_side)
    ref = read_rgb(p(s["reference"]), max_side) if s.get("reference") else None
    if ref is not None and ref.shape != bg.shape:
        raise ValueError(f"{s['id']}: reference harus seukuran bg (sama framing)")
    valid = (slice(None), slice(None))
    if ref is not None and s.get("align_reference"):
        # kamera bergeser sedikit antara latar kosong dan foto acuan -> sejajarkan dulu
        ref, valid, info = align_to(ref, bg)
        print(f"  registrasi acuan->latar: {info}")
    return img, tri, mask, bg, ref, valid


def roi_box(A, pad=20):
    ys, xs = np.nonzero(A > 0.05)
    y0, x0 = max(ys.min() - pad, 0), max(xs.min() - pad, 0)
    return slice(y0, ys.max() + pad), slice(x0, xs.max() + pad)


def run_scene(s, cfg, rows_m, rows_lab):
    sid = s["id"]
    d = OUT / "scenes" / sid
    d.mkdir(parents=True, exist_ok=True)
    img, tri_in, mask_in, bg, ref, V = load_scene(s, cfg["max_side"])

    t0 = time.perf_counter()
    alpha, fg_est, tri = matte(img, tri_in, mask_in, s.get("band", cfg["band"]))
    t_matte = time.perf_counter() - t0
    write_rgb(d / "trimap.png", tri)
    write_rgb(d / "alpha.png", alpha)

    sc = s.get("scale", 1.0)
    h, w = alpha.shape
    x = s.get("x", (bg.shape[1] - round(w * sc)) // 2)   # default: tengah horizontal
    y = s.get("y", bg.shape[0] - round(h * sc))          # default: menempel bawah
    F, A = place(fg_est, alpha, bg.shape, x, y, sc, s.get("angle", 0.0))
    kw = dict(levels=cfg["levels"], feather_sigma=cfg["feather_sigma"], harm_strength=cfg["harm_strength"])
    fgm, bgm = A > 0.5, surround_mask(A)
    ry, rx = roi_box(A)

    results = {}
    # Batas acuan: latar kosong vs foto acuan. Jika kamera mengubah exposure/white
    # balance di antara dua jepretan, metrik komposit tidak bisa melampaui angka ini.
    if ref is not None:
        rows_m.append({"scene": sid, "variant": "_latar_vs_acuan",
                       "psnr_full": psnr(bg[V], ref[V]), "ssim_full": ssim(bg[V], ref[V]),
                       "psnr_roi": psnr(bg[ry, rx], ref[ry, rx]), "ssim_roi": ssim(bg[ry, rx], ref[ry, rx])})
    for method, hz in VARIANTS:
        name = f"{method}{'+harm' if hz else ''}"
        t0 = time.perf_counter()
        res = composite(F, A, bg, method, hz, **kw)
        dt = time.perf_counter() - t0
        results[name] = res
        write_rgb(d / f"{name}.png", res)
        rows_lab.append({"scene": sid, "variant": name, **lab_gap(res, fgm, bgm)})
        row = {"scene": sid, "variant": name, "t_matte_s": t_matte, "t_comp_s": dt}
        if ref is not None:
            row.update(psnr_full=psnr(res[V], ref[V]), ssim_full=ssim(res[V], ref[V]),
                       lpips_full=lpips_dist(res[V], ref[V]),
                       psnr_roi=psnr(res[ry, rx], ref[ry, rx]), ssim_roi=ssim(res[ry, rx], ref[ry, rx]),
                       lpips_roi=lpips_dist(res[ry, rx], ref[ry, rx]))
        rows_m.append(row)

    imgs = [bg] + list(results.values()) + ([ref] if ref is not None else [])
    titles = ["latar"] + list(results) + (["acuan"] if ref is not None else [])
    zb = s.get("zoom") or [int(rx.start), int(ry.start), 200, 200]
    grid(imgs, titles, d / "grid.png", zoom_box=tuple(zb))
    grid([img, tri, alpha, fg_est], ["input", "trimap", "alpha", "F terestimasi"], d / "matte.png")
    return F, A, bg, ref, V, results


def matte_crop(s, cfg, box, band):
    """Closed-form pada crop anotasi, di resolusi ASLI.

    band di config bersatuan piksel resolusi kerja (max_side), jadi dikonversi ke resolusi
    asli supaya lebar unknown-nya sama dengan yang dipakai di adegan. Matting dijalankan di
    crop yang DIPERLUAS (pad >= band): trimap butuh piksel latar/objek pasti di sekitar
    wilayah unknown; kalau hanya 200x200, band lebar bisa menutupi semua latar di crop.
    Hasil dipotong kembali ke box untuk dibandingkan dengan GT.
    """
    x, y, w, h = box
    full = read_rgb(p(s["fg"]))
    H, W = full.shape[:2]
    bf = max(1, round(band * max(H, W) / cfg["max_side"]))
    tri_full = read_gray(p(s["trimap"])) if s.get("trimap") else None
    mask_full = read_gray(p(s["mask"])) if s.get("mask") else None
    pad = bf + 32
    while True:   # perbesar konteks sampai trimap punya latar DAN objek pasti
        x0, y0, x1, y1 = max(x - pad, 0), max(y - pad, 0), min(x + w + pad, W), min(y + h + pad, H)
        cut = lambda m: None if m is None else m[y0:y1, x0:x1]
        tri = make_trimap(cut(tri_full), cut(mask_full), bf)
        whole = (x0, y0, x1, y1) == (0, 0, W, H)
        if ((tri == 0).any() and (tri == 1).any()) or whole:
            break
        pad *= 2
    alpha, _ = closed_form_matte(full[y0:y1, x0:x1], tri)
    sy, sx = slice(y - y0, y - y0 + h), slice(x - x0, x - x0 + w)
    return full[y:y + h, x:x + w], tri[sy, sx], alpha[sy, sx], bf


def eval_gt_crops(s, cfg, rows):
    """Matte vs anotasi manual (crop 200x200 resolusi asli; resize merusak detail bulu)."""
    for c in s.get("gt_crops", []):
        if not p(c["gt"]).exists():
            print(f"  [lewati crop] {c['gt']} belum dianotasi")
            continue
        gt = read_gray(p(c["gt"]))
        img, tri, alpha, bf = matte_crop(s, cfg, c["box"], s.get("band", cfg["band"]))
        sad, mse = matte_errors(alpha, gt, tri)
        rows.append({"scene": s["id"], "crop": Path(c["gt"]).stem, "band_px_asli": bf, "SAD_k": sad, "MSE": mse})
        d = OUT / "scenes" / s["id"]
        grid([img, tri, alpha, gt, np.abs(alpha - gt)], ["crop", "trimap", "alpha", "GT", "|error|"],
             d / f"gtcrop_{Path(c['gt']).stem}.png")


def ablation_levels(cfg, cache):
    xs, rows = cfg["ablation_levels"], []
    for sid, (F, A, bg, ref, V, _) in cache.items():
        if ref is None:
            continue
        for L in xs:
            res = composite(F, A, bg, "laplacian", False, levels=L)
            rows.append({"scene": sid, "levels": L, "PSNR": psnr(res[V], ref[V]), "SSIM": ssim(res[V], ref[V]),
                         "LPIPS": lpips_dist(res[V], ref[V])})
            write_rgb(OUT / "scenes" / sid / f"abl_levels_{L}.png", res)
    if rows:
        df = pd.DataFrame(rows)
        df.to_csv(OUT / "tables" / "ablation_levels.csv", index=False)
        m = df.groupby("levels").mean(numeric_only=True)
        line_plot(xs, {k: m.loc[xs, k].tolist() for k in ("PSNR", "SSIM", "LPIPS")},
                  "jumlah level pyramid", OUT / "figures" / "ablation_levels.png", "Ablation: level Laplacian")


def ablation_harm(cfg, cache):
    """Kekuatan harmonization 0..1 (0 = tanpa harmonization). Metrik vs foto acuan (adegan
    ber-acuan) + strip gambar per adegan untuk penilaian kualitatif."""
    xs, rows = cfg.get("ablation_harm", []), []
    if not xs:
        return
    for sid, (F, A, bg, ref, V, _) in cache.items():
        outs = [composite(F, A, bg, "laplacian", True, levels=cfg["levels"], harm_strength=k) for k in xs]
        ry, rx = roi_box(A)
        grid([o[ry, rx] for o in outs], [f"strength={k}" for k in xs], OUT / "scenes" / sid / "abl_harm.png")
        if ref is None:
            continue
        for k, res in zip(xs, outs):
            rows.append({"scene": sid, "strength": k, "PSNR": psnr(res[V], ref[V]), "SSIM": ssim(res[V], ref[V]),
                         "LPIPS": lpips_dist(res[V], ref[V])})
    if rows:
        df = pd.DataFrame(rows)
        df.to_csv(OUT / "tables" / "ablation_harm.csv", index=False)
        m = df.groupby("strength").mean(numeric_only=True)
        line_plot(xs, {k: m.loc[xs, k].tolist() for k in ("PSNR", "SSIM", "LPIPS")},
                  "harm_strength", OUT / "figures" / "ablation_harm.png", "Ablation: kekuatan harmonization")


def ablation_band(cfg, scenes):
    """Lebar band unknown trimap -> SAD/MSE. Butuh adegan dengan mask (bukan trimap tangan)."""
    xs, rows = cfg["ablation_band"], []
    for s in scenes:
        if not s.get("mask"):
            continue
        for c in s.get("gt_crops", []):
            if not p(c["gt"]).exists():
                continue
            gt = read_gray(p(c["gt"]))
            for b in xs:
                _, _, alpha, _ = matte_crop(s, cfg, c["box"], b)
                # dievaluasi di SELURUH crop: SAD-unknown tidak adil antar band karena
                # wilayah unknown-nya berbeda luas
                d = alpha - gt
                rows.append({"scene": s["id"], "crop": Path(c["gt"]).stem, "band": b,
                             "SAD_k": np.abs(d).sum() / 1000, "MSE": (d ** 2).mean()})
    if rows:
        df = pd.DataFrame(rows)
        df.to_csv(OUT / "tables" / "ablation_band.csv", index=False)
        m = df.groupby("band").mean(numeric_only=True)
        line_plot(xs, {k: m.loc[xs, k].tolist() for k in ("SAD_k", "MSE")},
                  "lebar band unknown (px, resolusi kerja)", OUT / "figures" / "ablation_band.png", "Ablation: lebar trimap")


def survey_sheet(imgs, side=640):
    """Satu gambar 2x2 berlabel A-D (untuk Google Form: responden melihat keempatnya sekaligus)."""
    tiles = []
    for letter, im in zip("ABCD", imgs):
        h, w = im.shape[:2]
        s = side / max(h, w)
        t = cv2.resize(im, (round(w * s), round(h * s)), interpolation=cv2.INTER_AREA)
        pad = np.ones((side + 60, side, 3), np.float32)
        y0, x0 = 60 + (side - t.shape[0]) // 2, (side - t.shape[1]) // 2
        pad[y0:y0 + t.shape[0], x0:x0 + t.shape[1]] = t
        cv2.putText(pad, letter, (side // 2 - 20, 48), cv2.FONT_HERSHEY_SIMPLEX, 1.6, (0, 0, 0), 4)
        tiles.append(pad)
    gap = np.ones((side + 60, 20, 3), np.float32)
    row = lambda a, b: np.hstack([a, gap, b])
    return np.vstack([row(tiles[0], tiles[1]), np.ones((20, 2 * side + 20, 3), np.float32), row(tiles[2], tiles[3])])


def make_survey(cache):
    """Urutan acak per adegan; kunci disimpan terpisah. Responden memilih paling realistis.

    survey/form/Gambar_<n>.jpg   -> diunggah ke Google Drive untuk scripts/survey_form.gs
    survey/form_urutan.csv       -> nomor gambar <-> id adegan (boleh dibagikan, tanpa nama metode)
    survey/KUNCI_jangan_dibagikan.csv -> huruf <-> varian
    """
    d = OUT / "survey"
    (d / "form").mkdir(parents=True, exist_ok=True)
    key, order = [], []
    for i, (sid, (F, A, *_, results)) in enumerate(cache.items(), 1):
        names = list(results)
        random.shuffle(names)
        for letter, n in zip("ABCD", names):
            write_rgb(d / f"{sid}_{letter}.png", results[n])
            key.append({"scene": sid, "option": letter, "variant": n})
        # potong di sekitar objek (margin 50% ukuran objek) supaya tepi & warna bisa dinilai,
        # tapi latar di sekitarnya tetap terlihat sebagai konteks
        ys, xs = np.nonzero(A > 0.05)
        m = int(0.5 * max(np.ptp(ys), np.ptp(xs)))
        y0, y1 = max(ys.min() - m, 0), min(ys.max() + m, A.shape[0])
        x0, x1 = max(xs.min() - m, 0), min(xs.max() + m, A.shape[1])
        sheet = survey_sheet([results[n][y0:y1, x0:x1] for n in names])
        cv2.imwrite(str(d / "form" / f"Gambar_{i}.jpg"),
                    cv2.cvtColor((np.clip(sheet, 0, 1) * 255).astype(np.uint8), cv2.COLOR_RGB2BGR),
                    [cv2.IMWRITE_JPEG_QUALITY, 92])
        order.append({"gambar": i, "scene": sid})
    pd.DataFrame(key).to_csv(d / "KUNCI_jangan_dibagikan.csv", index=False)
    pd.DataFrame(order).to_csv(d / "form_urutan.csv", index=False)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default="configs/scenes.json")
    ap.add_argument("--only", help="id adegan")
    a = ap.parse_args()
    set_seed()
    cfg = json.loads((ROOT / a.config).read_text())
    scenes = [s for s in cfg["scenes"] if not a.only or s["id"] == a.only]
    for sub in ("scenes", "tables", "figures"):
        (OUT / sub).mkdir(parents=True, exist_ok=True)

    rows_m, rows_lab, rows_matte, cache = [], [], [], {}
    for s in scenes:
        missing = [k for k in ("fg", "bg", "trimap", "mask", "reference") if s.get(k) and not p(s[k]).exists()]
        if missing:
            print(f"[lewati] {s['id']}: file belum ada -> {missing}")
            continue
        print(f"[adegan] {s['id']}")
        cache[s["id"]] = run_scene(s, cfg, rows_m, rows_lab)
        eval_gt_crops(s, cfg, rows_matte)

    if not cache:
        print("Tidak ada adegan yang bisa dijalankan. Isi configs/scenes.json dan data/.")
        return
    pd.DataFrame(rows_m).to_csv(OUT / "tables" / "methods.csv", index=False)
    pd.DataFrame(rows_lab).to_csv(OUT / "tables" / "lab_gap.csv", index=False)
    if rows_matte:
        pd.DataFrame(rows_matte).to_csv(OUT / "tables" / "matte.csv", index=False)
    ablation_levels(cfg, cache)
    ablation_harm(cfg, cache)
    ablation_band(cfg, [s for s in scenes if s["id"] in cache])
    make_survey(cache)
    resp = ROOT / "data" / "survey" / "responses.csv"
    if resp.exists():
        from src.survey import tally
        table, n = tally(resp, OUT / "survey" / "form_urutan.csv", OUT / "survey" / "KUNCI_jangan_dibagikan.csv")
        table.to_csv(OUT / "tables" / "survey_votes.csv")
        print(f"\nSurvei ({n} responden):\n{table}")
        if n < 5:
            print("  [peringatan] tugas mensyaratkan >= 5 responden")

    df = pd.DataFrame(rows_m)
    cols = [c for c in df.columns if c.startswith(("psnr", "ssim", "lpips"))]
    if cols:
        print("\nRata-rata per varian:\n", df.groupby("variant")[cols].mean().round(4))
    print(f"\nSelesai -> {OUT}")


if __name__ == "__main__":
    main()
