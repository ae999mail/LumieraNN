#!/usr/bin/env python3
"""Create a new administrator, reassign content, delete the old admin."""
import re
import secrets
import sys
import xmlrpc.client
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CREDS = ROOT / ".env" / "wordpress_lumierann.txt"
SITE = "https://lumierann.ru"
XMLRPC = SITE + "/xmlrpc.php"
BLOG_ID = 1
NEW_LOGIN = "lumiera_admin"


def read_credentials() -> tuple[str, str, str]:
    text = CREDS.read_text(encoding="utf-8-sig")
    login = re.search(r"логин\s*-\s*(\S+)", text)
    password = re.search(r"пароль\s*-\s*(\S+)", text)
    if not (login and password):
        raise SystemExit("Не удалось прочитать доступ WordPress.")
    return login.group(1), password.group(1), text


def main() -> int:
    old_login, old_password, text = read_credentials()
    server = xmlrpc.client.ServerProxy(XMLRPC, allow_none=True, use_builtin_types=True)

    profile = server.wp.getProfile(BLOG_ID, old_login, old_password)
    old_id = int(profile["user_id"])
    email = profile.get("email") or "marina@lumierann.ru"

    new_password = secrets.token_urlsafe(18)
    new_id = None

    try:
        new_id = int(server.wp.newUser(BLOG_ID, old_login, old_password, {
            "user_login": NEW_LOGIN,
            "user_pass": new_password,
            "user_email": email,
            "display_name": "Lumiera",
            "role": "administrator",
        }))
        print(f"Создан администратор {NEW_LOGIN} (id {new_id})")
    except xmlrpc.client.Fault as fault:
        print(f"Не удалось создать {NEW_LOGIN}: {fault.faultString}")
        users = server.wp.getUsers(BLOG_ID, old_login, old_password, {"role": "administrator"})
        for user in users:
            if user["user_login"] == NEW_LOGIN:
                new_id = int(user["user_id"])
                print(f"Пользователь {NEW_LOGIN} уже существует (id {new_id}); пароль не менялся.")
                break

    if not new_id:
        raise SystemExit("Новый администратор не найден — старый не удалён.")

    if new_id == old_id:
        raise SystemExit("Старый и новый пользователь совпадают — остановка.")

    try:
        server.wp.getUsersBlogs(NEW_LOGIN, new_password)
    except xmlrpc.client.Fault as fault:
        raise SystemExit(f"Новый пользователь не может войти: {fault.faultString}")

    server.wp.deleteUser(BLOG_ID, old_login, old_password, old_id, new_id)
    print(f"Старый администратор {old_login} (id {old_id}) удалён, контент передан {NEW_LOGIN}.")

    text = text.replace(f"логин - {old_login}", f"логин - {NEW_LOGIN}", 1)
    text = text.replace(f"пароль - {old_password}", f"пароль - {new_password}", 1)
    CREDS.write_text(text, encoding="utf-8")

    print(f"Новый логин: {NEW_LOGIN}")
    print("Новый пароль записан в .env/wordpress_lumierann.txt (не выводится).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
