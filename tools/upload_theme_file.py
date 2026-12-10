#!/usr/bin/env python3
"""Upload one file from the local theme build to the live theme over FTPS."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from deploy_ftp import connect, ensure_dir, upload  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
THEME = ROOT / "build" / "wp-content" / "themes" / "lumiera"


def main() -> int:
    if len(sys.argv) < 2:
        print("usage: python tools/upload_theme_file.py <relative/path.php>")
        return 1

    rel = sys.argv[1].replace("\\", "/")
    local = THEME / rel
    if not local.is_file():
        raise SystemExit(f"Локальный файл не найден: {local}")

    remote_dir = "wp-content/themes/lumiera/" + (rel.rsplit("/", 1)[0] if "/" in rel else "")
    name = rel.rsplit("/", 1)[-1]

    ftp = connect()
    ensure_dir(ftp, remote_dir)
    upload(ftp, local, name)
    ftp.quit()
    return 0


if __name__ == "__main__":
    sys.exit(main())
