/* ===== Quantix — List & filter motion =====
   Reveals list rows, cards and table rows as they enter the viewport,
   one by one (short stagger). Also pops the role icon when a role
   changes and marks the form as changed until submit.
   If animations are off, everything is shown at once and nothing moves. */
(function () {
  'use strict';

  var SELECTOR = [
    '.qx-list .qx-list__item', '.qx-course-card', '.qx-module', '.qx-empty', '.qx-form-card',
    '.admin-table tbody tr', '.admin-stat', '.admin-chip', '.lm-card', '.lm-filter',
    '.admin-table-row'
  ].join(',');

  function animationsOff() {
    return document.documentElement.getAttribute('data-animations-off') === '1' ||
      document.documentElement.getAttribute('data-reduced-motion') === '1' ||
      window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  }

  function revealAll(root) {
    (root || document).querySelectorAll(SELECTOR).forEach(function (el, i) {
      var idx = Math.min(i, 10);
      el.style.setProperty('--qx-i', String(idx));
      el.classList.add('is-in');
    });
  }

  function initReveal() {
    var items = Array.prototype.slice.call(document.querySelectorAll(SELECTOR));
    if (!items.length) return;
    if (animationsOff() || !('IntersectionObserver' in window)) {
      revealAll(document);
      return;
    }
    /* Stagger by position inside each group, capped so long lists stay snappy. */
    var groups = new Map();
    items.forEach(function (el) {
      var host = el.closest('.qx-list, .qx-course-grid, .lm-grid, tbody, .admin-stats, .admin-chips, .lm-toolbar') || document;
      if (!groups.has(host)) groups.set(host, 0);
      var n = groups.get(host);
      el.style.setProperty('--qx-i', String(Math.min(n, 10)));
      groups.set(host, n + 1);
    });
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (entry.isIntersecting) {
          entry.target.classList.add('is-in');
          io.unobserve(entry.target);
        }
      });
    }, { threshold: 0.08, rootMargin: '0px 0px -40px 0px' });
    items.forEach(function (el) { io.observe(el); });
  }

  /* Role change: pop the icon, tint the apply button until submit. */
  function popIcon(icon) {
    if (!icon || animationsOff()) return;
    icon.classList.remove('is-popping');
    void icon.offsetWidth;
    icon.classList.add('is-popping');
    icon.addEventListener('animationend', function () { icon.classList.remove('is-popping'); }, { once: true });
  }
  function bindRoleControls() {
    document.querySelectorAll('.admin-role-form').forEach(function (form) {
      var select = form.querySelector('.admin-role-select');
      var icon = form.querySelector('.admin-role-selector__icon');
      if (!select) return;
      var original = select.value;
      select.addEventListener('change', function () {
        popIcon(icon);
        form.setAttribute('data-role-changed', select.value !== original ? '1' : '0');
      });
      form.addEventListener('submit', function () { form.setAttribute('data-role-changed', '0'); });
    });
    document.querySelectorAll('.admin-role-filter').forEach(function (filter) {
      var select = filter.querySelector('.admin-role-filter__select');
      var icon = filter.querySelector('.admin-role-filter__icon');
      if (!select) return;
      select.addEventListener('change', function () { popIcon(icon); });
    });
  }

  function init() {
    initReveal();
    bindRoleControls();
  }
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }

  /* Settings can turn animations off/on live: re-sync instantly. */
  var observer = new MutationObserver(function () {
    if (animationsOff()) revealAll(document);
  });
  observer.observe(document.documentElement, { attributes: true, attributeFilter: ['data-animations-off', 'data-reduced-motion'] });

  window.QuantixListMotion = { revealAll: revealAll };
})();
