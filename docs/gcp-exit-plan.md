# Moving off GCP

**Status 2026-12-29:** everything is off GCP and torn down except the project itself. App
Engine is disabled; the build triggers, secrets and buckets are deleted; restic on Bunny
passed a restore test and a full `check --read-data`. The project is to be deleted too,
which ends the Drive login, so the reMarkable Drive sync is switched off until it has a
new one, or Dropbox, which is what replaced it (`util/dropbox.py`). The boxes below are the record of how it went.

Still to do:
- [ ] Deploy the change that switches the Drive sync off, **then** delete the project.
      Google keeps a deleted project recoverable for 30 days
- [ ] **[Jim]** Remove the Google leftovers on jim-server: `restic.env.google`, `rclone.conf`
      and any key file in `/etc/homebackup`, `~/homebackup-to-bunny.sh`, and the gcloud login
- [ ] **[Jim]** Check nothing on the laptop still uses the `jims-laptop` service account keys
- [ ] **[Jim]** Replace the Bunny purge key before **2027-03-24**, or site deploys fail at the purge
- [ ] Choose what replaces the Drive sync for kept papers and annotated exports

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
| GCS `jimmy-diary-eu` (private backups) | None: the diary bot is retired, its entries stay in `~/data/diary` | nothing |
| GCS `homelab-restic-e9f5da` (restic repo, ~38 GB, Standard, us-central1) | Bunny private zone with S3 (no pull zone): see phase 4b | `homebackup-tier1` on jim-server (not in this repo) |
| GCS `*.appspot.com`, `staging.*.appspot.com`, `*-cloudbuild-logs` | Deleted with App Engine / Cloud Build | nothing after phases 2–3 |

**What stays on Google:** nothing (decided 2026-12-29). The plan had been to keep the project
for the `home-server-drive` OAuth client, which the reMarkable Drive sync logged in with.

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
- [x] **[Jim]** After the next nightly run, check that the file is in the latest snapshot
- [x] **[Jim]** Save a copy of the encrypted file in the password manager too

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

- [x] Actions is enabled, and a runner was already set up: `~/docker/forgejo-runner` on
      jim-server, runner 13 with its own Docker-in-Docker, so jobs can't reach the host's
      Docker. Labels `docker` and `ubuntu-latest` (found 2026-12-24)
- Only Jim pushes here. Don't approve runs for fork PRs: they would run outside code on
  the home server
- [x] **[Claude]** `.forgejo/workflows/pr.yml`, two jobs: `website` (install, lint, build;
      replaces `pull_requests.yml`) and `python` (`uv sync`, `pytest`, with `age` installed)
- [x] Open a test PR and see the checks run in Forgejo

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
- [x] **[Jim]** Turn on **Force SSL** on the pull zone hostnames, once they have certificates
- [x] **[Jim]** Edge rule **Override Browser Cache Time** of 1 year for file extensions `js`
      and `css` (all have a content hash in their name)
- [x] **[Jim]** Pull zone's general browser cache time: 3 minutes (the default was 30 days,
      `index.html` included, and a purge never reaches a visitor's browser)
- [x] Forgejo repo Actions secrets: `BUNNY_SITE_STORAGE_PASSWORD` and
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
- [x] **[Claude]** `.forgejo/workflows/deploy-site.yml`:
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
- [x] **[Jim]** After a week: in App Engine Settings, **disable the application**. App
      Engine apps can't be deleted without deleting the project. Then delete old versions
      and the custom domain mapping
- [x] **[Claude]** Delete `website/app.yaml` and `website/infrastructure/`. Update the deploy
      sections of `website/CLAUDE.md` and the root `CLAUDE.md` (the "Builds" section)

## Phase 4: buckets → Bunny

Bunny setup:
- [x] **[Jim]** Storage zone `jimbarrett-public` with a pull zone. Public URLs use a hostname
      we own, **`files.jimbarrett.dev`**, so they never change again, even if storage
      moves later. Layout: `tapestry/…`, `memes/…`
- [x] **[Jim]** In Cloudflare, add a `files` CNAME to `jimbarrett-public.b-cdn.net`,
      **DNS only**. Then add the hostname to the pull zone, issue its certificate and turn
      on Force SSL
- [x] **[Jim]** That pull zone's caching: edge and browser cache times both 5 minutes.
      `index.json` is overwritten in place daily, and panels on redraws. A short cache time
      means the server needs no purge key
- [x] **[Jim]** Edge rule **Set Response Header** `Access-Control-Allow-Origin: *` on trigger
      path `*/tapestry/*`. Not just `https://jimbarrett.dev`: that would break the page on
      `www` and on the dev server. The files are public anyway
- [x] **[Jim]** Add the storage password to the secrets file as `BUNNY_PUBLIC_STORAGE_PASSWORD`

Code:
- [x] **[Claude]** `util/bunny_storage.py`: a small client for the HTTP storage API (not the
      S3 API, which is still in preview)
- [x] **[Claude]** Port `tapestry/storage.py` (same layout and names, which are the site's
      contract) and `memes/storage.py`, and point the site at `files.jimbarrett.dev`
- [x] **[Claude]** Remove the diary bot. `main.py` had stopped starting it, and its last entry
      is from April 2026. The two entry files are in `~/data/diary`, in the nightly backup
- [x] **[Claude]** One-off `tapestry/copy_from_gcs.py`. It never replaces a file already on
      Bunny and merges the manifests, so it can be run again at any time

Cutover (the merge deploys the site at once, the bots only with `deploy/deploy.sh`):
- [x] Run the copy script **before** merging, and check the tapestry page against Bunny
- [x] **[Jim]** Merge, away from 09:00–10:00 when the tapestry and meme jobs run, then run
      `deploy/deploy.sh` right away
- [x] Run the copy script again to catch anything written to GCS in between
- [x] Check the next day: the tapestry page shows the new panel
- [x] **[Claude]** Back up the public zone: `util/bunny_mirror.py` copies new files to
      `~/data/bunny_mirror` at 03:00, run by the bots, and the nightly restic job picks
      them up from there
- [x] **[Jim]** Once a night has shown that working, set `GCS_MIRROR_BUCKETS=()` in
      `/etc/homebackup/config.env`. This must happen before phase 5 deletes the buckets,
      or the nightly job will report failures
- [x] Before phase 5 deletes `jimmy-diary-eu`, check it holds nothing that isn't in
      `~/data/diary`

## Phase 4b: restic backups off GCS

`homebackup-tier1` (`/usr/local/sbin/homebackup-tier1`, nightly) backs jim-server up
with restic to `gs://homelab-restic-e9f5da`: about 38 GB, Standard class, us-central1.
That's the server's offsite backup, so it's the step to get most right. It lives outside
this repo, so it's all **[Jim]** (or Claude with sudo, on request).

- [x] Destination: **Bunny**, through its S3 API (decided 2026-12-24). It is in public
      preview, but documents every operation restic uses, and it avoids another provider.
      About $0.76/month for 38 GB in two regions, within the $1 account minimum
- [x] **[Jim]** Storage zone `jimbarrett-backups`: **S3 Compatibility on** (it can't be added
      later), Standard, main region Frankfurt, replicated to Stockholm. No pull zone. The
      second region matters: Bunny only promises its high durability with one, and a
      region can't be removed once added
- [x] Trial (passed 2026-12-24) with a throwaway repo and password: init, backup, a second backup, `forget
      --prune`, `check --read-data`, restore and compare. Only then switch
- [x] **[Jim]** Make sure the restic repo password (`/etc/homebackup/restic.env`) is in the
      password manager. Without it the backup can't be restored
- [x] **[Jim]** `sudo ~/homebackup-to-bunny.sh copy`, then `verify`, then `switch` (on
      jim-server; `undo` goes back). It copies the whole history and keeps the password
- [x] **[Jim]** `sudo systemctl start homebackup-tier1`, then `verify` again (done 2026-12-24:
      35.9 GiB and 12 snapshots on Bunny, nightly job succeeds)
- [x] **[Jim]** Keep the GCS repo read-only for the retention period, then delete it

## Phase 5: GCP teardown

After phases 1–4 have run cleanly for about two weeks:

- [x] **[Claude]** Remove `google-cloud-secret-manager` and `google-cloud-storage` from
      `pyproject.toml`, and delete `gcp_util/secrets.py` and the exporter. Move
      `gcp_util/drive.py` somewhere more fitting (e.g. `util/drive.py`)
      if `gcp_util/` would only hold that file
- [x] **[Claude]** Check that nothing imports `google.cloud` any more
- [x] **[Jim]** Delete the Cloud Build triggers and the GitHub connection. Stop mirroring
      to GitHub if nothing else needs it
- [x] **[Jim]** Delete the tapestry, trmnl, diary, restic, appspot and cloudbuild-logs buckets
- [x] **[Jim]** Delete the secrets in Secret Manager
- [ ] **[Jim]** Remove the GCP service-account key / ADC from jim-server, and delete the key in IAM
- [ ] **[Jim]** Disable every API except the **Google Drive API**, then unlink the billing
      account. Keep the project, the OAuth consent screen ("In production") and the
      `home-server-drive` client
- [ ] **[Claude]** Devlog entry, update `deploy/README.md`, the root `CLAUDE.md` table and
      the memory note

## Decisions still open

- Whether to keep `/mnt/storage/data/gb_agent` (5.1 GB, experiment retired) in the restic
  backup. It is in it today: `TIER1_PATHS` has `/mnt/storage/data`, with no exclude for it

Settled 2026-12-20: plain age instead of sops (dnf-packaged).
Settled 2026-12-24: restic backups go to Bunny over S3; secrets file kept out of the repo (public mirror); DNS stays on Cloudflare; website moves first.
Settled 2026-12-12: `files.jimbarrett.dev`; Python
tests in CI; storage region by proximity (no price difference).
