/* ===== Quantix — Library page interactions ===== */
(function () {
  'use strict';

  const $ = (id) => document.getElementById(id);

  function fallbackCopy(text) {
    const area = document.createElement('textarea');
    area.value = text;
    area.setAttribute('readonly', '');
    area.style.position = 'fixed';
    area.style.opacity = '0';
    document.body.appendChild(area);
    area.select();
    let ok = false;
    try { ok = document.execCommand('copy'); } catch (e) { ok = false; }
    document.body.removeChild(area);
    return ok;
  }

  async function copyText(text, button) {
    let ok = false;
    try {
      if (navigator.clipboard && window.isSecureContext) {
        await navigator.clipboard.writeText(text);
        ok = true;
      }
    } catch (e) { ok = false; }
    if (!ok) ok = fallbackCopy(text);
    if (!button) return;
    const previous = button.textContent;
    button.textContent = ok ? '✓' : '×';
    button.classList.toggle('copied', ok);
    window.setTimeout(() => {
      button.textContent = previous;
      button.classList.remove('copied');
    }, 1300);
  }

  function initFormulaCopy() {
    document.addEventListener('click', (event) => {
      const button = event.target.closest('[data-copy-formula]');
      if (!button) return;
      event.preventDefault();
      copyText(button.dataset.copyFormula || '', button);
    });
  }

  /* Search is bound per rendered formulas view, so it is re-run after every swap. */
  function initFormulaSearch() {
    const input = $('formula-search');
    if (!input) return;
    const hint = $('formula-search-hint');
    const empty = $('formula-empty');
    const cards = Array.from(document.querySelectorAll('[data-searchable]'));
    const groups = Array.from(document.querySelectorAll('[data-formula-group]'));

    const apply = () => {
      const query = input.value.trim().toLowerCase();
      let visible = 0;
      cards.forEach((card) => {
        const haystack = (card.textContent || '').toLowerCase();
        const match = !query || haystack.includes(query);
        card.hidden = !match;
        if (match) visible += 1;
      });
      groups.forEach((group) => {
        const any = Array.from(group.querySelectorAll('[data-searchable]')).some((card) => !card.hidden);
        group.hidden = !any;
      });
      if (hint) hint.textContent = query ? `${visible} / ${cards.length}` : '';
      if (empty) empty.hidden = visible !== 0;
    };

    input.addEventListener('input', apply);
    input.addEventListener('search', apply);
    apply();
  }

  function scrollToHash(hash, smooth) {
    if (!hash || hash === '#') return false;
    const target = document.getElementById(hash.slice(1));
    if (!target) return false;
    const top = target.getBoundingClientRect().top + window.scrollY - 82;
    window.scrollTo({ top: Math.max(top, 0), behavior: smooth === false ? 'auto' : 'smooth' });
    if (history.replaceState) history.replaceState(history.state, '', hash);
    return true;
  }

  function initAnchors() {
    document.addEventListener('click', (event) => {
      const link = event.target.closest('a[href^="#"]');
      if (!link || link.hasAttribute('data-lib-link')) return;
      if (event.defaultPrevented || event.metaKey || event.ctrlKey || event.shiftKey) return;
      event.preventDefault();
      scrollToHash(link.getAttribute('href'));
    });
  }

  function initSidebar() {
    document.querySelectorAll('.library-sidebar .nav-chapter').forEach((chapter) => {
      chapter.addEventListener('click', (event) => {
        event.preventDefault();
        const target = document.getElementById(chapter.dataset.toggle);
        if (!target) return;
        const open = !target.classList.contains('open');
        target.classList.toggle('open', open);
        chapter.classList.toggle('active', open);
      });
    });
  }

  /* Swaps library views in place: one page, one rail, no full reloads. */
  function initLibraryRouter() {
    const host = $('library-view');
    if (!host) return;

    const cache = new Map();
const STORE_KEY = 'li:last-session';
function lastFromSession() {
  if (typeof window.QuantixSession === 'undefined' || !window.QuantixSession || !window.QuantixSession.available()) return '';
  try {
    return window.QuantixSession.get(STORE_KEY) || '';
  } catch (e) {
    return '';
  }
}
function rememberInSession(view) {
  if (typeof window.QuantixSession === 'undefined' || !window.QuantixSession || !window.QuantixSession.available()) return;
  window.QuantixSession.set(STORE_KEY, view);
}

    const activeLinks = () => Array.from(document.querySelectorAll('a[data-lib-link].nav-link, a[data-lib-primary]'));
    const initialRoot = host.querySelector('[data-lib-view]');
    let current = initialRoot ? initialRoot.dataset.libView : '';

    /* In-place links opt out of the site-wide page-transition reload. */
    function markLinks(scope) {
      (scope || document).querySelectorAll('a[data-lib-link]').forEach((link) => {
        link.setAttribute('data-no-transition', '');
      });
    }

    function setActive(view) {
      activeLinks().forEach((link) => {
        const on = link.dataset.libLink === view;
        link.classList.toggle('active', on);
        link.classList.toggle('is-active', on);
      });
    }

    function scrollToTop() {
      const top = host.getBoundingClientRect().top + window.scrollY - 80;
      window.scrollTo({ top: Math.max(top, 0), behavior: 'auto' });
    }

    async function getFragment(url) {
      if (cache.has(url)) return cache.get(url);
      const res = await fetch(url + (url.indexOf('?') === -1 ? '?' : '&') + 'fragment=1', {
        headers: { 'X-Library-Fragment': '1' },
        credentials: 'same-origin',
        cache: 'no-store'
      });
      if (!res.ok) throw new Error('HTTP ' + res.status);
      const html = await res.text();
      const doc = new DOMParser().parseFromString(html, 'text/html');
      const root = doc.querySelector('[data-lib-view]');
      const entry = {
        html: html,
        view: root ? root.dataset.libView : '',
        title: root && root.dataset.libTitle ? root.dataset.libTitle : ''
      };
      cache.set(url, entry);
      return entry;
    }

    function apply(entry, url, opts) {
      const same = entry.view === current;
      if (!same) {
        host.innerHTML = entry.html;
        current = entry.view;
        if (entry.title) document.title = entry.title;
        scrollToTop();
      }
      markLinks(host);
      setActive(entry.view);
      if (opts.push && url !== location.pathname + location.search) {
        history.pushState({ lib: entry.view }, '', url);
      }
      rememberInSession(entry.view);
      initFormulaSearch();
      if (opts.anchor) {
        window.requestAnimationFrame(() => scrollToHash('#' + opts.anchor, same));
      } else if (same && !opts.push) {
        scrollToTop();
      }
    }

    async function navigate(url, opts) {
      const options = opts || {};
      if (url.startsWith('/')) {
        host.classList.add('is-loading');
      }
      let entry;
      try {
        entry = await getFragment(url);
      } catch (err) {
        window.location.assign(url);
        return;
      }
      host.classList.remove('is-loading');
      apply(entry, url, options);
    }

    document.addEventListener('click', (event) => {
      const link = event.target.closest('a[data-lib-link]');
      if (!link) return;
      if (event.defaultPrevented || event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
      const url = link.getAttribute('href');
      if (!url || url.charAt(0) === '#') return;
      event.preventDefault();
      navigate(url, { push: true, anchor: link.dataset.libAnchor || '' });
    });

    window.addEventListener('popstate', () => {
      navigate(location.pathname + location.search, {
        push: false,
        anchor: location.hash ? location.hash.slice(1) : ''
      });
    });

    markLinks(document);
    setActive(current);
    const startedFrom = lastFromSession();
    if (startedFrom && startedFrom !== current) {
      navigate(startedFrom, { push: false });
      return;
    }

    if (location.hash) {
      window.requestAnimationFrame(() => scrollToHash(location.hash, false));
    }
  }

  function init() {
    initFormulaCopy();
    initFormulaSearch();
    initAnchors();
    initSidebar();
    initLibraryRouter();
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
  else init();
})();
