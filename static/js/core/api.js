/* ===== Quantix — API client =====
 * Every call resolves to a normalized object:
 *   { ok: true, data: ... }  or  { ok: false, error: "...", status: 400 }
 * Network and non-JSON responses never throw into page code.
 */
(function () {
  'use strict';

  const fallbackMessage = (status) => {
    if (status === 404) return 'Endpoint not found.';
    if (status === 413) return 'The request is too large.';
    if (status === 429) return 'Too many requests. Try again in a moment.';
    if (status >= 500) return 'The server could not complete the calculation.';
    return 'The request could not be completed.';
  };

  async function request(url, options) {
    let response;
    try {
      response = await fetch(url, options);
    } catch (error) {
      return {
        ok: false,
        status: 0,
        error: 'Network error: ' + (error && error.message ? error.message : 'connection failed'),
        payload: null,
      };
    }

    let payload = null;
    const contentType = response.headers.get('content-type') || '';
    if (contentType.includes('application/json')) {
      try {
        payload = await response.json();
      } catch (error) {
        payload = null;
      }
    } else {
      try {
        const text = await response.text();
        payload = text ? { ok: false, error: text.slice(0, 400) } : null;
      } catch (error) {
        payload = null;
      }
    }

    if (!response.ok) {
      return {
        ok: false,
        status: response.status,
        error: (payload && (payload.error || payload.message)) || fallbackMessage(response.status),
        payload,
      };
    }

    if (!payload || typeof payload !== 'object') {
      return {
        ok: false,
        status: response.status,
        error: 'The server returned an empty response.',
        payload: null,
      };
    }

    if (payload.ok === false) {
      return {
        ok: false,
        status: response.status,
        error: payload.error || payload.message || fallbackMessage(response.status),
        payload,
      };
    }

    return {
      ok: true,
      status: response.status,
      data: Object.prototype.hasOwnProperty.call(payload, 'data') ? payload.data : payload,
    };
  }

  // Page templates expose the session token; sending it as a header lets
  // JSON endpoints share the same CSRF protection as HTML forms.
  const csrfHeaders = () => {
    const meta = document.querySelector('meta[name="csrf-token"]');
    return meta && meta.content ? { 'X-CSRF-Token': meta.content } : {};
  };

  window.QuantixAPI = {
    request,
    post(url, body) {
      return request(url, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          Accept: 'application/json',
          ...csrfHeaders(),
        },
        body: JSON.stringify(body == null ? {} : body),
      });
    },
    get(url) {
      return request(url, { method: 'GET', headers: { Accept: 'application/json' } });
    },
    csrfHeaders,
  };
})();
