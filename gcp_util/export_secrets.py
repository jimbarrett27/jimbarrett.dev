"""One-off: copy every Secret Manager secret into the age-encrypted secrets file.

    uv run python -m gcp_util.export_secrets            # writes secrets.yaml.age
    uv run python -m gcp_util.export_secrets --dry-run  # names and versions only

Needs the current GCP credentials, ``age``, and the public key in ``.age-recipients``.
It fetches the version the code actually reads: ``latest``, except for the few
secrets that were pinned to a version. For those it also reads ``latest`` and says if
the two differ, so a newer value that was never picked up is noticed, not copied
over silently.

The plaintext goes to ``age`` on stdin and is never written to disk. Delete this
script in phase 5 of the GCP exit, with the rest of ``gcp_util.secrets``.
"""

import argparse
import sys

import yaml
from google.cloud import secretmanager

from util.secrets import SecretsUnavailable, encrypt, secrets_file

PROJECT_ID = "personal-website-318015"

# What gcp_util.secrets reads at a fixed version instead of "latest".
PINNED_VERSIONS = {
    "TELEGRAM_USER_ID": "1",
    "TELEGRAM_BOT_RESPONSE_TOKEN": "1",
    "OPENROUTER_KEY": "1",
}


def _access(client, name: str, version: str) -> str:
    path = client.secret_version_path(PROJECT_ID, name, version)
    return client.access_secret_version(request={"name": path}).payload.data.decode("UTF-8")


def fetch_all(client) -> tuple[dict[str, str], list[str]]:
    """Every secret's value, and a list of warnings to show before encrypting."""
    values: dict[str, str] = {}
    warnings: list[str] = []
    for secret in client.list_secrets(request={"parent": f"projects/{PROJECT_ID}"}):
        name = secret.name.rsplit("/", 1)[-1]
        version = PINNED_VERSIONS.get(name, "latest")
        try:
            values[name] = _access(client, name, version)
        except Exception as e:  # a disabled or destroyed version
            warnings.append(f"{name}: could not read version {version} ({e.__class__.__name__}); skipped")
            continue
        if version != "latest":
            try:
                if _access(client, name, "latest") != values[name]:
                    warnings.append(
                        f"{name}: version {version} (what the code reads, exported) differs from latest"
                    )
            except Exception:
                pass
        print(f"  {name} @ {version}", file=sys.stderr)
    return dict(sorted(values.items())), warnings


def write(values: dict[str, str]) -> None:
    """Encrypt the values with age, straight from memory into the secrets file."""
    # Plain strings, so every value reads back as a string, as Secret Manager gave them.
    plaintext = yaml.safe_dump(values, default_flow_style=False, allow_unicode=True, width=10_000)
    try:
        encrypt(plaintext, secrets_file())
    except SecretsUnavailable as e:
        sys.exit(str(e))
    print(f"wrote {len(values)} secrets to {secrets_file()}", file=sys.stderr)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--dry-run", action="store_true", help="list what would be exported; encrypt nothing")
    parser.add_argument("--force", action="store_true", help="overwrite an existing secrets file")
    args = parser.parse_args()

    if secrets_file().exists() and not (args.dry_run or args.force):
        sys.exit(f"{secrets_file()} already exists; pass --force to overwrite it")

    values, warnings = fetch_all(secretmanager.SecretManagerServiceClient())
    for warning in warnings:
        print(f"WARNING: {warning}", file=sys.stderr)
    if not args.dry_run:
        write(values)


if __name__ == "__main__":
    main()
