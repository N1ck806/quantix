(function () {
  "use strict";
  var lastError = null;
  function safeSession() {
    try {
      var s = sessionStorage;
      if (!s) return null;
      var probe = '__qx_probe__';
      s.setItem(probe, probe);
      s.removeItem(probe);
      return s;
    } catch (e) {
      lastError = e;
      return null;
    }
  }
  var session = safeSession();
  Object.defineProperty(window, "QuantixSession", {
    value: {
      set(key, value) {
        if (!session) return;
        try { session.setItem(key, value); } catch (e) { lastError = e; }
      },
      get(key) {
        if (!session) return null;
        try { return session.getItem(key); } catch (e) { lastError = e; return null; }
      },
      remove(key) {
        if (!session) return;
        try { session.removeItem(key); } catch (e) { lastError = e; }
      },
      clear() {
        if (!session) return;
        try { session.clear(); } catch (e) { lastError = e; }
      },
      available: function () { return !!session; }
    },
    writable: false,
    configurable: false,
    enumerable: false
  });
})();
