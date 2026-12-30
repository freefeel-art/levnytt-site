// Cloudflare Pages Advanced Mode worker — language helper and first-party CTA event receiver.
// CTA events are deliberately limited to configured, non-personal event fields.

const NEO_LIFE_HOSTS = Object.freeze(["se.neolifeshop.com", "www.neolifeshop.com"]);
const SPONSOR_ID = "41-830928";
const SPONSOR_EXIGO = "0410830928";

const NORTHERN_EUROPE_VENDRE = new Set([
  "SE", "FI", "NO", "DK", "IS", "IE", "PL", "EE", "LV", "LT",
]);

const EXIGO_GLOBAL_MARKETS = new Set([
  "AU", "BJ", "BA", "BW", "CM", "CA", "HR", "SZ", "GH", "HU",
  "CI", "KE", "LS", "MX", "MZ", "NA", "NZ", "NG", "PH", "RO",
  "SG", "SI", "ZA", "TZ", "TG", "UG", "US",
]);

function handleNeoLifeGeoRedirect(request, env, ctx, url) {
  const rawType = (url.searchParams.get("type") || "distributor").toLowerCase();
  const type = rawType === "shop" || rawType === "member" ? rawType : "distributor";

  const overrideCountry = (url.searchParams.get("country") || "").trim().toUpperCase();
  const cfCountry = (request.cf && request.cf.country ? String(request.cf.country) : "").trim().toUpperCase();
  const country = /^[A-Z]{2}$/.test(overrideCountry) ? overrideCountry : cfCountry;

  let target;
  if (NORTHERN_EUROPE_VENDRE.has(country)) {
    const sub = country.toLowerCase();
    target = type === "shop" || type === "member"
      ? `https://${sub}.neolifeshop.com/i/shop.html?sponsor=${SPONSOR_ID}`
      : `https://${sub}.neolifeshop.com/i/registration.html?type=reseller&sponsor=${SPONSOR_ID}`;
  } else if (EXIGO_GLOBAL_MARKETS.has(country)) {
    if (type === "shop") {
      target = `https://shopneolife.com/${SPONSOR_EXIGO}`;
    } else {
      const quickStart = type === "member" ? "member" : "distributor";
      target = `https://shopneolife.com/${SPONSOR_EXIGO}/enrollment/enrollmentconfiguration?quickStart=${quickStart}&countryCode=${country}`;
    }
  } else {
    target = `https://shopneolife.com/${SPONSOR_EXIGO}`;
  }

  // First-party server-side D1 click logging (non-blocking, privacy-first)
  if (env.CTA_EVENTS_DB && typeof env.CTA_EVENTS_DB.prepare === "function") {
    let pagePath = "/go/neolife";
    const referer = request.headers.get("Referer");
    if (referer) {
      try {
        const refUrl = new URL(referer);
        if (refUrl.origin === url.origin && validPagePath(refUrl.pathname)) {
          pagePath = refUrl.pathname;
        }
      } catch {
        // ignore invalid referer
      }
    }
    const ctaId = type === "shop" ? "levnytt-neolife-shop" : "levnytt-neolife-registration";
    const writePromise = env.CTA_EVENTS_DB.prepare(
      "INSERT INTO cta_click_events (event_id, observed_at, page_path, cta_id, destination) VALUES (?, ?, ?, ?, ?)"
    ).bind(
      crypto.randomUUID(),
      new Date().toISOString(),
      pagePath,
      ctaId,
      target
    ).run().catch(() => {});
    if (ctx && typeof ctx.waitUntil === "function") {
      ctx.waitUntil(writePromise);
    }
  }

  return new Response(null, {
    status: 302,
    headers: {
      Location: target,
      "Cache-Control": "no-store, no-cache, must-revalidate, max-age=0",
      "X-Robots-Tag": "noindex, nofollow",
      Vary: "CF-IPCountry",
    },
  });
}

// Allowlist for any approved non-NeoLife CTA event path. Empty: OLSP is not
// part of the LevNytt project (config/conversion-attribution.json), and the
// one outbound OLSP link this validated (/direktforsaljning-fakta) has been
// removed from the page. Kept as a generic mechanism for future use.
const CTA_PATHS = Object.freeze({});

function eventResponse(status, detail = "") {
  return new Response(detail, {
    status,
    headers: {
      "Cache-Control": "no-store",
      "Content-Type": "text/plain; charset=utf-8",
    },
  });
}

// Validate a NeoLife outbound destination and return the canonical destination
// string, or null when it is not a Sponsor-ID 41-830928 link to the Swedish
// NeoLife shop / registration. Privacy-first: only the validated destination
// and page path are ever stored.
function classifyNeoLifeDestination(ctaId, destination) {
  if (typeof destination !== "string" || destination.length > 500) return null;
  let url;
  try {
    url = new URL(destination);
  } catch {
    return null;
  }
  if (url.hostname === "shopneolife.com" && url.pathname.includes(SPONSOR_EXIGO)) {
    if (ctaId === "levnytt-neolife-registration") {
      return url.pathname.includes("enrollment") ? destination : null;
    }
    if (ctaId === "levnytt-neolife-shop") {
      return !url.pathname.includes("enrollment") ? destination : null;
    }
    return null;
  }
  if (!NEO_LIFE_HOSTS.includes(url.hostname)) return null;
  const sponsor = url.searchParams.get("sponsor") || url.searchParams.get("sponsorId");
  if (sponsor !== SPONSOR_ID) return null;
  if (ctaId === "levnytt-neolife-shop") {
    const isShopOrProduct = url.pathname.startsWith("/p/") || url.pathname.startsWith("/c/") || url.pathname.includes("shop") || url.pathname === "/";
    return isShopOrProduct && !url.pathname.includes("registration") ? destination : null;
  }
  if (ctaId === "levnytt-neolife-registration") {
    return url.pathname.includes("registration") ? destination : null;
  }
  return null;
}

function validPagePath(value) {
  return typeof value === "string" && value.length > 0 && value.length <= 300 && value.startsWith("/");
}

async function recordCtaClick(request, env, url) {
  if (request.method !== "POST") return eventResponse(405, "Method not allowed");
  const origin = request.headers.get("Origin");
  if (origin && origin !== url.origin) return eventResponse(403, "Cross-origin event rejected");
  if (!env.CTA_EVENTS_DB || typeof env.CTA_EVENTS_DB.prepare !== "function") {
    return eventResponse(503, "CTA event storage is not configured");
  }

  let payload;
  try {
    payload = await request.json();
  } catch {
    return eventResponse(400, "Invalid event payload");
  }
  if (!payload || typeof payload !== "object") return eventResponse(400, "Invalid event payload");

  let ctaId = "";
  let pagePath = "";
  let destination = "";

  if (payload.cta_id === "levnytt-neolife-shop" || payload.cta_id === "levnytt-neolife-registration") {
    destination = classifyNeoLifeDestination(payload.cta_id, payload.destination);
    if (!destination) return eventResponse(400, "Unrecognized CTA event path");
    if (!validPagePath(payload.page_path)) return eventResponse(400, "Invalid page path");
    ctaId = payload.cta_id;
    pagePath = payload.page_path;
  } else {
    const expected = CTA_PATHS[payload.cta_id];
    if (!expected || payload.page_path !== expected.page_path || payload.destination !== expected.destination) {
      return eventResponse(400, "Unrecognized CTA event path");
    }
    ctaId = payload.cta_id;
    pagePath = expected.page_path;
    destination = expected.destination;
  }

  await env.CTA_EVENTS_DB.prepare(
    "INSERT INTO cta_click_events (event_id, observed_at, page_path, cta_id, destination) VALUES (?, ?, ?, ?, ?)"
  ).bind(
    crypto.randomUUID(),
    new Date().toISOString(),
    pagePath,
    ctaId,
    destination
  ).run();
  return new Response(null, { status: 204, headers: { "Cache-Control": "no-store" } });
}

const INTERNAL_BLOCKED_PREFIXES = Object.freeze([
  "/commander",
  "/config",
  "/docs",
  "/functions",
  "/production",
  "/research",
  "/scripts",
  "/source",
  "/tests",
]);

const INTERNAL_BLOCKED_EXACT = new Set([
  "/package.json",
  "/package-lock.json",
  "/.gitignore",
]);

function isInternalNonPublicPath(pathname) {
  const lower = pathname.toLowerCase();
  if (lower.startsWith("/.") || lower.includes("/.")) return true;
  if (lower.endsWith(".md") || lower.endsWith(".markdown")) return true;
  if (INTERNAL_BLOCKED_EXACT.has(lower)) return true;
  for (const prefix of INTERNAL_BLOCKED_PREFIXES) {
    if (lower === prefix || lower.startsWith(`${prefix}/`)) return true;
  }
  return false;
}

export default {
  async fetch(request, env, ctx) {
    const url = new URL(request.url);

    // Block public access to internal operational docs, scripts, configs, and markdown files.
    if (isInternalNonPublicPath(url.pathname)) {
      return new Response("Not Found", {
        status: 404,
        headers: {
          "Content-Type": "text/plain; charset=utf-8",
          "Cache-Control": "no-store",
          "X-Robots-Tag": "noindex, nofollow",
        },
      });
    }

    // Canonicalize www.levnytt.se -> levnytt.se (previously served both as
    // identical, non-redirected duplicate hosts). _worker.js Advanced Mode
    // bypasses _redirects, so this has to be handled here to actually take
    // effect.
    if (url.hostname === "www.levnytt.se") {
      url.hostname = "levnytt.se";
      return Response.redirect(url.toString(), 301);
    }

    // Redirect direct crawls of legacy /content/articles/* source paths to their
    // canonical clean-slug URLs (internal _redirects 200-rewrites on /slug are
    // unaffected because their incoming pathname does not start with /content/articles/).
    if (url.pathname === "/torr-hud" || url.pathname === "/torr-hud/") {
      return Response.redirect("https://levnytt.se/personlig-vard", 301);
    }
    if (url.pathname.startsWith("/content/articles/")) {
      const trimmed = url.pathname.replace(/\/+$/, "").replace(/\.html$/i, "");
      const slug = trimmed.split("/").filter(Boolean).pop() || "";
      if (slug) {
        const legacyAliases = {
          "sab-scientific-advisory-board": "/neolife-vetenskap",
          "torr-hud": "/personlig-vard",
        };
        const targetPath = legacyAliases[slug] || `/${slug}`;
        return Response.redirect(`https://levnytt.se${targetPath}`, 301);
      }
    }

    if (url.pathname === "/events/cta-click") return recordCtaClick(request, env, url);
    if (url.pathname === "/go/neolife" || url.pathname === "/go/neolife/") {
      return handleNeoLifeGeoRedirect(request, env, ctx, url);
    }
    const country = request.cf?.country;

    const response = await env.ASSETS.fetch(request);

    // Only modify HTML pages — skip assets, images, API calls.
    const contentType = response.headers.get("Content-Type") || "";
    if (!contentType.includes("text/html")) {
      return response;
    }

    // Determine if visitor should see language suggestion.
    const langSuggestion = country === "NO" && !url.pathname.startsWith("/no/") ? "no" : null;
    if (!langSuggestion) {
      return response;
    }

    const html = await response.text();
    const banner = `
<aside class="ln-geo-banner" aria-label="Språkförslag">
  🇳🇴 Hei! Vi har norsk innhold tilgjengelig.
  <a href="/no/">Gå til norsk versjon <span aria-hidden="true">→</span></a>
  <button type="button" data-dismiss-geo aria-label="Lukk språkforslag">✕</button>
</aside>`;

    return new Response(html.replace(/<body([^>]*)>/i, `<body$1>${banner}`), {
      status: response.status,
      headers: response.headers,
    });
  },
};
