# Moving off GCP

Working plan for the `gcp-exit` branch. Tick boxes as we go. **[Jim]** marks console or
server work that only Jim can do. **[Claude]** marks code changes on this branch.

## Where we're going

| Today (GCP) | Target | Used by |
|---|---|---|
| Secret Manager, ~20 secrets | **sops + age**: `secrets.enc.yaml` committed, age key in the password manager | `gcp_util/secrets.py`, `gcp_util/drive.py` |
| Cloud Build (on the GitHub mirror) | **Forgejo Actions**, runner on jim-server | `website/infrastructure/*.yml` |
| App Engine | **Bunny** storage zone + pull zone | `website/` |
| GCS `personal-website-318015-tapestry` (public, CORS) | Bunny public zone | `tapestry/storage.py`, site's tapestry page |
| GCS `personal-website-318015-trmnl` (public) | Bunny public zone | `memes/storage.py` |
| GCS `jimmy-diary-eu` (private backups) | Bunny private zone (no pull zone) | `diary/storage.py` |
| GCS `personal-website-318015-gb-agent` (public, retired) | Download and delete, or keep | nothing |

**What stays on Google:** the GCP project `personal-website-318015` itself, which holds
the `home-server-drive` OAuth client for the Drive API. If the project is deleted, the
Drive refresh token stops working and the reMarkable pipeline breaks. The end state is
that project with billing unlinked and only the Drive API enabled.

**Order:** secrets first (everything else reads credentials through them), then CI, the
site, the buckets, and finally teardown. Each phase can be shipped and left running on
its own. Nothing on GCP is deleted until phase 5.

---

## Phase 0: inventory and accounts

- [ ] **[Jim]** GCP console audit. Note anything not covered by the table above:
  - [ ] Where jimbarrett.dev's DNS is hosted (registrar? Cloud DNS?) and every record in it,
        especially `triage.home.jimbarrett.dev`
  - [ ] How Caddy gets the certificate for `triage.home.jimbarrett.dev`. A tailnet-only host
        usually means an ACME **DNS challenge**, which ties Caddy to the DNS provider. If so,
        moving DNS in phase 3 means switching Caddy's DNS plugin and API token at the same time
  - [ ] App Engine custom domain mappings and managed certificates
  - [ ] Cloud Build triggers and the GitHub connection
  - [ ] Storage buckets (expect the four above)
  - [ ] Any Cloud Scheduler jobs, Functions, Cloud Run services or Pub/Sub topics
  - [ ] Service accounts, and which key jim-server authenticates with
        (`GOOGLE_APPLICATION_CREDENTIALS` or gcloud ADC)
- [ ] **[Jim]** Create a Bunny account. The 14-day trial needs no card. Add credit
      before it ends. Billing is a $1/month minimum, which the site and buckets
      won't exceed.

## Phase 1: secrets → sops + age

Setup:
- [ ] **[Jim]** Install `age` and `sops` on the laptop and on jim-server (`dnf install age`;
      sops from dnf if packaged, or the release binary from getsops/sops)
- [ ] **[Jim]** `age-keygen -o ~/.config/sops/age/keys.txt` on the laptop. Save the whole
      file in the password manager. Copy it to the same path on jim-server, mode 600,
      owned by `jim` (the bots run as `jim`, so sops finds it there with no config)
- [ ] **[Jim]** Decide where the encrypted file lives. Committing it is the plan. If the
      GitHub mirror is public, the ciphertext becomes public too. That's safe with age,
      but if you'd rather not, keep the file under `JIMBARRETT_DATA_DIR` instead

Code:
- [ ] **[Claude]** `.sops.yaml` at the repo root: a creation rule for `secrets.enc.yaml`
      with Jim's age public key as recipient
- [ ] **[Claude]** One-off exporter `gcp_util/export_secrets.py`:
  - Lists every secret in the project and fetches the **version the code reads**.
    `TELEGRAM_USER_ID`, `TELEGRAM_BOT_RESPONSE_TOKEN` and `OPENROUTER_KEY` are pinned to
    version 1, not `latest`, and the script flags any secret where the two differ
  - Pipes plaintext YAML straight into `sops --encrypt`, so it never touches disk
  - Covers `DRIVE_OAUTH_TOKEN` (a JSON string) and the per-player
    `TRMNL_CHESS_WEBHOOK_URL_<USER>` secrets
- [ ] **[Claude]** New `util/secrets.py`:
  - Runs `sops -d` once per process (cached) and looks secrets up by name
  - Path comes from `JIMBARRETT_SECRETS_FILE`; by default it's the repo-root `secrets.enc.yaml`
  - A missing name raises `SecretNotFound(KeyError)`
  - The existing getters (`get_swedish_bot_key()` and so on) keep their names, so calling
    code changes only in its import line
- [ ] **[Claude]** Point every `from gcp_util.secrets import …` at `util.secrets`
      (about 25 call sites)
- [ ] **[Claude]** Replace `google.api_core.exceptions.NotFound` with `SecretNotFound` in
      `chess_panel/trmnl.py` and `fitness/trmnl.py`
- [ ] **[Claude]** `gcp_util/drive.py`: read the token from `util.secrets`, and rewrite the
      renewal steps in its docstring to "`sops secrets.enc.yaml`, replace `DRIVE_OAUTH_TOKEN`"
- [ ] **[Claude]** Tests. Lookup and missing-name behaviour use a stubbed decrypt. One
      round-trip test generates a throwaway age key and is skipped if `sops`/`age` aren't
      installed

Cutover:
- [ ] **[Jim]** Run the exporter (it needs the current GCP credentials) and commit `secrets.enc.yaml`
- [ ] **[Jim]** Merge, update the deploy clone, `sudo systemctl restart telegram-bot triage-backend`,
      and watch `journalctl -u telegram-bot -f` through one round of every scheduled job
- [ ] Leave Secret Manager untouched until phase 5 as the fallback

From now on, add a secret with `sops secrets.enc.yaml` (edit, save, commit), then redeploy.

## Phase 2: CI on jim-server (Forgejo Actions)

- [ ] **[Jim]** Make sure Actions is enabled on the Forgejo instance and on this repo
      (repo Settings → Units → Actions)
- [ ] **[Jim]** Install `forgejo-runner` on jim-server:
  - Run it as its **own user** (not `jim`) under systemd, with the podman socket as the
    container backend. Jobs run in containers, never on the host
  - Register it **at repo level** with a label like `docker:docker://node:24`
  - Only Jim pushes here. Don't enable runs for fork PRs: they would run outside code
    on the home server
- [ ] **[Claude]** `.forgejo/workflows/pr.yml`: `npm ci`, `npm run lint`, `npm run build` in
      `website/` (replaces `pull_requests.yml`). Optionally add `uv run pytest` for the
      Python side, which has no CI today
- [ ] **[Jim]** Open a test PR and see the checks run in Forgejo

The deploy workflow comes in phase 3, because it deploys to Bunny rather than App Engine.

## Phase 3: website → Bunny

Bunny setup:
- [ ] **[Jim]** Storage zone `jimbarrett-site`: Standard (HDD), primary region Stockholm or
      Frankfurt, no replication to start
- [ ] **[Jim]** In the zone's Settings → Error handling, set **404 File path** `/index.html`
      and tick **Rewrite 404 to 200**. That's the SPA fallback `app.yaml` does today.
      Paths with a file extension still 404 properly
- [ ] **[Jim]** Pull zone with that storage zone as origin. Note its ID and the
      `*.b-cdn.net` hostname
- [ ] **[Jim]** Create a **scoped API key** limited to this pull zone with `PullZone.Purge`,
      for CI cache purges. Don't put the account-wide key in CI
- [ ] **[Jim]** Forgejo repo Actions secrets: `BUNNY_SITE_STORAGE_PASSWORD` and
      `BUNNY_PURGE_KEY`. Variables: `BUNNY_SITE_ZONE`, `BUNNY_SITE_PULLZONE_ID`

Code:
- [ ] **[Claude]** `website/build-scripts/deploy-bunny.mjs`:
  - PUTs every file in `dist/website/browser/` to the storage zone with the `AccessKey`
    header, then `POST https://api.bunny.net/pullzone/{id}/purgeCache`
  - **Doesn't delete old files.** Hashed bundles from the previous build stay, so a
    visitor still holding the old `index.html` can load its lazy chunks. Prune stale
    bundles every so often by hand, or later in the script
- [ ] **[Claude]** `.forgejo/workflows/deploy-site.yml`:
  - Runs on push to `main` with `paths:` `website/**`, `advent_of_code/**`,
    `project_euler/**`. The puzzles filter now lives in the repo instead of the GCP console
  - Steps: `npm ci`, `npm run build`, deploy script
- [ ] **[Jim]** Merge, then check the site on the `b-cdn.net` hostname. App Engine is still
      live. Check: home, a hard refresh on a deep link (`/blog/<post>`), the puzzles page,
      the tapestry page (still on GCS at this point), a missing `.js` returns 404

DNS cutover:
- [ ] **[Jim]** Choose how to serve the apex `jimbarrett.dev`. Bunny pull zones can't be
      reached by A record, and a CNAME can't sit at the apex. Options:
  - (a) Move DNS to **Bunny DNS**: free (beyond the $1 account minimum), flattens the
    apex CNAME, and issues wildcard certificates. Recreate every record first, including
    `triage.home`. If Caddy uses a DNS challenge, switch it to the Bunny DNS plugin
    (phase 0 note)
  - (b) Keep the current DNS host if it supports ALIAS/ANAME or CNAME flattening at the apex
  - (c) Serve `www.jimbarrett.dev` with a CNAME, and redirect the apex to it at the DNS host
- [ ] **[Jim]** Lower the DNS TTLs a day ahead
- [ ] **[Jim]** Add `jimbarrett.dev` (and `www`) as pull zone hostnames, switch DNS, then
      **Enable → Free Let's Encrypt certificate** on each hostname once the record resolves.
      Check CAA records allow `letsencrypt.org`
- [ ] **[Jim]** After a week: in App Engine Settings, **disable the application**. App
      Engine apps can't be deleted without deleting the project. Then delete old versions
      and the custom domain mapping
- [ ] **[Claude]** Delete `website/app.yaml` and `website/infrastructure/`. Update the deploy
      sections of `website/CLAUDE.md` and the root `CLAUDE.md` (the "Builds" section)

## Phase 4: buckets → Bunny

Bunny setup:
- [ ] **[Jim]** Storage zone `jimbarrett-public` with pull zone hostname
      **`files.jimbarrett.dev`** (or similar). A hostname we own means public URLs never
      change again, even if storage moves later. Layout: `tapestry/…`, `memes/…`
- [ ] **[Jim]** Edge rules on that pull zone:
  - **Set Response Header** `Access-Control-Allow-Origin: https://jimbarrett.dev` on
    trigger path `*/tapestry/*`. Bunny has no CORS toggle; this replaces the GCS CORS rule
  - **Override Cache Time** of about 300 s on `*/tapestry/*.json`. `index.json` is
    overwritten in place daily, and panels on redraws. A short cache time means the
    server needs no purge key. Memes are named by date, so they need no rule
- [ ] **[Jim]** Storage zone `jimbarrett-diary`: private, **no pull zone**
- [ ] **[Jim]** Add both zones' storage passwords to `secrets.enc.yaml`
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

## Phase 5: GCP teardown

After phases 1–4 have run cleanly for about two weeks:

- [ ] **[Claude]** Remove `google-cloud-secret-manager` and `google-cloud-storage` from
      `pyproject.toml`, and delete `gcp_util/secrets.py` and the exporter. Move
      `gcp_util/drive.py` somewhere more fitting (e.g. `util/drive.py`)
      if `gcp_util/` would only hold that file
- [ ] **[Claude]** Check that nothing imports `google.cloud` any more
- [ ] **[Jim]** Delete the Cloud Build triggers and the GitHub connection. Stop mirroring
      to GitHub if nothing else needs it
- [ ] **[Jim]** Delete the tapestry, trmnl and diary buckets. Decide about the gb-agent
      bucket (`gsutil -m cp -r` it to `/mnt/storage/data/gb_agent` first if you want it)
- [ ] **[Jim]** Delete the secrets in Secret Manager
- [ ] **[Jim]** Remove the GCP service-account key / ADC from jim-server, and delete the key in IAM
- [ ] **[Jim]** Disable every API except the **Google Drive API**, then unlink the billing
      account. Keep the project, the OAuth consent screen ("In production") and the
      `home-server-drive` client
- [ ] **[Claude]** Devlog entry, update `deploy/README.md`, the root `CLAUDE.md` table and
      the memory note

## Decisions still open

- Commit `secrets.enc.yaml` to the repo, or keep it under the data dir (phase 1)
- Storage region: Stockholm vs Frankfurt (phases 3–4)
- DNS: Bunny DNS, current host with ALIAS, or www + apex redirect (phase 3). Depends on
  how Caddy gets its certificate
- Public files hostname: `files.jimbarrett.dev`? (phase 4)
- gb-agent bucket: archive and delete, or keep (phase 5)
- Python tests in the new CI (phase 2)
