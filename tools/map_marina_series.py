#!/usr/bin/env python3
"""Map marina.aebra.ru collections onto lumierann.ru artworks.

Parses the saved marina.aebra.ru gallery HTML (tool-results JSON), extracts
every work-card's data-title + data-cat + data-href, then matches those titles
against tools/paintings_manifest.json (lumierann artwork ids). Prints a table
and writes tools/series_mapping.json.
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SAVED = Path(sys.argv[1]) if len(sys.argv) > 1 else (
    Path(r"C:\Users\ae\.claude\projects\G-----------AIWork-LumieraNN")
    / "27121484-09d7-457d-8299-6e51386bdabe"
    / "tool-results"
    / "call_cee79pt1.json"
)
MANIFEST = ROOT / "tools" / "paintings_manifest.json"
OUT = ROOT / "tools" / "series_mapping.json"

CAT_NAMES = {
    "animals": "Животные",
    "sea": "Море",
    "landscape": "Пейзажи",
    "flowers": "Плоды и цвет",
    "symbolism": "Символизм",
}

# Ручные дополнения: работа образца с другим названием у нас + работы,
# которых на образце нет (последний срез галереи образца 32-я..38-я карточки).
MANUAL = {
    # «Натюрморт с апельсинами» на marina.aebra.ru = «Апельсины» у нас
    50:  ("flowers", "Плоды и цвет"),
    # хвост галереи образца (не попал в сохранённый срез):
    80:  ("sea", "Море"),          # Ирисы на море
    118: ("symbolism", "Символизм"),  # Торжество момента
    90:  ("flowers", "Плоды и цвет"),  # Лотос на воде
    68:  ("symbolism", "Символизм"),  # Девушка с цветком
    120: ("sea", "Море"),          # Черноморский каменный кот
    70:  ("symbolism", "Символизм"),  # Звенящие мечты 2
    112: ("symbolism", "Символизм"),  # Самолет (у образца «Самолёт»)
    # «Маленькая радость» (кот и бабочка) есть только у нас
    130: ("animals", "Животные"),
}


def normalize(title: str) -> str:
    return re.sub(r"[\s«»'\".,!?]+", " ", title.lower().strip()).replace("ё", "е")


def main() -> int:
    raw_text = SAVED.read_text(encoding="utf-8", errors="replace")
    try:
        parsed = json.loads(raw_text)
        # saved tool-result JSON: [{"type": "text", "text": "..."}]
        raw = "\n".join(str(item.get("text", "")) for item in parsed if isinstance(item, dict))
    except (json.JSONDecodeError, ValueError):
        raw = raw_text
    raw = raw.replace('\\"', '"')

    cards = []
    for chunk in raw.split('<article class="work-card"')[1:]:
        m_title = re.search(r'data-title="([^"]*)"', chunk)
        m_cat = re.search(r'data-cat="([^"]*)"', chunk)
        if m_title and m_cat:
            cards.append((m_title.group(1), m_cat.group(1)))
    print(f"marina.aebra.ru: найдено карточек: {len(cards)}")

    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    artworks = manifest.get("artworks", {})
    # key = file name like "Белый конь.jpg", value = post id
    by_normal = {normalize(Path(name).stem): (name, pid) for name, pid in artworks.items()}
    print(f"lumierann.ru: работ в манифесте: {len(artworks)}")

    mapping = {}
    used = set()
    unmatched_marina = []
    for title, cat in cards:
        key = normalize(title)
        hit = by_normal.get(key)
        if not hit:
            unmatched_marina.append((title, cat))
            continue
        name, pid = hit
        used.add(key)
        cat_name = CAT_NAMES.get(cat, cat)
        mapping[str(pid)] = {
            "title": Path(name).stem,
            "series_slug": cat,
            "series_name": cat_name,
        }

    leftovers = [(by_normal[k][0], by_normal[k][1]) for k in by_normal if k not in used]
    print("\n== без совпадения (со стороны образца) ==")
    for title, cat in unmatched_marina:
        print(f"  {title[:60]:60} -> {cat}")
    print("\n== без совпадения (наши работы) ==")
    for name, pid in leftovers:
        override = MANUAL.get(int(pid))
        note = ""
        if override:
            mapping[str(pid)] = {
                "title": Path(name).stem,
                "series_slug": override[0],
                "series_name": override[1],
                "manual": True,
            }
            note = f"  -> вручную: {override[1]}"
        print(f"  {Path(name).stem[:60]:60} -> id {pid}{note}")
    print("\n== итоговый маппинг ==")
    for pid, info in sorted(mapping.items(), key=lambda kv: kv[1]["title"]):
        print(f"  id {pid:>5}  {info['title'][:54]:54} -> {info['series_name']}")

    counts: dict[str, int] = {}
    for info in mapping.values():
        counts[info["series_name"]] = counts.get(info["series_name"], 0) + 1
    print("\n== счётчики ==")
    for name, n in sorted(counts.items(), key=lambda kv: -kv[1]):
        print(f"  {name}: {n}")

    OUT.write_text(json.dumps(mapping, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nсохранено: {OUT} ({len(mapping)} работ)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
