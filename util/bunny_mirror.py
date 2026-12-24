"""A local copy of the public Bunny zone, so the nightly backup includes it.

The tapestry and memes exist only on Bunny. This keeps a copy in ``bunny_mirror/`` under
the data directory, which jim-server's restic job (``homebackup-tier1``, about 03:30)
already backs up. The bots refresh it shortly before that. By hand::

    uv run python -m util.bunny_mirror

A file deleted from Bunny is kept here: a backup shouldn't repeat a mistake. A file
changed there is replaced here, and restic's older snapshots have the previous version.
"""

import asyncio
import hashlib
import logging
from pathlib import Path

from telegram.ext import ContextTypes

from util.bunny_storage import public_storage
from util.paths import data_path

logger = logging.getLogger(__name__)


def mirror_dir() -> Path:
    return data_path("bunny_mirror")


def _is_current(path: Path, checksum: str) -> bool:
    return path.is_file() and hashlib.sha256(path.read_bytes()).hexdigest().upper() == checksum


def mirror_public_zone() -> tuple[int, int]:
    """Download what's new or changed. Returns (files on Bunny, files downloaded)."""
    store = public_storage()
    root = mirror_dir().resolve()
    files = store.list_files()
    if not files:
        # Never true in normal use, so it means the listing is wrong.
        raise RuntimeError("Bunny listed no files at all")
    downloaded = 0
    for name, checksum in files.items():
        target = (root / name).resolve()
        if not target.is_relative_to(root):
            raise RuntimeError(f"unsafe file name on Bunny: {name}")
        if _is_current(target, checksum):
            continue
        data = store.get(name)
        if data is None:
            continue  # deleted since the listing
        target.parent.mkdir(parents=True, exist_ok=True)
        partial = target.with_name(target.name + ".part")
        partial.write_bytes(data)
        partial.replace(target)
        downloaded += 1
    return len(files), downloaded


async def bunny_mirror_task(context: ContextTypes.DEFAULT_TYPE) -> None:
    """Scheduler hook. Success is silent; the notify bot only speaks up on failure."""
    try:
        total, downloaded = await asyncio.to_thread(mirror_public_zone)
        logger.info("Bunny mirror: %d files, %d downloaded", total, downloaded)
    except Exception as e:
        logger.exception("Bunny mirror failed")
        context.bot_data["minecraft_bot"].send_message_to_me(
            f"💾 Copying the tapestry and memes for tonight's backup failed: {e}"[:500]
        )


if __name__ == "__main__":
    print("%d files on Bunny, %d downloaded" % mirror_public_zone(), "to", mirror_dir())
