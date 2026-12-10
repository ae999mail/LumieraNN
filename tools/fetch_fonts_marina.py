#!/usr/bin/env python3
"""Download self-hosted woff2 subsets for the marina redesign of the Lumiera theme.

Fetches OFL-licensed fonts (Manrope + Cormorant Garamond italic) from Google
Fonts and stores per-subset files next to the existing theme fonts.
"""
import re
import ssl
import urllib.request
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "build/wp-content/themes/lumiera/assets/fonts"
CSS_URL = (
    "https://fonts.googleapis.com/css2"
    "?family=Manrope:wght@300;400;500;600;700"
    "&family=Cormorant+Garamond:ital,wght@1,500"
    "&display=swap"
)
UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)

FAMILY_SLUG = {"Cormorant Garamond": "cormorant-garamond", "Manrope": "manrope"}


def fetch(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    ctx = ssl.create_default_context()
    with urllib.request.urlopen(req, context=ctx, timeout=60) as resp:
        return resp.read()


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    css = fetch(CSS_URL).decode("utf-8")
    blocks = re.findall(r"/\*\s*([\w-]+)\s*\*/\s*@font-face\s*\{(.*?)\}", css, re.S)
    saved = []
    for subset, body in blocks:
        if subset not in ("cyrillic", "latin"):
            continue
        fam = re.search(r"font-family:\s*'([^']+)'", body)
        style = re.search(r"font-style:\s*(\w+)", body)
        weight = re.search(r"font-weight:\s*(\d+)", body)
        src = re.search(r"url\((https://[^)]+)\)", body)
        if not (fam and style and weight and src):
            continue
        slug = FAMILY_SLUG.get(fam.group(1))
        if not slug:
            continue
        suffix = "i" if style.group(1) == "italic" else ""
        name = f"{slug}-{weight.group(1)}{suffix}-{subset}.woff2"
        data = fetch(src.group(1))
        target = OUT / name
        if target.exists() and target.stat().st_size > 0:
            print(f"skip existing {name}")
            continue
        target.write_bytes(data)
        saved.append((name, len(data)))
    for name, size in saved:
        print(f"{name}: {size} bytes")
    print(f"downloaded: {len(saved)} files")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
