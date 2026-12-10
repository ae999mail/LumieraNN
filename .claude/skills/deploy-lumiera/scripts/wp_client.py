#!/usr/bin/env python3
"""Small WordPress REST client used by the Lumiera deployment scripts.

Logs in with the regular WordPress login form (admin cookie) and talks to
/wp-json/wp/v2 with the X-WP-Nonce header. No plugins or application
passwords are required.
"""
from __future__ import annotations

import http.cookiejar
import json
import mimetypes
import re
import ssl
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

UA = "Mozilla/5.0 LumieraDeploy/1.0"


def load_credentials(path: Path) -> tuple[str, str] | None:
    """Read the `логин - ...` / `пароль - ...` pair from the .env file."""
    if not path.is_file():
        return None

    text = path.read_text(encoding="utf-8-sig")
    user = re.search(r"логин\s*-\s*(\S+)", text)
    password = re.search(r"пароль\s*-\s*(.+)", text)
    if not user or not password:
        return None

    return user.group(1), password.group(1).strip()


class WPClient:
    def __init__(
        self,
        site: str,
        user: str | None = None,
        password: str | None = None,
        creds_file: Path | None = None,
        pacing: float = 0.8,
    ) -> None:
        self.site = site.rstrip("/")
        self.api_base = self.site + "/wp-json/wp/v2"
        self.pacing = pacing
        self.opener = None
        self.nonce = ""

        if not user or not password:
            if creds_file is None:
                raise SystemExit("Не переданы логин/пароль и не указан файл .env.")
            creds = load_credentials(creds_file)
            if not creds:
                raise SystemExit(f"В {creds_file} нет строк «логин - …» и «пароль - …».")
            user, password = creds

        self.user = user
        self.password = password

    # ------------------------------------------------------------------ login

    def login(self) -> "WPClient":
        context = ssl.create_default_context()
        jar = http.cookiejar.CookieJar()
        opener = urllib.request.build_opener(
            urllib.request.HTTPCookieProcessor(jar),
            urllib.request.HTTPSHandler(context=context),
        )
        opener.addheaders = [("User-Agent", UA)]

        last_error: Exception | None = None
        for attempt in range(4):
            try:
                opener.open(self.site + "/wp-login.php", timeout=40).read()
                opener.open(
                    self.site + "/wp-login.php",
                    urllib.parse.urlencode(
                        {
                            "log": self.user,
                            "pwd": self.password,
                            "wp-submit": "Войти",
                            "redirect_to": self.site + "/wp-admin/",
                            "testcookie": "1",
                        }
                    ).encode(),
                    timeout=40,
                ).read()

                if not any(c.name.startswith("wordpress_logged_in") for c in jar):
                    raise RuntimeError("WordPress не установил cookie авторизации.")

                body = opener.open(self.site + "/wp-admin/", timeout=40).read().decode("utf-8", "replace")
                match = re.search(r"wpApiSettings\s*=\s*(\{.*?\});", body)
                if not match:
                    raise RuntimeError("REST nonce не найден на странице /wp-admin/.")

                self.opener = opener
                self.nonce = json.loads(match.group(1))["nonce"]
                return self
            except Exception as error:  # noqa: BLE001 - retried below
                last_error = error
                time.sleep(3)

        raise SystemExit(f"Не удалось войти в {self.site}: {last_error}")

    # -------------------------------------------------------------------- api

    def api(
        self,
        method: str,
        path: str,
        json_data: dict | None = None,
        raw: bytes | None = None,
        extra_headers: dict[str, str] | None = None,
    ):
        if self.opener is None:
            raise RuntimeError("Сначала вызовите login().")

        url = path if path.startswith("http") else self.api_base + path
        headers = {"X-WP-Nonce": self.nonce, "User-Agent": UA}
        data = None

        if json_data is not None:
            data = json.dumps(json_data).encode("utf-8")
            headers["Content-Type"] = "application/json"
        elif raw is not None:
            data = raw
        if extra_headers:
            headers.update(extra_headers)

        last_error: Exception | None = None
        for attempt in range(4):
            try:
                request = urllib.request.Request(url, data=data, headers=headers, method=method)
                with self.opener.open(request, timeout=120) as response:
                    body = response.read().decode("utf-8", "replace")
                time.sleep(self.pacing)
                return json.loads(body) if body else {}
            except urllib.error.HTTPError as error:
                detail = error.read().decode("utf-8", "replace")[:500]
                # 429/5xx are worth retrying; 4xx are usually a real mistake.
                if error.code in (429, 500, 502, 503, 504) and attempt < 3:
                    last_error = error
                    time.sleep(5 + attempt * 5)
                    continue
                raise RuntimeError(f"{method} {path} -> HTTP {error.code}: {detail}") from error
            except Exception as error:  # noqa: BLE001 - retried below
                last_error = error
                time.sleep(3 + attempt * 3)

        raise RuntimeError(f"{method} {path} не удался: {last_error}")

    def upload_media(self, file_path: Path, title: str = "", alt: str = "") -> int:
        content_type = mimetypes.guess_type(file_path.name)[0] or "image/jpeg"
        result = self.api(
            "POST",
            "/media",
            raw=file_path.read_bytes(),
            extra_headers={
                "Content-Type": content_type,
                "Content-Disposition": f'attachment; filename="{file_path.name}"',
            },
        )
        media_id = int(result["id"])

        if title or alt:
            self.api("PATCH", f"/media/{media_id}", {"title": title or file_path.stem, "alt_text": alt})

        return media_id
