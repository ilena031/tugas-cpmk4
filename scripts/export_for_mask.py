"""Ekspor foto HEIC ke JPEG resolusi penuh (orientasi sudah benar) untuk digambar mask/trimap.

    python scripts/export_for_mask.py IMG_1915 IMG_1894 ...
    python scripts/export_for_mask.py --all

Hasil: outputs/for_mask/<nama>.jpg. Gambar mask di atasnya (Photopea/GIMP/Krita), simpan
sebagai PNG grayscale berukuran SAMA ke data/mask/<nama>.png (putih = objek, hitam = latar)
atau data/trimap/<nama>.png (putih = objek pasti, hitam = latar pasti, abu 128 = unknown).
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.pycache_prefix = str(Path.home() / ".cache" / "cpmk4-pycache")
sys.path.insert(0, str(ROOT))
from src.io_utils import read_rgb, write_rgb  # noqa: E402

raw = ROOT / "data" / "raw"
names = [p.stem for p in sorted(raw.glob("*.HEIC"))] if "--all" in sys.argv else sys.argv[1:]
out = ROOT / "outputs" / "for_mask"
out.mkdir(parents=True, exist_ok=True)
for n in names:
    src = next(raw.glob(f"{n}.*"))
    img = read_rgb(src)
    write_rgb(out / f"{n}.jpg", img)
    print(f"{out / n}.jpg  {img.shape[1]}x{img.shape[0]}")
