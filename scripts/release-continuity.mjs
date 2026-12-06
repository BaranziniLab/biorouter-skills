#!/usr/bin/env node
// Checks release metadata and tracked package-input continuity without reading skill files.
import { createHash } from 'node:crypto';
import { execFileSync } from 'node:child_process';
import { readFileSync } from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

export const ANCHOR = 'd3908c455cf00eef23999cb2e7b6f1707db302e2';
const PROVEN_IDS_SHA256 = '989f962c49b0a88b802dfffddbeb6330da536b670b915c50cd92fbb7b4532234';
const BUILDER_INPUTS = [
  'LICENSE',
  'provenance-baseline.json',
  'scripts/build-zip.mjs',
  'scripts/lib',
  'scripts/verify-release.mjs',
];
const FULL_SHA256 = /^[a-f0-9]{64}$/;
const SKILL_ID = /^[a-z0-9]+(?:-[a-z0-9]+)*$/;

function canonical(value) {
  if (Array.isArray(value)) return value.map(canonical);
  if (value && typeof value === 'object') {
    return Object.fromEntries(Object.keys(value).sort().map((key) => [key, canonical(value[key])]));
  }
  return value;
}

function equal(a, b) {
  return JSON.stringify(canonical(a)) === JSON.stringify(canonical(b));
}

function indexRows(catalog) {
  if (!catalog || !Array.isArray(catalog.items)) throw new Error('catalog has no items list');
  const index = new Map();
  for (const row of catalog.items) {
    if (!row || !SKILL_ID.test(row.id) || index.has(row.id)) throw new Error('catalog has invalid or duplicate IDs');
    index.set(row.id, row);
  }
  return index;
}

function attributeEntries(tree) {
  return [...tree.entries()].filter(([name]) => /(^|\/)\.gitattributes$/.test(name))
    .sort(([a], [b]) => a.localeCompare(b));
}

// Inputs are metadata maps. This function does not read source files or contact GitHub.
export function assessContinuity(anchor, current, anchorTree, currentTree, provenIds, releases) {
  const anchorRows = indexRows(anchor);
  const currentRows = indexRows(current);
  const proven = new Set(provenIds);
  if (proven.size !== provenIds.length) throw new Error('proof list contains duplicate IDs');
  const failures = [];
  const counts = { total: currentRows.size, proven: 0, pending: 0, unpublished: 0, metadataMatches: 0 };
  if (anchor.format !== current.format) failures.push('catalog format changed');
  for (const name of BUILDER_INPUTS) {
    if (!anchorTree.has(name) || !equal(anchorTree.get(name), currentTree.get(name))) {
      failures.push(`global package input changed or missing: ${name}`);
    }
  }
  if (!equal(attributeEntries(anchorTree), attributeEntries(currentTree))) {
    failures.push('tracked Git attributes changed');
  }
  for (const id of proven) {
    if (!anchorRows.has(id) || !currentRows.has(id)) failures.push(`${id}: proven row missing`);
  }
  for (const [id, row] of currentRows) {
    const previous = anchorRows.get(id);
    const release = row.release || {};
    if (!proven.has(id)) {
      counts.pending++;
      failures.push(`${id}: no anchored source-package proof`);
    } else if (!previous || !equal(previous, row)) {
      failures.push(`${id}: catalog row differs from anchored proof`);
    } else if (typeof row.path !== 'string' || !anchorTree.has(row.path) ||
               anchorTree.get(row.path)?.type !== 'tree' ||
               !equal(anchorTree.get(row.path), currentTree.get(row.path))) {
      failures.push(`${id}: package input tree changed or is unavailable`);
    } else {
      counts.proven++;
    }
    if (!FULL_SHA256.test(release.sha256 || '')) failures.push(`${id}: release digest is missing or invalid`);
    if (release.tag !== `skill-${id}` || release.asset !== `${id}.zip`) {
      failures.push(`${id}: release tag or asset name is invalid`);
      continue;
    }
    if (!releases.has(id)) {
      failures.push(`${id}: release metadata is unavailable`);
      continue;
    }
    const metadata = releases.get(id);
    if (metadata === null) {
      counts.unpublished++;
      failures.push(`${id}: release tag is unpublished`);
      continue;
    }
    if (metadata.isDraft !== false || metadata.pageInfo?.hasNextPage !== false || !Array.isArray(metadata.assets)) {
      failures.push(`${id}: release metadata is incomplete or draft`);
      continue;
    }
    const assets = metadata.assets.filter((asset) => asset.name === release.asset);
    if (assets.length !== 1 || assets[0].digest !== `sha256:${release.sha256}` || !FULL_SHA256.test(release.sha256 || '')) {
      failures.push(`${id}: asset digest is missing or differs from catalog`);
      continue;
    }
    counts.metadataMatches++;
  }
  return { counts, failures };
}

function git(...args) {
  return execFileSync('git', args, {
    encoding: 'utf8', maxBuffer: 32 * 1024 * 1024,
    env: { ...process.env, GIT_NO_LAZY_FETCH: '1', GIT_CONFIG_GLOBAL: '/dev/null', GIT_CONFIG_NOSYSTEM: '1' },
  });
}

function gitTree(revision) {
  const entries = new Map();
  for (const item of git('ls-tree', '-r', '-t', '-z', '--full-tree', revision).split('\0')) {
    if (!item) continue;
    const separator = item.indexOf('\t');
    if (separator < 0) throw new Error('invalid Git tree entry');
    const [mode, type, sha] = item.slice(0, separator).split(' ');
    const name = item.slice(separator + 1);
    if (!mode || !type || !/^[a-f0-9]{40}$/.test(sha) || entries.has(name)) throw new Error('invalid Git tree metadata');
    entries.set(name, { mode, type, sha });
  }
  return entries;
}

export async function releaseMetadata(rows, token, request = fetch) {
  const output = new Map();
  const invalid = [];
  for (let start = 0; start < rows.length; start += 20) {
    const batch = rows.slice(start, start + 20).filter((row) => SKILL_ID.test(row.id) && row.release?.tag === `skill-${row.id}`);
    if (!batch.length) continue;
    const aliases = batch.map((row, index) =>
      `r${index}: release(tagName: ${JSON.stringify(row.release.tag)}) { isDraft releaseAssets(first: 100) { nodes { name digest } pageInfo { hasNextPage } } }`);
    const query = `query { repository(owner: "BaranziniLab", name: "biorouter-skills") { ${aliases.join(' ')} } }`;
    let body;
    try {
      const response = await request('https://api.github.com/graphql', {
        method: 'POST', redirect: 'error', signal: AbortSignal.timeout(30000),
        headers: { authorization: `Bearer ${token}`, 'content-type': 'application/json', 'user-agent': 'biorouter-skills-continuity' },
        body: JSON.stringify({ query }),
      });
      if (!response.ok) throw new Error(`GitHub API returned HTTP ${response.status}`);
      body = await response.json();
      if (body.errors || !body.data?.repository) throw new Error('GitHub API returned incomplete release metadata');
    } catch (error) {
      invalid.push(`release metadata batch ${start / 20 + 1}: ${error.message}`);
      continue;
    }
    for (const [index, row] of batch.entries()) {
      const release = body.data.repository[`r${index}`];
      if (release === undefined) continue;
      output.set(row.id, release === null ? null : {
        isDraft: release.isDraft, assets: release.releaseAssets?.nodes, pageInfo: release.releaseAssets?.pageInfo,
      });
    }
  }
  return { output, invalid };
}

async function main() {
  const proof = JSON.parse(readFileSync(new URL('./release-continuity-anchor.json', import.meta.url), 'utf8'));
  const ids = proof.proven_ids;
  if (proof.anchor !== ANCHOR || !Array.isArray(ids) || ids.length !== 197 ||
      ids.some((id) => !SKILL_ID.test(id)) || !equal(ids, [...new Set(ids)].sort())) {
    throw new Error('invalid continuity proof manifest');
  }
  const idsHash = createHash('sha256').update(`${ids.join('\n')}\n`).digest('hex');
  if (proof.ids_sha256 !== PROVEN_IDS_SHA256 || idsHash !== PROVEN_IDS_SHA256) throw new Error('continuity proof manifest changed');
  const head = git('rev-parse', '--verify', 'HEAD^{commit}').trim();
  if (!/^[a-f0-9]{40}$/.test(head)) throw new Error('invalid current commit');
  const anchor = JSON.parse(git('show', `${ANCHOR}:catalog.json`));
  const current = JSON.parse(git('show', `${head}:catalog.json`));
  const anchorTree = gitTree(ANCHOR);
  const currentTree = gitTree(head);
  if (!process.env.GITHUB_TOKEN) throw new Error('GitHub token is required for release metadata');
  const metadata = await releaseMetadata(current.items, process.env.GITHUB_TOKEN);
  const result = assessContinuity(anchor, current, anchorTree, currentTree, ids, metadata.output);
  result.failures.push(...metadata.invalid);
  console.log(`Metadata audit on ${head}; historical source-package anchor ${ANCHOR}`);
  console.log(`Rows: ${result.counts.total}; anchored package inputs: ${result.counts.proven}; unproven: ${result.counts.pending}; unpublished: ${result.counts.unpublished}; matching asset digests: ${result.counts.metadataMatches}`);
  console.log('Package input continuity is assessed from Git tree metadata. This audit does not rebuild or inspect archives.');
  console.log('Upstream drift is not checked in this audit.');
  for (const failure of result.failures) console.error(`FAIL ${failure}`);
  if (result.failures.length) process.exitCode = 1;
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  main().catch((error) => { console.error(`FAIL ${error.message}`); process.exitCode = 1; });
}
