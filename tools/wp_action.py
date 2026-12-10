#!/usr/bin/env python3
"""Log in to WordPress and call the one-time Lumiera bootstrap endpoint.

Usage:
    python tools/wp_action.py <action> [timeout_seconds]
"""
import http.cookiejar
import json
import re
import ssl
import sys
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CREDS = ROOT / ".env" / "wordpress_lumierann.txt"
SITE = "https://lumierann.ru"
# Токен bootstrap-эндпоинта живёт в .env (в репозиторий не попадает).
TOKEN = (ROOT / ".env" / "bootstrap_token.txt").read_text(encoding="utf-8").strip()
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) LumieraDeploy/1.0"


def load_credentials() -> tuple[str, str]:
    text = CREDS.read_text(encoding="utf-8-sig")
    user = re.search(r"логин\s*-\s*(\S+)", text)
    password = re.search(r"пароль\s*-\s*(.+)", text)
    if not (user and password):
        raise SystemExit("Не удалось прочитать доступ WordPress из .env.")
    return user.group(1), password.group(1)


def build_opener() -> tuple[urllib.request.OpenerDirector, http.cookiejar.CookieJar]:
    jar = http.cookiejar.CookieJar()
    context = ssl.create_default_context()
    opener = urllib.request.build_opener(
        urllib.request.HTTPCookieProcessor(jar),
        urllib.request.HTTPSHandler(context=context),
    )
    opener.addheaders = [("User-Agent", UA)]
    return opener, jar


def update_env_file(old_login: str, old_password: str, new_login: str, new_password: str) -> None:
    text = CREDS.read_text(encoding="utf-8-sig")
    text = text.replace(f"логин - {old_login}", f"логин - {new_login}", 1)
    text = text.replace(f"пароль - {old_password}", f"пароль - {new_password}", 1)
    CREDS.write_text(text, encoding="utf-8")


def login() -> tuple[urllib.request.OpenerDirector, http.cookiejar.CookieJar]:
    user, password = load_credentials()
    opener, jar = build_opener()

    opener.open(SITE + "/wp-login.php", timeout=30).read()

    payload = urllib.parse.urlencode({
        "log": user,
        "pwd": password,
        "wp-submit": "Войти",
        "redirect_to": SITE + "/wp-admin/",
        "testcookie": "1",
    }).encode()

    response = opener.open(SITE + "/wp-login.php", payload, timeout=30)
    body = response.read().decode("utf-8", "replace")

    logged_in = any(cookie.name.startswith("wordpress_logged_in") for cookie in jar)
    if not logged_in:
        snippet = re.sub(r"<[^>]+>", " ", body)
        print("LOGIN FAILED:", " ".join(snippet.split())[:400])
        raise SystemExit(1)

    return opener, jar


def call(action: str, timeout: int) -> int:
    old_login, old_password = load_credentials()
    opener, _ = login()
    url = f"{SITE}/?lumiera_bootstrap={TOKEN}&action={urllib.parse.quote(action)}"
    request = urllib.request.Request(url, headers={"User-Agent": UA})
    response = opener.open(request, timeout=timeout)
    body = response.read().decode("utf-8", "replace")

    try:
        data = json.loads(body)
        new_password = data.pop("password", None) if isinstance(data, dict) else None
        if new_password and data.get("login"):
            update_env_file(old_login, old_password, data["login"], new_password)
            data["password"] = "записан в .env/wordpress_lumierann.txt"
        print(json.dumps(data, ensure_ascii=False, indent=2))
        return 0 if data.get("ok", True) else 2
    except json.JSONDecodeError:
        print("NON-JSON RESPONSE:")
        print(body[:2000])
        return 3


def main() -> int:
    if len(sys.argv) < 2:
        print(__doc__)
        return 1
    timeout = int(sys.argv[2]) if len(sys.argv) > 2 else 600
    return call(sys.argv[1], timeout)


if __name__ == "__main__":
    sys.exit(main())
