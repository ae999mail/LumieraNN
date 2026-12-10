#!/usr/bin/env python3
"""Send a clearly-marked test letter through the site contact form.

Opens /kontakty/ to pick up the rendered hidden fields (CF7 form id,
unit tag and the lumiera-ts anti-spam token), waits a few seconds and
submits the Contact Form 7 REST feedback endpoint like a browser does.

Prints the CF7 verdict: status "mail_sent" means the server sent the
message; final delivery still needs a look at the mailbox.

Usage:
    python tools/test_form.py [page_url]
"""
import json
import re
import ssl
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import wp_action  # noqa: E402

SITE = wp_action.SITE
PAGE = SITE + "/kontakty/"

FIELDS = {
    "your-name": "Тест доставки",
    "your-email": "test-forma@lumierann.ru",
    "your-subject": "ТЕСТ доставки почты с сайта",
    "your-message": (
        "Это тестовое письмо, отправленное автоматической проверкой "
        "контактной формы сайта lumierann.ru.\n"
        "Если вы его получили — доставка писем работает. Больше писем "
        "не будет, это письмо можно удалить."
    ),
    "consent": "1",
}


def parse_hidden_inputs(html: str) -> dict[str, str]:
    fields: dict[str, str] = {}
    for match in re.finditer(r"<input[^>]+type=[\"']hidden[\"'][^>]*>", html):
        tag = match.group(0)
        name = re.search(r"name=[\"']([^\"']+)[\"']", tag)
        value = re.search(r"value=[\"']([^\"']*)[\"']", tag)
        if name:
            fields[name.group(1)] = value.group(1) if value else ""
    return fields


def multipart_body(fields: dict[str, str], boundary: str = "cf7testbound") -> bytes:
    """Encode a flat dict as multipart/form-data (what CF7's own JS sends)."""
    lines: list[bytes] = []
    for name, value in fields.items():
        lines.append(
            (
                f'--{boundary}\r\n'
                f'Content-Disposition: form-data; name="{name}"\r\n\r\n'
                f"{value}\r\n"
            ).encode("utf-8")
        )
    lines.append(f"--{boundary}--\r\n".encode("ascii"))
    return b"".join(lines)


def main() -> int:
    page = sys.argv[1] if len(sys.argv) > 1 else PAGE

    context = ssl.create_default_context()
    request = urllib.request.Request(page, headers={"User-Agent": wp_action.UA})
    with urllib.request.urlopen(request, timeout=30, context=context) as response:
        html = response.read().decode("utf-8", "replace")

    hidden = parse_hidden_inputs(html)
    form_id = hidden.get("_wpcf7", "")
    token = hidden.get("lumiera-ts", "")
    print(f"form id: {form_id}")
    print(f"anti-spam token: {token if token else '(не найден)'}")
    if not form_id:
        raise SystemExit("Контактная форма не найдена на странице: " + page)

    time.sleep(4)  # anti-spam: письмо не раньше 2 с после рендера формы

    payload = dict(hidden)
    payload.setdefault("company", "")  # honeypot оставляем пустым
    payload.update(FIELDS)

    data = multipart_body(payload)
    url = f"{SITE}/wp-json/contact-form-7/v1/contact-forms/{form_id}/feedback"
    started = time.time()
    req = urllib.request.Request(
        url,
        data=data,
        headers={
            "User-Agent": wp_action.UA,
            "Content-Type": "multipart/form-data; boundary=cf7testbound",
            "Accept": "application/json",
            "Referer": page,
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=300, context=context) as response:
            body = response.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as error:
        print("HTTP", error.code)
        print(dict(error.headers))
        print(error.read().decode("utf-8", "replace")[:1500])
        return 2
    print(f"ответ за {time.time() - started:.0f} с")

    result = json.loads(body)
    short = {k: result.get(k) for k in ("status", "message", "invalid_fields")}
    print(json.dumps(short, ensure_ascii=False, indent=2))
    return 0 if result.get("status") == "mail_sent" else 2


if __name__ == "__main__":
    sys.exit(main())
