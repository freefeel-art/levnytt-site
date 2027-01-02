#!/usr/bin/env node
/**
 * LevNytt.se — Independent Autonomous Daily Operations Runner
 *
 * Completely independent of Profit & Privilege / OLSP / MLM / CG / Cashbackkollen:
 *   - Uses local lock `ops/.levnytt.operation-lock` (never `business-operator.operation-lock`).
 *   - Uses dedicated `pengsamlare@gmail.com` Google credentials (`~/.config/levnytt/pengsamlare-google-ops.json`).
 *   - Uses LevNytt-local state under `ops/state/` and logs under `ops/logs/` (gitignored).
 *   - Strictly enforces single-writer invariant via `ops/state/runtime-mode.json`:
 *       * `shadow_readonly`: read-only telemetry/verification (0 Social Planner writes, 0 sends).
 *       * `levnytt_primary`: full autonomous execution (GSC, Gmail end-to-end processing,
 *         NeoLife Northern Europe event scheduling via Gmail API feed, Social Planner
 *         measurement & rolling fill, daily Option B report).
 *   - Works cleanly with exit code 0 even when Profit & Privilege / OLSP automation is
 *     stopped or in an error state.
 */
import { execFileSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import {
  scanAndProcessInbox,
  NEOLIFE_EVENTS_FEED_FILE,
  HANDLED_STATE_FILE,
} from './levnytt-email-ops.mjs';
import {
  loadState as loadEventsState,
  saveState as saveEventsState,
  reconcileAndScheduleEvents,
} from './levnytt_neolife_events.mjs';

export const REPO_ROOT = '/home/Yampales/levnytt-site';
export const OPS_DIR = path.join(REPO_ROOT, 'ops');
export const LOCK_FILE = path.join(OPS_DIR, '.levnytt.operation-lock');
export const RUNTIME_MODE_FILE = path.join(OPS_DIR, 'state/runtime-mode.json');
export const OFFICIAL_STATE_FILE = path.join(OPS_DIR, 'state/levnytt-official-production-state.json');
export const EVENTS_STATE_FILE = path.join(OPS_DIR, 'state/levnytt-neolife-events.json');
export const GSC_STATE_FILE = path.join(OPS_DIR, 'state/gsc-monitor-latest.json');
export const LATEST_STATUS_FILE = path.join(OPS_DIR, 'state/latest-status.json');
export const REPORTS_DIR = path.join(OPS_DIR, 'reports');
export const RUN_LOG_FILE = path.join(OPS_DIR, 'logs/daily-ops-runs.jsonl');

function readJsonSafe(filePath, fallback = null) {
  try {
    if (!fs.existsSync(filePath)) return fallback;
    return JSON.parse(fs.readFileSync(filePath, 'utf8'));
  } catch {
    return fallback;
  }
}

export function readRuntimeMode(modeFile = RUNTIME_MODE_FILE) {
  const data = readJsonSafe(modeFile, {});
  const auth = data?.writeAuthority === 'levnytt_primary' ? 'levnytt_primary' : 'shadow_readonly';
  return {
    writeAuthority: auth,
    isPrimaryWriter: auth === 'levnytt_primary',
    raw: data || {},
  };
}

export function acquireLocalLock(lockFile = LOCK_FILE) {
  fs.mkdirSync(path.dirname(lockFile), { recursive: true });
  try {
    const fd = fs.openSync(lockFile, 'wx');
    fs.writeSync(fd, JSON.stringify({ pid: process.pid, startedAt: new Date().toISOString() }) + '\n');
    fs.closeSync(fd);
    return { acquired: true, lockFile };
  } catch (err) {
    if (err.code !== 'EEXIST') throw err;
    // Check for stale PID
    try {
      const existing = JSON.parse(fs.readFileSync(lockFile, 'utf8'));
      const pid = Number(existing?.pid || 0);
      if (pid > 0) {
        try {
          process.kill(pid, 0);
          return { acquired: false, reason: `LOCK_HELD_BY_PID_${pid}`, lockFile };
        } catch {
          // Stale lock — replace atomically
          fs.unlinkSync(lockFile);
          return acquireLocalLock(lockFile);
        }
      }
    } catch {
      fs.unlinkSync(lockFile);
      return acquireLocalLock(lockFile);
    }
    return { acquired: false, reason: 'LOCK_EXISTS', lockFile };
  }
}

export function releaseLocalLock(lockFile = LOCK_FILE) {
  try {
    if (fs.existsSync(lockFile)) fs.unlinkSync(lockFile);
  } catch {
    // ignore cleanup error
  }
}

export function extractHtmlLinksAndImages(html = '') {
  const links = [];
  const imgs = [];
  if (!html) return { links, imgs };
  const aRe = /<a\b[^>]*href=["']([^"']+)["'][^>]*>([\s\S]*?)<\/a>/gi;
  let m;
  while ((m = aRe.exec(html)) !== null) {
    links.push({
      href: m[1].replace(/&amp;/g, '&').trim(),
      text: m[2].replace(/<[^>]+>/g, ' ').replace(/\s+/g, ' ').trim(),
    });
  }
  const imgRe = /<img\b([^>]+)>/gi;
  while ((m = imgRe.exec(html)) !== null) {
    const attrs = m[1];
    const srcM = attrs.match(/\bsrc=["']([^"']+)["']/i);
    if (!srcM) continue;
    const altM = attrs.match(/\balt=["']([^"']*)["']/i);
    const wM = attrs.match(/\bwidth=["']?(\d+)/i);
    const hM = attrs.match(/\bheight=["']?(\d+)/i);
    imgs.push({
      src: srcM[1].replace(/&amp;/g, '&').trim(),
      alt: altM ? altM[1] : '',
      w: wM ? Number(wM[1]) : 0,
      h: hM ? Number(hM[1]) : 0,
    });
  }
  return { links, imgs };
}

export function syncGmailFeedToEventsState({
  feedFile = NEOLIFE_EVENTS_FEED_FILE,
  eventsStateFile = EVENTS_STATE_FILE,
  nowDate = new Date(),
} = {}) {
  const feed = readJsonSafe(feedFile, null);
  const state = loadEventsState(eventsStateFile);
  state.rawThreads ||= {};
  let merged = 0;

  for (const msg of feed?.messages || []) {
    const tid = msg.threadId || msg.messageId;
    if (!tid) continue;
    const { links, imgs } = extractHtmlLinksAndImages(msg.html || '');
    const htmlPlain = String(msg.html || '')
      .replace(/<style[\s\S]*?<\/style>/gi, ' ')
      .replace(/<script[\s\S]*?<\/script>/gi, ' ')
      .replace(/<[^>]+>/g, '\n')
      .replace(/&nbsp;/gi, ' ')
      .replace(/&amp;/gi, '&')
      .replace(/\n{2,}/g, '\n')
      .trim();
    const bodyText = (msg.text && msg.text.trim().length > 40 ? msg.text : htmlPlain) || msg.snippet || '';
    state.rawThreads[tid] = {
      threadId: tid,
      lastMessageId: msg.messageId || null,
      subject: msg.subject || '',
      date: msg.date || '',
      senders: msg.from ? [msg.from] : [],
      bodyText,
      links,
      imgs,
      source: 'levnytt_gmail_api',
      fetchedAt: nowDate.toISOString(),
    };
    merged++;
  }

  const seDate = new Intl.DateTimeFormat('sv-SE', {
    timeZone: 'Europe/Stockholm',
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
  }).format(nowDate);
  const seHour = Number(
    new Intl.DateTimeFormat('en-GB', {
      timeZone: 'Europe/Stockholm',
      hour: '2-digit',
      hourCycle: 'h23',
    }).format(nowDate)
  );
  state.lastGmailScanAt = nowDate.toISOString();
  state.lastGmailScanStockholmDate = seDate;
  state.lastGmailScanStockholmSlot = `${seDate}:${seHour < 12 ? 'AM' : 'PM'}`;
  saveEventsState(state, eventsStateFile);
  return { merged, totalRawThreads: Object.keys(state.rawThreads).length };
}

export function renderDailyReport(summary) {
  const gsc = summary.gsc || {};
  const rec = gsc.optionBRecovery || {};
  const email = summary.email || {};
  const ev = summary.neolifeEvents || {};
  const off = summary.officialSocial || {};
  const routing = summary.emailRouting || {};

  return [
    `# LevNytt.se — Daily Independent Operations Report (${summary.stockholmDate})`,
    `*Generated: ${summary.ranAt} · Mode: \`${summary.mode}\` · Write authority: \`${summary.writeAuthority}\` · Independence: 100% standalone (zero P&P dependency)*`,
    '',
    '## 1. Google Search Console & Option B Stabilization',
    `- **Property:** \`${gsc.property || 'sc-domain:levnytt.se'}\` · **Auth:** \`${gsc.auth?.authMethod || 'NOT_VERIFIED'}\` (\`${gsc.auth?.account || 'pengsamlare@gmail.com'}\`)`,
    `- **28d (${gsc.window28d?.range || 'n/a'}):** ${gsc.window28d?.impressions ?? 'NOT_VERIFIED'} impressions · ${gsc.window28d?.clicks ?? 'NOT_VERIFIED'} clicks · CTR ${gsc.window28d?.ctrPct ?? 'NOT_VERIFIED'}% · pos ${gsc.window28d?.position ?? 'NOT_VERIFIED'}`,
    `- **Key-page indexing (13 URLs):** ${gsc.keyPageIndexing?.indexedCount ?? 'NOT_VERIFIED'}/${gsc.keyPageIndexing?.checkedCount ?? 'NOT_VERIFIED'} indexed`,
    `- **Option B status:** \`${rec.recoveryStage || 'NOT_VERIFIED'}\` · 3d avg **${rec.recent3dAvgImpr ?? 'NOT_VERIFIED'}/d** · 3d active pages **${rec.recent3dActivePages ?? 'NOT_VERIFIED'}** · checkpoint \`${rec.checkpointStatus || 'n/a'}\` (interim 2027-01-09 · stall 2027-01-14 · early exit >=25/d or >=15 pages)`,
    '',
    '## 2. Independent Gmail & `hej@levnytt.se` Routing',
    `- **Account:** \`${email.account || 'pengsamlare@gmail.com'}\` (GCP \`${email.projectId || 'levnytt-ops'}\`, Cashbackkollen \`@refunder\` strictly isolated)`,
    `- **Status:** \`${email.status || 'NOT_VERIFIED'}\` · Token refresh: \`${email.tokenRefreshOk ?? 'NOT_VERIFIED'}\` · Processed now: **${email.processedCount ?? 0}** · Tasks created: **${(email.tasksCreated || []).length}** · Pending non-event: **${email.pendingNonEventCount ?? 0}**`,
    `- **Email routing (\`hej@levnytt.se\` -> \`pengsamlare@gmail.com\`):** \`${routing.cloudflareStatus || 'NOT_VERIFIED'}\` (verified ${routing.verifiedAt || 'n/a'}, SPF=${routing.spf || '?'} DKIM=${routing.dkim || '?'} DMARC=${routing.dmarc || '?'})`,
    '',
    '## 3. NeoLife Northern Europe Events (Gmail API -> Social Planner)',
    `- **Threads synced via Gmail API:** ${ev.merged ?? 0} · **Inspected:** ${ev.threadsInspected ?? 0} · **Public future events:** ${ev.publicFutureEventsCount ?? 0} · **Scheduled now:** ${ev.scheduledNowCount ?? 0} · **Errors:** ${ev.errorsCount ?? 0}`,
    '',
    '## 4. Official Social Calendar & Measurement',
    `- **Status:** \`${off.status || 'skipped'}\` · **Write applied:** \`${Boolean(off.applied)}\` · **Notes:** ${off.note || 'none'}`,
    '',
    '## 5. Errors & Safeguards',
    `- **Errors:** ${summary.errors.length === 0 ? '0' : summary.errors.join('; ')}`,
    '',
  ].join('\n');
}

export async function runDailyOps({
  mode = 'morning',
  dryRun = false,
  skipSocial = false,
  skipGscInspect = false,
} = {}) {
  const lock = acquireLocalLock();
  if (!lock.acquired) {
    return { status: 'DEFERRED_LOCK_BUSY', reason: lock.reason };
  }

  const startedAt = new Date();
  const seDate = new Intl.DateTimeFormat('sv-SE', {
    timeZone: 'Europe/Stockholm',
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
  }).format(startedAt);

  const runtimeMode = readRuntimeMode();
  const allowWrites = runtimeMode.isPrimaryWriter && !dryRun;
  const errors = [];

  try {
    // 1. Independent GSC monitor
    let gscSummary = null;
    try {
      const gscArgs = [path.join(REPO_ROOT, 'scripts/levnytt-gsc-monitor.py')];
      if (mode === 'afternoon' || skipGscInspect) gscArgs.push('--no-inspect');
      if (dryRun) gscArgs.push('--dry-run');
      execFileSync('python3', gscArgs, { encoding: 'utf8', timeout: 180000 });
      gscSummary = readJsonSafe(GSC_STATE_FILE, {});
    } catch (err) {
      errors.push(`GSC: ${err.message}`);
    }

    // 2. Independent Gmail API email processing (always writes local feed/receipts when allowWrites; read-only in shadow)
    let emailSummary = null;
    try {
      emailSummary = await scanAndProcessInbox({ apply: allowWrites });
      emailSummary.pendingNonEventCount = (emailSummary.pending || []).filter(
        (p) => p.category !== 'neolife_northern_europe'
      ).length;
    } catch (err) {
      errors.push(`EMAIL: ${err.message}`);
      emailSummary = { status: 'ERROR', error: err.message };
    }

    // 3. NeoLife Northern Europe event reconciliation via Gmail API feed (zero CDP 9222!)
    let eventsSummary = { merged: 0, threadsInspected: 0, publicFutureEventsCount: 0, scheduledNowCount: 0, errorsCount: 0 };
    try {
      if (fs.existsSync(NEOLIFE_EVENTS_FEED_FILE)) {
        const synced = syncGmailFeedToEventsState({ nowDate: startedAt });
        const rep = await reconcileAndScheduleEvents({
          statePath: EVENTS_STATE_FILE,
          apply: allowWrites,
          nowDate: startedAt,
        });
        eventsSummary = {
          merged: synced.merged,
          threadsInspected: rep.threadsInspected,
          publicFutureEventsCount: rep.publicFutureEvents.length,
          scheduledNowCount: rep.scheduledNow.length,
          updatedNowCount: rep.updatedNow.length,
          cancelledNowCount: rep.cancelledNow.length,
          errorsCount: rep.errors.length,
        };
        // Mark inspected NeoLife Northern Europe messages as handled in email-handled.json once event reconciliation succeeded!
        if (allowWrites && rep.errors.length === 0 && fs.existsSync(HANDLED_STATE_FILE)) {
          const handled = readJsonSafe(HANDLED_STATE_FILE, { schemaVersion: 1, handledByKey: {} });
          const feed = readJsonSafe(NEOLIFE_EVENTS_FEED_FILE, { messages: [] });
          for (const m of feed.messages || []) {
            const k = `${m.threadId}:${m.messageId}`;
            if (!handled.handledByKey[k]) {
              handled.handledByKey[k] = {
                handledAt: new Date().toISOString(),
                category: 'neolife_northern_europe',
                action: 'reconciled_by_levnytt_neolife_events',
                outcome: 'verified_reconciled',
              };
            }
          }
          handled.updatedAt = new Date().toISOString();
          fs.writeFileSync(HANDLED_STATE_FILE, JSON.stringify(handled, null, 2) + '\n', 'utf8');
        }
      }
    } catch (err) {
      errors.push(`NEOLIFE_EVENTS: ${err.message}`);
      eventsSummary.error = err.message;
    }

    // 4. Official 282-asset Social Planner measurement & rolling fill (morning run only; single-writer guarded!)
    let officialSummary = { status: 'skipped_afternoon_or_flag', applied: false, note: '' };
    if (mode === 'morning' && !skipSocial) {
      const offState = readJsonSafe(OFFICIAL_STATE_FILE, {});
      try {
        // Daily measurement (API-only without CDP 9224 so zero browser coupling with P&P!)
        if (offState.dailyMeasurementAttempt?.stockholmDate !== seDate) {
          execFileSync(
            'python3',
            [
              path.join(REPO_ROOT, 'scripts/levnytt_official_continuous.py'),
              '--measure-only',
              '--state',
              OFFICIAL_STATE_FILE,
            ],
            { encoding: 'utf8', timeout: 180000, maxBuffer: 8 * 1024 * 1024 }
          );
        }
        if (allowWrites && offState.lastRunStockholmDate !== seDate) {
          execFileSync(
            'python3',
            [
              path.join(REPO_ROOT, 'scripts/levnytt_official_continuous.py'),
              '--apply',
              '--horizon-days',
              '14',
              '--max-new',
              '12',
              '--state',
              OFFICIAL_STATE_FILE,
            ],
            { encoding: 'utf8', timeout: 180000, maxBuffer: 8 * 1024 * 1024 }
          );
          officialSummary = { status: 'OK', applied: true, note: 'Daily measurement + rolling Social Planner fill completed.' };
        } else {
          officialSummary = {
            status: 'OK',
            applied: false,
            note: allowWrites ? 'Already filled today (idempotent skip).' : 'shadow_readonly mode (no Social Planner writes).',
          };
        }
      } catch (err) {
        errors.push(`OFFICIAL_SOCIAL: ${err.message}`);
        officialSummary = { status: 'ERROR', applied: false, note: err.message };
      }
    }

    const routingProof = readJsonSafe(path.join(OPS_DIR, 'state/email-routing-verified.json'), {});
    const summary = {
      schemaVersion: 1,
      status: errors.length === 0 ? 'OK' : 'COMPLETED_WITH_ERRORS',
      ranAt: startedAt.toISOString(),
      finishedAt: new Date().toISOString(),
      stockholmDate: seDate,
      mode,
      writeAuthority: runtimeMode.writeAuthority,
      allowWrites,
      gsc: gscSummary,
      email: emailSummary,
      emailRouting: routingProof,
      neolifeEvents: eventsSummary,
      officialSocial: officialSummary,
      errors,
    };

    if (!dryRun) {
      fs.mkdirSync(path.dirname(LATEST_STATUS_FILE), { recursive: true });
      fs.mkdirSync(REPORTS_DIR, { recursive: true });
      fs.mkdirSync(path.dirname(RUN_LOG_FILE), { recursive: true });
      fs.writeFileSync(LATEST_STATUS_FILE, JSON.stringify(summary, null, 2) + '\n', 'utf8');
      fs.writeFileSync(path.join(REPORTS_DIR, `daily-${seDate}.md`), renderDailyReport(summary), 'utf8');
      fs.appendFileSync(
        RUN_LOG_FILE,
        JSON.stringify({
          ranAt: summary.ranAt,
          mode,
          writeAuthority: runtimeMode.writeAuthority,
          status: summary.status,
          errorsCount: errors.length,
        }) + '\n',
        'utf8'
      );
    }

    return summary;
  } finally {
    releaseLocalLock();
  }
}

async function main() {
  const args = process.argv.slice(2);
  let modeArg = args.find((a) => a.startsWith('--mode='))?.slice('--mode='.length) || 'auto';
  if (modeArg === 'auto') {
    const seHour = Number(
      new Intl.DateTimeFormat('en-GB', {
        timeZone: 'Europe/Stockholm',
        hour: '2-digit',
        hourCycle: 'h23',
      }).format(new Date())
    );
    modeArg = seHour < 13 ? 'morning' : 'afternoon';
  }
  const dryRun = args.includes('--dry-run');
  const skipSocial = args.includes('--skip-social');
  const skipGscInspect = args.includes('--no-inspect');

  const res = await runDailyOps({ mode: modeArg, dryRun, skipSocial, skipGscInspect });
  console.log(
    JSON.stringify(
      {
        status: res.status,
        mode: res.mode,
        writeAuthority: res.writeAuthority,
        allowWrites: res.allowWrites,
        gsc28d: res.gsc?.window28d,
        gscIndexed: res.gsc?.keyPageIndexing
          ? `${res.gsc.keyPageIndexing.indexedCount}/${res.gsc.keyPageIndexing.checkedCount}`
          : null,
        emailStatus: res.email?.status,
        emailProcessed: res.email?.processedCount,
        emailTasksCreated: res.email?.tasksCreated,
        neolifeEvents: res.neolifeEvents,
        officialSocial: res.officialSocial,
        errors: res.errors,
      },
      null,
      2
    )
  );
  if (res.status !== 'OK' && res.status !== 'DEFERRED_LOCK_BUSY') process.exit(1);
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  main().catch((err) => {
    console.error(JSON.stringify({ status: 'FATAL', error: err.message }));
    process.exit(1);
  });
}
