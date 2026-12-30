"""Tests for util.secrets: lookup over a stubbed decrypt, plus real age round trips."""

import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from util import secrets

needs_age = pytest.mark.skipif(
    not (shutil.which("age") and shutil.which("age-keygen")), reason="needs age installed (dnf install age)"
)


@pytest.fixture(autouse=True)
def _fresh_cache():
    secrets._all_secrets.cache_clear()
    yield
    secrets._all_secrets.cache_clear()


@pytest.fixture
def fake_decrypt(monkeypatch):
    """Make decryption return the given YAML, counting calls."""
    calls = []

    def install(plaintext):
        def decrypt(path):
            calls.append(path)
            return plaintext

        monkeypatch.setattr(secrets, "decrypt", decrypt)
        return calls

    return install


def test_looks_up_by_name(fake_decrypt):
    fake_decrypt("OPENROUTER_KEY: sk-123\n")
    assert secrets.get_openrouter_api_key() == "sk-123"


def test_decrypts_once_per_process(fake_decrypt):
    calls = fake_decrypt("A: '1'\nB: '2'\n")
    assert secrets.get_secret("A") == "1"
    assert secrets.get_secret("B") == "2"
    assert len(calls) == 1


def test_missing_name_raises_secret_not_found(fake_decrypt):
    fake_decrypt("A: '1'\n")
    with pytest.raises(secrets.SecretNotFound):
        secrets.get_trmnl_chess_webhook_url("nobody")
    # Still a KeyError, for any caller that catches that.
    assert issubclass(secrets.SecretNotFound, KeyError)


def test_values_come_back_as_strings(fake_decrypt):
    # Unquoted, YAML reads these as ints; callers expect Secret Manager's strings.
    fake_decrypt("TELEGRAM_USER_ID: 12345\nZOTERO_USER_ID: 678\n")
    assert secrets.get_zotero_user_id() == "678"
    assert secrets.get_telegram_user_id() == 12345


def test_typed_getters(fake_decrypt):
    fake_decrypt(
        "PHOTOS_ALLOWED_USER_IDS: 1, 2,3,\n"
        "JIMMY_PHOTO_EMAIL_PASSWORD: abcd efgh ijkl mnop\n"
        "DROPBOX_OAUTH_TOKEN: '{\"refresh_token\": \"r\"}'\n"
    )
    assert secrets.get_photos_allowed_user_ids() == [1, 2, 3]
    assert secrets.get_photo_email_password() == "abcdefghijklmnop"
    assert secrets.get_dropbox_oauth_token() == {"refresh_token": "r"}
    assert secrets.get_dnd_allowed_chat_ids() == []  # unset means none allowed


def test_invalid_yaml(fake_decrypt):
    fake_decrypt("A: [unclosed\n")
    with pytest.raises(secrets.SecretsUnavailable, match="not valid YAML"):
        secrets.get_secret("A")


def test_not_a_mapping(fake_decrypt):
    fake_decrypt("- just\n- a list\n")
    with pytest.raises(secrets.SecretsUnavailable, match="not a mapping"):
        secrets.get_secret("A")


def test_missing_file(tmp_path, monkeypatch):
    monkeypatch.setenv("JIMBARRETT_SECRETS_FILE", str(tmp_path / "nope.age"))
    with pytest.raises(secrets.SecretsUnavailable, match="no secrets file"):
        secrets.get_secret("A")


def test_missing_key(tmp_path, monkeypatch):
    path = tmp_path / "secrets.yaml.age"
    path.write_text("ciphertext")
    monkeypatch.setenv("JIMBARRETT_SECRETS_FILE", str(path))
    monkeypatch.setenv("JIMBARRETT_AGE_KEY", str(tmp_path / "no-key.txt"))
    with pytest.raises(secrets.SecretsUnavailable, match="no age key"):
        secrets.get_secret("A")


def test_default_paths(monkeypatch):
    monkeypatch.delenv("JIMBARRETT_SECRETS_FILE", raising=False)
    monkeypatch.delenv("JIMBARRETT_AGE_KEY", raising=False)
    monkeypatch.delenv("JIMBARRETT_DATA_DIR", raising=False)
    assert secrets.secrets_file() == Path.home() / "data" / "secrets.yaml.age"
    monkeypatch.setenv("JIMBARRETT_DATA_DIR", "/somewhere/data")
    assert secrets.secrets_file() == Path("/somewhere/data/secrets.yaml.age")
    assert secrets.key_file().parts[-3:] == (".config", "age", "keys.txt")


@pytest.fixture
def age_setup(tmp_path, monkeypatch):
    """A throwaway key pair, recipients file and empty secrets path."""
    key = tmp_path / "keys.txt"
    subprocess.run(["age-keygen", "-o", str(key)], check=True, capture_output=True)
    recipients = tmp_path / "recipients"
    recipients.write_text(
        subprocess.run(["age-keygen", "-y", str(key)], check=True, capture_output=True, text=True).stdout
    )
    path = tmp_path / "secrets.yaml.age"
    monkeypatch.setenv("JIMBARRETT_AGE_KEY", str(key))
    monkeypatch.setenv("JIMBARRETT_SECRETS_FILE", str(path))
    monkeypatch.setattr(secrets, "RECIPIENTS_FILE", recipients)
    return path


@needs_age
def test_round_trip_through_real_age(age_setup):
    secrets.encrypt('TELEGRAM_USER_ID: "12345"\nDROPBOX_OAUTH_TOKEN: \'{"refresh_token": "r"}\'\n', age_setup)
    ciphertext = age_setup.read_text()
    assert ciphertext.startswith("-----BEGIN AGE ENCRYPTED FILE-----")
    assert "12345" not in ciphertext

    assert secrets.get_telegram_user_id() == 12345
    assert secrets.get_dropbox_oauth_token() == {"refresh_token": "r"}


def _editor(tmp_path, script: str) -> str:
    """An $EDITOR that runs a Python snippet with the file path as ``p``."""
    editor = tmp_path / "editor.py"
    editor.write_text(f"import sys, pathlib\np = pathlib.Path(sys.argv[1])\n{script}\n")
    return f"{sys.executable} {editor}"


@needs_age
def test_edit_re_encrypts(age_setup, tmp_path, monkeypatch):
    secrets.encrypt("A: '1'\n", age_setup)
    seen = tmp_path / "seen-path"
    monkeypatch.setenv(
        "EDITOR", _editor(tmp_path, f"pathlib.Path({str(seen)!r}).write_text(str(p))\np.write_text(p.read_text() + 'B: two\\n')")
    )
    monkeypatch.delenv("VISUAL", raising=False)

    assert secrets.edit() is True
    assert secrets.parse(secrets.decrypt(age_setup)) == {"A": "1", "B": "two"}
    # The plaintext was in RAM, and is gone afterwards.
    plaintext_path = seen.read_text()
    assert plaintext_path.startswith("/dev/shm/")
    assert not Path(plaintext_path).exists()


@needs_age
def test_edit_without_changes_leaves_file_alone(age_setup, tmp_path, monkeypatch):
    secrets.encrypt("A: '1'\n", age_setup)
    before = age_setup.read_text()
    monkeypatch.setenv("EDITOR", _editor(tmp_path, "pass"))
    monkeypatch.delenv("VISUAL", raising=False)

    assert secrets.edit() is False
    assert age_setup.read_text() == before


@needs_age
def test_edit_rejects_broken_yaml(age_setup, tmp_path, monkeypatch):
    secrets.encrypt("A: '1'\n", age_setup)
    before = age_setup.read_text()
    monkeypatch.setenv("EDITOR", _editor(tmp_path, "p.write_text('- not\\n- a mapping\\n')"))
    monkeypatch.delenv("VISUAL", raising=False)

    with pytest.raises(secrets.SecretsUnavailable):
        secrets.edit()
    assert age_setup.read_text() == before


@pytest.mark.parametrize("before", ["# keep me\nA: 007\n", "# keep me\nNEW: 'old'\nA: 007\n"])
def test_set_secret_adds_or_replaces(fake_decrypt, monkeypatch, tmp_path, before):
    fake_decrypt(before)
    written = []
    monkeypatch.setattr(secrets, "encrypt", lambda text, path: written.append(text))
    secrets.set_secret("NEW", '{"key": "it\'s"}', tmp_path / "s")
    [text] = written
    assert text.startswith("# keep me\nA: 007\n")
    assert secrets.parse(text) == {**secrets.parse("A: 007"), "NEW": '{"key": "it\'s"}'}


def test_set_secret_refuses_to_replace_a_multi_line_value(fake_decrypt, monkeypatch, tmp_path):
    fake_decrypt("A: '1'\nNEW: |\n  one\n  two\n")
    monkeypatch.setattr(secrets, "encrypt", lambda text, path: pytest.fail("wrote the file"))
    with pytest.raises(secrets.SecretsUnavailable):
        secrets.set_secret("NEW", "x", tmp_path / "s")
