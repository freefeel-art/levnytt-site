(function () {
  'use strict';
  var search = document.getElementById('idx-search');
  var chips = Array.prototype.slice.call(document.querySelectorAll('#js-chips .idx-chip'));
  var cards = Array.prototype.slice.call(document.querySelectorAll('.idx-card'));
  var sections = Array.prototype.slice.call(document.querySelectorAll('.idx-cat'));
  var count = document.getElementById('idx-count');
  if (!search || !cards.length || !count) return;

  var SHOW_INITIAL = 5;
  var activeCategory = 'alla';
  var expandedSections = {};
  var toggleButtons = {};

  function normalise(value) {
    return value.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '');
  }

  // Create per-category "Visa alla i kategorin" toggle buttons (all <a> stay in HTML DOM for SEO)
  sections.forEach(function (section, index) {
    var secCards = Array.prototype.slice.call(section.querySelectorAll('.idx-card'));
    if (secCards.length <= SHOW_INITIAL) return;
    var secId = section.id || ('idx-cat-' + index);
    section.id = secId;
    var wrap = document.createElement('div');
    wrap.className = 'idx-more-wrap';
    var btn = document.createElement('button');
    btn.type = 'button';
    btn.className = 'idx-more-btn';
    btn.setAttribute('aria-expanded', 'false');
    btn.addEventListener('click', function () {
      expandedSections[secId] = !expandedSections[secId];
      filter();
    });
    wrap.appendChild(btn);
    section.appendChild(wrap);
    toggleButtons[secId] = { wrap: wrap, btn: btn, total: secCards.length };
  });

  function filter() {
    var term = normalise(search.value.trim());
    var isOverview = activeCategory === 'alla' && !term;
    var totalMatched = 0;

    sections.forEach(function (section) {
      var secCards = Array.prototype.slice.call(section.querySelectorAll('.idx-card'));
      var matchedInSec = [];
      secCards.forEach(function (card) {
        var categoryMatch = activeCategory === 'alla' || card.dataset.cat === activeCategory;
        var searchMatch = !term || normalise((card.dataset.search || '') + ' ' + card.textContent).indexOf(term) !== -1;
        var show = categoryMatch && searchMatch;
        if (show) matchedInSec.push(card);
        card.hidden = !show;
        card.removeAttribute('data-collapsed');
      });

      totalMatched += matchedInSec.length;
      section.hidden = matchedInSec.length === 0;

      var ctrl = toggleButtons[section.id];
      if (ctrl) {
        if (isOverview && matchedInSec.length > SHOW_INITIAL) {
          var isOpen = !!expandedSections[section.id];
          matchedInSec.forEach(function (card, idx) {
            if (!isOpen && idx >= SHOW_INITIAL) {
              card.setAttribute('data-collapsed', 'true');
            }
          });
          ctrl.wrap.hidden = false;
          ctrl.btn.setAttribute('aria-expanded', String(isOpen));
          var hiddenCount = matchedInSec.length - SHOW_INITIAL;
          ctrl.btn.textContent = isOpen
            ? 'Visa färre artiklar ↑'
            : 'Visa alla ' + matchedInSec.length + ' artiklar i kategorin (+' + hiddenCount + ') ↓';
        } else {
          ctrl.wrap.hidden = true;
        }
      }
    });

    count.textContent = totalMatched === 1 ? '1 artikel' : totalMatched + ' artiklar';
    var empty = document.getElementById('js-empty');
    if (empty) empty.hidden = totalMatched !== 0;
  }

  search.addEventListener('input', filter);
  chips.forEach(function (chip) {
    chip.type = 'button';
    chip.setAttribute('aria-pressed', String(chip.classList.contains('active')));
    chip.addEventListener('click', function () {
      activeCategory = chip.dataset.cat || 'alla';
      chips.forEach(function (item) {
        var selected = item === chip;
        item.classList.toggle('active', selected);
        item.setAttribute('aria-pressed', String(selected));
      });
      filter();
    });
  });

  filter();
}());
