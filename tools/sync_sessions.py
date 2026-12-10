#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""Двусторонняя синхронизация сессий Claude Code: профиль <-> папка проекта.

СТАТУС 10.12.2026: синхронизация ОТКЛЮЧЕНА по решению пользователя —
транскрипты сессий хранятся только локально в профиле; хуки SessionStart/
SessionEnd убраны из .claude/settings.json, папка проекта\\sessions\\ на Drive
удалена. Без явного флага --enable скрипт ничего не синхронизирует; запускать
только по явной просьбе пользователя.

Локальная папка: %USERPROFILE%\\.claude\\projects\\G-----------AIWork-LumieraNN
В папке проекта: sessions\\ (Google Drive)

Раньше вызывался хуками SessionStart/SessionEnd; теперь только вручную:
python -I tools/sync_sessions.py --enable

Правила:
- файл есть в двух местах — побеждает более свежий (mtime, допуск 2 с);
- файл есть только в профиле — выгружается в sessions\\;
- файл есть только в sessions\\ — заливается в профиль;
- copy2 сохраняет mtime, поэтому повторные запуски не трогают неизменённые файлы;
- удаление НЕ переносится: чтобы удалить сессию навсегда, удалите её файл в двух
  местах (профиль и sessions\\), иначе она вернётся при следующем запуске.

Слаг папки профиля G-----------AIWork-LumieraNN соответствует пути
G:\Мой диск\AIWork\LumieraNN; на машине с другим корнем Drive путь будет другим.
"""
import os
import shutil
import sys
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
SLUG = "G-----------AIWork-LumieraNN"
LOCAL = Path.home() / ".claude" / "projects" / SLUG
REMOTE = PROJECT / "sessions"
SKIP_DIRS = {"memory"}   # память переносится отдельным junction'ом (.claude/memory)
REPARSE = 0x400          # FILE_ATTRIBUTE_REPARSE_POINT
TOL = 2.0                # допуск по mtime, сек

try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except Exception:
    pass


def is_reparse(p: Path) -> bool:
    try:
        return bool(p.stat().st_file_attributes & REPARSE)
    except (OSError, AttributeError):
        return False


def scan(root: Path) -> dict:
    """rel-posix -> (mtime, size); junction'ы и memory пропускаются."""
    out = {}
    if not root.is_dir():
        return out
    for dirpath, dirnames, filenames in os.walk(root):
        base = Path(dirpath)
        dirnames[:] = [d for d in dirnames
                       if d not in SKIP_DIRS and not is_reparse(base / d)]
        for name in filenames:
            p = base / name
            if is_reparse(p):
                continue
            try:
                st = p.stat()
            except OSError:
                continue
            out[p.relative_to(root).as_posix()] = (st.st_mtime, st.st_size)
    return out


def main() -> int:
    if "--enable" not in sys.argv:
        print("sync_sessions: отключена 10.12.2026 — история сессий только локально; "
              "разовый запуск: python -I tools/sync_sessions.py --enable")
        return 0
    try:
        REMOTE.mkdir(parents=True, exist_ok=True)
        LOCAL.mkdir(parents=True, exist_ok=True)
    except OSError as e:
        print(f"sync_sessions: нет доступа к папкам ({e})", file=sys.stderr)
        return 0  # не блокируем сессию из-за синхронизации

    loc, rem = scan(LOCAL), scan(REMOTE)
    pushed = pulled = skipped = errors = 0

    for rel in sorted(set(loc) | set(rem)):
        l_meta, r_meta = loc.get(rel), rem.get(rel)
        if r_meta is None:
            src, dst, direction = LOCAL / rel, REMOTE / rel, "push"
        elif l_meta is None:
            src, dst, direction = REMOTE / rel, LOCAL / rel, "pull"
        elif abs(l_meta[0] - r_meta[0]) <= TOL:
            skipped += 1
            continue
        elif l_meta[0] > r_meta[0]:
            src, dst, direction = LOCAL / rel, REMOTE / rel, "push"
        else:
            src, dst, direction = REMOTE / rel, LOCAL / rel, "pull"
        try:
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
            if direction == "push":
                pushed += 1
            else:
                pulled += 1
        except OSError as e:
            errors += 1
            print(f"  !! {rel}: {e}", file=sys.stderr)

    print(f"sync_sessions: выгружено {pushed}, залито {pulled}, "
          f"без изменений {skipped} (в профиле {len(loc)}, в {REMOTE.name} {len(rem)})")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
