#!/usr/bin/env python3
"""Send an mp4 video to the configured Telegram channel by direct file upload.

Mirror of telegram_send_photo.py for videos: uploads the file multipart to the
Bot API (sendVideo) so Telegram never has to fetch anything by URL.

Usage:
    python -I tools/telegram_send_video.py <video.mp4> \
        [--caption-file posts/.../caption.txt] [--caption "..."]

Limits: mp4 (H.264/AAC), up to 50 MB for bots; caption up to 1024 visible chars.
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


def send_video(token: str, chat_id: str, video: Path, caption: str) -> dict:
    boundary = "----LumieraVideo" + uuid.uuid4().hex
    caption_field = caption.encode("utf-8")
    video_bytes = video.read_bytes()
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
        b'Content-Disposition: form-data; name="supports_streaming"',
        b"",
        b"true",
        f"--{boundary}".encode("utf-8"),
        f'Content-Disposition: form-data; name="video"; filename="{video.name}"'.encode("utf-8"),
        b"Content-Type: video/mp4",
        b"",
        video_bytes,
        f"--{boundary}--".encode("utf-8"),
    ])
    req = urllib.request.Request(
        f"https://api.telegram.org/bot{token}/sendVideo",
        data=body,
        headers={
            "Content-Type": f"multipart/form-data; boundary={boundary}",
            "Content-Length": str(len(body)),
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=300) as response:
        return json.loads(response.read().decode("utf-8", "replace"))


def visible_length(caption: str) -> int:
    return len(re.sub(r"<[^>]+>", "", caption))


def main() -> int:
    args = sys.argv[1:]
    files = [a for a in args if not a.startswith("--")]
    if not files:
        print(__doc__)
        return 1
    video = Path(files[0]).resolve()
    if not video.is_file():
        print(f"Файл не найден: {video}")
        return 1

    caption_text = args[args.index("--caption") + 1] if "--caption" in args else ""
    if "--caption-file" in args:
        caption_text = Path(args[args.index("--caption-file") + 1]).read_text(encoding="utf-8-sig").strip()
    if not caption_text:
        print("Нужен --caption или --caption-file")
        return 1

    config = load_config()
    rendered = visible_length(caption_text)
    print(f"visible caption length: {rendered}/{CAPTION_LIMIT}")
    if rendered > CAPTION_LIMIT:
        print("Подпись длиннее 1024 видимых символов — сократить текст")
        return 1

    sent = send_video(config["token"], config["chat_id"], video, caption_text)
    print("published:", sent.get("ok"),
          "message_id:", (sent.get("result") or {}).get("message_id"))
    return 0 if sent.get("ok") else 1


if __name__ == "__main__":
    raise SystemExit(main())
