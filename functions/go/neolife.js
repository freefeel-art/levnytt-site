/**
 * Cloudflare Pages Function: /go/neolife
 *
 * Global geo-routing affiliate/enrollment redirect for Sponsor 41-830928 / 0410830928.
 * - Northern Europe Vendre markets (10 countries with verified sponsor preservation):
 *   se, fi, no, dk, is, ie, pl, ee, lv, lt -> https://<cc>.neolifeshop.com/...
 * - Exigo global markets (27 countries on shopneolife.com):
 *   US, CA, AU, NZ, ZA, MX, HU, RO, HR, SI, BA, SG, PH, NG, KE, GH, CM, BJ, BW, CI, LS, MZ, NA, SZ, TG, TZ, UG
 *   -> https://shopneolife.com/0410830928/enrollment/enrollmentconfiguration?quickStart=<mode>&countryCode=<CC>
 * - Fallback for any other country:
 *   -> https://shopneolife.com/0410830928 (preserves sponsor 0410830928, lets visitor choose market)
 *
 * Query parameters:
 *   ?type=distributor (default) | member | shop
 *   ?country=XX (optional ISO-2 override for testing)
 */

const SPONSOR_NE = '41-830928';
const SPONSOR_EXIGO = '0410830928';

const NORTHERN_EUROPE_VENDRE = new Set([
  'SE', 'FI', 'NO', 'DK', 'IS', 'IE', 'PL', 'EE', 'LV', 'LT'
]);

const EXIGO_GLOBAL_MARKETS = new Set([
  'AU', 'BJ', 'BA', 'BW', 'CM', 'CA', 'HR', 'SZ', 'GH', 'HU',
  'CI', 'KE', 'LS', 'MX', 'MZ', 'NA', 'NZ', 'NG', 'PH', 'RO',
  'SG', 'SI', 'ZA', 'TZ', 'TG', 'UG', 'US'
]);

export async function onRequest(context) {
  const url = new URL(context.request.url);
  const rawType = (url.searchParams.get('type') || 'distributor').toLowerCase();
  const type = rawType === 'shop' || rawType === 'member' ? rawType : 'distributor';

  const overrideCountry = (url.searchParams.get('country') || '').trim().toUpperCase();
  const cfCountry = (context.request.cf && context.request.cf.country
    ? String(context.request.cf.country)
    : '').trim().toUpperCase();
  const country = /^[A-Z]{2}$/.test(overrideCountry) ? overrideCountry : cfCountry;

  let target;

  if (NORTHERN_EUROPE_VENDRE.has(country)) {
    const sub = country.toLowerCase();
    if (type === 'shop' || type === 'member') {
      target = `https://${sub}.neolifeshop.com/i/shop.html?sponsor=${SPONSOR_NE}`;
    } else {
      target = `https://${sub}.neolifeshop.com/i/registration.html?type=reseller&sponsor=${SPONSOR_NE}`;
    }
  } else if (EXIGO_GLOBAL_MARKETS.has(country)) {
    if (type === 'shop') {
      target = `https://shopneolife.com/${SPONSOR_EXIGO}`;
    } else {
      const quickStart = type === 'member' ? 'member' : 'distributor';
      target = `https://shopneolife.com/${SPONSOR_EXIGO}/enrollment/enrollmentconfiguration?quickStart=${quickStart}&countryCode=${country}`;
    }
  } else {
    target = `https://shopneolife.com/${SPONSOR_EXIGO}`;
  }

  return new Response(null, {
    status: 302,
    headers: {
      Location: target,
      'Cache-Control': 'no-store, no-cache, must-revalidate, max-age=0',
      'X-Robots-Tag': 'noindex, nofollow',
      Vary: 'CF-IPCountry'
    }
  });
}
