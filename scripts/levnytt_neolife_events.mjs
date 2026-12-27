#!/usr/bin/env node
/**
 * LevNytt — NeoLife Northern Europe Event Automation (Owner directive 2026-12-27)
 *
 * Reads read-only Gmail snapshots from `pengsamlare@gmail.com` (`label:neolife-northern-europe`),
 * classifies public consumer/guest events vs strictly internal distributor meetings,
 * extracts official event visuals, Sweden timezone (Europe/Stockholm) dates/times,
 * and clean public join links (never personal tracking/closed links),
 * then idempotently schedules advance + reminder posts in Community Builder Social Planner
 * across Facebook (LevNytt), Instagram (levnytt.se), and Pinterest (LevNytt).
 *
 * Also handles deduplication, rescheduled times (updates existing scheduled posts),
 * and cancellations (moves scheduled event posts to draft).
 */
import fs from 'node:fs';
import path from 'node:path';
import { execFileSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';

export const LOCATION_ID = 'GSInZxexJyODz5tKWVuH';
export const USER_ID = 'Nb2SYg5e1r826zp85AU0';
export const CB_API_BASE = `https://services.leadconnectorhq.com/social-media-posting/${LOCATION_ID}`;
export const ENV_CB_PATH = '/home/Yampales/olsp-new/.env.cb';
export const DEFAULT_STATE_PATH = '/home/Yampales/olsp-new/state/levnytt-neolife-events.json';
export const EVENTS_MEDIA_DIR = '/home/Yampales/profitandprivilege-media/levnytt/neolife-official-library/events';

export const ACCOUNTS = {
  facebook: '6595a74f6d5792b1a8c99b3c_GSInZxexJyODz5tKWVuH_1300898706431018_page',
  instagram: '6b2f24ae8276351a7cc54811_GSInZxexJyODz5tKWVuH_17841425590475948',
  pinterest: '6b2ca9829037044e96a43003_GSInZxexJyODz5tKWVuH_1151232860905492964_profile',
};

export const PINTEREST_BOARDS = {
  opportunity: { id: '1151232792187766813', name: 'NeoLife Historia' },
  product: { id: '1151232792187766770', name: 'NeoLife Kosttillskott' },
  science: { id: '1151232792187766808', name: 'Vetenskap & Näring' },
  lifestyle: { id: '1151232792187766810', name: 'Hälsosam Livsstil' },
};

const SWEDISH_MONTHS = {
  januari: 1, jan: 1,
  februari: 2, feb: 2,
  mars: 3, mar: 3,
  april: 4, apr: 4,
  maj: 5,
  juni: 6, jun: 6,
  juli: 7, jul: 7,
  augusti: 8, aug: 8,
  september: 9, sep: 9, sept: 9,
  oktober: 10, okt: 10,
  november: 11, nov: 11,
  december: 12, dec: 12,
};

const INTERNAL_BLOCK_PATTERNS = [
  /veckomöte/i,
  /utmärkelsemöte/i,
  /återförsäljarmöte/i,
  /månadsstängning/i,
  /foundations of success/i,
  /leadership school/i,
  /kick[\s-]?off/i,
  /impact summit/i,
  /marrakech/i,
  /kontoret stängt/i,
  /fyradagars/i,
  /ditt exklusiva/i,
  /endast för återförsäljare/i,
  /endast återförsäljare/i,
  /distributors? only/i,
  /god jul\s*&\s*gott nytt år/i,
  /neolife gear shop/i,
];

const PUBLIC_EVENT_PATTERNS = [
  { type: 'consumer_webinar', re: /gäster är välkomna|bjud in\b/i },
  { type: 'consumer_webinar', re: /discover neolife|upptäck neolife/i },
  { type: 'livebinar', re: /webbinari|webinar|livebinar|digital presentation/i },
  { type: 'product_showcase', re: /produktpresentation|produktvisning|produktkväll/i },
  { type: 'product_launch', re: /produktlansering|ny produkt|lanseras|lansering/i },
  { type: 'official_campaign', re: /officiell kampanj|kundkampanj|konsumenterbjudande/i },
  { type: 'consumer_event', re: /kundevent|öppet möte|öppet för alla|välkommen på/i },
];

const CANCEL_PATTERNS = [
  /\binställt\b|\binställd\b|\binställda\b|\bavbokat\b|\bavbokad\b|\bcancelled\b|\bcanceled\b/i,
];

const RESCHEDULE_PATTERNS = [
  /\bny tid\b|\bnytt datum\b|\bflyttat\b|\bflyttad\b|\bändrad tid\b|\brescheduled\b|\buppdaterad tid\b/i,
];

/**
 * Compute UTC ISO string for a wall-clock time in Europe/Stockholm (handles CET/CEST accurately).
 */
export function stockholmWallTimeToUtcIso(year, month, day, hour, minute = 0) {
  const probeUtc = new Date(Date.UTC(year, month - 1, day, hour, minute, 0));
  const fmt = new Intl.DateTimeFormat('en-GB', {
    timeZone: 'Europe/Stockholm',
    year: 'numeric', month: '2-digit', day: '2-digit',
    hour: '2-digit', minute: '2-digit', second: '2-digit',
    hourCycle: 'h23',
  });
  const getParts = (d) => {
    const p = Object.fromEntries(fmt.formatToParts(d).map(x => [x.type, x.value]));
    return Date.UTC(Number(p.year), Number(p.month) - 1, Number(p.day), Number(p.hour), Number(p.minute), Number(p.second));
  };
  const desiredWallMs = Date.UTC(year, month - 1, day, hour, minute, 0);
  // Two-pass fixed-point adjustment handles DST transitions cleanly
  let candidate = probeUtc.getTime();
  for (let i = 0; i < 3; i++) {
    const wallAtCandidate = getParts(new Date(candidate));
    const diff = desiredWallMs - wallAtCandidate;
    if (diff === 0) break;
    candidate += diff;
  }
  return new Date(candidate).toISOString();
}

export function formatStockholmDate(isoOrDate) {
  const d = typeof isoOrDate === 'string' ? new Date(isoOrDate) : isoOrDate;
  const parts = Object.fromEntries(
    new Intl.DateTimeFormat('sv-SE', {
      timeZone: 'Europe/Stockholm',
      year: 'numeric', month: '2-digit', day: '2-digit',
      hour: '2-digit', minute: '2-digit', hourCycle: 'h23',
    }).formatToParts(d).map(x => [x.type, x.value])
  );
  return `${parts.year}-${parts.month}-${parts.day} ${parts.hour}:${parts.minute}`;
}

export function getStockholmDateKey(isoOrDate = new Date()) {
  const d = typeof isoOrDate === 'string' ? new Date(isoOrDate) : isoOrDate;
  const parts = Object.fromEntries(
    new Intl.DateTimeFormat('sv-SE', {
      timeZone: 'Europe/Stockholm',
      year: 'numeric', month: '2-digit', day: '2-digit',
    }).formatToParts(d).map(x => [x.type, x.value])
  );
  return `${parts.year}-${parts.month}-${parts.day}`;
}

export function parseSwedishEventDateTime(subject = '', bodyText = '', emailDateStr = '') {
  const combined = `${subject}\n${bodyText}`;
  let refDate = new Date();
  if (emailDateStr) {
    const cleaned = emailDateStr.replace(/\u202f/g, ' ');
    const parsed = Date.parse(cleaned);
    if (Number.isFinite(parsed)) refDate = new Date(parsed);
  }
  const refYear = refDate.getUTCFullYear();
  const refMonth = refDate.getUTCMonth() + 1;

  // Match e.g. "Torsdag 7 januari kl. 18:00" or "7 januari 2027 kl 18.00" or "7 januari: ..."
  const dateRe = /(\d{1,2})\s+(januari|februari|mars|april|maj|juni|juli|augusti|september|oktober|november|december|jan|feb|mar|apr|jun|jul|aug|sep|sept|okt|nov|dec)(?:\s+(\d{4}))?/i;
  const dm = combined.match(dateRe);
  if (!dm) return null;

  const day = Number(dm[1]);
  const month = SWEDISH_MONTHS[dm[2].toLowerCase()];
  let year = dm[3] ? Number(dm[3]) : refYear;
  // Year rollover (e.g. email sent in Dec 2026 about event in Jan -> 2027)
  if (!dm[3] && refMonth >= 10 && month <= 3) {
    year = refYear + 1;
  }

  // Match time: "kl. 18:00" or "kl 18.00" or "18:00 CET"
  const timeRe = /(?:kl\.?\s*)(\d{1,2})[:.](\d{2})/i;
  const tm = combined.match(timeRe);
  const hour = tm ? Number(tm[1]) : 18;
  const minute = tm ? Number(tm[2]) : 0;

  const startUtcIso = stockholmWallTimeToUtcIso(year, month, day, hour, minute);
  const monthNamesSv = [
    '', 'januari', 'februari', 'mars', 'april', 'maj', 'juni',
    'juli', 'augusti', 'september', 'oktober', 'november', 'december',
  ];
  const weekdaySv = new Intl.DateTimeFormat('sv-SE', {
    timeZone: 'Europe/Stockholm',
    weekday: 'long',
  }).format(new Date(startUtcIso));
  const weekdayCap = weekdaySv.charAt(0).toUpperCase() + weekdaySv.slice(1);

  return {
    year,
    month,
    day,
    hour,
    minute,
    dateKey: `${year}-${String(month).padStart(2, '0')}-${String(day).padStart(2, '0')}`,
    timeLocal: `${String(hour).padStart(2, '0')}:${String(minute).padStart(2, '0')}`,
    humanDateSv: `${weekdayCap} ${day} ${monthNamesSv[month]} ${year}`,
    humanDateTimeSv: `${weekdayCap} ${day} ${monthNamesSv[month]} ${year} kl. ${String(hour).padStart(2, '0')}:${String(minute).padStart(2, '0')} (svensk tid)`,
    startUtcIso,
    hasExplicitTime: Boolean(tm),
  };
}

/**
 * Extract clean public join URL (never personal list-manage/tracking/unsubscribe URLs).
 */
export function extractCleanPublicLink(bodyText = '', links = []) {
  const candidates = [];
  // 1. Direct Zoom meeting/webinar URLs in visible body text or anchor text
  const zoomRe = /https?:\/\/[a-z0-9.-]*zoom\.us\/[jw]\/[0-9]+(?:\?pwd=[A-Za-z0-9._-]+)?/gi;
  for (const m of bodyText.matchAll(zoomRe)) candidates.push({ url: m[0], priority: 1 });
  for (const l of (links || [])) {
    for (const src of [l.text || '', l.href || '']) {
      for (const m of src.matchAll(zoomRe)) candidates.push({ url: m[0], priority: 1 });
    }
  }
  // 2. Clean NeoLife public event/shop URLs (no mailchimp/personal tokens)
  const cleanPublicRe = /https?:\/\/(?:neolifeevents\.com|se\.neolifeshop\.com|youtu\.be|www\.youtube\.com|vimeo\.com)\/[^\s"'<>]+/gi;
  for (const m of bodyText.matchAll(cleanPublicRe)) candidates.push({ url: m[0], priority: 2 });
  for (const l of (links || [])) {
    const href = String(l.href || '').trim();
    if (!href) continue;
    if (/list-manage\.com|mailchi\.mp|unsubscribe|profile\?|e=[a-f0-9]{6,}|c2id=|backoffice|myoffice/i.test(href)) continue;
    if (cleanPublicRe.test(href)) candidates.push({ url: href, priority: 2 });
  }
  if (!candidates.length) return null;
  candidates.sort((a, b) => a.priority - b.priority);
  // Strip trailing punctuation
  return candidates[0].url.replace(/[).,;!?]+$/, '');
}

/**
 * Extract the primary official event banner image URL from Gmail's proxied img list.
 * Gmail proxies images as `https://ci3.googleusercontent.com/...#https://mcusercontent.com/...`.
 * We extract the clean original `https://mcusercontent.com/...` URL (skipping 1x1 pixels, logos, social icons).
 */
export function selectOfficialEventImage(imgs = []) {
  const candidates = [];
  for (const img of (imgs || [])) {
    let raw = String(img.src || '').trim();
    if (!raw) continue;
    const hashIdx = raw.indexOf('#http');
    if (hashIdx !== -1) raw = raw.slice(hashIdx + 1);
    if (!/^https?:\/\//i.test(raw)) continue;
    if (/cdn-images\.mailchimp\.com\/icons|list-manage\.com|facebook-icon|instagram-icon|linkedin-icon|website-icon/i.test(raw)) continue;
    // Skip standard NeoLife header logo banner (482x106)
    if (raw.includes('9e8d4190-af01-3c14-76da-475f92602caa')) continue;
    const w = Number(img.w || 0);
    const h = Number(img.h || 0);
    if (w > 0 && w < 300) continue;
    if (h > 0 && h < 180) continue;
    candidates.push({ url: raw, area: (w || 600) * (h || 400), w, h });
  }
  candidates.sort((a, b) => b.area - a.area);
  return candidates[0] || null;
}

/**
 * Classify a NeoLife Northern Europe email thread strictly into public vs internal/non-event.
 */
export function classifyEventEmail(thread, nowDate = new Date()) {
  const subject = String(thread.subject || '').trim();
  const bodyText = String(thread.bodyText || '').trim();
  const combined = `${subject}\n${bodyText}`;

  const isCancelled = CANCEL_PATTERNS.some(re => re.test(combined));
  const isRescheduled = RESCHEDULE_PATTERNS.some(re => re.test(combined));

  // Explicit guest invitation overrides generic blocks only if not explicitly distributor-only
  const hasExplicitGuestInvite = /gäster är välkomna|bjud in\b.*?(vänner|kontakter|gäster|nya kontakter|lära känna)/i.test(combined);
  const blockedInternal = INTERNAL_BLOCK_PATTERNS.find(re => re.test(combined));

  if (blockedInternal && !hasExplicitGuestInvite) {
    return {
      isPublicEvent: false,
      reason: `internal_or_non_public:${blockedInternal.source}`,
      isCancelled,
      isRescheduled,
    };
  }

  const matchedPublic = PUBLIC_EVENT_PATTERNS.find(p => p.re.test(combined));
  if (!matchedPublic) {
    return {
      isPublicEvent: false,
      reason: 'no_public_event_signal',
      isCancelled,
      isRescheduled,
    };
  }

  const parsedDt = parseSwedishEventDateTime(subject, bodyText, thread.date || '');
  if (!parsedDt && !isCancelled) {
    return {
      isPublicEvent: false,
      reason: 'missing_event_date',
      isCancelled,
      isRescheduled,
    };
  }

  const joinLink = extractCleanPublicLink(bodyText, thread.links || []);
  const officialImage = selectOfficialEventImage(thread.imgs || []);

  // Determine LevNytt primary landing page & Pinterest board
  let levnyttPage = 'https://levnytt.se/neolife-affarsmojlighet';
  let board = PINTEREST_BOARDS.opportunity;
  let topicTag = 'affarsmojlighet';
  if (/hudvård|nutriance|cosmos/i.test(combined)) {
    levnyttPage = 'https://levnytt.se/personlig-vard';
    board = PINTEREST_BOARDS.lifestyle;
    topicTag = 'hudvard';
  } else if (/rengöring|super 10|ldc|home care/i.test(combined)) {
    levnyttPage = 'https://levnytt.se/golden-home-care';
    board = PINTEREST_BOARDS.product;
    topicTag = 'rengoring';
  } else if (/vetenskap|sab|forskning|omega|vitamin|kreatin|mineral|kosttillskott|pro vitality/i.test(combined) && !/affärsmöjligheten|discover neolife/i.test(combined)) {
    levnyttPage = 'https://levnytt.se/neolife-vetenskap';
    board = PINTEREST_BOARDS.science;
    topicTag = 'vetenskap';
  }

  // Canonical event key for deduplication across reminder/update emails
  const normalizedSlug = subject
    .toLowerCase()
    .replace(/^\d{1,2}\s+[a-zåäö]+[:\s!-]+/i, '')
    .replace(/[^a-z0-9åäö]+/g, '-')
    .replace(/å|ä/g, 'a')
    .replace(/ö/g, 'o')
    .replace(/^-+|-+$/g, '')
    .slice(0, 48) || 'neolife-event';

  const zoomIdMatch = joinLink ? joinLink.match(/\/[jw]\/([0-9]+)/) : null;
  const eventKey = zoomIdMatch
    ? `neolife-ev-${parsedDt?.dateKey || 'nodate'}-zoom-${zoomIdMatch[1]}`
    : `neolife-ev-${parsedDt?.dateKey || 'nodate'}-${normalizedSlug}`;

  const isFuture = parsedDt ? Date.parse(parsedDt.startUtcIso) > nowDate.getTime() : false;

  // Extract clean speaker / short description from bodyText (remove mailchimp footer/boilerplate)
  const cleanLines = bodyText
    .split(/\r?\n/)
    .map(l => l.trim())
    .filter(l => l && !/^(Download|Back Office|Copyright|Want to change|You can\s+update|View in browser|Klicka på nedan|https?:\/\/)/i.test(l));

  return {
    isPublicEvent: true,
    isFuture,
    isCancelled,
    isRescheduled,
    eventType: matchedPublic.type,
    eventKey,
    normalizedSlug,
    subject,
    dateTime: parsedDt,
    joinLink,
    officialImage,
    levnyttPage,
    board,
    topicTag,
    summaryLines: cleanLines.slice(0, 6),
    reason: 'approved_public_event',
  };
}

/**
 * Build calm, consumer-first Swedish captions (no hype, no income promises, no em-dash,
 * clear Reklam + Oberoende NeoLife-återförsäljare + address + opt-out + primary LevNytt link).
 */
export function buildSwedishEventPosts(ev) {
  const dt = ev.dateTime;
  const isOpportunity = ev.topicTag === 'affarsmojlighet';
  const speakerMatch = ev.summaryLines.join(' ').match(/med\s+([A-ZÅÄÖ][a-zåäö]+(?:\s+[A-ZÅÄÖ][a-zåäö]+){1,2})/);
  const speakerNote = speakerMatch ? ` med ${speakerMatch[1]}` : '';

  const introAdvance = isOpportunity
    ? `Välkommen på en öppen digital presentation om NeoLife, produkterna och hur verksamhetsmodellen fungerar${speakerNote}.`
    : `Välkommen på ett öppet digitalt NeoLife-tillfälle${speakerNote} för dig som vill lära dig mer i lugn och ro.`;

  const disclaimerLine = isOpportunity
    ? 'Obs: Eventuella intäkter i direktförsäljning beror helt på eget arbete och försäljning. Inga inkomstgarantier.'
    : 'Informationen är avsedd som konsumentkunskap och ersätter inte medicinsk rådgivning.';

  const joinBlock = ev.joinLink
    ? `Delta gratis via Zoom (gäster är välkomna): ${ev.joinLink}`
    : `Läs mer och se hur du deltar: ${ev.levnyttPage}`;

  const fbAdvance = [
    'Reklam: LevNytt, oberoende NeoLife-återförsäljare (Jarmo Halonen, Sponsor-ID 41-830928).',
    '',
    `Öppet evenemang: ${ev.subject}`,
    `Tid: ${dt.humanDateTimeSv}`,
    '',
    introAdvance,
    'Förstå först. Bestäm sedan. Det är helt kostnadsfritt att lyssna och bilda sig en egen uppfattning.',
    '',
    joinBlock,
    `Läs vår sakliga genomgång i förväg på LevNytt: ${ev.levnyttPage}?utm_source=facebook&utm_medium=social&utm_campaign=neolife_event`,
    '',
    disclaimerLine,
    'Avsändare: Jarmo Halonen, Segersjovagen 2, 14761 Uttran, Sweden. Avfölj sidan om du inte vill se fler uppdateringar.',
  ].join('\n');

  const fbReminder = [
    'Reklam: LevNytt, oberoende NeoLife-återförsäljare (Jarmo Halonen, Sponsor-ID 41-830928).',
    '',
    `Påminnelse idag kl. ${dt.timeLocal} (svensk tid): ${ev.subject}`,
    '',
    `Ikväll hålls NeoLifes öppna digitala presentation${speakerNote}. Gäster är välkomna och du deltar helt utan förpliktelser.`,
    '',
    joinBlock,
    `Vill du läsa på före mötet? Se vår oberoende genomgång på LevNytt: ${ev.levnyttPage}?utm_source=facebook&utm_medium=social&utm_campaign=neolife_event_reminder`,
    '',
    disclaimerLine,
    'Avsändare: Jarmo Halonen, Segersjovagen 2, 14761 Uttran, Sweden. Avfölj sidan om du inte vill se fler uppdateringar.',
  ].join('\n');

  const igAdvance = [
    'Reklam: LevNytt, oberoende NeoLife-återförsäljare (Jarmo Halonen, Sponsor-ID 41-830928).',
    '',
    `Öppet evenemang: ${ev.subject}`,
    `Tid: ${dt.humanDateTimeSv}`,
    '',
    introAdvance,
    'Gäster är välkomna. Förstå först, bestäm sedan.',
    '',
    ev.joinLink ? `Zoom-länk att kopiera: ${ev.joinLink}` : '',
    `Läs vår genomgång i förväg: ${ev.levnyttPage}?utm_source=instagram&utm_medium=social&utm_campaign=neolife_event`,
    '',
    disclaimerLine,
    'Segersjovagen 2, 14761 Uttran, Sweden. Avfölj @levnytt.se om du inte vill se fler uppdateringar.',
    '#LevNytt #NeoLifeSverige #DiscoverNeoLife #KunskapFöreFörsäljning #HälsaOchVälmående',
  ].filter(Boolean).join('\n');

  const igReminder = [
    'Reklam: LevNytt, oberoende NeoLife-återförsäljare (Jarmo Halonen, Sponsor-ID 41-830928).',
    '',
    `Påminnelse idag kl. ${dt.timeLocal} (svensk tid): ${ev.subject}`,
    '',
    `Ikväll kl. ${dt.timeLocal} kan du lyssna på den öppna presentationen${speakerNote}. Gäster är välkomna.`,
    ev.joinLink ? `Zoom-länk att kopiera: ${ev.joinLink}` : '',
    `Saklig genomgång: ${ev.levnyttPage}?utm_source=instagram&utm_medium=social&utm_campaign=neolife_event_reminder`,
    '',
    disclaimerLine,
    'Segersjovagen 2, 14761 Uttran, Sweden. Avfölj @levnytt.se om du inte vill se fler uppdateringar.',
    '#LevNytt #NeoLifeSverige #DiscoverNeoLife #KunskapFöreFörsäljning',
  ].filter(Boolean).join('\n');

  const pinTitle = `${ev.subject} (${dt.day}/${dt.month} kl. ${dt.timeLocal})`.slice(0, 100);
  const pinDesc = [
    `Reklam (Oberoende NeoLife-återförsäljare, Jarmo Halonen): ${ev.subject} den ${dt.humanDateTimeSv}.`,
    'Gäster är välkomna. Läs vår sakliga genomgång på LevNytt före mötet. Förstå först, bestäm sedan.',
    ev.joinLink ? `Zoom: ${ev.joinLink}` : '',
  ].filter(Boolean).join(' ').slice(0, 495);

  return {
    facebook: { advance: fbAdvance, reminder: fbReminder },
    instagram: { advance: igAdvance, reminder: igReminder },
    pinterest: {
      title: pinTitle,
      description: pinDesc,
      link: `${ev.levnyttPage}?utm_source=pinterest&utm_medium=social&utm_campaign=neolife_event`,
      boardId: ev.board.id,
      boardName: ev.board.name,
    },
  };
}

function loadCbToken() {
  const txt = fs.readFileSync(ENV_CB_PATH, 'utf8');
  for (const line of txt.split(/\r?\n/)) {
    const m = line.match(/^\s*CB_API_TOKEN\s*=\s*(.+?)\s*$/);
    if (m) return m[1].trim().replace(/^['"]|['"]$/g, '');
  }
  throw new Error('CB_API_TOKEN missing in .env.cb');
}

async function cbApi(token, method, apiPath, payload) {
  const res = await fetch(`${CB_API_BASE}${apiPath}`, {
    method,
    headers: {
      Authorization: `Bearer ${token}`,
      Version: '2021-07-28',
      Accept: 'application/json',
      ...(payload ? { 'Content-Type': 'application/json' } : {}),
    },
    body: payload ? JSON.stringify(payload) : undefined,
    signal: AbortSignal.timeout(25000),
  });
  const text = await res.text();
  let json = {};
  try { json = JSON.parse(text); } catch { json = { raw: text.slice(0, 300) }; }
  return { status: res.status, ok: res.ok, data: json };
}

async function listScheduledByAccount(token) {
  const accSet = new Set(Object.values(ACCOUNTS));
  const byAcc = { facebook: [], instagram: [], pinterest: [] };
  const idToName = Object.fromEntries(Object.entries(ACCOUNTS).map(([k, v]) => [v, k]));
  let skip = 0;
  while (skip < 1000) {
    const { ok, status, data } = await cbApi(token, 'POST', '/posts/list', {
      type: 'scheduled',
      skip: String(skip),
      limit: '50',
      includeUsers: 'true',
    });
    if (!ok) throw new Error(`posts/list failed (${status})`);
    const batch = data?.results?.posts || data?.posts || [];
    for (const p of batch) {
      for (const a of (p.accountIds || [])) {
        if (accSet.has(a)) byAcc[idToName[a]].push(p);
      }
    }
    if (batch.length < 50) break;
    skip += 50;
  }
  return byAcc;
}

function downloadOfficialImage(imageUrl, eventKey) {
  fs.mkdirSync(EVENTS_MEDIA_DIR, { recursive: true });
  const extMatch = imageUrl.match(/\.(png|jpg|jpeg|webp)(?:\?|$)/i);
  const ext = extMatch ? extMatch[1].toLowerCase() : 'png';
  const localPath = path.join(EVENTS_MEDIA_DIR, `${eventKey}.${ext}`);
  if (!fs.existsSync(localPath) || fs.statSync(localPath).size < 1000) {
    execFileSync('curl', ['--http1.1', '-sSL', '--retry', '2', '-o', localPath, imageUrl], { timeout: 30000 });
  }
  return { localPath, ext, mime: ext === 'png' ? 'image/png' : ext === 'webp' ? 'image/webp' : 'image/jpeg' };
}

function uploadMediaToCb(token, localPath, remoteName, mime) {
  const out = execFileSync('curl', [
    '-sS', '-w', '\nHTTP_CODE:%{http_code}',
    '-X', 'POST', 'https://services.leadconnectorhq.com/medias/upload-file',
    '-H', `Authorization: Bearer ${token}`,
    '-H', 'Version: 2021-07-28',
    '-F', `file=@${localPath};type=${mime};filename=${remoteName}`,
    '-F', `name=${remoteName}`,
  ], { encoding: 'utf8', timeout: 45000 }).trim();
  const m = out.match(/\nHTTP_CODE:(\d+)$/);
  const code = m ? Number(m[1]) : 0;
  const body = m ? out.slice(0, m.index) : out;
  if (code !== 200 && code !== 201) throw new Error(`Media upload failed (${code}): ${body.slice(0, 200)}`);
  const j = JSON.parse(body);
  if (!j.url) throw new Error(`Media upload missing url: ${body.slice(0, 200)}`);
  return { fileId: j.fileId || null, url: j.url, mime };
}

function pickNonCollidingSlotUtc(targetDateObj, preferredHourCet, preferredMinuteCet, existingPosts, minUtcMs, maxUtcMs) {
  const existingMinutes = new Set(existingPosts.map(p => String(p.scheduleDate || '').slice(0, 16)));
  const baseParts = Object.fromEntries(
    new Intl.DateTimeFormat('sv-SE', {
      timeZone: 'Europe/Stockholm',
      year: 'numeric', month: '2-digit', day: '2-digit',
    }).formatToParts(targetDateObj).map(x => [x.type, x.value])
  );
  const y = Number(baseParts.year), mo = Number(baseParts.month), d = Number(baseParts.day);
  const candidateTimes = [
    [preferredHourCet, preferredMinuteCet],
    [preferredHourCet, (preferredMinuteCet + 25) % 60],
    [11, 30], [12, 15], [15, 15], [18, 45], [19, 30], [10, 15],
  ];
  for (const [hh, mm] of candidateTimes) {
    const iso = stockholmWallTimeToUtcIso(y, mo, d, hh, mm);
    const ms = Date.parse(iso);
    if (ms < minUtcMs || ms > maxUtcMs) continue;
    if (!existingMinutes.has(iso.slice(0, 16))) return iso;
  }
  const fallbackMs = Math.min(maxUtcMs - 3600000, Math.max(minUtcMs, targetDateObj.getTime()));
  return new Date(fallbackMs).toISOString();
}

export function loadState(statePath = DEFAULT_STATE_PATH) {
  if (fs.existsSync(statePath)) {
    return JSON.parse(fs.readFileSync(statePath, 'utf8'));
  }
  return {
    schemaVersion: 1,
    account: 'pengsamlare@gmail.com',
    query: 'label:neolife-northern-europe',
    lastGmailScanAt: null,
    lastGmailScanStockholmDate: null,
    rawThreads: {},
    events: {},
    ignoredThreads: {},
    mediaUploads: {},
  };
}

export function saveState(state, statePath = DEFAULT_STATE_PATH) {
  state.updatedAt = new Date().toISOString();
  fs.mkdirSync(path.dirname(statePath), { recursive: true });
  const tmp = `${statePath}.tmp`;
  fs.writeFileSync(tmp, JSON.stringify(state, null, 2) + '\n', 'utf8');
  fs.renameSync(tmp, statePath);
}

export async function reconcileAndScheduleEvents({ statePath = DEFAULT_STATE_PATH, apply = false, nowDate = new Date() } = {}) {
  const state = loadState(statePath);
  const report = {
    checkedAt: nowDate.toISOString(),
    apply,
    threadsInspected: 0,
    publicFutureEvents: [],
    ignoredCount: 0,
    scheduledNow: [],
    updatedNow: [],
    cancelledNow: [],
    skippedExisting: [],
    errors: [],
  };

  let token = null;
  let existingByAcc = null;
  if (apply) {
    token = loadCbToken();
    existingByAcc = await listScheduledByAccount(token);
  }

  for (const [tid, thread] of Object.entries(state.rawThreads || {})) {
    report.threadsInspected++;
    const cls = classifyEventEmail(thread, nowDate);
    if (!cls.isPublicEvent) {
      state.ignoredThreads[tid] = {
        subject: thread.subject || '',
        date: thread.date || '',
        reason: cls.reason,
        checkedAt: nowDate.toISOString(),
      };
      report.ignoredCount++;
      continue;
    }

    // Handle cancellation email referencing an existing event
    if (cls.isCancelled) {
      const existing = Object.values(state.events || {}).find(
        e => e.eventKey === cls.eventKey || (cls.dateTime && e.dateTime?.dateKey === cls.dateTime.dateKey && e.normalizedSlug === cls.normalizedSlug)
      );
      if (existing && existing.status !== 'cancelled') {
        if (apply && token) {
          for (const [slotKey, post] of Object.entries(existing.scheduledPosts || {})) {
            if (!post?.postId) continue;
            const upd = await cbApi(token, 'PUT', `/posts/${post.postId}`, {
              accountIds: [ACCOUNTS[post.channel]],
              status: 'draft',
              summary: `[INSTÄLLT EVENEMANG - EJ PUBLICERA]\n\n${post.summary || ''}`,
              type: 'post',
              userId: USER_ID,
            });
            if (upd.ok) {
              post.status = 'cancelled_moved_to_draft';
              report.cancelledNow.push({ eventKey: existing.eventKey, slotKey, postId: post.postId });
            } else {
              report.errors.push({ eventKey: existing.eventKey, slotKey, action: 'cancel', status: upd.status, data: upd.data });
            }
          }
        }
        existing.status = 'cancelled';
        existing.cancelledByThreadId = tid;
        existing.cancelledAt = nowDate.toISOString();
      }
      continue;
    }

    if (!cls.isFuture) {
      state.ignoredThreads[tid] = {
        subject: thread.subject || '',
        date: thread.date || '',
        reason: `past_event:${cls.dateTime?.dateKey || 'unknown'}`,
        checkedAt: nowDate.toISOString(),
      };
      report.ignoredCount++;
      continue;
    }

    report.publicFutureEvents.push({
      eventKey: cls.eventKey,
      subject: cls.subject,
      dateTime: cls.dateTime.humanDateTimeSv,
      startUtcIso: cls.dateTime.startUtcIso,
      joinLink: cls.joinLink,
      levnyttPage: cls.levnyttPage,
      officialImage: cls.officialImage?.url || null,
    });

    const prevEv = state.events[cls.eventKey];
    const timeChanged = prevEv && prevEv.dateTime?.startUtcIso !== cls.dateTime.startUtcIso;

    if (!prevEv) {
      state.events[cls.eventKey] = {
        eventKey: cls.eventKey,
        threadIds: [tid],
        subject: cls.subject,
        normalizedSlug: cls.normalizedSlug,
        eventType: cls.eventType,
        dateTime: cls.dateTime,
        joinLink: cls.joinLink,
        officialImage: cls.officialImage,
        levnyttPage: cls.levnyttPage,
        board: cls.board,
        topicTag: cls.topicTag,
        status: 'detected',
        scheduledPosts: {},
        detectedAt: nowDate.toISOString(),
      };
    } else {
      if (!prevEv.threadIds.includes(tid)) prevEv.threadIds.push(tid);
      prevEv.dateTime = cls.dateTime;
      if (cls.joinLink) prevEv.joinLink = cls.joinLink;
      if (cls.officialImage) prevEv.officialImage = cls.officialImage;
    }

    const evRecord = state.events[cls.eventKey];
    const postsContent = buildSwedishEventPosts(cls);

    if (!apply) continue;

    // Upload unmodified official event image if available
    let mediaObj = null;
    if (cls.officialImage?.url) {
      const cacheKey = cls.officialImage.url;
      if (!state.mediaUploads[cacheKey]) {
        const dl = downloadOfficialImage(cls.officialImage.url, cls.eventKey);
        const remoteName = `levnytt-event-${cls.eventKey}.${dl.ext}`;
        const up = uploadMediaToCb(token, dl.localPath, remoteName, dl.mime);
        state.mediaUploads[cacheKey] = { ...up, localPath: dl.localPath, uploadedAt: nowDate.toISOString() };
        saveState(state, statePath);
      }
      mediaObj = state.mediaUploads[cacheKey];
    }

    const eventMs = Date.parse(cls.dateTime.startUtcIso);
    const minUtcMs = nowDate.getTime() + 45 * 60 * 1000; // at least 45 min in the future
    const advanceTargetDate = new Date(Math.max(minUtcMs, eventMs - 4 * 86400000));
    const reminderTargetDate = new Date(eventMs);

    // Build desired slots: Advance (FB, IG, PIN) + Same-day morning reminder (FB, IG)
    const desiredSlots = [
      {
        slotKey: 'facebook_advance',
        channel: 'facebook',
        summary: postsContent.facebook.advance,
        scheduleDate: pickNonCollidingSlotUtc(advanceTargetDate, 12, 0, existingByAcc.facebook, minUtcMs, eventMs - 12 * 3600000),
      },
      {
        slotKey: 'instagram_advance',
        channel: 'instagram',
        summary: postsContent.instagram.advance,
        scheduleDate: pickNonCollidingSlotUtc(advanceTargetDate, 12, 15, existingByAcc.instagram, minUtcMs, eventMs - 12 * 3600000),
      },
      {
        slotKey: 'pinterest_advance',
        channel: 'pinterest',
        summary: postsContent.pinterest.description,
        pinterest: postsContent.pinterest,
        scheduleDate: pickNonCollidingSlotUtc(advanceTargetDate, 11, 30, existingByAcc.pinterest, minUtcMs, eventMs - 12 * 3600000),
      },
    ];

    // Add same-day morning reminder if event is >= 30 hours away
    if (eventMs - nowDate.getTime() >= 30 * 3600000) {
      desiredSlots.push(
        {
          slotKey: 'facebook_reminder',
          channel: 'facebook',
          summary: postsContent.facebook.reminder,
          scheduleDate: pickNonCollidingSlotUtc(reminderTargetDate, 10, 30, existingByAcc.facebook, minUtcMs, eventMs - 3 * 3600000),
        },
        {
          slotKey: 'instagram_reminder',
          channel: 'instagram',
          summary: postsContent.instagram.reminder,
          scheduleDate: pickNonCollidingSlotUtc(reminderTargetDate, 11, 0, existingByAcc.instagram, minUtcMs, eventMs - 3 * 3600000),
        }
      );
    }

    for (const slot of desiredSlots) {
      const existingPost = evRecord.scheduledPosts[slot.slotKey];
      if (existingPost && !timeChanged) {
        report.skippedExisting.push({ eventKey: cls.eventKey, slotKey: slot.slotKey, postId: existingPost.postId });
        continue;
      }

      if ((slot.channel === 'instagram' || slot.channel === 'pinterest') && !mediaObj?.url) {
        report.errors.push({ eventKey: cls.eventKey, slotKey: slot.slotKey, error: 'missing_official_image_for_visual_channel' });
        continue;
      }

      const payload = {
        accountIds: [ACCOUNTS[slot.channel]],
        summary: slot.summary,
        ...(mediaObj?.url ? { media: [{ url: mediaObj.url, type: mediaObj.mime || 'image/png' }] } : {}),
        status: 'scheduled',
        scheduleDate: slot.scheduleDate,
        type: 'post',
        userId: USER_ID,
      };
      if (slot.channel === 'pinterest' && slot.pinterest) {
        payload.pinterestPostDetails = {
          title: slot.pinterest.title,
          link: slot.pinterest.link,
          pinterestBoards: [{ accountId: ACCOUNTS.pinterest, boards: [slot.pinterest.boardId] }],
        };
      }

      if (existingPost && timeChanged && existingPost.postId) {
        const res = await cbApi(token, 'PUT', `/posts/${existingPost.postId}`, payload);
        if (res.ok) {
          evRecord.scheduledPosts[slot.slotKey] = {
            ...existingPost,
            scheduleDate: slot.scheduleDate,
            scheduleDateStockholm: formatStockholmDate(slot.scheduleDate),
            summary: slot.summary,
            updatedAt: nowDate.toISOString(),
            status: 'rescheduled',
          };
          report.updatedNow.push({ eventKey: cls.eventKey, slotKey: slot.slotKey, postId: existingPost.postId, scheduleDate: slot.scheduleDate });
        } else {
          report.errors.push({ eventKey: cls.eventKey, slotKey: slot.slotKey, action: 'update', status: res.status, data: res.data });
        }
      } else {
        const res = await cbApi(token, 'POST', '/posts', payload);
        if (res.ok) {
          const postObj = res.data?.results?.post || res.data?.post || res.data;
          const postId = postObj?._id || postObj?.id || 'scheduled';
          evRecord.scheduledPosts[slot.slotKey] = {
            channel: slot.channel,
            postId,
            scheduleDate: slot.scheduleDate,
            scheduleDateStockholm: formatStockholmDate(slot.scheduleDate),
            mediaUrl: mediaObj?.url || null,
            summary: slot.summary,
            status: 'scheduled',
            createdAt: nowDate.toISOString(),
          };
          existingByAcc[slot.channel].push({ _id: postId, scheduleDate: slot.scheduleDate });
          report.scheduledNow.push({ eventKey: cls.eventKey, slotKey: slot.slotKey, channel: slot.channel, postId, scheduleDateStockholm: formatStockholmDate(slot.scheduleDate) });
        } else {
          report.errors.push({ eventKey: cls.eventKey, slotKey: slot.slotKey, action: 'create', status: res.status, data: res.data });
        }
      }
      saveState(state, statePath);
    }

    if (Object.keys(evRecord.scheduledPosts).length > 0) {
      evRecord.status = 'scheduled';
    }
  }

  state.lastProcessedAt = nowDate.toISOString();
  state.lastReport = {
    checkedAt: report.checkedAt,
    threadsInspected: report.threadsInspected,
    publicFutureEventsCount: report.publicFutureEvents.length,
    scheduledNowCount: report.scheduledNow.length,
    updatedNowCount: report.updatedNow.length,
    cancelledNowCount: report.cancelledNow.length,
    errorsCount: report.errors.length,
  };
  saveState(state, statePath);
  return report;
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const apply = process.argv.includes('--apply');
  const stateIdx = process.argv.indexOf('--state');
  const statePath = stateIdx !== -1 && process.argv[stateIdx + 1] ? process.argv[stateIdx + 1] : DEFAULT_STATE_PATH;
  reconcileAndScheduleEvents({ statePath, apply })
    .then(rep => console.log(JSON.stringify(rep, null, 2)))
    .catch(err => {
      console.error('LEVNYTT_EVENTS_ERR:', err.message);
      process.exit(1);
    });
}
