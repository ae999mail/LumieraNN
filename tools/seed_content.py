#!/usr/bin/env python3
"""Seed the Lumiera demo catalogue over XML-RPC.

Usage:
    python tools/seed_content.py [--dry-run]
"""
import base64
import datetime
import json
import re
import ssl
import sys
import urllib.request
import xmlrpc.client
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
IMAGES = ROOT / "build" / "seed" / "images"
MANIFEST = ROOT / "tools" / "seed_manifest.json"
CREDS = ROOT / ".env" / "wordpress_lumierann.txt"
SITE = "https://lumierann.ru"
XMLRPC = SITE + "/xmlrpc.php"
USER = "admin"
BLOG_ID = 1

ARTWORKS = [
    dict(slug="tishina", title="Тишина", series="Тишина", technique="Масло, холст", year=2025,
         w=60, h=80, price=72000, status="available", framing="Без рамы", featured=True,
         image="art-01.jpg", date="2026-12-01T10:00:00",
         desc="Камерная работа о паузе и свете. Тёплые слои краски, мягкая фактура, тихое свечение изнутри."),
    dict(slug="teplyy-svet", title="Тёплый свет", series="Свет", technique="Масло, холст", year=2024,
         w=90, h=60, price=85000, status="available", framing="В раме", featured=True,
         image="art-02.jpg", date="2026-11-20T10:00:00",
         desc="Пейзаж-состояние: поздний свет ложится на плоскость, оставляя пространство для дыхания."),
    dict(slug="pamyat-o-lete", title="Память о лете", series="Память", technique="Масло, холст", year=2023,
         w=60, h=80, price=68000, status="sold", framing="Без рамы", featured=False,
         image="art-03.jpg", date="2026-03-12T10:00:00",
         desc="Тёплый слой воспоминания: сад, воздух и ощущение долгого дня."),
    dict(slug="severnyy-veter", title="Северный ветер", series="Пейзажи", technique="Акрил, холст", year=2025,
         w=90, h=120, price=120000, status="available", framing="Без рамы", featured=True,
         image="art-04.jpg", date="2026-10-30T10:00:00",
         desc="Холодный воздух и движение. Работа построена на контрасте плотного цвета и прозрачных слоёв."),
    dict(slug="utro-v-masterskoy", title="Утро в мастерской", series="Свет", technique="Акрил, холст", year=2026,
         w=50, h=70, price=65000, status="available", framing="В раме", featured=False,
         image="art-05.jpg", date="2026-09-18T10:00:00",
         desc="Свет, падающий на рабочий стол: краска, бумага и начало дня."),
    dict(slug="krasnaya-nit", title="Красная нить", series="Память", technique="Масло, холст", year=2022,
         w=50, h=70, price=48000, status="reserved", framing="Без рамы", featured=False,
         image="art-06.jpg", date="2026-02-02T10:00:00",
         desc="Тонкая линия, связывающая фрагменты памяти в одно целое."),
    dict(slug="sad-u-doma", title="Сад у дома", series="Пейзажи", technique="Масло, холст", year=2024,
         w=90, h=60, price=98000, status="available", framing="Без рамы", featured=True,
         image="art-07.jpg", date="2026-11-10T10:00:00",
         desc="Зелёный шум за окном, знакомая точка на карте и свет сквозь листву."),
    dict(slug="vecherniy-etyud", title="Вечерний этюд", series="Пейзажи", technique="Пастель, бумага", year=2021,
         w=90, h=60, price=32000, status="sold", framing="В раме", featured=False,
         image="art-08.jpg", date="2026-01-15T10:00:00",
         desc="Быстрый этюд с натуры: несколько линий и цветовых пятен, сохраняющих вечер."),
    dict(slug="bereg", title="Берег", series="Пейзажи", technique="Масло, холст", year=2025,
         w=90, h=60, price=0, price_on_request=True, status="available", framing="Без рамы", featured=False,
         image="art-09.jpg", date="2026-08-08T10:00:00",
         desc="Горизонт, вода и камень. Работа о границе между движением и покоем."),
    dict(slug="sentyabr", title="Сентябрь", series="Память", technique="Масло, холст", year=2023,
         w=60, h=80, price=82000, status="available", framing="В раме", featured=False,
         image="art-10.jpg", date="2026-07-07T10:00:00",
         desc="Тёплый сентябрьский свет и ощущение начала нового сезона."),
    dict(slug="portret-v-profil", title="Портрет в профиль", series="Портреты", technique="Графика, бумага", year=2022,
         w=50, h=60, price=70000, status="commission", framing="В раме", featured=False,
         image="art-11.jpg", date="2026-06-06T10:00:00",
         desc="Сдержанный графический портрет: линия, силуэт и внимание к человеку."),
    dict(slug="natyurmort-s-grushey", title="Натюрморт с грушей", series="Натюрморты", technique="Масло, холст", year=2020,
         w=90, h=60, price=45000, status="available", framing="Без рамы", featured=True,
         image="art-12.jpg", date="2026-11-01T10:00:00",
         desc="Простой предмет и долгое рассматривание: свет на поверхности, тень и тишина."),
]

EXHIBITIONS = [
    dict(slug="tishina-vystavka", title="«Тишина»", year=2026, venue="Галерея (демо)", city="Москва",
         type="Персональная", start="2026-11-15", end="2027-01-20",
         desc="Персональная выставка живописи: избранные работы о свете и паузе."),
    dict(slug="svet-i-pamyat", title="«Свет и память»", year=2025, venue="Выставочный зал (демо)", city="Санкт-Петербург",
         type="Групповая", start="2025-09-01", end="2025-10-15",
         desc="Групповой проект о памяти места и свете как языке живописи."),
    dict(slug="molodye-hudozhniki", title="«Молодые художники»", year=2024, venue="Центр искусств (демо)", city="Казань",
         type="Участие", start="2024-03-10", end="2024-04-10",
         desc="Участие в смотре молодых художников."),
    dict(slug="osenniy-salon", title="«Осенний салон»", year=2023, venue="Зал (демо)", city="Москва",
         type="Групповая", start="2023-10-05", end="2023-11-05",
         desc="Групповая осенняя экспозиция."),
]


def load_credentials() -> str:
    if not CREDS.exists():
        raise SystemExit(f"Не найден файл с доступом: {CREDS}")
    text = CREDS.read_text(encoding="utf-8-sig")
    match = re.search(r"пароль\s*-\s*(\S+)", text)
    if not match:
        raise SystemExit("Не удалось прочитать пароль WordPress из .env.")
    return match.group(1)


def make_server() -> xmlrpc.client.ServerProxy:
    return xmlrpc.client.ServerProxy(XMLRPC, allow_none=True, use_builtin_types=True)


def load_manifest() -> dict:
    if MANIFEST.exists():
        return json.loads(MANIFEST.read_text(encoding="utf-8"))
    return {"media": {}, "artworks": {}, "exhibitions": {}, "pages": {}}


def save_manifest(manifest: dict) -> None:
    MANIFEST.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")


def ensure_media(server, manifest, password, filename: str) -> int:
    if filename in manifest["media"]:
        try:
            server.wp.getMediaItem(BLOG_ID, USER, password, manifest["media"][filename])
            return int(manifest["media"][filename])
        except xmlrpc.client.Fault:
            pass

    path = IMAGES / filename
    data = {
        "name": filename,
        "type": "image/jpeg",
        "bits": xmlrpc.client.Binary(path.read_bytes()),
        "overwrite": True,
    }
    result = server.wp.uploadFile(BLOG_ID, USER, password, data)
    media_id = int(result["id"])
    manifest["media"][filename] = media_id
    save_manifest(manifest)
    print(f"  media {filename} -> {media_id}")
    return media_id


def ensure_term(server, password, taxonomy: str, name: str) -> int:
    try:
        return int(server.wp.newTerm(BLOG_ID, USER, password, {"name": name, "taxonomy": taxonomy}))
    except xmlrpc.client.Fault:
        for term in server.wp.getTerms(BLOG_ID, USER, password, taxonomy):
            if term["name"] == name:
                return int(term["term_id"])
    raise RuntimeError(f"Не удалось создать термин {taxonomy}/{name}")


def post_date(value: str) -> datetime.datetime:
    return datetime.datetime.fromisoformat(value)


def seed_artwork(server, manifest, password, item: dict) -> None:
    slug = item["slug"]
    if slug in manifest["artworks"]:
        print(f"  artwork {slug}: уже есть (id {manifest['artworks'][slug]})")
        return

    media_id = ensure_media(server, manifest, password, item["image"])
    ensure_term(server, password, "series", item["series"])
    ensure_term(server, password, "technique", item["technique"])

    fields = [
        ("_lumiera_year", str(item["year"])),
        ("_lumiera_width_cm", str(item["w"])),
        ("_lumiera_height_cm", str(item["h"])),
        ("_lumiera_depth_cm", "0"),
        ("_lumiera_size_note", ""),
        ("_lumiera_price_rub", str(item.get("price", 0))),
        ("_lumiera_price_on_request", "1" if item.get("price_on_request") else "0"),
        ("_lumiera_status", item["status"]),
        ("_lumiera_inventory_no", ""),
        ("_lumiera_framing", item.get("framing", "")),
        ("_lumiera_caption_override", ""),
        ("_lumiera_featured", "1" if item.get("featured") else "0"),
        ("_lumiera_demo", "1"),
    ]

    content = {
        "post_type": "artwork",
        "post_status": "publish",
        "post_title": item["title"],
        "post_name": slug,
        "post_content": f"<p>{item['desc']}</p>",
        "post_date": post_date(item["date"]),
        "post_thumbnail": media_id,
        "terms_names": {"series": [item["series"]], "technique": [item["technique"]]},
        "custom_fields": [{"key": key, "value": value} for key, value in fields],
    }

    new_id = int(server.wp.newPost(BLOG_ID, USER, password, content))
    manifest["artworks"][slug] = new_id
    save_manifest(manifest)
    print(f"  artwork {slug} -> {new_id}")

    stored = server.wp.getPost(BLOG_ID, USER, password, new_id, ["custom_fields", "post_thumbnail"])
    meta_keys = {field["key"] for field in stored.get("custom_fields", [])}
    if "_lumiera_year" not in meta_keys:
        print("  ВНИМАНИЕ: защищённые мета-поля не записались через XML-RPC", meta_keys)


def seed_exhibition(server, manifest, password, item: dict) -> None:
    slug = item["slug"]
    if slug in manifest["exhibitions"]:
        print(f"  exhibition {slug}: уже есть")
        return

    fields = [
        ("_lumiera_year", str(item["year"])),
        ("_lumiera_venue", item["venue"]),
        ("_lumiera_city", item["city"]),
        ("_lumiera_type", item["type"]),
        ("_lumiera_date_start", item["start"]),
        ("_lumiera_date_end", item["end"]),
        ("_lumiera_link", ""),
        ("_lumiera_demo", "1"),
    ]

    content = {
        "post_type": "exhibition",
        "post_status": "publish",
        "post_title": item["title"],
        "post_name": slug,
        "post_content": f"<p>{item['desc']}</p>",
        "custom_fields": [{"key": key, "value": value} for key, value in fields],
    }

    new_id = int(server.wp.newPost(BLOG_ID, USER, password, content))
    manifest["exhibitions"][slug] = new_id
    save_manifest(manifest)
    print(f"  exhibition {slug} -> {new_id}")


def rest_page_id(slug: str) -> int | None:
    url = f"{SITE}/index.php?rest_route=/wp/v2/pages&slug={slug}"
    context = ssl.create_default_context()
    with urllib.request.urlopen(url, context=context, timeout=30) as response:
        data = json.loads(response.read().decode("utf-8"))
    return int(data[0]["id"]) if data else None


def attach_about_portrait(server, manifest, password) -> None:
    page_id = manifest.get("pages", {}).get("o-hudozhnike")
    if not page_id:
        page_id = rest_page_id("o-hudozhnike")
        if not page_id:
            print("  about page не найдена, портрет не прикреплён")
            return
        manifest.setdefault("pages", {})["o-hudozhnike"] = page_id
        save_manifest(manifest)

    portrait_id = ensure_media(server, manifest, password, "portrait.jpg")
    server.wp.editPost(BLOG_ID, USER, password, page_id, {
        "post_type": "page",
        "post_thumbnail": portrait_id,
    })
    print(f"  about page {page_id}: портрет {portrait_id}")


def main() -> int:
    dry_run = "--dry-run" in sys.argv
    password = load_credentials()

    if dry_run:
        print("DRY RUN: XML-RPC не вызывается")
        print(f"Работ: {len(ARTWORKS)}, выставок: {len(EXHIBITIONS)}, изображений: {len(ARTWORKS) + 1}")
        return 0

    server = make_server()
    print("Проверка доступа...")
    blogs = server.wp.getUsersBlogs(USER, password)
    print("OK:", blogs[0]["blogName"] if blogs else "?")

    manifest = load_manifest()
    print("Изображения и работы:")
    for item in ARTWORKS:
        seed_artwork(server, manifest, password, item)

    print("Культурный дневник (legacy exhibition records):")
    for item in EXHIBITIONS:
        seed_exhibition(server, manifest, password, item)

    print("Портрет художницы:")
    attach_about_portrait(server, manifest, password)

    print("Готово.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
