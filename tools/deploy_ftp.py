#!/usr/bin/env python3
"""Upload the Lumiera theme, plugins and mu-plugins over FTPS."""
import ftplib
import re
import ssl
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CREDS = ROOT / ".env" / "ftp_lumierann.txt"
THEME = ROOT / "build" / "wp-content" / "themes" / "lumiera"
MU = ROOT / "build" / "wp-content" / "mu-plugins"
DOWNLOADS = ROOT / "downloads"
THEME_ZIP = ROOT / "build" / "lumiera-theme.zip"
CF7_ZIP = DOWNLOADS / "contact-form-7.6.2.6.zip"
CORE_ZIP = DOWNLOADS / "wordpress-7.1.5-ru_RU.zip"
DEPLOY_DIR = "wp-content/uploads/lumiera-deploy"


def load_credentials() -> tuple[str, str, str]:
    text = CREDS.read_text(encoding="utf-8-sig")
    host = re.search(r"FTP server\s*\n\s*(\S+)", text) or re.search(r"(\d+\.\d+\.\d+\.\d+)", text)
    user = re.search(r"User\s*\n\s*(\S+)", text)
    password = re.search(r"Password\s*\n\s*(\S+)", text)
    if not (host and user and password):
        raise SystemExit("Не удалось прочитать FTP-доступ из .env.")
    return host.group(1), user.group(1), password.group(1)


def connect() -> ftplib.FTP_TLS:
    host, user, password = load_credentials()
    context = ssl.create_default_context()
    context.check_hostname = False
    context.verify_mode = ssl.CERT_NONE

    ftp = ftplib.FTP_TLS(context=context)
    ftp.connect(host, 21, timeout=60)
    ftp.login(user, password)
    ftp.prot_p()
    ftp.set_pasv(True)
    return ftp


def ensure_dir(ftp: ftplib.FTP, path: str) -> None:
    parts = [part for part in path.split("/") if part]
    ftp.cwd("/")
    for part in parts:
        try:
            ftp.cwd(part)
        except ftplib.error_perm:
            ftp.mkd(part)
            ftp.cwd(part)


def upload(ftp: ftplib.FTP, local: Path, remote: str) -> None:
    with local.open("rb") as handle:
        ftp.storbinary("STOR " + remote, handle, blocksize=1024 * 1024)
    print(f"  {remote} ({local.stat().st_size} bytes)")


def make_theme_zip() -> Path:
    THEME_ZIP.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(THEME_ZIP, "w", zipfile.ZIP_DEFLATED) as archive:
        for path in sorted(THEME.rglob("*")):
            if path.is_file():
                archive.write(path, "lumiera/" + path.relative_to(THEME).as_posix())
    print(f"theme zip: {THEME_ZIP} ({THEME_ZIP.stat().st_size} bytes)")
    return THEME_ZIP


def main() -> int:
    with_harden = "--with-harden" in sys.argv
    harden_only = "--harden-only" in sys.argv

    ftp = connect()
    print("FTP connected.")

    if harden_only:
        ensure_dir(ftp, "wp-content/mu-plugins")
        ftp.cwd("/")
        upload(ftp, MU / "lumiera-harden.php", "wp-content/mu-plugins/lumiera-harden.php")
        ftp.quit()
        return 0

    theme_zip = make_theme_zip()

    ensure_dir(ftp, DEPLOY_DIR)
    ftp.cwd("/")
    upload(ftp, theme_zip, f"{DEPLOY_DIR}/lumiera-theme.zip")
    upload(ftp, CF7_ZIP, f"{DEPLOY_DIR}/contact-form-7.zip")
    if CORE_ZIP.is_file():
        upload(ftp, CORE_ZIP, f"{DEPLOY_DIR}/wordpress-7.1.5-ru_RU.zip")
    else:
        print("  архив ядра не найден — пропускаю (обновите ядро действием core).")

    ensure_dir(ftp, "wp-content/mu-plugins")
    ftp.cwd("/")
    for name in ("lumiera-core.php", "lumiera-bootstrap.php"):
        upload(ftp, MU / name, f"wp-content/mu-plugins/{name}")

    if with_harden:
        upload(ftp, MU / "lumiera-harden.php", "wp-content/mu-plugins/lumiera-harden.php")

    ftp.cwd("/")
    print("Listing deploy dir:")
    ftp.cwd(DEPLOY_DIR)
    ftp.retrlines("LIST")
    ftp.quit()
    return 0


if __name__ == "__main__":
    sys.exit(main())
