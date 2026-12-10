#!/usr/bin/env python3
"""Deploy the cultural diary templates and the matching mu-plugin changes.

Usage:
    python -I tools/deploy_culture_section.py --check-only
    python -I tools/deploy_culture_section.py

The second command uploads only files changed for the cultural diary. After it
finishes, run `python tools/wp_action.py culture_section` to update the menu and
flush rewrite rules on the live site.
"""
import sys
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))
from deploy_ftp import connect, upload  # noqa: E402

ROOT = TOOLS.parent
THEME = ROOT / "build" / "wp-content" / "themes" / "lumiera"
MU = ROOT / "build" / "wp-content" / "mu-plugins"

THEME_FILES = [
    "archive-exhibition.php",
    "single-exhibition.php",
    "template-parts/sections/exhibitions.php",
    "inc/query.php",
    "inc/template-tags.php",
    "assets/css/main.css",
]
MU_FILES = [
    "lumiera-core.php",
    "lumiera-bootstrap.php",
]


def main() -> int:
    missing = [f"theme/{name}" for name in THEME_FILES if not (THEME / name).is_file()]
    missing += [f"mu/{name}" for name in MU_FILES if not (MU / name).is_file()]
    if missing:
        print("MISSING:", missing)
        return 1

    if "--check-only" in sys.argv:
        print(f"OK: {len(THEME_FILES) + len(MU_FILES)} deployment files present")
        return 0

    ftp = connect()
    print("FTP connected.")
    ftp.cwd("/")
    for name in THEME_FILES:
        upload(ftp, THEME / name, "wp-content/themes/lumiera/" + name)
    for name in MU_FILES:
        upload(ftp, MU / name, "wp-content/mu-plugins/" + name)
    ftp.quit()
    print(f"done: {len(THEME_FILES) + len(MU_FILES)} files uploaded")
    print("next: python tools/wp_action.py culture_section")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
