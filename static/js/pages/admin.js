/* ===== Quantix — Admin Panel interactions ===== */
document.addEventListener('DOMContentLoaded', () => {
  const t = (key, fallback) => (window.QuantixI18n ? window.QuantixI18n.t(key, fallback) : fallback || key);
  const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches || document.documentElement.dataset.animationsOff === '1';

  // ---- Animated counters for a polished landing ----
  if (!reducedMotion) {
    const counters = document.querySelectorAll('[data-count]');
    const run = (el) => {
      const target = parseInt(el.getAttribute('data-count') || '0', 10) || 0;
      const suffix = el.getAttribute('data-count-suffix') || '';
      const start = performance.now();
      const duration = 900;
      const tick = (now) => {
        const p = Math.min((now - start) / duration, 1);
        const eased = 1 - Math.pow(1 - p, 3);
        el.textContent = Math.round(target * eased).toLocaleString('ru-RU') + suffix;
        if (p < 1) requestAnimationFrame(tick);
      };
      requestAnimationFrame(tick);
    };
    if ('IntersectionObserver' in window) {
      const io = new IntersectionObserver((entries) => {
        entries.forEach((entry) => { if (entry.isIntersecting) { run(entry.target); io.unobserve(entry.target); } });
      }, { threshold: 0.3 });
      counters.forEach((el) => io.observe(el));
    } else {
      counters.forEach(run);
    }
  }

  // ---- Role selector / filter colour sync (kept) ----
  document.querySelectorAll('.admin-role-form').forEach((form) => {
    const select = form.querySelector('.admin-role-select');
    const icon = form.querySelector('.admin-role-selector__icon');
    if (!select) return;
    const update = () => {
      const role = select.value;
      form.setAttribute('data-role', role);
      if (icon) {
        icon.className = `admin-role-selector__icon role-${role}`;
        icon.textContent = role[0].toUpperCase();
      }
    };
    select.addEventListener('change', update);
    update();
  });

  document.querySelectorAll('.admin-role-filter').forEach((filter) => {
    const select = filter.querySelector('.admin-role-filter__select');
    const icon = filter.querySelector('.admin-role-filter__icon');
    if (!select || !icon) return;
    const update = () => {
      const role = select.value || 'all';
      icon.className = `admin-role-filter__icon role-${role}`;
      if (role === 'all') {
        icon.innerHTML = '<svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="2.5"><circle cx="12" cy="12" r="10"/><path d="M12 2a10 10 0 0 1 0 20"/></svg>';
      } else {
        icon.textContent = role[0].toUpperCase();
      }
    };
    select.addEventListener('change', update);
    update();
  });

  // ---- Accessible modal confirmation for forms/items marked data-confirm ----
  const overlay = document.getElementById('confirmOverlay');
  const titleEl = document.getElementById('confirmTitle');
  const descEl = document.getElementById('confirmDesc');
  const okBtn = document.getElementById('confirmOk');
  const cancelBtn = document.getElementById('confirmCancel');
  let pendingSubmit = null;
  let lastFocus = null;

  const openConfirm = (desc, onOk) => {
    if (!overlay || !okBtn) { onOk(); return; }
    if (titleEl) titleEl.textContent = t('admin.confirm_title', 'Подтверждение');
    if (descEl) descEl.textContent = desc;
    pendingSubmit = onOk;
    lastFocus = document.activeElement;
    overlay.classList.add('is-visible');
    overlay.setAttribute('aria-hidden', 'false');
    window.setTimeout(() => okBtn.focus(), 30);
  };
  const closeConfirm = () => {
    pendingSubmit = null;
    overlay.classList.remove('is-visible');
    overlay.setAttribute('aria-hidden', 'true');
    if (lastFocus && lastFocus.focus) lastFocus.focus();
  };
  if (okBtn) okBtn.addEventListener('click', () => { const fn = pendingSubmit; closeConfirm(); if (fn) fn(); });
  if (cancelBtn) cancelBtn.addEventListener('click', closeConfirm);
  if (overlay) overlay.addEventListener('click', (e) => { if (e.target === overlay) closeConfirm(); });
  document.addEventListener('keydown', (e) => { if (e.key === 'Escape' && overlay && overlay.classList.contains('is-visible')) closeConfirm(); });

  document.querySelectorAll('form[data-confirm]').forEach((form) => {
    form.addEventListener('submit', (e) => {
      if (!e.isTrusted) return;
      e.preventDefault();
      openConfirm(form.getAttribute('data-confirm') || t('admin.delete_confirm', 'Подтвердить действие?'), () => form.submit());
    });
  });

  // Any other destructive-looking form still gets protection, but stays native if modal markup is absent.
  document.querySelectorAll('form[action*="/delete"]:not([data-confirm])').forEach((form) => {
    form.addEventListener('submit', (e) => {
      if (!e.isTrusted) return;
      e.preventDefault();
      openConfirm(t('admin.delete_confirm', 'Удалить? Это действие нельзя отменить.'), () => form.submit());
    });
  });

  // Legacy helper used by old templates.
  window.confirmAdminDelete = (name, form) => {
    openConfirm(t('admin.delete_confirm', 'Удалить пользователя? Это действие необратимо.') + ' — ' + name, () => form.submit());
    return false;
  };

  // ---- Staggered card reveals: class-based, no inline styles, respect reduced motion ----
  if (!reducedMotion) {
    document.querySelectorAll('.admin-card, .admin-stat, .admin-reveal').forEach((el, i) => {
      el.classList.add('admin-reveal-anim');
      el.style.setProperty('--admin-reveal-delay', `${Math.min(i * 60, 420)}ms`);
    });
  }

  // ---- Search field focus ring (CSS already handles most) ----
  document.querySelectorAll('.admin-search__field').forEach((field) => {
    field.addEventListener('focusin', () => field.classList.add('focused'));
    field.addEventListener('focusout', () => field.classList.remove('focused'));
  });

  // ---- Language re-render for any data-i18n leftovers ----
  document.addEventListener('quantix:language', () => {
    document.querySelectorAll('[data-i18n]').forEach((el) => {
      const key = el.getAttribute('data-i18n');
      if (window.QuantixI18n && window.QuantixI18n.dict[key]) el.textContent = window.QuantixI18n.dict[key];
    });
  });
});
