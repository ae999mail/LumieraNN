#!/usr/bin/env python3
"""Prepare a copy of the Lumiera project for another domain.

The project contains the production domain in several places: tool constants,
the bootstrap token, the default mailbox and page texts. This script rewrites
them for the new site, generates a fresh bootstrap token and writes template
.env files. It never copies or prints production secrets.

Usage:
    python .claude/skills/deploy-lumiera/scripts/prepare_fork.py \
        --site https://example.org --admin-email you@example.org \
        --target ..\\lumiera-example

    # patch the current working copy in place (no .env files are overwritten)
    python .claude/skills/deploy-lumiera/scripts/prepare_fork.py \
        --site https://example.org --admin-email you@example.org --in-place
"""
from __future__ import annotations

import argparse
import re
import secrets
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
PRODUCTION_SITE = "https://lumierann.ru"
TOKEN_RE = re.compile(r'TOKEN\s*=\s*["\']([0-9a-f]{16,})["\']', re.I)


def current_token(work: Path) -> str | None:
    """Read the old bootstrap token from the project itself, never hardcode it."""
    # С 10.12.2026 токен живёт в .env/bootstrap_token.txt (в репозиторий не
    # попадает); раньше он был внутри tools/wp_action.py — старый вариант
    # оставлен как запасной для копий, сделанных до этого изменения.
    token_file = work / ".env" / "bootstrap_token.txt"
    if token_file.is_file():
        value = token_file.read_text(encoding="utf-8-sig").strip()
        if value:
            return value
    path = work / "tools" / "wp_action.py"
    if not path.is_file():
        return None
    match = TOKEN_RE.search(path.read_text(encoding="utf-8-sig"))
    return match.group(1) if match else None

SKIP_DIRS = {
    ".git", ".env", "__pycache__", "node_modules", ".idea", ".vscode",
    ".playwright-mcp", "playwright-mcp-output", ".publish-mcp",
}
SKIP_FILES = {".mcp.json"}  # токены MCP — в форк не попадают
SKIP_PATHS = {
    Path("downloads/core"),
    Path("downloads/cf7"),
    Path("build/meta-backup"),
    Path(".claude/settings.local.json"),
}


def copy_project(target: Path) -> None:
    if target.exists() and any(target.iterdir()):
        raise SystemExit(f"Каталог {target} уже существует и не пуст. Укажите новый путь.")

    def ignore(directory: str, names: list[str]) -> set[str]:
        base = Path(directory)
        ignored = {
            name for name in names
            if name in SKIP_DIRS or name in SKIP_FILES
        }
        for name in names:
            if (base / name).relative_to(ROOT) in SKIP_PATHS:
                ignored.add(name)
        return ignored

    shutil.copytree(ROOT, target, ignore=ignore, dirs_exist_ok=True)
    print(f"Проект скопирован в {target}")


def replace_in_file(path: Path, replacements: list[tuple[str, str]]) -> int:
    if not path.is_file():
        return 0
    text = path.read_text(encoding="utf-8-sig")
    original = text
    for old, new in replacements:
        text = text.replace(old, new)
    if text != original:
        path.write_text(text, encoding="utf-8")
        return 1
    return 0


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--site", required=True, help="Новый адрес сайта, например https://example.org")
    parser.add_argument("--admin-email", required=True, help="Почта администратора/получателя заявок")
    parser.add_argument("--target", type=Path, help="Куда скопировать проект (новая пустая папка)")
    parser.add_argument("--in-place", action="store_true", help="Править текущую папку проекта")
    parser.add_argument("--token", help="Свой bootstrap-токен (по умолчанию случайный)")
    parser.add_argument("--force", action="store_true", help="Разрешить домен lumierann.ru")
    args = parser.parse_args()

    site = args.site.rstrip("/")
    if not re.match(r"^https?://[^/\s]+$", site):
        raise SystemExit("--site должен быть вида https://example.org (без пути в конце).")
    if site == PRODUCTION_SITE and not args.force:
        raise SystemExit(
            "Это боевой адрес. Для копии укажите другой домен; "
            "если правда нужно править боевой проект — добавьте --force."
        )

    email = args.admin_email.strip()
    if "@" not in email:
        raise SystemExit("--admin-email должен быть адресом электронной почты.")

    if bool(args.target) == args.in_place:
        raise SystemExit("Укажите либо --target <папка>, либо --in-place.")

    work = ROOT
    if args.target:
        work = args.target.resolve()
        if work == ROOT or ROOT in work.parents:
            raise SystemExit("--target должен быть вне папки проекта, иначе копирование зациклится.")
        copy_project(work)

    token = args.token or secrets.token_hex(24)
    if not re.fullmatch(r"[0-9a-fA-F]{16,}", token):
        raise SystemExit("--token должен содержать только hex-символы (минимум 16).")
    host = re.sub(r"^https?://", "", site).split("/")[0]
    # Токен ищем в исходном проекте: копия (--target) не содержит .env, там его нет.
    old_token = current_token(ROOT)
    token_pair = [(old_token, token)] if old_token else []
    if not old_token:
        print("Старый bootstrap-токен не найден — заменяю только значение нового токена в mu-плагине.")

    changed = 0

    # Tools: production site and client-specific defaults.
    for path in (work / "tools").glob("*.py"):
        changed += replace_in_file(
            path,
            token_pair
            + [
                ("marina@lumierann.ru", email),
                ("webmaster@lumierann.ru", email),
                ("https://lumierann.ru", site),
                ("lumierann.ru", host),
            ],
        )

    for path in (work / "tools").glob("*.js"):
        changed += replace_in_file(
            path,
            [("https://lumierann.ru", site), ("lumierann.ru", host)],
        )

    contacts = work / "tools" / "set_contacts.py"
    if contacts.is_file():
        text = contacts.read_text(encoding="utf-8-sig")
        text = re.sub(r'^DEFAULT_PHONE = .*$', 'DEFAULT_PHONE = ""', text, flags=re.M)
        text = re.sub(r'^DEFAULT_TELEGRAM = .*$', 'DEFAULT_TELEGRAM = ""', text, flags=re.M)
        text = re.sub(r'^DEFAULT_VK = .*$', 'DEFAULT_VK = ""', text, flags=re.M)
        contacts.write_text(text, encoding="utf-8")

    # Bootstrap plugin: token, mailbox, site fallback, policy text.
    bootstrap = work / "build" / "wp-content" / "mu-plugins" / "lumiera-bootstrap.php"
    changed += replace_in_file(
        bootstrap,
        token_pair
        + [
            ("marina@lumierann.ru", email),
            ("webmaster@lumierann.ru", email),
            ("https://lumierann.ru", site),
            ("lumierann.ru", host),
        ],
    )
    if bootstrap.is_file():
        # Токен заменяем всегда, даже если старое значение не нашли (иначе в
        # форк уедет боевой токен). Константа — единственное место, где он
        # хранится внутри mu-плагина.
        define_re = re.compile(
            r"(define\s*\(\s*'LUMIERA_BOOTSTRAP_TOKEN'\s*,\s*')([0-9a-fA-F]+)(')"
        )
        text = bootstrap.read_text(encoding="utf-8-sig")
        text = define_re.sub(r"\g<1>" + token + r"\g<3>", text)
        if text != bootstrap.read_text(encoding="utf-8-sig"):
            bootstrap.write_text(text, encoding="utf-8")
            changed += 1
    else:
        print(
            "ВНИМАНИЕ: build/wp-content/mu-plugins/lumiera-bootstrap.php не найден "
            "(файл не публикуется в открытом репозитории — внутри живой токен). "
            "Возьмите его из рабочей копии проекта, иначе установщик (страницы, "
            "меню, формы и действия wp_action.py) работать не будет."
        )

    # Theme header link.
    changed += replace_in_file(
        work / "build" / "wp-content" / "themes" / "lumiera" / "style.css",
        [("https://lumierann.ru", site)],
    )

    # The snapshot contains page texts with the old domain.
    script_dir = work / ".claude" / "skills" / "deploy-lumiera" / "scripts"
    changed += replace_in_file(
        script_dir / "catalog_snapshot.json",
        [("https://lumierann.ru", site), ("lumierann.ru", host)],
    )
    for name in ("export_catalog.py", "import_catalog.py"):
        changed += replace_in_file(script_dir / name, [("https://lumierann.ru", site)])

    # Do not leave instructions that could publish from a fork to production.
    changed += replace_in_file(
        work / ".claude" / "skills" / "ai-news-to-social" / "skill.md",
        [("https://lumierann.ru", site), ("lumierann.ru", host)],
    )

    # .env templates (never overwrite an existing file).
    env_dir = work / ".env"
    env_dir.mkdir(exist_ok=True)

    wp_env = env_dir / "wordpress_lumierann.txt"
    if not wp_env.exists():
        wp_env.write_text(
            "Установлен Web-скрипт 'WordPress'.\n\n"
            "логин - admin\n"
            "пароль - ВАШ_ПАРОЛЬ_АДМИНИСТРАТОРА\n\n"
            "База данных\n"
            "имя пользователя - ВАШ_ПОЛЬЗОВАТЕЛЬ_БД\n"
            "пароль - ВАШ_ПАРОЛЬ_БД\n",
            encoding="utf-8",
        )
        print(f"Создан шаблон {wp_env} — заполните админский логин и пароль.")

    ftp_env = env_dir / "ftp_lumierann.txt"
    if not ftp_env.exists():
        ftp_env.write_text(
            "FTP server\n"
            f"{host}\n"
            "User\n"
            "ВАШ_FTP_ЛОГИН\n"
            "Password\n"
            "ВАШ_FTP_ПАРОЛЬ\n",
            encoding="utf-8",
        )
        print(f"Создан шаблон {ftp_env} — заполните FTP-доступ.")

    # wp_action.py с 10.12.2026 читает токен отсюда; держим его в согласии с mu-плагином.
    token_file = env_dir / "bootstrap_token.txt"
    token_file.write_text(token + "\n", encoding="utf-8")

    print(
        "\nГотово.\n"
        f"  Домен:       {site}\n"
        f"  Почта:       {email}\n"
        "  Новый token: в mu-плагине и .env/bootstrap_token.txt (в консоль не выводится).\n"
        f"  Файлов изменено: {changed}\n"
        "\nДальше: заполните .env, затем следуйте разделам skill.md «Свой хостинг» "
        "или «Локальная среда»."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
