(function () {
  'use strict';

  var CUSTOMER_SHIPPING_SEK = 60;

  function number(value, decimals) {
    return new Intl.NumberFormat('sv-SE', {
      minimumFractionDigits: decimals,
      maximumFractionDigits: decimals
    }).format(value);
  }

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

  var ordersSlider = document.getElementById('annual-orders');
  var ordersDisplay = document.getElementById('orders-display');
  var customerShippingEl = document.getElementById('customer-shipping-annual');
  var ordersInlineCount = document.getElementById('orders-inline-count');
  var customerShippingInline = document.getElementById('customer-shipping-inline');

  function updateSliderTrack(el) {
    var min = Number(el.min) || 0;
    var max = Number(el.max) || 100;
    var val = Number(el.value) || min;
    var pct = max > min ? ((val - min) / (max - min)) * 100 : 0;
    el.style.setProperty('--ln-range-pct', pct.toFixed(2) + '%');
  }

  function calculateShipping() {
    if (!ordersSlider || !ordersDisplay || !customerShippingEl) return;
    var orders = Number(ordersSlider.value);
    var annualShipping = orders * CUSTOMER_SHIPPING_SEK;

    ordersDisplay.textContent = number(orders, 0);
    customerShippingEl.textContent = number(annualShipping, 0);

    if (ordersInlineCount) {
      ordersInlineCount.textContent = number(orders, 0);
    }
    if (customerShippingInline) {
      customerShippingInline.textContent = number(annualShipping, 0) + ' kr/år';
    }

    updateSliderTrack(ordersSlider);
  }

  if (ordersSlider) ordersSlider.addEventListener('input', calculateShipping);
  calculateShipping();
}());
