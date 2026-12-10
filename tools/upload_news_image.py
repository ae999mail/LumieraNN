#!/usr/bin/env python3
"""Upload a local news image to the lumierann.ru media library.

Prints a JSON result with the attachment id and public source_url on stdout.

Usage:
    python -I tools/upload_news_image.py <image.jpg> [--title "..."] [--alt "..."] [--caption "..."]
"""
import json
import sys
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))
from assign_series import login  # noqa: E402
from publish_culture_news import api_multipart  # noqa: E402


def main() -> int:
    args = sys.argv[1:]
    files = [a for a in args if not a.startswith("--")]
    if not files:
        print(__doc__)
        return 1
    image = Path(files[0])
    if not image.is_file():
        print(f"Файл не найден: {image}")
        return 1

    def flag(name: str) -> str | None:
        return args[args.index(name) + 1] if name in args else None

    title = flag("--title") or image.stem
    alt = flag("--alt") or title
    caption = flag("--caption") or ""

    opener, nonce = login()
    result = api_multipart(opener, nonce, "/media", image, {
        "title": title,
        "alt_text": alt,
        "caption": caption,
        "post_status": "inherit",
    })
    print(json.dumps({
        "ok": True,
        "id": int(result.get("id", 0)),
        "source_url": result.get("source_url", ""),
        "file": result.get("filename", {}).get("file", "") if isinstance(result.get("filename"), dict) else result.get("source_url", ""),
    }, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
