#!/usr/bin/env python3
"""Upload the bootstrap mu-plugin and fill the customizer contacts.

Fills theme settings lumiera_phone / lumiera_telegram / lumiera_vk. Values
can be overridden: python tools/set_contacts.py --phone "+7 999 000-00-00" --telegram https://t.me/user --vk https://vk.com/club123

Usage:
    python tools/set_contacts.py                # upload + run defaults
    python tools/set_contacts.py --no-upload    # only run the action
"""
import json
import sys
import time
from pathlib import Path
from urllib.parse import quote

sys.path.insert(0, str(Path(__file__).resolve().parent))
import deploy_ftp  # noqa: E402
import wp_action  # noqa: E402

DEFAULT_PHONE = "+7 (993) 435-00-12"
DEFAULT_TELEGRAM = "https://t.me/lumierann"
DEFAULT_VK = "https://vk.com/club243962961"


def main() -> int:
    args = sys.argv[1:]
    do_upload = "--no-upload" not in args

    only_vk = "--only-vk" in args

    def value(name: str, default: str) -> str:
        if ("--" + name) in args:
            return args[args.index("--" + name) + 1]
        return "" if only_vk else default

    phone = value("phone", DEFAULT_PHONE)
    telegram = value("telegram", DEFAULT_TELEGRAM)
    vk = value("vk", DEFAULT_VK)

    if do_upload:
        ftp = deploy_ftp.connect()
        print("FTP connected.")
        deploy_ftp.ensure_dir(ftp, "wp-content/mu-plugins")
        ftp.cwd("/")
        deploy_ftp.upload(
            ftp,
            deploy_ftp.MU / "lumiera-bootstrap.php",
            "wp-content/mu-plugins/lumiera-bootstrap.php",
        )
        ftp.quit()

    time.sleep(2)
    opener, _ = wp_action.login()
    url = "{site}/?lumiera_bootstrap={token}&action=set_contacts&phone={phone}&telegram={telegram}&vk={vk}&n={nonce}".format(
        site=wp_action.SITE,
        token=wp_action.TOKEN,
        phone=quote(phone),
        telegram=quote(telegram),
        vk=quote(vk),
        nonce=int(time.time()),
    )
    body = opener.open(url, timeout=120).read().decode("utf-8", "replace")
    data = json.loads(body)
    print(json.dumps(data, ensure_ascii=False, indent=2))
    return 0 if data.get("ok") else 2


if __name__ == "__main__":
    sys.exit(main())
