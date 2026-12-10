#!/usr/bin/env python3
"""Sync artwork tags/properties stored in the painting image files to lumierann.ru.

Reads XMP keywords (dc:subject) and EXIF XPComment from the source images,
maps them to the site's technique taxonomy and artwork meta (size), and
patches the matched artworks via the WordPress REST API.

Usage:
    python tools/apply_image_tags.py --dry-run
    python tools/apply_image_tags.py
    python tools/apply_image_tags.py --source "G:\\Мой диск\\Картины"
"""
import html
import json
import math
import os
import re
import ssl
import sys
import time
import http.cookiejar
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
SOURCE_CANDIDATES = [
    ROOT / "kartiny",
    Path(r"G:\Мой диск\Картины"),
]
CREDS = ROOT / ".env" / "wordpress_lumierann.txt"
SITE = "https://lumierann.ru"
API = SITE + "/wp-json/wp/v2"
UA = "Mozilla/5.0 LumieraContent/1.0"

# Файл -> термин таксономии technique (id на сайте на 05.12.2026):
#   8  Акрил, холст
#   19 Гиперреализм
TECHNIQUE_BY_WORD = {
    "акрил": 8,
    "гиперреализм": 19,
}

# Опечатки, встречающиеся в метаданных художницы.
KEYWORD_FIXES = {
    "гипереализм": "гиперреализм",
    "геперреализм": "гиперреализм",
    "гипперреализм": "гиперреализм",
}

SIZE_RE = re.compile(r"(\d{1,3})\s*[x×хX]\s*(\d{1,3})")
XMP_MARKER = b"http://ns.adobe.com/xap/1.0/\x00"
SUBJECT_RE = re.compile(r"<dc:subject>(.*?)</dc:subject>", re.S)
LI_RE = re.compile(r"<rdf:li[^>]*>(.*?)</rdf:li>", re.S)


def resolve_source(argv: list[str]) -> Path:
    if "--source" in argv:
        index = argv.index("--source")
        if index + 1 >= len(argv):
            raise SystemExit("--source требует путь к папке с картинами")
        candidates = [Path(argv[index + 1])]
    elif os.environ.get("LUMIERA_PAINTINGS_DIR"):
        candidates = [Path(os.environ["LUMIERA_PAINTINGS_DIR"])]
    else:
        candidates = SOURCE_CANDIDATES

    for candidate in candidates:
        if candidate.is_dir():
            return candidate.resolve()

    checked = ", ".join(str(c) for c in candidates)
    raise SystemExit(
        f"Папка с картинами не найдена. Проверены: {checked}. "
        "Укажите --source или переменную окружения LUMIERA_PAINTINGS_DIR."
    )


def xmp_keywords(path: Path) -> list[str]:
    data = path.read_bytes()
    start = data.find(XMP_MARKER)
    if start == -1:
        return []
    begin = data.find(b"<x:xmpmeta", start)
    end = data.find(b"</x:xmpmeta>", begin)
    if begin == -1 or end == -1:
        return []

    packet = data[begin:end].decode("utf-8", "replace")
    match = SUBJECT_RE.search(packet)
    if not match:
        return []

    return [
        html.unescape(value).strip()
        for value in LI_RE.findall(match.group(1))
        if value.strip()
    ]


def exif_text(path: Path, tag_id: int) -> str:
    with Image.open(path) as image:
        value = image.getexif().get(tag_id)
    if not value:
        return ""
    if isinstance(value, bytes):
        try:
            return value.decode("utf-16-le").strip("\x00").strip()
        except UnicodeDecodeError:
            return value.decode("utf-8", "replace").strip("\x00").strip()
    return str(value).strip()


def normalize_keywords(words: list[str]) -> list[str]:
    result = []
    for word in words:
        lowered = word.strip().lower()
        lowered = KEYWORD_FIXES.get(lowered, lowered)
        if lowered and lowered not in result:
            result.append(lowered)
    return result


def read_file_metadata(path: Path) -> dict:
    keywords = normalize_keywords(xmp_keywords(path) or exif_text(path, 0x9C9E).split(";"))
    comment = exif_text(path, 0x9C9C)
    with Image.open(path) as image:
        width, height = image.size

    return {
        "keywords": keywords,
        "comment": comment,
        "size": orient_size(comment, width, height),
    }


def orient_size(comment: str, width: int, height: int) -> tuple[int, int] | None:
    match = SIZE_RE.search(comment)
    if not match:
        return None

    first, second = int(match.group(1)), int(match.group(2))
    image_ratio = math.log(width / height)
    candidates = [
        (first, second),  # «40x50» -> ширина 40, высота 50
        (second, first),  # «40x50» -> ширина 50, высота 40
    ]
    best = min(candidates, key=lambda pair: abs(math.log(pair[0] / pair[1]) - image_ratio))
    if abs(math.log(best[0] / best[1]) - image_ratio) > math.log(1.25):
        return None
    return best


def load_credentials() -> tuple[str, str]:
    text = CREDS.read_text(encoding="utf-8-sig")
    user = re.search(r"логин\s*-\s*(\S+)", text).group(1)
    password = re.search(r"пароль\s*-\s*(.+)", text).group(1)
    return user, password


def login() -> tuple[urllib.request.OpenerDirector, str]:
    user, password = load_credentials()
    context = ssl.create_default_context()
    jar = http.cookiejar.CookieJar()

    for attempt in range(4):
        try:
            opener = urllib.request.build_opener(
                urllib.request.HTTPCookieProcessor(jar),
                urllib.request.HTTPSHandler(context=context),
            )
            opener.addheaders = [("User-Agent", UA)]
            opener.open(SITE + "/wp-login.php", timeout=40).read()
            opener.open(
                SITE + "/wp-login.php",
                urllib.parse.urlencode({
                    "log": user,
                    "pwd": password,
                    "wp-submit": "Войти",
                    "redirect_to": SITE + "/wp-admin/",
                    "testcookie": "1",
                }).encode(),
                timeout=40,
            ).read()
            body = opener.open(SITE + "/wp-admin/", timeout=40).read().decode("utf-8", "replace")
            match = re.search(r"wpApiSettings\s*=\s*(\{.*?\});", body)
            if not match:
                raise RuntimeError("REST nonce не найден в админке")
            return opener, json.loads(match.group(1))["nonce"]
        except Exception as error:  # noqa: BLE001
            print(f"  login attempt {attempt + 1} failed: {type(error).__name__}")
            time.sleep(3)

    raise RuntimeError("Не удалось войти в админку")


def api(opener, nonce, method, path, json_data=None):
    url = API + path
    headers = {"X-WP-Nonce": nonce, "User-Agent": UA}
    data = None
    if json_data is not None:
        data = json.dumps(json_data).encode("utf-8")
        headers["Content-Type"] = "application/json"

    for attempt in range(4):
        try:
            request = urllib.request.Request(url, data=data, headers=headers, method=method)
            with opener.open(request, timeout=90) as response:
                body = response.read().decode("utf-8", "replace")
                time.sleep(0.8)
                return json.loads(body) if body else {}
        except urllib.error.HTTPError as error:
            body = error.read().decode("utf-8", "replace")
            if error.code in (429, 502, 503, 504) and attempt < 3:
                time.sleep(4)
                continue
            raise RuntimeError(f"{method} {path} -> {error.code}: {body[:400]}")
        except RuntimeError:
            raise
        except Exception:  # noqa: BLE001
            if attempt < 3:
                time.sleep(3)
                continue
            raise

    raise RuntimeError(f"{method} {path} failed")


def fetch_artworks() -> dict[str, dict]:
    request = urllib.request.Request(
        API + "/artworks?per_page=100&_fields=id,title,techniques,meta",
        headers={"User-Agent": UA},
    )
    with urllib.request.urlopen(request, timeout=60) as response:
        items = json.loads(response.read().decode("utf-8", "replace"))

    return {item["title"]["rendered"]: item for item in items}


def build_plan(source: Path, artworks: dict[str, dict]) -> list[dict]:
    plan = []
    for file in sorted(source.iterdir()):
        if file.suffix.lower() not in {".jpg", ".jpeg", ".png"}:
            continue

        title = file.stem
        artwork = artworks.get(title)
        if not artwork:
            continue

        metadata = read_file_metadata(file)
        words = metadata["keywords"] + [metadata["comment"].lower()]
        technique_ids = sorted({
            TECHNIQUE_BY_WORD[word]
            for word in TECHNIQUE_BY_WORD
            if any(word in chunk for chunk in words)
        })

        existing_techniques = [int(value) for value in artwork.get("techniques", [])]
        new_techniques = sorted(set(existing_techniques) | set(technique_ids))

        meta = artwork.get("meta", {})
        payload: dict = {}
        if new_techniques != existing_techniques:
            payload["techniques"] = new_techniques

        meta_payload = {}
        size = metadata["size"]
        if size and not (meta.get("_lumiera_width_cm") and meta.get("_lumiera_height_cm")):
            meta_payload["_lumiera_width_cm"] = size[0]
            meta_payload["_lumiera_height_cm"] = size[1]
        if meta_payload:
            payload["meta"] = meta_payload

        if payload:
            plan.append({
                "file": file.name,
                "id": artwork["id"],
                "title": title,
                "keywords": metadata["keywords"],
                "comment": metadata["comment"],
                "payload": payload,
                "image_size": size,
            })

    return plan


def main() -> int:
    dry_run = "--dry-run" in sys.argv
    source = resolve_source(sys.argv)
    print(f"Источник: {source}")

    artworks = fetch_artworks()
    print(f"Работ на сайте: {len(artworks)}")

    plan = build_plan(source, artworks)
    if not plan:
        print("Нечего обновлять: в метаданных нет новых тегов.")
        return 0

    print("\nПлан изменений:")
    for item in plan:
        changes = []
        if "techniques" in item["payload"]:
            changes.append(f"техники={item['payload']['techniques']}")
        if "meta" in item["payload"]:
            meta = item["payload"]["meta"]
            changes.append(f"размер={meta['_lumiera_width_cm']}×{meta['_lumiera_height_cm']} см")
        print(f"  #{item['id']:>4} {item['title'][:40]:42} {', '.join(changes)}")
        print(f"        теги файла: {item['keywords'] or '—'}; комментарий: {item['comment'] or '—'}")

    if dry_run:
        print("\ndry-run: без изменений на сервере.")
        return 0

    opener, nonce = login()
    errors = 0
    for item in plan:
        try:
            api(opener, nonce, "PATCH", f"/artworks/{item['id']}", json_data=item["payload"])
            print(f"  обновлено #{item['id']} {item['title']}")
        except RuntimeError as error:
            print(f"  FAIL #{item['id']} {item['title']}: {str(error)[:160]}")
            errors += 1

    print("\nПроверка:")
    fresh = fetch_artworks()
    for item in plan:
        artwork = fresh.get(item["title"], {})
        techniques = artwork.get("techniques", [])
        meta = artwork.get("meta", {})
        print(
            f"  #{item['id']:>4} {item['title'][:40]:42} "
            f"техники={techniques} размер={meta.get('_lumiera_width_cm')}×{meta.get('_lumiera_height_cm')}"
        )

    print(f"\nошибок: {errors}")
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
