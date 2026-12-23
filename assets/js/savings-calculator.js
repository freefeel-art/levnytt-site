(function () {
  'use strict';

  var DISCOUNT_RATE = 0.20;
  var YEAR1_FEE_SEK = 525;
  var RENEWAL_FEE_SEK = 500;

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

  var slider = document.getElementById('monthly-purchase');
  var purchase = document.getElementById('purchase-display');
  var monthly = document.getElementById('monthly-savings');
  var annual = document.getElementById('annual-savings');
  var annualNet = document.getElementById('annual-net-savings');
  var annualRenewal = document.getElementById('annual-renewal-savings');

  function updateSliderTrack(el) {
    var min = Number(el.min) || 0;
    var max = Number(el.max) || 100;
    var val = Number(el.value) || min;
    var pct = max > min ? ((val - min) / (max - min)) * 100 : 0;
    el.style.setProperty('--ln-range-pct', pct.toFixed(2) + '%');
  }

  function calculateMembership() {
    if (!slider || !purchase || !monthly || !annual) return;
    var value = Number(slider.value);
    var monthlyGross = value * DISCOUNT_RATE;
    var annualGross = monthlyGross * 12;
    var netYear1 = annualGross - YEAR1_FEE_SEK;
    var netRenewal = annualGross - RENEWAL_FEE_SEK;

    purchase.textContent = number(value, 0);
    monthly.textContent = number(monthlyGross, 0);
    annual.textContent = number(annualGross, 0);

    if (annualNet) {
      annualNet.textContent = number(netYear1, 0);
      var netCard = annualNet.closest('.result-item-2');
      if (netCard) netCard.classList.toggle('is-negative', netYear1 < 0);
    }

    if (annualRenewal) {
      annualRenewal.textContent = number(netRenewal, 0) + ' kr';
    }

    updateSliderTrack(slider);
  }

  if (slider) slider.addEventListener('input', calculateMembership);
  calculateMembership();
}());
