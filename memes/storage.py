"""Public hosting on Bunny for the daily meme, so TRMNL's renderer can fetch it.

A TRMNL webhook carries 2KB of JSON, and a meme is a few hundred KB of pixels,
so the image cannot ride along with the data. Instead it is uploaded here and the
push sends only its URL, which the plugin's markup drops into an ``<img>``.
TRMNL fetches it server-side when it renders, which is why the file has to be
public rather than merely reachable by us.

Files are named by date::

    memes/2026-09-18.png

That is deliberate: a stable URL would let TRMNL (or any cache between us and it)
serve yesterday's picture forever, and a new path each day sidesteps the question
entirely. It also means the name is guessable, which is fine for a meme built
from a public Hacker News headline and would not be for anything else.

They sit in the public storage zone next to the tapestry (:mod:`util.bunny_storage`).
"""

import logging
from datetime import date

from util.bunny_storage import PUBLIC_BASE_URL, public_storage

logger = logging.getLogger(__name__)

MEME_FILE = "memes/{day}.png"


def upload_meme(image_bytes: bytes, day: date | None = None) -> str:
    """Upload today's meme and return the public URL TRMNL should fetch."""
    path = MEME_FILE.format(day=(day or date.today()).isoformat())
    public_storage().put(path, image_bytes)
    url = f"{PUBLIC_BASE_URL}/{path}"
    logger.info("uploaded meme (%d bytes) to %s", len(image_bytes), url)
    return url
