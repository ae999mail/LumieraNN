#!/usr/bin/env python3
"""Download Cyrillic+Latin woff2 subsets for the theme fonts from Google Fonts."""
import re
import ssl
import sys
import urllib.request
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "build/wp-content/themes/lumiera/assets/fonts"
CSS_URL = (
    "https://fonts.googleapis.com/css2"
    "?family=Cormorant+Garamond:ital,wght@0,400;0,500;0,600;1,400"
    "&family=Inter:wght@400;500&display=swap"
)
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36")

FAMILY_SLUG = {"Cormorant Garamond": "cormorant-garamond", "Inter": "inter"}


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
        (OUT / name).write_bytes(data)
        saved.append((name, len(data)))
    for name, size in saved:
        print(f"{name}: {size} bytes")
    print(f"total files: {len(saved)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
