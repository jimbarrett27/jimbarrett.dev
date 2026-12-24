"""The Bunny storage client and the code on top of it, against an in-memory fake."""

import hashlib
import json

import pytest
import requests

from memes import storage as memes
from tapestry import copy_from_gcs, storage as tapestry
from util import bunny_storage
from util.bunny_storage import BunnyStorage, BunnyStorageError


class FakeBunny:
    """Stands in for ``requests.request``: checks what Bunny would, keeps files in a dict."""

    def __init__(self):
        self.files: dict[str, bytes] = {}
        self.failures: list[int | Exception] = []
        self.calls = 0

    def request(self, method, url, headers, timeout, data=None):
        self.calls += 1
        response = requests.Response()
        response._content = b""
        base = f"https://{bunny_storage.STORAGE_HOST}/{bunny_storage.PUBLIC_ZONE}/"
        assert url.startswith(base)
        path = url.removeprefix(base)
        if self.failures:
            failure = self.failures.pop(0)
            if isinstance(failure, Exception):
                raise failure
            response.status_code = failure
        elif headers["AccessKey"] != "pw":
            response.status_code = 401
        elif method == "PUT":
            assert headers["Checksum"] == hashlib.sha256(data).hexdigest().upper()
            self.files[path] = data
            response.status_code = 201
        elif path == "" or path.endswith("/"):
            children = sorted({name.removeprefix(path).partition("/")[::2] for name in self.files
                               if name.startswith(path)})
            entries = {}
            for child, rest in children:
                entries[child] = {
                    "ObjectName": child,
                    "IsDirectory": bool(rest),
                    "Checksum": None if rest else hashlib.sha256(self.files[path + child]).hexdigest().upper(),
                }
            response.status_code, response._content = 200, json.dumps(list(entries.values())).encode()
        elif path in self.files:
            response.status_code, response._content = 200, self.files[path]
        else:
            response.status_code = 404
        return response


@pytest.fixture
def bunny(monkeypatch):
    fake = FakeBunny()
    monkeypatch.setattr(bunny_storage.requests, "request", fake.request)
    monkeypatch.setattr(bunny_storage.time, "sleep", lambda _: None)
    monkeypatch.setattr(bunny_storage, "get_bunny_public_storage_password", lambda: "pw")
    return fake


def test_round_trip_and_missing_file(bunny):
    store = bunny_storage.public_storage()
    store.put("a/b.json", b"data")
    assert store.get("a/b.json") == b"data"
    assert store.get("a/other.json") is None


def test_list_files_walks_folders(bunny):
    bunny.files = {"top.txt": b"1", "a/x.json": b"2", "a/b/y.json": b"3", "a/b/z.json": b"4"}
    expected = {name: hashlib.sha256(data).hexdigest().upper() for name, data in bunny.files.items()}
    assert bunny_storage.public_storage().list_files() == expected


def test_temporary_failures_are_retried(bunny):
    bunny.files["x"] = b"ok"
    bunny.failures = [503, requests.ConnectionError(), 429]
    assert bunny_storage.public_storage().get("x") == b"ok"


def test_an_outage_is_not_a_missing_file(bunny):
    bunny.failures = [500] * bunny_storage.ATTEMPTS
    with pytest.raises(BunnyStorageError, match="HTTP 500"):
        bunny_storage.public_storage().get("x")


def test_a_wrong_password_fails_at_once_without_leaking_it(bunny):
    with pytest.raises(BunnyStorageError, match="HTTP 401") as error:
        BunnyStorage(bunny_storage.PUBLIC_ZONE, "wrong-pw").get("x")
    assert bunny.calls == 1
    assert "wrong-pw" not in str(error.value)


def test_meme_url_matches_the_uploaded_file(bunny):
    from datetime import date

    url = memes.upload_meme(b"png", day=date(2026, 12, 24))
    assert url == "https://files.jimbarrett.dev/memes/2026-12-24.png"
    assert bunny.files == {"memes/2026-12-24.png": b"png"}


def _panel(date, svg="<svg/>", prompt="p"):
    return {"date": date, "model": "a/b", "prompt_template": prompt, "svg": svg}


def test_tapestry_layout(bunny):
    assert tapestry.read_index() is None
    for day in ("2026-12-23", "2026-12-24"):
        tapestry.write_panel(_panel(day))
        tapestry.update_index(day)
    assert tapestry.read_index()["dates"] == ["2026-12-23", "2026-12-24"]
    assert tapestry.read_panel("2026-12-24") == _panel("2026-12-24")
    assert set(bunny.files) == {
        "tapestry/index.json",
        "tapestry/panels/2026-12-23.json",
        "tapestry/panels/2026-12-24.json",
    }


def test_archive_keeps_the_old_drawing(bunny):
    day = "2026-12-24"
    assert tapestry.archive_panel(day) is None
    tapestry.write_panel(_panel(day, svg="<svg>old</svg>"))
    tapestry.update_index(day)
    variant = tapestry.archive_panel(day)
    tapestry.write_panel(_panel(day, svg="<svg>new</svg>", prompt="q"))
    assert tapestry.read_alt_panel(day, variant)["svg"] == "<svg>old</svg>"
    assert tapestry.read_index()["alternates"] == {day: [variant]}


def test_an_outage_does_not_reset_the_manifest(bunny):
    tapestry.update_index("2026-12-23")
    before = dict(bunny.files)
    bunny.failures = [500] * bunny_storage.ATTEMPTS
    with pytest.raises(BunnyStorageError):
        tapestry.update_index("2026-12-24")
    assert bunny.files == before


def test_reading_a_missing_panel_raises(bunny):
    with pytest.raises(FileNotFoundError):
        tapestry.read_panel("1999-01-01")


@pytest.fixture
def gcs(monkeypatch):
    old = {
        "tapestry/index.json": json.dumps(
            {"geometry": {}, "dates": ["d1", "d2"], "alternates": {"d1": ["x"]}}
        ).encode(),
        "tapestry/panels/d1.json": b"1",
        "tapestry/panels/d2.json": b"2",
    }
    monkeypatch.setattr(copy_from_gcs, "BUCKETS", ("tapestry",))
    monkeypatch.setattr(copy_from_gcs, "list_objects", lambda bucket: list(old))
    monkeypatch.setattr(copy_from_gcs, "download", lambda bucket, name: old[name])
    monkeypatch.setattr("sys.argv", ["copy"])
    return old


def test_copy_moves_everything(bunny, gcs):
    copy_from_gcs.main()
    assert {k: v for k, v in bunny.files.items() if "panels" in k} == {
        k: v for k, v in gcs.items() if "panels" in k
    }
    assert json.loads(bunny.files["tapestry/index.json"]) == json.loads(gcs["tapestry/index.json"])


def test_dry_run_writes_nothing(bunny, gcs, monkeypatch):
    monkeypatch.setattr("sys.argv", ["copy", "--dry-run"])
    copy_from_gcs.main()
    assert bunny.files == {}


def test_copying_again_keeps_what_the_bots_wrote_since(bunny, gcs):
    copy_from_gcs.main()
    tapestry.write_panel(_panel("d3"))
    tapestry.update_index("d3")
    bunny.files["tapestry/panels/d2.json"] = b"redrawn"
    copy_from_gcs.main()
    index = json.loads(bunny.files["tapestry/index.json"])
    assert index["dates"] == ["d1", "d2", "d3"]
    assert index["alternates"] == {"d1": ["x"]}
    assert bunny.files["tapestry/panels/d2.json"] == b"redrawn"
