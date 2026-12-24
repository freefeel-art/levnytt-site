(function () {
  'use strict';

  function initialiseMenu() {
    var toggle = document.querySelector('.ln-menu-toggle');
    var nav = document.querySelector('.ln-primary-nav');
    var backdrop = document.querySelector('.ln-menu-backdrop');
    if (!toggle || !nav) return;
    var isNo = document.documentElement.lang === 'no';
    var openMarkup = '<span aria-hidden="true">✕</span> ' + (isNo ? 'Lukk' : 'Stäng');
    var closedMarkup = '<span aria-hidden="true">☰</span> Meny';
    function setButtonState(open) {
      toggle.setAttribute('aria-expanded', String(open));
      toggle.setAttribute('aria-label', open ? (isNo ? 'Lukk meny' : 'Stäng meny') : (isNo ? 'Åpne meny' : 'Öppna meny'));
      toggle.innerHTML = open ? openMarkup : closedMarkup;
      toggle.classList.toggle('is-open', open);
    }
    function closeMenu(returnFocus) {
      nav.classList.remove('is-open');
      document.body.classList.remove('is-menu-open');
      setButtonState(false);
      if (returnFocus) toggle.focus();
    }
    toggle.addEventListener('click', function () {
      var open = !nav.classList.contains('is-open');
      nav.classList.toggle('is-open', open);
      document.body.classList.toggle('is-menu-open', open);
      setButtonState(open);
    });
    if (backdrop) backdrop.addEventListener('click', function () { closeMenu(true); });
    document.addEventListener('keydown', function (event) {
      if (event.key === 'Escape' && nav.classList.contains('is-open')) closeMenu(true);
    });
    nav.addEventListener('click', function (event) {
      if (event.target.closest('a') && window.matchMedia('(max-width: 60rem)').matches) closeMenu(false);
    });
    window.addEventListener('resize', function () {
      if (!window.matchMedia('(max-width: 60rem)').matches) closeMenu(false);
    });
  }

  function initialiseLegacyFaq() {
    document.querySelectorAll('.faq-question').forEach(function (button, index) {
      var item = button.closest('.faq-item');
      var answer = item && item.querySelector('.faq-answer');
      if (!item || !answer) return;
      var answerId = answer.id || 'ln-faq-answer-' + index;
      answer.id = answerId;
      button.type = 'button';
      button.setAttribute('aria-controls', answerId);
      button.setAttribute('aria-expanded', String(item.classList.contains('active')));
      answer.hidden = !item.classList.contains('active');
      button.addEventListener('click', function () {
        var open = button.getAttribute('aria-expanded') !== 'true';
        item.classList.toggle('active', open);
        button.setAttribute('aria-expanded', String(open));
        answer.hidden = !open;
      });
    });
  }

  function ensureSponsorAttribution() {
    document.querySelectorAll('a[href*="neolifeshop.com"]').forEach(function (link) {
      var url;
      try { url = new URL(link.href); } catch (error) { return; }
      if (!url.searchParams.has('sponsor') && !url.searchParams.has('sponsorId')) {
        url.searchParams.set('sponsor', '41-830928');
        link.href = url.toString();
      }
      link.target = '_blank';
      ['nofollow', 'sponsored', 'noopener', 'noreferrer'].forEach(function (value) { link.relList.add(value); });
    });
  }

  function trackNeoLifeClicks() {
    document.addEventListener('click', function (event) {
      var link = event.target.closest && event.target.closest('a[href*="neolifeshop.com"], a[href*="shopneolife.com"]');
      if (!link || !/(41-830928|0410830928)/.test(link.href)) return;
      var isReg = link.href.indexOf('registration') !== -1 || link.href.indexOf('enrollment') !== -1;
      var payload = {
        cta_id: isReg ? 'levnytt-neolife-registration' : 'levnytt-neolife-shop',
        page_path: window.location.pathname,
        destination: link.href
      };
      var body = JSON.stringify(payload);
      try {
        if (navigator.sendBeacon) {
          navigator.sendBeacon('/events/cta-click', new Blob([body], { type: 'application/json' }));
        } else if (window.fetch) {
          window.fetch('/events/cta-click', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: body,
            keepalive: true
          }).catch(function () {});
        }
      } catch (error) { /* best effort */ }
    });
  }

  function initialiseGeoDismiss() {
    var button = document.querySelector('[data-dismiss-geo]');
    if (!button) return;
    button.addEventListener('click', function () {
      var banner = button.closest('.ln-geo-banner');
      if (banner) banner.remove();
    });
  }

  function initialiseDesktopToc() {
    var family = document.body.getAttribute('data-template-family') || '';
    if (family === 'home-editorial-hub' || family === 'library-category-index' || family === 'utility-legal') return;
    var main = document.getElementById('main-content');
    var shell = main && main.querySelector(':scope > .ln-shell');
    var article = shell && shell.querySelector(':scope > article');
    var body = article && article.querySelector('.ln-article-body');
    if (!shell || !article || !body) return;
    if (shell.querySelector('.ln-product-catalog-intro')) return;

    var headings = Array.prototype.slice.call(body.querySelectorAll('h2')).filter(function (h) {
      return h.textContent && h.textContent.trim().length > 0 && !h.closest('.ln-cta');
    });
    if (headings.length < 3) return;

    var usedIds = {};
    headings.forEach(function (h, i) {
      if (!h.id) {
        var slug = h.textContent.trim().toLowerCase()
          .replace(/[åä]/g, 'a').replace(/ö/g, 'o').replace(/ø/g, 'o').replace(/æ/g, 'ae')
          .replace(/[^a-z0-9]+/g, '-').replace(/^-+|-+$/g, '') || ('avsnitt-' + (i + 1));
        if (usedIds[slug]) slug += '-' + (i + 1);
        h.id = slug;
      }
      usedIds[h.id] = true;
    });

    var isNo = document.documentElement.lang === 'no';
    var aside = document.createElement('aside');
    aside.className = 'ln-toc';
    aside.setAttribute('aria-label', isNo ? 'På denne siden' : 'Innehåll på sidan');

    var title = document.createElement('p');
    title.className = 'ln-toc-title';
    title.textContent = isNo ? 'På denne siden' : 'På den här sidan';
    aside.appendChild(title);

    var nav = document.createElement('nav');
    nav.className = 'ln-toc-nav';
    var linkById = {};
    headings.forEach(function (h) {
      var a = document.createElement('a');
      a.href = '#' + h.id;
      a.textContent = h.textContent.trim();
      nav.appendChild(a);
      linkById[h.id] = a;
    });
    aside.appendChild(nav);
    shell.insertBefore(aside, article);
    shell.classList.add('ln-has-toc');

    var firstLink = linkById[headings[0].id];
    if (firstLink) firstLink.classList.add('is-active');

    if ('IntersectionObserver' in window) {
      var observer = new IntersectionObserver(function (entries) {
        entries.forEach(function (entry) {
          if (!entry.isIntersecting) return;
          var active = linkById[entry.target.id];
          if (!active) return;
          nav.querySelectorAll('a.is-active').forEach(function (el) { el.classList.remove('is-active'); });
          active.classList.add('is-active');
        });
      }, { rootMargin: '-12% 0px -72% 0px', threshold: 0 });
      headings.forEach(function (h) { observer.observe(h); });
    }
  }

  function initialiseReadingProgress() {
    var family = document.body.getAttribute('data-template-family') || '';
    if (family === 'home-editorial-hub' || family === 'library-category-index' || family === 'utility-legal') return;
    var article = document.querySelector('#main-content article');
    if (!article) return;
    var bar = document.createElement('div');
    bar.className = 'ln-read-progress';
    bar.setAttribute('aria-hidden', 'true');
    document.body.appendChild(bar);
    var ticking = false;
    function update() {
      ticking = false;
      var rect = article.getBoundingClientRect();
      var total = Math.max(1, article.offsetHeight - window.innerHeight * 0.7);
      var passed = Math.max(0, -rect.top);
      var pct = Math.min(100, Math.max(0, (passed / total) * 100));
      bar.style.width = pct.toFixed(1) + '%';
    }
    window.addEventListener('scroll', function () {
      if (!ticking) {
        ticking = true;
        window.requestAnimationFrame(update);
      }
    }, { passive: true });
    window.addEventListener('resize', update, { passive: true });
    update();
  }

  function initialiseResponsiveTables() {
    var body = document.querySelector('.ln-article-body');
    if (!body) return;
    var isNo = document.documentElement.lang === 'no';
    var wraps = [];
    body.querySelectorAll('table').forEach(function (table) {
      var parent = table.parentElement;
      var wrap;
      if (parent && parent.classList.contains('ln-table-wrap')) {
        wrap = parent;
      } else {
        wrap = document.createElement('div');
        wrap.className = 'ln-table-wrap';
        wrap.setAttribute('role', 'region');
        wrap.setAttribute('tabindex', '0');
        wrap.setAttribute('aria-label', isNo ? 'Tabell' : 'Tabell');
        parent.insertBefore(wrap, table);
        wrap.appendChild(table);
      }
      if (!wrap.nextElementSibling || !wrap.nextElementSibling.classList.contains('ln-table-hint')) {
        var hint = document.createElement('p');
        hint.className = 'ln-table-hint';
        hint.setAttribute('aria-hidden', 'true');
        hint.textContent = isNo ? 'Sveip sideveis for hele tabellen →' : 'Skrolla i sidled för hela tabellen →';
        wrap.parentNode.insertBefore(hint, wrap.nextSibling);
      }
      wraps.push(wrap);
    });
    function checkOverflow() {
      wraps.forEach(function (w) {
        w.classList.toggle('is-scrollable', w.scrollWidth > w.clientWidth + 4);
      });
    }
    window.addEventListener('resize', checkOverflow, { passive: true });
    checkOverflow();
  }

  function init() {
    initialiseMenu();
    initialiseLegacyFaq();
    ensureSponsorAttribution();
    trackNeoLifeClicks();
    initialiseGeoDismiss();
    initialiseDesktopToc();
    initialiseReadingProgress();
    initialiseResponsiveTables();
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
  else init();
}());
