"""One-off: copy the tapestry and memes from their old GCS buckets to Bunny.

    uv run python -m tapestry.copy_from_gcs --dry-run
    uv run python -m tapestry.copy_from_gcs

Reads the public buckets over plain HTTPS, so it needs no GCP credentials.

Safe to run again, including after the bots have started writing to Bunny: a file that
is already there is never replaced, and the manifest is merged rather than copied, so
days added on either side are kept. Delete this in phase 5 of the GCP exit.
"""

import argparse
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import quote

import requests

from tapestry.storage import INDEX_FILE
from util.bunny_storage import public_storage

BUCKETS = ("personal-website-318015-tapestry", "personal-website-318015-trmnl")
WORKERS = 8


def list_objects(bucket: str) -> list[str]:
    names, token = [], None
    while True:
        response = requests.get(
            f"https://storage.googleapis.com/storage/v1/b/{bucket}/o",
            params={"fields": "items(name),nextPageToken", **({"pageToken": token} if token else {})},
            timeout=30,
        )
        response.raise_for_status()
        page = response.json()
        names += [item["name"] for item in page.get("items", [])]
        token = page.get("nextPageToken")
        if not token:
            return names


def download(bucket: str, name: str) -> bytes:
    # The API endpoint, not the public URL, which can serve an hour-old cached copy.
    url = f"https://storage.googleapis.com/storage/v1/b/{bucket}/o/{quote(name, safe='')}"
    response = requests.get(url, params={"alt": "media"}, timeout=30)
    response.raise_for_status()
    return response.content


def merge_index(old: dict, new: dict | None) -> dict:
    """The new manifest plus any dates and alternates that only the old one has."""
    if new is None:
        return old
    merged = {**old, **new, "dates": sorted({*old["dates"], *new["dates"]})}
    alternates = {date: list(names) for date, names in old.get("alternates", {}).items()}
    for date, names in new.get("alternates", {}).items():
        have = alternates.setdefault(date, [])
        have += [name for name in names if name not in have]
    if alternates:
        merged["alternates"] = alternates
    return merged


def copy(bucket: str, name: str, dry_run: bool) -> str:
    """Copy one file if it's missing. Returns what happened to it."""
    data = download(bucket, name)
    existing = public_storage().get(name)
    if existing is not None:
        return "already there" if existing == data else "differs, kept Bunny's"
    if not dry_run:
        public_storage().put(name, data)
    return "copied"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--dry-run", action="store_true", help="say what would be copied; write nothing")
    args = parser.parse_args()

    index_bucket = BUCKETS[0]
    files = [(bucket, name) for bucket in BUCKETS for name in list_objects(bucket) if name != INDEX_FILE]
    with ThreadPoolExecutor(WORKERS) as pool:
        results = list(pool.map(lambda f: copy(*f, args.dry_run), files))
    for outcome in sorted(set(results)):
        print(f"{outcome}: {results.count(outcome)}")
    for (_, name), outcome in zip(files, results):
        if outcome.startswith("differs"):
            print(f"  {name}")

    # Last, so the manifest never lists a panel that isn't there yet.
    current = public_storage().get(INDEX_FILE)
    new = None if current is None else json.loads(current)
    merged = merge_index(json.loads(download(index_bucket, INDEX_FILE)), new)
    if merged == new:
        print(f"manifest: already complete, {len(merged['dates'])} days")
    else:
        if not args.dry_run:
            public_storage().put(INDEX_FILE, json.dumps(merged).encode())
        print(f"manifest: {len(merged['dates'])} days")
    if args.dry_run:
        print("dry run: nothing was written")
    return 0


if __name__ == "__main__":
    sys.exit(main())
