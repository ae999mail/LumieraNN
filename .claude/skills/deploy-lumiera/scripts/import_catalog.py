#!/usr/bin/env python3
"""Replay catalog_snapshot.json on a fresh Lumiera WordPress.

Creates the series and techniques, uploads the artwork images from
build/real/images, creates every artwork with its passport meta, and replaces
the page texts (About, Commission, Contacts, Policy) with the snapshot.

Prerequisites: WordPress is installed, the Lumiera theme is active, the
bootstrap action `setup` has created the pages/menu, and pretty permalinks
are enabled.

Usage (local Docker):
    python .claude/skills/deploy-lumiera/scripts/import_catalog.py \
        --site http://localhost:8080 --user admin --password local-admin

Usage (own hosting):
    python .claude/skills/deploy-lumiera/scripts/import_catalog.py \
        --site https://example.org

Flags: --dry-run, --limit N, --update (refresh existing items), --images DIR.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[3]
sys.path.insert(0, str(HERE))

from wp_client import WPClient  # noqa: E402


def ensure_term(client: WPClient, taxonomy: str, term: dict, cache: dict[str, int]) -> int:
    slug = term["slug"]
    if slug in cache:
        return cache[slug]

    base = "/" + taxonomy
    found = client.api("GET", f"{base}?slug={slug}&per_page=100")
    if found:
        term_id = int(found[0]["id"])
    else:
        created = client.api("POST", base, {"name": term["name"], "slug": slug})
        term_id = int(created["id"])
        print(f"  {taxonomy}: создан «{term['name']}» ({slug})")

    cache[slug] = term_id
    return term_id


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--site", default=os.environ.get("LUMIERA_SITE", "https://lumierann.ru"))
    parser.add_argument("--user")
    parser.add_argument("--password")
    parser.add_argument("--creds", type=Path, default=PROJECT / ".env" / "wordpress_lumierann.txt")
    parser.add_argument("--snapshot", type=Path, default=HERE / "catalog_snapshot.json")
    parser.add_argument("--images", type=Path, default=PROJECT / "build" / "real" / "images")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument(
        "--update",
        action="store_true",
        help="Обновлять уже существующие работы (страницы применяются из снимка всегда).",
    )
    parser.add_argument("--limit", type=int)
    args = parser.parse_args()

    snapshot = json.loads(args.snapshot.read_text(encoding="utf-8"))
    artworks = snapshot["artworks"]
    if args.limit:
        artworks = artworks[: args.limit]

    missing = [
        item["image"]
        for item in artworks
        if not item.get("image") or not (args.images / item["image"]).is_file()
    ]
    if missing:
        raise SystemExit(
            "Не хватает изображений в "
            f"{args.images}: {', '.join(missing)}"
        )

    if args.dry_run:
        print(f"Снимок: {args.snapshot}")
        print(f"Изображений: {len(artworks)} в {args.images}")
        print(f"Серий: {len(snapshot['series'])}, техник: {len(snapshot['techniques'])}")
        for item in artworks:
            print(f"  {item['title']} -> {item['image']}")
        return 0

    client = WPClient(args.site, args.user, args.password, args.creds).login()
    print(f"Подключено: {args.site}")

    series_cache: dict[str, int] = {}
    technique_cache: dict[str, int] = {}
    for term in snapshot["series"]:
        ensure_term(client, "series", term, series_cache)
    for term in snapshot["techniques"]:
        ensure_term(client, "techniques", term, technique_cache)

    media_cache: dict[str, int] = {}
    created = updated = skipped = 0

    print("Работы:")
    for item in artworks:
        existing = client.api(
            "GET", f"/artworks?slug={item['slug']}&context=edit&per_page=1"
        )

        if existing and not args.update:
            skipped += 1
            print(f"  = {item['title']} (уже есть)")
            continue

        image_path = args.images / item["image"]
        payload = {
            "title": item["title"],
            "slug": item["slug"],
            "status": "publish",
            "date": item["date"],
            "meta": item.get("meta") or {},
            "series": [series_cache[slug] for slug in item.get("series", [])],
            "technique": [technique_cache[slug] for slug in item.get("techniques", [])],
        }

        if existing:
            post_id = int(existing[0]["id"])
            if not existing[0].get("featured_media"):
                media_cache[item["image"]] = client.upload_media(
                    image_path,
                    title=item["title"],
                    alt=f"«{item['title']}» — живопись",
                )
                payload["featured_media"] = media_cache[item["image"]]
            client.api("PATCH", f"/artworks/{post_id}", payload)
            updated += 1
            print(f"  ~ {item['title']} (обновлено)")
            continue

        if item["image"] not in media_cache:
            media_cache[item["image"]] = client.upload_media(
                image_path,
                title=item["title"],
                alt=f"«{item['title']}» — живопись",
            )
        payload["featured_media"] = media_cache[item["image"]]

        client.api("POST", "/artworks", payload)
        created += 1
        print(f"  + {item['title']}")

    print("Страницы:")
    for page in snapshot["pages"]:
        existing = client.api("GET", f"/pages?slug={page['slug']}&context=edit&per_page=1")
        if not existing:
            print(f"  ! /{page['slug']}/ не найдена — сначала выполните action setup")
            continue

        page_id = int(existing[0]["id"])
        client.api("PATCH", f"/pages/{page_id}", {"content": page["content"]})

        if page.get("featured_image") and not existing[0].get("featured_media"):
            image_path = args.images / page["featured_image"]
            if image_path.is_file():
                if page["featured_image"] not in media_cache:
                    media_cache[page["featured_image"]] = client.upload_media(
                        image_path,
                        title=page["title"],
                        alt=page["title"],
                    )
                client.api(
                    "PATCH",
                    f"/pages/{page_id}",
                    {"featured_media": media_cache[page["featured_image"]]},
                )
        print(f"  ~ /{page['slug']}/")

    print(
        f"Готово: создано {created}, обновлено {updated}, пропущено {skipped}. "
        f"Медиа загружено: {len(media_cache)}."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
