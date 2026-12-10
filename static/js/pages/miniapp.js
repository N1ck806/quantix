/* ===== Quantix — Telegram mini app =====
 * Exchanges Telegram initData for a Quantix session and renders the
 * account dashboard. The page itself is served by Flask, so all requests
 * stay on the same origin and use the shared SQLite database.
 */
const $ = (selector, root = document) => root.querySelector(selector);
const $$ = (selector, root = document) => Array.from(root.querySelectorAll(selector));

const tg = (window.Telegram && window.Telegram.WebApp) || null;
const META = {
  csrf: ($('meta[name="csrf-token"]') || {}).content || '',
  botUsername: ($('meta[name="telegram-bot-username"]') || {}).content || '',
  publicBaseUrl: ($('meta[name="public-base-url"]') || {}).content || '',
};

const TOKEN_KEY = 'qx:miniapp-token';
const TABS = ['overview', 'profile', 'security', 'help'];
const ERROR_PREFIX = 'miniapp.error.';

const state = {
  profile: null,
  token: safeSessionGet(TOKEN_KEY),
  csrf: META.csrf,
  botUsername: META.botUsername,
  publicBaseUrl: META.publicBaseUrl,
  linked: false,
  telegram: null,
  currentTab: 'overview',
  siteLink: null,
  errorCode: null,
  pendingConfirm: null,
  busy: false,
};

/* ---------- storage / i18n helpers ---------- */
function safeSessionGet(key) {
  try {
    return sessionStorage.getItem(key) || '';
  } catch (error) {
    return '';
  }
}

function safeSessionSet(key, value) {
  try {
    if (value) sessionStorage.setItem(key, value);
    else sessionStorage.removeItem(key);
  } catch (error) {
    /* private mode */
  }
}

function currentLang() {
  return (
    (window.QuantixI18n && window.QuantixI18n.lang) ||
    document.documentElement.dataset.lang ||
    'ru'
  );
}

function t(key, fallback) {
  const i18n = window.QuantixI18n;
  if (i18n && typeof i18n.t === 'function') return i18n.t(key, fallback);
  return fallback != null ? fallback : key;
}

function fmt(key, vars, fallback) {
  let text = t(key, fallback);
  Object.keys(vars || {}).forEach((name) => {
    text = text.split('{' + name + '}').join(String(vars[name]));
  });
  return text;
}

function waitForI18n() {
  return new Promise((resolve) => {
    const i18n = window.QuantixI18n;
    if (i18n && i18n.dict && Object.keys(i18n.dict).length) {
      resolve();
      return;
    }
    let done = false;
    const finish = () => {
      if (done) return;
      done = true;
      resolve();
    };
    document.addEventListener('quantix:language', finish, { once: true });
    window.setTimeout(finish, 1600);
  });
}

/* ---------- API ---------- */
async function api(path, options = {}, config = {}) {
  const headers = { Accept: 'application/json' };
  if (options.body !== undefined) headers['Content-Type'] = 'application/json';
  if (state.token && config.auth !== false) {
    headers.Authorization = 'Bearer ' + state.token;
  }
  if (state.csrf) headers['X-CSRF-Token'] = state.csrf;

  return window.QuantixAPI.request(path, {
    method: options.method || 'GET',
    headers,
    body: options.body === undefined ? undefined : JSON.stringify(options.body),
  });
}

function errorMessage(result) {
  const fields = result && result.payload && result.payload.fields;
  const key = fields && fields.length
    ? ERROR_PREFIX + fields[0]
    : ERROR_PREFIX + ((result && result.error) || 'generic');
  let message = t(key, '');
  if (!message || message === key) message = t('miniapp.error_generic', 'Не удалось выполнить действие.');
  return message;
}

function showToast(message, tone) {
  const toast = $('#miniToast');
  if (!toast) return;
  toast.textContent = message;
  toast.className = 'mini-toast is-visible' + (tone ? ' is-' + tone : '');
  window.clearTimeout(showToast.timer);
  showToast.timer = window.setTimeout(() => {
    toast.classList.remove('is-visible');
  }, 3400);
}

function toastError(result) {
  showToast(errorMessage(result), 'error');
}

/* ---------- views ---------- */
function setView(view) {
  const loading = $('#miniLoading');
  const error = $('#miniError');
  const guest = $('#miniGuest');
  const app = $('#miniApp');
  if (loading) loading.hidden = view !== 'loading';
  if (error) error.hidden = view !== 'error';
  if (guest) guest.hidden = view !== 'guest';
  if (app) app.hidden = view !== 'app';

  if (view === 'app') {
    if (tg && tg.BackButton) {
      try { tg.BackButton.show(); } catch (e) {}
    }
  } else if (tg && tg.BackButton) {
    try { tg.BackButton.hide(); } catch (e) {}
  }
}

function showError(code) {
  state.errorCode = code || 'generic';
  const text = $('#miniErrorText');
  if (text) {
    const key = ERROR_PREFIX + state.errorCode;
    let message = t(key, '');
    if (!message || message === key) {
      message = t('miniapp.error_generic', 'Проверьте соединение и попробуйте снова.');
    }
    text.textContent = message;
  }
  setView('error');
}

function showGuest(telegram) {
  state.telegram = telegram || null;
  state.profile = null;
  state.linked = false;
  renderGuest();
  setView('guest');
}

function botUrl(start) {
  const username = state.botUsername || META.botUsername;
  if (!username) return 'https://t.me/';
  const suffix = start ? '?start=' + encodeURIComponent(start) : '';
  return 'https://t.me/' + username + suffix;
}

function openExternal(url) {
  if (!url) return;
  if (tg && typeof tg.openLink === 'function') {
    try {
      tg.openLink(url, { try_instant_view: false });
      return;
    } catch (error) {
      /* fall through */
    }
  }
  window.open(url, '_blank', 'noopener');
}

function openTelegram(url) {
  if (!url) return;
  if (tg && typeof tg.openTelegramLink === 'function') {
    try {
      tg.openTelegramLink(url);
      return;
    } catch (error) {
      /* fall through */
    }
  }
  openExternal(url);
}

function renderGuest() {
  const hello = $('#miniGuestHello');
  const user = state.telegram;
  if (hello) {
    if (user && user.first_name) {
      hello.textContent = fmt(
        'miniapp.guest_hello',
        { name: user.first_name },
        'Привет, {name}!'
      );
      hello.hidden = false;
    } else {
      hello.hidden = true;
    }
  }
  const bot = botUrl('link');
  const guestBot = $('#miniGuestBot');
  const helpBot = $('#miniHelpBot');
  if (guestBot) guestBot.href = bot;
  if (helpBot) helpBot.href = botUrl('');
}

/* ---------- session ---------- */
async function startSession() {
  state.errorCode = null;
  setView('loading');

  const initData = (tg && tg.initData) || '';
  let initError = null;

  if (initData) {
    const result = await api(
      '/api/telegram/miniapp/session',
      { method: 'POST', body: { init_data: initData } },
      { auth: false }
    );
    if (result.ok) {
      handleSession(result.data);
      return;
    }
    if (result.status === 401) initError = result.error || 'invalid_init_data';
  }

  if (state.token) {
    const me = await api('/api/telegram/miniapp/me', { method: 'GET' });
    if (me.ok) {
      handleSession(Object.assign({}, me.data, { token: state.token }));
      return;
    }
    clearToken();
  }

  // Browser testing: an ordinary Flask session may already be active.
  const cookieResult = await api(
    '/api/telegram/miniapp/session',
    { method: 'POST', body: {} },
    { auth: false }
  );
  if (cookieResult.ok) {
    handleSession(cookieResult.data);
    return;
  }
  if (initError) {
    showError(initError);
    return;
  }
  if (cookieResult.error === 'init_data_required') {
    showGuest(null);
    return;
  }
  showError(cookieResult.error || 'generic');
}

function handleSession(data) {
  if (!data) {
    showError('generic');
    return;
  }
  state.botUsername = data.bot_username || state.botUsername;
  state.publicBaseUrl = data.public_base_url || state.publicBaseUrl;
  if (data.csrf_token) state.csrf = data.csrf_token;

  if (!data.linked || !data.profile) {
    showGuest(data.telegram || null);
    return;
  }

  state.profile = data.profile;
  state.linked = true;
  if (data.token) {
    state.token = data.token;
    safeSessionSet(TOKEN_KEY, data.token);
  }
  renderApp();
  setView('app');
}

function clearToken() {
  state.token = '';
  safeSessionSet(TOKEN_KEY, '');
}

/* ---------- rendering ---------- */
function computeCompletion(profile) {
  if (!profile) return 0;
  const fields = [
    profile.first_name,
    profile.last_name,
    profile.patronymic,
    profile.email_verified,
    profile.telegram_username || profile.telegram_linked_at,
    profile.city,
    profile.birth_date,
    profile.bio,
  ];
  const done = fields.filter(Boolean).length;
  return Math.round((done / fields.length) * 100);
}

function formatDate(value) {
  if (!value) return '—';
  const normalized = String(value).replace(' ', 'T');
  const date = new Date(normalized);
  if (Number.isNaN(date.getTime())) return String(value).slice(0, 10);
  const locales = { ru: 'ru-RU', en: 'en-GB', uz: 'uz-UZ' };
  const locale = locales[currentLang()] || 'ru-RU';
  try {
    return date.toLocaleDateString(locale, { day: 'numeric', month: 'short', year: 'numeric' });
  } catch (error) {
    return date.toLocaleDateString();
  }
}

function setRow(id, value, tone) {
  const row = document.getElementById(id);
  if (!row) return;
  row.textContent = value || '—';
  row.className = tone ? 'mini-' + tone : '';
}

function renderApp() {
  const profile = state.profile;
  if (!profile) return;

  const avatar = $('#miniAvatar');
  const name = $('#miniName');
  if (avatar) avatar.textContent = profile.initials || 'Q';
  if (name) name.textContent = profile.full_name || profile.first_name || 'Quantix';

  const member = $('#miniMemberChip');
  if (member) {
    member.textContent = fmt(
      'miniapp.hero_member',
      { days: profile.member_days || 0 },
      'С нами {days} дн.'
    );
  }

  const completion = computeCompletion(profile);
  const statLogins = $('#miniStatLogins');
  const statDays = $('#miniStatDays');
  const statCompletion = $('#miniStatCompletion');
  if (statLogins) statLogins.textContent = profile.login_count || 0;
  if (statDays) statDays.textContent = profile.member_days || 0;
  if (statCompletion) statCompletion.textContent = completion + '%';

  setRow('miniRowPhone', profile.phone_masked || profile.phone, '');
  setRow(
    'miniRowEmail',
    profile.email_verified ? profile.email : t('miniapp.account_not_set', 'Не указано'),
    profile.email_verified ? 'ok' : 'dim'
  );
  setRow(
    'miniRowTelegram',
    profile.telegram_username
      ? '@' + profile.telegram_username
      : t('miniapp.account_linked', 'Привязан'),
    'ok'
  );
  setRow(
    'miniRowCity',
    profile.city || t('miniapp.account_not_set', 'Не указано'),
    profile.city ? '' : 'dim'
  );
  setRow('miniRowJoined', formatDate(profile.created_at), '');

  const profileStatus = $('#miniProfileStatus');
  if (profileStatus) {
    profileStatus.textContent = fmt(
      'miniapp.profile_completion',
      { percent: completion },
      'Заполнено {percent}%'
    );
  }

  populateProfileForm(profile);
  renderPasswordState(profile);
  renderSiteLink(state.siteLink);
}

function populateProfileForm(profile) {
  const form = $('#miniProfileForm');
  if (!form || !profile) return;
  const set = (name, value) => {
    const field = form.elements[name];
    if (field) field.value = value == null ? '' : value;
  };
  set('first_name', profile.first_name);
  set('last_name', profile.last_name);
  set('patronymic', profile.patronymic);
  set('birth_date', profile.birth_date);
  set('city', profile.city);
  set('bio', profile.bio);
}

function renderPasswordState(profile) {
  const status = $('#miniPasswordStatus');
  const currentWrap = $('#miniCurrentPasswordWrap');
  const submit = $('#miniPasswordSubmit');
  const hasPassword = Boolean(profile && profile.password_set);
  if (status) {
    status.textContent = hasPassword
      ? t('miniapp.password_set', 'Пароль установлен')
      : t('miniapp.password_not_set', 'Пароль не установлен');
    status.classList.toggle('is-muted', !hasPassword);
  }
  if (currentWrap) currentWrap.hidden = !hasPassword;
  if (submit) {
    submit.textContent = hasPassword
      ? t('miniapp.change_password', 'Изменить пароль')
      : t('miniapp.set_password', 'Установить пароль');
  }
}

function renderSiteLink(data) {
  if (!data || !data.url) return;
  $$('[data-site-link-result]').forEach((box) => {
    box.innerHTML = '';
    const text = document.createElement('p');
    text.textContent = fmt(
      'miniapp.site_login_ready',
      { minutes: data.expires_minutes || 10 },
      'Ссылка готова. Откройте её в браузере в течение {minutes} мин.'
    );
    box.appendChild(text);

    const actions = document.createElement('div');
    actions.className = 'mini-linkbox__actions';

    const open = document.createElement('button');
    open.type = 'button';
    open.className = 'mini-btn mini-btn--primary';
    open.textContent = t('miniapp.open_link', 'Открыть ссылку');
    open.addEventListener('click', () => openExternal(data.url));
    actions.appendChild(open);

    const copy = document.createElement('button');
    copy.type = 'button';
    copy.className = 'mini-btn mini-btn--ghost';
    copy.textContent = t('miniapp.copy', 'Копировать');
    copy.addEventListener('click', () => copyText(data.url));
    actions.appendChild(copy);

    box.appendChild(actions);
    box.hidden = false;
  });
}

async function copyText(text) {
  try {
    await navigator.clipboard.writeText(text);
    showToast(t('miniapp.copied', 'Скопировано'), 'success');
    return;
  } catch (error) {
    /* fall back to a temporary textarea */
  }
  const area = document.createElement('textarea');
  area.value = text;
  area.setAttribute('readonly', '');
  area.style.position = 'fixed';
  area.style.opacity = '0';
  document.body.appendChild(area);
  area.select();
  try {
    document.execCommand('copy');
    showToast(t('miniapp.copied', 'Скопировано'), 'success');
  } catch (error) {
    showToast(t('miniapp.error_generic', 'Не удалось выполнить действие.'), 'error');
  }
  document.body.removeChild(area);
}

/* ---------- tabs ---------- */
function switchTab(tab, updateHash = true) {
  if (!TABS.includes(tab)) tab = 'overview';
  state.currentTab = tab;
  $$('.mini-tab').forEach((button) => {
    const active = button.dataset.tab === tab;
    button.classList.toggle('is-active', active);
    button.setAttribute('aria-selected', active ? 'true' : 'false');
  });
  $$('.mini-panel').forEach((panel) => {
    panel.classList.toggle('is-active', panel.dataset.panel === tab);
  });
  if (updateHash && window.history && window.history.replaceState) {
    const base = window.location.pathname + window.location.search;
    window.history.replaceState(null, '', tab === 'overview' ? base : base + '#' + tab);
  }
  if (tg && tg.HapticFeedback && typeof tg.HapticFeedback.selectionChanged === 'function') {
    try { tg.HapticFeedback.selectionChanged(); } catch (error) {}
  }
}

function initTabs() {
  $$('.mini-tab').forEach((button) => {
    button.addEventListener('click', () => switchTab(button.dataset.tab));
  });
  const initial = (window.location.hash || '').replace('#', '');
  if (TABS.includes(initial)) switchTab(initial, false);
}

/* ---------- forms and actions ---------- */
function setBusy(button, busy) {
  if (!button) return;
  button.disabled = busy;
  button.classList.toggle('is-busy', busy);
}

function initProfileForm() {
  const form = $('#miniProfileForm');
  if (!form) return;
  form.addEventListener('submit', async (event) => {
    event.preventDefault();
    const button = form.querySelector('button[type="submit"]');
    const payload = {
      first_name: (form.elements.first_name.value || '').trim(),
      last_name: (form.elements.last_name.value || '').trim(),
      patronymic: (form.elements.patronymic.value || '').trim(),
      birth_date: (form.elements.birth_date.value || '').trim(),
      city: (form.elements.city.value || '').trim(),
      bio: (form.elements.bio.value || '').trim(),
    };
    if (!payload.first_name || !payload.last_name) {
      showToast(t('miniapp.error.first_name_required', 'Имя и фамилия обязательны.'), 'error');
      return;
    }
    setBusy(button, true);
    const result = await api('/api/telegram/miniapp/profile', { method: 'POST', body: payload });
    setBusy(button, false);
    if (!result.ok) {
      toastError(result);
      return;
    }
    state.profile = result.data.profile;
    if (result.data.csrf_token) state.csrf = result.data.csrf_token;
    renderApp();
    showToast(t('miniapp.saved', 'Профиль обновлён'), 'success');
  });

  const reset = $('#miniProfileReset');
  if (reset) {
    reset.addEventListener('click', () => {
      populateProfileForm(state.profile);
      showToast(t('miniapp.profile_reset', 'Изменения отменены'), '');
    });
  }
}

function initPasswordForm() {
  const form = $('#miniPasswordForm');
  if (!form) return;
  form.addEventListener('submit', async (event) => {
    event.preventDefault();
    const button = $('#miniPasswordSubmit');
    const payload = {
      current_password: form.elements.current_password.value || '',
      new_password: form.elements.new_password.value || '',
      confirm_password: form.elements.confirm_password.value || '',
    };
    if (payload.new_password.length < 8) {
      showToast(t('miniapp.error.password_too_short', 'Пароль должен быть не короче 8 символов.'), 'error');
      return;
    }
    if (payload.new_password !== payload.confirm_password) {
      showToast(t('miniapp.error.passwords_mismatch', 'Пароли не совпадают.'), 'error');
      return;
    }
    setBusy(button, true);
    const result = await api('/api/telegram/miniapp/password', { method: 'POST', body: payload });
    setBusy(button, false);
    if (!result.ok) {
      toastError(result);
      return;
    }
    state.profile = result.data.profile;
    if (result.data.csrf_token) state.csrf = result.data.csrf_token;
    form.reset();
    renderApp();
    showToast(t('miniapp.password_updated', 'Пароль обновлён'), 'success');
  });
}

async function requestSiteLink(button) {
  setBusy(button, true);
  const result = await api('/api/telegram/miniapp/site-link', { method: 'POST', body: {} });
  setBusy(button, false);
  if (!result.ok) {
    toastError(result);
    return;
  }
  state.siteLink = result.data;
  renderSiteLink(result.data);
  showToast(t('miniapp.site_login_ready_short', 'Ссылка готова'), 'success');
}

function initSiteLinks() {
  $$('[data-site-link]').forEach((button) => {
    button.addEventListener('click', () => requestSiteLink(button));
  });
}

function initRefresh() {
  const button = $('#miniRefresh');
  if (!button) return;
  button.addEventListener('click', async () => {
    button.classList.add('is-loading');
    const result = await api('/api/telegram/miniapp/me', { method: 'GET' });
    button.classList.remove('is-loading');
    if (result.status === 401) {
      clearToken();
      startSession();
      return;
    }
    if (!result.ok) {
      toastError(result);
      return;
    }
    state.profile = result.data.profile;
    if (result.data.csrf_token) state.csrf = result.data.csrf_token;
    renderApp();
    showToast(t('miniapp.refreshed', 'Данные обновлены'), 'success');
  });
}

function initLogout() {
  const button = $('#miniLogout');
  if (!button) return;
  button.addEventListener('click', async () => {
    await api('/api/telegram/miniapp/logout', { method: 'POST', body: {} });
    clearToken();
    state.siteLink = null;
    showGuest(tg && tg.initDataUnsafe ? tg.initDataUnsafe.user : null);
    showToast(t('miniapp.logged_out', 'Вы вышли из аккаунта'), '');
  });
}

function openConfirm(titleKey, textKey, onConfirm) {
  const modal = $('#miniModal');
  const title = $('#miniModalTitle');
  const text = $('#miniModalText');
  if (!modal) return;
  if (title) title.textContent = t(titleKey, '');
  if (text) text.textContent = t(textKey, '');
  state.pendingConfirm = onConfirm;
  modal.hidden = false;
}

function closeConfirm() {
  const modal = $('#miniModal');
  if (modal) modal.hidden = true;
  state.pendingConfirm = null;
}

function initModal() {
  $$('[data-modal-cancel]').forEach((element) => {
    element.addEventListener('click', closeConfirm);
  });
  const confirm = $('#miniModalConfirm');
  if (confirm) {
    confirm.addEventListener('click', async () => {
      const action = state.pendingConfirm;
      if (!action) {
        closeConfirm();
        return;
      }
      setBusy(confirm, true);
      try {
        await action();
      } finally {
        setBusy(confirm, false);
        closeConfirm();
      }
    });
  }
  document.addEventListener('keydown', (event) => {
    if (event.key === 'Escape') closeConfirm();
  });
}

function initUnlink() {
  const button = $('#miniUnlink');
  if (!button) return;
  button.addEventListener('click', () => {
    openConfirm('miniapp.unlink_title', 'miniapp.unlink_confirm', async () => {
      const result = await api('/api/telegram/miniapp/unlink', {
        method: 'POST',
        body: { confirm: true },
      });
      if (!result.ok) {
        toastError(result);
        return;
      }
      clearToken();
      state.siteLink = null;
      showGuest(tg && tg.initDataUnsafe ? tg.initDataUnsafe.user : null);
      showToast(t('miniapp.unlinked', 'Telegram отвязан'), 'success');
    });
  });
}

/* ---------- guest / header ---------- */
function initGuest() {
  const guestBot = $('#miniGuestBot');
  const helpBot = $('#miniHelpBot');
  if (guestBot) {
    guestBot.addEventListener('click', (event) => {
      event.preventDefault();
      openTelegram(botUrl('link'));
    });
  }
  if (helpBot) {
    helpBot.addEventListener('click', (event) => {
      event.preventDefault();
      openTelegram(botUrl(''));
    });
  }
  const retry = $('#miniGuestRetry');
  if (retry) retry.addEventListener('click', startSession);
  const errorRetry = $('#miniErrorRetry');
  if (errorRetry) errorRetry.addEventListener('click', startSession);
}

function initHeader() {
  const close = $('#miniClose');
  if (close) {
    close.addEventListener('click', () => {
      if (tg && typeof tg.close === 'function') {
        try { tg.close(); return; } catch (error) {}
      }
      window.close();
    });
  }

  const root = $('#miniLang');
  if (root) {
    const button = $('.mini-lang__btn', root);
    if (button) {
      button.addEventListener('click', (event) => {
        event.stopPropagation();
        const open = root.classList.toggle('open');
        button.setAttribute('aria-expanded', open ? 'true' : 'false');
      });
    }
    $$('[data-lang]', root).forEach((item) => {
      item.addEventListener('click', () => {
        const lang = item.dataset.lang;
        if (window.QuantixI18n && typeof window.QuantixI18n.set === 'function') {
          window.QuantixI18n.set(lang);
        }
        root.classList.remove('open');
        if (button) button.setAttribute('aria-expanded', 'false');
      });
    });
    document.addEventListener('click', (event) => {
      if (!root.contains(event.target)) {
        root.classList.remove('open');
        if (button) button.setAttribute('aria-expanded', 'false');
      }
    });
  }

  setLangCode(currentLang());
}

function setLangCode(lang) {
  const code = $('#miniLangCode');
  if (code) code.textContent = String(lang || 'ru').toUpperCase();
  $$('#miniLang [data-lang]').forEach((item) => {
    item.classList.toggle('is-active', item.dataset.lang === lang);
    item.setAttribute('aria-selected', item.dataset.lang === lang ? 'true' : 'false');
  });
}

function initTelegram() {
  if (!tg) return;
  try { tg.ready(); } catch (error) {}
  try { tg.expand(); } catch (error) {}
  try { tg.setHeaderColor('#0b0e17'); } catch (error) {}
  try { tg.setBackgroundColor('#0b0e17'); } catch (error) {}

  if (tg.BackButton && typeof tg.BackButton.onClick === 'function') {
    tg.BackButton.onClick(() => {
      if (state.currentTab !== 'overview') {
        switchTab('overview');
        return;
      }
      try { tg.close(); } catch (error) {}
    });
  }
}

/* ---------- boot ---------- */
document.addEventListener('DOMContentLoaded', async () => {
  initTelegram();
  initHeader();
  initTabs();
  initGuest();
  initProfileForm();
  initPasswordForm();
  initSiteLinks();
  initRefresh();
  initLogout();
  initUnlink();
  initModal();
  renderGuest();
  await waitForI18n();
  await startSession();
});

document.addEventListener('quantix:language', () => {
  setLangCode(currentLang());
  if (state.profile) renderApp();
  else if (state.telegram) renderGuest();
  if (state.siteLink) renderSiteLink(state.siteLink);
  if (state.errorCode) showError(state.errorCode);
});
