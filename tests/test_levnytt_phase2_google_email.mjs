import test from 'node:test';
import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import {
  classifyLevnyttMessage,
  checkSafeSendGuards,
  resolveSenderHeader,
  LEVNYTT_INBOX_QUERY,
} from '../scripts/levnytt-email-ops.mjs';

test('LEVNYTT_INBOX_QUERY explicitly excludes Cashbackkollen @refunder label', () => {
  assert.ok(LEVNYTT_INBOX_QUERY.includes('-label:@refunder'));
});

test('classifyLevnyttMessage strictly isolates Cashbackkollen @refunder messages', () => {
  const res = classifyLevnyttMessage({
    from: 'Refunder <noreply@refunder.se>',
    subject: 'Dubbel återbäring i helgen',
    labelNames: ['@refunder'],
  });
  assert.equal(res.category, 'cashbackkollen_excluded');
  assert.equal(res.action, 'skip_isolated');
});

test('classifyLevnyttMessage classifies NeoLife order confirmation, events, social noise, and consumer inquiries accurately', () => {
  const ord = classifyLevnyttMessage({
    from: 'Neolife Webshop <noreply@neolifeshop.com>',
    subject: 'Orderbekräftelse #495764',
    snippet: 'Ordernummer #495764',
  });
  assert.equal(ord.category, 'neolife_order_confirmation');
  assert.equal(ord.autoClose, true);

  const ev = classifyLevnyttMessage({
    from: 'NeoLife Northern Europe <news@neolife.com>',
    subject: 'Discover NeoLife 7 januari',
    labelNames: ['neolife-northern-europe'],
  });
  assert.equal(ev.category, 'neolife_northern_europe');
  assert.equal(ev.action, 'route_to_event_automation');

  const ig = classifyLevnyttMessage({
    from: 'Instagram <follow-suggestions@mail.instagram.com>',
    subject: 'se levnytt.se i ditt flöde',
  });
  assert.equal(ig.category, 'social_platform_notification');
  assert.equal(ig.autoClose, true);

  const inq = classifyLevnyttMessage({
    from: 'Anna <anna@example.se>',
    to: 'hej@levnytt.se',
    subject: 'Fråga om Super 10 spädning',
  });
  assert.equal(inq.category, 'consumer_inquiry');
  assert.equal(inq.action, 'create_consumer_reply_task');

  const probe = classifyLevnyttMessage({
    from: 'External <test@example.com>',
    to: 'hej@levnytt.se',
    deliveredTo: 'pengsamlare@gmail.com',
    receivedHeaders: ['from mx.cloudflare.net'],
    subject: '[LevNytt-Routing-Probe 2027-01-02] Test',
  });
  assert.equal(probe.category, 'routing_probe');
  assert.equal(probe.viaCloudflare, true);

  const opt = classifyLevnyttMessage({
    from: 'Anna <anna@example.se>',
    to: 'hej@levnytt.se',
    subject: 'Avregistrera mig',
  });
  assert.equal(opt.category, 'consumer_optout');
});

test('checkSafeSendGuards enforces daily cap, 30d dedup, and opt-out blocklist', () => {
  const now = Date.parse('2027-01-03T10:00:00Z');
  assert.equal(
    checkSafeSendGuards({
      to: 'optout@example.se',
      subject: 'Svar',
      optOuts: ['optout@example.se'],
      nowMs: now,
    }).reason,
    'RECIPIENT_OPTED_OUT'
  );

  assert.equal(
    checkSafeSendGuards({
      to: 'user@example.se',
      subject: 'Svar om Omega-3',
      dedupKey: 'reply-123',
      ledgerEntries: [{ to: 'user@example.se', subject: 'Svar om Omega-3', dedupKey: 'reply-123', sentAt: '2027-01-02T10:00:00Z' }],
      nowMs: now,
    }).reason,
    'DUPLICATE_DEDUP_KEY (reply-123)'
  );

  const tenToday = Array.from({ length: 10 }, (_, i) => ({
    to: `u${i}@example.se`,
    subject: `S${i}`,
    sentAt: '2027-01-03T08:00:00Z',
  }));
  assert.ok(
    checkSafeSendGuards({
      to: 'u11@example.se',
      subject: 'New',
      ledgerEntries: tenToday,
      nowMs: now,
    }).reason.startsWith('DAILY_CAP_REACHED')
  );
});

test('resolveSenderHeader prefers verified hej@levnytt.se alias and falls back safely to Reply-To', () => {
  const a = resolveSenderHeader({
    sendAsAliases: [{ sendAsEmail: 'hej@levnytt.se', verificationStatus: 'accepted' }],
  });
  assert.equal(a.senderMode, 'verified_alias');
  assert.ok(a.fromHeader.includes('hej@levnytt.se'));

  const b = resolveSenderHeader({ sendAsAliases: [] });
  assert.equal(b.senderMode, 'gmail_with_reply_to_alias');
  assert.equal(b.replyToHeader, 'hej@levnytt.se');
});

test('levnytt-gsc-monitor.py Option B recovery evaluator handles floor and early exit thresholds', () => {
  const out = execFileSync(
    'python3',
    [
      '-c',
      `
import datetime as dt, json, sys
sys.path.insert(0, '/home/Yampales/levnytt-site/scripts')
import importlib.util
spec = importlib.util.spec_from_file_location('m', '/home/Yampales/levnytt-site/scripts/levnytt-gsc-monitor.py')
mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
floor_series = [
  {'date': '2027-01-01', 'impressions': 2},
  {'date': '2027-01-02', 'impressions': 3},
  {'date': '2027-01-03', 'impressions': 4},
]
r1 = mod.evaluate_option_b_recovery(floor_series, 5, dt.date(2027,1,3), dt.date(2027,1,5))
exit_series = [
  {'date': '2027-01-06', 'impressions': 28},
  {'date': '2027-01-07', 'impressions': 30},
  {'date': '2027-01-08', 'impressions': 27},
]
r2 = mod.evaluate_option_b_recovery(exit_series, 18, dt.date(2027,1,8), dt.date(2027,1,10))
print(json.dumps({'r1': r1, 'r2': r2}))
`,
    ],
    { encoding: 'utf8' }
  );
  const { r1, r2 } = JSON.parse(out);
  assert.equal(r1.recoveryStage, 'depressed_floor');
  assert.equal(r1.earlyExitEligible, false);
  assert.equal(r2.recoveryStage, 'early_exit_eligible');
  assert.equal(r2.earlyExitEligible, true);
  assert.equal(r2.recoverySignals.length, 2);
});
