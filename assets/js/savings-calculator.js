(function (root, factory) {
  var api = factory();
  if (typeof module === 'object' && module.exports) {
    module.exports = api;
  }
  if (root && typeof root === 'object') {
    root.LevNyttSavingsCalc = api;
  }
  if (typeof document !== 'undefined') {
    api.initBrowser();
  }
}(typeof globalThis !== 'undefined' ? globalThis : this, function () {
  'use strict';

  // Public Swedish fees and consumer-editable shipping estimate (SE 09.2026).
  // No product-specific distributor wholesale prices or internal PV rules exist here.
  var CONSTANTS = {
    CUSTOMER_SHIPPING_SEK: 60,     // Public DHL Servicepoint shipping for regular customers
    DEFAULT_DIST_SHIPPING_SEK: 125, // User-adjustable shipping estimate per distributor order
    MIN_SHIPPING_SEK: 0,
    MAX_SHIPPING_SEK: 200,
    YEAR1_FEE_SEK: 525,            // Basic Business Kit inkl. moms (12 months)
    RENEWAL_FEE_SEK: 500,          // Annual renewal inkl. moms
    MIN_EXAMPLE_PCT: 15,
    MAX_EXAMPLE_PCT: 25,
    DEFAULT_EXAMPLE_PCT: 20,
    MIN_ORDERS_PER_YEAR: 1,
    MAX_ORDERS_PER_YEAR: 12
  };

  function clamp(value, min, max) {
    return Math.min(Math.max(value, min), max);
  }

  function number(value, decimals) {
    return new Intl.NumberFormat('sv-SE', {
      minimumFractionDigits: decimals,
      maximumFractionDigits: decimals
    }).format(value);
  }

  function signedSek(value) {
    var rounded = Math.round(value);
    if (rounded > 0) return '+' + number(rounded, 0) + ' kr';
    if (rounded < 0) return '\u2212' + number(Math.abs(rounded), 0) + ' kr';
    return '0 kr';
  }

  /**
   * Pure consumer profitability calculation based on:
   * - monthlyPurchase: user's estimated monthly spend at recommended customer price (SEK)
   * - exampleDiscountPct: user-adjustable illustrative discount (15-25 %)
   * - annualOrders: estimated orders per year (1-12)
   * - distributorShippingPerOrder: user's own shipping estimate per order (SEK, default 125)
   * - customerShippingPerOrder: regular customer shipping per order (SEK, default 60)
   */
  function calculateMembershipScenario(params) {
    var monthlyPurchase = Number(params.monthlyPurchase);
    if (!Number.isFinite(monthlyPurchase) || monthlyPurchase < 0) {
      monthlyPurchase = 0;
    }

    var rawPct = Number(params.exampleDiscountPct);
    var exampleDiscountPct = Number.isFinite(rawPct)
      ? clamp(rawPct, CONSTANTS.MIN_EXAMPLE_PCT, CONSTANTS.MAX_EXAMPLE_PCT)
      : CONSTANTS.DEFAULT_EXAMPLE_PCT;

    var rawOrders = Math.round(Number(params.annualOrders));
    var annualOrders = Number.isFinite(rawOrders)
      ? clamp(rawOrders, CONSTANTS.MIN_ORDERS_PER_YEAR, CONSTANTS.MAX_ORDERS_PER_YEAR)
      : 4;

    var rawCustShip = params.customerShippingPerOrder !== undefined
      ? Number(params.customerShippingPerOrder)
      : CONSTANTS.CUSTOMER_SHIPPING_SEK;
    var customerShippingPerOrder = Number.isFinite(rawCustShip) && rawCustShip >= 0
      ? rawCustShip
      : CONSTANTS.CUSTOMER_SHIPPING_SEK;

    var rawDistShip = params.distributorShippingPerOrder !== undefined
      ? Number(params.distributorShippingPerOrder)
      : CONSTANTS.DEFAULT_DIST_SHIPPING_SEK;
    var distributorShippingPerOrder = Number.isFinite(rawDistShip)
      ? clamp(rawDistShip, CONSTANTS.MIN_SHIPPING_SEK, CONSTANTS.MAX_SHIPPING_SEK)
      : CONSTANTS.DEFAULT_DIST_SHIPPING_SEK;

    var rate = exampleDiscountPct / 100;

    var annualCustomerProducts = monthlyPurchase * 12;
    var annualCustomerShipping = annualOrders * customerShippingPerOrder;
    var annualCustomerTotal = annualCustomerProducts + annualCustomerShipping;

    var monthlyGrossProductSavings = monthlyPurchase * rate;
    var annualGrossProductSavings = annualCustomerProducts * rate;
    var annualDistributorProducts = annualCustomerProducts - annualGrossProductSavings;

    var annualDistributorShipping = annualOrders * distributorShippingPerOrder;
    // Positive = distributor pays less shipping than customer; negative = distributor pays more
    var shippingSavings = annualCustomerShipping - annualDistributorShipping;

    var annualDistributorTotalYear1 =
      annualDistributorProducts + annualDistributorShipping + CONSTANTS.YEAR1_FEE_SEK;
    var annualDistributorTotalRenewal =
      annualDistributorProducts + annualDistributorShipping + CONSTANTS.RENEWAL_FEE_SEK;

    var netYear1 = annualCustomerTotal - annualDistributorTotalYear1;
    var netRenewal = annualCustomerTotal - annualDistributorTotalRenewal;

    // Solve 12 * M * rate + shippingSavings - fee = 0 for monthly customer-price spend M
    var requiredSavingsYear1 = CONSTANTS.YEAR1_FEE_SEK - shippingSavings;
    var requiredSavingsRenewal = CONSTANTS.RENEWAL_FEE_SEK - shippingSavings;

    var breakEvenMonthlyYear1 = requiredSavingsYear1 <= 0
      ? 0
      : requiredSavingsYear1 / (12 * rate);
    var breakEvenMonthlyRenewal = requiredSavingsRenewal <= 0
      ? 0
      : requiredSavingsRenewal / (12 * rate);

    var verdictType;
    if (netYear1 > 0) {
      verdictType = 'distributor_better';
    } else if (netRenewal > 0) {
      verdictType = 'renewal_only';
    } else {
      verdictType = 'customer_better';
    }

    return {
      monthlyPurchase: monthlyPurchase,
      exampleDiscountPct: exampleDiscountPct,
      annualOrders: annualOrders,
      customerShippingPerOrder: customerShippingPerOrder,
      distributorShippingPerOrder: distributorShippingPerOrder,
      annualCustomerProducts: annualCustomerProducts,
      annualCustomerShipping: annualCustomerShipping,
      annualCustomerTotal: annualCustomerTotal,
      monthlyGrossProductSavings: monthlyGrossProductSavings,
      annualGrossProductSavings: annualGrossProductSavings,
      annualDistributorProducts: annualDistributorProducts,
      annualDistributorShipping: annualDistributorShipping,
      shippingSavings: shippingSavings,
      year1Fee: CONSTANTS.YEAR1_FEE_SEK,
      renewalFee: CONSTANTS.RENEWAL_FEE_SEK,
      annualDistributorTotalYear1: annualDistributorTotalYear1,
      annualDistributorTotalRenewal: annualDistributorTotalRenewal,
      netYear1: netYear1,
      netRenewal: netRenewal,
      breakEvenMonthlyYear1: breakEvenMonthlyYear1,
      breakEvenMonthlyRenewal: breakEvenMonthlyRenewal,
      verdictType: verdictType
    };
  }

  function updateSliderTrack(el) {
    if (!el) return;
    var min = Number(el.min) || 0;
    var max = Number(el.max) || 100;
    var val = Number(el.value);
    if (!Number.isFinite(val)) val = min;
    var pct = max > min ? ((clamp(val, min, max) - min) / (max - min)) * 100 : 0;
    el.style.setProperty('--ln-range-pct', pct.toFixed(2) + '%');
  }

  function initBrowser() {
    // 1. Concentrate dilution calculator (LDC 1:5, Super 10 1:10 & 1:3)
    var ldcInput = document.getElementById('ldc-price');
    var ldcResult = document.getElementById('ldc-result');
    var superInput = document.getElementById('super10-price');
    var superResult = document.getElementById('super10-result');
    var superHeavyResult = document.getElementById('super10-heavy-result');

    function calculateProducts() {
      [
        [ldcInput, ldcResult, 6],
        [superInput, superResult, 11]
      ].forEach(function (entry) {
        if (!entry[0] || !entry[1]) return;
        var value = Number(entry[0].value);
        var valid = Number.isFinite(value) && value >= 0;
        entry[0].setAttribute('aria-invalid', String(!valid));
        entry[1].textContent = valid ? number(value / entry[2], 2) : '-';
      });

      if (superInput && superHeavyResult) {
        var superValue = Number(superInput.value);
        var superValid = Number.isFinite(superValue) && superValue >= 0;
        superHeavyResult.textContent = superValid ? number(superValue / 4, 2) : '-';
      }
    }

    [ldcInput, superInput].forEach(function (input) {
      if (input) input.addEventListener('input', calculateProducts);
    });
    calculateProducts();

    // 2. Simplified consumer profitability calculator
    var purchaseSlider = document.getElementById('monthly-purchase');
    var purchaseInput = document.getElementById('monthly-purchase-input');
    var pctSlider = document.getElementById('example-discount-pct');
    var pctDisplay = document.getElementById('example-discount-display');
    var ordersSlider = document.getElementById('annual-orders');
    var ordersDisplay = document.getElementById('orders-display');
    var distShippingSlider = document.getElementById('dist-shipping-estimate');
    var distShippingDisplay = document.getElementById('dist-shipping-display');

    if (!purchaseSlider || !pctSlider || !ordersSlider || !distShippingSlider) return;

    var netYear1El = document.getElementById('net-year1-value');
    var netYear1Card = document.getElementById('net-year1-card');
    var netRenewalEl = document.getElementById('net-renewal-value');
    var netRenewalCard = document.getElementById('net-renewal-card');
    var breakEvenEl = document.getElementById('breakeven-monthly-value');
    var breakEvenRenewalInline = document.getElementById('breakeven-renewal-inline');
    var grossAnnualEl = document.getElementById('gross-annual-savings');
    var shippingDeltaEl = document.getElementById('shipping-delta-value');
    var customerTotalEl = document.getElementById('customer-total-annual');
    var distTotalYear1El = document.getElementById('distributor-total-year1');
    var verdictBox = document.getElementById('calc-verdict');
    var verdictTitle = document.getElementById('calc-verdict-title');
    var verdictText = document.getElementById('calc-verdict-text');

    function renderMembership(monthlyOverride) {
      var monthlyVal = typeof monthlyOverride === 'number'
        ? monthlyOverride
        : Number(purchaseInput ? purchaseInput.value : purchaseSlider.value);
      if (!Number.isFinite(monthlyVal) || monthlyVal < 0) monthlyVal = 0;

      var result = calculateMembershipScenario({
        monthlyPurchase: monthlyVal,
        exampleDiscountPct: Number(pctSlider.value),
        annualOrders: Number(ordersSlider.value),
        distributorShippingPerOrder: Number(distShippingSlider.value)
      });

      if (pctDisplay) pctDisplay.textContent = number(result.exampleDiscountPct, 0);
      if (ordersDisplay) ordersDisplay.textContent = number(result.annualOrders, 0);
      if (distShippingDisplay) distShippingDisplay.textContent = number(result.distributorShippingPerOrder, 0);

      if (netYear1El) netYear1El.textContent = signedSek(result.netYear1);
      if (netYear1Card) netYear1Card.classList.toggle('is-negative', result.netYear1 < 0);

      if (netRenewalEl) netRenewalEl.textContent = signedSek(result.netRenewal);
      if (netRenewalCard) netRenewalCard.classList.toggle('is-negative', result.netRenewal < 0);

      if (breakEvenEl) {
        breakEvenEl.textContent = result.breakEvenMonthlyYear1 > 0
          ? number(Math.ceil(result.breakEvenMonthlyYear1), 0) + ' kr/mån'
          : '0 kr/mån';
      }
      if (breakEvenRenewalInline) {
        breakEvenRenewalInline.textContent = result.breakEvenMonthlyRenewal > 0
          ? number(Math.ceil(result.breakEvenMonthlyRenewal), 0) + ' kr/mån'
          : '0 kr/mån';
      }

      if (grossAnnualEl) grossAnnualEl.textContent = number(Math.round(result.annualGrossProductSavings), 0) + ' kr';
      if (shippingDeltaEl) shippingDeltaEl.textContent = signedSek(result.shippingSavings);
      if (customerTotalEl) customerTotalEl.textContent = number(Math.round(result.annualCustomerTotal), 0) + ' kr';
      if (distTotalYear1El) distTotalYear1El.textContent = number(Math.round(result.annualDistributorTotalYear1), 0) + ' kr';

      if (verdictBox && verdictTitle && verdictText) {
        verdictBox.classList.remove('is-distributor', 'is-renewal', 'is-customer');
        if (result.verdictType === 'distributor_better') {
          verdictBox.classList.add('is-distributor');
          verdictTitle.textContent = 'I detta räkneexempel blir registrering som återförsäljare billigare';
          verdictText.textContent =
            'Uppskattad nettobesparing är ca ' + number(Math.round(result.netYear1), 0) +
            ' kr år 1 (efter 525 kr registrering och frakt) och ca ' +
            number(Math.round(result.netRenewal), 0) +
            ' kr/år från år 2 (efter 500 kr förnyelse). Tänk ändå på att 100 % nöjd-kund-returrätt endast gäller vanliga kunder.';
        } else if (result.verdictType === 'renewal_only') {
          verdictBox.classList.add('is-renewal');
          verdictTitle.textContent = 'Vanlig kund är billigare år 1 - registrering kan först gå plus från år 2';
          verdictText.textContent =
            'År 1 blir vanlig kund ca ' + number(Math.abs(Math.round(result.netYear1)), 0) +
            ' kr billigare. Först vid förnyelse (500 kr år 2+) visar exemplet ca ' +
            number(Math.round(result.netRenewal), 0) +
            ' kr/år. Om du är osäker på din årsförbrukning är det enklare att börja som vanlig kund (0 kr avgift och 100 % nöjd-kund-returrätt).';
        } else {
          verdictBox.classList.add('is-customer');
          verdictTitle.textContent = 'Vanlig kund är det mer prisvärda valet i detta exempel';
          verdictText.textContent =
            'Med valda siffror blir vanlig kund ca ' + number(Math.abs(Math.round(result.netYear1)), 0) +
            ' kr billigare år 1 och ca ' + number(Math.abs(Math.round(result.netRenewal)), 0) +
            ' kr billigare från år 2. Som vanlig kund betalar du 0 kr i årsavgift, 60 kr frakt via DHL Servicepoint och har NeoLifes 100 % nöjd-kund-returrätt.';
        }
      }

      updateSliderTrack(purchaseSlider);
      updateSliderTrack(pctSlider);
      updateSliderTrack(ordersSlider);
      updateSliderTrack(distShippingSlider);
    }

    purchaseSlider.addEventListener('input', function () {
      if (purchaseInput) purchaseInput.value = purchaseSlider.value;
      renderMembership(Number(purchaseSlider.value));
    });

    if (purchaseInput) {
      purchaseInput.addEventListener('input', function () {
        var val = Number(purchaseInput.value);
        if (!Number.isFinite(val) || val < 0) val = 0;
        purchaseSlider.value = String(clamp(val, Number(purchaseSlider.min) || 0, Number(purchaseSlider.max) || 3000));
        renderMembership(val);
      });
    }

    pctSlider.addEventListener('input', function () {
      renderMembership();
    });

    ordersSlider.addEventListener('input', function () {
      renderMembership();
    });

    distShippingSlider.addEventListener('input', function () {
      renderMembership();
    });

    renderMembership(Number(purchaseSlider.value));
  }

  return {
    CONSTANTS: CONSTANTS,
    calculateMembershipScenario: calculateMembershipScenario,
    initBrowser: initBrowser
  };
}));
