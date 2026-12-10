#!/usr/bin/env python3
"""Send a photo to the configured Telegram channel by direct file upload.

Works around Telegram's «failed to get HTTP URL content» for images hosted on
our own server: the photo is uploaded as multipart form data instead of being
fetched by URL. Optionally deletes an existing message first, then reposts.

Usage:
    python -I tools/telegram_send_photo.py <image.jpg> \
        [--message-id N] [--caption-file posts/.../caption.txt] [--caption "..."]
"""
import json
import re
import sys
import urllib.error
import urllib.request
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MCP_CONFIG = ROOT / ".mcp.json"
CAPTION_LIMIT = 1024


def load_config() -> dict:
    data = json.loads(MCP_CONFIG.read_text(encoding="utf-8"))
    env = data["mcpServers"]["content-factory"]["env"]
    return {
        "token": env["TELEGRAM_BOT_TOKEN"],
        "chat_id": env["TELEGRAM_CHAT_ID"],
    }


def api_call(token: str, method: str, json_data: dict) -> dict:
    body = json.dumps(json_data).encode("utf-8")
    req = urllib.request.Request(
        f"https://api.telegram.org/bot{token}/{method}",
        data=body,
        headers={"Content-Type": "application/json; charset=utf-8"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=90) as response:
            return json.loads(response.read().decode("utf-8", "replace"))
    except urllib.error.HTTPError as error:
        detail = error.read().decode("utf-8", "replace")
        raise RuntimeError(f"{method} -> HTTP {error.code}: {detail[:300]}")


def send_photo(token: str, chat_id: str, image: Path, caption: str) -> dict:
    """Upload the photo bytes directly (no URL fetch on Telegram's side)."""
    boundary = "----LumieraPhoto" + uuid.uuid4().hex
    caption_field = caption.encode("utf-8")
    image_bytes = image.read_bytes()
    body = b"\r\n".join([
        f"--{boundary}".encode("utf-8"),
        b'Content-Disposition: form-data; name="chat_id"',
        b"Content-Type: text/plain; charset=utf-8",
        b"",
        chat_id.encode("utf-8"),
        f"--{boundary}".encode("utf-8"),
        b'Content-Disposition: form-data; name="caption"',
        b"Content-Type: text/plain; charset=utf-8",
        b"",
        caption_field,
        f"--{boundary}".encode("utf-8"),
        b'Content-Disposition: form-data; name="parse_mode"',
        b"",
        b"HTML",
        f"--{boundary}".encode("utf-8"),
        f'Content-Disposition: form-data; name="photo"; filename="{image.name}"'.encode("utf-8"),
        b"Content-Type: image/jpeg",
        b"",
        image_bytes,
        f"--{boundary}--".encode("utf-8"),
    ])
    req = urllib.request.Request(
        f"https://api.telegram.org/bot{token}/sendPhoto",
        data=body,
        headers={
            "Content-Type": f"multipart/form-data; boundary={boundary}",
            "Content-Length": str(len(body)),
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=180) as response:
        return json.loads(response.read().decode("utf-8", "replace"))


def visible_length(caption: str) -> int:
    """Telegram counts the rendered caption; <a href> tags do not count."""
    return len(re.sub(r"<[^>]+>", "", caption))


def main() -> int:
    args = sys.argv[1:]
    files = [a for a in args if not a.startswith("--")]
    if not files:
        print(__doc__)
        return 1
    image = Path(files[0]).resolve()
    if not image.is_file():
        print(f"Файл не найден: {image}")
        return 1

    def flag(name: str) -> str | None:
        return args[args.index(name) + 1] if name in args else None

    message_id = flag("--message-id")
    caption_text = flag("--caption") or ""
    caption_file = flag("--caption-file")
    if caption_file:
        caption_text = Path(caption_file).read_text(encoding="utf-8-sig").strip()

    if not caption_text:
        print("Нужен --caption или --caption-file")
        return 1

    config = load_config()
    token, chat_id = config["token"], config["chat_id"]

    rendered = visible_length(caption_text)
    print(f"visible caption length: {rendered}/{CAPTION_LIMIT}")

    if message_id and rendered <= CAPTION_LIMIT:
        deleted = api_call(token, "deleteMessage", {"chat_id": chat_id, "message_id": int(message_id)})
        print("old message deleted:", deleted.get("ok"))

    if rendered > CAPTION_LIMIT:
        # Keep the old message intact and add the photo separately with a short caption.
        photo = send_photo(token, chat_id, image, "🖼 Фото к посту")
        print("photo sent:", photo.get("ok"), "message_id:", (photo.get("result") or {}).get("message_id"))
        return 0

    sent = send_photo(token, chat_id, image, caption_text)
    print("published:", sent.get("ok"),
          "message_id:", (sent.get("result") or {}).get("message_id"))
    return 0 if sent.get("ok") else 1


if __name__ == "__main__":
    raise SystemExit(main())
