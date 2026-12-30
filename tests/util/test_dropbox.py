"""The Dropbox client, against an in-memory fake of the HTTP API."""

import json

import pytest
import requests

from util import dropbox
from util.dropbox import DropboxError


class FakeDropbox:
    """Stands in for ``requests.post``. Lists one entry per page, to exercise paging."""

    def __init__(self):
        self.folders = {""}
        self.files: dict[str, dict] = {}     # id → {"path", "data"}
        self.failures: list = []             # statuses or exceptions to serve first
        self.valid_token = "token-1"
        self.renewals = 0
        self.cursors: dict[str, list] = {}

    def post(self, url, timeout, headers=None, data=None, auth=None):
        if self.failures:
            failure = self.failures.pop(0)
            if isinstance(failure, Exception):
                raise failure
            return self._response(failure, {})
        if url == dropbox.TOKEN_URL:
            assert auth == ("key", "secret")
            assert data == {"grant_type": "refresh_token", "refresh_token": "refresh"}
            self.renewals += 1
            return self._response(200, {"access_token": self.valid_token, "expires_in": 14400})
        if headers["Authorization"] != f"Bearer {self.valid_token}":
            return self._response(401, {"error_summary": "expired_access_token/"})
        if url.startswith(dropbox.CONTENT_URL):
            encoded = headers["Dropbox-API-Arg"]
            assert encoded.isascii() and "\x7f" not in encoded
            return getattr(self, url.rpartition("/")[2])(json.loads(encoded), data)
        return getattr(self, url.removeprefix(dropbox.API_URL + "files/").replace("/", "_"))(json.loads(data))

    @staticmethod
    def _response(status, body):
        response = requests.Response()
        response.status_code = status
        response._content = body if isinstance(body, bytes) else json.dumps(body).encode()
        return response

    def _conflict(self, summary):
        return self._response(409, {"error_summary": summary})

    def _entry(self, file_id):
        return {".tag": "file", "id": file_id, "name": self.files[file_id]["path"].rpartition("/")[2]}

    def create_folder_v2(self, arg):
        if arg["path"] in self.folders:
            return self._conflict("path/conflict/folder/..")
        if arg["path"] in [f["path"] for f in self.files.values()]:
            return self._conflict("path/conflict/file/..")
        assert arg["path"].rpartition("/")[0] in self.folders
        self.folders.add(arg["path"])
        return self._response(200, {})

    def _page(self, entries):
        cursor = f"cursor-{len(self.cursors)}"
        self.cursors[cursor] = entries[1:]
        return self._response(200, {"entries": entries[:1], "cursor": cursor, "has_more": len(entries) > 1})

    def list_folder(self, arg):
        def inside(path):
            return path and path.rpartition("/")[0] == arg["path"]
        return self._page(
            [{".tag": "folder", "id": path, "name": path} for path in sorted(self.folders) if inside(path)]
            + [self._entry(i) for i, f in self.files.items() if inside(f["path"])])

    def list_folder_continue(self, arg):
        return self._page(self.cursors[arg["cursor"]])

    def get_metadata(self, arg):
        return self._response(200, self._entry(arg["path"]))

    def move_v2(self, arg):
        path = arg["to_path"]
        if path in [f["path"] for f in self.files.values()]:
            assert arg["autorename"]
            path = path.replace(".pdf", " (1).pdf")
        self.files[arg["from_path"]]["path"] = path
        return self._response(200, {})

    def upload(self, arg, data):
        assert arg["mode"] == "add"
        if arg["path"] in [f["path"] for f in self.files.values()]:
            return self._conflict("path/conflict/file/..")
        file_id = f"id:{len(self.files)}"
        self.files[file_id] = {"path": arg["path"], "data": data}
        return self._response(200, {"id": file_id})

    def download(self, arg, data):
        return self._response(200, self.files[arg["path"]]["data"])


@pytest.fixture
def fake(monkeypatch):
    server = FakeDropbox()
    monkeypatch.setattr(dropbox.requests, "post", server.post)
    monkeypatch.setattr(dropbox.time, "sleep", lambda seconds: None)
    monkeypatch.setattr(dropbox, "_token", None)
    monkeypatch.setattr(dropbox, "_token_expires", 0.0)
    monkeypatch.setattr(dropbox, "get_dropbox_oauth_token",
                        lambda: {"app_key": "key", "app_secret": "secret", "refresh_token": "refresh"})
    return server


@pytest.fixture
def pdf(tmp_path):
    path = tmp_path / "local.pdf"
    path.write_bytes(b"%PDF")
    return path


def test_ensure_folder_creates_missing_parts_and_can_be_repeated(fake):
    assert dropbox.ensure_folder("Papers/To read") == "/Papers/To read"
    assert dropbox.ensure_folder("Papers/To read") == "/Papers/To read"
    assert fake.folders == {"", "/Papers", "/Papers/To read"}
    assert fake.renewals == 1


def test_ensure_folder_raises_when_a_file_is_in_the_way(fake, pdf):
    dropbox.upload_file(pdf, "", name="Papers")
    with pytest.raises(DropboxError, match="conflict/file"):
        dropbox.ensure_folder("Papers")


def test_upload_and_download_with_awkward_name(fake, pdf):
    file_id = dropbox.upload_file(pdf, "", name="1 - Kött – 猫\x7f.pdf")
    assert fake.files[file_id]["path"] == "/1 - Kött – 猫\x7f.pdf"
    assert dropbox.download_bytes(file_id) == b"%PDF"


def test_list_files_follows_pages_and_skips_folders(fake, pdf):
    dropbox.ensure_folder("Notes/Sub")
    for name in ("a.pdf", "b.pdf"):
        dropbox.upload_file(pdf, "/Notes", name=name)
    dropbox.upload_file(pdf, "/Notes/Sub", name="c.pdf")
    assert [f["name"] for f in dropbox.list_files("/Notes")] == ["a.pdf", "b.pdf"]


def test_move_keeps_both_when_the_name_is_taken(fake, pdf):
    for folder in ("/Done", "/Notes"):
        dropbox.ensure_folder(folder)
        last = dropbox.upload_file(pdf, folder, name="Standup.pdf")
    dropbox.move_file(last, "/Done")
    assert sorted(f["path"] for f in fake.files.values()) == ["/Done/Standup (1).pdf", "/Done/Standup.pdf"]


def test_rejected_token_is_renewed_once(fake):
    dropbox.list_files("")
    fake.valid_token = "token-2"
    dropbox.list_files("")
    assert fake.renewals == 2


def test_retries_outages_then_gives_up(fake):
    dropbox.list_files("")
    fake.failures = [429, 503, requests.ConnectionError()]
    assert dropbox.list_files("") == []
    fake.failures = [500] * dropbox.ATTEMPTS
    with pytest.raises(DropboxError, match="HTTP 500"):
        dropbox.list_files("")


def test_login_saves_the_refresh_token(monkeypatch, capsys):
    saved = {}
    answers = iter(["key", " the-code "])
    monkeypatch.setattr("builtins.input", lambda prompt: next(answers))
    monkeypatch.setattr(dropbox.getpass, "getpass", lambda prompt: "secret")
    monkeypatch.setattr(dropbox, "set_secret", lambda name, value: saved.update({name: json.loads(value)}))

    def post(url, timeout, auth, data):
        assert (url, auth) == (dropbox.TOKEN_URL, ("key", "secret"))
        assert data == {"grant_type": "authorization_code", "code": "the-code"}
        return FakeDropbox._response(200, {"access_token": "a", "refresh_token": "refresh"})
    monkeypatch.setattr(dropbox.requests, "post", post)

    dropbox.login()
    assert saved == {"DROPBOX_OAUTH_TOKEN": {
        "app_key": "key", "app_secret": "secret", "refresh_token": "refresh"}}
    out = capsys.readouterr().out
    assert "token_access_type=offline" in out and "secret" not in out
