"""Credentials, read from the age-encrypted ``secrets.yaml.age``.

The file lives with the rest of the server's runtime data, in ``~/data``, and is backed
up with it. It is **not** committed: this repo has a public mirror. It is encrypted to
the public keys listed in ``.age-recipients``.
Each machine that runs the bots keeps the private key at ``~/.config/age/keys.txt``
(or wherever ``JIMBARRETT_AGE_KEY`` says). The whole file is decrypted once per
process, then secrets are looked up by name.

To add or change a secret::

    uv run python -m util.secrets edit

which decrypts into RAM (``/dev/shm``), opens ``$EDITOR``, and encrypts the result
again. Then ``sudo systemctl restart telegram-bot triage-backend``.

``JIMBARRETT_SECRETS_FILE`` points at a different file. Unset, it is ``secrets.yaml.age``
in ``JIMBARRETT_DATA_DIR``, or in ``~/data`` if that is unset too. Unlike
:func:`util.paths.data_path` it never falls back to the repo root, so every checkout and
shell on the server edits and reads the one file the services use.
"""

import json
import os
import shlex
import subprocess
import sys
import tempfile
from functools import lru_cache
from pathlib import Path

import yaml

from util.paths import REPO_ROOT

RECIPIENTS_FILE = REPO_ROOT / ".age-recipients"


class SecretNotFound(KeyError):
    """The secrets file has no entry by that name."""


class SecretsUnavailable(RuntimeError):
    """The secrets file couldn't be decrypted: missing file, age or key."""


def secrets_file() -> Path:
    configured = os.environ.get("JIMBARRETT_SECRETS_FILE")
    if configured:
        return Path(configured).expanduser()
    data = os.environ.get("JIMBARRETT_DATA_DIR") or "~/data"
    return Path(data).expanduser() / "secrets.yaml.age"


def key_file() -> Path:
    configured = os.environ.get("JIMBARRETT_AGE_KEY")
    return Path(configured).expanduser() if configured else Path.home() / ".config" / "age" / "keys.txt"


def _age(args: list[str], input: str | None = None) -> str:
    try:
        result = subprocess.run(["age", *args], input=input, capture_output=True, text=True, check=False)
    except FileNotFoundError as e:
        raise SecretsUnavailable("age is not installed (dnf install age)") from e
    if result.returncode != 0:
        raise SecretsUnavailable(f"age failed: {result.stderr.strip()}")
    return result.stdout


def parse(plaintext: str) -> dict[str, str]:
    """The decrypted YAML as a name → value mapping, every value a string.

    YAML reads an unquoted ID as an int. Callers expect the string Secret Manager
    gave them and convert it themselves.
    """
    try:
        data = yaml.safe_load(plaintext) or {}
    except yaml.YAMLError as e:
        raise SecretsUnavailable(f"the secrets file is not valid YAML: {e}") from e
    if not isinstance(data, dict):
        raise SecretsUnavailable("the secrets file is not a mapping of names to values")
    return {str(name): str(value) for name, value in data.items()}


def decrypt(path: Path) -> str:
    """The plaintext of an encrypted secrets file."""
    if not path.exists():
        raise SecretsUnavailable(f"no secrets file at {path}")
    key = key_file()
    if not key.exists():
        raise SecretsUnavailable(f"no age key at {key}")
    return _age(["--decrypt", "--identity", str(key), str(path)])


def encrypt(plaintext: str, path: Path, recipients: Path | None = None) -> None:
    """Encrypt to everyone in ``recipients`` and replace ``path`` atomically."""
    recipients = recipients or RECIPIENTS_FILE
    if not recipients.exists():
        raise SecretsUnavailable(f"no recipients file at {recipients}")
    ciphertext = _age(["--encrypt", "--armor", "--recipients-file", str(recipients)], input=plaintext)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(ciphertext)
    tmp.replace(path)


@lru_cache(maxsize=1)
def _all_secrets() -> dict[str, str]:
    return parse(decrypt(secrets_file()))


def get_secret(name: str) -> str:
    """One secret's value. Raises :class:`SecretNotFound` if there's no such entry."""
    try:
        return _all_secrets()[name]
    except KeyError:
        raise SecretNotFound(name) from None


def edit(path: Path | None = None) -> bool:
    """Decrypt into RAM, open ``$EDITOR``, encrypt again. Returns whether it changed.

    The plaintext lives only in a mode-600 file under ``/dev/shm``, deleted
    afterwards. If the edited text isn't a YAML mapping, nothing is written and the
    error is raised, so a typo can't replace the file with something unreadable.
    """
    path = path or secrets_file()
    original = decrypt(path) if path.exists() else ""
    shm = "/dev/shm" if os.path.isdir("/dev/shm") else None
    fd, tmp_name = tempfile.mkstemp(prefix="secrets-", suffix=".yaml", dir=shm)
    tmp = Path(tmp_name)
    try:
        with os.fdopen(fd, "w") as f:
            f.write(original)
        editor = os.environ.get("VISUAL") or os.environ.get("EDITOR") or "vi"
        subprocess.run([*shlex.split(editor), str(tmp)], check=True)
        edited = tmp.read_text()
    finally:
        tmp.unlink(missing_ok=True)
    if edited == original:
        return False
    parse(edited)
    encrypt(edited, path)
    return True


def set_secret(name: str, value: str, path: Path | None = None) -> None:
    """Add or replace one secret, leaving the rest of the file's text as it is.

    Only a value on a single line can be replaced. Anything else raises, and nothing
    is written.
    """
    path = path or secrets_file()
    original = decrypt(path)
    lines = [line for line in original.splitlines() if not line.startswith(f"{name}:")]
    edited = "\n".join([*lines, f"{name}: {json.dumps(value)}"]) + "\n"
    if parse(edited) != {**parse(original), name: value}:
        raise SecretsUnavailable(f"couldn't set {name} cleanly; use `python -m util.secrets edit`")
    encrypt(edited, path)
    _all_secrets.cache_clear()


def _ids(raw: str) -> list[int]:
    return [int(x.strip()) for x in raw.split(",") if x.strip()]


# The named getters below are what the rest of the codebase imports.


def get_swedish_bot_key() -> str:
    return get_secret("TELEGRAM_SWEDISH_BOT_KEY")


def get_dnd_bot_key() -> str:
    return get_secret("TELEGRAM_DND_BOT_KEY")


def get_minecraft_bot_key() -> str:
    return get_secret("TELEGRAM_MINECRAFT_BOT_KEY")


def get_memes_bot_key() -> str:
    return get_secret("TELEGRAM_MEMES_BOT_KEY")


def get_photos_bot_key() -> str:
    return get_secret("TELEGRAM_PHOTOS_BOT_KEY")


def get_voice_notes_bot_key() -> str:
    return get_secret("TELEGRAM_VOICE_NOTES_BOT_KEY")


def get_zotero_api_key() -> str:
    """Zotero API key for the paper-triage Zotero pusher."""
    return get_secret("ZOTERO_API_KEY")


def get_zotero_user_id() -> str:
    """Personal Zotero library (user) ID for the paper-triage pusher."""
    return get_secret("ZOTERO_USER_ID")


def get_photo_email_address() -> str:
    return get_secret("JIMMY_PHOTO_EMAIL_ADDRESS")


def get_photo_email_password() -> str:
    # Stored as Google shows app passwords, in groups of four.
    return get_secret("JIMMY_PHOTO_EMAIL_PASSWORD").replace(" ", "")


def get_dnd_allowed_chat_ids() -> list[int]:
    """Chats the D&D bot answers in. None configured means none allowed."""
    try:
        return _ids(get_secret("DND_ALLOWED_CHAT_IDS"))
    except (SecretNotFound, ValueError):
        return []


def get_photos_allowed_user_ids() -> list[int]:
    return _ids(get_secret("PHOTOS_ALLOWED_USER_IDS"))


def get_telegram_user_id() -> int:
    """Jim's Telegram user ID: the bots only talk to this user."""
    return int(get_secret("TELEGRAM_USER_ID"))


def get_telegram_secret_token() -> str:
    return get_secret("TELEGRAM_BOT_RESPONSE_TOKEN")


# For the TRMNL private plugins, the UUID in the webhook URL is the only credential
# TRMNL checks, so the whole URL is a secret rather than a config value.


def get_trmnl_fitness_webhook_url() -> str:
    return get_secret("TRMNL_FITNESS_WEBHOOK_URL")


def get_trmnl_power_webhook_url() -> str:
    """The cycling power-curve plugin."""
    return get_secret("TRMNL_POWER_WEBHOOK_URL")


def get_trmnl_swedish_webhook_url() -> str:
    """The Swedish word-of-the-day plugin."""
    return get_secret("TRMNL_SWEDISH_WEBHOOK_URL")


def get_trmnl_chess_webhook_url(username: str) -> str:
    """One player's copy of the chess plugin, each on their own TRMNL account.

    One secret per chess.com username: ``TRMNL_CHESS_WEBHOOK_URL_<USERNAME>``.
    """
    return get_secret(f"TRMNL_CHESS_WEBHOOK_URL_{username.upper()}")


def get_readeck_api_token() -> str:
    """API token for the self-hosted Readeck instance (Settings → API tokens)."""
    return get_secret("READECK_API_TOKEN")


def get_intervals_api_key() -> str:
    """API key for intervals.icu (used as the *password*, with username ``API_KEY``)."""
    return get_secret("INTERVALS_ICU_API_KEY")


def get_bunny_public_storage_password() -> str:
    """Storage password of the zone behind files.jimbarrett.dev (read and write)."""
    return get_secret("BUNNY_PUBLIC_STORAGE_PASSWORD")


def get_openrouter_api_key() -> str:
    return get_secret("OPENROUTER_KEY")


def get_dropbox_oauth_token() -> dict:
    """The Dropbox login: ``app_key``, ``app_secret`` and ``refresh_token``.

    Written by ``python -m util.dropbox login``.
    """
    return json.loads(get_secret("DROPBOX_OAUTH_TOKEN"))


def main() -> None:
    if sys.argv[1:] != ["edit"]:
        sys.exit("usage: python -m util.secrets edit")
    changed = edit()
    print(f"{secrets_file()} {'updated; restart the services to pick it up' if changed else 'unchanged'}")


if __name__ == "__main__":
    main()
