#!/usr/bin/env python3
"""Assign marina.aebra.ru-style collections (series) to artworks on lumierann.ru.

Creates the five series terms (Животные, Море, Пейзажи, Плоды и цвет,
Символизм — slugs as on the reference) and assigns each artwork from
tools/series_mapping.json via the WordPress REST API (admin cookie + nonce).

Usage:
    python tools/assign_series.py --dry-run
    python tools/assign_series.py
"""
import json
import re
import ssl
import sys
import time
import http.cookiejar
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MAPPING = ROOT / "tools" / "series_mapping.json"
CREDS = ROOT / ".env" / "wordpress_lumierann.txt"
SITE = "https://lumierann.ru"
API = SITE + "/wp-json/wp/v2"
UA = "Mozilla/5.0 LumieraContent/1.0"

SERIES_TERMS = [
    {"slug": "animals", "name": "Животные"},
    {"slug": "sea", "name": "Море"},
    {"slug": "landscape", "name": "Пейзажи"},
    {"slug": "flowers", "name": "Плоды и цвет"},
    {"slug": "symbolism", "name": "Символизм"},
]

# Пустые демо-серии из первичного сева — удаляются флагом --cleanup-old.
OLD_EMPTY_SLUGS = {"natyurmorty", "pamyat", "peyzazhi", "portrety", "svet", "tishina"}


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


def ensure_terms(opener, nonce, existing) -> dict[str, int]:  # pragma: no cover — не используется
    by_slug = {term["slug"]: int(term["id"]) for term in existing}
    for term in SERIES_TERMS:
        if term["slug"] in by_slug:
            by_slug.setdefault("_names", {})
            continue
        created = api(opener, nonce, "POST", "/series", json_data={
            "name": term["name"],
            "slug": term["slug"],
        })
        by_slug[created["slug"]] = int(created["id"])
        print(f"  создана серия «{created['name']}» (id {created['id']})")
    return by_slug


def main() -> int:
    dry_run = "--dry-run" in sys.argv
    cleanup = "--cleanup-old" in sys.argv
    cleanup_only = "--cleanup-only" in sys.argv
    if cleanup_only:
        cleanup = True

    mapping = json.loads(MAPPING.read_text(encoding="utf-8"))
    counts: dict[str, int] = {}
    for info in mapping.values():
        counts[info["series_name"]] = counts.get(info["series_name"], 0) + 1
    print("План назначений:")
    for name, n in sorted(counts.items(), key=lambda kv: -kv[1]):
        print(f"  {name}: {n}")

    if dry_run:
        print("\ndry-run: без изменений на сервере.")
        return 0

    opener, nonce = login()

    existing = api(opener, nonce, "GET", "/series?per_page=100")
    by_slug = {t["slug"]: t for t in existing if isinstance(t, dict) and "slug" in t}
    to_create = [t for t in SERIES_TERMS if t["slug"] not in by_slug]
    print(f"\nСерии на сервере: {[ (t['name'], t['count']) for t in existing if isinstance(t, dict) and 'name' in t ]}")
    print(f"Нужно создать: {[t['name'] for t in to_create]}")

    for term in to_create:
        created = api(opener, nonce, "POST", "/series", json_data={
            "name": term["name"],
            "slug": term["slug"],
        })
        by_slug[created["slug"]] = created
        print(f"  создана серия «{created['name']}» (id {created['id']}, /serii/{created['slug']}/)")

    print("\nНазначение серий работам:")
    errors = 0
    if cleanup_only:
        print("  пропущено (--cleanup-only)")
    else:
        for post_id, info in sorted(mapping.items(), key=lambda kv: int(kv[0])):
            term = by_slug.get(info["series_slug"])
            if not term:
                print(f"  ОШИБКА: нет серии {info['series_slug']} для {info['title']}")
                errors += 1
                continue
            try:
                result = api(opener, nonce, "PATCH", f"/artworks/{post_id}", json_data={
                    "series": [int(term["id"])],
                })
                ok = isinstance(result, dict) and "id" in result
                print(f"  #{post_id:>4} {info['title'][:44]:46} -> {info['series_name']}{'  ok' if ok else ''}")
            except RuntimeError as error:
                print(f"  #{post_id:>4} {info['title'][:44]:46} -> FAIL: {str(error)[:120]}")
                errors += 1
            time.sleep(0.8)

    print("\nИтог по сериям:")
    final = api(opener, nonce, "GET", "/series?per_page=100&orderby=count&order=desc")
    for term in final:
        if term.get("count", 0) > 0 or term["slug"] in {t["slug"] for t in SERIES_TERMS}:
            print(f"  {term['name']:<20} count={term['count']}  slug={term['slug']}")

    print(f"\nошибок: {errors}")

    if cleanup:
        print("\nЧистка пустых демо-серий:")
        fresh = api(opener, nonce, "GET", "/series?per_page=100")
        new_slugs = {t["slug"] for t in SERIES_TERMS}
        removed = 0
        for term in fresh:
            if term["slug"] not in new_slugs and int(term.get("count", 0)) == 0 and term["slug"] in OLD_EMPTY_SLUGS:
                api(opener, nonce, "DELETE", f"/series/{int(term['id'])}?force=true")
                print(f"  удалена пустая демо-серия «{term['name']}» (slug={term['slug']})")
                removed += 1
        if not removed:
            print("  пустых демо-серий не осталось.")
        else:
            print(f"  удалено: {removed}")

    print("\nИтог по сериям (после чистки):")
    final2 = api(opener, nonce, "GET", "/series?per_page=100&orderby=count&order=desc")
    for term in final2:
        print(f"  {term['name']:<20} count={term['count']}  slug={term['slug']}")

    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
