/* ===== Quantix — Admin Panel interactions ===== */
document.addEventListener('DOMContentLoaded', () => {
  const t = (key, fallback) => (window.QuantixI18n ? window.QuantixI18n.t(key, fallback) : fallback || key);

  // ---- Role selector: sync data-role attribute for colored apply button ----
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

  // ---- Role filter: sync icon when selection changes ----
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

  // ---- Confirm delete dialog ----
  const overlay = document.getElementById('confirmOverlay');
  const titleEl = document.getElementById('confirmTitle');
  const descEl = document.getElementById('confirmDesc');
  const formEl = document.getElementById('confirmForm');
  let targetAction = '';

  window.confirmAdminDelete = (name, form) => {
    targetAction = form.action;
    if (titleEl) titleEl.textContent = t('admin.delete_user_title', 'Удалить пользователя');
    if (descEl) descEl.textContent = t('admin.delete_confirm', 'Удалить пользователя? Это действие необратимо.') + ' — ' + name;
    if (overlay) overlay.classList.add('is-visible');
    return false;
  };

  const confirmCancel = document.getElementById('confirmCancel');
  if (confirmCancel && overlay) {
    confirmCancel.addEventListener('click', () => {
      overlay.classList.remove('is-visible');
    });
  }

  if (overlay) {
    overlay.addEventListener('click', (e) => {
      if (e.target === overlay) overlay.classList.remove('is-visible');
    });
  }

  const confirmDelete = document.getElementById('confirmDelete');
  if (confirmDelete && formEl) {
    confirmDelete.addEventListener('click', (e) => {
      e.preventDefault();
      formEl.action = targetAction;
      formEl.submit();
    });
  }

  // ---- Inline confirm for destructive forms ----
  // ``data-confirm`` carries the exact text, so moderators see what is about
  // to be removed instead of a generic question.
  document.querySelectorAll('form[data-confirm]').forEach((form) => {
    form.addEventListener('submit', (e) => {
      if (!window.confirm(form.getAttribute('data-confirm'))) {
        e.preventDefault();
      }
    });
  });

  document.querySelectorAll('form[action*="/delete"]:not([data-confirm])').forEach((form) => {
    form.addEventListener('submit', (e) => {
      if (!window.confirm(t('admin.delete_confirm', 'Удалить пользователя? Это действие необратимо.'))) {
        e.preventDefault();
      }
    });
  });

  // ---- Staggered card reveals ----
  document.querySelectorAll('.admin-card, .admin-stat').forEach((el, i) => {
    el.style.opacity = '0';
    el.style.transform = 'translateY(16px)';
    el.style.transition = 'opacity .5s cubic-bezier(0.2,0.7,0.2,1), transform .5s cubic-bezier(0.2,0.7,0.2,1)';
    el.style.transitionDelay = `${80 + i * 90}ms`;
    window.requestAnimationFrame(() => {
      el.style.opacity = '1';
      el.style.transform = 'translateY(0)';
    });
  });

  // ---- Search field focus effect ----
  document.querySelectorAll('.admin-search__field').forEach((field) => {
    field.addEventListener('focusin', () => field.classList.add('focused'));
    field.addEventListener('focusout', () => field.classList.remove('focused'));
  });

  // ---- Language re-render ----
  document.addEventListener('quantix:language', () => {
    document.querySelectorAll('[data-i18n]').forEach((el) => {
      const key = el.getAttribute('data-i18n');
      if (window.QuantixI18n && window.QuantixI18n.dict[key]) {
        el.textContent = window.QuantixI18n.dict[key];
      }
    });
  });
});
