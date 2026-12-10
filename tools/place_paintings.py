#!/usr/bin/env python3
"""Place Marina's paintings on lumierann.ru via the WordPress REST API.

Usage:
    python tools/place_paintings.py --dry-run
    python tools/place_paintings.py --limit 1
    python tools/place_paintings.py

Source folder (paintings) resolution order:
    --source "G:\\path\\to\\paintings"
    LUMIERA_PAINTINGS_DIR env var
    <project>/kartiny, then G:\\Мой диск\\Картины
"""
import json
import os
import re
import ssl
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import http.cookiejar
from pathlib import Path

from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parents[1]
SOURCE_CANDIDATES = [
    ROOT / "kartiny",
    Path(r"G:\Мой диск\Картины"),
]
STAGING = ROOT / "build" / "real" / "images"
MANIFEST = ROOT / "tools" / "paintings_manifest.json"
SEED_MANIFEST = ROOT / "tools" / "seed_manifest.json"
CREDS = ROOT / ".env" / "wordpress_lumierann.txt"
SITE = "https://lumierann.ru"
API = SITE + "/wp-json/wp/v2"
UA = "Mozilla/5.0 LumieraContent/1.0"

FEATURED = {
    "Белый конь": "2026-12-02T18:00:00",
    "Маленькая радость": "2026-12-02T19:00:00",
    "Березы на святом озере": "2026-12-02T17:00:00",
    "Девушка с цветком": "2026-12-02T16:00:00",
    "Море и чайки": "2026-12-02T15:00:00",
}

TEXTURE_FILE = "фактура 04.jpg"
TEXTURE_TITLE = "Фрагмент живописи"

ABOUT_CONTENT = """<!-- wp:paragraph {"className":"lead"} -->
<p class="lead">Марина Еремина — художница. Пишет цветы, море, лошадей и пейзажи; в работах — цвет, фактура и настроение.</p>
<!-- /wp:paragraph -->

<!-- wp:paragraph -->
<p>Подробная биография, образование и творческий путь появятся здесь позже. А пока — работы из мастерской: от камерных этюдов до больших полотен.</p>
<!-- /wp:paragraph -->

<!-- wp:heading -->
<h2 class="wp-block-heading">О работе</h2>
<!-- /wp:heading -->

<!-- wp:paragraph -->
<p>Каждая картина создаётся вручную. Марина работает с цветом и фактурой, находя состояние в простых сюжетах: сад, берег, профиль, свет на поверхности.</p>
<!-- /wp:paragraph -->

<!-- wp:heading -->
<h2 class="wp-block-heading">Культурный дневник</h2>
<!-- /wp:heading -->

<!-- wp:paragraph -->
<p>Новости о выставках, музеях и событиях города, а также сообщения Lumiera публикуются в разделе <a href="/kulturnyj-dnevnik/">«Культурный дневник»</a>.</p>
<!-- /wp:paragraph -->"""

COMMISSION_CONTENT = """<!-- wp:paragraph {"className":"lead"} -->
<p class="lead">Портрет или картина по вашему замыслу — от первого разговора до готовой работы. Ниже — как проходит заказ.</p>
<!-- /wp:paragraph -->

<!-- wp:heading -->
<h2 class="wp-block-heading">Как это работает</h2>
<!-- /wp:heading -->

<!-- wp:list {"ordered":true} -->
<ol class="wp-block-list"><!-- wp:list-item --><li>Знакомство: обсуждаем идею, формат, размер и сроки.</li><!-- /wp:list-item --><!-- wp:list-item --><li>Эскиз и согласование: показываю композицию и палитру.</li><!-- /wp:list-item --><!-- wp:list-item --><li>Работа: пишу картину и держу в курсе на ключевых этапах.</li><!-- /wp:list-item --><!-- wp:list-item --><li>Передача: оформление, упаковка и доставка.</li><!-- /wp:list-item --></ol>
<!-- /wp:list -->

<!-- wp:heading -->
<h2 class="wp-block-heading">Форматы</h2>
<!-- /wp:heading -->

<!-- wp:paragraph -->
<p>Портрет по фотографии или с натуры, камерная картина для интерьера, подарок. Размер, материал и оформление обсуждаются индивидуально.</p>
<!-- /wp:paragraph -->

<!-- wp:heading -->
<h2 class="wp-block-heading">Сроки и стоимость</h2>
<!-- /wp:heading -->

<!-- wp:paragraph -->
<p>Срок зависит от размера и сложности. Стоимость рассчитывается после обсуждения замысла. Заполните форму ниже, и я вернусь с предложением.</p>
<!-- /wp:paragraph -->"""

TRANSLIT = {
    "а": "a", "б": "b", "в": "v", "г": "g", "д": "d", "е": "e", "ё": "e",
    "ж": "zh", "з": "z", "и": "i", "й": "y", "к": "k", "л": "l", "м": "m",
    "н": "n", "о": "o", "п": "p", "р": "r", "с": "s", "т": "t", "у": "u",
    "ф": "f", "х": "h", "ц": "ts", "ч": "ch", "ш": "sh", "щ": "shch",
    "ъ": "", "ы": "y", "ь": "", "э": "e", "ю": "yu", "я": "ya",
}


def slugify(text: str) -> str:
    lowered = text.lower()
    transliterated = "".join(TRANSLIT.get(ch, ch) for ch in lowered)
    slug = re.sub(r"[^a-z0-9]+", "-", transliterated).strip("-")
    return slug or "work"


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


def api(opener, nonce, method, path, json_data=None, raw=None, extra_headers=None):
    url = API + path
    headers = {"X-WP-Nonce": nonce, "User-Agent": UA}
    data = None

    if json_data is not None:
        data = json.dumps(json_data).encode("utf-8")
        headers["Content-Type"] = "application/json"
    elif raw is not None:
        data = raw

    if extra_headers:
        headers.update(extra_headers)

    for attempt in range(4):
        try:
            request = urllib.request.Request(url, data=data, headers=headers, method=method)
            with opener.open(request, timeout=90) as response:
                body = response.read().decode("utf-8", "replace")
                return json.loads(body) if body else {}
        except urllib.error.HTTPError as error:
            body = error.read().decode("utf-8", "replace")
            if error.code in (429, 502, 503, 504) and attempt < 3:
                time.sleep(4)
                continue
            raise RuntimeError(f"{method} {path} -> {error.code}: {body[:400]}")
        except Exception:  # noqa: BLE001
            if attempt < 3:
                time.sleep(3)
                continue
            raise

    raise RuntimeError(f"{method} {path} failed")


def load_manifest() -> dict:
    if MANIFEST.exists():
        return json.loads(MANIFEST.read_text(encoding="utf-8"))
    return {"media": {}, "artworks": {}}


def save_manifest(manifest: dict) -> None:
    MANIFEST.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")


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


def prepare_images(names: list[str]) -> dict[str, Path]:
    STAGING.mkdir(parents=True, exist_ok=True)
    prepared = {}

    for name in names:
        source = SOURCE / name
        slug = slugify(Path(name).stem)
        target = STAGING / f"{slug}.jpg"

        if not target.exists():
            with Image.open(source) as image:
                image = ImageOps.exif_transpose(image)
                image.thumbnail((1800, 1800), Image.LANCZOS)
                image.convert("RGB").save(target, "JPEG", quality=88, optimize=True, progressive=True)

        prepared[name] = target

    return prepared


def upload_media(opener, nonce, manifest, name, title, alt) -> int:
    if name in manifest["media"]:
        return int(manifest["media"][name])

    path = STAGING / f"{slugify(Path(name).stem)}.jpg"
    result = api(
        opener,
        nonce,
        "POST",
        "/media",
        raw=path.read_bytes(),
        extra_headers={
            "Content-Type": "image/jpeg",
            "Content-Disposition": f'attachment; filename="{path.name}"',
        },
    )
    media_id = int(result["id"])
    manifest["media"][name] = media_id
    save_manifest(manifest)

    api(opener, nonce, "PATCH", f"/media/{media_id}", json_data={
        "title": title,
        "alt_text": alt,
    })

    print(f"  media {name} -> {media_id}")
    return media_id


def create_artwork(opener, nonce, manifest, name, title, media_id) -> int:
    if name in manifest["artworks"]:
        return int(manifest["artworks"][name])

    payload = {
        "title": title,
        "slug": slugify(title),
        "status": "publish",
        "featured_media": media_id,
        "content": "",
        "meta": {
            "_lumiera_year": 0,
            "_lumiera_price_rub": 0,
            "_lumiera_price_on_request": True,
            "_lumiera_featured": title in FEATURED,
        },
    }

    if title in FEATURED:
        payload["date"] = FEATURED[title]

    result = api(opener, nonce, "POST", "/artworks", json_data=payload)
    post_id = int(result["id"])
    manifest["artworks"][name] = post_id
    save_manifest(manifest)
    print(f"  artwork {title} -> {post_id}")
    return post_id


def delete_old(opener, nonce) -> None:
    if not SEED_MANIFEST.exists():
        return

    old = json.loads(SEED_MANIFEST.read_text(encoding="utf-8"))

    for post_id in old.get("artworks", {}).values():
        try:
            api(opener, nonce, "DELETE", f"/artworks/{int(post_id)}?force=true")
            print(f"  deleted demo artwork {post_id}")
        except RuntimeError as error:
            print(f"  skip artwork {post_id}: {str(error)[:100]}")

    for media_id in old.get("media", {}).values():
        try:
            api(opener, nonce, "DELETE", f"/media/{int(media_id)}?force=true")
            print(f"  deleted demo media {media_id}")
        except RuntimeError as error:
            print(f"  skip media {media_id}: {str(error)[:100]}")

    for post_id in old.get("exhibitions", {}).values():
        try:
            api(opener, nonce, "DELETE", f"/exhibitions/{int(post_id)}?force=true")
            print(f"  deleted demo exhibition {post_id}")
        except RuntimeError as error:
            print(f"  skip exhibition {post_id}: {str(error)[:100]}")


def main() -> int:
    global SOURCE

    dry_run = "--dry-run" in sys.argv
    limit = None
    if "--limit" in sys.argv:
        limit = int(sys.argv[sys.argv.index("--limit") + 1])

    SOURCE = resolve_source(sys.argv)
    print(f"Источник: {SOURCE}")

    files = sorted(p for p in SOURCE.iterdir() if p.is_file() and p.suffix.lower() in {".jpg", ".jpeg", ".png"})
    artwork_files = [p.name for p in files if not p.stem.lower().startswith("фактура")]
    texture_files = [p.name for p in files if p.stem.lower().startswith("фактура")]

    print(f"Картин: {len(artwork_files)}, фактур: {len(texture_files)}")
    prepare_images(artwork_files + ([TEXTURE_FILE] if TEXTURE_FILE in texture_files else []))

    if dry_run:
        for name in artwork_files:
            print("  ", name, "->", slugify(Path(name).stem))
        return 0

    if limit:
        artwork_files = artwork_files[:limit]

    opener, nonce = login()
    manifest = load_manifest()

    print("Загрузка работ:")
    for name in artwork_files:
        title = Path(name).stem
        media_id = upload_media(
            opener, nonce, manifest, name, title,
            f"«{title}» — живопись Марины Ереминой",
        )
        create_artwork(opener, nonce, manifest, name, title, media_id)

    if limit:
        print("Тестовый запуск завершён (--limit).")
        return 0

    if "--skip-maintenance" in sys.argv:
        print("Готово (без обслуживания страниц и удаления демо).")
        return 0

    print("Оформление раздела «О художнике»:")
    texture_id = upload_media(
        opener, nonce, manifest, TEXTURE_FILE, TEXTURE_TITLE,
        "Фрагмент живописи Марины Ереминой",
    )
    api(opener, nonce, "PATCH", "/pages/5", json_data={"featured_media": texture_id})
    api(opener, nonce, "PATCH", "/pages/5", json_data={"content": ABOUT_CONTENT})
    api(opener, nonce, "PATCH", "/pages/6", json_data={"content": COMMISSION_CONTENT})
    print(f"  about page image -> {texture_id}")

    print("Удаление демо-контента:")
    delete_old(opener, nonce)

    print("Готово.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
