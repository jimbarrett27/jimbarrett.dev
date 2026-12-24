"""A small client for Bunny's HTTP storage API.

:data:`PUBLIC_BASE_URL` serves the public zone's files through Bunny's CDN, which may
lag a write by a few minutes. The client talks to the storage itself, so code that reads
a file, changes it and writes it back must use :meth:`BunnyStorage.get`, not the URL.
"""

import hashlib
import time
from urllib.parse import quote

import requests

from util.secrets import get_bunny_public_storage_password

# The storage zone's region (Stockholm) decides its hostname.
STORAGE_HOST = "se.storage.bunnycdn.com"
PUBLIC_ZONE = "jimbarrett-public"
PUBLIC_BASE_URL = "https://files.jimbarrett.dev"

TIMEOUT_SECONDS = 30
ATTEMPTS = 4


class BunnyStorageError(RuntimeError):
    """A request that failed for good."""


class BunnyStorage:
    def __init__(self, zone: str, password: str, host: str = STORAGE_HOST):
        self._base = f"https://{host}/{zone}/"
        self._password = password

    def _request(self, method: str, path: str, **kwargs) -> requests.Response:
        """Send a request, retrying network errors, 429s and 5xxs.

        Every operation here is safe to repeat. The caller handles a 404; any other
        error status raises.
        """
        headers = {"AccessKey": self._password, **kwargs.pop("headers", {})}
        for attempt in range(1, ATTEMPTS + 1):
            try:
                response = requests.request(
                    method, self._base + quote(path), headers=headers, timeout=TIMEOUT_SECONDS, **kwargs
                )
            except requests.RequestException as e:
                problem = e.__class__.__name__
            else:
                if response.ok or response.status_code == 404:
                    return response
                problem = f"HTTP {response.status_code}"
                if response.status_code != 429 and response.status_code < 500:
                    break
            if attempt < ATTEMPTS:
                time.sleep(2**attempt / 2)
        raise BunnyStorageError(f"{method} {path}: {problem}")

    def get(self, path: str) -> bytes | None:
        """The file's contents, or ``None`` if there is no such file.

        Only a 404 gives ``None``. Any other failure raises, so an outage can't be
        mistaken for a missing file and have it recreated from scratch.
        """
        response = self._request("GET", path)
        return None if response.status_code == 404 else response.content

    def list_files(self, folder: str = "") -> dict[str, str]:
        """Every file under ``folder`` ("" or "a/b/"), as path → uppercase SHA-256."""
        response = self._request("GET", folder, headers={"Accept": "application/json"})
        if response.status_code == 404:
            return {}
        files = {}
        for entry in response.json():
            path = folder + entry["ObjectName"]
            if entry["IsDirectory"]:
                files.update(self.list_files(path + "/"))
            else:
                files[path] = entry["Checksum"]
        return files

    def put(self, path: str, data: bytes) -> None:
        """Write the file, replacing any existing one. Bunny rejects a corrupted upload."""
        checksum = hashlib.sha256(data).hexdigest().upper()
        response = self._request(
            "PUT",
            path,
            data=data,
            # Bunny serves files with a type based on their extension, not this one.
            headers={"Checksum": checksum, "Content-Type": "application/octet-stream"},
        )
        if response.status_code == 404:
            raise BunnyStorageError(f"PUT {path}: HTTP 404")


def public_storage() -> BunnyStorage:
    """The zone behind :data:`PUBLIC_BASE_URL`."""
    return BunnyStorage(PUBLIC_ZONE, get_bunny_public_storage_password())
