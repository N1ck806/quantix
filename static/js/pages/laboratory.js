/* ===== Quantix — Laboratory =====
 * One controller for every tool on the laboratory page.
 * All calculations are performed by the Flask/SymPy API; this file only
 * validates input, calls the normalized API client and renders plain text.
 */
(function () {
  'use strict';

  function boot() {
    const $ = (id) => document.getElementById(id);
    const $$ = (selector, root) => Array.from((root || document).querySelectorAll(selector));

    const t = (key, fallback) => {
      if (window.QuantixI18n && typeof window.QuantixI18n.t === 'function') {
        const value = window.QuantixI18n.t(key, fallback);
        if (value !== undefined && value !== null) return value;
      }
      return fallback !== undefined ? fallback : key;
    };

    const methodLabel = (method) => (method ? t(`method.${method}`, method) : '—');

    /* ------------------------------------------------------------------ */
    /* KaTeX rendering: formulas from the server are drawn as math,      */
    /* never as raw commands. If KaTeX did not load, plain text stays.   */
    /* ------------------------------------------------------------------ */

    function katexReady() {
      return typeof window.katex !== 'undefined' && window.katex && typeof window.katex.render === 'function';
    }

    function mathSpan(latex, display) {
      const span = document.createElement('span');
      span.className = display ? 'qx-math qx-math--display' : 'qx-math';
      const code = String(latex == null ? '' : latex).trim();
      if (!code) return span;
      if (katexReady()) {
        try {
          window.katex.render(code, span, {
            displayMode: Boolean(display),
            throwOnError: false,
            strict: false,
          });
          span.dataset.math = 'katex';
          return span;
        } catch (error) {
          /* fall through to the readable plain text below */
        }
      }
      span.classList.add('qx-math-fallback');
      span.textContent = code;
      return span;
    }

    function mathLine(latex, display) {
      const wrap = document.createElement('div');
      wrap.className = 'qx-math-line';
      wrap.appendChild(mathSpan(latex, display));
      return wrap;
    }

    function matrixLatex(rows, split) {
      if (!Array.isArray(rows) || !rows.length) return '';
      const cells = rows.map((row) => (Array.isArray(row) ? row : [row]));
      const cols = Math.max.apply(null, cells.map((row) => row.length));
      if (split === null || split === undefined || split <= 0 || split >= cols) {
        const body = cells
          .map((row) => row.map((cell) => (cell === null || cell === undefined || cell === '' ? '—' : String(cell))).join(' & '))
          .join(' \\\\ ');
        return '\\begin{bmatrix} ' + body + ' \\end{bmatrix}';
      }
      const spec = 'c'.repeat(split) + '|' + 'c'.repeat(cols - split);
      const body = cells
        .map((row) => row.map((cell) => (cell === null || cell === undefined || cell === '' ? '—' : String(cell))).join(' & '))
        .join(' \\\\ ');
      return '\\begin{array}{' + spec + '} ' + body + ' \\end{array}';
    }

    function renderMathInto(el, latex) {
      if (!el) return false;
      const code = String(latex == null ? '' : latex).trim();
      if (!code) return false;
      el.textContent = '';
      el.appendChild(mathSpan(code, true));
      return true;
    }

    function plainTextToMath(text) {
      const raw = String(text == null ? '' : text);
      const out = [];
      raw.split('\n').forEach((line) => { out.push(line); });
      return out.join('\n');
    }

    function friendlyValue(value) {
      /* Server values such as "oo", "-oo", "zoo" or "nan" become words. */
      const text = value === null || value === undefined ? '' : String(value).trim();
      const lower = text.toLowerCase().replace(/\s+/g, '');
      if (lower === 'oo' || lower === '+oo' || lower === 'inf' || lower === '+inf' || lower === 'infinity' || lower === '+infinity') return '∞';
      if (lower === '-oo' || lower === '-inf' || lower === '-infinity') return '−∞';
      if (lower === 'zoo' || lower === '-zoo') return t('result.does_not_exist', 'does not exist');
      if (lower === 'nan') return '—';
      if (lower === 'none' || lower === 'null') return '—';
      return text.replace(/-/g, '−');
    }

    function friendlyLatexFromValue(value) {
      const text = value === null || value === undefined ? '' : String(value).trim();
      const lower = text.toLowerCase().replace(/\s+/g, '');
      if (lower === 'oo' || lower === '+oo' || lower === 'inf' || lower === '+inf' || lower === 'infinity' || lower === '+infinity') return '\\infty';
      if (lower === '-oo' || lower === '-inf' || lower === '-infinity') return '-\\infty';
      if (lower === 'zoo' || lower === '-zoo') return '\\text{' + t('result.does_not_exist', 'does not exist') + '}';
      if (lower === 'nan' || lower === 'none' || lower === 'null') return '—';
      return text.replace(/-/g, '-');
    }


    const SVG_NS = 'http://www.w3.org/2000/svg';
    const TOOL_IDS = $$('.lab-tool').map((el) => el.id).filter(Boolean);
    const DEFAULT_TOOL = TOOL_IDS.includes('matrix') ? 'matrix' : TOOL_IDS[0];

    /* ------------------------------------------------------------------ */
    /* Formatting helpers                                                 */
    /* ------------------------------------------------------------------ */

    function fmt(value, digits) {
      if (value === null || value === undefined || value === '') return '—';
      if (typeof value === 'boolean') return value ? t('common.yes', 'Yes') : t('common.no', 'No');
      if (typeof value === 'number') {
        if (Number.isNaN(value)) return 'NaN';
        if (value === Infinity) return '∞';
        if (value === -Infinity) return '−∞';
        if (Number.isInteger(value) && Math.abs(value) < 1e15) return String(value);
        const precision = digits === undefined ? 8 : digits;
        let text = Number(value.toFixed(precision)).toString();
        if (text === '-0') text = '0';
        return text.replace('-', '−');
      }
      if (Array.isArray(value)) return value.map((item) => fmt(item, digits)).join('  ');
      if (typeof value === 'object') {
        if (Object.prototype.hasOwnProperty.call(value, 're') && Object.prototype.hasOwnProperty.call(value, 'im')) {
          const re = fmt(value.re, digits);
          const im = Math.abs(Number(value.im));
          if (Math.abs(im) < 1e-12) return re;
          return re + (Number(value.im) < 0 ? ' − ' : ' + ') + fmt(im, digits) + 'i';
        }
        try {
          return JSON.stringify(value);
        } catch (error) {
          return String(value);
        }
      }
      return String(value).replace(/-/g, '−');
    }

    function formatMatrix(matrix) {
      if (!Array.isArray(matrix)) return fmt(matrix);
      if (matrix.length === 0) return '∅';
      if (!Array.isArray(matrix[0])) return fmt(matrix);
      const rows = matrix.map((row) => (Array.isArray(row) ? row : [row]).map((value) => fmt(value)));
      const widths = [];
      rows.forEach((row) => {
        row.forEach((cell, index) => {
          widths[index] = Math.max(widths[index] || 0, cell.length);
        });
      });
      return rows
        .map((row) => row.map((cell, index) => cell.padStart(widths[index])).join('   '))
        .join('\n');
    }

    function formatTable(headers, rows) {
      if (!Array.isArray(rows) || rows.length === 0) return '';
      const cells = rows.map((row) => row.map((value) => fmt(value)));
      const widths = headers.map((header, index) => {
        let width = String(header).length;
        cells.forEach((row) => {
          width = Math.max(width, String(row[index] === undefined ? '' : row[index]).length);
        });
        return width;
      });
      const renderRow = (row) =>
        row
          .map((cell, index) => String(cell === undefined ? '' : cell).padStart(widths[index]))
          .join('  ');
      const lines = [renderRow(headers), widths.map((width) => '─'.repeat(width)).join('  ')];
      cells.forEach((row) => lines.push(renderRow(row)));
      return lines.join('\n');
    }

    function polynomialText(coefficients, variable, ascending) {
      if (!Array.isArray(coefficients) || coefficients.length === 0) return '0';
      const terms = [];
      coefficients.forEach((raw, index) => {
        const coefficient = Number(raw);
        if (!Number.isFinite(coefficient) || Math.abs(coefficient) < 1e-12) return;
        const power = ascending ? index : coefficients.length - 1 - index;
        const absolute = fmt(Math.abs(coefficient));
        let body = absolute;
        if (power > 0) {
          body += variable;
          if (power > 1) body += '^' + power;
        }
        const sign = coefficient < 0 ? '−' : '+';
        terms.push({ sign, body, first: terms.length === 0 });
      });
      if (terms.length === 0) return '0';
      return terms
        .map((term, index) => {
          if (index === 0) return (term.sign === '−' ? '−' : '') + term.body;
          return ' ' + term.sign + ' ' + term.body;
        })
        .join('');
    }

    function formatSteps(steps) {
      if (!steps) return '';
      if (typeof steps === 'string') return steps;
      const lines = [];
      if (steps.title) lines.push(steps.title);
      if (steps.task_text) lines.push(steps.task_text);
      if (Array.isArray(steps.steps)) {
        steps.steps.forEach((step, index) => {
          lines.push('');
          lines.push(index + 1 + '. ' + (step.title || ''));
          if (step.text) lines.push('   ' + step.text);
          if (Array.isArray(step.notes)) {
            step.notes.forEach((note) => lines.push('   • ' + note));
          } else if (step.notes) {
            lines.push('   • ' + step.notes);
          }
        });
      }
      if (steps.result_text) {
        lines.push('');
        lines.push(t('result.value', 'Result') + ': ' + steps.result_text);
      }
      if (Array.isArray(steps.notes)) steps.notes.forEach((note) => lines.push('• ' + note));
      return lines.join('\n').trim();
    }

    function systemText(data) {
      const lines = [];
      const kinds = {
        unique: t('result.unique', 'Unique solution'),
        infinite: t('result.infinite', 'Infinitely many solutions'),
        none: t('result.none', 'No solution'),
      };
      lines.push(t('result.kind', 'Type') + ': ' + (kinds[data.kind] || data.kind || '—'));
      if (Array.isArray(data.solution) && data.solution.length) {
        lines.push('');
        lines.push(t('result.solution', 'Solution') + ':');
        data.solution.forEach((item) => lines.push('  ' + item.variable + ' = ' + friendlyValue(item.value)));
      }
      if (Array.isArray(data.parametric) && data.parametric.length) {
        lines.push('');
        lines.push(t('result.parametric', 'Parametric solution') + ':');
        data.parametric.forEach((item) => lines.push('  ' + item.variable + ' = ' + friendlyValue(item.value)));
      }
      if (Array.isArray(data.free_variables) && data.free_variables.length) {
        lines.push(t('result.free_variables', 'Free variables') + ': ' + data.free_variables.join(', '));
      }
      if (data.rank_a !== undefined) {
        lines.push('');
        lines.push('rank A = ' + data.rank_a + '; rank [A|b] = ' + data.rank_aug);
      }
      if (data.explanation) {
        lines.push('');
        lines.push(data.explanation);
      }
      const steps = formatSteps(data.steps);
      if (steps) {
        lines.push('');
        lines.push(t('result.steps', 'Steps') + ':');
        lines.push(steps);
      }
      return lines.join('\n');
    }

    function setPlaceholder(id) {
      const el = $(id);
      if (!el) return;
      el.textContent = '';
      el.classList.remove('error');
      const span = document.createElement('span');
      span.className = 'empty-text';
      span.textContent = t('common.no_data', 'No calculation yet');
      el.appendChild(span);
    }

    function setResult(id, text, isError) {
      const el = $(id);
      if (!el) return;
      el.classList.toggle('error', Boolean(isError));
      if (text === undefined || text === null || String(text).trim() === '') {
        setPlaceholder(id);
        return;
      }
      const value = String(text);
      el.dataset.plain = value;
      if (isError || !katexReady()) {
        el.textContent = value;
        return;
      }
      // Lines with a colon are split into a readable label and a value:
      // the label stays plain text, the value goes through KaTeX.
      // KaTeX itself keeps an accessible copy, so never add the same
      // text twice next to it.
      el.textContent = '';
      el.classList.add('lab-result--math');
      value.split('\n').forEach((line) => {
        const trimmed = line.trim();
        if (!trimmed) {
          el.appendChild(document.createElement('br'));
          return;
        }
        const row = document.createElement('div');
        row.className = 'qx-math-line';
        const colon = trimmed.indexOf(':');
        const looksMath = /\\|\^|_|[∫∑√∞πλμσφθ]|\b(sin|cos|tan|log|ln|exp|sqrt)\b|[*+-]\s*[a-zA-Z0-9]/.test(trimmed);
        if (colon > 0 && colon < trimmed.length - 1) {
          const label = document.createElement('span');
          label.className = 'qx-math-line--label';
          label.textContent = trimmed.slice(0, colon + 1) + ' ';
          row.appendChild(label);
          row.appendChild(mathSpan(trimmed.slice(colon + 1).trim(), false));
        } else if (looksMath) {
          row.appendChild(mathSpan(trimmed.replace(/\s{2,}/g, ' '), false));
        } else {
          row.classList.add('qx-math-line--label');
          row.textContent = trimmed;
        }
        el.appendChild(row);
      });
    }

    function setChip(id, state) {
      const el = $(id);
      if (!el) return;
      el.dataset.state = state || 'idle';
      el.className = 'chip-chip';
      const labels = {
        ok: ['common.ready', 'Ready'],
        err: ['common.error', 'Error'],
        wait: ['common.wait', 'Computing…'],
        idle: ['common.idle', 'Idle'],
      };
      const pair = labels[el.dataset.state] || labels.idle;
      el.textContent = '● ' + t(pair[0], pair[1]);
      if (el.dataset.state === 'ok') el.classList.add('ok');
      if (el.dataset.state === 'err') el.classList.add('err');
      if (el.dataset.state === 'wait') el.classList.add('wait');
    }

    function refreshChips() {
      $$('.chip-chip').forEach((el) => {
        if (el.dataset.state) setChip(el.id, el.dataset.state);
        else setChip(el.id, 'idle');
      });
    }

    async function copyText(text, button) {
      const value = String(text || '').trim();
      if (!value) return;
      try {
        await navigator.clipboard.writeText(value);
        if (button) {
          const original = button.textContent;
          button.textContent = t('common.copied', 'Copied');
          button.classList.add('copied');
          window.setTimeout(() => {
            button.textContent = original;
            button.classList.remove('copied');
          }, 1400);
        }
      } catch (error) {
        /* Clipboard access may be unavailable; silently ignore. */
      }
    }

    async function api(path, body) {
      if (!window.QuantixAPI || typeof window.QuantixAPI.post !== 'function') {
        throw new Error(t('msg.api_missing', 'The calculation service is unavailable.'));
      }
      const response = await window.QuantixAPI.post(path, body);
      if (!response || !response.ok) {
        throw new Error((response && response.error) || t('msg.request_failed', 'The request failed.'));
      }
      return response.data;
    }

    function numberValue(id, label) {
      const el = $(id);
      if (!el) throw new Error(t('msg.empty_field', 'Fill in all required fields.'));
      const raw = String(el.value || '').trim().replace(',', '.');
      if (raw === '') throw new Error(t('msg.empty_field', 'Fill in all required fields.') + ' (' + label + ')');
      const value = Number(raw);
      if (!Number.isFinite(value)) throw new Error(t('msg.invalid_number', 'Enter a valid number.') + ' (' + label + ')');
      return value;
    }

    function textValue(id) {
      const el = $(id);
      return el ? String(el.value || '').trim() : '';
    }

    function listValue(id, label) {
      const raw = textValue(id);
      if (!raw) throw new Error(t('msg.empty_field', 'Fill in all required fields.') + ' (' + label + ')');
      const values = raw
        .replace(/[;,]/g, ' ')
        .split(/\s+/)
        .filter(Boolean)
        .map((token) => {
          const value = Number(token.replace(',', '.'));
          if (!Number.isFinite(value)) throw new Error(t('msg.invalid_number', 'Enter a valid number.') + ' (' + label + ')');
          return value;
        });
      if (!values.length) throw new Error(t('msg.enter_values', 'Enter values.'));
      return values;
    }

    function bindTool(options) {
      const form = $(options.form);
      if (!form) return;
      form.addEventListener('submit', async (event) => {
        event.preventDefault();
        const submit = form.querySelector('[type="submit"]');
        if (submit) submit.disabled = true;
        setChip(options.chip, 'wait');
        try {
           const text = await options.handler();
           setChip(options.chip, 'ok');
           setResult(options.out, text);
           try {
             const history = JSON.parse(localStorage.getItem('quantix-history') || '[]');
             let resultKey = 'quantix-history:lr:' + (options.form || '');
             let lastResult = null;
             if (typeof window.QuantixSession !== 'undefined' && window.QuantixSession && window.QuantixSession.available()) {
               lastResult = window.QuantixSession.get(resultKey);
             }
             if (!lastResult || lastResult !== text) {
               history.unshift({ tool: options.form, result: text, at: new Date().toISOString() });
               if (window.QuantixSession && window.QuantixSession.available()) {
                 window.QuantixSession.set(resultKey, text);
               }
             }
             localStorage.setItem('quantix-history', JSON.stringify(history.slice(0, 20)));
           } catch (error) {}
           if (typeof options.after === 'function') options.after();
        } catch (error) {
          setChip(options.chip, 'err');
          setResult(
            options.out,
            t('common.error', 'Error') + ': ' + (error && error.message ? error.message : String(error)),
            true
          );
          if (typeof options.onError === 'function') options.onError(error);
        } finally {
          if (submit) submit.disabled = false;
        }
      });
    }

    /* ------------------------------------------------------------------ */
    /* Navigation / hash deep links                                       */
    /* ------------------------------------------------------------------ */

    function activateTool(id, updateHash) {
      let target = id;
      if (!TOOL_IDS.includes(target)) target = DEFAULT_TOOL;
      if (!target) return;

      $$('.lab-tool').forEach((section) => {
        section.classList.toggle('active', section.id === target);
      });

      let activeLink = null;
      $$('.nav-link[data-section]').forEach((link) => {
        const active = link.dataset.section === target;
        link.classList.toggle('active', active);
        if (active) activeLink = link;
      });

      $$('.nav-chapter').forEach((chapter) => chapter.classList.remove('active'));

      if (activeLink) {
        const sub = activeLink.closest('.nav-sub');
        if (sub) {
          sub.classList.add('open');
          const group = sub.closest('.nav-group');
          const chapter = group ? group.querySelector('.nav-chapter') : null;
          if (chapter) chapter.classList.add('active');
        }
      }

      /* The new tool opens at the very top of the page and is visible
         immediately — no scrolling down, no fade-in on load. Blocks that
         are already on screen are shown instantly; blocks below the fold
         animate only when the user scrolls to them. */
      window.scrollTo(0, 0);
      markInViewInstant();

      if (updateHash) {
        const nextHash = '#' + target;
        if (window.location.hash !== nextHash) {
          try {
            window.history.pushState(null, '', nextHash);
          } catch (error) {
            window.location.hash = target;
          }
        }
      }
    }

    function activateFromHash() {
      const raw = window.location.hash ? window.location.hash.slice(1) : '';
      let id = raw;
      try {
        id = decodeURIComponent(raw);
      } catch (error) {
        id = raw;
      }
      activateTool(id, false);
      if (window.QuantixSession && window.QuantixSession.available()) {
        window.QuantixSession.remove('quantix-history:lr:' + id);
      }
    }

    $$('.nav-link[data-section]').forEach((link) => {
      link.addEventListener('click', (event) => {
        event.preventDefault();
        activateTool(link.dataset.section, true);
      });
    });

    $$('.nav-chapter[data-toggle]').forEach((button) => {
      button.addEventListener('click', () => {
        const sub = $(button.dataset.toggle);
        if (!sub) return;
        sub.classList.toggle('open');
      });
    });

    /* ------------------------------------------------------------------ */
    /* Scroll reveal: only blocks below the fold animate, and only       */
    /* when scrolled into view. Everything on screen at open/switch is   */
    /* shown at once, without any entrance animation.                    */
    /* ------------------------------------------------------------------ */

    const REVEAL_SELECTOR = '.lab-tool .calc-card, .lab-tool .result-card, .lab-tool .graph-area, .lab-intel__panel';
    let labRevealIO = null;

    function labAnimationsOff() {
      return document.documentElement.getAttribute('data-animations-off') === '1' ||
        document.documentElement.getAttribute('data-reduced-motion') === '1' ||
        window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    }

    function markInViewInstant() {
      const pending = $$('.lab-reveal:not(.is-visible)');
      if (!pending.length) return;
      const root = document.documentElement;
      root.classList.add('lab-no-motion');
      const vh = window.innerHeight || root.clientHeight;
      pending.forEach((el) => {
        const r = el.getBoundingClientRect();
        if (r.bottom > 0 && r.top < vh * 0.92) el.classList.add('is-visible');
      });
      void root.offsetWidth;
      window.setTimeout(() => root.classList.remove('lab-no-motion'), 160);
    }

    function initScrollReveal() {
      const targets = $$(REVEAL_SELECTOR);
      targets.forEach((el) => el.classList.add('lab-reveal'));
      if (!targets.length) return;
      if (labAnimationsOff() || !('IntersectionObserver' in window)) {
        targets.forEach((el) => el.classList.add('is-visible'));
        return;
      }
      labRevealIO = new IntersectionObserver((entries) => {
        entries.forEach((entry) => {
          if (entry.isIntersecting) {
            entry.target.classList.add('is-visible');
            labRevealIO.unobserve(entry.target);
          }
        });
      }, { threshold: 0.12, rootMargin: '0px 0px -40px 0px' });
      targets.forEach((el) => labRevealIO.observe(el));
      /* On-screen at open: show instantly, no entrance animation. */
      markInViewInstant();
      window.addEventListener('resize', markInViewInstant);
      window.addEventListener('orientationchange', markInViewInstant);
    }
    /* ------------------------------------------------------------------ */
    /* Help modal                                                         */
    /* ------------------------------------------------------------------ */

    const helpModal = $('help-modal');
    if (helpModal) {
      const title = $('help-title');
      const text = $('help-text');
      const closeButton = helpModal.querySelector('.help-modal__close');
      const overlay = helpModal.querySelector('.help-modal__overlay');
      const openHelp = (key) => {
        if (!key) return;
        if (title) title.textContent = t(key + '-title', '');
        if (text) text.textContent = t(key, '');
        helpModal.hidden = false;
        document.body.classList.add('modal-open');
        if (closeButton) closeButton.focus();
      };
      const closeHelp = () => {
        helpModal.hidden = true;
        document.body.classList.remove('modal-open');
      };
      $$('.chap-help[data-help]').forEach((button) => {
        button.addEventListener('click', () => openHelp(button.dataset.help));
      });
      if (closeButton) closeButton.addEventListener('click', closeHelp);
      if (overlay) overlay.addEventListener('click', closeHelp);
      document.addEventListener('keydown', (event) => {
        if (event.key === 'Escape' && !helpModal.hidden) closeHelp();
      });
    }

    /* ------------------------------------------------------------------ */
    /* Copy buttons                                                       */
    /* ------------------------------------------------------------------ */

    $$('[data-copy-target]').forEach((button) => {
      button.addEventListener('click', () => {
        const target = $(button.dataset.copyTarget);
        if (target) copyText(target.textContent, button);
      });
    });

    /* ------------------------------------------------------------------ */
    /* SVG plotting                                                       */
    /* ------------------------------------------------------------------ */

    function svgElement(tag, attributes) {
      const element = document.createElementNS(SVG_NS, tag);
      if (attributes) {
        Object.keys(attributes).forEach((key) => {
          element.setAttribute(key, String(attributes[key]));
        });
      }
      return element;
    }

    function clearSvg(svg) {
      if (!svg) return;
      while (svg.firstChild) svg.removeChild(svg.firstChild);
    }

    function svgSize(svg) {
      const viewBox = (svg.getAttribute('viewBox') || '0 0 700 420')
        .trim()
        .split(/[\s,]+/)
        .map(Number);
      return {
        width: Number.isFinite(viewBox[2]) && viewBox[2] > 0 ? viewBox[2] : 700,
        height: Number.isFinite(viewBox[3]) && viewBox[3] > 0 ? viewBox[3] : 420,
      };
    }

    function drawSeries(svg, series, options) {
      if (!svg) return;
      clearSvg(svg);
      const size = svgSize(svg);
      const opts = options || {};
      const pad = { left: 54, right: 20, top: 22, bottom: 42 };
      const plotWidth = Math.max(10, size.width - pad.left - pad.right);
      const plotHeight = Math.max(10, size.height - pad.top - pad.bottom);

      const points = [];
      series.forEach((entry) => {
        (entry.points || []).forEach((point) => {
          if (point && Number.isFinite(point.x) && Number.isFinite(point.y)) points.push(point);
        });
      });

      if (points.length === 0) {
        svg.appendChild(
          svgElement('text', {
            x: size.width / 2,
            y: size.height / 2,
            'text-anchor': 'middle',
            fill: '#7a84a6',
            'font-size': '13',
            'font-family': 'monospace',
          })
        ).textContent = t('graph.empty', 'No data to plot.');
        return;
      }

      let xMin = opts.xMin !== undefined ? opts.xMin : Math.min.apply(null, points.map((point) => point.x));
      let xMax = opts.xMax !== undefined ? opts.xMax : Math.max.apply(null, points.map((point) => point.x));
      if (!Number.isFinite(xMin) || !Number.isFinite(xMax) || xMax <= xMin) {
        xMin = Math.min.apply(null, points.map((point) => point.x));
        xMax = Math.max.apply(null, points.map((point) => point.x));
      }
      if (xMax <= xMin) {
        xMin -= 1;
        xMax += 1;
      }

      let yMin = Math.min.apply(null, points.map((point) => point.y));
      let yMax = Math.max.apply(null, points.map((point) => point.y));
      const sorted = points.map((point) => point.y).sort((a, b) => a - b);
      if (sorted.length > 30) {
        const q1 = sorted[Math.floor(sorted.length * 0.02)];
        const q99 = sorted[Math.floor(sorted.length * 0.98)];
        const spread = q99 - q1;
        if (Number.isFinite(spread) && spread > 0 && yMax - yMin > spread * 18) {
          yMin = Math.min(q1, 0);
          yMax = Math.max(q99, 0);
        }
      }
      if (!Number.isFinite(yMin) || !Number.isFinite(yMax) || yMax <= yMin) {
        yMin = Math.min(-1, yMin);
        yMax = Math.max(1, yMax);
      }
      const yPad = (yMax - yMin) * 0.08 || 1;
      yMin -= yPad;
      yMax += yPad;

      const xScale = plotWidth / (xMax - xMin);
      const yScale = plotHeight / (yMax - yMin);
      const toX = (value) => pad.left + (value - xMin) * xScale;
      const toY = (value) => pad.top + (yMax - value) * yScale;

      const grid = svgElement('g', { stroke: '#7a84a6', 'stroke-opacity': '0.16', 'stroke-width': '1' });
      const labelGroup = svgElement('g', {
        fill: '#7a84a6',
        'font-family': 'monospace',
        'font-size': '10',
      });
      const xTicks = 6;
      for (let index = 0; index <= xTicks; index += 1) {
        const value = xMin + ((xMax - xMin) * index) / xTicks;
        const x = toX(value);
        grid.appendChild(svgElement('line', { x1: x, y1: pad.top, x2: x, y2: pad.top + plotHeight }));
        const label = svgElement('text', {
          x: x,
          y: pad.top + plotHeight + 16,
          'text-anchor': 'middle',
        });
        label.textContent = fmt(value, 2);
        labelGroup.appendChild(label);
      }
      const yTicks = 5;
      for (let index = 0; index <= yTicks; index += 1) {
        const value = yMin + ((yMax - yMin) * index) / yTicks;
        const y = toY(value);
        grid.appendChild(svgElement('line', { x1: pad.left, y1: y, x2: pad.left + plotWidth, y2: y }));
        const label = svgElement('text', {
          x: pad.left - 8,
          y: y + 3,
          'text-anchor': 'end',
        });
        label.textContent = fmt(value, 2);
        labelGroup.appendChild(label);
      }
      svg.appendChild(grid);

      const axis = svgElement('g', { stroke: '#a9b3cc', 'stroke-width': '1.4' });
      if (yMin <= 0 && yMax >= 0) {
        const axisY = toY(0);
        axis.appendChild(svgElement('line', { x1: pad.left, y1: axisY, x2: pad.left + plotWidth, y2: axisY }));
      }
      if (xMin <= 0 && xMax >= 0) {
        const axisX = toX(0);
        axis.appendChild(svgElement('line', { x1: axisX, y1: pad.top, x2: axisX, y2: pad.top + plotHeight }));
      }
      svg.appendChild(axis);
      svg.appendChild(labelGroup);

      series.forEach((entry) => {
        const entryPoints = entry.points || [];
        const color = entry.color || (getComputedStyle(document.documentElement).getPropertyValue('--accent').trim() || '#3de0c8');
        let segment = [];
        const flush = () => {
          if (segment.length > 1) {
            const path = svgElement('path', {
              d: segment
                .map((point, index) => (index === 0 ? 'M' : 'L') + toX(point.x).toFixed(2) + ' ' + toY(point.y).toFixed(2))
                .join(' '),
              fill: 'none',
              stroke: color,
              'stroke-width': entry.width || '2.4',
              'stroke-linecap': 'round',
              'stroke-linejoin': 'round',
            });
            svg.appendChild(path);
          }
          segment = [];
        };
        entryPoints.forEach((point) => {
          if (
            !point ||
            !Number.isFinite(point.x) ||
            !Number.isFinite(point.y) ||
            point.y < yMin ||
            point.y > yMax
          ) {
            flush();
            return;
          }
          segment.push(point);
        });
        flush();
      });

      if (Array.isArray(opts.markers)) {
        opts.markers.forEach((marker) => {
          if (!marker || !Number.isFinite(marker.x) || !Number.isFinite(marker.y)) return;
          if (marker.y < yMin || marker.y > yMax) return;
          const x = toX(marker.x);
          const y = toY(marker.y);
          const color = marker.color || '#ffb347';
          svg.appendChild(
            svgElement('circle', {
              cx: x,
              cy: y,
              r: '4.2',
              fill: color,
              stroke: '#0b0e17',
              'stroke-width': '1.2',
            })
          );
          if (marker.label) {
            const label = svgElement('text', {
              x: x + 7,
              y: y - 7,
              fill: color,
              'font-family': 'monospace',
              'font-size': '10',
            });
            label.textContent = marker.label;
            svg.appendChild(label);
          }
        });
      }

      const xLabel = svgElement('text', {
        x: pad.left + plotWidth,
        y: size.height - 6,
        'text-anchor': 'end',
        fill: '#7a84a6',
        'font-family': 'monospace',
        'font-size': '10',
      });
      xLabel.textContent = opts.xLabel || 'x';
      svg.appendChild(xLabel);
      const yLabel = svgElement('text', {
        x: 12,
        y: pad.top + 8,
        fill: '#7a84a6',
        'font-family': 'monospace',
        'font-size': '10',
      });
      yLabel.textContent = opts.yLabel || 'y';
      svg.appendChild(yLabel);
    }

    function themeColor(name, fallback) {
      const value = getComputedStyle(document.documentElement).getPropertyValue(name).trim();
      return value || fallback;
    }

    /* Scatter of the observations + the fitted line/curve. */
    function drawFitChart(svg, xs, ys, fitted) {
      if (!svg) return;
      const points = xs
        .map((x, index) => ({ x: Number(x), y: Number(fitted[index]) }))
        .filter((point) => Number.isFinite(point.x) && Number.isFinite(point.y))
        .sort((a, b) => a.x - b.x);
      const markers = xs
        .map((x, index) => ({
          x: Number(x),
          y: Number(ys[index]),
          color: themeColor('--accent-2', '#8b7cff'),
        }))
        .filter((marker) => Number.isFinite(marker.x) && Number.isFinite(marker.y));
      drawSeries(svg, [{ points, color: themeColor('--accent', '#3de0c8') }], {
        markers,
        xLabel: 'x',
        yLabel: 'y',
      });
    }

    function binomialPmf(n, k, p) {
      if (k < 0 || k > n) return 0;
      let coefficient = 1;
      for (let index = 1; index <= k; index += 1) {
        coefficient = (coefficient * (n - k + index)) / index;
      }
      return coefficient * Math.pow(p, k) * Math.pow(1 - p, n - k);
    }

    function drawBinomialChart(svg, n, k, p) {
      if (!svg) return;
      const limit = 60;
      let from = 0;
      let to = n;
      if (n > limit) {
        from = Math.max(0, k - Math.floor(limit / 2));
        to = Math.min(n, from + limit);
      }
      const points = [];
      for (let value = from; value <= to; value += 1) {
        points.push({ x: value, y: binomialPmf(n, value, p) });
      }
      drawSeries(svg, [{ points, color: themeColor('--accent', '#3de0c8') }], {
        markers: [{
          x: k,
          y: binomialPmf(n, k, p),
          color: themeColor('--accent-3', '#ff7eb6'),
          label: 'k = ' + k,
        }],
        xLabel: 'k',
        yLabel: 'P(X = k)',
      });
    }

    function drawNormalChart(svg, x, mu, sigma) {
      if (!svg) return;
      const spread = Math.abs(sigma) > 1e-9 ? Math.abs(sigma) : 1;
      const points = [];
      for (let step = 0; step <= 120; step += 1) {
        const value = mu - 4 * spread + (8 * spread * step) / 120;
        const z = (value - mu) / spread;
        points.push({ x: value, y: Math.exp(-0.5 * z * z) / (spread * Math.sqrt(2 * Math.PI)) });
      }
      const z = (x - mu) / spread;
      const density = Math.exp(-0.5 * z * z) / (spread * Math.sqrt(2 * Math.PI));
      drawSeries(svg, [{ points, color: themeColor('--accent', '#3de0c8') }], {
        markers: [{ x, y: density, color: themeColor('--accent-3', '#ff7eb6'), label: 'x = ' + fmt(x) }],
        xLabel: 'x',
        yLabel: 'φ(x)',
      });
    }

    /* Live dashboard: real tool counts read from the navigation tree. */
    function initIntel() {
      const bars = $('labIntelBars');
      const groups = $$('.nav-tree > .nav-group');
      let total = 0;
      const rows = [];
      groups.forEach((group) => {
        if (group.classList.contains('nav-group--overview')) return;
        const button = group.querySelector('.nav-chapter');
        const links = group.querySelectorAll('.nav-sub li');
        if (!button || !links.length) return;
        rows.push({ label: button.textContent.trim(), count: links.length });
        total += links.length;
      });
      const peak = rows.reduce((max, row) => Math.max(max, row.count), 1);

      if (bars && rows.length) {
        bars.innerHTML = '';
        rows.forEach((row) => {
          const line = document.createElement('div');
          line.className = 'lab-intel__bar';
          const name = document.createElement('span');
          name.className = 'lab-intel__bar-label';
          name.textContent = row.label;
          const track = document.createElement('span');
          track.className = 'lab-intel__bar-track';
          const fill = document.createElement('i');
          fill.style.width = '0%';
          const value = document.createElement('b');
          value.textContent = row.count;
          track.appendChild(fill);
          line.appendChild(name);
          line.appendChild(track);
          line.appendChild(value);
          bars.appendChild(line);
          // Width is set straight away; the CSS transition does the animation,
          // so the dashboard also renders in background tabs.
          fill.style.width = Math.max(8, Math.round((row.count / peak) * 100)) + '%';
        });
      }

      const countNode = $('labToolCount');
      if (countNode) countNode.textContent = total;
      const chapterNode = $('labChapterCount');
      if (chapterNode) chapterNode.textContent = rows.length;
      const arc = $('labDonutArc');
      if (arc) {
        const circumference = 2 * Math.PI * 48;
        const share = Math.min(1, total / 36);
        arc.style.transition = 'stroke-dasharray 900ms cubic-bezier(.2,.7,.2,1)';
        arc.setAttribute('stroke-dasharray', '0 ' + circumference.toFixed(1));
        arc.getBoundingClientRect();
        arc.setAttribute('stroke-dasharray', (share * circumference).toFixed(1) + ' ' + circumference.toFixed(1));
      }
    }

    function drawVectorGraph(svg, u, v) {
      if (!svg) return;
      clearSvg(svg);
      const size = svgSize(svg);
      const pad = 38;
      const width = size.width;
      const height = size.height;
      const ux = Number(u[0] || 0);
      const uy = Number(u[1] || 0);
      const vx = Number(v[0] || 0);
      const vy = Number(v[1] || 0);
      const maxValue = Math.max(1, Math.abs(ux), Math.abs(uy), Math.abs(vx), Math.abs(vy));
      const scale = Math.min((width - pad * 2) / (maxValue * 2.4), (height - pad * 2) / (maxValue * 2.4));
      const originX = width / 2;
      const originY = height / 2;

      const grid = svgElement('g', { stroke: '#7a84a6', 'stroke-opacity': '0.18', 'stroke-width': '1' });
      for (let index = -2; index <= 2; index += 1) {
        const x = originX + index * (width / 6);
        const y = originY + index * (height / 6);
        grid.appendChild(svgElement('line', { x1: x, y1: pad, x2: x, y2: height - pad }));
        grid.appendChild(svgElement('line', { x1: pad, y1: y, x2: width - pad, y2: y }));
      }
      svg.appendChild(grid);
      svg.appendChild(
        svgElement('line', {
          x1: pad,
          y1: originY,
          x2: width - pad,
          y2: originY,
          stroke: '#a9b3cc',
          'stroke-width': '1.4',
        })
      );
      svg.appendChild(
        svgElement('line', {
          x1: originX,
          y1: pad,
          x2: originX,
          y2: height - pad,
          stroke: '#a9b3cc',
          'stroke-width': '1.4',
        })
      );

      const drawArrow = (x, y, color, label) => {
        const endX = originX + x * scale;
        const endY = originY - y * scale;
        svg.appendChild(
          svgElement('line', {
            x1: originX,
            y1: originY,
            x2: endX,
            y2: endY,
            stroke: color,
            'stroke-width': '2.8',
            'stroke-linecap': 'round',
          })
        );
        const angle = Math.atan2(endY - originY, endX - originX);
        const head = 8;
        const points = [
          endX + ' ' + endY,
          endX - head * Math.cos(angle - Math.PI / 6) + ' ' + (endY - head * Math.sin(angle - Math.PI / 6)),
          endX - head * Math.cos(angle + Math.PI / 6) + ' ' + (endY - head * Math.sin(angle + Math.PI / 6)),
        ].join(', ');
        svg.appendChild(svgElement('polygon', { points: points, fill: color }));
        const text = svgElement('text', {
          x: endX + (endX >= originX ? 7 : -7),
          y: endY + (endY >= originY ? 16 : -8),
          fill: color,
          'font-family': 'monospace',
          'font-size': '12',
          'font-weight': '600',
          'text-anchor': endX >= originX ? 'start' : 'end',
        });
        text.textContent = label;
        svg.appendChild(text);
      };

      drawArrow(ux, uy, (getComputedStyle(document.documentElement).getPropertyValue('--accent').trim() || '#3de0c8'), 'u');
      drawArrow(vx, vy, (getComputedStyle(document.documentElement).getPropertyValue('--accent-2').trim() || '#8b7cff'), 'v');
    }

    /* ------------------------------------------------------------------ */
    /* Matrix calculator                                                  */
    /* ------------------------------------------------------------------ */

    const matrixState = {
      lastText: '',
      lastJson: '',
      lastLatex: '',
    };

    function matrixTextFromGrid() {
      if (!window.QxMatrix) return '';
      return window.QxMatrix.readGrid($('m-grid'));
    }

    function matrixRawFromGrid() {
      const text = matrixTextFromGrid();
      if (!text) return [];
      return text.split('\n').map((line) => line.trim().split(/\s+/).filter(Boolean));
    }

    function resizeMatrix(rows, cols, keepValues) {
      if (!window.QxMatrix) return;
      const safeRows = Math.max(1, Math.min(20, rows));
      const safeCols = Math.max(1, Math.min(20, cols));
      const oldValues = keepValues ? matrixRawFromGrid() : [];
      const next = [];
      for (let row = 0; row < safeRows; row += 1) {
        const values = [];
        for (let col = 0; col < safeCols; col += 1) {
          values.push(oldValues[row] && oldValues[row][col] !== undefined ? oldValues[row][col] : 0);
        }
        next.push(values);
      }
      window.QxMatrix.setGrid(next, $('m-grid'));
      const rowsInput = $('m-rows');
      const colsInput = $('m-cols');
      if (rowsInput) rowsInput.value = String(safeRows);
      if (colsInput) colsInput.value = String(safeCols);
    }

    function setMatrixOutput(text, options) {
      const result = $('calcResult');
      const empty = $('calcEmpty');
      const loading = $('calcLoading');
      const exportBox = $('calcExport');
      if (empty) empty.hidden = true;
      if (loading) loading.hidden = true;
      if (result) {
        result.hidden = false;
        result.classList.toggle('error', Boolean(options && options.error));
        const rendered = Boolean(options && options.latex) && renderMathInto(result, options.latex);
        if (!rendered) {
          result.classList.remove('calc-result--math');
          result.textContent = text;
        } else {
          result.classList.add('calc-result--math');
        }
        result.dataset.plain = String(text == null ? '' : text);
      }
      if (exportBox) exportBox.hidden = Boolean(options && options.error);
    }

    function matrixResultLatex(operation, data, power) {
      if (!data || typeof data !== 'object') return '';
      const num = (v) => friendlyLatexFromValue(fmt(v).replace(/−/g, '-'));
      const mat = (m, split) => matrixLatex(Array.isArray(m) ? m : [], split);
      switch (operation) {
        case 'det': return '\\det A = ' + num(data.value);
        case 'rank': return '\\operatorname{rank} A = ' + num(data.value);
        case 'trace': return '\\operatorname{tr} A = ' + num(data.value);
        case 'condition': return '\\kappa(A) = ' + num(data.value);
        case 'nullity': return '\\eta(A) = ' + num(data.value);
        case 'norm': return '\\lVert A\\rVert = ' + num(data.value);
        case 'inv': return 'A^{-1} = ' + mat(data.matrix);
        case 'transpose': return 'A^{\\top} = ' + mat(data.matrix);
        case 'adjugate': return '\\operatorname{adj} A = ' + mat(data.matrix);
        case 'power': {
          const p = power && String(power).trim() !== '' ? String(power).trim() : 'n';
          return 'A^{' + p + '} = ' + mat(data.matrix);
        }
        case 'eigen': {
          const vals = (data.values || []).map((v, i) => '\\lambda_{' + (i + 1) + '} = ' + num(v)).join(',\\quad ');
          let out = vals ? '\\lambda: ' + vals : '';
          if (Array.isArray(data.vectors) && data.vectors.length) {
            out += (out ? '\\\\' : '') + mat(data.vectors);
          }
          return out;
        }
        case 'charpoly': {
          const poly = polynomialText(data.coefficients, '\\lambda', false)
            .replace(/\^/g, '^').replace(/−/g, '-');
          return 'p(\\lambda) = ' + poly;
        }
        case 'lu': return 'P = ' + mat(data.P) + '\\\\ L = ' + mat(data.L) + '\\\\ U = ' + mat(data.U);
        case 'properties':
          return '\\operatorname{rank} A = ' + num(data.rank) + ',\\quad \\det A = ' + num(data.determinant) + ',\\quad \\operatorname{tr} A = ' + num(data.trace);
        default:
          return '';
      }
    }

    function matrixResultText(operation, data) {
      const lines = [];
      switch (operation) {
        case 'det':
          lines.push('det A = ' + fmt(data.value));
          break;
        case 'rank':
          lines.push('rank A = ' + fmt(data.value));
          break;
        case 'trace':
          lines.push('tr A = ' + fmt(data.value));
          break;
        case 'condition':
          lines.push('κ(A) = ' + fmt(data.value));
          break;
        case 'nullity':
          lines.push('η(A) = ' + fmt(data.value));
          break;
        case 'norm':
          lines.push('‖A‖ = ' + fmt(data.value));
          break;
        case 'inv':
          lines.push('A⁻¹ =');
          lines.push(formatMatrix(data.matrix));
          break;
        case 'transpose':
          lines.push('Aᵀ =');
          lines.push(formatMatrix(data.matrix));
          break;
        case 'adjugate':
          lines.push('adj A =');
          lines.push(formatMatrix(data.matrix));
          break;
        case 'power':
          lines.push('Aⁿ =');
          lines.push(formatMatrix(data.matrix));
          break;
        case 'eigen':
          lines.push(t('result.eigenvalues', 'Eigenvalues') + ':');
          (data.values || []).forEach((value, index) => lines.push('  λ' + (index + 1) + ' = ' + fmt(value)));
          if (Array.isArray(data.vectors) && data.vectors.length) {
            lines.push('');
            lines.push(t('result.eigenvectors', 'Eigenvectors') + ':');
            lines.push(formatMatrix(data.vectors));
          }
          break;
        case 'charpoly':
          lines.push('p(λ) = ' + polynomialText(data.coefficients, 'λ', false));
          lines.push(t('result.coefficients', 'Coefficients') + ': ' + fmt(data.coefficients));
          break;
        case 'lu':
          lines.push('P =');
          lines.push(formatMatrix(data.P));
          lines.push('');
          lines.push('L =');
          lines.push(formatMatrix(data.L));
          lines.push('');
          lines.push('U =');
          lines.push(formatMatrix(data.U));
          break;
        case 'properties':
          lines.push(t('result.symmetric', 'Symmetric') + ': ' + fmt(data.symmetric));
          lines.push(t('result.orthogonal', 'Orthogonal') + ': ' + fmt(data.orthogonal));
          lines.push('rank A = ' + fmt(data.rank));
          lines.push('nullity A = ' + fmt(data.nullity));
          lines.push('det A = ' + fmt(data.determinant));
          lines.push('tr A = ' + fmt(data.trace));
          lines.push('κ(A) = ' + fmt(data.condition));
          break;
        case 'solve':
          return systemText(data);
        default:
          lines.push(fmt(data));
      }
      return lines.join('\n');
    }

    /* ------------------------------------------------------------------ */
    /* Step-by-step tutorial renderer                                     */
    /* ------------------------------------------------------------------ */

    const tutorialRequests = new Map();
    const tutorialTokens = new Map();

    function tutorialLang() {
      if (window.QuantixI18n && window.QuantixI18n.lang) return window.QuantixI18n.lang;
      return document.documentElement.dataset.lang || 'ru';
    }

    function tutorialPayload(operation, matrix, options) {
      const payload = { op: operation, matrix, lang: tutorialLang() };
      const opts = options || {};
      if (opts.b !== undefined && opts.b !== null && String(opts.b).trim() !== '') payload.b = opts.b;
      if (opts.scalar !== undefined && opts.scalar !== null && String(opts.scalar).trim() !== '') payload.scalar = opts.scalar;
      if (opts.power !== undefined && opts.power !== null && String(opts.power).trim() !== '') payload.power = opts.power;
      if (opts.data) payload.data = opts.data;
      return payload;
    }

    function tutorialData(operation, data) {
      if (!data) return undefined;
      switch (operation) {
        case 'inv':
        case 'adjugate':
        case 'power':
          return { matrix: data.matrix };
        case 'eigen':
          return { values: data.values, vectors: data.vectors };
        case 'charpoly':
          return { coefficients: data.coefficients };
        case 'lu':
          return { P: data.P, L: data.L, U: data.U };
        case 'properties':
          return {
            symmetric: data.symmetric,
            orthogonal: data.orthogonal,
            rank: data.rank,
            nullity: data.nullity,
            condition: data.condition,
            trace: data.trace,
            determinant: data.determinant,
          };
        case 'solve':
          return {
            kind: data.kind,
            solution: data.solution,
            parametric: data.parametric,
            free_variables: data.free_variables,
            rank_a: data.rank_a,
            rank_aug: data.rank_aug,
            n_vars: data.n_vars,
          };
        default:
          return data.value !== undefined ? { value: data.value } : undefined;
      }
    }

    function tutorialMatrixText(matrix) {
      if (!matrix || !Array.isArray(matrix.rows)) return '';
      return matrix.rows.map((row) => (Array.isArray(row) ? row.join('  ') : String(row))).join('\n');
    }

    function tutorialMatrix(matrix) {
      const wrap = document.createElement('div');
      wrap.className = 'tut-matrix';
      if (matrix.label) {
        const label = document.createElement('span');
        label.className = 'tut-matrix__label';
        label.textContent = matrix.label;
        wrap.appendChild(label);
      }
      const body = document.createElement('div');
      body.className = 'tut-matrix__body';
      const left = document.createElement('span');
      left.className = 'tut-matrix__bracket tut-matrix__bracket--left';
      left.setAttribute('aria-hidden', 'true');
      const right = document.createElement('span');
      right.className = 'tut-matrix__bracket tut-matrix__bracket--right';
      right.setAttribute('aria-hidden', 'true');
      const grid = document.createElement('div');
      grid.className = 'tut-matrix__grid';
      const rows = Array.isArray(matrix.rows) ? matrix.rows : [];
      const cols = rows.length && Array.isArray(rows[0]) ? rows[0].length : 0;
      grid.style.setProperty('--tut-cols', String(Math.max(1, cols)));
      const split = matrix.split === null || matrix.split === undefined ? null : Number(matrix.split);
      rows.forEach((row) => {
        (Array.isArray(row) ? row : [row]).forEach((cell, colIndex) => {
          const item = document.createElement('span');
          item.className = 'tut-matrix__cell';
          const cellText = cell === null || cell === undefined ? '—' : String(cell);
          const frac = /^(-?\d+)\/(\d+)$/.exec(cellText.trim());
          if (frac && katexReady()) {
            item.appendChild(mathSpan('\\frac{' + frac[1] + '}{' + frac[2] + '}', false));
          } else {
            item.textContent = friendlyValue(cellText);
          }
          if (split !== null && colIndex === split) item.classList.add('tut-matrix__cell--split');
          grid.appendChild(item);
        });
      });
      body.append(left, grid, right);
      wrap.appendChild(body);
      return wrap;
    }

    function tutorialPlainText(tutorial) {
      const lines = [];
      if (tutorial.title) lines.push(tutorial.title);
      if (tutorial.intro) lines.push(tutorial.intro);
      (tutorial.steps || []).forEach((step, index) => {
        lines.push('');
        lines.push(index + 1 + '. ' + (step.title || ''));
        if (step.text) lines.push(step.text);
        if (step.formula) lines.push(step.formula);
        if (step.matrix) lines.push(tutorialMatrixText(step.matrix));
      });
      if (tutorial.result && (tutorial.result.text || tutorial.result.matrix)) {
        lines.push('');
        lines.push(t('tutorial.result', 'Result') + ': ' + (tutorial.result.text || ''));
        if (tutorial.result.matrix) lines.push(tutorialMatrixText(tutorial.result.matrix));
      }
      if (tutorial.insight) {
        lines.push('');
        lines.push(t('tutorial.insight', 'Check') + ': ' + tutorial.insight);
      }
      return lines.join('\n');
    }

    function renderTutorial(container, tutorial) {
      if (!container) return;
      container.textContent = '';
      if (!tutorial || !Array.isArray(tutorial.steps) || !tutorial.steps.length) {
        container.hidden = true;
        return;
      }
      container.hidden = false;
      container.classList.remove('is-loading', 'error');

      const head = document.createElement('div');
      head.className = 'tut-head';
      const eyebrow = document.createElement('span');
      eyebrow.className = 'tut-eyebrow';
      eyebrow.textContent = t('tutorial.eyebrow', 'Step-by-step solution');
      const title = document.createElement('h3');
      title.className = 'tut-title';
      title.textContent = tutorial.title || '';
      const intro = document.createElement('p');
      intro.className = 'tut-intro';
      intro.textContent = tutorial.intro || '';
      const copy = document.createElement('button');
      copy.type = 'button';
      copy.className = 'tut-copy';
      copy.textContent = t('tutorial.copy', 'Copy solution');
      copy.addEventListener('click', () => copyText(tutorialPlainText(tutorial), copy));
      head.append(eyebrow, title, intro, copy);

      const list = document.createElement('ol');
      list.className = 'tut-steps';
      (tutorial.steps || []).forEach((step, index) => {
        const item = document.createElement('li');
        item.className = 'tut-step';
        const number = document.createElement('span');
        number.className = 'tut-step__num';
        number.textContent = String(index + 1).padStart(2, '0');
        const body = document.createElement('div');
        body.className = 'tut-step__body';
        const stepTitle = document.createElement('h4');
        stepTitle.className = 'tut-step__title';
        stepTitle.textContent = step.title || '';
        body.appendChild(stepTitle);
        if (step.text) {
          const text = document.createElement('p');
          text.className = 'tut-step__text';
          text.textContent = step.text;
          body.appendChild(text);
        }
        if (step.formula_latex) {
          const formula = document.createElement('div');
          formula.className = 'tut-formula';
          renderMathInto(formula, step.formula_latex);
          body.appendChild(formula);
        } else if (step.formula) {
          const formula = document.createElement('div');
          formula.className = 'tut-formula';
          const rendered = renderMathInto(formula, step.formula);
          if (!rendered) {
            formula.textContent = step.formula;
          }
          body.appendChild(formula);
        }
        if (step.matrix) body.appendChild(tutorialMatrix(step.matrix));
        if (step.note) {
          const note = document.createElement('p');
          note.className = 'tut-step__note';
          note.textContent = step.note;
          body.appendChild(note);
        }
        item.append(number, body);
        list.appendChild(item);
      });

      container.append(head, list);

      if (tutorial.result && (tutorial.result.text || tutorial.result.matrix)) {
        const result = document.createElement('div');
        result.className = 'tut-result';
        const label = document.createElement('span');
        label.className = 'tut-result__label';
        label.textContent = tutorial.result.label || t('tutorial.result', 'Result');
        result.appendChild(label);
        if (tutorial.result.text) {
          const text = document.createElement('p');
          text.className = 'tut-result__text';
          const rendered = tutorial.result.latex ? renderMathInto(text, tutorial.result.latex) : false;
          if (!rendered) {
            text.textContent = tutorial.result.text;
          }
          result.appendChild(text);
        }
        if (tutorial.result.matrix) result.appendChild(tutorialMatrix(tutorial.result.matrix));
        container.appendChild(result);
      }

      if (tutorial.insight) {
        const insight = document.createElement('div');
        insight.className = 'tut-insight';
        const icon = document.createElement('span');
        icon.className = 'tut-insight__icon';
        icon.textContent = '✓';
        icon.setAttribute('aria-hidden', 'true');
        const text = document.createElement('p');
        text.textContent = tutorial.insight;
        insight.append(icon, text);
        container.appendChild(insight);
      }

      if (Array.isArray(tutorial.notes) && tutorial.notes.length) {
        const notes = document.createElement('div');
        notes.className = 'tut-notes';
        const noteTitle = document.createElement('span');
        noteTitle.className = 'tut-notes__title';
        noteTitle.textContent = t('tutorial.notes', 'Notes');
        notes.appendChild(noteTitle);
        const ul = document.createElement('ul');
        tutorial.notes.forEach((note) => {
          const li = document.createElement('li');
          li.textContent = String(note);
          ul.appendChild(li);
        });
        notes.appendChild(ul);
        container.appendChild(notes);
      }
    }

    function loadTutorial(id, payload) {
      const container = $(id);
      if (!container) return;
      if (!payload) {
        hideTutorial(id);
        return;
      }
      tutorialRequests.set(id, payload);
      const token = (tutorialTokens.get(id) || 0) + 1;
      tutorialTokens.set(id, token);
      container.hidden = false;
      container.classList.add('is-loading');
      container.classList.remove('error');
      container.textContent = '';
      const loading = document.createElement('div');
      loading.className = 'tut-loading';
      loading.textContent = t('tutorial.loading', 'Preparing a detailed solution…');
      container.appendChild(loading);
      api('/api/matrix/tutorial', payload)
        .then((tutorial) => {
          if (tutorialTokens.get(id) !== token) return;
          renderTutorial(container, tutorial);
        })
        .catch((error) => {
          if (tutorialTokens.get(id) !== token) return;
          // Blanket-hiding the panel made a failed step-by-step solution
          // indistinguishable from "not requested", so say what went wrong.
          container.classList.remove('is-loading');
          container.classList.add('error');
          container.textContent = t(
            'tutorial.failed',
            'Could not prepare the step-by-step solution: ',
          ) + (error && error.message ? error.message : String(error));
        });
    }

    function hideTutorial(id) {
      tutorialRequests.delete(id);
      tutorialTokens.set(id, (tutorialTokens.get(id) || 0) + 1);
      const container = $(id);
      if (container) {
        container.hidden = true;
        container.classList.remove('is-loading', 'error');
        container.textContent = '';
      }
    }

    function refreshTutorials() {
      const lang = tutorialLang();
      tutorialRequests.forEach((payload, id) => {
        // Re-request the same solution in the newly selected language.
        loadTutorial(id, { ...payload, lang });
      });
    }

    document.addEventListener('quantix:language', refreshTutorials);

    function initMatrixTool() {
      const form = $('matrix-form');
      if (!form || !window.QxMatrix) return;
      window.QxMatrix.ensureGrid($('m-grid'));

      const rowsInput = $('m-rows');
      const colsInput = $('m-cols');
      const syncSize = (keepValues) => {
        const rows = rowsInput ? parseInt(rowsInput.value, 10) || 2 : 2;
        const cols = colsInput ? parseInt(colsInput.value, 10) || 2 : 2;
        resizeMatrix(rows, cols, keepValues);
      };
      if (rowsInput) rowsInput.addEventListener('change', () => syncSize(true));
      if (colsInput) colsInput.addEventListener('change', () => syncSize(true));

      $$('.dims-btn[data-step]').forEach((button) => {
        button.addEventListener('click', () => {
          const input = $(button.dataset.step === 'rows' ? 'm-rows' : 'm-cols');
          if (!input) return;
          const delta = parseInt(button.dataset.dir, 10) || 0;
          input.value = String(Math.max(1, Math.min(20, (parseInt(input.value, 10) || 1) + delta)));
          syncSize(true);
        });
      });

      let activeCell = null;
      const refreshActive = () => {
        $$('#m-grid input').forEach((input) => {
          input.addEventListener('focus', () => {
            activeCell = input;
          });
          input.addEventListener('click', () => {
            activeCell = input;
          });
        });
      };
      refreshActive();

      $$('.matrix-tool[data-action]').forEach((button) => {
        button.addEventListener('click', async () => {
          const action = button.dataset.action;
          const rows = rowsInput ? parseInt(rowsInput.value, 10) || 2 : 2;
          const cols = colsInput ? parseInt(colsInput.value, 10) || 2 : 2;
          if (action === 'zeros') {
            resizeMatrix(rows, cols, false);
          } else if (action === 'identity') {
            const size = Math.max(rows, cols);
            resizeMatrix(size, size, false);
            const values = Array.from({ length: size }, (_, row) =>
              Array.from({ length: size }, (_, col) => (row === col ? 1 : 0))
            );
            window.QxMatrix.setGrid(values, $('m-grid'));
          } else if (action === 'random') {
            const values = Array.from({ length: rows }, () =>
              Array.from({ length: cols }, () => Math.floor(Math.random() * 19) - 9)
            );
            window.QxMatrix.setGrid(values, $('m-grid'));
          } else if (action === 'transpose') {
            const values = matrixRawFromGrid();
            const transposed = values.length
              ? values[0].map((_, col) => values.map((row) => row[col]))
              : [];
            window.QxMatrix.setGrid(transposed, $('m-grid'));
          } else if (action === 'square') {
            const size = Math.max(rows, cols);
            resizeMatrix(size, size, true);
          } else if (action === 'copy') {
            await copyText(matrixTextFromGrid(), null);
          } else if (action === 'expand') {
            const field = $('matrixInput');
            if (field) {
              const expanded = field.classList.toggle('is-expanded');
              button.setAttribute('aria-pressed', expanded ? 'true' : 'false');
              const layout = document.querySelector('.calc-layout');
              if (layout) layout.classList.toggle('is-matrix-expanded', expanded);
            }
          } else if (action === 'paste') {
            try {
              const text = await navigator.clipboard.readText();
              const rowsData = text
                .trim()
                .split(/\n+/)
                .filter(Boolean)
                .map((line) =>
                  line
                    .trim()
                    .replace(/[;,]/g, ' ')
                    .split(/\s+/)
                    .filter(Boolean)
                    .map((value) => {
                      const number = Number(value);
                      return Number.isFinite(number) ? number : 0;
                    })
                );
              if (rowsData.length) window.QxMatrix.setGrid(rowsData, $('m-grid'));
            } catch (error) {
              setMatrixOutput(t('msg.paste_failed', 'Could not read the clipboard.'), { error: true });
            }
          }
          refreshActive();
        });
      });

      $$('#matrixKeypad .keypad-key').forEach((button) => {
        button.addEventListener('click', () => {
          if (!activeCell) {
            const first = $('#m-grid input');
            if (first) activeCell = first;
          }
          if (!activeCell) return;
          if (button.dataset.keypad === 'clear') {
            activeCell.value = String(activeCell.value || '').slice(0, -1);
          } else if (button.dataset.keypad === 'reset') {
            activeCell.value = '';
          } else if (button.dataset.insert !== undefined) {
            activeCell.value = String(activeCell.value || '') + button.dataset.insert;
          }
          activeCell.focus();
        });
      });

      form.addEventListener('reset', () => {
        window.setTimeout(() => {
          resizeMatrix(2, 2, false);
          refreshActive();
          const empty = $('calcEmpty');
          const result = $('calcResult');
          const loading = $('calcLoading');
          const exportBox = $('calcExport');
          if (empty) empty.hidden = false;
          if (result) {
            result.hidden = true;
            result.textContent = '';
            result.classList.remove('error');
          }
          if (loading) loading.hidden = true;
          if (exportBox) exportBox.hidden = true;
          hideTutorial('calcTutorial');
          setChip('matrix-chip', 'idle');
        }, 0);
      });

      form.addEventListener('submit', async (event) => {
        event.preventDefault();
        const operationInput = form.querySelector('input[name="op"]:checked');
        const operation = operationInput ? operationInput.value : 'det';
        const matrix = matrixTextFromGrid();
        if (!matrix) {
          hideTutorial('calcTutorial');
          setMatrixOutput(t('msg.invalid_matrix', 'Enter a matrix first.'), { error: true });
          setChip('matrix-chip', 'err');
          return;
        }

        const empty = $('calcEmpty');
        const loading = $('calcLoading');
        const result = $('calcResult');
        const exportBox = $('calcExport');
        const submit = $('calcSubmit');
        if (empty) empty.hidden = true;
        if (result) result.hidden = true;
        if (exportBox) exportBox.hidden = true;
        if (loading) loading.hidden = false;
        if (submit) submit.disabled = true;
        hideTutorial('calcTutorial');
        setChip('matrix-chip', 'wait');

        try {
          let data;
          let latex = '';
          switch (operation) {
            case 'det':
              data = await api('/api/matrix/determinant', { matrix });
              break;
            case 'rank':
              data = await api('/api/matrix/rank', { matrix });
              break;
            case 'inv':
              data = await api('/api/matrix/inverse', { matrix });
              break;
            case 'transpose':
              data = await api('/api/matrix/transpose', { matrix });
              break;
            case 'trace':
              data = await api('/api/matrix/trace', { matrix });
              break;
            case 'solve':
              data = await api('/api/matrix/system', { a: matrix, b: textValue('m-bvec') });
              break;
            case 'eigen':
              data = await api('/api/matrix/eigen', { matrix });
              break;
            case 'charpoly':
              data = await api('/api/matrix/charpoly', { matrix });
              break;
            case 'adjugate':
              data = await api('/api/matrix/adjugate', { matrix });
              break;
            case 'lu':
              data = await api('/api/matrix/lu', { matrix });
              break;
            case 'condition':
              data = await api('/api/matrix/condition', { matrix });
              break;
            case 'nullity':
              data = await api('/api/matrix/nullity', { matrix });
              break;
            case 'properties':
              data = await api('/api/matrix/properties', { matrix });
              break;
            case 'power':
              data = await api('/api/matrix/power', {
                matrix,
                p: numberValue('m-power', t('matrix.power', 'Power')),
              });
              break;
            case 'norm':
              data = await api('/api/matrix/norm', { matrix });
              break;
            default:
              throw new Error(t('msg.unknown_operation', 'Unknown operation.'));
          }

          const text = matrixResultText(operation, data);
          const renderedLatex = matrixResultLatex(operation, data, operation === 'power' ? textValue('m-power') : '');
          matrixState.lastText = text;
          matrixState.lastJson = JSON.stringify({ operation, data }, null, 2);
          matrixState.lastLatex = renderedLatex || latex || text;
          if (loading) loading.hidden = true;
          setMatrixOutput(text, renderedLatex ? { latex: renderedLatex } : undefined);
          setChip('matrix-chip', 'ok');

          const tutorialOptions = { data: tutorialData(operation, data) };
          if (operation === 'solve') tutorialOptions.b = textValue('m-bvec');
          if (operation === 'power') tutorialOptions.power = textValue('m-power');
          loadTutorial('calcTutorial', tutorialPayload(operation, matrix, tutorialOptions));
        } catch (error) {
          if (loading) loading.hidden = true;
          hideTutorial('calcTutorial');
          setMatrixOutput(
            t('common.error', 'Error') + ': ' + (error && error.message ? error.message : String(error)),
            { error: true }
          );
          setChip('matrix-chip', 'err');
        } finally {
          if (submit) submit.disabled = false;
        }
      });

      $$('#calcExport [data-copy]').forEach((button) => {
        button.addEventListener('click', () => {
          const kind = button.dataset.copy;
          const value =
            kind === 'json'
              ? matrixState.lastJson
              : kind === 'latex'
                ? matrixState.lastLatex
                : matrixState.lastText;
          copyText(value, button);
        });
      });

      refreshActive();
    }

    /* ------------------------------------------------------------------ */
    /* Matrix arithmetic and linear systems                               */
    /* ------------------------------------------------------------------ */

    const matrixOperation = $('mo-op');
    if (matrixOperation) {
      const updateFields = () => {
        const operation = matrixOperation.value;
        const bField = $('mo-b-field');
        const scalarField = $('mo-scalar-field');
        if (bField) bField.hidden = operation === 'scalar';
        if (scalarField) scalarField.hidden = operation !== 'scalar';
      };
      matrixOperation.addEventListener('change', updateFields);
      updateFields();
    }

    let moTutorial = null;
    bindTool({
      form: 'mo-form',
      chip: 'mo-chip',
      out: 'mo-out',
      handler: async () => {
        const operation = textValue('mo-op') || 'add';
        const a = textValue('mo-a');
        if (!a) throw new Error(t('msg.invalid_matrix', 'Enter matrix A.'));
        const payload = { a, op: operation };
        if (operation === 'scalar') {
          payload.scalar = numberValue('mo-scalar', t('label.scalar', 'Scalar k'));
        } else {
          payload.b = textValue('mo-b');
          if (!payload.b) throw new Error(t('msg.invalid_matrix', 'Enter matrix B.'));
        }
        const data = await api('/api/matrix/operations', payload);
        moTutorial = { operation, a, b: payload.b, scalar: payload.scalar, data };
        return t('result.matrix', 'Matrix') + ':\n' + formatMatrix(data.matrix);
      },
      after: () => {
        if (!moTutorial) return;
        loadTutorial('mo-tutorial', tutorialPayload(moTutorial.operation, moTutorial.a, {
          b: moTutorial.b,
          scalar: moTutorial.scalar,
          data: { matrix: moTutorial.data.matrix },
        }));
      },
      onError: () => {
        moTutorial = null;
        hideTutorial('mo-tutorial');
      },
    });

    const moForm = $('mo-form');
    if (moForm) {
      moForm.addEventListener('reset', () => {
        moTutorial = null;
        hideTutorial('mo-tutorial');
      });
    }

    let msTutorial = null;
    bindTool({
      form: 'ms-form',
      chip: 'ms-chip',
      out: 'ms-out',
      handler: async () => {
        const a = textValue('ms-a');
        const b = textValue('ms-b');
        if (!a) throw new Error(t('msg.invalid_matrix', 'Enter matrix A.'));
        if (!b) throw new Error(t('msg.enter_values', 'Enter vector b.'));
        const data = await api('/api/matrix/system', { a, b });
        msTutorial = { a, b, data };
        return systemText(data);
      },
      after: () => {
        if (!msTutorial) return;
        loadTutorial('ms-tutorial', tutorialPayload('solve', msTutorial.a, {
          b: msTutorial.b,
          data: tutorialData('solve', msTutorial.data),
        }));
      },
      onError: () => {
        msTutorial = null;
        hideTutorial('ms-tutorial');
      },
    });

    const msForm = $('ms-form');
    if (msForm) {
      msForm.addEventListener('reset', () => {
        msTutorial = null;
        hideTutorial('ms-tutorial');
      });
    }

    /* ------------------------------------------------------------------ */
    /* Calculus                                                           */
    /* ------------------------------------------------------------------ */

    bindTool({
      form: 'c-form',
      chip: 'deriv-chip',
      out: 'c-out',
      handler: async () => {
        const expr = textValue('c-expr');
        if (!expr) throw new Error(t('msg.enter_function', 'Enter a function.'));
        const pointRaw = textValue('c-point');
        const payload = { expr };
        if (pointRaw !== '') payload.point = numberValue('c-point', t('label.point', 'Point'));
        const data = await api('/api/calculus/derivative', payload);
        return pointRaw !== ''
          ? "f'(" + fmt(payload.point) + ') = ' + friendlyValue(data.value)
          : "f'(x) = " + friendlyValue(data.value);
      },
    });

    bindTool({
      form: 'i-form',
      chip: 'integral-chip',
      out: 'i-out',
      handler: async () => {
        const expr = textValue('i-expr');
        if (!expr) throw new Error(t('msg.enter_function', 'Enter a function.'));
        const fromRaw = textValue('i-a');
        const toRaw = textValue('i-b');
        const payload = { expr };
        if (fromRaw !== '' || toRaw !== '') {
          if (fromRaw === '' || toRaw === '') {
            throw new Error(t('msg.both_bounds', 'Enter both limits or leave both empty.'));
          }
          payload.a = numberValue('i-a', t('label.from', 'From'));
          payload.b = numberValue('i-b', t('label.to', 'To'));
        }
        const data = await api('/api/calculus/integral', payload);
        return payload.a !== undefined
          ? '∫[' + fmt(payload.a) + ', ' + fmt(payload.b) + '] f(x) dx = ' + friendlyValue(data.value)
          : '∫ f(x) dx = ' + friendlyValue(data.value);
      },
    });

    bindTool({
      form: 'lim-form',
      chip: 'lim-chip',
      out: 'lim-out',
      handler: async () => {
        const expr = textValue('lim-expr');
        if (!expr) throw new Error(t('msg.enter_function', 'Enter a function.'));
        const point = textValue('lim-point');
        if (!point) throw new Error(t('msg.enter_point', 'Enter a point.'));
        const direction = textValue('lim-direction') || 'both';
        const data = await api('/api/calculus/limit', { expr, point, direction });
        if (direction === 'both') {
          const verdict = data.left === data.right
            ? t('result.limit_equal', 'The limits are equal — the limit exists')
            : t('result.limit_not_equal', 'The limits differ — there is no limit');
          return (
            t('result.left_limit', 'Left-hand limit') + ': ' + friendlyValue(data.left) + '\n' +
            t('result.right_limit', 'Right-hand limit') + ': ' + friendlyValue(data.right) + '\n' +
            verdict
          );
        }
        const side = direction === '+' ? t('result.right_limit', 'Right-hand limit') : t('result.left_limit', 'Left-hand limit');
        return side + ': ' + friendlyValue(data.value);
      },
    });

    /* ------------------------------------------------------------------ */
    /* Functions and graphs                                               */
    /* ------------------------------------------------------------------ */

    function analysisText(data) {
      const lines = [];
      lines.push('f(x) = ' + (data.expr || ''));
      if (data.derivative) lines.push("f'(x) = " + data.derivative);
      if (data.second_derivative) lines.push("f''(x) = " + data.second_derivative);
      lines.push('');
      lines.push(t('graph.zeros', 'Zeros') + ': ' + (data.zeros && data.zeros.length ? data.zeros.map((v) => fmt(v)).join(', ') : t('graph.none', 'none')));
      if (Array.isArray(data.extrema) && data.extrema.length) {
        lines.push(t('graph.extrema', 'Extrema') + ':');
        data.extrema.forEach((item) => {
          const kind =
            item.kind === 'min'
              ? t('graph.min', 'minimum')
              : item.kind === 'max'
                ? t('graph.max', 'maximum')
                : t('graph.saddle', 'saddle');
          lines.push('  ' + kind + ': (' + friendlyValue(fmt(item.x)) + '; ' + friendlyValue(fmt(item.y)) + ')');
        });
      } else {
        lines.push(t('graph.extrema', 'Extrema') + ': ' + t('graph.none', 'none'));
      }
      if (Array.isArray(data.monotonicity) && data.monotonicity.length) {
        lines.push(t('graph.monotonicity', 'Monotonicity') + ':');
        data.monotonicity.forEach((interval) => {
          const trend =
            interval.trend === 'increasing'
              ? t('graph.increasing', 'increasing')
              : interval.trend === 'decreasing'
                ? t('graph.decreasing', 'decreasing')
                : t('graph.constant', 'constant');
          lines.push('  ' + trend + ' (' + friendlyValue(fmt(interval.from)) + '; ' + friendlyValue(fmt(interval.to)) + ')');
        });
      }
      if (Array.isArray(data.asymptotes) && data.asymptotes.length) {
        lines.push(t('graph.asymptotes', 'Asymptotes') + ':');
        data.asymptotes.forEach((item) => {
          if (item.kind === 'vertical') {
            lines.push('  x = ' + fmt(item.x) + ' (' + t('graph.vertical', 'vertical') + ')');
          } else {
            lines.push('  y = ' + fmt(item.y) + ' (' + t('graph.horizontal', 'horizontal') + ')');
          }
        });
      }
      if (Array.isArray(data.warnings) && data.warnings.length) {
        lines.push('');
        data.warnings.forEach((warning) => lines.push('• ' + warning));
      }
      return lines.join('\n');
    }

    bindTool({
      form: 'f-form',
      chip: 'func-chip',
      out: 'f-out',
      handler: async () => {
        const expr = textValue('f-expr');
        if (!expr) throw new Error(t('msg.enter_function', 'Enter a function.'));
        const xMin = numberValue('f-xmin', t('label.x_min', 'x min'));
        const xMax = numberValue('f-xmax', t('label.x_max', 'x max'));
        if (xMax <= xMin) throw new Error(t('msg.invalid_range', 'Invalid x range.'));
        const pointsCount = Math.max(50, Math.min(2000, numberValue('f-points', t('label.points_count', 'Number of points'))));
        const results = await Promise.all([
          api('/api/calculus/evaluate', { expr, x_min: xMin, x_max: xMax, n: pointsCount }),
          api('/api/calculus/analyze', { expr, x_min: xMin, x_max: xMax }),
        ]);
        const evaluation = results[0];
        const analysis = results[1];
        const svg = $('func-svg');
        if (svg) {
          const markers = [];
          (analysis.zeros || []).forEach((x) => markers.push({ x, y: 0, color: '#ffb347', label: '0' }));
          (analysis.extrema || []).forEach((item) => {
            markers.push({
              x: item.x,
              y: item.y,
              color: item.kind === 'max' ? (getComputedStyle(document.documentElement).getPropertyValue('--accent-3').trim() || '#ff7eb6') : '#5ef0a0',
              label: item.kind === 'max' ? t('graph.max', 'maximum') : t('graph.min', 'minimum'),
            });
          });
          drawSeries(svg, [{ points: evaluation.points || [], color: (getComputedStyle(document.documentElement).getPropertyValue('--accent').trim() || '#3de0c8') }], {
            xMin,
            xMax,
            markers,
            xLabel: 'x',
            yLabel: 'f(x)',
          });
        }
        const info = $('func-info');
        if (info) info.textContent = analysisText(analysis);
        return analysisText(analysis);
      },
      onError: () => {
        const info = $('func-info');
        if (info) {
          info.textContent = '';
          const span = document.createElement('span');
          span.className = 'graph-info-empty';
          span.textContent = t('graph.empty', 'Plot a function to see its shape and key points.');
          info.appendChild(span);
        }
      },
    });

    /* ------------------------------------------------------------------ */
    /* Regression                                                         */
    /* ------------------------------------------------------------------ */

    bindTool({
      form: 'r-form',
      chip: 'reg-chip',
      out: 'r-out',
      handler: async () => {
        const x = listValue('r-x', 'X');
        const y = listValue('r-y', 'Y');
        if (x.length !== y.length) throw new Error(t('msg.same_count', 'X and Y must have the same count.'));
        const data = await api('/api/regression/linear', { x, y });
        drawFitChart($('reg-svg'), x, y, data.predictions || []);
        return [
          'y = ' + fmt(data.slope) + 'x ' + (data.intercept >= 0 ? '+ ' : '− ') + fmt(Math.abs(data.intercept)),
          '',
          'R² = ' + fmt(data.r2),
          'MSE = ' + fmt(data.mse),
          'RMSE = ' + fmt(data.rmse),
          '',
          t('result.predictions', 'Predictions') + ': ' + fmt(data.predictions),
          t('result.residuals', 'Residuals') + ': ' + fmt(data.residuals),
        ].join('\n');
      },
    });

    bindTool({
      form: 'rp-form',
      chip: 'rp-chip',
      out: 'rp-out',
      handler: async () => {
        const x = listValue('rp-x', 'X');
        const y = listValue('rp-y', 'Y');
        if (x.length !== y.length) throw new Error(t('msg.same_count', 'X and Y must have the same count.'));
        const degree = Math.max(1, Math.min(12, numberValue('rp-degree', t('label.degree', 'Degree'))));
        const data = await api('/api/regression/polynomial', { x, y, degree });
        drawFitChart($('rp-svg'), x, y, data.predictions || []);
        return [
          'y = ' + polynomialText(data.coefficients, 'x', true),
          '',
          'R² = ' + fmt(data.r2),
          'R² adj. = ' + fmt(data.adjusted_r2),
          'MSE = ' + fmt(data.mse),
          'RMSE = ' + fmt(data.rmse),
          '',
          t('result.coefficients', 'Coefficients') + ' (a₀…aₙ): ' + fmt(data.coefficients),
          t('result.predictions', 'Predictions') + ': ' + fmt(data.predictions),
          t('result.residuals', 'Residuals') + ': ' + fmt(data.residuals),
        ].join('\n');
      },
    });

    /* ------------------------------------------------------------------ */
    /* Geometry                                                           */
    /* ------------------------------------------------------------------ */

    bindTool({
      form: 'vec-form',
      chip: 'vec-chip',
      out: 'vec-out',
      handler: async () => {
        const u = listValue('vec-u', 'u');
        const v = listValue('vec-v', 'v');
        if (u.length !== v.length) throw new Error(t('msg.vector_dimensions', 'Vectors must have the same dimension.'));
        const data = await api('/api/vector/operations', { u, v });
        const lines = [
          '|u| = ' + fmt(data.length_u),
          '|v| = ' + fmt(data.length_v),
          'u + v = ' + fmt(data.add),
          'u − v = ' + fmt(data.sub),
          'u · v = ' + fmt(data.dot),
          '∠(u, v) = ' + fmt(data.angle_deg) + '° (' + fmt(data.angle_rad) + ' rad)',
          t('result.orthogonal', 'Orthogonal') + ': ' + fmt(data.orthogonal),
          t('result.collinear', 'Collinear') + ': ' + fmt(data.collinear),
          'proj_v(u) = ' + fmt(data.proj_u_on_v),
        ];
        if (data.cross !== undefined) lines.push('u × v = ' + fmt(data.cross));
        drawVectorGraph($('vec-svg'), u, v);
        return lines.join('\n');
      },
    });

    bindTool({
      form: 'geo-form',
      chip: 'geo-chip',
      out: 'geo-out',
      handler: async () => {
        const p = listValue('geo-p', 'P');
        const a = listValue('geo-a', 'A');
        const b = listValue('geo-b', 'B');
        if (p.length !== 3 || a.length !== 3 || b.length !== 3) {
          throw new Error(t('msg.three_dimensional', 'Points must be three-dimensional.'));
        }
        const data = await api('/api/geometry/analyze', { p, a, b });
        return [
          '|AB| = ' + fmt(data.distance_ab),
          t('result.midpoint', 'Midpoint AB') + ' = ' + fmt(data.midpoint_ab),
          'AB = ' + fmt(data.direction_ab),
          t('result.distance_p_line', 'Distance from P to line AB') + ' = ' + fmt(data.distance_p_line_ab),
          t('result.distance_p_plane', 'Distance from P to plane AB') + ' = ' + fmt(data.distance_p_plane_ab),
          '|AP| = ' + fmt(data.distance_ap),
          t('result.angle_bap', 'Angle ∠BAP') + ' = ' + fmt(data.angle_ab_ap_deg) + '°',
          t('result.area_abp', 'Area of triangle ABP') + ' = ' + fmt(data.triangle_area_abp),
          '',
          t('result.line', 'Line AB') + ': ' + (data.line_parametric && data.line_parametric.equations
            ? data.line_parametric.equations.join('; ')
            : ''),
        ].join('\n');
      },
    });

    function updatePlanimetryFields() {
      const shape = textValue('pl-shape') || 'triangle';
      const fields = {
        a: $('pl-a-field'),
        b: $('pl-b-field'),
        c: $('pl-c-field'),
      };
      const labels = {
        a: $('pl-a-label'),
        b: $('pl-b-label'),
        c: $('pl-c-label'),
      };
      const hint = $('pl-hint');
      if (shape === 'triangle') {
        if (fields.a) fields.a.hidden = false;
        if (fields.b) fields.b.hidden = false;
        if (fields.c) fields.c.hidden = false;
        if (labels.a) labels.a.textContent = t('label.side_a', 'Side a');
        if (labels.b) labels.b.textContent = t('label.side_b', 'Side b');
        if (labels.c) labels.c.textContent = t('label.side_c', 'Side c');
        if (hint) hint.textContent = t('planimetry.hint', 'For a triangle enter three sides.');
      } else if (shape === 'circle') {
        if (fields.a) fields.a.hidden = false;
        if (fields.b) fields.b.hidden = true;
        if (fields.c) fields.c.hidden = true;
        if (labels.a) labels.a.textContent = t('label.radius', 'Radius');
        if (hint) hint.textContent = t('planimetry.hint_circle', 'For a circle enter the radius.');
      } else {
        if (fields.a) fields.a.hidden = false;
        if (fields.b) fields.b.hidden = false;
        if (fields.c) fields.c.hidden = true;
        if (labels.a) labels.a.textContent = t('label.width', 'Width');
        if (labels.b) labels.b.textContent = t('label.height', 'Height');
        if (hint) hint.textContent = t('planimetry.hint_rectangle', 'For a rectangle enter width and height.');
      }
    }

    const planimetryShape = $('pl-shape');
    if (planimetryShape) {
      planimetryShape.addEventListener('change', updatePlanimetryFields);
      updatePlanimetryFields();
    }

    bindTool({
      form: 'pl-form',
      chip: 'pl-chip',
      out: 'pl-out',
      handler: async () => {
        const shape = textValue('pl-shape') || 'triangle';
        let payload;
        if (shape === 'triangle') {
          payload = {
            shape,
            a: numberValue('pl-a', t('label.side_a', 'Side a')),
            b: numberValue('pl-b', t('label.side_b', 'Side b')),
            c: numberValue('pl-c', t('label.side_c', 'Side c')),
          };
        } else if (shape === 'circle') {
          payload = { shape, r: numberValue('pl-a', t('label.radius', 'Radius')) };
        } else {
          payload = {
            shape,
            w: numberValue('pl-a', t('label.width', 'Width')),
            h: numberValue('pl-b', t('label.height', 'Height')),
          };
        }
        const data = await api('/api/geometry/planimetry', payload);
        const kindLabels = {
          equilateral: t('result.kind.equilateral', 'Equilateral'),
          isosceles: t('result.kind.isosceles', 'Isosceles'),
          scalene: t('result.kind.scalene', 'Scalene'),
        };
        const angleKindLabels = {
          acute: t('result.kind.acute', 'Acute-angled'),
          right: t('result.kind.right', 'Right-angled'),
          obtuse: t('result.kind.obtuse', 'Obtuse-angled'),
        };
        const lines = [
          t('result.area', 'Area') + ' = ' + fmt(data.area),
        ];
        if (data.perimeter !== undefined) lines.push(t('result.perimeter', 'Perimeter') + ' = ' + fmt(data.perimeter));
        if (data.circumference !== undefined) lines.push(t('result.circumference', 'Circumference') + ' = ' + fmt(data.circumference));
        if (data.semiperimeter !== undefined) lines.push('s = ' + fmt(data.semiperimeter));
        if (data.angles) lines.push(t('result.angles', 'Angles') + ' = ' + data.angles.map((angle) => fmt(angle) + '°').join(', '));
        if (data.kind) lines.push(t('result.kind', 'Type') + ': ' + (kindLabels[data.kind] || data.kind));
        if (data.angle_kind) lines.push(t('result.angle_kind', 'By angles') + ': ' + (angleKindLabels[data.angle_kind] || data.angle_kind));
        if (data.circumradius !== undefined && data.circumradius !== null) lines.push('R = ' + fmt(data.circumradius));
        if (data.inradius !== undefined && data.inradius !== null) lines.push('r = ' + fmt(data.inradius));
        if (data.diameter !== undefined) lines.push('d = ' + fmt(data.diameter));
        if (data.diagonal !== undefined) lines.push(t('result.diagonal', 'Diagonal') + ' = ' + fmt(data.diagonal));
        return lines.join('\n');
      },
    });

    function updateStereometryFields() {
      const shape = textValue('st-shape') || 'sphere';
      const fields = {
        a: $('st-a-field'),
        b: $('st-b-field'),
        c: $('st-c-field'),
      };
      const labels = {
        a: $('st-a-label'),
        b: $('st-b-label'),
        c: $('st-c-label'),
      };
      if (shape === 'sphere') {
        if (fields.a) fields.a.hidden = false;
        if (fields.b) fields.b.hidden = true;
        if (fields.c) fields.c.hidden = true;
        if (labels.a) labels.a.textContent = t('label.radius', 'Radius');
      } else if (shape === 'box') {
        if (fields.a) fields.a.hidden = false;
        if (fields.b) fields.b.hidden = false;
        if (fields.c) fields.c.hidden = false;
        if (labels.a) labels.a.textContent = t('label.length', 'Length');
        if (labels.b) labels.b.textContent = t('label.width', 'Width');
        if (labels.c) labels.c.textContent = t('label.height', 'Height');
      } else {
        if (fields.a) fields.a.hidden = false;
        if (fields.b) fields.b.hidden = false;
        if (fields.c) fields.c.hidden = true;
        if (labels.a) labels.a.textContent = t('label.radius', 'Radius');
        if (labels.b) labels.b.textContent = t('label.height', 'Height');
      }
    }

    const stereometryShape = $('st-shape');
    if (stereometryShape) {
      stereometryShape.addEventListener('change', updateStereometryFields);
      updateStereometryFields();
    }

    bindTool({
      form: 'st-form',
      chip: 'st-chip',
      out: 'st-out',
      handler: async () => {
        const shape = textValue('st-shape') || 'sphere';
        let payload;
        if (shape === 'sphere') {
          payload = { shape, r: numberValue('st-a', t('label.radius', 'Radius')) };
        } else if (shape === 'box') {
          payload = {
            shape,
            a: numberValue('st-a', t('label.length', 'Length')),
            b: numberValue('st-b', t('label.width', 'Width')),
            c: numberValue('st-c', t('label.height', 'Height')),
          };
        } else {
          payload = {
            shape,
            r: numberValue('st-a', t('label.radius', 'Radius')),
            h: numberValue('st-b', t('label.height', 'Height')),
          };
        }
        const data = await api('/api/geometry/stereometry', payload);
        const lines = [
          t('result.volume', 'Volume') + ' = ' + fmt(data.volume),
          t('result.surface_area', 'Surface area') + ' = ' + fmt(data.surface_area),
        ];
        if (data.lateral_area !== undefined) lines.push(t('result.lateral_area', 'Lateral area') + ' = ' + fmt(data.lateral_area));
        if (data.slant_height !== undefined) lines.push(t('result.slant_height', 'Slant height') + ' = ' + fmt(data.slant_height));
        if (data.diagonal !== undefined) lines.push(t('result.diagonal', 'Diagonal') + ' = ' + fmt(data.diagonal));
        return lines.join('\n');
      },
    });

    /* ------------------------------------------------------------------ */
    /* Probability and statistics                                         */
    /* ------------------------------------------------------------------ */

    bindTool({
      form: 'comb-form',
      chip: 'comb-chip',
      out: 'comb-out',
      handler: async () => {
        const n = numberValue('comb-n', 'n');
        const k = numberValue('comb-k', 'k');
        const data = await api('/api/probability/combinatorics', { n, k });
        return [
          'n! = ' + fmt(data.factorial_n),
          'P(n) = ' + fmt(data.permutations),
          'A(n, k) = ' + fmt(data.arrangements),
          'C(n, k) = ' + fmt(data.combinations),
          'C̄(n, k) = ' + fmt(data.combinations_with_repetition),
        ].join('\n');
      },
    });

    bindTool({
      form: 'binom-form',
      chip: 'binom-chip',
      out: 'binom-out',
      handler: async () => {
        const n = numberValue('binom-n', 'n');
        const k = numberValue('binom-k', 'k');
        const p = numberValue('binom-p', 'p');
        const data = await api('/api/probability/binomial', { n, k, p });
        drawBinomialChart($('binom-svg'), n, k, p);
        return [
          'P(X = ' + fmt(k) + ') = ' + fmt(data.pmf),
          'P(X ≤ ' + fmt(k) + ') = ' + fmt(data.cdf),
          'C(n, k) = ' + fmt(data.coefficient),
          'E[X] = ' + fmt(data.mean),
          'Var(X) = ' + fmt(data.variance),
        ].join('\n');
      },
    });

    bindTool({
      form: 'norm-form',
      chip: 'norm-chip',
      out: 'norm-out',
      handler: async () => {
        const x = numberValue('norm-x', 'x');
        const mu = numberValue('norm-mu', 'μ');
        const sigma = numberValue('norm-sigma', 'σ');
        const data = await api('/api/probability/normal', { x, mu, sigma });
        drawNormalChart($('norm-svg'), x, mu, sigma);
        return [
          'φ(x) = ' + fmt(data.pdf),
          'Φ(x) = ' + fmt(data.cdf),
        ].join('\n');
      },
    });

    bindTool({
      form: 'stats-form',
      chip: 'stats-chip',
      out: 'stats-out',
      handler: async () => {
        const data = listValue('stats-data', t('label.data', 'Data'));
        const result = await api('/api/probability/stats', { data });
        return [
          'n = ' + fmt(result.n),
          t('result.mean', 'Mean') + ' = ' + fmt(result.mean),
          t('result.median', 'Median') + ' = ' + fmt(result.median),
          t('result.mode', 'Mode') + ' = ' + fmt(result.mode),
          t('result.variance_sample', 'Variance (sample)') + ' = ' + fmt(result.variance_sample),
          t('result.variance_population', 'Variance (population)') + ' = ' + fmt(result.variance_population),
          t('result.std_sample', 'Std (sample)') + ' = ' + fmt(result.std_sample),
          t('result.std_population', 'Std (population)') + ' = ' + fmt(result.std_population),
          'Q1 = ' + fmt(result.q1) + ', Q2 = ' + fmt(result.q2) + ', Q3 = ' + fmt(result.q3),
          'min = ' + fmt(result.min) + ', max = ' + fmt(result.max),
          t('result.range', 'Range') + ' = ' + fmt(result.range),
          'IQR = ' + fmt(result.iqr),
        ].join('\n');
      },
    });

    bindTool({
      form: 'bayes-form',
      chip: 'bayes-chip',
      out: 'bayes-out',
      handler: async () => {
        const prior = numberValue('bayes-prior', 'P(A)');
        const sensitivity = numberValue('bayes-sens', 'P(B|A)');
        const specificity = numberValue('bayes-spec', 'P(¬B|¬A)');
        const data = await api('/api/probability/bayes', { prior, sensitivity, specificity });
        return [
          'P(A|B) = ' + fmt(data.posterior),
          'P(B) = ' + fmt(data.p_b),
          'P(¬A) = ' + fmt(data.p_not_a),
          'P(B|¬A) = ' + fmt(data.p_b_given_not_a),
          '',
          'TP = ' + fmt(data.true_positive),
          'FP = ' + fmt(data.false_positive),
          'FN = ' + fmt(data.false_negative),
          'TN = ' + fmt(data.true_negative),
        ].join('\n');
      },
    });

    bindTool({
      form: 'sim-form',
      chip: 'sim-chip',
      out: 'sim-out',
      handler: async () => {
        const n = numberValue('sim-n', 'n');
        const trials = numberValue('sim-trials', 'runs');
        const p = numberValue('sim-p', 'p');
        const seedRaw = textValue('sim-seed');
        const payload = { n, trials, p };
        if (seedRaw !== '') payload.seed = numberValue('sim-seed', 'seed');
        const data = await api('/api/probability/simulate', payload);
        const rows = (data.frequencies || []).map((frequency, index) => [
          index,
          frequency,
          data.theoretical && data.theoretical[index] !== undefined ? data.theoretical[index] : '',
        ]);
        return [
          'n = ' + fmt(data.n) + ', p = ' + fmt(data.p) + ', runs = ' + fmt(data.trials),
          'E[X] = ' + fmt(data.mean),
          'Var(X) = ' + fmt(data.variance),
          '',
          formatTable(['k', t('result.empirical', 'Empirical'), t('result.theoretical', 'Theoretical')], rows),
        ].join('\n');
      },
    });

    /* ------------------------------------------------------------------ */
    /* Numerical methods                                                  */
    /* ------------------------------------------------------------------ */

    bindTool({
      form: 'bisect-form',
      chip: 'bisect-chip',
      out: 'bisect-out',
      handler: async () => {
        const expr = textValue('bisect-expr');
        if (!expr) throw new Error(t('msg.enter_function', 'Enter a function.'));
        const a = numberValue('bisect-a', 'a');
        const b = numberValue('bisect-b', 'b');
        const data = await api('/api/numerical/bisection', { expr, a, b });
        const rows = (data.table || []).map((row) => [row.iter, row.a, row.b, row.x, row.f_x, row.error]);
        return [
          t('result.root', 'Root') + ': x ≈ ' + fmt(data.root),
          t('result.iterations', 'Iterations') + ': ' + fmt(data.iterations),
          'f(x) = ' + fmt(data.f_root),
          '',
          formatTable(['i', 'a', 'b', 'x', 'f(x)', 'error'], rows),
        ].join('\n');
      },
    });

    bindTool({
      form: 'newton-form',
      chip: 'newton-chip',
      out: 'newton-out',
      handler: async () => {
        const expr = textValue('newton-expr');
        const dfExpr = textValue('newton-df');
        if (!expr) throw new Error(t('msg.enter_function', 'Enter a function.'));
        if (!dfExpr) throw new Error(t('msg.enter_derivative', 'Enter the derivative.'));
        const x0 = numberValue('newton-x0', 'x₀');
        const data = await api('/api/numerical/newton', { expr, df_expr: dfExpr, x0 });
        const rows = (data.table || []).map((row) => [row.iter, row.x, row.f_x, row.df_x, row.x_new, row.error]);
        return [
          t('result.root', 'Root') + ': x ≈ ' + fmt(data.root),
          t('result.iterations', 'Iterations') + ': ' + fmt(data.iterations),
          'f(x) = ' + fmt(data.f_root),
          '',
          formatTable(['i', 'x', 'f(x)', "f'(x)", 'x_new', 'error'], rows),
        ].join('\n');
      },
    });

    bindTool({
      form: 'numint-form',
      chip: 'numint-chip',
      out: 'numint-out',
      handler: async () => {
        const expr = textValue('numint-expr');
        if (!expr) throw new Error(t('msg.enter_function', 'Enter a function.'));
        const a = numberValue('numint-a', 'a');
        const b = numberValue('numint-b', 'b');
        const n = Math.max(2, Math.min(100000, numberValue('numint-n', 'n')));
        const data = await api('/api/numerical/integrate', { expr, a, b, n });
        return [
          'n = ' + fmt(data.n),
          t('result.trapezoidal', 'Trapezoidal') + ' = ' + fmt(data.trapezoidal),
          t('result.simpson', 'Simpson') + ' = ' + (data.simpson === null || data.simpson === undefined ? '—' : fmt(data.simpson)),
        ].join('\n');
      },
    });

    bindTool({
      form: 'nd-form',
      chip: 'nd-chip',
      out: 'nd-out',
      handler: async () => {
        const expr = textValue('nd-expr');
        if (!expr) throw new Error(t('msg.enter_function', 'Enter a function.'));
        const x = numberValue('nd-x', 'x');
        const h = numberValue('nd-h', 'h');
        const method = textValue('nd-method') || 'central';
        const data = await api('/api/numerical/differentiate', { expr, x, h, method });
        return [
          t('result.method', 'Method') + ': ' + methodLabel(data.method),
          "f'(" + fmt(x) + ') ≈ ' + fmt(data.approx),
          t('result.exact', 'Exact') + ': ' + fmt(data.exact),
          t('result.error', 'Error') + ': ' + fmt(data.error),
          'h = ' + fmt(data.h),
        ].join('\n');
      },
    });

    bindTool({
      form: 'ni-form',
      chip: 'ni-chip',
      out: 'ni-out',
      handler: async () => {
        const points = textValue('ni-points');
        if (!points) throw new Error(t('msg.enter_values', 'Enter points.'));
        const xEval = numberValue('ni-x', 'x');
        const data = await api('/api/numerical/interpolate', { points, x_eval: xEval });
        return [
          'P(x) = ' + polynomialText(data.coefficients, 'x', false),
          'P(' + fmt(xEval) + ') = ' + fmt(data.value),
          '',
          t('result.points', 'Points') + ': ' + (data.points || []).map((point) => '(' + fmt(point.x) + '; ' + fmt(point.y) + ')').join(', '),
        ].join('\n');
      },
    });

    bindTool({
      form: 'ode-form',
      chip: 'ode-chip',
      out: 'ode-out',
      handler: async () => {
        const expr = textValue('ode-expr');
        if (!expr) throw new Error(t('msg.enter_function', 'Enter f(x, y).'));
        const x0 = numberValue('ode-x0', 'x₀');
        const y0 = numberValue('ode-y0', 'y₀');
        const xEnd = numberValue('ode-xend', 'x end');
        const h = numberValue('ode-h', 'h');
        const method = textValue('ode-method') || 'rk4';
        const data = await api('/api/numerical/ode', { expr, x0, y0, x_end: xEnd, h, method });
        const points = data.points || [];
        const last = points.length ? points[points.length - 1] : null;
        drawSeries(
          $('ode-svg'),
          [{ points: points, color: method === 'euler' ? (getComputedStyle(document.documentElement).getPropertyValue('--accent-3').trim() || '#ff7eb6') : (getComputedStyle(document.documentElement).getPropertyValue('--accent').trim() || '#3de0c8') }],
          { xLabel: 'x', yLabel: 'y' }
        );
        const visiblePoints = points.length > 80 ? points.slice(0, 40).concat(points.slice(-40)) : points;
        const table = formatTable(['x', 'y'], visiblePoints.map((point) => [point.x, point.y]));
        return [
          t('result.method', 'Method') + ': ' + methodLabel(data.method),
          t('result.points', 'Points') + ': ' + fmt(data.count),
          last ? 'y(' + fmt(last.x) + ') ≈ ' + fmt(last.y) : '',
          '',
          points.length > visiblePoints.length
            ? '… (' + t('msg.rows_hidden', 'Rows hidden') + ': ' + fmt(points.length - visiblePoints.length) + ') …'
            : '',
          table,
        ]
          .filter(Boolean)
          .join('\n');
      },
    });

    /* ------------------------------------------------------------------ */
    /* Initial state / language refresh                                   */
    /* ------------------------------------------------------------------ */

    $$('.chip-chip').forEach((chip) => setChip(chip.id, 'idle'));

    document.addEventListener('quantix:language', () => {
      refreshChips();
      updatePlanimetryFields();
      updateStereometryFields();
    });

    function initAdvancedTools() {
    const complexForm = $('complex-form');
    if (complexForm) {
      complexForm.addEventListener('submit', async (event) => {
        event.preventDefault();
        const data = await api('/api/advanced/complex', {
          z1: textValue('complex-z1'),
          z2: textValue('complex-z2'),
          op: $('complex-op').value,
        });
        const out = $('complex-out');
        if (out) {
          out.textContent = friendlyValue(data.result);
          if (data.latex && renderMathInto(out, data.latex)) {
            out.dataset.plain = friendlyValue(data.result);
          }
        }
      });
    }

    const ntForm = $('nt-form');
    if (ntForm) {
      ntForm.addEventListener('submit', async (event) => {
        event.preventDefault();
        const data = await api('/api/advanced/number-theory', {
          n: numberValue('nt-n', 'n'),
          m: textValue('nt-m'),
          op: $('nt-op').value,
        });
        const out = $('nt-out');
        if (out) {
          out.textContent = friendlyValue(data.result);
          if (data.latex && renderMathInto(out, data.latex)) {
            out.dataset.plain = friendlyValue(data.result);
          }
        }
      });
    }

    const polyForm = $('poly-form');
    if (polyForm) {
      polyForm.addEventListener('submit', async (event) => {
        event.preventDefault();
        const data = await api('/api/advanced/polynomial', {
          expr: textValue('poly-expr'),
          op: $('poly-op').value,
          xval: textValue('poly-xval'),
        });
        const out = $('poly-out');
        if (out) {
          out.textContent = friendlyValue(data.result);
          if (data.latex && renderMathInto(out, data.latex)) {
            out.dataset.plain = friendlyValue(data.result);
          }
        }
      });
    }
  }

  function initSymbolicTool() {
    const grid = $('sym-grid');
    if (!grid || !window.QxMatrix) return;

    const rowsInput = $('sym-rows');
    const colsInput = $('sym-cols');
    const matrixInput = $('symMatrixInput');

    function resizeSym(rows, cols, keepValues) {
      const safeRows = Math.max(1, Math.min(20, parseInt(rows, 10) || 2));
      const safeCols = Math.max(1, Math.min(20, parseInt(cols, 10) || 2));
      const oldValues = keepValues
        ? QxMatrix.readGrid(grid).split('\n').map((line) => line.trim().split(/\s+/).filter(Boolean))
        : [];
      const next = [];
      for (let row = 0; row < safeRows; row += 1) {
        const values = [];
        for (let col = 0; col < safeCols; col += 1) {
          values.push(oldValues[row] && oldValues[row][col] !== undefined ? oldValues[row][col] : 0);
        }
        next.push(values);
      }
      QxMatrix.setGrid(next, grid);
      if (rowsInput) rowsInput.value = String(safeRows);
      if (colsInput) colsInput.value = String(safeCols);
      if (matrixInput) {
        matrixInput.dataset.rows = String(safeRows);
        matrixInput.dataset.cols = String(safeCols);
      }
    }

    resizeSym(rowsInput ? rowsInput.value : 2, colsInput ? colsInput.value : 2, false);
    QxMatrix.setGrid([['1', '2'], ['3', '4']], grid);

    if (rowsInput) rowsInput.addEventListener('change', () => resizeSym(rowsInput.value, colsInput ? colsInput.value : 2, true));
    if (colsInput) colsInput.addEventListener('change', () => resizeSym(rowsInput ? rowsInput.value : 2, colsInput.value, true));

    $$('.sym-dims-btn[data-sym-step]').forEach((button) => {
      button.addEventListener('click', () => {
        const step = button.dataset.symStep;
        const input = step === 'rows' ? rowsInput : colsInput;
        if (!input) return;
        const delta = parseInt(button.dataset.dir, 10) || 0;
        input.value = String(Math.max(1, Math.min(20, (parseInt(input.value, 10) || 1) + delta)));
        resizeSym(rowsInput ? rowsInput.value : 2, colsInput ? colsInput.value : 2, true);
      });
    });

    const opSelect = $('sym-op');
    const bField = $('sym-b-field');
    function updateSymFields() {
      if (bField) bField.hidden = !opSelect || opSelect.value !== 'solve';
    }
    if (opSelect) {
      opSelect.addEventListener('change', updateSymFields);
      updateSymFields();
    }

    const form = $('sym-form');
    if (form) {
      form.addEventListener('submit', async (event) => {
        event.preventDefault();
        const out = $('sym-out');
        const svg = $('sym-svg');
        const operation = opSelect ? opSelect.value : 'determinant';
        const pathMap = {
          determinant: '/api/symbolic/determinant',
          inverse: '/api/symbolic/inverse',
          rref: '/api/symbolic/rref',
          solve: '/api/symbolic/solve',
          eigen: '/api/symbolic/eigen',
          lu: '/api/symbolic/lu',
          properties: '/api/symbolic/properties',
        };
        const matrix = QxMatrix.readGrid(grid);
        if (!matrix) {
          if (out) out.textContent = t('msg.invalid_matrix', 'Enter a matrix first.');
          return;
        }
        const body = { matrix };
        if (operation === 'solve') body.b = textValue('sym-b');
        try {
          const data = await api(pathMap[operation], body);
          if (out) {
            out.textContent = '';
            let rendered = false;
            const put = (label, latexText) => {
              if (label) {
                const row = document.createElement('div');
                row.className = 'qx-math-line qx-math-line--label';
                row.textContent = label;
                out.appendChild(row);
              }
              out.appendChild(mathLine(latexText, false));
            };
            if (data.result && data.result_text) {
              put('', data.result);
              rendered = true;
            } else if (data.parts) {
              Object.entries(data.parts).forEach(([key, value]) => put(key + ' =', value));
              rendered = Object.keys(data.parts).length > 0;
            } else if (Array.isArray(data.eigenvalues) && data.eigenvalues.length) {
              put('λ:', data.eigenvalues.join(', '));
              rendered = true;
            }
            if (!rendered) {
              const fallback = data.result_text || data.result || JSON.stringify(data, null, 2);
              out.textContent = fallback;
            }
          }
          drawSymbolicMatrix(svg, matrix);
        } catch (error) {
          if (out) out.textContent = t('common.error', 'Error') + ': ' + (error && error.message ? error.message : String(error));
        }
      });
    }

    function drawSymbolicMatrix(svg, matrixText) {
      if (!svg) return;
      while (svg.firstChild) svg.removeChild(svg.firstChild);
      const rows = matrixText.trim().split(/\n+/).filter(Boolean).map((line) => line.trim().split(/\s+/).filter(Boolean));
      if (!rows.length) return;
      const rowCount = rows.length;
      const colCount = Math.max(...rows.map((row) => row.length));
      const cellWidth = 74;
      const cellHeight = 34;
      const padding = 18;
      const width = padding * 2 + colCount * cellWidth;
      const height = padding * 2 + rowCount * cellHeight;
      svg.setAttribute('viewBox', '0 0 ' + width + ' ' + height);
      svg.setAttribute('width', width);
      svg.setAttribute('height', height);
      rows.forEach((row, rowIndex) => {
        row.forEach((value, colIndex) => {
          const x = padding + colIndex * cellWidth;
          const y = padding + rowIndex * cellHeight;
          const rect = document.createElementNS(SVG_NS, 'rect');
          rect.setAttribute('x', x);
          rect.setAttribute('y', y);
          rect.setAttribute('width', cellWidth - 6);
          rect.setAttribute('height', cellHeight - 6);
          rect.setAttribute('rx', '6');
          rect.setAttribute('fill', 'rgba(61,224,200,0.08)');
          rect.setAttribute('stroke', 'rgba(61,224,200,0.28)');
          svg.appendChild(rect);
          const text = document.createElementNS(SVG_NS, 'text');
          text.setAttribute('x', x + (cellWidth - 6) / 2);
          text.setAttribute('y', y + (cellHeight - 6) / 2 + 4);
          text.setAttribute('text-anchor', 'middle');
          text.setAttribute('font-size', '13');
          text.setAttribute('fill', 'currentColor');
          text.textContent = value;
          svg.appendChild(text);
        });
      });
    }
  }

  activateFromHash();
  initIntel();
  initAdvancedTools();
  initMatrixTool();
  initSymbolicTool();
  initScrollReveal();
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', boot);
  } else {
    boot();
  }
})();

