"""Dropbox access for the home server, limited to its own app folder.

The tablet's Dropbox integration uses the same account, and sees this folder as
``Apps/<app name>/``. Paths here are relative to it, so the server can't reach
anything else in the account.

The login is a refresh token, which doesn't expire, kept with the app's key and secret
in ``secrets.yaml.age`` as ``DROPBOX_OAUTH_TOKEN`` (see ``util.secrets``). To set it up:

1. Create an app at https://www.dropbox.com/developers/apps: scoped access, app folder.
2. On its Permissions tab tick ``files.metadata.read``, ``files.metadata.write``,
   ``files.content.read`` and ``files.content.write``, and submit. A login only gets
   the permissions ticked when it was made, so log in again after changing them.
3. ``uv run python -m util.dropbox login``, then restart the services.

``uv run python -m util.dropbox check`` tries every operation on a scratch file.
"""

import getpass
import json
import sys
import threading
import time
from pathlib import Path
from typing import Optional
from urllib.parse import urlencode

import requests

from util.secrets import get_dropbox_oauth_token, set_secret

AUTHORIZE_URL = "https://www.dropbox.com/oauth2/authorize"
TOKEN_URL = "https://api.dropboxapi.com/oauth2/token"
API_URL = "https://api.dropboxapi.com/2/"
CONTENT_URL = "https://content.dropboxapi.com/2/"

TIMEOUT_SECONDS = 120
ATTEMPTS = 4
MAX_WAIT_SECONDS = 60


class DropboxError(RuntimeError):
    """A request that failed for good. ``summary`` is Dropbox's error code path."""

    def __init__(self, message: str, summary: str = ""):
        super().__init__(message)
        self.summary = summary


def _send(url: str, what: str, **kwargs) -> requests.Response:
    """POST, retrying network errors, 429s and 5xxs. Returns any other response.

    Safe to repeat: uploading the same bytes to the same path again isn't a conflict,
    and files are moved by ID.
    """
    problem = ""
    for attempt in range(1, ATTEMPTS + 1):
        wait = 2**attempt / 2
        try:
            response = requests.post(url, timeout=TIMEOUT_SECONDS, **kwargs)
        except requests.RequestException as e:
            problem = e.__class__.__name__
        else:
            if response.status_code != 429 and response.status_code < 500:
                return response
            problem = f"HTTP {response.status_code}"
            try:
                wait = max(wait, float(response.headers.get("Retry-After", 0)))
            except ValueError:
                pass
        if attempt < ATTEMPTS:
            time.sleep(min(wait, MAX_WAIT_SECONDS))
    raise DropboxError(f"{what}: {problem}")


def _token_request(what: str, app_key: str, app_secret: str, **data) -> dict:
    response = _send(TOKEN_URL, what, auth=(app_key, app_secret), data=data)
    if not response.ok:
        raise DropboxError(f"{what}: HTTP {response.status_code} {response.text[:300]}")
    return response.json()


_token_lock = threading.Lock()
_token: Optional[str] = None
_token_expires = 0.0


def _access_token(rejected: Optional[str] = None) -> str:
    """The short-lived access token, renewed when it's nearly out or was ``rejected``."""
    global _token, _token_expires
    with _token_lock:
        if _token is None or _token == rejected or time.monotonic() > _token_expires:
            login = get_dropbox_oauth_token()
            granted = _token_request(
                "Renewing the Dropbox login", login["app_key"], login["app_secret"],
                grant_type="refresh_token", refresh_token=login["refresh_token"])
            _token = granted["access_token"]
            _token_expires = time.monotonic() + granted["expires_in"] - 300
        return _token


def _call(endpoint: str, arg: dict, *, content: bool = False, data: bytes = b"") -> requests.Response:
    """Call an endpoint. ``content`` ones carry file bytes, with the argument in a header."""
    # json.dumps escapes non-ASCII characters, as the header needs, but leaves 0x7F.
    encoded = json.dumps(arg).replace("\x7f", "\\u007f")
    token = _access_token()
    for retried in (False, True):
        headers = {"Authorization": f"Bearer {token}"}
        if content:
            headers |= {"Dropbox-API-Arg": encoded, "Content-Type": "application/octet-stream"}
            response = _send(CONTENT_URL + endpoint, endpoint, headers=headers, data=data)
        else:
            headers["Content-Type"] = "application/json"
            response = _send(API_URL + endpoint, endpoint, headers=headers, data=encoded.encode())
        if response.status_code != 401 or retried:
            break
        token = _access_token(rejected=token)
    if response.ok:
        return response
    try:
        summary = response.json()["error_summary"]
    except (ValueError, KeyError, TypeError):
        summary = ""
    raise DropboxError(
        f"{endpoint}: HTTP {response.status_code} {summary or response.text[:300]}", summary)


def ensure_folder(path: str) -> str:
    """Create the folder at ``path`` (e.g. ``"Papers/To read"``) and any missing parents.

    Returns its full Dropbox path, which is what the other functions take.
    """
    full = ""
    for name in (part for part in path.split("/") if part):
        full += f"/{name}"
        try:
            _call("files/create_folder_v2", {"path": full})
        except DropboxError as e:
            if not e.summary.startswith("path/conflict/folder"):
                raise
    return full


def list_files(folder: str) -> list[dict]:
    """Files directly inside ``folder``, not subfolders: id, name, server_modified, size…"""
    page = _call("files/list_folder", {"path": folder}).json()
    entries = page["entries"]
    while page["has_more"]:
        page = _call("files/list_folder/continue", {"cursor": page["cursor"]}).json()
        entries += page["entries"]
    return [entry for entry in entries if entry[".tag"] == "file"]


def download_bytes(file_id: str) -> bytes:
    return _call("files/download", {"path": file_id}, content=True).content


def move_file(file_id: str, folder: str) -> None:
    """Move a file into ``folder``, as ``name (1).pdf`` if the name is taken there."""
    name = _call("files/get_metadata", {"path": file_id}).json()["name"]
    _call("files/move_v2",
          {"from_path": file_id, "to_path": f"{folder}/{name}", "autorename": True})


def upload_file(path: Path, folder: str, name: Optional[str] = None) -> str:
    """Upload ``path`` (up to 150 MiB) into ``folder`` and return the new file's ID.

    Raises if a different file of that name is already there.
    """
    return _call("files/upload", {"path": f"{folder}/{name or path.name}", "mode": "add"},
                 content=True, data=path.read_bytes()).json()["id"]


# --- Command line -------------------------------------------------------------


def login() -> None:
    """Authorise the server's app and save the login in the secrets file."""
    app_key = input("App key: ").strip()
    app_secret = getpass.getpass("App secret (not shown): ").strip()
    query = urlencode({"client_id": app_key, "response_type": "code",
                       "token_access_type": "offline"})
    print(f"\nOpen this in any browser, and allow access:\n\n{AUTHORIZE_URL}?{query}\n")
    code = input("Code it gives you: ").strip()
    granted = _token_request("Logging in to Dropbox", app_key, app_secret,
                             grant_type="authorization_code", code=code)
    set_secret("DROPBOX_OAUTH_TOKEN", json.dumps({
        "app_key": app_key, "app_secret": app_secret,
        "refresh_token": granted["refresh_token"]}))
    print("Saved the login.")


def check() -> None:
    """Every operation the sync uses, on a scratch folder that is deleted afterwards."""
    import tempfile
    root = f"connection-check-{int(time.time())}"
    source = ensure_folder(f"{root}/from")
    try:
        target = ensure_folder(f"{root}/to")
        with tempfile.TemporaryDirectory() as tmp:
            local = Path(tmp) / "check.txt"
            local.write_bytes(b"hello")
            file_id = upload_file(local, source, name="Kött – check.txt")
        move_file(file_id, target)
        [moved] = list_files(target)
        if (moved["id"], list_files(source), download_bytes(file_id)) != (file_id, [], b"hello"):
            raise DropboxError("the file didn't survive the round trip")
    finally:
        _call("files/delete_v2", {"path": f"/{root}"})
    print("Dropbox works: created, uploaded, moved, listed, downloaded and deleted.")


def main() -> None:
    if sys.argv[1:] == ["login"]:
        login()
    elif sys.argv[1:] != ["check"]:
        sys.exit("usage: python -m util.dropbox login|check")
    check()


if __name__ == "__main__":
    main()
