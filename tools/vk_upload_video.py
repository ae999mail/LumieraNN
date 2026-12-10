#!/usr/bin/env python3
"""Upload an mp4 to the VK community video library and publish a wall post with it.

Flow:
  1. video.save (user token upload URL, video goes to the community library)
  2. multipart upload of the file to the VK upload server
  3. wall.post with the video attachment (group token, from_group=1)

Note: wall.edit / wall.delete are unavailable to both tokens (VK error 27),
so replacing a text of an existing post means deleting it manually and
republishing with this script.

Usage:
    python -I tools/vk_upload_video.py <video.mp4> \
        --name "Название видео" [--description "..."] \
        [--message-file txt] [--message "..."]
"""
import json
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MCP_CONFIG = ROOT / ".mcp.json"
API = "https://api.vk.com/method/"


def load_config() -> dict:
    env = json.loads(MCP_CONFIG.read_text(encoding="utf-8"))["mcpServers"]["content-factory"]["env"]
    return {
        "token": env.get("VK_USER_TOKEN") or env["VK_ACCESS_TOKEN"],
        "group_token": env["VK_ACCESS_TOKEN"],
        "group_id": env["VK_GROUP_ID"],
    }


def call(config: dict, method: str, params: dict) -> dict:
    params = dict(params)
    params.setdefault("access_token", config["token"])
    params.setdefault("v", "5.199")
    data = urllib.parse.urlencode(params).encode("utf-8")
    req = urllib.request.Request(API + method, data=data, method="POST")
    with urllib.request.urlopen(req, timeout=180) as response:
        result = json.loads(response.read().decode("utf-8", "replace"))
    if result.get("error"):
        raise RuntimeError(f"{method}: {result['error']}")
    return result.get("response", {})


def upload_video(config: dict, video: Path, name: str, description: str) -> str:
    saved = call(config, "video.save", {
        "group_id": config["group_id"],
        "name": name,
        "description": description,
        "wallpost": 0,
        "file_size": video.stat().st_size,
    })
    upload_url = saved["upload_url"]

    boundary = "----LumieraVKVideo" + uuid.uuid4().hex
    video_bytes = video.read_bytes()
    body = b"\r\n".join([
        f"--{boundary}".encode("utf-8"),
        f'Content-Disposition: form-data; name="video_file"; filename="{video.name}"'.encode("utf-8"),
        b"Content-Type: video/mp4",
        b"",
        video_bytes,
        f"--{boundary}--".encode("utf-8"),
    ])
    req = urllib.request.Request(upload_url, data=body, headers={
        "Content-Type": f"multipart/form-data; boundary={boundary}",
        "Content-Length": str(len(body)),
    }, method="POST")
    # Проверка сертификата обязательна. Хосты VK CDN (ovu.mycdn.me) отдают цепочку
    # с корнем «Russian Trusted Root CA», которого нет у OpenSSL; нативная
    # Windows-проверка (SChannel через truststore) строит цепочку полностью.
    try:
        import truststore
        truststore.inject_into_ssl()
    except ImportError:
        pass  # стандартная проверка остаётся включённой
    with urllib.request.urlopen(req, timeout=300) as response:
        uploaded = json.loads(response.read().decode("utf-8", "replace"))
    owner = uploaded.get("owner_id") or saved.get("owner_id")
    vid = uploaded.get("video_id") or saved.get("video_id")
    if not owner or not vid:
        raise RuntimeError(f"Загрузка не вернула id: {uploaded}")
    return f"video{owner}_{vid}"


def main() -> int:
    args = sys.argv[1:]
    files = [a for a in args if not a.startswith("--")]
    if not files or "--name" not in args:
        print(__doc__)
        return 1
    video = Path(files[0]).resolve()
    if not video.is_file():
        print(f"Файл не найден: {video}")
        return 1

    name = args[args.index("--name") + 1]
    description = args[args.index("--description") + 1] if "--description" in args else ""
    message_text = args[args.index("--message") + 1] if "--message" in args else ""
    if "--message-file" in args:
        message_text = Path(args[args.index("--message-file") + 1]).read_text(encoding="utf-8-sig").strip()
    if not message_text:
        print("Нужен --message-file или --message")
        return 1

    config = load_config()
    attachment = upload_video(config, video, name, description)
    print("attachment:", attachment)
    time.sleep(3)  # VK обрабатывает видео, обычно быстро при небольшом размере

    params = {
        "owner_id": f"-{config['group_id']}",
        "message": message_text,
        "attachments": attachment,
        "from_group": 1,
        "access_token": config["group_token"],
        "v": "5.199",
    }
    data = urllib.parse.urlencode(params).encode("utf-8")
    req = urllib.request.Request(API + "wall.post", data=data, method="POST")
    with urllib.request.urlopen(req, timeout=180) as response:
        posted = json.loads(response.read().decode("utf-8", "replace"))
    if posted.get("error"):
        print("VK wall.post FAILED:", json.dumps(posted["error"], ensure_ascii=False)[:400])
        return 1
    print("published with video, post_id:", posted["response"]["post_id"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
