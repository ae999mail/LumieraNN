#!/usr/bin/env python3
"""Rename the «Работы» nav menu item to «Галерея» on lumierann.ru.

Finds the nav-menu item of type post_type_archive/object=artwork and patches
its title via the WordPress REST API (admin cookie + nonce).

Usage:
    python tools/rename_menu_works.py --dry-run
    python tools/rename_menu_works.py
"""
import json
import sys
import time

from assign_series import api, login

OLD_TITLE = "Работы"
NEW_TITLE = "Галерея"


def main() -> int:
    dry_run = "--dry-run" in sys.argv

    opener, nonce = login()
    items = api(opener, nonce, "GET", "/menu-items?per_page=100&context=view")
    print(f"пунктов меню: {len(items)}")

    targets = [
        item for item in items
        if item.get("type") == "post_type_archive"
        and item.get("object") == "artwork"
    ]
    if not targets:
        targets = [
            item for item in items
            if (item.get("title") or {}).get("rendered", "").strip() == OLD_TITLE
        ]

    if not targets:
        print("пункт «Работы» (архив работ) не найден — ничего не делаю")
        return 1

    for item in targets:
        title = (item.get("title") or {}).get("raw") or (item.get("title") or {}).get("rendered", "")
        menu_id = item.get("menus")
        print(f"найден: id={item['id']} menu={menu_id} title=«{title}» object={item.get('object')} type={item.get('type')}")

        if dry_run:
            print(f"  dry-run: переименовать в «{NEW_TITLE}»")
            continue

        result = api(opener, nonce, "PATCH", f"/menu-items/{int(item['id'])}", json_data={
            "title": {"raw": NEW_TITLE},
        })
        new_title = (result.get("title") or {}).get("rendered")
        print(f"  обновлён: новое название «{new_title}»")

    if not dry_run:
        time.sleep(0.8)
        check = api(opener, nonce, "GET", f"/menu-items/{int(targets[0]['id'])}?context=view")
        print(f"проверка: «{(check.get('title') or {}).get('rendered')}» (menu={check.get('menus')})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
