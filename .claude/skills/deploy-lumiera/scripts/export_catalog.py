#!/usr/bin/env python3
"""Export the current Lumiera catalogue to catalog_snapshot.json.

The snapshot is what import_catalog.py replays on a fresh WordPress: series,
techniques, every artwork with its passport meta, and the edited page texts.
Run it after changing the catalogue on the live site.

Usage:
    python .claude/skills/deploy-lumiera/scripts/export_catalog.py
    python .claude/skills/deploy-lumiera/scripts/export_catalog.py --site https://staging.example.org
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import date
from pathlib import Path
from urllib.parse import urlparse

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[3]
sys.path.insert(0, str(HERE))

from wp_client import WPClient  # noqa: E402

META_KEYS = (
    "_lumiera_year",
    "_lumiera_width_cm",
    "_lumiera_height_cm",
    "_lumiera_depth_cm",
    "_lumiera_size_note",
    "_lumiera_price_rub",
    "_lumiera_price_on_request",
    "_lumiera_status",
    "_lumiera_inventory_no",
    "_lumiera_framing",
    "_lumiera_caption_override",
    "_lumiera_featured",
)


def image_name(media: dict | None) -> str | None:
    if not media:
        return None
    url = media.get("source_url") or ""
    name = Path(urlparse(url).path).name
    return name or None


def embedded(item: dict, key: str) -> dict | None:
    group = (item.get("_embedded") or {}).get(key) or []
    return group[0] if group and isinstance(group[0], dict) else None


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--site", default=os.environ.get("LUMIERA_SITE", "https://lumierann.ru"))
    parser.add_argument("--user")
    parser.add_argument("--password")
    parser.add_argument("--creds", type=Path, default=PROJECT / ".env" / "wordpress_lumierann.txt")
    parser.add_argument("--output", type=Path, default=HERE / "catalog_snapshot.json")
    args = parser.parse_args()

    client = WPClient(args.site, args.user, args.password, args.creds).login()

    series = client.api("GET", "/series?per_page=100")
    techniques = client.api("GET", "/techniques?per_page=100")
    series_by_id = {int(term["id"]): term for term in series}
    techniques_by_id = {int(term["id"]): term for term in techniques}

    artworks = client.api(
        "GET",
        "/artworks?per_page=100&context=edit&orderby=date&order=asc&_embed=wp:featuredmedia",
    )
    pages = client.api(
        "GET",
        "/pages?per_page=100&context=edit&_embed=wp:featuredmedia",
    )

    result = {
        "version": 1,
        "generated_at": date.today().isoformat(),
        "source_site": args.site.rstrip("/"),
        "series": [{"name": t["name"], "slug": t["slug"]} for t in series],
        "techniques": [{"name": t["name"], "slug": t["slug"]} for t in techniques],
        "artworks": [],
        "pages": [],
    }

    for item in artworks:
        meta = item.get("meta") or {}
        result["artworks"].append(
            {
                "title": item["title"]["raw"],
                "slug": item["slug"],
                "date": item["date"],
                "image": image_name(embedded(item, "wp:featuredmedia")),
                "series": [
                    series_by_id[int(term_id)]["slug"]
                    for term_id in (item.get("series") or [])
                    if int(term_id) in series_by_id
                ],
                "techniques": [
                    techniques_by_id[int(term_id)]["slug"]
                    for term_id in (item.get("technique") or [])
                    if int(term_id) in techniques_by_id
                ],
                "meta": {key: meta.get(key) for key in META_KEYS if key in meta},
            }
        )

    for item in pages:
        result["pages"].append(
            {
                "title": item["title"]["raw"],
                "slug": item["slug"],
                "content": item["content"]["raw"],
                "featured_image": image_name(embedded(item, "wp:featuredmedia")),
            }
        )

    args.output.write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(
        f"Снимок сохранён: {args.output}\n"
        f"Серий: {len(result['series'])}, техник: {len(result['techniques'])}, "
        f"работ: {len(result['artworks'])}, страниц: {len(result['pages'])}."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
