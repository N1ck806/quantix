/* ===== Quantix — Shared confirm dialog =====
   One polished modal for the whole site. Forms opt in with data-confirm
   (optional data-confirm-title / data-confirm-tone). Scripts use
   QuantixConfirm.ask(question, options) -> Promise<boolean>.
   The admin page keeps its own modal markup but routes through this API
   when present, so behaviour and look stay identical everywhere. */
(function () {
  'use strict';

  var ICONS = {
    danger: '<svg viewBox="0 0 24 24" width="26" height="26" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M3 6h18"/><path d="M8 6V4a1 1 0 0 1 1-1h6a1 1 0 0 1 1 1v2"/><path d="M19 6l-1 14a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2L5 6"/><path d="M10 11v6M14 11v6"/></svg>',
    warning: '<svg viewBox="0 0 24 24" width="26" height="26" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M10.3 3.9 1.8 18a2 2 0 0 0 1.7 3h17a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0z"/><path d="M12 9v4"/><path d="M12 17h.01"/></svg>',
    info: '<svg viewBox="0 0 24 24" width="26" height="26" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="10"/><path d="M12 16v-4"/><path d="M12 8h.01"/></svg>'
  };
  var TEXTS = {
    ru: { title: 'Подтверждение', ok: 'Подтвердить', cancel: 'Отмена', danger: 'Удаление', warning: 'Внимание' },
    en: { title: 'Confirmation', ok: 'Confirm', cancel: 'Cancel', danger: 'Delete', warning: 'Attention' },
    uz: { title: 'Tasdiqlash', ok: 'Tasdiqlash', cancel: 'Bekor qilish', danger: "O'chirish", warning: 'Diqqat' }
  };

  function lang() {
    var l = (document.documentElement.dataset.lang || 'ru').toLowerCase();
    return TEXTS[l] ? l : 'ru';
  }
  function toneFor(message) {
    var m = String(message || '').toLowerCase();
    if (/(удалить|удаление|очистить|сбросить|заблокировать|отвязать|отключить|delete|remove|clear|reset|ban|o['\u2019]chirish|tozalash)/.test(m)) return 'danger';
    if (/(осторож|внимание|необратим|warning|caution)/.test(m)) return 'warning';
    return 'info';
  }

  var overlay = null;
  var els = {};
  var pending = null;
  var lastFocus = null;

  function build() {
    if (overlay) return overlay;
    overlay = document.createElement('div');
    overlay.className = 'qx-confirm qx-confirm--info';
    overlay.setAttribute('aria-hidden', 'true');
    overlay.innerHTML =
      '<div class="qx-confirm__backdrop"></div>' +
      '<div class="qx-confirm__card" role="dialog" aria-modal="true" aria-labelledby="qxConfirmTitle" aria-describedby="qxConfirmText">' +
        '<div class="qx-confirm__icon" aria-hidden="true"></div>' +
        '<h3 class="qx-confirm__title" id="qxConfirmTitle"></h3>' +
        '<p class="qx-confirm__text" id="qxConfirmText"></p>' +
        '<div class="qx-confirm__actions">' +
          '<button type="button" class="btn btn-ghost qx-confirm__cancel"></button>' +
          '<button type="button" class="btn qx-confirm__ok"></button>' +
        '</div>' +
      '</div>';
    document.body.appendChild(overlay);
    els.icon = overlay.querySelector('.qx-confirm__icon');
    els.title = overlay.querySelector('.qx-confirm__title');
    els.text = overlay.querySelector('.qx-confirm__text');
    els.cancel = overlay.querySelector('.qx-confirm__cancel');
    els.ok = overlay.querySelector('.qx-confirm__ok');

    els.ok.addEventListener('click', function () { settle(true); });
    els.cancel.addEventListener('click', function () { settle(false); });
    overlay.querySelector('.qx-confirm__backdrop').addEventListener('click', function () { settle(false); });
    document.addEventListener('keydown', function (event) {
      if (event.key === 'Escape' && overlay.classList.contains('is-visible')) settle(false);
    });
    return overlay;
  }

  function settle(value) {
    if (!pending) return;
    var resolve = pending;
    pending = null;
    overlay.classList.remove('is-visible');
    overlay.setAttribute('aria-hidden', 'true');
    if (lastFocus && typeof lastFocus.focus === 'function') lastFocus.focus();
    resolve(value);
  }

  function resolvePendingSilently() {
    if (!pending) return;
    var resolve = pending;
    pending = null;
    resolve(false);
  }

  function ask(message, options) {
    options = options || {};
    build();
    resolvePendingSilently();
    var strings = TEXTS[lang()];
    var tone = options.tone || toneFor(message);
    overlay.className = 'qx-confirm qx-confirm--' + tone;
    els.icon.innerHTML = ICONS[tone] || ICONS.info;
    els.title.textContent = options.title || (tone === 'danger' ? strings.danger : tone === 'warning' ? strings.warning : strings.title);
    els.text.textContent = message || '';
    els.cancel.textContent = options.cancelText || strings.cancel;
    els.ok.textContent = options.okText || (tone === 'danger' ? strings.danger : strings.ok);
    if (tone === 'danger') els.ok.classList.add('btn-danger'); else els.ok.classList.remove('btn-danger');
    lastFocus = document.activeElement;
    return new Promise(function (resolve) {
      pending = resolve;
      overlay.classList.add('is-visible');
      overlay.setAttribute('aria-hidden', 'false');
      window.setTimeout(function () { els.ok.focus(); }, 40);
    });
  }

  /* Forms: data-confirm="question" (+ optional data-confirm-* hints). */
  function bindForms(root) {
    (root || document).querySelectorAll('form[data-confirm]:not([data-confirm-bound])').forEach(function (form) {
      form.setAttribute('data-confirm-bound', '1');
      form.addEventListener('submit', function (event) {
        if (!event.isTrusted || form.dataset.confirmed === '1') return;
        event.preventDefault();
        var question = form.getAttribute('data-confirm') || '';
        ask(question, {
          title: form.getAttribute('data-confirm-title') || undefined,
          tone: form.getAttribute('data-confirm-tone') || undefined,
          okText: form.getAttribute('data-confirm-ok') || undefined,
          cancelText: form.getAttribute('data-confirm-cancel') || undefined
        }).then(function (ok) {
          if (!ok) return;
          form.dataset.confirmed = '1';
          form.submit();
        });
      });
    });
  }

  document.addEventListener('DOMContentLoaded', function () {
    build();
    bindForms(document);
  });

  window.QuantixConfirm = { ask: ask, bindForms: bindForms };
  /* Native-feeling async helper for page scripts. */
  window.confirmAction = function (message, options) { return ask(message, options); };
})();
