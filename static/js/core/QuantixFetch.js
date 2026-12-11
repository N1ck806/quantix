/* ===== Quantix Fetch Core =====
 * Small, shared fetch wrapper with in-memory cache and debounce so repeated
 * requests for the same resource within a short window do not hit the server.
 */
(function () {
  'use strict';

  var memory = {};
  var timers = {};

  function keyFor(url, opts) {
    try { return url + JSON.stringify(opts || {}); } catch (e) { return url; }
  }

  function parseAge(headers) {
    var v = headers.get ? headers.get('Cache-Control') : null;
    if (!v) return null;
    var m = v.match(/max-age=(\d+)/);
    if (!m) return null;
    var n = parseInt(m[1], 10);
    if (!isFinite(n) || n < 0) return null;
    return n * 1000;
  }

  function get(url, opts) {
    var k = keyFor(url, opts);
    var entry = memory[k];
    if (entry && entry.body) {
      if (entry.ts && Date.now() - entry.ts < (entry.ttl || 60000)) {
        var clone = entry.body;
        entry.hits = (entry.hits || 0) + 1;
        return Promise.resolve(clone);
      }
    }
    return fetch(url, {
      headers: { 'X-Quantix-Cache': '1' },
      credentials: 'same-origin',
      ...opts
    }).then(function (res) {
      if (!res.ok) throw new Error('HTTP ' + res.status);
      var age = parseAge(res.headers);
      return res.json().then(function (body) {
        memory[k] = { body: body, ts: Date.now(), ttl: age || 60000, hits: 0 };
        return body;
      });
    });
  }

  function del(url, opts) {
    memory[keyFor(url, opts)] = null;
  }

  function debounce(fn, wait) {
    var timer = null;
    return function () {
      var ctx = this, a = arguments;
      if (timer) clearTimeout(timer);
      timer = setTimeout(function () { timer = null; fn.apply(ctx, a); }, wait);
    };
  }

  if (typeof window !== 'undefined') {
    window.QuantixFetch = {
      memory: memory,
      get: get,
      del: del,
      debounce: debounce
    };
  }
})();
