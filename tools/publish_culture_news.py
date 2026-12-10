#!/usr/bin/env python3
"""Create a cultural-diary post on lumierann.ru from a prepared draft JSON.

The script uploads the news image to the WordPress media library, creates (or
reuses) an `exhibition` CPT post rendered as «Культурный дневник», sets the
featured image and news meta, and writes the resulting public URLs back into
the draft JSON. Social publishing is done separately via content-factory MCP.

Usage:
    python -I tools/publish_culture_news.py \
        --draft posts/2026-12-05_den-kultury-5-dekabrya.json \
        --image-file posts/assets/2026-12-05_den-kultury-5-dekabrya/image.jpg \
        [--status draft|publish] \
        [--title "..." ] \
        [--dry-run]

A new post defaults to draft. Without --status, an existing post keeps its
current publication status; passing --status draft will unpublish it.
"""
import http.cookiejar
import json
import mimetypes
import re
import ssl
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))
from assign_series import login  # noqa: E402

ROOT = TOOLS.parent
SITE = "https://lumierann.ru"
API = SITE + "/wp-json/wp/v2"
UA = "Mozilla/5.0 LumieraCultureNews/1.0"

NEWS_TYPES = ("Выставка", "Музей", "Событие", "Новость Lumiera")


def esc(text: str) -> str:
    """Minimal HTML escaping for plain text inside post content."""
    return (
        str(text)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def api_multipart(opener, nonce, path, file_path, fields):
    """Upload a local image file to the WordPress media library over REST."""
    boundary = "----LumieraBoundary" + uuid.uuid4().hex
    mime = mimetypes.guess_type(str(file_path))[0] or "application/octet-stream"
    filename = file_path.name

    chunks = []
    for name, value in fields.items():
        if value is None:
            continue
        chunks.extend([
            f"--{boundary}".encode("utf-8"),
            f'Content-Disposition: form-data; name="{name}"'.encode("utf-8"),
            b"Content-Type: text/plain; charset=utf-8",
            b"",
            str(value).encode("utf-8"),
        ])
    chunks.extend([
        f"--{boundary}".encode("utf-8"),
        f'Content-Disposition: form-data; name="file"; filename="{filename}"'.encode("utf-8"),
        f"Content-Type: {mime}".encode("utf-8"),
        b"",
        file_path.read_bytes(),
        f"--{boundary}--".encode("utf-8"),
    ])
    body = b"\r\n".join(chunks)
    headers = {
        "X-WP-Nonce": nonce,
        "User-Agent": UA,
        "Content-Type": f"multipart/form-data; boundary={boundary}",
        "Content-Length": str(len(body)),
    }
    request = urllib.request.Request(API + path, data=body, headers=headers, method="POST")
    with opener.open(request, timeout=180) as response:
        result = json.loads(response.read().decode("utf-8", "replace"))
    time.sleep(0.8)
    return result


def api_json(opener, nonce, method, path, json_data=None):
    headers = {"X-WP-Nonce": nonce, "User-Agent": UA}
    data = None
    if json_data is not None:
        data = json.dumps(json_data, ensure_ascii=False).encode("utf-8")
        headers["Content-Type"] = "application/json; charset=utf-8"
    request = urllib.request.Request(API + path, data=data, headers=headers, method=method)
    try:
        with opener.open(request, timeout=90) as response:
            body = response.read().decode("utf-8", "replace")
            time.sleep(0.8)
            return json.loads(body) if body else {}
    except urllib.error.HTTPError as error:
        detail = error.read().decode("utf-8", "replace")[:400]
        raise RuntimeError(f"{method} {path} -> HTTP {error.code}: {detail}")


def find_media_by_filename(opener, nonce, filename):
    """Return an existing attachment for the same file name, if any."""
    items = api_json(opener, nonce, "GET", f"/media?search={urllib.parse.quote(filename)}&per_page=10")
    for item in items:
        meta = item.get("meta", {}) or {}
        original = meta.get("lumiera_news_original", "") or ""
        if original == filename:
            return item
    return None


def build_content(draft):
    """Plain block-paragraph body from the draft's site_post.body."""
    body = draft.get("site_post", {}).get("body", "").strip()
    paragraphs = [p.strip() for p in body.split("\n\n") if p.strip()]
    blocks = []
    for paragraph in paragraphs:
        if paragraph.startswith("## "):
            heading = paragraph[3:].strip()
            blocks.append(
                '<!-- wp:heading -->\n'
                f'<h2 class="wp-block-heading">{esc(heading)}</h2>\n'
                '<!-- /wp:heading -->'
            )
        else:
            blocks.append(f"<!-- wp:paragraph -->\n<p>{esc(paragraph)}</p>\n<!-- /wp:paragraph -->")
    source_url = draft.get("site_post", {}).get("source_url")
    if source_url:
        blocks.append(
            "<!-- wp:paragraph -->\n<p>Источник: "
            f'<a href="{esc(source_url)}" target="_blank" rel="noopener">{esc(source_url)}</a></p>\n'
            "<!-- /wp:paragraph -->"
        )
    return "\n\n".join(blocks)


def update(draft_media: dict, **kwargs) -> dict:
    result = dict(draft_media)
    for key, value in kwargs.items():
        result[key] = value
    return result


def main() -> int:
    args = sys.argv[1:]
    dry_run = "--dry-run" in args
    status = args[args.index("--status") + 1] if "--status" in args else None
    if status not in (None, "draft", "publish"):
        print("--status должен быть draft или publish")
        return 1
    draft_path = Path(args[args.index("--draft") + 1]) if "--draft" in args else None
    image_path = Path(args[args.index("--image-file") + 1]) if "--image-file" in args else None

    if not draft_path or not draft_path.is_file():
        print("Не найден JSON-черновик.")
        return 1
    if image_path and not image_path.is_file():
        print(f"Не найден image_file: {image_path}")
        return 1
    if image_path and image_path.suffix.lower() not in (".jpg", ".jpeg", ".png", ".webp"):
        print("image_file должен быть JPEG, PNG или WebP")
        return 1

    draft = json.loads(draft_path.read_text(encoding="utf-8"))
    site_post = draft.get("site_post", {})
    media = draft.get("media", {})
    event = draft.get("news_summary", {}).get("event") or {}
    news_type = site_post.get("section") or "Событие"
    if news_type not in NEWS_TYPES and news_type != "Культурный дневник":
        news_type = "Событие"

    title = args[args.index("--title") + 1] if "--title" in args else site_post.get("title") or ""
    if not title:
        print("В черновике нет site_post.title")
        return 1
    excerpt = site_post.get("excerpt") or ""
    content_html = build_content(draft)
    image_original = None if media.get("selection") == "explicit" else media.get("source_image_url")

    if dry_run:
        print(json.dumps({
            "ok": True,
            "dry_run": True,
            "draft": str(draft_path),
            "image_file": str(image_path),
            "status": status or "draft for a new post; unchanged for an existing post",
            "title": title,
        }, ensure_ascii=False, indent=2))
        return 0

    if status == "publish" and media.get("status") != "none":
        has_image = bool(image_path or media.get("public_url") or site_post.get("image_url"))
        if has_image and media.get("rights_status") not in ("confirmed", "confirmed_by_user"):
            print("Публикацию с изображением нужно сначала подтвердить: media.rights_status не подтверждён.")
            return 2

    opener, nonce = login()

    post_id = site_post.get("post_id") or site_post.get("existing_post_id")
    if not post_id and site_post.get("slug"):
        matches = api_json(
            opener,
            nonce,
            "GET",
            f"/exhibitions?slug={urllib.parse.quote(site_post['slug'])}&context=edit&per_page=1",
        )
        if matches:
            post_id = int(matches[0]["id"])

    attachment = None
    if image_path and media.get("status") != "none":
        attachment = find_media_by_filename(opener, nonce, str(media.get("local_path", image_path.name)))
    if not image_path and post_id and media.get("status") != "none":
        media_id = int(site_post.get("image_id") or media.get("site_attachment_id") or 0)
        source_url = media.get("public_url") or site_post.get("image_url") or ""
    elif attachment:
        media_id = int(attachment["id"])
        source_url = attachment.get("source_url", "")
        print(f"повторное использование вложения {media_id}: {source_url}")
    elif image_path and media.get("status") != "none":
        upload = api_multipart(opener, nonce, "/media", image_path, {
            "title": media.get("alt") or title,
            "alt_text": media.get("alt") or title,
            "caption": media.get("caption") or "",
            "post_status": "inherit",
            "lumiera_news_original": str(media.get("local_path") or image_path.name),
        })
        media_id = int(upload["id"])
        source_url = upload.get("source_url", "")
        print(f"вложение загружено: id={media_id}, {source_url}")
    else:
        media_id = 0
        source_url = ""

    if source_url and not source_url.startswith("https://lumierann.ru/"):
        raise RuntimeError(f"Подозрительный source_url: {source_url}")

    payload = {
        "title": title,
        "content": content_html,
        "slug": site_post.get("slug") or None,
        "excerpt": excerpt,
        "featured_media": media_id or 0,
        "meta": {
            "_lumiera_type": news_type if news_type in NEWS_TYPES else "Событие",
            "_lumiera_date_start": (event.get("date") or "")[:10] if event.get("date") else "",
            "_lumiera_link": site_post.get("source_url") or "",
        },
    }
    venue = event.get("venue")
    city = event.get("address") or (event.get("venue") and "")
    if venue:
        payload["meta"]["_lumiera_venue"] = venue
    if event.get("address"):
        payload["meta"]["_lumiera_city"] = event.get("address")

    if post_id:
        post_id = int(post_id)
        if status:
            payload["status"] = status
        result = api_json(opener, nonce, "PATCH", f"/exhibitions/{post_id}", payload)
    else:
        payload["status"] = status or "draft"
        result = api_json(opener, nonce, "POST", "/exhibitions", payload)
        post_id = int(result["id"])

    post_url = result.get("link") or ""
    if not post_url.startswith("https://lumierann.ru/"):
        raise RuntimeError(f"Неожиданный адрес записи: {post_url}")

    print(f"запись создана/обновлена: id={post_id}, {post_url}, статус {result.get('status')}")

    draft["site_post"]["status"] = result.get("status") or status or site_post.get("status") or "draft"
    draft["site_post"]["post_id"] = post_id
    draft["site_post"]["url"] = post_url
    if media_id:
        draft["site_post"]["image_url"] = source_url
        draft["site_post"]["image_id"] = media_id
        draft["media"]["status"] = (
            "ready"
            if source_url and media.get("rights_status") in ("confirmed", "confirmed_by_user")
            else "downloaded"
        )
        draft["media"]["public_url"] = source_url
        draft["media"]["site_attachment_id"] = media_id
        draft["media"]["source_image_url"] = image_original
    else:
        draft["site_post"]["image_url"] = None
        draft["site_post"]["image_id"] = None
        draft["media"]["status"] = "none"
        draft["media"]["public_url"] = None
        draft["media"]["site_attachment_id"] = None

    for channel in draft.get("social", {}).values():
        if isinstance(channel, dict):
            channel["image_url"] = source_url or None
    draft_path.write_text(json.dumps(draft, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"черновик обновлён: {draft_path}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
