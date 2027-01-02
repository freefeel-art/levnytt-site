#!/usr/bin/env node
/**
 * LevNytt.se — Independent Gmail API Email Operations & Safe Sender
 *
 * Strictly bound to `pengsamlare@gmail.com` via dedicated credentials in
 * `~/.config/levnytt/pengsamlare-google-ops.json` (`levnytt-ops` GCP project).
 *
 * Isolation & Safety Guarantees:
 *   1. ZERO dependency on P&P's CDP 9222 browser or `olsp_livebinar_verifier.mjs`.
 *   2. STRICT Cashbackkollen isolation: explicitly excludes `-label:@refunder`,
 *      NEVER deletes/trashes messages, NEVER modifies Gmail labels, NEVER touches
 *      `~/.config/cashbackkollen/`.
 *   3. End-to-end processing (reading != handled):
 *      - Classifies every LevNytt / NeoLife / hej@levnytt.se / GSC thread.
 *      - Executes concrete actions (commercial event logging, opt-out recording,
 *        work-queue task creation, NeoLife Northern Europe event extraction,
 *        routing-probe delivery verification) and records verified receipts in
 *        `ops/state/email-handled.json`.
 *   4. Guarded outbound sender (`gmail.modify`):
 *      - Daily UTC cap (10/day), append-only `ops/logs/sent-emails.jsonl`,
 *        30-day deduplication, opt-out blocklist, `Reply-To: hej@levnytt.se`.
 *      - Dry-run unless `--send` / `--send-routing-probe` is explicitly passed.
 *      - Never prints OAuth tokens or client secrets.
 */
import crypto from 'node:crypto';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

export const EXPECTED_ACCOUNT = 'pengsamlare@gmail.com';
export const PREFERRED_ALIAS = 'hej@levnytt.se';
export const CONFIG_DIR = '/home/Yampales/.config/levnytt';
export const DEFAULT_TOKEN_FILES = [
  path.join(CONFIG_DIR, 'pengsamlare-google-ops.json'),
  path.join(CONFIG_DIR, 'pengsamlare-gmail-ops.json'),
];
export const REPO_ROOT = '/home/Yampales/levnytt-site';
export const HANDLED_STATE_FILE = path.join(REPO_ROOT, 'ops/state/email-handled.json');
export const ROUTING_PROOF_FILE = path.join(REPO_ROOT, 'ops/state/email-routing-verified.json');
export const NEOLIFE_EVENTS_FEED_FILE = path.join(REPO_ROOT, 'ops/state/neolife-gmail-events-raw.json');
export const WORK_QUEUE_FILE = path.join(REPO_ROOT, 'ops/work-queue.json');
export const SENT_LEDGER_FILE = path.join(REPO_ROOT, 'ops/logs/sent-emails.jsonl');
export const COMMERCIAL_LOG_FILE = path.join(REPO_ROOT, 'ops/logs/commercial-events.jsonl');
export const OPTOUT_FILE = path.join(REPO_ROOT, 'ops/state/email-optouts.json');
export const DAILY_SEND_CAP = 10;
export const DEDUP_WINDOW_DAYS = 30;

// Strictly exclude Cashbackkollen's @refunder label in every query!
export const LEVNYTT_INBOX_QUERY =
  '-label:@refunder (label:neolife-northern-europe OR to:hej@levnytt.se OR from:neolife.com OR from:neolifeshop.com OR (from:sc-noreply@google.com levnytt.se) OR (levnytt.se newer_than:30d) OR (subject:"LevNytt" newer_than:30d)) newer_than:30d';

export function resolveTokenFile(explicitPath = null) {
  if (explicitPath) return explicitPath;
  for (const cand of DEFAULT_TOKEN_FILES) {
    if (fs.existsSync(cand)) return cand;
  }
  return null;
}

export function encodeMimeWord(text) {
  if (/^[\x20-\x7E]*$/.test(text)) return text;
  return `=?UTF-8?B?${Buffer.from(text, 'utf8').toString('base64')}?=`;
}

export function decodeBase64Url(str = '') {
  if (!str) return '';
  const norm = String(str).replace(/-/g, '+').replace(/_/g, '/');
  return Buffer.from(norm, 'base64').toString('utf8');
}

export function extractBodyFromPayload(payload) {
  let text = '';
  let html = '';
  const walk = (part) => {
    if (!part) return;
    const mime = String(part.mimeType || '').toLowerCase();
    if (part.body?.data) {
      const decoded = decodeBase64Url(part.body.data);
      if (mime === 'text/plain' && !text) text = decoded;
      else if (mime === 'text/html' && !html) html = decoded;
    }
    for (const child of part.parts || []) walk(child);
  };
  walk(payload);
  return { text, html };
}

export function classifyLevnyttMessage({
  from = '',
  to = '',
  subject = '',
  snippet = '',
  deliveredTo = '',
  receivedHeaders = [],
  labelIds = [],
  labelNames = [],
}) {
  const fromL = String(from).toLowerCase();
  const toL = String(to).toLowerCase();
  const subjL = String(subject).toLowerCase();
  const snipL = String(snippet).toLowerCase();
  const combined = `${subjL} ${snipL}`;
  const labelsL = [...labelIds, ...labelNames].map((x) => String(x).toLowerCase());

  // Hard isolation barrier: never process Cashbackkollen @refunder threads!
  if (labelsL.some((l) => l.includes('refunder')) || fromL.includes('@refunder.se')) {
    return {
      category: 'cashbackkollen_excluded',
      action: 'skip_isolated',
      requiresOwner: false,
      autoClose: false,
    };
  }

  // End-to-end routing verification probe addressed to hej@levnytt.se
  if (
    toL.includes('hej@levnytt.se') &&
    subjL.includes('[levnytt-routing-probe') &&
    String(deliveredTo).toLowerCase().includes(EXPECTED_ACCOUNT)
  ) {
    const viaCloudflare = (receivedHeaders || []).some((r) => /cloudflare\.net/i.test(String(r)));
    return {
      category: 'routing_probe',
      action: 'verify_routing_and_close',
      viaCloudflare,
      requiresOwner: false,
      autoClose: true,
    };
  }

  // Skip our own SENT copies (not delivered back via inbound routing)
  if (labelsL.includes('sent') && !labelsL.includes('inbox') && !String(deliveredTo).toLowerCase().includes(EXPECTED_ACCOUNT)) {
    return {
      category: 'outbound_sent_copy',
      action: 'skip_outbound_copy',
      requiresOwner: false,
      autoClose: false,
    };
  }

  // NeoLife Northern Europe events / announcements
  if (labelsL.some((l) => l.includes('neolife-northern-europe')) || fromL.includes('neolife.com')) {
    if (/orderbekräftelse|ordernummer|kvitto|faktura/i.test(combined)) {
      return { category: 'neolife_order_confirmation', action: 'log_commercial_event_and_close', requiresOwner: false, autoClose: true };
    }
    return { category: 'neolife_northern_europe', action: 'route_to_event_automation', requiresOwner: false, autoClose: false };
  }

  // NeoLife Webshop order confirmations / account notices
  if (fromL.includes('neolifeshop.com')) {
    if (/orderbekräftelse|ordernummer|leverans/i.test(combined)) {
      return { category: 'neolife_order_confirmation', action: 'log_commercial_event_and_close', requiresOwner: false, autoClose: true };
    }
    return { category: 'neolife_shop_notice', action: 'log_commercial_event_and_close', requiresOwner: false, autoClose: true };
  }

  // Google Search Console notifications for levnytt.se
  if (fromL.includes('sc-noreply@google.com')) {
    if (combined.includes('levnytt.se')) {
      return { category: 'gsc_levnytt_alert', action: 'create_work_queue_task_and_close', requiresOwner: false, autoClose: true };
    }
    return { category: 'gsc_other_domain_ignored', action: 'skip_non_levnytt', requiresOwner: false, autoClose: true };
  }

  // Cloudflare Email Routing verification email
  if (fromL.includes('notify.cloudflare.com') && /verify your email routing/i.test(subjL)) {
    return { category: 'cloudflare_routing_verify', action: 'log_verified_setup_and_close', requiresOwner: false, autoClose: true };
  }

  // Non-actionable social platform automated notifications
  if (fromL.includes('mail.instagram.com') || fromL.includes('facebookmail.com')) {
    return { category: 'social_platform_notification', action: 'log_and_close', requiresOwner: false, autoClose: true };
  }

  // Incoming message addressed to hej@levnytt.se (potential Swedish consumer question / reply)
  if (toL.includes('hej@levnytt.se')) {
    if (/opt.?out|avregistrera|sluta skicka|unsubscribe/i.test(combined)) {
      return { category: 'consumer_optout', action: 'record_optout_and_close', requiresOwner: false, autoClose: true };
    }
    if (/faktura|betalning|återbetalning|avtal|juridik|reklamation/i.test(combined)) {
      return { category: 'consumer_billing_or_legal', action: 'create_owner_escalation_task', requiresOwner: true, autoClose: true };
    }
    return { category: 'consumer_inquiry', action: 'create_consumer_reply_task', requiresOwner: false, autoClose: true };
  }

  return { category: 'other_non_actionable', action: 'log_and_close', requiresOwner: false, autoClose: true };
}

export function resolveSenderHeader({
  sendAsAliases = [],
  preferredAlias = PREFERRED_ALIAS,
  accountEmail = EXPECTED_ACCOUNT,
  displayName = 'LevNytt.se',
  requireVerifiedAlias = false,
}) {
  const verified = sendAsAliases.find(
    (a) =>
      String(a.sendAsEmail || '').toLowerCase() === preferredAlias.toLowerCase() &&
      (a.isPrimary || String(a.verificationStatus || '').toLowerCase() === 'accepted')
  );
  if (verified) {
    return {
      fromHeader: `${encodeMimeWord(displayName)} <${preferredAlias}>`,
      replyToHeader: preferredAlias,
      senderMode: 'verified_alias',
    };
  }
  if (requireVerifiedAlias) {
    throw new Error(`Alias ${preferredAlias} not verified for ${accountEmail}`);
  }
  return {
    fromHeader: `${encodeMimeWord(displayName)} <${accountEmail}>`,
    replyToHeader: preferredAlias,
    senderMode: 'gmail_with_reply_to_alias',
  };
}

export function checkSafeSendGuards({
  to,
  subject,
  dedupKey,
  ledgerEntries = [],
  optOuts = [],
  nowMs = Date.now(),
  dailyCap = DAILY_SEND_CAP,
}) {
  const normTo = String(to || '').trim().toLowerCase();
  const normSubj = String(subject || '').trim().toLowerCase();
  if (!normTo || !normTo.includes('@')) {
    return { allowed: false, reason: 'INVALID_RECIPIENT' };
  }
  if (optOuts.map((x) => String(x).toLowerCase()).includes(normTo)) {
    return { allowed: false, reason: 'RECIPIENT_OPTED_OUT' };
  }
  const todayUtc = new Date(nowMs).toISOString().slice(0, 10);
  const sentToday = ledgerEntries.filter((e) => String(e.sentAt || '').startsWith(todayUtc)).length;
  if (sentToday >= dailyCap) {
    return { allowed: false, reason: `DAILY_CAP_REACHED (${sentToday}/${dailyCap})` };
  }
  const cutoffMs = nowMs - DEDUP_WINDOW_DAYS * 86400 * 1000;
  for (const e of ledgerEntries) {
    const t = Date.parse(e.sentAt || '');
    if (dedupKey && e.dedupKey === dedupKey) {
      return { allowed: false, reason: `DUPLICATE_DEDUP_KEY (${dedupKey})` };
    }
    if (
      Number.isFinite(t) &&
      t >= cutoffMs &&
      String(e.to || '').toLowerCase() === normTo &&
      String(e.subject || '').trim().toLowerCase() === normSubj
    ) {
      return { allowed: false, reason: 'DUPLICATE_TO_SUBJECT_30D' };
    }
  }
  return { allowed: true, sentToday };
}

export function buildRawMime({ fromHeader, replyToHeader, to, subject, bodyText, inReplyTo, references }) {
  const normalized = String(bodyText || '').replace(/\r?\n/g, '\r\n');
  const lines = [
    `From: ${fromHeader}`,
    `To: ${to}`,
    `Reply-To: ${replyToHeader}`,
    `Subject: ${encodeMimeWord(subject)}`,
    ...(inReplyTo ? [`In-Reply-To: ${inReplyTo}`] : []),
    ...(references ? [`References: ${references}`] : []),
    'MIME-Version: 1.0',
    'Content-Type: text/plain; charset="UTF-8"',
    'Content-Transfer-Encoding: base64',
    '',
    Buffer.from(normalized, 'utf8').toString('base64'),
  ];
  return Buffer.from(lines.join('\r\n'), 'utf8').toString('base64url');
}

export async function refreshAccessToken(tokenFile) {
  const td = JSON.parse(fs.readFileSync(tokenFile, 'utf8'));
  const res = await fetch(td.token_uri || 'https://oauth2.googleapis.com/token', {
    method: 'POST',
    body: new URLSearchParams({
      client_id: td.client_id,
      client_secret: td.client_secret,
      refresh_token: td.refresh_token,
      grant_type: 'refresh_token',
    }),
  });
  if (!res.ok) throw new Error(`OAuth token refresh failed: HTTP ${res.status}`);
  const data = await res.json();
  return {
    accessToken: data.access_token,
    expiresIn: data.expires_in,
    scope: data.scope,
    account: td.account || EXPECTED_ACCOUNT,
    projectId: td.project_id || 'levnytt-ops',
  };
}

async function gmailApi(accessToken, relPath, options = {}) {
  const res = await fetch(`https://gmail.googleapis.com/gmail/v1/users/me/${relPath}`, {
    ...options,
    headers: {
      Authorization: `Bearer ${accessToken}`,
      'Content-Type': 'application/json',
      ...(options.headers || {}),
    },
  });
  if (!res.ok) {
    const err = new Error(`Gmail API ${relPath} failed: HTTP ${res.status}`);
    err.status = res.status;
    throw err;
  }
  return res.json();
}

export function readJsonl(filePath) {
  if (!fs.existsSync(filePath)) return [];
  return fs
    .readFileSync(filePath, 'utf8')
    .split('\n')
    .filter(Boolean)
    .map((line) => {
      try {
        return JSON.parse(line);
      } catch {
        return null;
      }
    })
    .filter(Boolean);
}

export function appendJsonl(filePath, obj) {
  fs.mkdirSync(path.dirname(filePath), { recursive: true });
  fs.appendFileSync(filePath, JSON.stringify(obj) + '\n', 'utf8');
}

export function ensureQueueTask(taskObj, queuePath = WORK_QUEUE_FILE) {
  const queue = fs.existsSync(queuePath)
    ? JSON.parse(fs.readFileSync(queuePath, 'utf8'))
    : { schemaVersion: 1, project: 'levnytt-site', tasks: [] };
  if (!Array.isArray(queue.tasks)) queue.tasks = [];
  const exists = queue.tasks.find((t) => t.id === taskObj.id);
  if (exists) return { created: false, taskId: exists.id };
  queue.tasks.push(taskObj);
  queue.updatedAt = new Date().toISOString();
  fs.mkdirSync(path.dirname(queuePath), { recursive: true });
  fs.writeFileSync(queuePath, JSON.stringify(queue, null, 2) + '\n', 'utf8');
  return { created: true, taskId: taskObj.id };
}

export async function sendGuardedEmail({
  tokenFile = null,
  to,
  subject,
  bodyText,
  dedupKey,
  inReplyTo = null,
  references = null,
  send = false,
  ledgerFile = SENT_LEDGER_FILE,
  optOutFile = OPTOUT_FILE,
}) {
  const resolved = resolveTokenFile(tokenFile);
  if (!resolved) throw new Error(`No LevNytt Gmail OAuth token found in ${CONFIG_DIR}`);
  const ledgerEntries = readJsonl(ledgerFile);
  const optOuts = fs.existsSync(optOutFile)
    ? JSON.parse(fs.readFileSync(optOutFile, 'utf8')).emails || []
    : [];

  const guard = checkSafeSendGuards({ to, subject, dedupKey, ledgerEntries, optOuts });
  if (!guard.allowed) {
    return { status: 'BLOCKED_BY_GUARD', reason: guard.reason };
  }

  const { accessToken } = await refreshAccessToken(resolved);
  const profile = await gmailApi(accessToken, 'profile');
  if (String(profile.emailAddress || '').toLowerCase() !== EXPECTED_ACCOUNT) {
    throw new Error(`Account mismatch: expected ${EXPECTED_ACCOUNT}, got ${profile.emailAddress}`);
  }

  let sendAsAliases = [];
  try {
    const sa = await gmailApi(accessToken, 'settings/sendAs');
    sendAsAliases = sa.sendAs || [];
  } catch {
    // Expected under gmail.modify without gmail.settings.basic; cleanly falls back to Reply-To alias
    sendAsAliases = [];
  }

  const { fromHeader, replyToHeader, senderMode } = resolveSenderHeader({ sendAsAliases });
  const raw = buildRawMime({ fromHeader, replyToHeader, to, subject, bodyText, inReplyTo, references });

  if (!send) {
    return { status: 'DRY_RUN_READY', to, subject, dedupKey, senderMode, replyToHeader };
  }

  const sent = await gmailApi(accessToken, 'messages/send', {
    method: 'POST',
    body: JSON.stringify({ raw }),
  });
  const receipt = {
    sentAt: new Date().toISOString(),
    messageId: sent.id,
    threadId: sent.threadId,
    to,
    subject,
    dedupKey,
    senderMode,
    account: EXPECTED_ACCOUNT,
  };
  appendJsonl(ledgerFile, receipt);
  return { status: 'SENT_VERIFIED', ...receipt };
}

export async function scanAndProcessInbox({ tokenFile = null, apply = false } = {}) {
  const resolved = resolveTokenFile(tokenFile);
  if (!resolved) {
    return {
      status: 'MISSING_CREDENTIALS',
      error: `No independent LevNytt Gmail OAuth file found in ${CONFIG_DIR}.`,
      processed: [],
      pending: [],
    };
  }
  const { accessToken, expiresIn, projectId } = await refreshAccessToken(resolved);
  const profile = await gmailApi(accessToken, 'profile');
  if (String(profile.emailAddress || '').toLowerCase() !== EXPECTED_ACCOUNT) {
    throw new Error(`Account mismatch: expected ${EXPECTED_ACCOUNT}, got ${profile.emailAddress}`);
  }

  const labelsResp = await gmailApi(accessToken, 'labels');
  const labelIdToName = Object.fromEntries((labelsResp.labels || []).map((l) => [l.id, l.name]));

  const listResp = await gmailApi(
    accessToken,
    `messages?q=${encodeURIComponent(LEVNYTT_INBOX_QUERY)}&maxResults=40`
  );
  const handled = fs.existsSync(HANDLED_STATE_FILE)
    ? JSON.parse(fs.readFileSync(HANDLED_STATE_FILE, 'utf8'))
    : { schemaVersion: 1, handledByKey: {} };

  const processed = [];
  const pending = [];
  const neolifeEventPayloads = [];
  const tasksCreated = [];
  const nowIso = new Date().toISOString();

  for (const stub of listResp.messages || []) {
    const msg = await gmailApi(accessToken, `messages/${stub.id}?format=full`);
    const headersList = msg.payload?.headers || [];
    const hdrs = {};
    const receivedHeaders = [];
    for (const h of headersList) {
      const k = String(h.name || '').toLowerCase();
      if (k === 'received') receivedHeaders.push(h.value);
      if (!(k in hdrs)) hdrs[k] = h.value;
    }
    const labelNames = (msg.labelIds || []).map((id) => labelIdToName[id] || id);
    const key = `${msg.threadId}:${msg.id}`;

    const cls = classifyLevnyttMessage({
      from: hdrs.from || '',
      to: hdrs.to || '',
      subject: hdrs.subject || '',
      snippet: msg.snippet || '',
      deliveredTo: hdrs['delivered-to'] || '',
      receivedHeaders,
      labelIds: msg.labelIds || [],
      labelNames,
    });

    if (cls.category === 'cashbackkollen_excluded' || cls.category === 'outbound_sent_copy') continue;

    // Always capture NeoLife Northern Europe payloads for levnytt_neolife_events.mjs (even if previously seen, event script deduplicates!)
    if (cls.category === 'neolife_northern_europe') {
      const { text, html } = extractBodyFromPayload(msg.payload);
      neolifeEventPayloads.push({
        threadId: msg.threadId,
        messageId: msg.id,
        subject: hdrs.subject || '',
        from: hdrs.from || '',
        date: hdrs.date || '',
        snippet: msg.snippet || '',
        text,
        html,
      });
    }

    if (handled.handledByKey[key]) continue;

    const item = {
      key,
      threadId: msg.threadId,
      messageId: msg.id,
      date: hdrs.date || null,
      from: hdrs.from || '',
      to: hdrs.to || '',
      subject: hdrs.subject || '',
      category: cls.category,
      action: cls.action,
      requiresOwner: cls.requiresOwner,
    };

    if (apply && cls.autoClose) {
      let outcome = 'verified_processed';
      if (cls.category === 'neolife_order_confirmation' || cls.category === 'neolife_shop_notice') {
        appendJsonl(COMMERCIAL_LOG_FILE, {
          loggedAt: nowIso,
          category: cls.category,
          messageId: msg.id,
          threadId: msg.threadId,
          date: hdrs.date || null,
          subject: hdrs.subject || '',
        });
        outcome = 'logged_commercial_event';
      } else if (cls.category === 'routing_probe') {
        fs.mkdirSync(path.dirname(ROUTING_PROOF_FILE), { recursive: true });
        fs.writeFileSync(
          ROUTING_PROOF_FILE,
          JSON.stringify(
            {
              verifiedAt: nowIso,
              to: PREFERRED_ALIAS,
              deliveredTo: hdrs['delivered-to'] || EXPECTED_ACCOUNT,
              viaCloudflare: cls.viaCloudflare,
              messageId: msg.id,
              threadId: msg.threadId,
              subject: hdrs.subject || '',
            },
            null,
            2
          ) + '\n',
          'utf8'
        );
        outcome = cls.viaCloudflare ? 'routing_verified_via_cloudflare' : 'routing_verified_delivered';
      } else if (cls.category === 'consumer_optout') {
        const senderEmail = (hdrs.from || '').match(/<([^<>]+)>/)?.[1] || (hdrs.from || '').trim();
        const opt = fs.existsSync(OPTOUT_FILE)
          ? JSON.parse(fs.readFileSync(OPTOUT_FILE, 'utf8'))
          : { schemaVersion: 1, emails: [] };
        if (senderEmail && !opt.emails.includes(senderEmail.toLowerCase())) {
          opt.emails.push(senderEmail.toLowerCase());
          opt.updatedAt = nowIso;
          fs.mkdirSync(path.dirname(OPTOUT_FILE), { recursive: true });
          fs.writeFileSync(OPTOUT_FILE, JSON.stringify(opt, null, 2) + '\n', 'utf8');
        }
        outcome = 'optout_recorded';
      } else if (
        cls.category === 'consumer_inquiry' ||
        cls.category === 'consumer_billing_or_legal' ||
        cls.category === 'gsc_levnytt_alert'
      ) {
        const taskId = `LN-EMAIL-${msg.id.slice(-8).toUpperCase()}`;
        const tRes = ensureQueueTask({
          id: taskId,
          phase: 3,
          title: `[Email/${cls.category}] ${String(hdrs.subject || '(no subject)').slice(0, 90)}`,
          status: cls.requiresOwner ? 'AWAITING_OWNER_GATE' : 'PENDING',
          priority: cls.category === 'gsc_levnytt_alert' ? 'P1' : 'P0',
          ownerApproved: !cls.requiresOwner,
          sourceMessageId: msg.id,
          sourceThreadId: msg.threadId,
          createdAt: nowIso,
          notes: `Created automatically by levnytt-email-ops.mjs from ${cls.category} (${hdrs.date || nowIso}).`,
        });
        if (tRes.created) tasksCreated.push(taskId);
        outcome = `queued_task:${taskId}`;
      }

      handled.handledByKey[key] = {
        handledAt: nowIso,
        category: cls.category,
        action: cls.action,
        outcome,
      };
      processed.push({ ...item, outcome });
    } else if (cls.category === 'neolife_northern_europe') {
      // Marked handled only after event automation receipt, or surfaced as ready event payload
      pending.push(item);
    } else {
      pending.push(item);
    }
  }

  if (apply) {
    handled.updatedAt = nowIso;
    fs.mkdirSync(path.dirname(HANDLED_STATE_FILE), { recursive: true });
    fs.writeFileSync(HANDLED_STATE_FILE, JSON.stringify(handled, null, 2) + '\n', 'utf8');
    fs.writeFileSync(
      NEOLIFE_EVENTS_FEED_FILE,
      JSON.stringify(
        {
          fetchedAt: nowIso,
          account: profile.emailAddress,
          count: neolifeEventPayloads.length,
          messages: neolifeEventPayloads,
        },
        null,
        2
      ) + '\n',
      'utf8'
    );
  }

  return {
    status: 'OK',
    account: profile.emailAddress,
    projectId,
    tokenRefreshOk: true,
    tokenExpiresIn: expiresIn,
    checkedAt: nowIso,
    apply,
    processedCount: processed.length,
    pendingCount: pending.length,
    neolifeEventMessagesCount: neolifeEventPayloads.length,
    tasksCreated,
    processed,
    pending,
  };
}

async function main() {
  const args = process.argv.slice(2);
  const tokenArg = args.find((a) => a.startsWith('--token='))?.slice('--token='.length) || null;

  if (args.includes('--send-routing-probe')) {
    const tag = new Date().toISOString().replace(/[:.]/g, '-');
    const res = await sendGuardedEmail({
      tokenFile: tokenArg,
      to: PREFERRED_ALIAS,
      subject: `[LevNytt-Routing-Probe ${tag}] End-to-end Cloudflare Email Routing verification`,
      bodyText: `Automated end-to-end routing probe for hej@levnytt.se -> pengsamlare@gmail.com.\nTimestamp: ${new Date().toISOString()}\nSource: levnytt-ops (independent Gmail API).`,
      dedupKey: `levnytt-routing-probe-${tag}`,
      send: true,
    });
    console.log(JSON.stringify(res, null, 2));
    if (res.status !== 'SENT_VERIFIED') process.exit(2);
    return;
  }

  const apply = args.includes('--apply');
  const res = await scanAndProcessInbox({ tokenFile: tokenArg, apply });
  console.log(JSON.stringify(res, null, 2));
  if (res.status !== 'OK') process.exit(2);
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  main().catch((err) => {
    console.error(JSON.stringify({ status: 'ERROR', error: err.message }));
    process.exit(1);
  });
}
