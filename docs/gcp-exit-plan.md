# Moving off GCP

Working plan for the `gcp-exit` branch. Tick boxes as we go. **[Jim]** marks console or
server work that only Jim can do. **[Claude]** marks code changes on this branch.

## Where we're going

| Today (GCP) | Target | Used by |
|---|---|---|
| Secret Manager, ~20 secrets | **age**: `~/data/secrets.yaml.age` on jim-server, in the nightly backup; age key in the password manager | `gcp_util/secrets.py`, `gcp_util/drive.py` |
| Cloud Build (on the GitHub mirror) | **Forgejo Actions**, runner on jim-server | `website/infrastructure/*.yml` |
| App Engine | **Bunny** storage zone + pull zone | `website/` |
| GCS `personal-website-318015-tapestry` (public, CORS) | Bunny public zone | `tapestry/storage.py`, site's tapestry page |
| GCS `personal-website-318015-trmnl` (public) | Bunny public zone | `memes/storage.py` |
| GCS `jimmy-diary-eu` (private backups) | Bunny private zone (no pull zone) | `diary/storage.py` |
| GCS `homelab-restic-e9f5da` (restic repo, ~38 GB, Standard, us-central1) | Open: see phase 4b | `homebackup-tier1` on jim-server (not in this repo) |
| GCS `*.appspot.com`, `staging.*.appspot.com`, `*-cloudbuild-logs` | Deleted with App Engine / Cloud Build | nothing after phases 2–3 |

**What stays on Google:** the GCP project `personal-website-318015` itself, which holds
the `home-server-drive` OAuth client for the Drive API. If the project is deleted, the
Drive refresh token stops working and the reMarkable pipeline breaks. The end state is
that project with billing unlinked and only the Drive API enabled.

The gb-agent bucket no longer exists (checked 2026-12-12). Everything it held was a
pruned copy of `/mnt/storage/data/gb_agent`, which is still on disk.

**Order** (revised 2026-12-24): website first, deployed by hand from a checkout, since it
doesn't read anything from the secrets file. Secrets, CI and the site's deploy workflow
follow, then the buckets, and finally teardown. Phase numbers are names, not the order.
Each phase can be shipped and left running on its own. Nothing on GCP is deleted until
phase 5, except the App Engine versions in phase 3.

---

## Phase 0: inventory and accounts

- [ ] **[Jim]** GCP console audit. Note anything not covered by the table above:
  - [x] DNS is on **Cloudflare**, with the apex and `www` proxied through it (checked
        2026-12-24). No DNSSEC DS record and no CAA records. The domain also has MX and
        SPF records for Namecheap email forwarding (`eforward*.registrar-servers.com`)
  - [x] Caddy on jim-server gets its certificates by a **Cloudflare DNS challenge**
        (`acme_dns cloudflare`, custom image `caddy-cloudflare`), for `home.jimbarrett.dev`
        and `*.home.jimbarrett.dev`: every home service, Forgejo included, not just triage
  - [ ] App Engine custom domain mappings and managed certificates
  - [ ] Cloud Build triggers and the GitHub connection
  - [ ] Storage buckets (the seven above as of 2026-12-12)
  - [ ] Any Cloud Scheduler jobs, Functions, Cloud Run services or Pub/Sub topics
  - [ ] Service accounts, and which key jim-server authenticates with
        (`GOOGLE_APPLICATION_CREDENTIALS` or gcloud ADC)
- [x] **[Jim]** Create a Bunny account. The 14-day trial needs no card. Add credit
      before it ends. Billing is a $1/month minimum, which the site and buckets
      won't exceed.

## Phase 1: secrets → age

Plain `age`, not sops (decided 2026-12-20): `age` is in Fedora's repos, so dnf keeps it
updated; sops isn't packaged. What we give up is sops' per-value encryption, so a diff
shows the whole file changed rather than which secret. That's fine for one editor and
~20 secrets.

Setup:
- [ ] **[Jim]** `sudo dnf install age` on the laptop (done on jim-server 2026-12-24)
- [x] **[Jim]** `age-keygen -o ~/.config/age/keys.txt` on the laptop (mode 600). Save the
      whole file in the password manager. Copy it to the same path on jim-server, mode
      600, owned by `jim` (the bots run as `jim`). `JIMBARRETT_AGE_KEY` overrides the path
- [x] **[Jim]** `age-keygen -y ~/.config/age/keys.txt > .age-recipients` in the repo, and
      commit it. It's the public key, one per line: adding a line (a second machine, a
      backup key) and re-saving the secrets encrypts to that key too
- Decided 2026-12-24: the encrypted file is **not** committed, because the GitHub mirror is
  public and a published copy could never be withdrawn. It lives at
  `/home/jim/data/secrets.yaml.age` and is backed up nightly with the rest of `~/data`.
  Recovery needs that file (from restic) and the age key (from the password manager)
- [x] `/home/jim/data` is in the nightly backup: `TIER1_PATHS` has all of `/home/jim`, and
      nothing in `excludes.txt` matches (checked 2026-12-24)
- [ ] **[Jim]** After the next nightly run, check that the file is in the latest snapshot
- [ ] **[Jim]** Save a copy of the encrypted file in the password manager too

Code:
- [x] **[Claude]** One-off exporter `gcp_util/export_secrets.py`:
  - Lists every secret in the project and fetches the **version the code reads**.
    `TELEGRAM_USER_ID`, `TELEGRAM_BOT_RESPONSE_TOKEN` and `OPENROUTER_KEY` are pinned to
    version 1, not `latest`, and the script flags any secret where the two differ
  - Pipes plaintext YAML straight into `age --encrypt`, so it never touches disk
  - Covers `DRIVE_OAUTH_TOKEN` (a JSON string) and the per-player
    `TRMNL_CHESS_WEBHOOK_URL_<USER>` secrets
- [x] **[Claude]** New `util/secrets.py`:
  - Runs `age -d` once per process (cached) and looks secrets up by name
  - Path comes from `JIMBARRETT_SECRETS_FILE`; by default it's
    `secrets.yaml.age` in `JIMBARRETT_DATA_DIR`, or in `~/data` if that is unset
  - A missing name raises `SecretNotFound(KeyError)`
  - The existing getters (`get_swedish_bot_key()` and so on) keep their names, so calling
    code changes only in its import line
  - `uv run python -m util.secrets edit`: decrypts into `/dev/shm`, opens `$EDITOR`,
    checks the result is a YAML mapping, encrypts to `.age-recipients`, deletes the plaintext
- [x] **[Claude]** Point every `from gcp_util.secrets import …` at `util.secrets`
      (about 25 call sites)
- [x] **[Claude]** Replace `google.api_core.exceptions.NotFound` with `SecretNotFound` in
      `chess_panel/trmnl.py` and `fitness/trmnl.py`
- [x] **[Claude]** `gcp_util/drive.py`: read the token from `util.secrets`, and rewrite the
      renewal steps in its docstring for the edit helper
- [x] **[Claude]** Tests. Lookup and error behaviour use a stubbed decrypt. Round trips and
      the edit helper use a throwaway age key, and skip if `age` isn't installed

Cutover:
- [x] **[Jim]** Export the secrets (done 2026-12-24; every secret the bots read is there)
- [ ] **[Jim]** Merge, update the deploy clone, `sudo systemctl restart telegram-bot triage-backend`,
      and watch `journalctl -u telegram-bot -f` through one round of every scheduled job
- [ ] Leave Secret Manager untouched until phase 5 as the fallback

From now on, add or change a secret with `uv run python -m util.secrets edit`, then
`sudo systemctl restart telegram-bot triage-backend`.

## Phase 2: CI on jim-server (Forgejo Actions)

- [ ] **[Jim]** Make sure Actions is enabled on the Forgejo instance and on this repo
      (repo Settings → Units → Actions)
- [ ] **[Jim]** Install `forgejo-runner` on jim-server:
  - Run it as its **own user** (not `jim`) under systemd, with the podman socket as the
    container backend. Jobs run in containers, never on the host
  - Register it **at repo level** with a label like `docker:docker://node:24`
  - Only Jim pushes here. Don't enable runs for fork PRs: they would run outside code
    on the home server
- [ ] **[Claude]** `.forgejo/workflows/pr.yml`, two jobs:
  - `website`: `npm ci`, `npm run lint`, `npm run build` (replaces `pull_requests.yml`)
  - `python`: `uv sync`, `uv run pytest`. The Python side has no CI today. Tests that
    need age or network skip themselves
- [ ] **[Jim]** Open a test PR and see the checks run in Forgejo

The deploy workflow comes in phase 3, because it deploys to Bunny rather than App Engine.

## Phase 3: website → Bunny

Bunny setup:
- [x] **[Jim]** Storage zone `jimbarrett-site`: Standard (HDD), region nearest jim-server
      (the price is the same everywhere), no replication to start
- [x] **[Jim]** In the zone's Settings → Error handling, set **404 File path** `/index.html`
      and tick **Rewrite 404 to 200**. That's the SPA fallback `app.yaml` does today.
      Paths with a file extension still 404 properly
- [x] **[Jim]** Pull zone with that storage zone as origin. Note its ID and the
      `*.b-cdn.net` hostname
- [x] **[Jim]** Create a **scoped API key** limited to this pull zone with `PullZone.Purge`,
      for CI cache purges. Don't put the account-wide key in CI.
      The key **expires around 2027-03-24** (90 days): replace it before then, or deploys
      upload but fail at the purge
- [ ] **[Jim]** Turn on **Force SSL** on the pull zone hostnames, once they have certificates
- [x] **[Jim]** Edge rule **Override Browser Cache Time** of 1 year for file extensions `js`
      and `css` (all have a content hash in their name)
- [x] **[Jim]** Pull zone's general browser cache time: 3 minutes (the default was 30 days,
      `index.html` included, and a purge never reaches a visitor's browser)
- [ ] **[Jim]** For CI, later: Forgejo repo Actions secrets: `BUNNY_SITE_STORAGE_PASSWORD` and
      `BUNNY_PURGE_KEY`. Variables: `BUNNY_SITE_ZONE`,
      `BUNNY_SITE_STORAGE_HOST`, `BUNNY_SITE_PULLZONE_ID`

Code:
- [x] **[Claude]** `website/build-scripts/deploy-bunny.mjs` (first deploy 2026-12-24;
      credentials for hand deploys are in `~/.config/bunny-site.env` on jim-server):
  - PUTs every file in `dist/website/browser/` to the storage zone with the `AccessKey`
    header, then `POST https://api.bunny.net/pullzone/{id}/purgeCache`
  - **Doesn't delete old files.** Hashed bundles from the previous build stay, so a
    visitor still holding the old `index.html` can load its lazy chunks. Prune stale
    bundles every so often by hand, or later in the script
- [ ] **[Claude]** After phase 2, `.forgejo/workflows/deploy-site.yml`:
  - Runs on push to `main` with `paths:` `website/**`, `advent_of_code/**`,
    `project_euler/**`. The puzzles filter now lives in the repo instead of the GCP console
  - Steps: `npm ci`, `npm run build`, deploy script
- [ ] Build and run the deploy script by hand, then check the site on the `b-cdn.net`
      hostname. App Engine is still live. Check: content types and `Cache-Control` headers, home, a hard refresh on a deep link (`/blog/<post>`), the puzzles page,
      the tapestry page (still on GCS at this point), a missing `.js` returns 404

Until the workflow exists, every site change has to be deployed by hand after cutover;
Cloud Build keeps deploying to App Engine only.

Site cutover (**done 2026-12-24**, so App Engine can be disabled from 2026-12-31):
- [x] **[Jim]** Add `jimbarrett.dev` and `www.jimbarrett.dev` as pull zone hostnames
- [x] **[Jim]** Issue their certificates **before** switching, with Bunny's seamless migration
      (a TXT record proves ownership). `.dev` is HTTPS-only, so a gap would be an outage
- [x] **[Jim]** In Cloudflare, replace the apex and `www` records with CNAMEs to the
      `*.b-cdn.net` hostname, **DNS only** (grey cloud). Cloudflare flattens the apex one.
      Keep the old values: putting them back is the rollback

DNS stays on **Cloudflare** (decided 2026-12-24, replacing the earlier choice of Bunny DNS).
Cloudflare flattens the apex CNAME, and staying avoids moving Caddy's DNS challenge and the
email forwarding records. Leave the nameservers and every other record alone.

Afterwards:
- [ ] **[Jim]** After a week: in App Engine Settings, **disable the application**. App
      Engine apps can't be deleted without deleting the project. Then delete old versions
      and the custom domain mapping
- [ ] **[Claude]** Delete `website/app.yaml` and `website/infrastructure/`. Update the deploy
      sections of `website/CLAUDE.md` and the root `CLAUDE.md` (the "Builds" section)

## Phase 4: buckets → Bunny

Bunny setup:
- [ ] **[Jim]** Storage zone `jimbarrett-public` with pull zone hostname
      **`files.jimbarrett.dev`**. A hostname we own means public URLs never
      change again, even if storage moves later. Layout: `tapestry/…`, `memes/…`
- [ ] **[Jim]** In Cloudflare, add a `files` CNAME to that pull zone's `*.b-cdn.net` hostname,
      **DNS only**, then issue its certificate in Bunny
- [ ] **[Jim]** Edge rules on that pull zone:
  - **Set Response Header** `Access-Control-Allow-Origin: https://jimbarrett.dev` on
    trigger path `*/tapestry/*`. Bunny has no CORS toggle; this replaces the GCS CORS rule
  - **Override Cache Time** of about 300 s on `*/tapestry/*.json`. `index.json` is
    overwritten in place daily, and panels on redraws. A short cache time means the
    server needs no purge key. Memes are named by date, so they need no rule
- [ ] **[Jim]** Storage zone `jimbarrett-diary`: private, **no pull zone**
- [ ] **[Jim]** Add both zones' storage passwords to `secrets.yaml.age`
      (`BUNNY_PUBLIC_STORAGE_PASSWORD`, `BUNNY_DIARY_STORAGE_PASSWORD`)

Code:
- [ ] **[Claude]** `util/bunny_storage.py`: a small `requests` client for the HTTP storage
      API (`put`, `get`, `exists`, `delete`, `list`), one instance per zone. Not the S3
      API, which is still in preview
- [ ] **[Claude]** Port `tapestry/storage.py`. The JSON layout and object names stay the
      same, because that layout is the site's contract (see `tapestry.interface.ts`)
- [ ] **[Claude]** Port `memes/storage.py`: `PUBLIC_URL` becomes
      `https://files.jimbarrett.dev/memes/<day>.png`. TRMNL receives the URL with every
      push, so nothing changes on TRMNL's side
- [ ] **[Claude]** Port `diary/storage.py` backups
- [ ] **[Claude]** Delete `tapestry/setup_bucket.py` and `memes/setup_bucket.py`. Zone setup
      is the manual steps above
- [ ] **[Claude]** `website/src/environments/environment*.ts`: `tapestryBucketBase` →
      `https://files.jimbarrett.dev/tapestry`
- [ ] **[Claude]** One-off `tapestry/copy_from_gcs.py` that copies every existing panel,
      alternate and `index.json` across. Diary needs no copy: the next save of each month's
      file re-uploads it, or we upload them all once

Cutover (the bots and the site deploy separately, so the order matters):
- [ ] **[Jim]** Run the copy script. Then merge, away from the time the daily tapestry job
      runs. The site redeploys pointing at Bunny; then update the deploy clone and restart
      the bots right away
- [ ] **[Jim]** Run the copy script again to catch anything written to GCS between the
      merge and the restart
- [ ] **[Jim]** Check the next day: the tapestry page shows the new panel, the TRMNL meme
      renders, and a diary entry shows up in the diary zone
- [ ] **[Jim]** `homebackup-tier1` mirrors the GCS-only buckets into restic
      (`GCS_MIRROR_BUCKETS` in `/etc/homebackup/config.env`, via rclone). Point that at
      the Bunny zones, or drop the tapestry/trmnl ones if they aren't worth backing up

## Phase 4b: restic backups off GCS

`homebackup-tier1` (`/usr/local/sbin/homebackup-tier1`, nightly) backs jim-server up
with restic to `gs://homelab-restic-e9f5da`: about 38 GB, Standard class, us-central1.
That's the server's offsite backup, so it's the step to get most right. It lives outside
this repo, so it's all **[Jim]** (or Claude with sudo, on request).

- [ ] **[Jim]** Choose a destination. restic needs a backend it speaks (S3, SFTP, its own
      REST server, or rclone):
  - Bunny Storage: about $0.38/month for 38 GB. Only reachable from restic through the
    S3 API, which is in public preview and only on new zones
  - Backblaze B2 (S3, GA): about $6/TB/month
  - Hetzner Storage Box (SFTP/restic REST): about €4/month flat for 1 TB
  - It's also worth having the offsite backup somewhere other than where the site lives
- [ ] **[Jim]** Make sure the restic repo password (`/etc/homebackup/restic.env`) is in the
      password manager. Without it the backup can't be restored
- [ ] **[Jim]** `restic init` the new repo, then copy the history across with
      `restic copy --from-repo …`, or just start fresh and keep the GCS repo until its
      retention window has passed
- [ ] **[Jim]** Switch `restic.env` and `rclone.conf`, run the unit by hand, and run
      `restic check` plus a test restore of one file
- [ ] **[Jim]** Keep the GCS repo read-only for the retention period, then delete it

## Phase 5: GCP teardown

After phases 1–4 have run cleanly for about two weeks:

- [ ] **[Claude]** Remove `google-cloud-secret-manager` and `google-cloud-storage` from
      `pyproject.toml`, and delete `gcp_util/secrets.py` and the exporter. Move
      `gcp_util/drive.py` somewhere more fitting (e.g. `util/drive.py`)
      if `gcp_util/` would only hold that file
- [ ] **[Claude]** Check that nothing imports `google.cloud` any more
- [ ] **[Jim]** Delete the Cloud Build triggers and the GitHub connection. Stop mirroring
      to GitHub if nothing else needs it
- [ ] **[Jim]** Delete the tapestry, trmnl, diary, restic, appspot and cloudbuild-logs buckets
- [ ] **[Jim]** Delete the secrets in Secret Manager
- [ ] **[Jim]** Remove the GCP service-account key / ADC from jim-server, and delete the key in IAM
- [ ] **[Jim]** Disable every API except the **Google Drive API**, then unlink the billing
      account. Keep the project, the OAuth consent screen ("In production") and the
      `home-server-drive` client
- [ ] **[Claude]** Devlog entry, update `deploy/README.md`, the root `CLAUDE.md` table and
      the memory note

## Decisions still open

- Restic destination (phase 4b)
- Whether to keep `/mnt/storage/data/gb_agent` (5.1 GB, experiment retired) in the restic
  backup. It is in it today: `TIER1_PATHS` has `/mnt/storage/data`, with no exclude for it

Settled 2026-12-20: plain age instead of sops (dnf-packaged).
Settled 2026-12-24: secrets file kept out of the repo (public mirror); DNS stays on Cloudflare; website moves first.
Settled 2026-12-12: `files.jimbarrett.dev`; Python
tests in CI; storage region by proximity (no price difference).
