"""Cek EXIF semua foto di data/raw/ (bukti foto asli, bukan lewat aplikasi pesan).

    python scripts/check_exif.py
"""
import sys
from pathlib import Path

from PIL import ExifTags

sys.pycache_prefix = str(Path.home() / ".cache" / "cpmk4-pycache")
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.io_utils import open_pil  # noqa: E402  (HEIC via pillow-heif atau sips)

ROOT = Path(__file__).resolve().parents[1]
TAGS = {v: k for k, v in ExifTags.TAGS.items()}
WANT = ["Make", "Model", "DateTimeOriginal"]


def main():
    files = sorted(f for f in (ROOT / "data" / "raw").iterdir()
                   if f.suffix.lower() in {".jpg", ".jpeg", ".heic", ".png"})
    bad = 0
    print(f"{'file':40s} {'kamera':25s} {'waktu':20s} GPS")
    for f in files:
        try:
            ex = open_pil(f).getexif()
        except Exception as e:
            print(f"{f.name:40s} tidak bisa dibuka: {e}")
            bad += 1
            continue
        sub = ex.get_ifd(0x8769)  # Exif sub-IFD: DateTimeOriginal ada di sini
        cam = f"{ex.get(TAGS['Make'], '')} {ex.get(TAGS['Model'], '')}".strip()
        dt = sub.get(TAGS["DateTimeOriginal"], "")
        gps = "ya" if ex.get_ifd(0x8825) else "-"
        if not cam or not dt:
            bad += 1
        print(f"{f.name:40s} {cam or 'KOSONG':25s} {dt or 'KOSONG':20s} {gps}")
    print(f"\n{len(files)} foto, {bad} tanpa EXIF lengkap")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
