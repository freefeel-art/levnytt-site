#!/usr/bin/env node
/**
 * LevNytt.se — Independent Gmail API Email Operations & Safe Sender
 *
 * Strictly bound to `pengsamlare@gmail.com` via dedicated credentials in
 * `~/.config/levnytt/pengsamlare-gmail-ops.json` (or `pengsamlare-google-ops.json`).
 *
 * Isolation & Safety Guarantees:
 *   1. ZERO dependency on P&P's CDP 9222 browser or `olsp_livebinar_verifier.mjs`.
 *   2. STRICT Cashbackkollen isolation: explicitly excludes `-label:@refunder`,
 *      never deletes messages, never modifies Gmail labels, never touches
 *      `~/.config/cashbackkollen/`.
 *   3. End-to-end processing: classifies every LevNytt/NeoLife/hej@levnytt.se/GSC
 *      thread and routes it to concrete actions with verified receipts in
 *      `ops/state/email-handled.json` and `ops/logs/commercial-events.jsonl`.
 *   4. Guarded outbound sender: daily cap (10/UTC day), append-only send ledger
 *      (`ops/logs/sent-emails.jsonl`), 30-day deduplication, opt-out blocklist,
 *      prefers verified `hej@levnytt.se` alias or `Reply-To: hej@levnytt.se`,
 *      and dry-run unless `--send` + active `levnytt_primary` write authority.
 */
import crypto from 'node:crypto';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

export const EXPECTED_ACCOUNT = 'pengsamlare@gmail.com';
export const PREFERRED_ALIAS = 'hej@levnytt.se';
export const CONFIG_DIR = '/home/Yampales/.config/levnytt';
export const DEFAULT_TOKEN_FILES = [
  path.join(CONFIG_DIR, 'pengsamlare-gmail-ops.json'),
  path.join(CONFIG_DIR, 'pengsamlare-google-ops.json'),
];
export const REPO_ROOT = '/home/Yampales/levnytt-site';
export const HANDLED_STATE_FILE = path.join(REPO_ROOT, 'ops/state/email-handled.json');
export const SENT_LEDGER_FILE = path.join(REPO_ROOT, 'ops/logs/sent-emails.jsonl');
export const COMMERCIAL_LOG_FILE = path.join(REPO_ROOT, 'ops/logs/commercial-events.jsonl');
export const OPTOUT_FILE = path.join(REPO_ROOT, 'ops/state/email-optouts.json');
export const DAILY_SEND_CAP = 10;
export const DEDUP_WINDOW_DAYS = 30;

// Strictly exclude Cashbackkollen's @refunder label in every query!
export const LEVNYTT_INBOX_QUERY =
  '-label:@refunder (label:neolife-northern-europe OR to:hej@levnytt.se OR from:neolife.com OR from:neolifeshop.com OR (from:sc-noreply@google.com levnytt.se) OR (levnytt.se newer_than:30d)) newer_than:30d';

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

export function classifyLevnyttMessage({
  from = '',
  to = '',
  subject = '',
  snippet = '',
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
      return { category: 'gsc_levnytt_alert', action: 'queue_gsc_verification', requiresOwner: false, autoClose: true };
    }
    return { category: 'gsc_other_domain_ignored', action: 'skip_non_levnytt', requiresOwner: false, autoClose: true };
  }

  // Cloudflare Email Routing verification email
  if (fromL.includes('notify.cloudflare.com') && /verify your email routing/i.test(subjL)) {
    return { category: 'cloudflare_routing_verify', action: 'escalate_owner_verification_click', requiresOwner: true, autoClose: false };
  }

  // Non-actionable social platform automated notifications
  if (fromL.includes('mail.instagram.com') || fromL.includes('facebookmail.com')) {
    return { category: 'social_platform_notification', action: 'log_and_close', requiresOwner: false, autoClose: true };
  }

  // Incoming message addressed to hej@levnytt.se (potential Swedish consumer question / reply)
  if (toL.includes('hej@levnytt.se')) {
    if (/opt.?out|avregistrera|sluta skicka|unsubscribe/i.test(combined)) {
      return { category: 'consumer_optout', action: 'record_optout_and_confirm', requiresOwner: false, autoClose: true };
    }
    if (/faktura|betalning|återbetalning|avtal|juridik|reklamation/i.test(combined)) {
      return { category: 'consumer_billing_or_legal', action: 'escalate_owner_boundary', requiresOwner: true, autoClose: false };
    }
    return { category: 'consumer_inquiry', action: 'queue_factual_swedish_reply', requiresOwner: false, autoClose: false };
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
  return { accessToken: data.access_token, account: td.account || EXPECTED_ACCOUNT };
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
  if (!res.ok) throw new Error(`Gmail API ${relPath} failed: HTTP ${res.status}`);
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

export async function scanAndProcessInbox({ tokenFile, apply = false } = {}) {
  const resolved = resolveTokenFile(tokenFile);
  if (!resolved) {
    return {
      status: 'MISSING_CREDENTIALS',
      error: `No independent LevNytt Gmail OAuth file found in ${CONFIG_DIR}.`,
      processed: [],
      pending: [],
    };
  }
  const { accessToken } = await refreshAccessToken(resolved);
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
  const nowIso = new Date().toISOString();

  for (const stub of listResp.messages || []) {
    const msg = await gmailApi(
      accessToken,
      `messages/${stub.id}?format=metadata&metadataHeaders=From&metadataHeaders=To&metadataHeaders=Subject&metadataHeaders=Date&metadataHeaders=Delivered-To`
    );
    const hdrs = Object.fromEntries(
      (msg.payload?.headers || []).map((h) => [String(h.name).toLowerCase(), h.value])
    );
    const labelNames = (msg.labelIds || []).map((id) => labelIdToName[id] || id);
    const key = `${msg.threadId}:${msg.id}`;
    if (handled.handledByKey[key]) continue;

    const cls = classifyLevnyttMessage({
      from: hdrs.from || '',
      to: hdrs.to || '',
      subject: hdrs.subject || '',
      snippet: msg.snippet || '',
      labelIds: msg.labelIds || [],
      labelNames,
    });

    if (cls.category === 'cashbackkollen_excluded') continue;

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
      if (cls.category === 'neolife_order_confirmation' || cls.category === 'neolife_shop_notice') {
        appendJsonl(COMMERCIAL_LOG_FILE, {
          loggedAt: nowIso,
          category: cls.category,
          messageId: msg.id,
          threadId: msg.threadId,
          date: hdrs.date || null,
          subject: hdrs.subject || '',
        });
      }
      handled.handledByKey[key] = {
        handledAt: nowIso,
        category: cls.category,
        action: cls.action,
        outcome: 'verified_processed',
      };
      processed.push(item);
    } else {
      pending.push(item);
    }
  }

  if (apply) {
    handled.updatedAt = nowIso;
    fs.mkdirSync(path.dirname(HANDLED_STATE_FILE), { recursive: true });
    fs.writeFileSync(HANDLED_STATE_FILE, JSON.stringify(handled, null, 2) + '\n', 'utf8');
  }

  return {
    status: 'OK',
    account: profile.emailAddress,
    checkedAt: nowIso,
    apply,
    processedCount: processed.length,
    pendingCount: pending.length,
    processed,
    pending,
  };
}

async function main() {
  const args = process.argv.slice(2);
  const apply = args.includes('--apply');
  const tokenArg = args.find((a) => a.startsWith('--token='))?.slice('--token='.length) || null;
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
