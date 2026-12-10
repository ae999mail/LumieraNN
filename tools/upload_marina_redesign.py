#!/usr/bin/env python3
"""Upload the marina redesign build of the Lumiera theme over FTPS."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from deploy_ftp import connect, upload  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
THEME = ROOT / "build" / "wp-content" / "themes" / "lumiera"

FILES = [
    # core templates
    "header.php",
    "footer.php",
    "front-page.php",
    "index.php",
    "page.php",
    "single.php",
    "404.php",
    "search.php",
    "single-artwork.php",
    "archive-exhibition.php",
    "single-exhibition.php",
    "theme.json",
    # page templates
    "page-templates/about.php",
    "page-templates/commission.php",
    "page-templates/contact.php",
    # home sections
    "template-parts/sections/hero.php",
    "template-parts/sections/featured-works.php",
    "template-parts/sections/about-teaser.php",
    "template-parts/sections/exhibitions.php",
    "template-parts/sections/band.php",
    "template-parts/sections/contact-strip.php",
    # catalogue parts
    "template-parts/artwork/card.php",
    "template-parts/artwork/archive.php",
    "template-parts/artwork/filters.php",
    # includes
    "inc/assets.php",
    "inc/artwork.php",
    "inc/forms.php",
    "inc/seo.php",
    "inc/query.php",
    "inc/template-tags.php",
    "inc/blocks.php",
    # static assets
    "assets/css/main.css",
    "assets/css/editor.css",
    "assets/js/site.js",
    # fonts (marina set)
    "assets/fonts/cormorant-garamond-500i-cyrillic.woff2",
    "assets/fonts/cormorant-garamond-500i-latin.woff2",
    "assets/fonts/manrope-300-cyrillic.woff2",
    "assets/fonts/manrope-300-latin.woff2",
    "assets/fonts/manrope-400-cyrillic.woff2",
    "assets/fonts/manrope-400-latin.woff2",
    "assets/fonts/manrope-500-cyrillic.woff2",
    "assets/fonts/manrope-500-latin.woff2",
    "assets/fonts/manrope-600-cyrillic.woff2",
    "assets/fonts/manrope-600-latin.woff2",
    "assets/fonts/manrope-700-cyrillic.woff2",
    "assets/fonts/manrope-700-latin.woff2",
]


def main() -> int:
    if len(sys.argv) > 1 and sys.argv[1] == "--check-only":
        missing = [f for f in FILES if not (THEME / f).is_file()]
        if missing:
            print("MISSING:", missing)
            return 1
        print(f"OK: all {len(FILES)} files present locally")
        return 0

    missing = [f for f in FILES if not (THEME / f).is_file()]
    if missing:
        print("MISSING:", missing)
        return 1

    ftp = connect()
    print("FTP connected.")
    ftp.cwd("/")
    for rel in FILES:
        local = THEME / rel
        remote = "wp-content/themes/lumiera/" + rel
        upload(ftp, local, remote)
    ftp.quit()
    print(f"done: {len(FILES)} files uploaded")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
