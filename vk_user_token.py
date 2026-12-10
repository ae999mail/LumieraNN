#!/usr/bin/env python3
"""Получение и обновление пользовательского токена VK для загрузки фото на стену.

Зачем: `photos.getWallUploadServer` работает только с ключом ПОЛЬЗОВАТЕЛЯ
(групповой токен его не умеет). Этот скрипт получает такой ключ и записывает
его в `.mcp.json` -> `VK_USER_TOKEN`, откуда его читает `tools/vk_attach_photo.py`.

Два режима авторизации:

1. `login` — официальный VK ID, OAuth 2.1 + PKCE (Authorization Code Flow).
   Access token живёт 1 час, refresh token — до ~180 дней. Требуется приложение
   в кабинете VK ID (client_id, при конфиденциальном приложении — service_token)
   и зарегистрированный «Доверенный redirect URL».
   Важно: права `photos`/`wall` в VK ID относятся к расширенным и выдаются
   после согласования с поддержкой VK. Если приложение их не получило,
   `photos.getWallUploadServer` вернёт ошибку — тогда используйте `legacy`.

2. `legacy` — старый implicit flow для Standalone-приложений, созданных до
   переезда на VK ID. Даёт бессрочный токен (`offline`), сразу с правами
   `photos,wall`. Если приложение новое, VK покажет Security Error.

Команды:
    python vk_user_token.py login        # войти через VK ID (PKCE)
    python vk_user_token.py refresh      # обновить access token
    python vk_user_token.py refresh --force
    python vk_user_token.py legacy       # старый implicit flow
    python vk_user_token.py status       # что сохранено и когда истекает
    python vk_user_token.py check        # проверить users.get и загрузку фото

Конфигурация и токены хранятся в `.env/vk_user_token.json` (не в git).
Сам токен в консоль не выводится — только маска.
"""
import argparse
import base64
import hashlib
import json
import os
import re
import secrets
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import webbrowser
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CONFIG_PATH = ROOT / ".env" / "vk_user_token.json"
PENDING_PATH = ROOT / ".env" / "vk_user_token_pending.json"
MCP_PATH = ROOT / ".mcp.json"

VKID_AUTH = "https://id.vk.ru/authorize"
VKID_TOKEN = "https://id.vk.ru/oauth2/auth"
VK_OAUTH = "https://oauth.vk.com/authorize"
VK_API = "https://api.vk.com/method/"
VK_API_VERSION = "5.199"
UA = "Mozilla/5.0 LumieraVKToken/1.0"

DEFAULT_REDIRECT = "https://vk.ru/blank.html"
DEFAULT_SCOPE = "photos wall"
LEGACY_SCOPE = "photos,wall,offline"

DEFAULTS = {
    "client_id": "",
    "service_token": "",
    "redirect_uri": DEFAULT_REDIRECT,
    "scope": DEFAULT_SCOPE,
    "access_token": None,
    "refresh_token": None,
    "device_id": None,
    "state": None,
    "expires_at": 0,
    "user_id": None,
    "token_scope": None,
    "updated_at": None,
}


def out(text: str = "") -> None:
    print(text)


def warn(text: str) -> None:
    print(f"⚠ {text}")


def die(text: str) -> "NoReturn":  # noqa: F821
    print(f"✖ {text}")
    raise SystemExit(1)


def mask(token: str | None) -> str:
    if not token:
        return "—"
    if len(token) <= 14:
        return "***"
    return f"{token[:8]}…{token[-4:]}"


def b64url(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")


def pkce_pair() -> tuple[str, str]:
    verifier = secrets.token_urlsafe(64)
    challenge = b64url(hashlib.sha256(verifier.encode("ascii")).digest())
    return verifier, challenge


def load_config(path: Path = CONFIG_PATH) -> dict:
    config = dict(DEFAULTS)
    if path.is_file():
        try:
            saved = json.loads(path.read_text(encoding="utf-8-sig"))
        except (OSError, ValueError) as error:
            die(f"Не удалось прочитать {path}: {error}")
        if isinstance(saved, dict):
            config.update(saved)
    return config


def save_config(config: dict, path: Path = CONFIG_PATH) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    config["updated_at"] = datetime.now().isoformat(timespec="seconds")
    payload = json.dumps(config, ensure_ascii=False, indent=2) + "\n"
    temp = path.with_suffix(path.suffix + ".tmp")
    temp.write_text(payload, encoding="utf-8")
    try:
        if os.name != "nt":
            os.chmod(temp, 0o600)
    except OSError:
        pass
    os.replace(temp, path)
    out(f"Конфигурация сохранена: {path}")


def update_mcp_token(token: str, path: Path = MCP_PATH) -> None:
    """Точечно заменить VK_USER_TOKEN, не переформатируя .mcp.json."""
    if not path.is_file():
        warn(f"{path} не найден — токен не записан в конфигурацию MCP.")
        return
    text = path.read_text(encoding="utf-8")
    pattern = re.compile(r'("VK_USER_TOKEN"\s*:\s*")[^"]*(")')
    if not pattern.search(text):
        warn('В .mcp.json нет ключа "VK_USER_TOKEN" — добавьте его вручную.')
        return
    updated = pattern.sub(lambda match: match.group(1) + token + match.group(2), text, count=1)
    temp = path.with_suffix(path.suffix + ".tmp")
    temp.write_text(updated, encoding="utf-8")
    os.replace(temp, path)
    out("VK_USER_TOKEN обновлён в .mcp.json")


def post_form(url: str, params: dict) -> dict:
    data = urllib.parse.urlencode(params).encode("utf-8")
    request = urllib.request.Request(
        url,
        data=data,
        headers={
            "Content-Type": "application/x-www-form-urlencoded",
            "User-Agent": UA,
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=40) as response:
            body = response.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as error:
        body = error.read().decode("utf-8", "replace")
        raise RuntimeError(f"HTTP {error.code}: {body[:400]}") from error
    try:
        return json.loads(body)
    except ValueError:
        raise RuntimeError(f"Ответ не JSON: {body[:400]}")


def parse_redirect(raw: str) -> dict:
    """Разобрать адрес редиректа: payload (JSON) или прямые query-параметры."""
    text = raw.strip()
    if not text:
        return {}
    if "://" not in text and "=" in text:
        text = DEFAULT_REDIRECT + "?" + text.lstrip("?")
    parsed = urllib.parse.urlparse(text)
    values: dict[str, str] = {}
    for chunk in (parsed.query, parsed.fragment):
        if chunk:
            values.update({key: items[0] for key, items in urllib.parse.parse_qs(chunk).items()})
    if "payload" in values:
        try:
            payload = json.loads(values["payload"])
        except ValueError:
            payload = {}
        if isinstance(payload, dict):
            values.update({key: str(value) for key, value in payload.items()})
    return values


def ask_redirect() -> str:
    out()
    out("Откройте ссылку, войдите и разрешите доступ.")
    out("После редиректа скопируйте ПОЛНЫЙ адрес из адресной строки и вставьте сюда.")
    try:
        return input("Адрес редиректа (Enter — отмена): ").strip()
    except (EOFError, KeyboardInterrupt):
        return ""


def read_redirect(args: argparse.Namespace) -> str:
    raw = args.redirect_url or ask_redirect()
    if not raw:
        die("Адрес редиректа не получен.")
    return raw


def build_url(base: str, params: dict) -> str:
    # quote, а не quote_plus: VK ожидает %20 в scope, а не «+».
    return base + "?" + urllib.parse.urlencode(params, quote_via=urllib.parse.quote)


def store_tokens(config: dict, payload: dict) -> None:
    access = payload.get("access_token")
    if not access:
        die(f"VK не вернул access_token: {payload}")
    config["access_token"] = access
    if payload.get("refresh_token"):
        config["refresh_token"] = payload["refresh_token"]
    if payload.get("user_id") is not None:
        config["user_id"] = payload.get("user_id")
    if payload.get("scope"):
        config["token_scope"] = payload.get("scope")
    expires_in = payload.get("expires_in")
    try:
        expires_in = int(expires_in)
    except (TypeError, ValueError):
        expires_in = 0
    config["expires_at"] = int(time.time()) + expires_in if expires_in else 0


def print_token_summary(config: dict) -> None:
    if not config.get("access_token"):
        out("Access token: нет")
        return
    out(f"Пользователь: {config.get('user_id') or '—'}")
    out(f"Права: {config.get('token_scope') or '—'}")
    expires_at = config.get("expires_at") or 0
    if expires_at:
        left = expires_at - int(time.time())
        when = datetime.fromtimestamp(expires_at).strftime("%d.%m.%Y %H:%M")
        out(f"Access token до: {when} (осталось {max(left, 0) // 60} мин)")
    else:
        out("Access token: без срока действия")
    out(f"Refresh token: {'есть' if config.get('refresh_token') else 'нет'}")


def save_pending(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + ".tmp")
    temp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    try:
        if os.name != "nt":
            os.chmod(temp, 0o600)
    except OSError:
        pass
    os.replace(temp, path)


def load_pending(path: Path) -> dict | None:
    if not path.is_file():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def exchange_code(config: dict, client_id: str, redirect_uri: str,
                  verifier: str, state: str, code: str, device_id: str) -> dict:
    params = {
        "grant_type": "authorization_code",
        "code": code,
        "code_verifier": verifier,
        "client_id": client_id,
        "device_id": device_id,
        "redirect_uri": redirect_uri,
        "state": state,
    }
    if config.get("service_token"):
        params["service_token"] = config["service_token"]

    out("Меняю код на токены…")
    try:
        payload = post_form(VKID_TOKEN, params)
    except RuntimeError as error:
        die(str(error))
    if payload.get("error"):
        die(f"VK ID: {payload['error']} — {payload.get('error_description', '')}")
    return payload


def cmd_login(args: argparse.Namespace) -> int:
    config = load_config(Path(args.config))
    if args.client_id:
        config["client_id"] = args.client_id
    if args.service_token:
        config["service_token"] = args.service_token
    if args.redirect_uri:
        config["redirect_uri"] = args.redirect_uri
    if args.scope:
        config["scope"] = args.scope

    if args.start and args.finish:
        die("Выберите что-то одно: --start или --finish.")

    if args.finish:
        pending = load_pending(PENDING_PATH)
        if not pending:
            die("Нет сохранённого запроса. Сначала выполните login --start.")
        client_id = pending["client_id"]
        redirect_uri = pending["redirect_uri"]
        verifier = pending["verifier"]
        state = pending["state"]
        values = parse_redirect(read_redirect(args))
        if values.get("error"):
            die(f"VK ID: {values['error']} — {values.get('error_description', '')}")
        if values.get("state") and values["state"] != state:
            die("state не совпал: ответ мог быть подменён, повторите вход.")
        code = values.get("code")
        device_id = values.get("device_id")
        if not code or not device_id:
            die("В адресе нет code/device_id. Скопируйте адрес целиком, вместе с payload.")
        payload = exchange_code(config, client_id, redirect_uri, verifier, state, code, device_id)
        config["device_id"] = device_id
        config["state"] = state
        store_tokens(config, payload)
        save_config(config, Path(args.config))
        update_mcp_token(config["access_token"], Path(args.mcp))
        try:
            PENDING_PATH.unlink()
        except OSError:
            pass
        print_token_summary(config)
        if "photos" not in (config.get("token_scope") or "").split():
            warn("В выданных правах нет photos — загрузка фото на стену не сработает.")
        return 0

    client_id = str(config.get("client_id") or "").strip()
    if not client_id:
        die("Нужен client_id приложения VK ID (--client-id или .env/vk_user_token.json).")

    verifier, challenge = pkce_pair()
    state = secrets.token_urlsafe(32)
    url = build_url(VKID_AUTH, {
        "response_type": "code",
        "client_id": client_id,
        "redirect_uri": config["redirect_uri"],
        "state": state,
        "code_challenge": challenge,
        "code_challenge_method": "S256",
        "scope": config["scope"],
        "scheme": "dark",
    })

    if args.start:
        save_pending(PENDING_PATH, {
            "client_id": client_id,
            "redirect_uri": config["redirect_uri"],
            "verifier": verifier,
            "state": state,
        })
        out("Ссылка для входа в VK ID (код действует около 10 минут):")
        out(url)
        if not args.no_browser:
            try:
                webbrowser.open(url)
            except Exception:  # noqa: BLE001
                pass
        out()
        out("После входа скопируйте полный адрес страницы vk-auth.html и выполните:")
        out('  python vk_user_token.py login --finish --redirect-url "АДРЕС"')
        return 0

    out("Ссылка для входа в VK ID:")
    out(url)
    if not args.no_browser:
        try:
            webbrowser.open(url)
        except Exception:  # noqa: BLE001
            pass

    values = parse_redirect(read_redirect(args))
    if values.get("error"):
        die(f"VK ID: {values['error']} — {values.get('error_description', '')}")
    if values.get("state") and values["state"] != state:
        die("state не совпал: ответ мог быть подменён, повторите вход.")
    code = values.get("code")
    device_id = values.get("device_id")
    if not code or not device_id:
        die("В адресе нет code/device_id. Скопируйте адрес целиком, вместе с payload.")

    payload = exchange_code(config, client_id, config["redirect_uri"], verifier, state, code, device_id)
    config["device_id"] = device_id
    config["state"] = state
    store_tokens(config, payload)
    save_config(config, Path(args.config))
    update_mcp_token(config["access_token"], Path(args.mcp))
    print_token_summary(config)

    if "photos" not in (config.get("token_scope") or "").split():
        warn("В выданных правах нет photos — загрузка фото на стену не сработает.")
        warn("Запросите расширенный доступ в VK ID или используйте режим legacy.")
    return 0


def cmd_refresh(args: argparse.Namespace) -> int:
    config = load_config(Path(args.config))
    access = config.get("access_token")
    expires_at = int(config.get("expires_at") or 0)
    if not args.force and access and (not expires_at or expires_at > time.time() + 300):
        out("Access token ещё действует — обновление не требуется (--force чтобы обновить).")
        update_mcp_token(access, Path(args.mcp))
        print_token_summary(config)
        return 0

    refresh_token = config.get("refresh_token")
    client_id = str(config.get("client_id") or "").strip()
    device_id = config.get("device_id")
    if not refresh_token or not client_id or not device_id:
        die("Нет refresh_token/client_id/device_id. Выполните login заново.")

    params = {
        "grant_type": "refresh_token",
        "refresh_token": refresh_token,
        "client_id": client_id,
        "device_id": device_id,
        "state": secrets.token_urlsafe(32),
    }
    if config.get("service_token"):
        params["service_token"] = config["service_token"]

    out("Обновляю токены…")
    try:
        payload = post_form(VKID_TOKEN, params)
    except RuntimeError as error:
        die(str(error))
    if payload.get("error"):
        die(f"VK ID: {payload['error']} — {payload.get('error_description', '')}")

    # Refresh token одноразовый: сохраняем новую пару сразу.
    store_tokens(config, payload)
    save_config(config, Path(args.config))
    update_mcp_token(config["access_token"], Path(args.mcp))
    print_token_summary(config)
    return 0


def cmd_legacy(args: argparse.Namespace) -> int:
    config = load_config(Path(args.config))
    if args.client_id:
        config["client_id"] = args.client_id
    client_id = str(config.get("client_id") or "").strip()
    if not client_id:
        die("Нужен client_id Standalone-приложения (--client-id).")

    redirect_uri = args.redirect_uri or "https://oauth.vk.com/blank.html"
    scope = args.scope or LEGACY_SCOPE
    url = build_url(VK_OAUTH, {
        "client_id": client_id,
        "display": "page",
        "redirect_uri": redirect_uri,
        "scope": scope,
        "response_type": "token",
        "v": VK_API_VERSION,
        "revoke": "1",
    })

    out("Ссылка для входа (старый implicit flow):")
    out(url)
    if not args.no_browser:
        try:
            webbrowser.open(url)
        except Exception:  # noqa: BLE001
            pass

    values = parse_redirect(read_redirect(args))
    if values.get("error"):
        die(f"VK: {values['error']} — {values.get('error_description', '')}")
    token = values.get("access_token")
    if not token:
        die("В адресе нет access_token. Если VK показал Security Error — приложение новое, используйте login.")
    try:
        expires_in = int(values.get("expires_in") or 0)
    except ValueError:
        expires_in = 0

    config["access_token"] = token
    config["refresh_token"] = None
    config["device_id"] = None
    config["state"] = None
    config["user_id"] = values.get("user_id")
    config["token_scope"] = values.get("scope")
    config["expires_at"] = int(time.time()) + expires_in if expires_in else 0
    save_config(config, Path(args.config))
    update_mcp_token(token, Path(args.mcp))
    print_token_summary(config)
    return 0


def cmd_status(args: argparse.Namespace) -> int:
    config = load_config(Path(args.config))
    out(f"Конфигурация: {args.config}")
    out(f"client_id: {config.get('client_id') or '—'}")
    out(f"redirect_uri: {config.get('redirect_uri') or '—'}")
    out(f"scope в запросе: {config.get('scope') or '—'}")
    out(f"access_token: {mask(config.get('access_token'))}")
    print_token_summary(config)

    expires_at = int(config.get("expires_at") or 0)
    if expires_at and expires_at <= time.time():
        warn("Access token истёк — выполните refresh.")
    mcp_token = read_mcp_token(Path(args.mcp))
    if config.get("access_token") and mcp_token and mcp_token != config.get("access_token"):
        warn("В .mcp.json записан другой токен — выполните refresh, чтобы синхронизировать.")
    return 0


def read_mcp_token(path: Path) -> str | None:
    if not path.is_file():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data["mcpServers"]["content-factory"]["env"].get("VK_USER_TOKEN")
    except (OSError, ValueError, KeyError):
        return None


def read_group_id(path: Path) -> str | None:
    if not path.is_file():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data["mcpServers"]["content-factory"]["env"].get("VK_GROUP_ID")
    except (OSError, ValueError, KeyError):
        return None


def vk_call(method: str, token: str, params: dict) -> dict:
    body = {"access_token": token, "v": VK_API_VERSION, **params}
    try:
        return post_form(VK_API + method, body)
    except RuntimeError as error:
        return {"error": {"error_msg": str(error)}}


def cmd_check(args: argparse.Namespace) -> int:
    config = load_config(Path(args.config))
    token = config.get("access_token")
    if not token:
        die("Токена нет — выполните login или legacy.")

    user = vk_call("users.get", token, {})
    if user.get("error"):
        error = user["error"]
        die(f"users.get: {error.get('error_code')} — {error.get('error_msg')}")
    users = user.get("response") or []
    who = users[0] if users else {}
    out(f"users.get: OK — {who.get('first_name', '')} {who.get('last_name', '')} (id {who.get('id', '?')})")

    group_id = args.group_id or read_group_id(Path(args.mcp))
    if not group_id:
        warn("Не найден VK_GROUP_ID — проверка загрузки фото пропущена.")
        return 0
    upload = vk_call("photos.getWallUploadServer", token, {"group_id": group_id})
    if upload.get("error"):
        error = upload["error"]
        warn(f"photos.getWallUploadServer: {error.get('error_code')} — {error.get('error_msg')}")
        warn("Скорее всего, у токена нет права photos. Нужен расширенный доступ VK ID или legacy-токен.")
        return 1
    out("photos.getWallUploadServer: OK — токен подходит для загрузки фото на стену.")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Пользовательский токен VK для загрузки фото на стену сообщества.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Примеры:\n"
            "  python vk_user_token.py login --client-id 1234567\n"
            "  python vk_user_token.py legacy --client-id 1234567\n"
            "  python vk_user_token.py refresh\n"
            "  python vk_user_token.py check\n"
        ),
    )
    parser.add_argument("--config", default=str(CONFIG_PATH), help="путь к JSON с токенами")
    parser.add_argument("--mcp", default=str(MCP_PATH), help="путь к .mcp.json")
    sub = parser.add_subparsers(dest="command", required=True)

    login = sub.add_parser("login", help="VK ID OAuth 2.1 + PKCE")
    login.add_argument("--client-id")
    login.add_argument("--service-token", help="сервисный ключ для конфиденциального приложения")
    login.add_argument("--redirect-uri", help=f"по умолчанию {DEFAULT_REDIRECT}")
    login.add_argument("--scope", help=f"по умолчанию «{DEFAULT_SCOPE}»")
    login.add_argument("--redirect-url", help="адрес редиректа, если не хотите вставлять вручную")
    login.add_argument("--start", action="store_true", help="только выдать ссылку и сохранить PKCE-запрос")
    login.add_argument("--finish", action="store_true", help="завершить вход по адресу редиректа")
    login.add_argument("--no-browser", action="store_true")
    login.set_defaults(func=cmd_login)

    refresh = sub.add_parser("refresh", help="обновить access token по refresh token")
    refresh.add_argument("--force", action="store_true", help="обновить, даже если токен ещё жив")
    refresh.set_defaults(func=cmd_refresh)

    legacy = sub.add_parser("legacy", help="старый implicit flow (бессрочный токен)")
    legacy.add_argument("--client-id")
    legacy.add_argument("--redirect-uri", default="https://oauth.vk.com/blank.html")
    legacy.add_argument("--scope", default=LEGACY_SCOPE)
    legacy.add_argument("--redirect-url")
    legacy.add_argument("--no-browser", action="store_true")
    legacy.set_defaults(func=cmd_legacy)

    status = sub.add_parser("status", help="показать сохранённый токен и срок")
    status.set_defaults(func=cmd_status)

    check = sub.add_parser("check", help="проверить users.get и загрузку фото")
    check.add_argument("--group-id")
    check.set_defaults(func=cmd_check)

    return parser


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    parser = build_parser()
    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
