// LevNytt.se — Product Entity Data Module
// Single source of truth for product prices, shop URLs, and entity lookups.
// Replaces the hardcoded productMap in components.js.
// Load with: <script src="/content/products/product-data.js" defer></script>
// API: window.LevNyttProductData

(function () {
  var SPONSOR = '41-830928';
  var SHOP_BASE = 'https://se.neolifeshop.com';

  // ============================================================
  // PUBLIC CUSTOMER PRICE DATA — NeoLife Kundprislista SE 09.2026
  // Per NeoLife Rulebook SE Sec. B §21, only recommended customer prices are exposed publicly.
  // ============================================================
  var prices = {
    16: { name: 'Super 10 grovrengöringsmedel', packaging: '1 l', customer: 262, cat: 'home_care' },
    17: { name: 'Super 10 grovrengöringsmedel', packaging: '5 l', customer: 1065, cat: 'home_care' },
    18: { name: 'Super 10 grovrengöringsmedel', packaging: '10 l', customer: 2053, cat: 'home_care' },
    19: { name: 'Super 10 grovrengöringsmedel', packaging: '25 l', customer: 4654, cat: 'home_care' },
    21: { name: 'LDC disk- & lättrengöringsmedel/handtvål', packaging: '1 l', customer: 276, cat: 'home_care' },
    25: { name: 'LDC disk- & lättrengöringsmedel/handtvål', packaging: '5 l', customer: 1124, cat: 'home_care' },
    42: { name: 'Soft sköljmedel', packaging: '1 l', customer: 263, cat: 'home_care' },
    144: { name: 'G1 tvättmedel', packaging: '5 kg', customer: 750, cat: 'home_care' },
    303: { name: 'Handsprayflaska', packaging: '500 ml', customer: 30, cat: 'accessories' },
    308: { name: 'Blandflaska', packaging: '500 ml', customer: 25, cat: 'accessories' },
    310: { name: 'Rich Revitalizing Shampoo', packaging: '250 ml', customer: 171, cat: 'personal_care' },
    311: { name: 'Mild Revitalizing Shampoo', packaging: '250 ml', customer: 171, cat: 'personal_care' },
    312: { name: 'Enriching Conditioner', packaging: '250 ml', customer: 163, cat: 'personal_care' },
    314: { name: 'Refreshing Bath & Shower Gel', packaging: '250 ml', customer: 214, cat: 'personal_care' },
    315: { name: 'Moisturizing Hand & Body Lotion', packaging: '250 ml', customer: 172, cat: 'personal_care' },
    316: { name: 'Aloe Vera Gel', packaging: '100 ml', customer: 213, cat: 'personal_care' },
    360: { name: 'Balancing Tonic', packaging: '100 ml', customer: 330, cat: 'skin_care' },
    361: { name: 'Cleansing Milk', packaging: '150 ml', customer: 409, cat: 'skin_care' },
    362: { name: 'Cleansing Gel', packaging: '150 ml', customer: 409, cat: 'skin_care' },
    364: { name: 'Moisturizing Cream', packaging: '75 ml', customer: 504, cat: 'skin_care' },
    365: { name: 'Ultra Moisturizing Cream', packaging: '75 ml', customer: 504, cat: 'skin_care' },
    366: { name: 'Hydrating Serum', packaging: '30 ml', customer: 670, cat: 'skin_care' },
    367: { name: 'Ultra Hydrating Serum', packaging: '30 ml', customer: 670, cat: 'skin_care' },
    368: { name: 'Insta-Lift Eye Gel', packaging: '15 ml', customer: 313, cat: 'skin_care' },
    369: { name: 'Rejuvenating Rich Cream', packaging: '50 ml', customer: 605, cat: 'skin_care' },
    551: { name: 'Sustained Release Vitamin-C', packaging: '120 tab', customer: 368, cat: 'supplements' },
    552: { name: 'All C', packaging: '120 tuggtab', customer: 267, cat: 'supplements' },
    555: { name: 'Garlic Allium Complex', packaging: '60 tab', customer: 242, cat: 'supplements' },
    560: { name: 'Acidophilus Plus', packaging: '60 kaps', customer: 520, cat: 'supplements' },
    562: { name: 'Wheat Germ Oil with Vitamin E', packaging: '100 kaps', customer: 399, cat: 'supplements' },
    566: { name: 'Carotenoid Complex', packaging: '90 kaps', customer: 758, cat: 'supplements' },
    576: { name: 'Formula IV', packaging: '100 kaps', customer: 555, cat: 'supplements' },
    590: { name: 'Multi', packaging: '60 tab', customer: 256, cat: 'supplements' },
    608: { name: 'NeoLife Shaker', packaging: '1 st', customer: 43, cat: 'accessories' },
    691: { name: 'Formula IV Plus', packaging: '60 tab/kaps', customer: 500, cat: 'supplements' },
    724: { name: 'Kal-Mag Plus D', packaging: '180 tab', customer: 248, cat: 'supplements' },
    731: { name: 'Aloe Vera Plus', packaging: '1 l', customer: 231, cat: 'supplements' },
    735: { name: 'Tre', packaging: '750 ml', customer: 506, cat: 'supplements' },
    740: { name: 'Vita-Squares', packaging: '180 tuggtab', customer: 366, cat: 'supplements' },
    789: { name: 'Betaguard', packaging: '90 tab', customer: 365, cat: 'supplements' },
    790: { name: 'Flavonoid Complex', packaging: '60 tab', customer: 293, cat: 'supplements' },
    800: { name: 'Botanical Balance', packaging: '120 tab', customer: 711, cat: 'supplements' },
    805: { name: 'Magnesium Complex', packaging: '60 tab', customer: 233, cat: 'supplements' },
    820: { name: 'Resp-X', packaging: '90 tab', customer: 271, cat: 'supplements' },
    830: { name: 'Chelated Zinc', packaging: '90 tab', customer: 219, cat: 'supplements' },
    840: { name: 'UpBeet', packaging: '30 port', customer: 818, cat: 'supplements' },
    850: { name: 'Fibre Tablets', packaging: '120 tab', customer: 251, cat: 'supplements' },
    860: { name: 'Elevate', packaging: '30 port', customer: 661, cat: 'supplements' },
    865: { name: 'Vegan D', packaging: '120 tab', customer: 216, cat: 'supplements' },
    870: { name: 'Creatine', packaging: '309 g pulver', customer: 417, cat: 'supplements' },
    892: { name: 'Cruciferous Plus', packaging: '60 tab', customer: 310, cat: 'supplements' },
    915: { name: 'NeoLifeShake Creamy Vanilla', packaging: '15 sachéer', customer: 776, cat: 'weight_management' },
    916: { name: 'NeoLifeShake Rich Chocolate', packaging: '15 sachéer', customer: 776, cat: 'weight_management' },
    917: { name: 'NeoLifeShake Berries n\' Cream', packaging: '15 sachéer', customer: 776, cat: 'weight_management' },
    920: { name: 'NeoLifeTea', packaging: '15 st (30 portioner)', customer: 427, cat: 'weight_management' },
    927: { name: 'Tre-en-en', packaging: '120 kaps', customer: 562, cat: 'supplements' },
    929: { name: 'Omega-3 Plus', packaging: '90 kaps', customer: 434, cat: 'supplements' },
    930: { name: 'CoQ10', packaging: '60 kaps', customer: 604, cat: 'supplements' },
    935: { name: 'Bio-Tone', packaging: '120 tab', customer: 543, cat: 'supplements' },
    942: { name: 'Pro Vitality+', packaging: '30 sachéer', customer: 666, cat: 'supplements' },
    950: { name: 'NeoLifeBar Frukt & Nötter', packaging: '15 st', customer: 502, cat: 'weight_management' },
    1573: { name: 'Pump till 1 l flaska (plastkork)', packaging: '1 st', customer: 44, cat: 'accessories' },
    1583: { name: 'Pump till 250 ml flaska', packaging: '1 st', customer: 16, cat: 'accessories' },
    1584: { name: 'Dunkpump 5 l Super 10', packaging: '1 st', customer: 139, cat: 'accessories' },
    1585: { name: 'Dunkpump 10 l Super 10', packaging: '1 st', customer: 63, cat: 'accessories' },
    1586: { name: 'Dunkpump 5 l LDC', packaging: '1 st', customer: 91, cat: 'accessories' },
    1650: { name: 'Vitamin box', packaging: '1 st', customer: 33, cat: 'accessories' },
    5001: { name: 'Vitamin box, stor', packaging: '1 st', customer: 40, cat: 'accessories' }
  };

  // ============================================================
  // PAGE SLUG TO ENTITY MAP
  // Maps the site's URL slugs to primary NeoLife product codes.
  // This is the replacement for components.js productMap.
  // ============================================================
  var slugIndex = {
    '/golden-home-care/': { code: 21, name: 'LDC', shop: '/i/shop/home-care/ldc.html' },
    '/super-10/': { code: 16, name: 'Super 10', shop: '/i/shop/home-care/super-10.html' },
    '/neolife-pro-vitality/': { code: 942, name: 'Pro Vitality+', shop: '/i/shop/nutrition/pro-vitality-plus.html' },
    '/neolife-carotenoid-complex/': { code: 566, name: 'Carotenoid Complex', shop: '/i/shop/nutrition/carotenoid-complex.html' },
    '/neolife-omega-3-plus/': { code: 929, name: 'Omega-3 Plus', shop: '/i/shop/nutrition/omega-3-plus.html' },
    '/neolife-tre-en-en/': { code: 927, name: 'Tre-en-en', shop: '/i/shop/nutrition/tre-en-en.html' },
    '/neolife-viktkontroll/': { code: 915, name: 'NeoLifeShake', shop: '/i/shop/weight-management/neolifeshake.html' },
    '/neolife-acidophilus-plus/': { code: 560, name: 'Acidophilus Plus', shop: '/i/shop/nutrition/acidophilus-plus.html' },
    '/neolife-betaguard/': { code: 789, name: 'Beta Guard', shop: '/i/shop/nutrition/beta-guard.html' },
    '/neolife-coq10/': { code: 930, name: 'CoQ10', shop: '/i/shop/nutrition/coq10.html' },
    '/neolife-elevate/': { code: 860, name: 'Elevate', shop: '/i/shop/nutrition/elevate.html' },
    '/neolife-flavonoid-complex/': { code: 790, name: 'Flavonoid Complex', shop: '/i/shop/nutrition/flavonoid-complex.html' },
    '/neolife-formula-iv/': { code: 576, name: 'Formula IV', shop: '/i/shop/nutrition/formula-iv.html' },
    '/neolife-vitamin-d/': { code: 865, name: 'Vegan D', shop: '/i/shop/nutrition/vitamin-d.html' },
    '/neolife-vitamin-e/': { code: 562, name: 'Vitamin E', shop: '/i/shop/nutrition/wheat-germ-oil-vitamin-e.html' },
    '/neolife-magnesium-complex/': { code: 805, name: 'Magnesium Complex', shop: '/i/shop/nutrition/magnesium-complex.html' },
    '/neolife-chelated-zinc/': { code: 830, name: 'Chelated Zinc', shop: '/i/shop/nutrition/chelated-zinc.html' },
    '/neolife-upbeet/': { code: 840, name: 'UpBeet', shop: '/i/shop/nutrition/upbeet.html' },
    '/neolife-resp-x/': { code: 820, name: 'Resp-X', shop: '/i/shop/nutrition/resp-x.html' },
    '/neolife-garlic-allium-complex/': { code: 555, name: 'Garlic Allium Complex', shop: '/i/shop/nutrition/garlic-allium-complex.html' },
    '/neolife-cruciferous-plus/': { code: 892, name: 'Cruciferous Plus', shop: '/i/shop/nutrition/cruciferous-plus.html' },
    '/neolife-botanical-balance/': { code: 800, name: 'Botanical Balance', shop: '/i/shop/nutrition/botanical-balance.html' },
    '/neolife-kalmag-plus-d/': { code: 724, name: 'Kal-Mag Plus D', shop: '/i/shop/nutrition/kal-mag-plus-d.html' },
    '/neolife-shake-bar-tea/': { code: 915, name: 'NeoLifeShake', shop: '/i/shop/weight-management/neolifeshake.html' },
    '/neolife-formula-iv-plus/': { code: 691, name: 'Formula IV Plus', shop: '/i/shop/nutrition/formula-iv-plus.html' },
    '/neolife-sustained-vitamin-c/': { code: 551, name: 'Sustained Release Vitamin C', shop: '/i/shop/nutrition/sustained-release-vitamin-c.html' },
    '/neolife-fibre-tablets/': { code: 850, name: 'Fibre Tablets', shop: '/i/shop/nutrition/fibre-tablets.html' },
    '/neolife-aloe-vera-plus/': { code: 731, name: 'Aloe Vera Plus', shop: '/i/shop/nutrition/aloe-vera-plus.html' },
    '/neolife-g1/': { code: 144, name: 'G1', shop: '/i/shop/home-care/g1.html' },
    '/neolife-soft/': { code: 42, name: 'Soft', shop: '/i/shop/home-care/soft.html' },
    '/personlig-vard/': { code: 310, name: 'Rich Revitalizing Shampoo', shop: '/i/shop/personal-care/rich-shampoo.html' }
  };

  // ============================================================
  // PRICE DATA LOOKUPS
  // ============================================================

  function getPrice(code) {
    return prices[code] || null;
  }

  function getProductBySlug(slug) {
    var entry = slugIndex[slug];
    if (!entry) return null;
    var price = getPrice(entry.code);
    return {
      code: entry.code,
      name: entry.name,
      shopPath: entry.shop,
      price: price,
      shopUrl: SHOP_BASE + entry.shop + '?sponsor=' + SPONSOR
    };
  }

  function getShopUrl(slug) {
    var entry = slugIndex[slug];
    if (!entry) return null;
    return SHOP_BASE + entry.shop + '?sponsor=' + SPONSOR;
  }

  function formatPrice(sek) {
    if (sek === null || sek === undefined) return '';
    return sek.toString().replace(/\B(?=(\d{3})+(?!\d))/g, ' ') + ':-';
  }

  function formatPriceRange(min, max) {
    return formatPrice(min) + ' – ' + formatPrice(max);
  }

  function getPriceByCode(code) {
    return getPrice(code);
  }

  // ============================================================
  // SPONSOR LINK FIXING — replaces components.js fixLinks()
  // Uses slugIndex instead of hardcoded productMap.
  // ============================================================
  function fixLinks() {
    var currentPath = window.location.pathname.replace(/\/$/, '') + '/';
    var productEntry = slugIndex[currentPath];

    var links = document.querySelectorAll('a[href*="neolifeshop.com"]');
    links.forEach(function (link) {
      var href = link.getAttribute('href');

      if (href && href.indexOf('sponsor=') === -1 && href.indexOf('sponsorId=') === -1) {
        var separator = href.indexOf('?') !== -1 ? '&' : '?';
        link.setAttribute('href', href + separator + 'sponsor=' + SPONSOR);
      }

      if (productEntry && href && href.indexOf('registration') === -1 && href.indexOf('enrollment') === -1) {
        link.setAttribute('href', SHOP_BASE + productEntry.shop + '?sponsor=' + SPONSOR);
      }
    });
  }

  // ============================================================
  // INIT
  // ============================================================
  function init() {
    fixLinks();
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }

  // ============================================================
  // PUBLIC API
  // ============================================================
  window.LevNyttProductData = {
    getPrice: getPriceByCode,
    getProduct: getProductBySlug,
    getShopUrl: getShopUrl,
    formatPrice: formatPrice,
    formatPriceRange: formatPriceRange,
    slugIndex: slugIndex,
    fixLinks: fixLinks
  };

})();
