#!/usr/bin/env node
/**
 * LevNytt.se — Independent Technical Release & Mass-Change Gate
 *
 * Self-contained gate with zero dependency on Profit & Privilege / olsp-new.
 * Enforces Owner 2027-01-02 Controlled Stabilization Period (Option B):
 *   - Allows non-HTML repo updates (docs/, scripts/, tests/, config/) and
 *     in-place static brand asset replacements freely once tests pass.
 *   - Blocks unapproved strategic/architecture file edits (_worker.js,
 *     _redirects, _headers, robots.txt, llms.txt, assets/fragments/*, levnytt.css).
 *   - Blocks unapproved mass HTML changes:
 *       * During stabilization (until 2027-01-27): >= 5 distinct HTML pages
 *         in a single push OR rolling 24h window.
 *       * Normal operation: >= 10 distinct HTML pages in a single push OR 24h.
 *   - Blocks accidental exposure of internal operational files (/ops/, .env,
 *     secrets, runtime state) to GitHub / Cloudflare Pages.
 *   - Supports read-only exact-commit Owner approval receipts in
 *     ~/.config/levnytt/release-approvals/levnytt-site.approval.json.
 */
import fs from 'node:fs';
import path from 'node:path';
import { execFileSync } from 'node:child_process';
import { pathToFileURL } from 'node:url';

export const APPROVAL_DIR = '/home/Yampales/.config/levnytt/release-approvals';
export const DEFAULT_SINGLE_RELEASE_PAGE_LIMIT = 10;
export const DEFAULT_ROLLING_24H_PAGE_LIMIT = 10;
export const STABILIZATION_UNTIL = '2027-01-27T23:59:59Z';
export const STABILIZATION_PAGE_LIMIT = 5;

const STRATEGIC_EXACT_NAMES = new Set([
  '_worker.js',
  '_redirects',
  '_headers',
  '_routes.json',
  'robots.txt',
  'llms.txt',
  'wrangler.jsonc',
  'wrangler.toml',
]);

const STRATEGIC_PATTERNS = [
  /^assets\/fragments\//i,
  /^assets\/css\/levnytt\.css$/i,
  /(?:^|\/)(?:layout|header|footer|navbar|schema|jsonld|seo)\.(?:js|css|html)$/i,
];

const CONTENT_PAGE_PATTERNS = [
  /^[^/]+\.html$/i,
  /^no\/[^/]+\.html$/i,
  /^content\/articles\/.+\.html$/i,
];

const FORBIDDEN_DEPLOY_PREFIXES = [
  'ops/',
  'runtime/',
  'secrets/',
  'tmp/',
];

const FORBIDDEN_DEPLOY_PATTERNS = [
  /(?:^|\/)\.env(?:\.|$)/i,
  /\.(?:key|pem|p12|sqlite|db)$/i,
];

export function isStrategicPath(relPath) {
  const norm = String(relPath || '').replace(/\\/g, '/').replace(/^\.\//, '');
  if (!norm) return false;
  if (STRATEGIC_EXACT_NAMES.has(norm) || STRATEGIC_EXACT_NAMES.has(path.posix.basename(norm))) return true;
  return STRATEGIC_PATTERNS.some((re) => re.test(norm));
}

export function isContentPagePath(relPath) {
  const norm = String(relPath || '').replace(/\\/g, '/').replace(/^\.\//, '');
  if (!norm || norm === '404.html') return false;
  return CONTENT_PAGE_PATTERNS.some((re) => re.test(norm));
}

export function findForbiddenTrackedPaths(files = []) {
  const violations = [];
  for (const raw of files) {
    const norm = String(raw || '').replace(/\\/g, '/').replace(/^\.\//, '');
    if (!norm) continue;
    const low = norm.toLowerCase();
    if (FORBIDDEN_DEPLOY_PREFIXES.some((p) => low === p.slice(0, -1) || low.startsWith(p))) {
      violations.push(`${norm}: internal operational/runtime path must never be deployed publicly`);
      continue;
    }
    if (FORBIDDEN_DEPLOY_PATTERNS.some((re) => re.test(low))) {
      violations.push(`${norm}: secret or database file must never be pushed`);
    }
  }
  return violations;
}

function git(repoDir, args, allowFail = false) {
  try {
    return execFileSync('git', ['-C', repoDir, ...args], { encoding: 'utf8', stdio: ['ignore', 'pipe', 'pipe'] }).trim();
  } catch (err) {
    if (allowFail) return '';
    throw err;
  }
}

export function validateOwnerApproval({
  repoName = 'levnytt-site',
  repoDir,
  headSha,
  approvalDir = APPROVAL_DIR,
  nowMs = Date.now(),
}) {
  const file = path.join(approvalDir, `${repoName}.approval.json`);
  if (!fs.existsSync(file)) {
    return { valid: false, reason: `No Owner approval file found at ${file}` };
  }
  let stat;
  try {
    stat = fs.lstatSync(file);
  } catch (err) {
    return { valid: false, reason: `Cannot stat approval file: ${err.message}` };
  }
  if (stat.isSymbolicLink()) return { valid: false, reason: 'Approval file must not be a symlink' };
  if ((stat.mode & 0o222) !== 0) {
    return { valid: false, reason: `Approval file ${file} must be read-only (chmod 444 or 400)` };
  }

  let data;
  try {
    data = JSON.parse(fs.readFileSync(file, 'utf8'));
  } catch {
    return { valid: false, reason: 'Approval file is not valid JSON' };
  }
  if (data.approvedBy !== 'Owner') return { valid: false, reason: 'approvedBy must be exactly "Owner"' };
  if (data.repo !== repoName) return { valid: false, reason: `Approval repo mismatch (${data.repo} !== ${repoName})` };
  if (!data.targetHead || String(data.targetHead) !== String(headSha)) {
    return { valid: false, reason: `Approval targetHead (${data.targetHead}) does not match HEAD (${headSha})` };
  }
  if (typeof data.impactAssessment !== 'string' || data.impactAssessment.trim().length < 20) {
    return { valid: false, reason: 'Approval missing concrete impactAssessment (>=20 chars)' };
  }
  if (typeof data.rollbackCommit !== 'string' || !/^[0-9a-f]{7,40}$/i.test(data.rollbackCommit)) {
    return { valid: false, reason: 'Approval missing valid rollbackCommit SHA' };
  }
  if (repoDir) {
    const okCommit = git(repoDir, ['cat-file', '-t', data.rollbackCommit], true);
    if (okCommit !== 'commit') {
      return { valid: false, reason: `Approval rollbackCommit ${data.rollbackCommit} not found in repo` };
    }
  }
  const expMs = Date.parse(data.expiresAt || '');
  if (!Number.isFinite(expMs) || expMs <= nowMs) {
    return { valid: false, reason: `Approval expired or invalid expiresAt (${data.expiresAt})` };
  }
  if (expMs - nowMs > 24 * 3600 * 1000 + 60000) {
    return { valid: false, reason: 'Approval expiresAt exceeds maximum 24-hour validity window' };
  }
  return { valid: true, file, data };
}

export function evaluateReleaseChanges({
  repoName = 'levnytt-site',
  repoDir,
  changedFiles = [],
  rolling24hFiles = [],
  trackedFiles = [],
  sitemapUrlDelta = 0,
  headSha = '',
  approvalDir = APPROVAL_DIR,
  nowMs = Date.now(),
  singleLimit = DEFAULT_SINGLE_RELEASE_PAGE_LIMIT,
  rolling24hLimit = DEFAULT_ROLLING_24H_PAGE_LIMIT,
  stabilizationActive = nowMs <= Date.parse(STABILIZATION_UNTIL),
}) {
  const uniqueChanged = [...new Set(changedFiles.filter(Boolean))];
  const strategicHits = uniqueChanged.filter(isStrategicPath);
  const changedPages = uniqueChanged.filter(isContentPagePath);
  const forbiddenHits = findForbiddenTrackedPaths([...uniqueChanged, ...trackedFiles]);

  const rollingSet = new Set([
    ...rolling24hFiles.filter(isContentPagePath),
    ...changedPages,
  ]);

  const reasons = [];
  if (forbiddenHits.length > 0) {
    reasons.push(`FORBIDDEN_PUBLIC_LEAK (${forbiddenHits.length}): ${forbiddenHits.slice(0, 5).join('; ')}`);
  }
  if (strategicHits.length > 0) {
    reasons.push(`SITEWIDE_STRATEGIC_FILES (${strategicHits.length}): ${strategicHits.slice(0, 8).join(', ')}`);
  }
  if (sitemapUrlDelta >= singleLimit) {
    reasons.push(`MASS_SITEMAP_UPDATE (${sitemapUrlDelta} lines changed >= ${singleLimit})`);
  }
  if (changedPages.length >= singleLimit) {
    reasons.push(`MASS_PAGE_CHANGE (${changedPages.length} HTML pages >= limit ${singleLimit})`);
  }
  if (rollingSet.size >= rolling24hLimit) {
    reasons.push(`ROLLING_24H_MASS_CHANGE (${rollingSet.size} distinct HTML pages in 24h >= limit ${rolling24hLimit})`);
  }
  if (stabilizationActive) {
    if (changedPages.length >= STABILIZATION_PAGE_LIMIT || rollingSet.size >= STABILIZATION_PAGE_LIMIT) {
      reasons.push(`OPTION_B_STABILIZATION_CAP (active until 2027-01-27; ${Math.max(changedPages.length, rollingSet.size)} HTML pages >= cap ${STABILIZATION_PAGE_LIMIT})`);
    }
  }

  // Public exposure leaks can NEVER be bypassed.
  if (forbiddenHits.length > 0) {
    return {
      allowed: false,
      hardBlock: true,
      reasons,
      strategicHits,
      changedPagesCount: changedPages.length,
      rolling24hPagesCount: rollingSet.size,
    };
  }
  if (reasons.length === 0) {
    return {
      allowed: true,
      reasons: [],
      strategicHits: [],
      changedPagesCount: changedPages.length,
      rolling24hPagesCount: rollingSet.size,
    };
  }

  const approval = validateOwnerApproval({ repoName, repoDir, headSha, approvalDir, nowMs });
  if (approval.valid) {
    return {
      allowed: true,
      approvedByOwner: true,
      approvalFile: approval.file,
      reasons,
      strategicHits,
      changedPagesCount: changedPages.length,
      rolling24hPagesCount: rollingSet.size,
    };
  }
  return {
    allowed: false,
    reasons,
    approvalError: approval.reason,
    strategicHits,
    changedPagesCount: changedPages.length,
    rolling24hPagesCount: rollingSet.size,
  };
}

export function inspectGitRepoRelease({
  repoName = 'levnytt-site',
  repoDir,
  baseRef = null,
  headRef = 'HEAD',
  approvalDir = APPROVAL_DIR,
}) {
  const resolvedHead = git(repoDir, ['rev-parse', headRef], true) || 'UNCOMMITTED';
  let changedFiles = [];
  let sitemapUrlDelta = 0;

  if (baseRef && !/^0+$/.test(baseRef)) {
    const out = git(repoDir, ['diff', '--name-only', `${baseRef}..${headRef}`], true);
    changedFiles = out ? out.split('\n').filter(Boolean) : [];
    if (changedFiles.some((f) => path.posix.basename(f) === 'sitemap.xml')) {
      const num = git(repoDir, ['diff', '--numstat', `${baseRef}..${headRef}`, '--', '*sitemap.xml'], true);
      for (const line of num.split('\n')) {
        const [ins, del] = line.split('\t');
        if (/^\d+$/.test(ins) && /^\d+$/.test(del)) sitemapUrlDelta += Math.max(Number(ins), Number(del));
      }
    }
  } else {
    const headFiles = git(repoDir, ['diff-tree', '--no-commit-id', '--name-only', '-r', 'HEAD'], true);
    const working = git(repoDir, ['status', '--porcelain'], true);
    const workFiles = working
      ? working.split('\n').filter(Boolean).map((l) => l.slice(3).trim().replace(/^.* -> /, ''))
      : [];
    changedFiles = [...new Set([...(headFiles ? headFiles.split('\n') : []), ...workFiles].filter(Boolean))];
  }

  const rollingRaw = git(repoDir, ['log', '--since=24 hours ago', '--name-only', '--pretty=format:', headRef], true);
  const rolling24hFiles = rollingRaw ? rollingRaw.split('\n').filter(Boolean) : [];
  const trackedRaw = git(repoDir, ['ls-tree', '-r', '--name-only', headRef], true);
  const trackedFiles = trackedRaw ? trackedRaw.split('\n').filter(Boolean) : [];

  return evaluateReleaseChanges({
    repoName,
    repoDir,
    changedFiles,
    rolling24hFiles,
    trackedFiles,
    sitemapUrlDelta,
    headSha: resolvedHead,
    approvalDir,
  });
}

function main() {
  const args = process.argv.slice(2);
  const getArg = (flag, fallback = null) => {
    const i = args.indexOf(flag);
    return i >= 0 && args[i + 1] ? args[i + 1] : fallback;
  };
  const repoDir = path.resolve(getArg('--repo-dir', process.cwd()));
  const repoName = getArg('--repo', path.basename(repoDir));
  const mode = getArg('--mode', 'check');
  const baseRef = getArg('--base', null);
  const headRef = getArg('--head', 'HEAD');
  const approvalDir = getArg('--approval-dir', APPROVAL_DIR);

  if (mode === 'pre-push') {
    const stdin = fs.readFileSync(0, 'utf8').trim();
    const lines = stdin ? stdin.split('\n').filter(Boolean) : [];
    for (const line of lines) {
      const [_localRef, localSha, _remoteRef, remoteSha] = line.trim().split(/\s+/);
      if (!localSha || /^0+$/.test(localSha)) continue;
      const res = inspectGitRepoRelease({ repoName, repoDir, baseRef: remoteSha, headRef: localSha, approvalDir });
      if (!res.allowed) {
        console.error(`\n[LEVNYTT-RELEASE-GATE BLOCKED] repo=${repoName} mode=pre-push`);
        for (const r of res.reasons) console.error(`  - ${r}`);
        if (res.approvalError) console.error(`  - Approval check: ${res.approvalError}`);
        console.error(`  Required: impact assessment + rollback commit + read-only Owner approval at ${approvalDir}/${repoName}.approval.json`);
        process.exit(2);
      }
      if (res.approvedByOwner) {
        console.log(`[LEVNYTT-RELEASE-GATE APPROVED] repo=${repoName} via ${res.approvalFile}`);
      }
    }
    return;
  }

  const res = inspectGitRepoRelease({ repoName, repoDir, baseRef, headRef, approvalDir });
  if (!res.allowed) {
    console.error(`\n[LEVNYTT-RELEASE-GATE BLOCKED] repo=${repoName} mode=${mode}`);
    for (const r of res.reasons) console.error(`  - ${r}`);
    if (res.approvalError) console.error(`  - Approval check: ${res.approvalError}`);
    process.exit(2);
  }
  console.log(`[LEVNYTT-RELEASE-GATE OK] repo=${repoName} mode=${mode} htmlPages=${res.changedPagesCount} rolling24h=${res.rolling24hPagesCount}`);
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  main();
}
