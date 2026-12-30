"""Polls the reMarkable's export folders in Dropbox and dispatches each file by folder.

    Apps/<app name>/reMarkable/
      Notes/              → remarkable_drive.notebooks (handwritten notes pipeline)
      Papers/Annotated/   → remarkable_drive.reading (annotations → the paper's stub)
      Done/               ← processed files are moved here
      Failed/             ← files given up on, or that can't be handled; move one back to retry

A file stays where it is until its handler has finished with it, so a crash or a
restart just means it's picked up again on the next poll. Retries are counted in
memory: after :data:`MAX_ATTEMPTS` failures the file moves to ``Failed/`` and you're
told. A restart resets the count, which only buys a failing file a few more tries.

Only your account can write to this Dropbox, so unlike the email ingest there's no
sender to verify.
"""

import asyncio
import enum
import mimetypes
from dataclasses import dataclass
from datetime import datetime
from typing import Awaitable, Callable

from telegram.ext import ContextTypes

from util import dropbox
from util.secrets import get_telegram_user_id
from util.logging_util import setup_logger

logger = setup_logger(__name__)

ROOT = "reMarkable"
DONE = f"{ROOT}/Done"
FAILED = f"{ROOT}/Failed"
POLL_INTERVAL_SECONDS = 120
MAX_ATTEMPTS = 3


class Outcome(enum.Enum):
    DONE = "done"        # handled → Done/
    RETRY = "retry"      # failed in a way worth retrying → stays put
    REJECT = "reject"    # can never be handled → Failed/ (the handler has said why)


@dataclass(frozen=True)
class TabletFile:
    id: str
    name: str
    mime_type: str
    modified: datetime

    @classmethod
    def from_api(cls, item: dict) -> "TabletFile":
        return cls(
            id=item["id"],
            name=item["name"],
            mime_type=mimetypes.guess_type(item["name"])[0] or "application/octet-stream",
            modified=datetime.fromisoformat(item["server_modified"].replace("Z", "+00:00")),
        )


# handler(bot, chat_id, file, content) → Outcome
Handler = Callable[[object, int, TabletFile, bytes], Awaitable[Outcome]]


def _handlers() -> dict[str, Handler]:
    # Imported here: the handlers import this module for TabletFile/Outcome.
    from remarkable_drive import notebooks, reading
    return {f"{ROOT}/Notes": notebooks.handle,
            f"{ROOT}/Papers/Annotated": reading.handle}


_folders: dict[str, str] = {}
_attempts: dict[str, int] = {}
_busy = asyncio.Lock()


def folder(path: str) -> str:
    if path not in _folders:
        _folders[path] = dropbox.ensure_folder(path)
    return _folders[path]


def _list(path: str) -> list[TabletFile]:
    return [TabletFile.from_api(item) for item in dropbox.list_files(folder(path))]


async def _move(file: TabletFile, path: str) -> None:
    try:
        await asyncio.to_thread(dropbox.move_file, file.id, folder(path))
    except Exception:
        logger.exception(f"Moving {file.name} to {path} failed")


async def process(bot, chat_id: int, file: TabletFile, handler: Handler) -> None:
    """Run one file through its handler and move it according to the outcome."""
    try:
        data = await asyncio.to_thread(dropbox.download_bytes, file.id)
        outcome = await handler(bot, chat_id, file, data)
    except Exception:
        logger.exception(f"Handling {file.name} from Dropbox failed")
        outcome = Outcome.RETRY

    if outcome is Outcome.DONE:
        _attempts.pop(file.id, None)
        await _move(file, DONE)
    elif outcome is Outcome.REJECT:
        _attempts.pop(file.id, None)
        await _move(file, FAILED)
    else:
        _attempts[file.id] = _attempts.get(file.id, 0) + 1
        if _attempts[file.id] >= MAX_ATTEMPTS:
            _attempts.pop(file.id)
            await _move(file, FAILED)
            await bot.send_message(
                chat_id, f"📁 Giving up on {file.name} after {MAX_ATTEMPTS} tries — moved it to "
                         f"{FAILED}. Move it back to retry.")


async def poll(context: ContextTypes.DEFAULT_TYPE) -> None:
    """Job-queue entry point: handle whatever has been exported since the last poll."""
    if _busy.locked():  # a long notebook can outlast the poll interval
        return
    async with _busy:
        chat_id = get_telegram_user_id()
        for path, handler in _handlers().items():
            try:
                files = await asyncio.to_thread(_list, path)
            except Exception:
                logger.exception(f"Listing {path} in Dropbox failed")
                _folders.pop(path, None)  # in case the folder was deleted and recreated
                continue
            for file in sorted(files, key=lambda f: f.modified):
                await process(context.bot, chat_id, file, handler)
