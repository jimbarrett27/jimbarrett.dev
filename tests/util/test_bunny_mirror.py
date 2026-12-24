import asyncio
import hashlib
from types import SimpleNamespace

import pytest

from util import bunny_mirror


class FakeStore:
    def __init__(self, files):
        self.files = files
        self.gets = []

    def list_files(self):
        return {n: hashlib.sha256(d).hexdigest().upper() for n, d in self.files.items()}

    def get(self, name):
        self.gets.append(name)
        return self.files[name]


@pytest.fixture
def store(tmp_path, monkeypatch):
    fake = FakeStore({"tapestry/index.json": b"1", "memes/a.png": b"a"})
    monkeypatch.setenv("JIMBARRETT_DATA_DIR", str(tmp_path))
    monkeypatch.setattr(bunny_mirror, "public_storage", lambda: fake)
    return fake


def _local():
    root = bunny_mirror.mirror_dir()
    return {str(p.relative_to(root)): p.read_bytes() for p in root.rglob("*") if p.is_file()}


def test_downloads_only_what_changed(store):
    assert bunny_mirror.mirror_public_zone() == (2, 2)
    assert _local() == store.files
    store.gets.clear()
    store.files["tapestry/index.json"] = b"2"
    store.files["memes/b.png"] = b"b"
    assert bunny_mirror.mirror_public_zone() == (3, 2)
    assert sorted(store.gets) == ["memes/b.png", "tapestry/index.json"]
    assert _local() == store.files


def test_a_damaged_local_copy_is_repaired(store):
    bunny_mirror.mirror_public_zone()
    (bunny_mirror.mirror_dir() / "memes/a.png").write_bytes(b"")
    assert bunny_mirror.mirror_public_zone() == (2, 1)
    assert _local() == store.files


def test_files_deleted_on_bunny_are_kept(store):
    bunny_mirror.mirror_public_zone()
    del store.files["memes/a.png"]
    bunny_mirror.mirror_public_zone()
    assert _local()["memes/a.png"] == b"a"


def test_an_empty_listing_is_an_error(store):
    store.files.clear()
    with pytest.raises(RuntimeError, match="no files"):
        bunny_mirror.mirror_public_zone()


def test_a_name_cannot_escape_the_mirror(store):
    store.files["../evil"] = b"x"
    with pytest.raises(RuntimeError, match="unsafe"):
        bunny_mirror.mirror_public_zone()


def test_the_task_reports_failure(store):
    store.files.clear()
    sent = []
    context = SimpleNamespace(bot_data={"minecraft_bot": SimpleNamespace(send_message_to_me=sent.append)})
    asyncio.run(bunny_mirror.bunny_mirror_task(context))
    assert len(sent) == 1 and "no files" in sent[0]
