#!/usr/bin/env python3
"""Fix known typos in painting image metadata (EXIF XP* fields and XMP arrays).

Edits metadata without re-encoding the image: pyexiv2 (exiv2) rewrites the
EXIF/XMP segments only. Unicode file paths are handled by editing an
ASCII-named temporary copy and copying it back.

Usage:
    python tools/fix_image_metadata.py --dry-run
    python tools/fix_image_metadata.py
    python tools/fix_image_metadata.py --source "G:\\Мой диск\\Картины"
"""
import hashlib
import os
import shutil
import sys
import tempfile
from datetime import date
from pathlib import Path

from PIL import Image

try:
    import pyexiv2
except ImportError:  # pragma: no cover
    raise SystemExit("Нужен pyexiv2: python -m pip install pyexiv2")

ROOT = Path(__file__).resolve().parents[1]
SOURCE_CANDIDATES = [
    ROOT / "kartiny",
    Path(r"G:\Мой диск\Картины"),
]
BACKUP_ROOT = ROOT / "build" / "meta-backup"

# Опечатки в метаданных художницы -> правильное слово.
TYPOS = {
    "гипереализм": "гиперреализм",
    "геперреализм": "гиперреализм",
    "гипперреализм": "гиперреализм",
}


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


def fix_text(text: str) -> str:
    for wrong, right in TYPOS.items():
        text = text.replace(wrong, right)
    return text


def fix_value(value):
    """Return a fixed copy of an EXIF/XMP value, or None when unchanged."""
    if isinstance(value, str):
        fixed = fix_text(value)
        return fixed if fixed != value else None
    if isinstance(value, list):
        fixed = [fix_text(item) if isinstance(item, str) else item for item in value]
        return fixed if fixed != value else None
    if isinstance(value, dict):
        fixed = {
            key: fix_text(item) if isinstance(item, str) else item
            for key, item in value.items()
        }
        return fixed if fixed != value else None
    return None


def pixel_hash(path: Path) -> str:
    with Image.open(path) as image:
        return hashlib.sha256(image.convert("RGB").tobytes()).hexdigest()


def plan_changes(path: Path) -> tuple[dict, dict]:
    exif_updates = {}
    xmp_updates = {}

    with pyexiv2.Image(str(path)) as image:
        for key, value in image.read_exif().items():
            if not key.startswith("Exif.Image.XP"):
                continue
            fixed = fix_value(value)
            if fixed is not None:
                exif_updates[key] = fixed

        for key, value in image.read_xmp().items():
            fixed = fix_value(value)
            if fixed is not None:
                xmp_updates[key] = fixed

    return exif_updates, xmp_updates


def apply_changes(path: Path, exif_updates: dict, xmp_updates: dict) -> bool:
    with pyexiv2.Image(str(path)) as image:
        if exif_updates:
            image.modify_exif(exif_updates)
        if xmp_updates:
            image.modify_xmp(xmp_updates)
    return True


def main() -> int:
    dry_run = "--dry-run" in sys.argv
    source = resolve_source(sys.argv)
    print(f"Источник: {source}")

    files = [
        path for path in sorted(source.iterdir())
        if path.suffix.lower() in {".jpg", ".jpeg", ".png"}
    ]

    work_dir = Path(tempfile.mkdtemp(prefix="lumiera_meta_"))
    backup_dir = BACKUP_ROOT / date.today().isoformat()
    changed_files = 0
    errors = 0

    try:
        for index, path in enumerate(files):
            temp = work_dir / f"{index:03d}{path.suffix.lower()}"
            shutil.copy2(path, temp)

            try:
                exif_updates, xmp_updates = plan_changes(temp)
            except Exception as error:  # noqa: BLE001
                print(f"{path.name}: пропущено ({error})")
                errors += 1
                continue

            if not exif_updates and not xmp_updates:
                continue

            print(f"\n{path.name}")
            for key, value in exif_updates.items():
                print(f"  EXIF {key}: будет исправлено -> {value!r}")
            for key, value in xmp_updates.items():
                print(f"  XMP  {key}: будет исправлено -> {value!r}")

            if dry_run:
                continue

            before_hash = pixel_hash(temp)
            apply_changes(temp, exif_updates, xmp_updates)
            after_hash = pixel_hash(temp)

            if before_hash != after_hash:
                print("  ОШИБКА: пиксели изменились, файл не тронут.")
                errors += 1
                continue

            backup_dir.mkdir(parents=True, exist_ok=True)
            backup = backup_dir / path.name
            if not backup.exists():
                shutil.copy2(path, backup)

            shutil.copy2(temp, path)
            changed_files += 1
            print(f"  исправлено; бэкап: {backup}")

            with pyexiv2.Image(str(temp)) as image:
                leftovers = [
                    key for key, value in image.read_xmp().items()
                    if any(wrong in str(value) for wrong in TYPOS)
                ]
            if leftovers:
                print(f"  ВНИМАНИЕ: остались опечатки в {leftovers}")
                errors += 1
    finally:
        shutil.rmtree(work_dir, ignore_errors=True)

    print(f"\nИсправлено файлов: {changed_files}, ошибок: {errors}")
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
