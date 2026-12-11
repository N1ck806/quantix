/* ===== Quantix — personal cabinet interactions ===== */
document.addEventListener('DOMContentLoaded', () => {
  const t = (key, fallback) => (window.QuantixI18n ? window.QuantixI18n.t(key, fallback) : fallback || key);

  // ---- "Days with Quantix" label: correct plural form per language ----
  const memberDaysValue = document.querySelector('[data-member-days]');
  const memberDaysLabel = document.querySelector('[data-member-days-label]');

  const renderMemberDays = () => {
    if (!memberDaysValue || !memberDaysLabel) return;
    const days = Number.parseInt(memberDaysValue.dataset.memberDays || '0', 10) || 0;
    const lang = window.QuantixI18n ? window.QuantixI18n.lang : 'ru';
    const fallback = memberDaysLabel.textContent;
    let label;
    if (lang === 'ru') {
      const mod10 = days % 10;
      const mod100 = days % 100;
      if (mod10 === 1 && mod100 !== 11) {
        label = t('profile.days_one', fallback);
      } else if (mod10 >= 2 && mod10 <= 4 && (mod100 < 10 || mod100 >= 20)) {
        label = t('profile.days_few', fallback);
      } else {
        label = t('profile.days_many', fallback);
      }
    } else if (days === 1) {
      label = t('profile.days_one', fallback);
    } else {
      label = t('profile.days_many', fallback);
    }
    memberDaysLabel.textContent = label;
  };

  renderMemberDays();
  document.addEventListener('quantix:language', renderMemberDays);

  // ---- Phone mask (same format as registration) ----
  document.querySelectorAll('[data-phone-mask]').forEach((input) => {
    input.addEventListener('input', (event) => {
      let digits = event.target.value.replace(/\D/g, '');
      if (digits.startsWith('7')) digits = digits.slice(1);
      if (digits.startsWith('998')) digits = digits.slice(3);
      // Typing the country code by hand leaves "998" in the local part:
      // drop it so "+998 90 123 45 67" can be entered either way.
      if (digits === '998') digits = '';
      if (digits.length > 9) digits = digits.slice(0, 9);
      let formatted = '+998 ';
      if (digits.length > 0) formatted += digits.slice(0, 2);
      if (digits.length > 2) formatted += ' ' + digits.slice(2, 5);
      if (digits.length > 5) formatted += ' ' + digits.slice(5, 7);
      if (digits.length > 7) formatted += ' ' + digits.slice(7, 9);
      event.target.value = formatted;
    });
  });

  // ---- Email confirmation code: digits only ----
  document.querySelectorAll('input[name="code"]').forEach((input) => {
    input.addEventListener('input', () => {
      input.value = input.value.replace(/\D/g, '').slice(0, 6);
    });
  });

  // ---- Copy buttons ----
  const copyText = async (text) => {
    if (navigator.clipboard && window.isSecureContext) {
      try {
        await navigator.clipboard.writeText(text);
        return;
      } catch (error) {
        // Clipboard permissions can be denied; use the legacy fallback below.
      }
    }
    const area = document.createElement('textarea');
    area.value = text;
    area.style.position = 'fixed';
    area.style.opacity = '0';
    document.body.appendChild(area);
    area.select();
    const copied = document.execCommand('copy');
    area.remove();
    if (!copied) throw new Error('Copy command failed');
  };

  document.querySelectorAll('.account-copy').forEach((button) => {
    button.addEventListener('click', async () => {
      const value = button.dataset.copy || '';
      if (!value) return;
      try {
        await copyText(value);
        button.classList.add('is-copied');
        const original = button.textContent;
        button.textContent = t('settings.copied', 'Скопировано');
        window.setTimeout(() => {
          button.classList.remove('is-copied');
          button.textContent = original;
        }, 1600);
      } catch (error) {
        button.textContent = t('settings.copy_failed', 'Не удалось скопировать');
      }
    });
  });

  // ---- Settings navigation: deep links and URL hash ----
  const activateSection = (section) => {
    const link = Array.from(
      document.querySelectorAll('.settings-lab .nav-link[data-section]')
    ).find((item) => item.dataset.section === section);
    if (link) link.click();
  };

  const hash = (window.location.hash || '').replace('#', '');
  if (hash) activateSection(hash);

  document.querySelectorAll('.settings-lab .nav-link[data-section]').forEach((link) => {
    link.addEventListener('click', () => {
      const target = link.getAttribute('href');
      if (target && window.history && window.history.replaceState) {
        window.history.replaceState(null, '', target);
      }
    });
  });

  window.addEventListener('hashchange', () => {
    const next = (window.location.hash || '').replace('#', '');
    if (next) activateSection(next);
  });

  // ---- Telegram: check link status without reloading the page ----
  const telegramCheck = document.getElementById('telegram-check');
  if (telegramCheck) {
    telegramCheck.addEventListener('click', async () => {
      telegramCheck.disabled = true;
      const original = telegramCheck.textContent;
      try {
        const result = await window.QuantixAPI.get('/account/telegram/status');
        if (result.ok && result.data && result.data.linked) {
          telegramCheck.textContent = t('settings.telegram_linked', 'Telegram привязан');
          window.setTimeout(() => window.location.reload(), 500);
          return;
        }
        telegramCheck.textContent = t('settings.telegram_still_waiting', 'Пока не привязан');
      } catch (error) {
        telegramCheck.textContent = t('settings.telegram_check_failed', 'Не удалось проверить');
      }
      window.setTimeout(() => {
        telegramCheck.textContent = original;
        telegramCheck.disabled = false;
      }, 2200);
    });
  }

  // ---- Password strength and confirmation ----
  const newPassword = document.querySelector('[data-password-strength]');
  const confirmPassword = document.querySelector('[data-password-confirm]');
  const strengthHint = document.querySelector('.account-password-hint');
  const matchHint = document.querySelector('.account-password-match');

  const scorePassword = (value) => {
    let score = 0;
    if (value.length >= 8) score += 1;
    if (value.length >= 12) score += 1;
    if (/[a-zа-яё]/.test(value) && /[A-ZА-ЯЁ]/.test(value)) score += 1;
    if (/\d/.test(value)) score += 1;
    if (/[^A-Za-zА-Яа-яЁё0-9]/.test(value)) score += 1;
    return score;
  };

  const updateStrength = () => {
    if (!newPassword || !strengthHint) return;
    const value = newPassword.value;
    if (!value) {
      strengthHint.textContent = t('settings.password_hint', 'Минимум 8 символов.');
      strengthHint.classList.remove('is-strong', 'is-medium');
      return;
    }
    const score = scorePassword(value);
    if (score >= 4) {
      strengthHint.textContent = t('settings.password_strong', 'Надёжный пароль');
      strengthHint.classList.add('is-strong');
      strengthHint.classList.remove('is-medium');
    } else if (score >= 2) {
      strengthHint.textContent = t('settings.password_medium', 'Средняя надёжность');
      strengthHint.classList.add('is-medium');
      strengthHint.classList.remove('is-strong');
    } else {
      strengthHint.textContent = t('settings.password_weak', 'Слабый пароль');
      strengthHint.classList.remove('is-strong', 'is-medium');
    }
  };

  const updateMatch = () => {
    if (!newPassword || !confirmPassword || !matchHint) return;
    if (!confirmPassword.value) {
      matchHint.textContent = '';
      matchHint.classList.remove('is-ok', 'is-bad');
      return;
    }
    const matches = newPassword.value === confirmPassword.value;
    matchHint.textContent = matches
      ? t('settings.password_match', 'Пароли совпадают')
      : t('settings.password_mismatch', 'Пароли не совпадают');
    matchHint.classList.toggle('is-ok', matches);
    matchHint.classList.toggle('is-bad', !matches);
  };

  if (newPassword) newPassword.addEventListener('input', () => { updateStrength(); updateMatch(); });
  if (confirmPassword) confirmPassword.addEventListener('input', updateMatch);

  // ---- Avatar upload ----
  const avatarFileInput = document.getElementById('avatarFileInput');
  const avatarEditBtn = document.querySelector('.avatar-edit-btn');
  const avatarChangeBtn = document.querySelector('.avatar-change-btn');

  const AVATAR_MAX_BYTES = 20 * 1024 * 1024;
  const AVATAR_TYPES = ['image/png', 'image/jpeg', 'image/jpg', 'image/webp', 'image/gif', 'image/bmp', 'image/avif', 'image/tiff', 'image/heic', 'image/heif', ''];
  const AVATAR_TARGET_DIMENSION = 640;
  const AVATAR_TARGET_BYTES = 900 * 1024;

  // The token lives in a hidden form field on the profile page and in the
  // shared <meta> everywhere else; read whichever exists so the cabinet and
  // the settings page behave identically.
  const avatarCsrf = () => {
    const meta = document.querySelector('meta[name="csrf-token"]');
    if (meta && meta.content) return meta.content;
    const field = document.querySelector('input[name="csrf_token"]');
    return field ? field.value : '';
  };

  const showToast = (message, kind = 'error') => {
    if (window.QuantixToast) { window.QuantixToast.show(message, kind, { noTitle: true }); return; }
    const flash = document.createElement('div');
    flash.className = `flash flash-${kind}`;
    const icon = document.createElement('span');
    icon.className = 'flash-icon';
    icon.textContent = kind === 'success' ? '✓' : '⚠';
    const text = document.createElement('span');
    text.textContent = message;
    flash.append(icon, text);
    let container = document.querySelector('.flash-messages');
    if (!container) {
      container = document.createElement('div');
      container.className = 'flash-messages';
      const page = document.querySelector('.account-page') || document.querySelector('main') || document.body;
      page.prepend(container);
    }
    container.appendChild(flash);
    setTimeout(() => flash.remove(), 4000);
  };

  // Error pages (413/400/302-to-login) are HTML, so resp.json() used to throw
  // and every failure collapsed into one meaningless "upload failed".
  const readAvatarResponse = async (resp) => {
    const type = resp.headers.get('content-type') || '';
    if (type.includes('application/json')) {
      try { return await resp.json(); } catch (e) { /* fall through */ }
    }
    if (resp.status === 413) return { ok: false, error: 'file_too_large' };
    if (resp.status === 401) return { ok: false, error: 'auth_required' };
    if (resp.status === 400) return { ok: false, error: 'csrf_failed' };
    return { ok: false, error: 'upload_error' };
  };

  const avatarErrorMessage = (code) => {
    if (code === 'file_too_large') return t('profile.avatar_file_too_large', 'Файл слишком большой. Максимальный размер 20 МБ');
    if (code === 'invalid_type') return t('profile.avatar_invalid_type', 'Этот файл не является изображением');
    if (code === 'auth_required') return t('profile.avatar_session_expired', 'Сессия истекла. Войдите снова и повторите загрузку.');
    if (code === 'csrf_failed') return t('profile.avatar_session_expired', 'Сессия истекла. Войдите снова и повторите загрузку.');
    return t('profile.avatar_upload_error', 'Не удалось загрузить аватар');
  };

  // Refresh every avatar on the page (hero image, initials block, previews),
  // not just the node captured at load time — after an initials→img swap the
  // old reference is detached and later uploads would update nothing.
  const setAvatarEverywhere = (src) => {
    document.querySelectorAll('.account-avatar').forEach((node) => {
      if (node.tagName === 'IMG') {
        node.src = src;
      } else {
        const img = document.createElement('img');
        img.className = node.classList.contains('cab-avatar') ? 'account-avatar cab-avatar' : 'account-avatar';
        img.src = src;
        img.alt = 'Avatar';
        img.draggable = false;
        node.parentNode.replaceChild(img, node);
      }
    });
  };

  // The server judges the image bytes and shrinks them; the browser only
  // has to avoid the old stupid mistakes: empty MIME types from phones,
  // 8 MB camera originals, and a duplicate request after a network hiccup
  // (Render cold start answers slowly or drops the first try).
  const prepareAvatarFile = async (file) => {
    try {
      if (file.size <= AVATAR_TARGET_BYTES) return file;
      const bitmap = await createImageBitmap(file, { imageOrientation: 'from-image' });
      const scale = Math.min(1, AVATAR_TARGET_DIMENSION / Math.max(bitmap.width, bitmap.height));
      const width = Math.max(1, Math.round(bitmap.width * scale));
      const height = Math.max(1, Math.round(bitmap.height * scale));
      const canvas = document.createElement('canvas');
      canvas.width = width;
      canvas.height = height;
      const context = canvas.getContext('2d');
      context.drawImage(bitmap, 0, 0, width, height);
      bitmap.close();
      let quality = 0.88;
      let blob = await new Promise((resolve) => canvas.toBlob(resolve, 'image/jpeg', quality));
      while (blob && blob.size > AVATAR_TARGET_BYTES && quality > 0.45) {
        quality -= 0.12;
        blob = await new Promise((resolve) => canvas.toBlob(resolve, 'image/jpeg', quality));
      }
      if (!blob) return file;
      return new File([blob], 'avatar.jpg', { type: 'image/jpeg', lastModified: Date.now() });
    } catch (error) {
      return file;
    }
  };

  const sendAvatar = async (file, token, attempt = 0) => {
    const formData = new FormData();
    formData.append('csrf_token', token);
    formData.append('avatar', file, file.name || 'avatar');
    try {
      const resp = await fetch('/account/avatar', {
        method: 'POST',
        headers: { 'X-CSRF-Token': token },
        body: formData,
        credentials: 'same-origin',
      });
      const data = await readAvatarResponse(resp);
      // A waking free server often answers 502/503 to the first request.
      if (attempt === 0 && (resp.status === 502 || resp.status === 503 || resp.status === 504)) {
        await new Promise((resolve) => setTimeout(resolve, 3500));
        return sendAvatar(file, token, 1);
      }
      return { resp, data };
    } catch (error) {
      if (attempt === 0) {
        await new Promise((resolve) => setTimeout(resolve, 3500));
        return sendAvatar(file, token, 1);
      }
      throw error;
    }
  };

  if (avatarFileInput && (avatarEditBtn || avatarChangeBtn)) {
    const triggerUpload = () => avatarFileInput.click();
    if (avatarEditBtn) {
      avatarEditBtn.addEventListener('click', (e) => {
        e.preventDefault();
        e.stopPropagation();
        triggerUpload();
      });
    }
    if (avatarChangeBtn) avatarChangeBtn.addEventListener('click', () => triggerUpload());

    avatarFileInput.addEventListener('change', async () => {
      const file = avatarFileInput.files[0];
      if (!file) return;

      // Do not judge a phone photo by the MIME label the browser guessed.
      // The server opens the real bytes; here we only stop absurd inputs.
      if (file.type && !file.type.toLowerCase().startsWith('image/')) {
        showToast(avatarErrorMessage('invalid_type'), 'error');
        avatarFileInput.value = '';
        return;
      }
      if (file.size > AVATAR_MAX_BYTES) {
        showToast(avatarErrorMessage('file_too_large'), 'error');
        avatarFileInput.value = '';
        return;
      }

      const avatarRoot = document.querySelector('[data-avatar-root]');
      if (avatarRoot) avatarRoot.classList.add('is-uploading');

      try {
        const preparedFile = await prepareAvatarFile(file);
        const { resp, data } = await sendAvatar(preparedFile, avatarCsrf());
        if (resp.ok && data.ok && data.avatar_url) {
          setAvatarEverywhere(data.avatar_url);
          showToast(t('profile.avatar_uploaded', 'Аватар обновлён'), 'success');
        } else {
          showToast(avatarErrorMessage(data.error), 'error');
        }
      } catch (error) {
        showToast(t('profile.avatar_upload_error', 'Не удалось загрузить аватар'), 'error');
      } finally {
        if (avatarRoot) avatarRoot.classList.remove('is-uploading');
        avatarFileInput.value = '';
      }
    });
  }

  // ---- Remove avatar ----
  const removeAvatarBtn = document.querySelector('.avatar-remove-btn');
  if (removeAvatarBtn) {
    removeAvatarBtn.addEventListener('click', async () => {
      if (window.QuantixConfirm ? !(await window.QuantixConfirm.ask(t('profile.avatar_remove', 'Удалить аватар?'))) : !confirm(t('profile.avatar_remove', 'Удалить аватар?'))) return;
      try {
        const resp = await fetch('/account/avatar/remove', {
          method: 'POST',
          headers: { 'X-CSRF-Token': avatarCsrf() },
        });
        const data = await readAvatarResponse(resp);
        if (resp.ok && data.ok) {
          location.reload();
        } else {
          showToast(avatarErrorMessage(data.error), 'error');
        }
      } catch (error) {
        showToast(t('profile.avatar_delete_error', 'Не удалось удалить аватар'), 'error');
      }
    });
  }
});
