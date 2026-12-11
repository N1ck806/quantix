/* ===== Quantix — i18n =====
 * Loads /static/translations/<lang>.json, applies translations to
 * [data-i18n] nodes and keeps html[data-lang] in sync so that the
 * server-rendered library blocks (ru/en/uz) can switch instantly.
 */
(function () {
  'use strict';

  const SUPPORTED = ['ru', 'en', 'uz'];
  const DEFAULT_LANG = 'ru';

  function readStoredLang() {
    try {
      const value = localStorage.getItem('lang');
      return SUPPORTED.includes(value) ? value : DEFAULT_LANG;
    } catch (error) {
      return DEFAULT_LANG;
    }
  }

  function normalize(lang) {
    return SUPPORTED.includes(lang) ? lang : DEFAULT_LANG;
  }

  function setText(el, text) {
    if (!el) return;
    const hasElementChildren = el.children && el.children.length > 0;
    if (!hasElementChildren) {
      el.textContent = text;
      return;
    }
    // Preserve icons/markup: update an explicitly marked label first,
    // otherwise the last non-empty text node.
    const label = el.querySelector('[data-i18n-label]');
    if (label) {
      label.textContent = text;
      return;
    }
    const textNodes = Array.from(el.childNodes).filter(
      (node) => node.nodeType === Node.TEXT_NODE && node.textContent.trim() !== ''
    );
    if (textNodes.length) textNodes[textNodes.length - 1].textContent = text;
  }

  window.QuantixI18n = {
    lang: readStoredLang(),
    dict: {},

    async load(lang, animated = false) {
      const next = normalize(lang);
      this.lang = next;
      // Keep the document state correct even if the network request fails.
      document.documentElement.lang = next;
      document.documentElement.dataset.lang = next;
      try {
        const response = await fetch(`/static/translations/${next}.json`, { cache: 'no-cache' });
        if (!response.ok) throw new Error(`HTTP ${response.status}`);
        const data = await response.json();
        if (!data || typeof data !== 'object') throw new Error('Invalid translation file');
        this.dict = data;
      } catch (error) {
        // Server-rendered Russian remains a usable fallback.
        this.dict = {};
      }
      this.apply(animated);
      document.dispatchEvent(new CustomEvent('quantix:language', { detail: { lang: next } }));
    },

    t(key, fallback) {
      if (Object.prototype.hasOwnProperty.call(this.dict, key)) return this.dict[key];
      return fallback != null ? fallback : key;
    },

    apply(animated = false) {
      const lang = normalize(this.lang);
      this.lang = lang;
      document.documentElement.lang = lang;
      document.documentElement.dataset.lang = lang;

      const collect = (selector, attribute, type) => {
        const targets = [];
        document.querySelectorAll(selector).forEach((el) => {
          const key = el.getAttribute(attribute);
          if (Object.prototype.hasOwnProperty.call(this.dict, key)) {
            targets.push({ el, text: this.dict[key], type });
          }
        });
        return targets;
      };

      const all = [
        ...collect('[data-i18n]', 'data-i18n', 'text'),
        ...collect('[data-i18n-key]', 'data-i18n-key', 'text'),
        ...collect('[data-i18n-placeholder]', 'data-i18n-placeholder', 'placeholder'),
        ...collect('[data-i18n-title]', 'data-i18n-title', 'title'),
        ...collect('[data-i18n-aria-label]', 'data-i18n-aria-label', 'aria-label'),
        ...collect('[data-i18n-alt]', 'data-i18n-alt', 'alt'),
      ];

      const write = (target) => {
        if (target.type === 'placeholder') {
          target.el.setAttribute('placeholder', target.text);
        } else if (target.type === 'title') {
          target.el.setAttribute('title', target.text);
        } else if (target.type === 'aria-label') {
          target.el.setAttribute('aria-label', target.text);
        } else if (target.type === 'alt') {
          target.el.setAttribute('alt', target.text);
        } else {
          setText(target.el, target.text);
        }
      };

      if (!animated || all.length === 0) {
        all.forEach(write);
      } else {
        all.forEach((target, index) => {
          window.setTimeout(() => {
            target.el.style.transition = 'opacity 180ms var(--ease)';
            target.el.style.opacity = '0.45';
            window.setTimeout(() => {
              write(target);
              target.el.style.opacity = '1';
            }, 90);
          }, Math.min(index * 12, 240));
        });
      }

      this.updateUI();
    },

    set(lang) {
      const next = normalize(lang);
      const root = document.getElementById('lang-switch');
      if (root) {
        root.classList.add('lang-changing');
        window.setTimeout(() => root.classList.remove('lang-changing'), 460);
      }
      try {
        localStorage.setItem('lang', next);
      } catch (error) {
        /* localStorage can be unavailable in private mode */
      }
      this.load(next, true);
    },

    updateUI() {
      const root = document.getElementById('lang-switch');
      if (!root) return;
      const LANG_NAMES = { ru: 'Русский', uz: "O'zbek", en: 'English' };
      root.querySelectorAll('.lang-switch__flag').forEach((flag) => {
        if (flag.closest('.lang-switch__menu')) return;
        const match = /(?:^|--)((?:ru|en|uz))$/.exec(flag.className || '');
        const code = match ? match[1] : '';
        const active = code === this.lang;
        flag.toggleAttribute('hidden', !active);
        flag.classList.toggle('is-on', active);
      });
      const btn = root.querySelector('.lang-switch__btn');
      if (btn) {
        const name = LANG_NAMES[this.lang] || this.lang.toUpperCase();
        btn.setAttribute('aria-label', 'Язык: ' + name);
        btn.title = name;
        const codeEl = root.querySelector('.lang-switch__code');
        if (codeEl) codeEl.textContent = this.lang.toUpperCase();
      }
      root.querySelectorAll('.lang-switch__menu li').forEach((li) => {
        const active = li.dataset.value === this.lang;
        li.classList.toggle('is-active', active);
        li.setAttribute('aria-selected', active ? 'true' : 'false');
      });
    },

    init() {
      const root = document.getElementById('lang-switch');
      if (root) {
        const btn = root.querySelector('.lang-switch__btn');
        let openTimer = null;
        let closeTimer = null;
        const setOpen = (open) => {
          root.classList.toggle('open', open);
          if (btn) btn.setAttribute('aria-expanded', open ? 'true' : 'false');
        };
        const close = () => setOpen(false);
        const scheduleOpen = () => {
          if (closeTimer) { clearTimeout(closeTimer); closeTimer = null; }
          if (!root.classList.contains('open') && !openTimer) {
            openTimer = window.setTimeout(() => { openTimer = null; setOpen(true); }, 110);
          }
        };
        const scheduleClose = () => {
          if (openTimer) { clearTimeout(openTimer); openTimer = null; }
          if (!closeTimer) {
            closeTimer = window.setTimeout(() => { closeTimer = null; close(); }, 240);
          }
        };
        const finePointer = window.matchMedia('(hover: hover) and (pointer: fine)').matches;
        if (finePointer) {
          root.addEventListener('mouseenter', scheduleOpen);
          root.addEventListener('mouseleave', scheduleClose);
        }
        root.addEventListener('focusin', scheduleOpen);
        root.addEventListener('focusout', (event) => {
          if (!root.contains(event.relatedTarget)) scheduleClose();
        });
        if (btn) {
          btn.addEventListener('click', (event) => {
            event.stopPropagation();
            if (openTimer) { clearTimeout(openTimer); openTimer = null; }
            if (closeTimer) { clearTimeout(closeTimer); closeTimer = null; }
            // With a mouse the menu already opens on hover; a click after
            // that selects nothing and must not fight the hover state.
            if (finePointer && root.classList.contains('open')) return;
            setOpen(!root.classList.contains('open'));
          });
        }
        root.querySelectorAll('.lang-switch__menu li').forEach((li) => {
          li.addEventListener('click', () => {
            this.set(li.dataset.value);
            close();
          });
        });
        document.addEventListener('click', (event) => {
          if (!root.contains(event.target)) close();
        });
        document.addEventListener('keydown', (event) => {
          if (event.key === 'Escape') close();
        });
        this.updateUI();
      }
      this.load(this.lang, false);
    },
  };

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', () => window.QuantixI18n.init());
  } else {
    window.QuantixI18n.init();
  }
})();
