#!/usr/bin/env python3
"""Harden wp-config.php over FTPS: constants, no multisite, fresh salts."""
import re
import secrets
import ssl
import sys
import ftplib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CREDS = ROOT / ".env" / "ftp_lumierann.txt"
BACKUP = ROOT / ".env" / "wp-config.backup.php"
LOCAL = ROOT / ".env" / "wp-config.current.php"

SALTS = [
    "AUTH_KEY", "SECURE_AUTH_KEY", "LOGGED_IN_KEY", "NONCE_KEY",
    "AUTH_SALT", "SECURE_AUTH_SALT", "LOGGED_IN_SALT", "NONCE_SALT",
]


def connect() -> ftplib.FTP_TLS:
    text = CREDS.read_text(encoding="utf-8-sig")
    host = re.search(r"FTP server\s*\n\s*(\S+)", text).group(1)
    user = re.search(r"User\s*\n\s*(\S+)", text).group(1)
    password = re.search(r"Password\s*\n\s*(\S+)", text).group(1)
    context = ssl.create_default_context()
    context.check_hostname = False
    context.verify_mode = ssl.CERT_NONE
    ftp = ftplib.FTP_TLS(context=context)
    ftp.connect(host, 21, timeout=60)
    ftp.login(user, password)
    ftp.prot_p()
    ftp.set_pasv(True)
    return ftp


def replace_constant(text: str, name: str, value: str) -> str:
    pattern = re.compile(
        r"(define\s*\(\s*['\"]" + re.escape(name) + r"['\"]\s*,\s*)(['\"]).*?\2(\s*\)\s*;)",
        re.S,
    )
    return pattern.sub(lambda m: m.group(1) + "'" + value + "'" + m.group(3), text, count=1)


def main() -> int:
    ftp = connect()

    buffer = bytearray()
    ftp.retrbinary("RETR wp-config.php", buffer.extend)
    original = buffer.decode("utf-8", "replace")
    BACKUP.write_text(original, encoding="utf-8")

    text = original

    for name in SALTS:
        text = replace_constant(text, name, secrets.token_urlsafe(48))

    text = re.sub(r"^\s*define\s*\(\s*['\"]WP_ALLOW_MULTISITE['\"].*?;\s*$", "", text, flags=re.M)

    extras = [
        "define( 'FORCE_SSL_ADMIN', true );",
        "define( 'DISALLOW_FILE_EDIT', true );",
        "define( 'DISALLOW_FILE_MODS', true );",
        "define( 'WP_DEBUG_DISPLAY', false );",
        "define( 'WP_ENVIRONMENT_TYPE', 'production' );",
    ]

    block = "/* Lumiera security */\n" + "\n".join(extras) + "\n\n"

    if "FORCE_SSL_ADMIN" not in text:
        marker = "/* That's all, stop editing!"
        if marker in text:
            text = text.replace(marker, block + marker, 1)
        else:
            text = text.replace("require_once(ABSPATH . 'wp-settings.php');", block + "require_once(ABSPATH . 'wp-settings.php');", 1)

    LOCAL.write_text(text, encoding="utf-8")

    with LOCAL.open("rb") as handle:
        ftp.storbinary("STOR wp-config.php", handle)
    ftp.quit()

    print("wp-config.php обновлён: соли перегенерированы, добавлены защитные константы.")
    print("Резервная копия:", BACKUP)
    return 0


if __name__ == "__main__":
    sys.exit(main())
