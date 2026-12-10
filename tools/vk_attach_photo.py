#!/usr/bin/env python3
"""Publish a wall post with a photo or a link snippet to the configured VK group.

Photo mode uploads a local photo through the wall upload server (VK silently
drops images passed by URL that its fetcher cannot retrieve from our server)
and publishes a NEW post with the photo via the group token.

Link mode skips the upload and attaches a page URL, so VK builds a snippet
from the page's Open Graph tags (title, description, og:image). It needs only
the group token — no user token and no `photos` scope.

Usage:
    python -I tools/vk_attach_photo.py <image.jpg> --post-id 0
        [--message-file posts/.../vk_text.txt] [--message "..."]
    python -I tools/vk_attach_photo.py --link https://lumierann.ru/...
        [--link-photo-id -243962961_456239000] [--link-title "..."]
        --message-file posts/.../vk_text.txt

Notes:
    --post-id is retained for compatibility with older runs, it is not used.
    The image path/filename must be latin-only (ASCII), otherwise the wall
    upload server returns photo="" and saveWallPhoto fails.
    Link mode does not touch VK_USER_TOKEN and does not call the upload server.
    VK rejects a link attachment without a photo (`link_photo_sizing_rule`),
    so a photo already uploaded to VK must be passed via --link-photo-id.
    If `.env/vk_user_token.json` has a refresh token and the access token is
    about to expire, VK_USER_TOKEN is refreshed automatically before upload.

Notes:
    --post-id is retained for compatibility with older runs, it is not used.
    The image path/filename must be latin-only (ASCII), otherwise the wall
    upload server returns photo="" and saveWallPhoto fails.
    If `.env/vk_user_token.json` has a refresh token and the access token is
    about to expire, VK_USER_TOKEN is refreshed automatically before upload.
"""
import argparse
import json
import re
import sys
import time
import urllib.error
import urllib.request
import urllib.parse
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MCP_CONFIG = ROOT / ".mcp.json"
API = "https://api.vk.com/method/"
ACCESS_TOKEN_VAR = "VK_ACCESS_TOKEN"
GROUP_ID_VAR = "VK_GROUP_ID"


def load_config() -> dict:
    data = json.loads(MCP_CONFIG.read_text(encoding="utf-8"))
    env = data["mcpServers"]["content-factory"]["env"]
    return {
        # Only the user token can upload photos to the wall.
        "token": env.get("VK_USER_TOKEN") or env[ACCESS_TOKEN_VAR],
        # wall.post for the group works only with the group token.
        "group_token": env[ACCESS_TOKEN_VAR],
        "group_id": env[GROUP_ID_VAR],
    }


def call(method: str, params: dict) -> dict:
    params = dict(params)
    # Explicitly passed token wins (wall.post needs the group token).
    params.setdefault("access_token", config["token"])
    params.setdefault("v", "5.199")
    data = urllib.parse.urlencode(params).encode("utf-8")
    req = urllib.request.Request(API + method, data=data, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=120) as response:
            return json.loads(response.read().decode("utf-8", "replace"))
    except urllib.error.HTTPError as error:
        detail = error.read().decode("utf-8", "replace")
        raise RuntimeError(f"{method} -> HTTP {error.code}: {detail[:300]}")


def upload_wall_photo(image: Path) -> str:
    config = load_config()
    upload = call("photos.getWallUploadServer", {"group_id": config["group_id"]})
    if upload.get("error"):
        raise RuntimeError(f"getWallUploadServer: {upload['error']}")
    upload_url = upload["response"]["upload_url"]

    boundary = "----LumieraVK" + uuid.uuid4().hex
    body = b"\r\n".join([
        f"--{boundary}".encode("utf-8"),
        f'Content-Disposition: form-data; name="photo"; filename="{image.name}"'.encode("utf-8"),
        b"Content-Type: image/jpeg",
        b"",
        image.read_bytes(),
        f"--{boundary}--".encode("utf-8"),
    ])
    req = urllib.request.Request(upload_url, data=body, headers={
        "Content-Type": f"multipart/form-data; boundary={boundary}",
        "Content-Length": str(len(body)),
    }, method="POST")
    with urllib.request.urlopen(req, timeout=180) as response:
        uploaded = json.loads(response.read().decode("utf-8", "replace"))

    saved = call("photos.saveWallPhoto", {
        "group_id": config["group_id"],
        "server": uploaded["server"],
        "photo": uploaded["photo"],
        "hash": uploaded["hash"],
    })
    if saved.get("error"):
        raise RuntimeError(f"saveWallPhoto: {saved['error']}")

    first = saved["response"][0]
    attachment = f"photo{first['owner_id']}_{first['id']}"
    print("attachment:", attachment)
    return attachment


def ensure_fresh_user_token() -> None:
    """Обновить VK_USER_TOKEN через vk_user_token.py, если он скоро истечёт."""
    try:
        sys.path.insert(0, str(ROOT))
        import vk_user_token as token_tool
    except Exception as error:  # noqa: BLE001
        print(f"автообновление токена недоступно: {error}")
        return

    saved = token_tool.load_config()
    expires_at = int(saved.get("expires_at") or 0)
    if not saved.get("refresh_token") or not expires_at or expires_at > time.time() + 300:
        return

    print("VK_USER_TOKEN скоро истечёт — обновляю…")
    refresh_args = argparse.Namespace(
        config=str(token_tool.CONFIG_PATH),
        mcp=str(MCP_CONFIG),
        force=False,
    )
    try:
        token_tool.cmd_refresh(refresh_args)
    except SystemExit:
        print("не удалось обновить VK_USER_TOKEN — пробую с текущим токеном")


config = load_config()


def main() -> int:
    global config
    args = sys.argv[1:]
    if not args:
        print(__doc__)
        return 1

    def flag(name: str) -> str | None:
        return args[args.index(name) + 1] if name in args else None

    if "--message-file" in args:
        message = Path(flag("--message-file")).read_text(encoding="utf-8-sig").strip()
    else:
        message = flag("--message")
    if not message:
        print("Нужен --message-file или --message")
        return 1

    link = flag("--link")
    if link is not None:
        if not link.startswith(("https://", "http://")):
            print("Ссылка должна начинаться с http:// или https://")
            return 1
        config = load_config()
        payload = {
            "owner_id": -int(config["group_id"]),
            "message": message,
            "attachments": link,
            "from_group": 1,
            "access_token": config["group_token"],
            "v": "5.199",
        }
        if flag("--link-title"):
            payload["link_title"] = flag("--link-title")
        link_photo_id = flag("--link-photo-id")
        if link_photo_id:
            if not re.fullmatch(r"-?\d+_\d+", link_photo_id):
                print("--link-photo-id должен быть в формате {owner_id}_{photo_id}")
                return 1
            payload["link_photo_id"] = link_photo_id
        result = call("wall.post", payload)
        if result.get("error"):
            print("VK wall.post FAILED:", json.dumps(result["error"], ensure_ascii=False))
            return 1
        print("published with link, post_id:", result["response"]["post_id"])
        return 0

    ensure_fresh_user_token()
    config = load_config()  # перечитываем .mcp.json после возможного refresh
    value_flags = {
        "--post-id", "--message-file", "--message",
        "--link", "--link-title", "--link-photo-id",
    }
    files = []
    skip_next = False
    for item in args:
        if skip_next:
            skip_next = False
            continue
        if item in value_flags:
            skip_next = True
            continue
        if not item.startswith("--"):
            files.append(item)
    if not files or "--post-id" not in args:
        print(__doc__)
        return 1
    image = Path(files[0]).resolve()
    if not image.is_file():
        print(f"Файл не найден: {image}")
        return 1

    attachment = upload_wall_photo(image)
    config = load_config()
    # wall.edit/wall.delete with a USER token require a Standalone app, and the
    # group token cannot call them at all. The working combination is:
    # upload/save via the user token, publish via the group token.
    result = call("wall.post", {
        "owner_id": -int(config["group_id"]),
        "message": message,
        "attachments": attachment,
        "from_group": 1,
        "access_token": config["group_token"],
        "v": "5.199",
    })
    if result.get("error"):
        print("VK wall.post FAILED:", json.dumps(result["error"], ensure_ascii=False))
        return 1
    print("published with image, post_id:", result["response"]["post_id"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
