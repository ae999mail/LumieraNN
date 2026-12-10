#!/usr/bin/env python3
"""Upload the bootstrap mu-plugin and point the site mail to the artist's mailbox.

The action 'set_email' from lumiera-bootstrap.php updates:
  - WordPress option admin_email (site notifications),
  - customizer contact setting lumiera_email (footer / contacts / artwork pages),
  - the recipient address stored inside every Contact Form 7 form.

Usage:
    python tools/set_email.py [new@email]     # upload + run (default: marina@lumierann.ru)
    python tools/set_email.py --no-upload ... # only run the action
"""
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import deploy_ftp  # noqa: E402
import wp_action  # noqa: E402

DEFAULT_EMAIL = "marina@lumierann.ru"


def main() -> int:
    args = [a for a in sys.argv[1:]]
    do_upload = "--no-upload" not in args
    emails = [a for a in args if not a.startswith("-")]
    email = emails[0] if emails else DEFAULT_EMAIL

    if do_upload:
        ftp = deploy_ftp.connect()
        print("FTP connected.")
        try:
            print("  mu-plugins before:", ftp.nlst("wp-content/mu-plugins"))
        except Exception as exc:  # noqa: BLE001 - listing is informational
            print("  (listing failed: %s)" % exc)
        deploy_ftp.ensure_dir(ftp, "wp-content/mu-plugins")
        ftp.cwd("/")
        deploy_ftp.upload(
            ftp,
            deploy_ftp.MU / "lumiera-bootstrap.php",
            "wp-content/mu-plugins/lumiera-bootstrap.php",
        )
        print("  mu-plugins after:", ftp.nlst("wp-content/mu-plugins"))
        ftp.quit()

    time.sleep(2)
    opener, _ = wp_action.login()
    url = "{site}/?lumiera_bootstrap={token}&action=set_email&email={email}&n={nonce}".format(
        site=wp_action.SITE,
        token=wp_action.TOKEN,
        email=email,
        nonce=int(time.time()),
    )
    body = opener.open(url, timeout=120).read().decode("utf-8", "replace")
    data = json.loads(body)
    print(json.dumps(data, ensure_ascii=False, indent=2))
    return 0 if data.get("ok") else 2


if __name__ == "__main__":
    sys.exit(main())
