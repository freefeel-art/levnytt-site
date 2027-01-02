import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import {
  acquireLocalLock,
  releaseLocalLock,
  readRuntimeMode,
  extractHtmlLinksAndImages,
  syncGmailFeedToEventsState,
  renderDailyReport,
} from '../scripts/levnytt-autonomous-ops.mjs';

test('single-writer runtime-mode defaults fail-closed to shadow_readonly', () => {
  const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'ln-mode-'));
  try {
    const missing = readRuntimeMode(path.join(tmp, 'missing.json'));
    assert.equal(missing.writeAuthority, 'shadow_readonly');
    assert.equal(missing.isPrimaryWriter, false);

    const primaryFile = path.join(tmp, 'mode.json');
    fs.writeFileSync(primaryFile, JSON.stringify({ writeAuthority: 'levnytt_primary' }));
    const prim = readRuntimeMode(primaryFile);
    assert.equal(prim.writeAuthority, 'levnytt_primary');
    assert.equal(prim.isPrimaryWriter, true);
  } finally {
    fs.rmSync(tmp, { recursive: true, force: true });
  }
});

test('local operation lock prevents concurrent double-runs and recovers stale locks', () => {
  const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'ln-lock-'));
  const lockFile = path.join(tmp, '.levnytt.operation-lock');
  try {
    const first = acquireLocalLock(lockFile);
    assert.equal(first.acquired, true);
    const second = acquireLocalLock(lockFile);
    assert.equal(second.acquired, false);
    assert.ok(second.reason.startsWith('LOCK_HELD_BY_PID_'));
    releaseLocalLock(lockFile);

    // Simulate stale dead PID lock
    fs.writeFileSync(lockFile, JSON.stringify({ pid: 999999, startedAt: '2026-01-01T00:00:00Z' }));
    const recovered = acquireLocalLock(lockFile);
    assert.equal(recovered.acquired, true);
    releaseLocalLock(lockFile);
  } finally {
    fs.rmSync(tmp, { recursive: true, force: true });
  }
});

test('extractHtmlLinksAndImages and syncGmailFeedToEventsState convert Gmail API feed cleanly without CDP 9222', () => {
  const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'ln-ev-'));
  try {
    const html = `
      <div>
        <img src="https://mcusercontent.com/event-banner.png" width="1200" height="630" alt="Discover NeoLife">
        <a href="https://us02web.zoom.us/j/81452248668?pwd=abc&amp;x=1">Anslut här</a>
      </div>
    `;
    const parsed = extractHtmlLinksAndImages(html);
    assert.equal(parsed.links.length, 1);
    assert.equal(parsed.links[0].href, 'https://us02web.zoom.us/j/81452248668?pwd=abc&x=1');
    assert.equal(parsed.imgs.length, 1);
    assert.equal(parsed.imgs[0].w, 1200);

    const feedFile = path.join(tmp, 'feed.json');
    const stateFile = path.join(tmp, 'events.json');
    fs.writeFileSync(
      feedFile,
      JSON.stringify({
        messages: [
          {
            threadId: 'thr1',
            messageId: 'msg1',
            subject: '7 januari: Discover NeoLife - upptäck dina möjligheter!',
            from: 'NeoLife Northern Europe <kundservice@se.neolife.com>',
            date: 'Wed, 30 Dec 2026 13:00:31 +0000',
            text: 'Välkommen 7 januari kl 18:00. Gäster är välkomna!',
            html,
          },
        ],
      })
    );
    const synced = syncGmailFeedToEventsState({ feedFile, eventsStateFile: stateFile });
    assert.equal(synced.merged, 1);
    const saved = JSON.parse(fs.readFileSync(stateFile, 'utf8'));
    assert.equal(saved.rawThreads.thr1.source, 'levnytt_gmail_api');
    assert.equal(saved.rawThreads.thr1.links[0].href, 'https://us02web.zoom.us/j/81452248668?pwd=abc&x=1');
  } finally {
    fs.rmSync(tmp, { recursive: true, force: true });
  }
});

test('renderDailyReport includes Option B checkpoints, GSC, Gmail, and zero P&P dependency markers', () => {
  const md = renderDailyReport({
    stockholmDate: '2027-01-02',
    ranAt: '2027-01-02T19:00:00Z',
    mode: 'morning',
    writeAuthority: 'levnytt_primary',
    gsc: {
      property: 'sc-domain:levnytt.se',
      auth: { authMethod: 'levnytt_oauth_pengsamlare', account: 'pengsamlare@gmail.com' },
      window28d: { range: '2026-12-04..2026-12-31', impressions: 3729, clicks: 8, ctrPct: 0.21, position: 42.5 },
      keyPageIndexing: { indexedCount: 13, checkedCount: 13 },
      optionBRecovery: { recoveryStage: 'depressed_floor', recent3dAvgImpr: 2.5, recent3dActivePages: 5, checkpointStatus: 'pre_interim_review' },
    },
    email: { status: 'OK', account: 'pengsamlare@gmail.com', projectId: 'levnytt-ops', tokenRefreshOk: true, processedCount: 2, tasksCreated: [], pendingNonEventCount: 0 },
    emailRouting: { cloudflareStatus: 'delivered', verifiedAt: '2027-01-02T18:57:31Z', spf: 'pass', dkim: 'pass', dmarc: 'pass' },
    neolifeEvents: { merged: 23, threadsInspected: 23, publicFutureEventsCount: 1, scheduledNowCount: 0, errorsCount: 0 },
    officialSocial: { status: 'OK', applied: false, note: 'Already filled today' },
    errors: [],
  });
  assert.ok(md.includes('sc-domain:levnytt.se'));
  assert.ok(md.includes('13/13 indexed'));
  assert.ok(md.includes('levnytt-ops'));
  assert.ok(md.includes('zero P&P dependency'));
});
