# -*- coding: utf-8 -*-
"""Проба: можно ли при нынешних токенах загрузить фото в VK через API
и доступен ли wall.createComment групповому токену.

Ничего публичного не создаёт: saveWallPhoto хранит фото незакреплённым (невидимым),
createComment щупается на несуществующем post_id=0 с пустым message.
Запуск: python -I tools/vk_photo_api_probe.py
"""
import json
import os
import shutil
import sys
import tempfile
import time
import urllib.parse
import urllib.request
import uuid

PROJ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MCP = os.path.join(PROJ, '.mcp.json')
GROUP_ID = 243962961


def load_env():
    data = json.load(open(MCP, encoding='utf-8'))
    out = {}
    for s in data.get('mcpServers', {}).values():
        for k, v in (s.get('env') or {}).items():
            out.setdefault(k, v)
    return out


def vk(method, token, **params):
    body = urllib.parse.urlencode(
        {'access_token': token, 'v': '5.199', **params}).encode('utf-8')
    req = urllib.request.Request('https://api.vk.com/method/' + method, data=body)
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def show(label, resp):
    err = resp.get('error')
    if err:
        print(f"  {label}: error {err.get('error_code')} — {err.get('error_msg')}")
    else:
        s = json.dumps(resp, ensure_ascii=False)
        print(f"  {label}: OK  {s[:220]}")
    return resp


def multipart_upload(url, path, field='photo'):
    boundary = uuid.uuid4().hex
    with open(path, 'rb') as f:
        data = f.read()
    body = (f'--{boundary}\r\nContent-Disposition: form-data; name="{field}"; '
            f'filename="{os.path.basename(path)}"\r\n'
            'Content-Type: image/jpeg\r\n\r\n').encode() + data + \
           '\r\n--{0}--\r\n'.format(boundary).encode()
    req = urllib.request.Request(url, data=body, headers={
        'Content-Type': 'multipart/form-data; boundary=' + boundary})
    with urllib.request.urlopen(req, timeout=90) as r:
        return json.load(r)


def main():
    env = load_env()
    tok_group = env.get('VK_ACCESS_TOKEN')
    if not tok_group:
        print('VK_ACCESS_TOKEN не найден в .mcp.json')
        return

    print('== 1) photos.getWallUploadServer групповым токеном ==')
    r1 = show('getWallUploadServer', vk('photos.getWallUploadServer',
                                        tok_group, group_id=GROUP_ID))
    time.sleep(0.8)
    url = (r1.get('response') or {}).get('upload_url')
    if not url:
        print('  => upload-сервер недоступен, дальше нет смысла.')
        sys.exit(0)

    src = os.path.join(PROJ, 'posts', 'assets', '2026-12-09_zhivopis-9-dekabrya',
                       'van-dyck-self-portrait-1640.jpg')
    tmp = os.path.join(tempfile.gettempdir(), 'vk_probe_upload.jpg')
    shutil.copyfile(src, tmp)
    print(f'  загрузка {os.path.basename(src)} ({os.path.getsize(tmp)} байт)...')
    u = multipart_upload(url, tmp)
    print('  upload:', json.dumps(u, ensure_ascii=False)[:200])
    time.sleep(0.8)

    print('== 2) photos.saveWallPhoto групповым токеном ==')
    r2 = show('saveWallPhoto', vk('photos.saveWallPhoto', tok_group,
                                  group_id=GROUP_ID, server=u.get('server'),
                                  photo=u.get('photo'), hash=u.get('hash')))
    time.sleep(0.8)
    items = (r2.get('response') or [])
    if items:
        it = items[0]
        print(f"  => рабочее вложение: photo{it.get('owner_id')}_{it.get('id')} "
              '(невидимо, пока не прицеплено)')

    print('== 3) wall.createComment доступен групповому токену? (post_id=0, пустой message) ==')
    r3 = show('createComment(probe)',
              vk('wall.createComment', tok_group, owner_id=-GROUP_ID,
                 post_id=0, message=''))
    err = (r3.get('error') or {}).get('error_code')
    if err == 27:
        print('  => метод групповому токену запрещён.')
    elif err in (100, 200, 210, 212):
        print(f'  => метод ДОСТУПЕН (ошибка {err} — просто параметры пустышки).')

    print('Проба завершена. Публичных артефактов не создано.')


if __name__ == '__main__':
    main()
