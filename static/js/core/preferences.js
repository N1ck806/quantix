/* ===== Quantix — global preferences engine =====
 *
 * One place that reads the saved preferences (localStorage keys "qx:*") and
 * writes them onto <html> as CSS variables and data-attributes. Loaded in the
 * <head> of every page, before the body is painted, so appearance never
 * flashes. The settings page only calls QuantixPrefs.set(); every other page
 * gets the same result automatically.
 *
 * Public API:
 *   QuantixPrefs.all()                 → plain object of every preference
 *   QuantixPrefs.get(key, fallback)    → one value
 *   QuantixPrefs.set(key, value)       → save + apply + notify
 *   QuantixPrefs.setMany(object)       → save several at once
 *   QuantixPrefs.reset(keys)           → remove keys, restore defaults
 *   QuantixPrefs.apply()               → re-apply everything
 *   QuantixPrefs.playSound(force)      → click sound engine
 *   QuantixPrefs.toggleTheme()         → light/dark, remembers the choice
 *   QuantixPrefs.FONT_OPTIONS / PRESETS / PRESET_COLORS / DEFAULTS
 */
(function () {
  'use strict';

  var STORE = 'qx:';
  var root = document.documentElement;

  var PRESETS = ['graphite', 'slate', 'ink', 'umber', 'neon', 'forest', 'ocean', 'sunset', 'rose', 'mono', 'cyber', 'gold'];

  var PRESET_COLORS = {
    graphite: { bg: '#0d1014', accent: '#3dbeb0', accent2: '#d09a5c', glass: '0.8', shadow: '1', radius: '0.7', texture: 'none' },
    slate: { bg: '#0b1016', accent: '#6ea8dc', accent2: '#59c2c9', glass: '0.86', shadow: '0.9', radius: '1', texture: 'dots' },
    ink: { bg: '#08090b', accent: '#c3ccd6', accent2: '#8f9aa6', glass: '1', shadow: '0.55', radius: '0.35', texture: 'none' },
    umber: { bg: '#12100d', accent: '#d9a05b', accent2: '#b8703f', glass: '0.82', shadow: '1.2', radius: '1.1', texture: 'diagonal' },
    neon: { bg: '#0a0a12', accent: '#a855f7', accent2: '#22d3ee', glass: '0.84', shadow: '1.1', radius: '1', texture: 'dots' },
    forest: { bg: '#0a120d', accent: '#22c55e', accent2: '#84cc16', glass: '0.82', shadow: '1', radius: '1', texture: 'rings' },
    ocean: { bg: '#0a1016', accent: '#0ea5e9', accent2: '#38bdf8', glass: '0.86', shadow: '0.95', radius: '1', texture: 'waves' },
    sunset: { bg: '#120d0a', accent: '#f97316', accent2: '#fb7185', glass: '0.82', shadow: '1.1', radius: '1', texture: 'diagonal' },
    rose: { bg: '#120a0f', accent: '#ec4899', accent2: '#f472b6', glass: '0.84', shadow: '1.05', radius: '1', texture: 'dots' },
    mono: { bg: '#0b0b0b', accent: '#e5e5e5', accent2: '#a3a3a3', glass: '1', shadow: '0.6', radius: '0.35', texture: 'none' },
    cyber: { bg: '#050810', accent: '#00ff9d', accent2: '#00b8ff', glass: '0.78', shadow: '1.2', radius: '0.55', texture: 'grid' },
    gold: { bg: '#100e08', accent: '#f59e0b', accent2: '#fbbf24', glass: '0.82', shadow: '1.15', radius: '1.1', texture: 'diamonds' },
  };

  var FONT_OPTIONS = [
    { key: 'sans', label: 'Inter', stack: '"Inter", system-ui, -apple-system, sans-serif', kind: 'sans' },
    { key: 'roboto', label: 'Roboto', stack: '"Roboto", system-ui, sans-serif', kind: 'sans' },
    { key: 'opensans', label: 'Open Sans', stack: '"Open Sans", system-ui, sans-serif', kind: 'sans' },
    { key: 'lato', label: 'Lato', stack: '"Lato", system-ui, sans-serif', kind: 'sans' },
    { key: 'montserrat', label: 'Montserrat', stack: '"Montserrat", system-ui, sans-serif', kind: 'sans' },
    { key: 'poppins', label: 'Poppins', stack: '"Poppins", system-ui, sans-serif', kind: 'sans' },
    { key: 'nunito', label: 'Nunito', stack: '"Nunito", system-ui, sans-serif', kind: 'sans' },
    { key: 'sourcesans', label: 'Source Sans 3', stack: '"Source Sans 3", system-ui, sans-serif', kind: 'sans' },
    { key: 'ubuntu', label: 'Ubuntu', stack: '"Ubuntu", system-ui, sans-serif', kind: 'sans' },
    { key: 'manrope', label: 'Manrope', stack: '"Manrope", system-ui, sans-serif', kind: 'sans' },
    { key: 'dmsans', label: 'DM Sans', stack: '"DM Sans", system-ui, sans-serif', kind: 'sans' },
    { key: 'rubik', label: 'Rubik', stack: '"Rubik", system-ui, sans-serif', kind: 'sans' },
    { key: 'worksans', label: 'Work Sans', stack: '"Work Sans", system-ui, sans-serif', kind: 'sans' },
    { key: 'exo2', label: 'Exo 2', stack: '"Exo 2", system-ui, sans-serif', kind: 'sans' },
    { key: 'comfortaa', label: 'Comfortaa', stack: '"Comfortaa", system-ui, sans-serif', kind: 'sans' },
    { key: 'ptsans', label: 'PT Sans', stack: '"PT Sans", system-ui, sans-serif', kind: 'sans' },
    { key: 'plexsans', label: 'IBM Plex Sans', stack: '"IBM Plex Sans", system-ui, sans-serif', kind: 'sans' },
    { key: 'raleway', label: 'Raleway', stack: '"Raleway", system-ui, sans-serif', kind: 'sans' },
    { key: 'oswald', label: 'Oswald', stack: '"Oswald", system-ui, sans-serif', kind: 'sans' },
    { key: 'mulish', label: 'Mulish', stack: '"Mulish", system-ui, sans-serif', kind: 'sans' },
    { key: 'barlow', label: 'Barlow', stack: '"Barlow", system-ui, sans-serif', kind: 'sans' },
    { key: 'notosans', label: 'Noto Sans', stack: '"Noto Sans", system-ui, sans-serif', kind: 'sans' },
    { key: 'play', label: 'Play', stack: '"Play", system-ui, sans-serif', kind: 'sans' },
    { key: 'russo', label: 'Russo One', stack: '"Russo One", system-ui, sans-serif', kind: 'sans' },
    { key: 'serif', label: 'Serif', stack: 'Georgia, "Times New Roman", serif', kind: 'serif' },
    { key: 'playfair', label: 'Playfair Display', stack: '"Playfair Display", Georgia, serif', kind: 'serif' },
    { key: 'merriweather', label: 'Merriweather', stack: '"Merriweather", Georgia, serif', kind: 'serif' },
    { key: 'ptserif', label: 'PT Serif', stack: '"PT Serif", Georgia, serif', kind: 'serif' },
    { key: 'lora', label: 'Lora', stack: '"Lora", Georgia, serif', kind: 'serif' },
    { key: 'spectral', label: 'Spectral', stack: '"Spectral", Georgia, serif', kind: 'serif' },
    { key: 'plexserif', label: 'IBM Plex Serif', stack: '"IBM Plex Serif", Georgia, serif', kind: 'serif' },
    { key: 'notoserif', label: 'Noto Serif', stack: '"Noto Serif", Georgia, serif', kind: 'serif' },
    { key: 'garamond', label: 'EB Garamond', stack: '"EB Garamond", Georgia, serif', kind: 'serif' },
    { key: 'crimson', label: 'Crimson Pro', stack: '"Crimson Pro", Georgia, serif', kind: 'serif' },
    { key: 'mono', label: 'JetBrains Mono', stack: '"JetBrains Mono", ui-monospace, monospace', kind: 'mono' },
    { key: 'firacode', label: 'Fira Code', stack: '"Fira Code", ui-monospace, monospace', kind: 'mono' },
    { key: 'sourcecodepro', label: 'Source Code Pro', stack: '"Source Code Pro", ui-monospace, monospace', kind: 'mono' },
    { key: 'inconsolata', label: 'Inconsolata', stack: '"Inconsolata", ui-monospace, monospace', kind: 'mono' },
    { key: 'plexmono', label: 'IBM Plex Mono', stack: '"IBM Plex Mono", ui-monospace, monospace', kind: 'mono' },
    { key: 'ubuntumono', label: 'Ubuntu Mono', stack: '"Ubuntu Mono", ui-monospace, monospace', kind: 'mono' },
    { key: 'robotomono', label: 'Roboto Mono', stack: '"Roboto Mono", ui-monospace, monospace', kind: 'mono' },
    { key: 'ptmono', label: 'PT Mono', stack: '"PT Mono", ui-monospace, monospace', kind: 'mono' },
  ];

  var FONT_ALIASES = {
    'var(--font-sans)': 'sans',
    'var(--font-serif)': 'serif',
    'var(--font-mono)': 'mono'
  };

  var DEFAULTS = {
    font: 'sans',
    monoFont: 'mono',
    headingFont: 'sans',
    fontSize: '16',
    lineHeight: '1.5',
    letterSpacing: '0',
    fontWeight: '400',
    codeLigatures: '1',
    animations: '1',
    sound: '0',
    soundType: 'click',
    soundVolume: '12',
    glassOpacity: '0.8',
    shadowIntensity: '1',
    borderStyle: 'solid',
    bgColor: PRESET_COLORS.graphite.bg,
    accentColor: PRESET_COLORS.graphite.accent,
    accent2Color: PRESET_COLORS.graphite.accent2,
    bgIntensity: '1',
    preset: 'graphite',
    themeMode: 'auto',
    density: 'comfortable',
    sidebarWidth: '260',
    containerWidth: '1200',
    cardGap: '16',
    stickyHeader: '1',
    scrollProgress: '0',
    pageTransitions: '1',
    smoothScroll: '1',
    hoverEffects: '1',
    autoSave: '1',
    confirmDialogs: '1',
    keyboardShortcuts: '1',
    tooltips: '1',
    reducedMotion: '0',
    highContrast: '0',
    focusRing: '1',
    colorBlind: 'none',
    largeTargets: '0',
    underlineLinks: '0',
    lazyLoad: '1',
    reduceEffects: '0',
    animationFps: '60',
    prefetch: '1',
    desktopNotifications: '0',
    soundNotifications: '1',
    notificationDuration: '4000',
    analytics: '0',
    crashReports: '1',
    personalizedAds: '0',
    radiusScale: '1',
    motionSpeed: '1',
    headingWeight: '700',
    uppercaseHeadings: '0',
    texture: 'none',
    scrollbarStyle: 'auto',
    navDensity: 'comfortable',
    language: '',
    debugMode: '0',
    experimental: '0',
    bgMode: 'artwork',
    animatedWallpaper: '0',
    wallpaperStyle: 'aurora',
    wallpaperOpacity: '55',
    wallpaperSpeed: '1',
    gradientStyle: 'preset',
    bgBlur: '0',
    artworkOpacity: '100',
    vignette: '35',
    patternScale: '1',
    patternOpacity: '50',
    headerStyle: 'glass',
    selectionStyle: 'accent',
    buttonStyle: 'gradient',
    buttonSize: 'normal',
    buttonRadius: '1',
    buttonWeight: '600',
    buttonShadow: 'soft',
    buttonUppercase: '0'
  };

  var LEGACY_PRESET_MAP = {
    aurora: 'graphite', ocean: 'slate', midnight: 'slate', mono: 'ink',
    emerald: 'graphite', sunset: 'umber', sakura: 'umber'
  };

  /* ------------------------------------------------------------------ *
   * Account sync
   *
   * localStorage stays the fast paint cache; the account is the source of
   * truth shared by every device. The server sends its copy in
   * window.__QX_SERVER__ before this file runs, so the first paint is right.
   * ------------------------------------------------------------------ */
  var SERVER = window.__QX_SERVER__ || null;
  var SYNC_PATH = '/account/preferences';
  var syncTimer = null;
  var syncState = 'idle';
  var syncing = false;
  var pendingSync = false;

  function csrfToken() {
    var meta = document.querySelector('meta[name="csrf-token"]');
    return meta ? meta.getAttribute('content') : '';
  }

  function accountSyncAvailable() {
    return !!(SERVER && SERVER.userId);
  }

  function notifySync() {
    document.dispatchEvent(new CustomEvent('quantix:prefs-sync', { detail: { state: syncState } }));
  }

  function reconcileServer() {
    if (!accountSyncAvailable()) return;
    var payload = SERVER.preferences || {};
    var serverRev = String(SERVER.rev || '');
    var owner = read('prefsOwner');
    var localRev = read('syncRev') || '';
    if (owner && String(owner) !== String(SERVER.userId)) {
      /* A different account was used in this browser: its look must not leak
         into this one, so start from the defaults before adopting the server
         copy. */
      Object.keys(DEFAULTS).forEach(drop);
      drop('syncRev');
      localRev = '';
    }
    write('prefsOwner', String(SERVER.userId));
    if (serverRev && serverRev !== localRev && (!localRev || serverRev > localRev)) {
      Object.keys(payload).forEach(function (key) {
        if (Object.prototype.hasOwnProperty.call(DEFAULTS, key)) write(key, payload[key]);
      });
      write('syncRev', serverRev);
    }
  }

  function saveToAccount() {
    if (!accountSyncAvailable() || syncing) {
      if (syncing) pendingSync = true;
      return;
    }
    syncing = true;
    syncState = 'saving';
    notifySync();
    var headers = { 'Content-Type': 'application/json', 'Accept': 'application/json' };
    var token = csrfToken();
    if (token) headers['X-CSRF-Token'] = token;
    fetch(SYNC_PATH, {
      method: 'POST',
      credentials: 'same-origin',
      headers: headers,
      body: JSON.stringify({ preferences: all() })
    }).then(function (response) {
      if (!response.ok) throw new Error('sync ' + response.status);
      return response.json();
    }).then(function (data) {
      if (data && data.rev) {
        write('syncRev', data.rev);
        SERVER.rev = data.rev;
      }
      syncState = 'saved';
    }).catch(function () {
      /* Offline or a transient error: the local copy stays authoritative and
         the next change retries the save. */
      syncState = 'error';
    }).then(function () {
      syncing = false;
      notifySync();
      if (pendingSync) {
        pendingSync = false;
        scheduleSync(0);
      }
    });
  }

  function pullFromAccount() {
    if (!accountSyncAvailable()) return Promise.resolve(null);
    return fetch(SYNC_PATH, {
      credentials: 'same-origin',
      headers: { 'Accept': 'application/json' }
    }).then(function (response) {
      if (!response.ok) throw new Error('reload ' + response.status);
      return response.json();
    }).then(function (data) {
      var payload = (data && data.preferences) || {};
      Object.keys(DEFAULTS).forEach(function (key) {
        if (Object.prototype.hasOwnProperty.call(payload, key)) write(key, payload[key]);
      });
      if (data && data.rev) {
        write('syncRev', data.rev);
        if (SERVER) SERVER.rev = data.rev;
      }
      syncState = 'saved';
      notifySync();
      return apply();
    });
  }

  function scheduleSync(delay) {
    if (!accountSyncAvailable()) return;
    window.clearTimeout(syncTimer);
    syncTimer = window.setTimeout(saveToAccount, typeof delay === 'number' ? delay : 700);
  }

  function bootstrapSync() {
    if (!accountSyncAvailable()) return;
    var serverRev = String(SERVER.rev || '');
    var localRev = read('syncRev') || '';
    if (!serverRev) {
      /* First save for this account: promote the current look to the account. */
      scheduleSync(1500);
      return;
    }
    if (localRev && localRev > serverRev) scheduleSync(1500);
  }

  function applyLanguagePref(lang) {
    if (!lang || !window.QuantixI18n) return;
    if (window.QuantixI18n.lang && window.QuantixI18n.lang !== lang) {
      try { window.QuantixI18n.set(lang); } catch (error) {}
    }
  }

  function read(key) {
    try {
      var value = localStorage.getItem(STORE + key);
      return value === null ? undefined : value;
    } catch (error) {
      return undefined;
    }
  }

  function write(key, value) {
    try {
      localStorage.setItem(STORE + key, String(value));
    } catch (error) { /* private mode: preferences just stay in memory */ }
  }

  function drop(key) {
    try { localStorage.removeItem(STORE + key); } catch (error) {}
  }

  function all() {
    var out = {};
    Object.keys(DEFAULTS).forEach(function (key) {
      var stored = read(key);
      out[key] = stored === undefined ? DEFAULTS[key] : stored;
    });
    return out;
  }

  function hexToRgb(hex) {
    var value = String(hex || '').trim().replace('#', '');
    if (value.length === 3) {
      value = value.charAt(0) + value.charAt(0) + value.charAt(1) + value.charAt(1) + value.charAt(2) + value.charAt(2);
    }
    if (!/^[0-9a-fA-F]{6}$/.test(value)) return null;
    var num = parseInt(value, 16);
    return [(num >> 16) & 255, (num >> 8) & 255, num & 255];
  }

  function blend(a, b) {
    var ca = hexToRgb(a);
    var cb = hexToRgb(b);
    if (!ca || !cb) return null;
    return ca.map(function (channel, index) {
      return Math.round((channel + cb[index]) / 2);
    });
  }

  function fontOption(key) {
    return FONT_OPTIONS.filter(function (option) { return option.key === key; })[0] || FONT_OPTIONS[0];
  }

  function normalizeFontKey(value) {
    if (!value) return 'sans';
    var alias = FONT_ALIASES[value] || value;
    var found = fontOption(alias);
    if (found.key === alias) return alias;
    // Stored raw stack from an older version.
    var match = FONT_OPTIONS.filter(function (option) { return option.stack === value; })[0];
    return match ? match.key : 'sans';
  }

  var mediaLight = null;
  try { mediaLight = window.matchMedia('(prefers-color-scheme: light)'); } catch (error) {}

  function resolveTheme(mode) {
    if (mode === 'light' || mode === 'dark') return mode;
    return mediaLight && mediaLight.matches ? 'light' : 'dark';
  }

  function applyTheme(mode) {
    var theme = resolveTheme(mode);
    if (theme === 'light') root.setAttribute('data-theme', 'light');
    else root.removeAttribute('data-theme');
    try { localStorage.setItem('theme', theme); } catch (error) {}
  }

  function ensureProgressBar() {
    if (document.querySelector('.qx-progress')) return;
    var bar = document.createElement('div');
    bar.className = 'qx-progress';
    bar.setAttribute('aria-hidden', 'true');
    bar.innerHTML = '<span class="qx-progress__fill"></span>';
    (document.body || document.documentElement).appendChild(bar);
    var fill = bar.querySelector('.qx-progress__fill');
    var ticking = false;
    var update = function () {
      ticking = false;
      if (read('scrollProgress') !== '1') return;
      var max = document.documentElement.scrollHeight - window.innerHeight;
      var ratio = max > 0 ? Math.min(1, Math.max(0, window.scrollY / max)) : 0;
      fill.style.transform = 'scaleX(' + ratio + ')';
    };
    window.addEventListener('scroll', function () {
      if (ticking) return;
      ticking = true;
      window.requestAnimationFrame(update);
    }, { passive: true });
    window.addEventListener('resize', update, { passive: true });
    update();
  }

  /* Native `title` tooltips: stripped (and restorable) when the user turns
     "Подсказки" off, so every hint on every page really disappears. */
  var stashedTitles = [];
  function applyTooltips(on) {
    if (on) {
      stashedTitles.forEach(function (record) {
        if (record.el.isConnected) record.el.setAttribute('title', record.text);
      });
      stashedTitles = [];
      return;
    }
    document.querySelectorAll('[title]').forEach(function (el) {
      var text = el.getAttribute('title');
      if (!text) return;
      stashedTitles.push({ el: el, text: text });
      el.removeAttribute('title');
    });
    /* Elements added later (page scripts render more of them) are caught by
       the MutationObserver while the setting stays off. */
    observeTitles();
  }

  var titleObserver = null;
  function observeTitles() {
    if (titleObserver || typeof MutationObserver === 'undefined' || !document.body) return;
    titleObserver = new MutationObserver(function () {
      if (read('tooltips') === '0') applyTooltips(false);
    });
    titleObserver.observe(document.body, { childList: true, subtree: true, attributes: true, attributeFilter: ['title'] });
  }

  function pauseDecorations(paused) {
    var svg = document.querySelector('.bg-svg');
    if (!svg || typeof svg.pauseAnimations !== 'function') return;
    try {
      if (paused) svg.pauseAnimations();
      else svg.unpauseAnimations();
    } catch (error) {}
  }

  function apply() {
    var s = all();

    /* ---- appearance preset (with a one-time migration from the old keys) ---- */
    var preset = PRESETS.indexOf(s.preset) !== -1 ? s.preset : null;
    if (!preset) {
      var legacy = read('bg');
      preset = LEGACY_PRESET_MAP[legacy] || 'graphite';
      ['bg', 'bgStyle', 'glow', 'accent', 'accent2', 'radius'].forEach(drop);
      write('preset', preset);
      s.preset = preset;
    }
    root.setAttribute('data-preset', preset);

    /* ---- palette: custom colours always win, so they reach every element ---- */
    var palette = PRESET_COLORS[preset] || PRESET_COLORS.graphite;
    var bgColor = /^#[0-9a-fA-F]{3,6}$/.test(s.bgColor) ? s.bgColor : palette.bg;
    var accentColor = /^#[0-9a-fA-F]{3,6}$/.test(s.accentColor) ? s.accentColor : palette.accent;
    var accent2Color = /^#[0-9a-fA-F]{3,6}$/.test(s.accent2Color) ? s.accent2Color : palette.accent2;
    root.style.setProperty('--bg-base', bgColor);
    root.style.setProperty('--accent', accentColor);
    root.style.setProperty('--accent-2', accent2Color);
    var rgb1 = hexToRgb(accentColor);
    var rgb2 = hexToRgb(accent2Color);
    var rgb3 = blend(accentColor, accent2Color);
    if (rgb1) root.style.setProperty('--bg-rgb-1', rgb1.join(', '));
    if (rgb2) root.style.setProperty('--bg-rgb-2', rgb2.join(', '));
    if (rgb3) root.style.setProperty('--bg-rgb-3', rgb3.join(', '));
    root.style.setProperty('--bg-intensity', String(Number(s.bgIntensity) || 1));

    /* ---- theme ---- */
    applyTheme(s.themeMode);

    /* ---- typography ---- */
    var font = fontOption(normalizeFontKey(s.font));
    var heading = fontOption(normalizeFontKey(s.headingFont));
    var mono = fontOption(normalizeFontKey(s.monoFont));
    root.style.setProperty('--font', font.stack);
    root.style.setProperty('--font-heading', heading.stack);
    root.style.setProperty('--mono', mono.stack);
    root.style.setProperty('--font-size-base', (parseFloat(s.fontSize) || 16) + 'px');
    root.style.setProperty('--line-height-base', String(s.lineHeight || '1.5'));
    root.style.setProperty('--letter-spacing-base', (parseFloat(s.letterSpacing) || 0) + 'px');
    root.style.setProperty('--font-weight-base', String(s.fontWeight || '400'));
    root.style.fontFeatureSettings = s.codeLigatures === '1' ? '"liga" 1, "calt" 1' : '"liga" 0, "calt" 0';
    root.style.setProperty('--font-weight-heading', String(s.headingWeight || '700'));

    /* ---- shape, motion and texture ---- */
    var radius = Math.min(1.8, Math.max(0.3, parseFloat(s.radiusScale) || 1));
    root.style.setProperty('--radius-sm', (6 * radius).toFixed(1) + 'px');
    root.style.setProperty('--radius-md', (12 * radius).toFixed(1) + 'px');
    root.style.setProperty('--radius-lg', (20 * radius).toFixed(1) + 'px');

    var speed = Math.min(1.8, Math.max(0.3, parseFloat(s.motionSpeed) || 1));
    root.style.setProperty('--dur-fast', Math.round(150 * speed) + 'ms');
    root.style.setProperty('--dur-med', Math.round(300 * speed) + 'ms');
    root.style.setProperty('--dur-slow', Math.round(600 * speed) + 'ms');

    root.setAttribute('data-heading-case', s.uppercaseHeadings === '1' ? 'upper' : 'normal');
    root.setAttribute('data-texture', s.texture || 'none');
    root.setAttribute('data-scrollbar', s.scrollbarStyle || 'auto');
    root.setAttribute('data-nav-density', s.navDensity || 'comfortable');

    /* ---- page background: mode, gradient, blur, pattern, vignette ---- */
    root.setAttribute('data-bg-mode',
      ['gradient', 'artwork', 'pattern', 'solid'].indexOf(s.bgMode) !== -1 ? s.bgMode : 'artwork');
    root.setAttribute('data-gradient', s.gradientStyle || 'preset');
    root.setAttribute('data-wallpaper',
      ['aurora', 'hexgrid', 'dots', 'waves', 'none'].indexOf(s.wallpaperStyle) !== -1 && s.animatedWallpaper === '1'
        ? s.wallpaperStyle : 'none');
    root.setAttribute('data-wallpaper-on', s.animatedWallpaper === '1' ? '1' : '0');
    var wallpaperOpacity = parseFloat(s.wallpaperOpacity);
    if (isNaN(wallpaperOpacity)) wallpaperOpacity = 55;
    root.style.setProperty('--qx-wallpaper-opacity',
      String(Math.min(1, Math.max(0, wallpaperOpacity / 100))));
    root.style.setProperty('--qx-wallpaper-speed',
      String(Math.min(2.5, Math.max(0.25, parseFloat(s.wallpaperSpeed) || 1))));
    root.style.setProperty('--qx-bg-blur',
      Math.min(24, Math.max(0, parseFloat(s.bgBlur) || 0)) + 'px');
    var artworkOpacity = parseFloat(s.artworkOpacity);
    if (isNaN(artworkOpacity)) artworkOpacity = 100;
    root.style.setProperty('--qx-artwork-opacity',
      String(Math.min(1, Math.max(0, artworkOpacity / 100))));
    var vignette = parseFloat(s.vignette);
    if (isNaN(vignette)) vignette = 35;
    root.style.setProperty('--vignette-strength',
      String(Math.min(1, Math.max(0, vignette / 100))));
    var patternOpacity = parseFloat(s.patternOpacity);
    if (isNaN(patternOpacity)) patternOpacity = 50;
    root.style.setProperty('--pattern-opacity',
      String(Math.min(1, Math.max(0, patternOpacity / 100))));
    root.style.setProperty('--pattern-scale',
      String(Math.min(2.5, Math.max(0.4, parseFloat(s.patternScale) || 1))));

    /* ---- header, text selection and buttons ---- */
    root.setAttribute('data-header-style', s.headerStyle || 'glass');
    root.setAttribute('data-selection', s.selectionStyle || 'accent');
    root.setAttribute('data-btn-style', s.buttonStyle || 'gradient');
    root.setAttribute('data-btn-size', s.buttonSize || 'normal');
    root.setAttribute('data-btn-weight', s.buttonWeight || '600');
    root.setAttribute('data-btn-shadow', s.buttonShadow || 'soft');
    root.setAttribute('data-btn-case', s.buttonUppercase === '1' ? 'upper' : 'normal');
    root.style.setProperty('--btn-radius-scale',
      String(Math.min(2, Math.max(0.2, parseFloat(s.buttonRadius) || 1))));

    /* ---- surfaces / layout ---- */
    root.style.setProperty('--glass-opacity', String(s.glassOpacity || '0.8'));
    root.style.setProperty('--shadow-intensity', String(s.shadowIntensity || '1'));
    root.style.setProperty('--border-style', s.borderStyle || 'solid');
    root.style.setProperty('--container-max', (parseFloat(s.containerWidth) || 1200) + 'px');
    root.style.setProperty('--card-gap', (parseFloat(s.cardGap) || 16) + 'px');
    root.style.setProperty('--sidebar-width', (parseFloat(s.sidebarWidth) || 260) + 'px');

    /* ---- behaviour switches that the CSS understands ---- */
    var flag = function (name, on) { root.setAttribute('data-' + name, on ? '1' : '0'); };
    if (s.animations === '1') root.removeAttribute('data-animations-off');
    else root.setAttribute('data-animations-off', '1');
    flag('sticky-header', s.stickyHeader === '1');
    flag('page-transitions', s.pageTransitions === '1');
    flag('hover-effects', s.hoverEffects === '1');
    flag('focus-ring', s.focusRing === '1');
    flag('large-targets', s.largeTargets === '1');
    flag('underline-links', s.underlineLinks === '1');
    flag('reduced-motion', s.reducedMotion === '1');
    flag('high-contrast', s.highContrast === '1');
    flag('debug', s.debugMode === '1');
    flag('reduce-effects', s.reduceEffects === '1');
    flag('scroll-progress', s.scrollProgress === '1');
    flag('tooltips', s.tooltips === '1');
    flag('keyboard-shortcuts', s.keyboardShortcuts === '1');
    flag('experimental', s.experimental === '1');
    root.setAttribute('data-colorblind', s.colorBlind || 'none');
    root.setAttribute('data-density', s.density || 'comfortable');
    root.setAttribute('data-anim-fps', s.animationFps === '30' ? '30' : '60');
    root.style.scrollBehavior = s.smoothScroll === '1' ? 'smooth' : 'auto';

    /* "Подсказки": remove / restore native title hints everywhere. */
    if (document.body) applyTooltips(s.tooltips === '1');

    pauseDecorations(s.animations !== '1' || s.animationFps === '30' || s.reduceEffects === '1' || s.reducedMotion === '1' || s.animatedWallpaper !== '1');

    /* ---- legacy values other inline snippets may still read ---- */
    write('fontValue', font.stack);
    write('monoFontValue', mono.stack);
    write('headingFontValue', heading.stack);
    try {
      localStorage.removeItem('qx:radius');
      localStorage.removeItem('qx:accent');
      localStorage.removeItem('qx:accent2');
    } catch (error) {}

    document.dispatchEvent(new CustomEvent('quantix:prefs', { detail: s }));
    return s;
  }

  var audioCtx = null;
  function playSound(force, kind) {
    /* A toast is part of the notification family: "Звук уведомлений" gates
       it, while the plain interface click follows "Звук интерфейса". */
    var s = all();
    if (kind === 'notification') {
      if (!force && s.soundNotifications !== '1') return;
    } else if (!force && s.sound !== '1') return;
    var Audio = window.AudioContext || window.webkitAudioContext;
    if (!Audio) return;
    try {
      if (!audioCtx) audioCtx = new Audio();
      if (audioCtx.state === 'suspended') audioCtx.resume();
      var volume = Math.max(0, Math.min(1, (parseFloat(s.soundVolume) || 12) / 100));
      var type = s.soundType || 'click';
      var now = audioCtx.currentTime;
      var osc = audioCtx.createOscillator();
      var gain = audioCtx.createGain();
      if (type === 'pop') {
        osc.type = 'triangle';
        osc.frequency.setValueAtTime(600, now);
        osc.frequency.exponentialRampToValueAtTime(920, now + 0.05);
      } else if (type === 'beep') {
        osc.type = 'square';
        osc.frequency.setValueAtTime(880, now);
      } else if (type === 'chime') {
        osc.type = 'sine';
        osc.frequency.setValueAtTime(1046.5, now);
        osc.frequency.setValueAtTime(1318.5, now + 0.08);
      } else if (type === 'soft') {
        osc.type = 'sine';
        osc.frequency.setValueAtTime(520, now);
        osc.frequency.exponentialRampToValueAtTime(640, now + 0.1);
      } else {
        osc.type = 'sine';
        osc.frequency.setValueAtTime(900, now);
        osc.frequency.exponentialRampToValueAtTime(1100, now + 0.06);
      }
      gain.gain.setValueAtTime(Math.max(0.001, volume), now);
      gain.gain.exponentialRampToValueAtTime(0.001, now + 0.14);
      osc.connect(gain);
      gain.connect(audioCtx.destination);
      osc.start(now);
      osc.stop(now + 0.16);
    } catch (error) {}
  }

  function set(key, value) {
    write(key, value);
    if (key === 'desktopNotifications' && value === '1' && 'Notification' in window && Notification.permission === 'default') {
      try { Notification.requestPermission(); } catch (error) {}
    }
    /* The language chosen on the settings page must apply right now, not
       after a reload. applyLanguagePref reads QuantixI18n, which is a module
       loaded after this script, so it is safe to call on every change. */
    if (key === 'language') applyLanguagePref(value);
    if (read('autoSave') === '1') scheduleSync();
    return apply();
  }

  function setMany(values) {
    Object.keys(values).forEach(function (key) { write(key, values[key]); });
    if (Object.prototype.hasOwnProperty.call(values, 'language')) applyLanguagePref(values.language);
    if (read('autoSave') === '1') scheduleSync();
    return apply();
  }

  function reset(keys) {
    var target = Array.isArray(keys) ? keys : Object.keys(DEFAULTS);
    target.forEach(drop);
    /* Restoring defaults also restores the browser language choice. */
    if (target.indexOf('language') !== -1) {
      try { localStorage.removeItem('lang'); } catch (error) {}
      applyLanguagePref('');
    }
    if (read('autoSave') === '1') scheduleSync();
    return apply();
  }

  var prefetchDone = {};
  function wirePrefetch() {
    if (read('prefetch') !== '1') return;
    document.addEventListener('mouseover', function (event) {
      var link = event.target && event.target.closest ? event.target.closest('a[href]') : null;
      if (!link) return;
      var url;
      try { url = new URL(link.href, window.location.href); } catch (error) { return; }
      if (url.origin !== window.location.origin || prefetchDone[url.pathname]) return;
      prefetchDone[url.pathname] = true;
      var tag = document.createElement('link');
      tag.rel = 'prefetch';
      tag.href = url.href;
      tag.as = 'document';
      document.head.appendChild(tag);
    }, { passive: true });
  }

  function wireImages() {
    var lazy = read('lazyLoad') !== '0';
    document.querySelectorAll('main img').forEach(function (img) {
      if (!img.hasAttribute('loading') && lazy) img.setAttribute('loading', 'lazy');
      if (!img.hasAttribute('decoding') && lazy) img.setAttribute('decoding', 'async');
      if (!lazy) img.setAttribute('loading', 'eager');
    });
  }

  /* Error reporting is opt-in: only when the setting is on do we remember
     recent errors locally for debugging. Never throws. */
  function wireCrashReports() {
    function remember(message) {
      try {
        var saved = [];
        try { saved = JSON.parse(localStorage.getItem(STORE + 'crashLog') || '[]'); } catch (e) {}
        if (!Array.isArray(saved)) saved = [];
        saved.push({ t: Date.now(), message: String(message || '').slice(0, 300) });
        localStorage.setItem(STORE + 'crashLog', JSON.stringify(saved.slice(-20)));
      } catch (e) {}
    }
    window.addEventListener('error', function (event) {
      if (read('crashReports') !== '1') return;
      remember(event.message);
    });
    window.addEventListener('unhandledrejection', function (event) {
      if (read('crashReports') !== '1') return;
      remember(event.reason && event.reason.message ? event.reason.message : String(event.reason || ''));
    });
  }

  function trackEvent(name) {
    if (read('analytics') !== '1') return;
    try {
      var saved = [];
      try { saved = JSON.parse(localStorage.getItem(STORE + 'analyticsLog') || '[]'); } catch (e) {}
      if (!Array.isArray(saved)) saved = [];
      saved.push({ t: Date.now(), event: String(name || '').slice(0, 80) });
      localStorage.setItem(STORE + 'analyticsLog', JSON.stringify(saved.slice(-50)));
    } catch (e) {}
  }

  function ensureExtras() {
    ensureProgressBar();
    wirePrefetch();
    wireImages();
    wireCrashReports();
    trackEvent('pageview');
    /* Lazy-load and prefetch toggles must react without a reload. */
    document.addEventListener('quantix:prefs', function () {
      wirePrefetch();
      wireImages();
    });

    /* The language chosen in settings is part of the account too. */
    applyLanguagePref(read('language'));
    document.addEventListener('quantix:language', function (event) {
      var lang = event.detail && event.detail.lang;
      if (!lang || read('language') === lang) return;
      write('language', lang);
      if (read('autoSave') === '1') scheduleSync(400);
    });

    /* Sound on every interactive element across the site, not just settings. */
    document.addEventListener('click', function (event) {
      var target = event.target;
      if (!target || !target.closest) return;
      var hit = target.closest('button, .btn, [role="button"], input[type="submit"], .nav-item, .q-select__option, .st-toggle, .qx-preset');
      if (!hit || hit.closest('[data-no-sound]')) return;
      playSound(false);
    }, true);

    if (mediaLight) {
      var onChange = function () {
        var mode = read('themeMode');
        if (!mode || mode === 'auto') applyTheme('auto');
      };
      if (typeof mediaLight.addEventListener === 'function') mediaLight.addEventListener('change', onChange);
      else if (typeof mediaLight.addListener === 'function') mediaLight.addListener(onChange);
    }

    window.addEventListener('storage', function (event) {
      if (event.key && event.key.indexOf(STORE) === 0) apply();
    });
  }

  function toggleTheme() {
    var next = resolveTheme(read('themeMode')) === 'light' ? 'dark' : 'light';
    return set('themeMode', next);
  }

  window.QuantixPrefs = {
    DEFAULTS: DEFAULTS,
    PRESETS: PRESETS,
    PRESET_COLORS: PRESET_COLORS,
    FONT_OPTIONS: FONT_OPTIONS,
    all: all,
    get: function (key, fallback) {
      var value = read(key);
      return value === undefined ? (DEFAULTS[key] !== undefined ? DEFAULTS[key] : fallback) : value;
    },
    set: set,
    setMany: setMany,
    reset: reset,
    apply: apply,
    playSound: playSound,
    toggleTheme: toggleTheme,
    account: accountSyncAvailable,
    sync: {
      available: accountSyncAvailable,
      push: saveToAccount,
      schedule: scheduleSync,
      reload: pullFromAccount,
      state: function () { return syncState; },
      rev: function () { return read('syncRev') || ''; }
    },
    fontOption: fontOption,
    fontKeyFromValue: normalizeFontKey,
    resolveTheme: resolveTheme
  };

  /* Paint immediately: this script lives in <head>, before any content. */
  reconcileServer();
  apply();
  bootstrapSync();
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', ensureExtras);
  } else {
    ensureExtras();
  }
})();
