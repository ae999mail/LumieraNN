#!/usr/bin/env python3
"""Send one Telegram photo post via Bot API sendPhoto (multipart upload).

Usage:
    python .publish-mcp/send_tg_photo.py --photo path.jpg --caption path.txt \
        [--chat @LumieraNN]

Reads TELEGRAM_BOT_TOKEN from .mcp.json (content-factory env). Tries
api.telegram.org by DNS; on DNS failure falls back to a known-good IP with
SNI api.telegram.org. Prints the Bot API JSON response.
"""
import argparse
import http.client
import json
import ssl
import socket
import sys
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def load_token() -> str:
    data = json.loads((ROOT / ".mcp.json").read_text(encoding="utf-8"))
    return data["mcpServers"]["content-factory"]["env"]["TELEGRAM_BOT_TOKEN"]


def build_multipart(photo: Path, caption: str, chat: str) -> bytes:
    boundary = "----LumieraTG" + uuid.uuid4().hex
    parts = []
    for name, value in (("chat_id", chat), ("parse_mode", "HTML"), ("caption", caption)):
        parts.extend([
            f"--{boundary}\r\n".encode(),
            f'Content-Disposition: form-data; name="{name}"\r\n\r\n'.encode(),
            value.encode("utf-8"),
            b"\r\n",
        ])
    photo_bytes = photo.read_bytes()
    parts.extend([
        f"--{boundary}\r\n".encode(),
        (
            "Content-Disposition: form-data; name=\"photo\"; "
            f"filename=\"{photo.name}\"\r\n"
            "Content-Type: image/jpeg\r\n\r\n"
        ).encode(),
        photo_bytes,
        b"\r\n",
    ])
    parts.append(f"--{boundary}--\r\n".encode())
    return b"".join(parts), boundary


def request(token: str, host: str, sni: str, body: bytes, boundary: str):
    ctx = ssl.create_default_context()
    if host != sni:
        raw = socket.create_connection((host, 443), timeout=60)
        sock = ctx.wrap_socket(raw, server_hostname=sni)
        conn = http.client.HTTPSConnection(host, 443, context=ctx, timeout=60)
        conn.sock = sock
    else:
        conn = http.client.HTTPSConnection(host, 443, context=ctx, timeout=60)
    conn.putrequest("POST", f"/bot{token}/sendPhoto", skip_host=True, skip_accept_encoding=True)
    conn.putheader("Host", "api.telegram.org")
    conn.putheader("Content-Type", f"multipart/form-data; boundary={boundary}")
    conn.putheader("Content-Length", str(len(body)))
    conn.endheaders()
    conn.send(body)
    response = conn.getresponse()
    payload = response.read().decode("utf-8", "replace")
    return response.status, payload


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--photo", required=True)
    parser.add_argument("--caption", required=True)
    parser.add_argument("--chat", default="@LumieraNN")
    args = parser.parse_args()

    photo = Path(args.photo)
    caption = Path(args.caption).read_text(encoding="utf-8")
    token = load_token()
    body, boundary = build_multipart(photo, caption, args.chat)

    for host, sni in (("api.telegram.org", "api.telegram.org"),
                      ("149.154.167.220", "api.telegram.org")):
        try:
            status, payload = request(token, host, sni, body, boundary)
        except OSError as error:
            print(f"{host}: сеть недоступна ({error})", file=sys.stderr)
            continue
        print(f"HTTP {status} via {host}")
        print(payload)
        try:
            data = json.loads(payload)
        except ValueError:
            return 2
        if data.get("ok"):
            return 0
        return 1
    print("Ни один адрес не отвечал.", file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
