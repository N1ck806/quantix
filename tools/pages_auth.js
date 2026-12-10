/* Quantix — GitHub Pages browser auth.
   GitHub Pages has no server. Accounts live only in this browser's
   localStorage. This is a demo login for the static site, not a
   secure server account. The full Flask app uses the SQLite DB. */
(function () {
  'use strict';
  var KEY = 'quantix_pages_users_v1';
  var SESSION = 'quantix_pages_session_v1';

  function load() {
    try { return JSON.parse(localStorage.getItem(KEY) || '{}'); } catch (e) { return {}; }
  }
  function save(users) { localStorage.setItem(KEY, JSON.stringify(users)); }
  function digits(v) { return String(v || '').replace(/\D/g, ''); }

  async function hash(text) {
    if (window.crypto && crypto.subtle) {
      var buf = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(text));
      return Array.from(new Uint8Array(buf)).map(function (b) {
        return b.toString(16).padStart(2, '0');
      }).join('');
    }
    var h = 0;
    for (var i = 0; i < text.length; i++) h = ((h << 5) - h + text.charCodeAt(i)) | 0;
    return 'simple:' + text.length + ':' + h;
  }

  function msg(form, text, ok) {
    var old = form.querySelector('.qx-pages-msg');
    if (old) old.remove();
    var p = document.createElement('p');
    p.className = 'qx-pages-msg';
    p.textContent = text;
    p.style.cssText = 'margin:12px 0 0;padding:10px 14px;border-radius:10px;line-height:1.5;' +
      (ok ? 'background:#14532d;color:#dcfce7' : 'background:#7f1d1d;color:#fee2e2');
    form.appendChild(p);
  }

  function goProfile(name) {
    sessionStorage.setItem(SESSION, JSON.stringify({ name: name, at: Date.now() }));
    try { localStorage.setItem(SESSION, sessionStorage.getItem(SESSION)); } catch (e) {}
    var home = document.querySelector('a[href$="index.html"], .brand') || {};
    var base = location.pathname.replace(/auth\/(login|register)\/?$/, '');
    location.href = base + '?welcome=' + encodeURIComponent(name || 'Quantix');
  }

  document.addEventListener('DOMContentLoaded', function () {
    var login = document.getElementById('loginForm');
    var reg = document.getElementById('regForm');

    if (login) {
      login.removeAttribute('method');
      login.addEventListener('submit', async function (e) {
        e.preventDefault();
        var phone = digits(login.querySelector('[name="phone"]')?.value);
        var pass = login.querySelector('[name="password"]')?.value || '';
        if (phone.length !== 12 || !pass) {
          msg(login, 'Введите телефон (12 цифр) и пароль.', false); return;
        }
        var users = load();
        var user = users[phone];
        if (!user) { msg(login, 'Аккаунт не найден в этом браузере. Зарегистрируйтесь сначала.', false); return; }
        var h = await hash(phone + '::' + pass);
        if (h !== user.hash) { msg(login, 'Неверный номер или пароль.', false); return; }
        msg(login, 'Вход выполнен.', true);
        goProfile(user.name);
      }, true);
    }

    if (reg) {
      reg.removeAttribute('method');
      reg.addEventListener('submit', async function (e) {
        e.preventDefault();
        var phone = digits(reg.querySelector('[name="phone"]')?.value);
        var pass = reg.querySelector('[name="password"]')?.value || '';
        var pass2 = reg.querySelector('[name="password2"]')?.value || '';
        var first = (reg.querySelector('[name="first_name"]')?.value || '').trim();
        if (phone.length !== 12) { msg(reg, 'Введите телефон: 12 цифр.', false); return; }
        if (pass.length < 6) { msg(reg, 'Пароль должен быть не меньше 6 символов.', false); return; }
        if (pass !== pass2) { msg(reg, 'Пароли не совпадают.', false); return; }
        var users = load();
        if (users[phone]) { msg(reg, 'Такой номер уже зарегистрирован в этом браузере.', false); return; }
        users[phone] = { name: first || 'Quantix', hash: await hash(phone + '::' + pass), created: Date.now() };
        save(users);
        msg(reg, 'Аккаунт создан. Выполняю вход…', true);
        goProfile(users[phone].name);
      }, true);
    }
  });
})();
