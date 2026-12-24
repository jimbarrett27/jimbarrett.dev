// Uploads the built site to a Bunny storage zone, then purges the pull zone's cache.
//
//   node build-scripts/deploy-bunny.mjs            # after `npm run build`
//   node build-scripts/deploy-bunny.mjs --dry-run  # list the files; no network, no credentials
//
// Environment:
//   BUNNY_SITE_ZONE               storage zone name
//   BUNNY_SITE_STORAGE_PASSWORD   that zone's password (its Access page)
//   BUNNY_SITE_STORAGE_HOST       the zone's hostname, from the same page; it depends on the
//                                 zone's region. Default: storage.bunnycdn.com (Frankfurt)
//   BUNNY_SITE_PULLZONE_ID        numeric pull zone ID
//   BUNNY_PURGE_KEY               API key scoped to purging that pull zone
//
// index.html goes up last, once everything it refers to is there, and nothing is uploaded
// after a failure, so a broken deploy leaves the old site working. Old files are never
// deleted: a visitor still on the previous index.html can load its lazy chunks.

import { createHash } from 'node:crypto';
import { readdir, readFile } from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const DIST = fileURLToPath(new URL('../dist/website/browser/', import.meta.url));
const CONCURRENCY = 8;
const ATTEMPTS = 4;
const TIMEOUT_MS = 60_000;

function env(name, fallback) {
  const value = process.env[name] || fallback;
  if (!value) throw new Error(`${name} is not set`);
  return value;
}

/** Fetch, retrying network errors, 429s and 5xxs. Any other failure is final. */
async function request(label, url, options) {
  for (let attempt = 1; ; attempt++) {
    let problem;
    let retry = true;
    try {
      const response = await fetch(url, { ...options, signal: AbortSignal.timeout(TIMEOUT_MS) });
      const body = await response.text();
      if (response.ok) return;
      problem = `HTTP ${response.status} ${body.slice(0, 200)}`;
      retry = response.status === 429 || response.status >= 500;
    } catch (error) {
      problem = error.cause?.message ?? error.message;
    }
    if (!retry || attempt === ATTEMPTS) throw new Error(`${label}: ${problem}`);
    await new Promise((resolve) => setTimeout(resolve, 500 * 2 ** attempt));
  }
}

async function builtFiles() {
  const entries = await readdir(DIST, { recursive: true, withFileTypes: true });
  return entries
    .filter((entry) => entry.isFile())
    .map((entry) => path.relative(DIST, path.join(entry.parentPath, entry.name)))
    .map((file) => file.split(path.sep).join('/'))
    .sort();
}

async function main() {
  const files = await builtFiles();
  if (!files.includes('index.html')) throw new Error(`no index.html in ${DIST}; build first`);
  const rest = files.filter((file) => file !== 'index.html');

  if (process.argv.includes('--dry-run')) {
    for (const file of [...rest, 'index.html']) console.log(file);
    console.log(`${files.length} files would be uploaded`);
    return;
  }

  // Read all of these up front: a missing purge key should fail before anything is uploaded.
  const host = env('BUNNY_SITE_STORAGE_HOST', 'storage.bunnycdn.com');
  const zone = env('BUNNY_SITE_ZONE');
  const password = env('BUNNY_SITE_STORAGE_PASSWORD');
  const pullZone = env('BUNNY_SITE_PULLZONE_ID');
  const purgeKey = env('BUNNY_PURGE_KEY');
  // Overridable only so the script can be tested against a local server.
  const storageBase = process.env.BUNNY_STORAGE_BASE || `https://${host}`;
  const apiBase = process.env.BUNNY_API_BASE || 'https://api.bunny.net';

  const upload = async (file) => {
    const body = await readFile(path.join(DIST, file));
    const remote = [zone, ...file.split('/')].map(encodeURIComponent).join('/');
    await request(file, `${storageBase}/${remote}`, {
      method: 'PUT',
      headers: {
        AccessKey: password,
        Checksum: createHash('sha256').update(body).digest('hex').toUpperCase(),
        'Content-Type': 'application/octet-stream',
      },
      body,
    });
  };

  const queue = [...rest];
  let failed = false;
  const worker = async () => {
    while (queue.length && !failed) {
      try {
        await upload(queue.shift());
      } catch (error) {
        failed = true;
        throw error;
      }
    }
  };
  await Promise.all(Array.from({ length: CONCURRENCY }, worker));
  await upload('index.html');
  console.log(`uploaded ${files.length} files to ${zone}`);

  await request('cache purge', `${apiBase}/pullzone/${encodeURIComponent(pullZone)}/purgeCache`, {
    method: 'POST',
    headers: { AccessKey: purgeKey },
  });
  console.log(`purged pull zone ${pullZone}`);
}

main().catch((error) => {
  console.error(`deploy failed: ${error.message}`);
  process.exitCode = 1;
});
