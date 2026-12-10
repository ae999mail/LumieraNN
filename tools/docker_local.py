#!/usr/bin/env python3
"""Run the local Lumiera Docker environment from Google Drive on Windows.

Docker Desktop can expose bind mounts from the virtual G: drive as empty
folders. This launcher mirrors only the runtime files to an NTFS directory in
%TEMP%, keeps the original Docker project/volumes, and forwards all arguments
to Docker Compose.

Usage:
    python tools/docker_local.py up -d
    python tools/docker_local.py run --rm wpcli core version
    python tools/docker_local.py ps
    python tools/docker_local.py down

The G: project remains the source of truth. Every invocation synchronizes
changed files, so edit the original files, not the temporary mirror.
"""
from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

PROJECT = Path(__file__).resolve().parent.parent
STAGE = Path(tempfile.gettempdir()) / "lumiera-docker"
DIRECTORIES = (
    "build/wp-content/themes/lumiera",
    "build/wp-content/mu-plugins",
    "build/real/images",
    ".claude/skills/deploy-lumiera/scripts",
)
FILES = (
    "docker-compose.yml",
    "downloads/contact-form-7.6.2.6.zip",
)


def sync_runtime() -> None:
    """Copy changed runtime files without touching Docker volumes."""
    for relative in DIRECTORIES:
        source = PROJECT / relative
        if not source.is_dir():
            raise SystemExit(f"Не найден каталог: {source}")
        shutil.copytree(
            source,
            STAGE / relative,
            dirs_exist_ok=True,
            ignore=shutil.ignore_patterns("__pycache__", "*.pyc"),
        )

    for relative in FILES:
        source = PROJECT / relative
        if not source.is_file():
            raise SystemExit(f"Не найден файл: {source}")
        target = STAGE / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)


def main() -> int:
    compose_args = sys.argv[1:] or ["ps"]
    sync_runtime()
    command = [
        "docker",
        "compose",
        "--project-name",
        "lumierann",
        "--project-directory",
        str(STAGE),
        "--file",
        str(STAGE / "docker-compose.yml"),
        *compose_args,
    ]
    print(f"NTFS-копия для Docker: {STAGE}")
    return subprocess.run(command, check=False).returncode


if __name__ == "__main__":
    raise SystemExit(main())
