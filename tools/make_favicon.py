#!/usr/bin/env python3
"""Build favicon set for lumierann.ru from assets/icon.jpg."""
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "assets" / "icon.jpg"
OUT = ROOT / "build" / "favicons"


def resize(image: Image.Image, size: int) -> Image.Image:
    return image.resize((size, size), Image.Resampling.LANCZOS)


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)

    with Image.open(SOURCE) as source:
        rgb = ImageOps.exif_transpose(source).convert("RGB")

    sizes = {
        "favicon-512.png": 512,
        "favicon-192.png": 192,
        "apple-touch-icon.png": 180,
        "favicon-32x32.png": 32,
        "favicon-16x16.png": 16,
    }

    for name, size in sizes.items():
        resize(rgb, size).save(OUT / name, optimize=True)
        print(name)

    icons = [resize(rgb, size) for size in (48, 32, 16)]
    icons[0].save(OUT / "favicon.ico", format="ICO", append_images=icons[1:], sizes=[(48, 48), (32, 32), (16, 16)])
    print("favicon.ico")

    return 0


if __name__ == "__main__":
    import sys

    from PIL import ImageOps

    sys.exit(main())
