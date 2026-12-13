/* ===== Quantix — Toasts =====
   One toast stack for the whole site, top-right. Server flashes arrive as
   rendered items in #qx-flashes; scripts call QuantixToast.show(...).
   Entrance drops in from above with a small overshoot; exit fades out. */
(function () {
  'use strict';

  var ICONS = { success: '✓', error: '!', warning: '⚠', info: 'i' };
  var TITLES = {
    ru: { success: 'Готово', error: 'Ошибка', warning: 'Внимание', info: 'Информация' },
    en: { success: 'Done', error: 'Error', warning: 'Attention', info: 'Info' },
    uz: { success: 'Tayyor', error: 'Xato', warning: 'Diqqat', info: 'Ma\u02bblumot' }
  };

  function lang() {
    var l = (document.documentElement.dataset.lang || 'ru').toLowerCase();
    return TITLES[l] ? l : 'ru';
  }
  function durationFor(kind) {
    var base = 4000;
    try {
      var prefs = window.QuantixPrefs;
      if (prefs && typeof prefs.get === 'function') {
        var saved = parseInt(prefs.get('notificationDuration'), 10);
        if (!isNaN(saved) && saved > 0) base = saved;
      }
    } catch (e) { /* defaults stand */ }
    return kind === 'success' ? base : Math.max(base, 5200);
  }
  function stack() {
    var el = document.getElementById('qx-toasts');
    if (!el) {
      el = document.createElement('div');
      el.id = 'qx-toasts';
      el.className = 'qx-toasts';
      el.setAttribute('aria-live', 'polite');
      document.body.appendChild(el);
    }
    return el;
  }
  function dismiss(toast) {
    if (!toast || toast.classList.contains('is-leaving')) return;
    toast.classList.add('is-leaving');
    window.setTimeout(function () { toast.remove(); }, 420);
  }
  function show(message, kind, options) {
    kind = kind || 'info';
    if (['success', 'error', 'warning', 'info'].indexOf(kind) === -1) kind = 'info';
    options = options || {};

    /* "Уведомления браузера": mirror the toast as a system notification
       when the user allowed it and granted permission. */
    try {
      var prefs = window.QuantixPrefs;
      if (prefs && prefs.get('desktopNotifications') === '1'
          && 'Notification' in window && Notification.permission === 'granted') {
        new Notification(TITLES[lang()][kind], { body: String(message || ''), silent: true });
      }
    } catch (e) {}

    var toast = document.createElement('div');
    toast.className = 'qx-toast qx-toast--' + kind;
    toast.setAttribute('role', kind === 'error' ? 'alert' : 'status');

    var icon = document.createElement('span');
    icon.className = 'qx-toast__icon';
    icon.setAttribute('aria-hidden', 'true');
    icon.textContent = ICONS[kind];

    var text = document.createElement('div');
    text.className = 'qx-toast__text';
    if (!options.noTitle && options.title !== '') {
      var title = document.createElement('span');
      title.className = 'qx-toast__title';
      title.textContent = (options.title || TITLES[lang()][kind]) + (message ? ' — ' : '');
      text.appendChild(title);
    }
    var body = document.createElement('span');
    body.textContent = message || '';
    text.appendChild(body);

    var closeButton = document.createElement('button');
    closeButton.type = 'button';
    closeButton.className = 'qx-toast__close';
    closeButton.setAttribute('aria-label', '×');
    closeButton.textContent = '×';
    closeButton.addEventListener('click', function () { dismiss(toast); });

    toast.append(icon, text, closeButton);
    var host = stack();
    host.appendChild(toast);

    /* "Звук уведомлений" gates the toast sound. */
    try {
      var prefs = window.QuantixPrefs;
      if (prefs && typeof prefs.playSound === 'function' && prefs.get('soundNotifications') === '1') {
        prefs.playSound(false, 'notification');
      }
    } catch (e) {}

    var ms = options.duration != null ? options.duration : durationFor(kind);
    if (ms > 0) {
      var timer = window.setTimeout(function () { dismiss(toast); }, ms);
      toast.addEventListener('mouseenter', function () { window.clearTimeout(timer); });
      toast.addEventListener('mouseleave', function () {
        timer = window.setTimeout(function () { dismiss(toast); }, 1600);
      });
    }
    return toast;
  }

  /* Server flashes rendered by base.html, newest last. */
  function mountFlashes() {
    var holder = document.getElementById('qx-flashes');
    if (!holder) return;
    var items = Array.prototype.slice.call(holder.querySelectorAll('[data-flash-kind]'));
    holder.remove();
    items.forEach(function (item, index) {
      var kind = item.getAttribute('data-flash-kind') || 'info';
      var message = item.getAttribute('data-flash-message') || item.textContent.trim();
      window.setTimeout(function () { show(message, kind); }, index * 160);
    });
  }

  window.QuantixToast = { show: show, dismiss: dismiss, mountFlashes: mountFlashes };
  /* Small bridge so page scripts can reuse the same stack. */
  window.showToast = function (message, kind) { return show(message, kind || 'success'); };

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', mountFlashes);
  } else {
    mountFlashes();
  }
})();
