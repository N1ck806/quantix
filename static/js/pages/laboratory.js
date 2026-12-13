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
      if (Array.isArray(value)) return value.map((item) => fmt(item, digits)).join(', ');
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
      let cleaned = raw.replace(/;/g, ' ');
      // A comma between two digits is a decimal comma ("1,5" -> 1.5);
      // any other comma is just a separator ("1, 2, 3").
      cleaned = cleaned.replace(/(\d),(\d)/g, '$1.$2');
      cleaned = cleaned.replace(/,/g, ' ');
      const values = cleaned
        .split(/\s+/)
        .filter(Boolean)
        .map((token) => {
          const value = Number(token);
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
      const pad = { left: 58, right: 22, top: 36, bottom: 46 };
      const plotWidth = Math.max(10, size.width - pad.left - pad.right);
      const plotHeight = Math.max(10, size.height - pad.top - pad.bottom);

      const points = [];
      series.forEach((entry) => {
        (entry.points || []).forEach((point) => {
          if (point && Number.isFinite(point.x) && Number.isFinite(point.y)) points.push(point);
        });
      });

      if (points.length === 0) {
        drawEmptyHint(svg, t('graph.empty', 'No data to plot.'));
        return;
      }

      let xMin = opts.xMin !== undefined ? opts.xMin : Math.min.apply(null, points.map((point) => point.x));
      let xMax = opts.xMax !== undefined ? opts.xMax : Math.max.apply(null, points.map((point) => point.x));
      if (!Number.isFinite(xMin) || !Number.isFinite(xMax) || xMax <= xMin) {
        xMin = Math.min.apply(null, points.map((point) => point.x));
        xMax = Math.max.apply(null, points.map((point) => point.x));
      }
      if (xMax <= xMin) { xMin -= 1; xMax += 1; }
      const xPad = (xMax - xMin) * 0.04;
      if (opts.xMin === undefined) { xMin -= xPad; xMax += xPad; }

      let yMin = opts.yMin !== undefined ? opts.yMin : Math.min.apply(null, points.map((point) => point.y));
      let yMax = opts.yMax !== undefined ? opts.yMax : Math.max.apply(null, points.map((point) => point.y));
      const sorted = points.map((point) => point.y).sort((a, b) => a - b);
      if (opts.yMin === undefined && sorted.length > 30) {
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
      if (opts.yMin === undefined) { yMin -= yPad; yMax += yPad; }
      if (opts.includeZeroY && yMin > 0) yMin = 0;
      if (opts.includeZeroY && yMax < 0) yMax = 0;

      const frame = drawAxesFrame(svg, size, pad, xMin, xMax, yMin, yMax, {
        xLabel: opts.xLabel || 'x',
        yLabel: opts.yLabel || 'y',
        title: opts.title || '',
        xStep: opts.xStep,
        yStep: opts.yStep,
      });
      const toX = frame.toX;
      const toY = frame.toY;

      // optional area fill under first series
      if (opts.fillUnder) {
        const entry = series[0];
        const fillColor = (entry && entry.color) || themeColor('--accent', '#3de0c8');
        const pts = (entry.points || []).filter((pt) => pt && Number.isFinite(pt.x) && Number.isFinite(pt.y) && pt.y >= yMin && pt.y <= yMax);
        if (pts.length > 1) {
          const baseY = toY(Math.max(yMin, Math.min(0, yMax)));
          let d = 'M' + toX(pts[0].x).toFixed(2) + ' ' + toY(Math.max(yMin, Math.min(pts[0].y, yMax))).toFixed(2);
          pts.forEach((pt) => { d += ' L' + toX(pt.x).toFixed(2) + ' ' + toY(Math.max(yMin, Math.min(pt.y, yMax))).toFixed(2); });
          const lastPt = pts[pts.length - 1];
          d += ' L' + toX(lastPt.x).toFixed(2) + ' ' + baseY.toFixed(2) + ' L' + toX(pts[0].x).toFixed(2) + ' ' + baseY.toFixed(2) + ' Z';
          svg.appendChild(svgElement('path', { d: d, fill: fillColor, 'fill-opacity': '0.16', stroke: 'none', 'class': 'qx-area-fill' }));
        }
      }

      // vertical / horizontal asymptote guides
      if (Array.isArray(opts.guides)) {
        opts.guides.forEach((guide) => {
          if (!guide) return;
          const color = guide.color || '#ff7eb6';
          if (guide.vertical && Number.isFinite(guide.x)) {
            const gx = toX(guide.x);
            guideDash(svg, gx, pad.top, gx, pad.top + plotHeight, color);
            if (guide.label) svg.appendChild(svgText(gx + 6, pad.top + 14, guide.label, { fill: color, size: '11', weight: '600' }));
          } else if (!guide.vertical && Number.isFinite(guide.y)) {
            const gy = toY(guide.y);
            guideDash(svg, pad.left, gy, pad.left + plotWidth, gy, color);
            if (guide.label) svg.appendChild(svgText(pad.left + 6, gy - 6, guide.label, { fill: color, size: '11', weight: '600' }));
          }
        });
      }

      series.forEach((entry, entryIndex) => {
        const entryPoints = entry.points || [];
        const color = entry.color || themeColor('--accent', '#3de0c8');
        let segment = [];
        const paths = [];
        const flush = () => {
          if (segment.length > 1) {
            const path = svgElement('path', {
              d: segment.map((point, index) => (index === 0 ? 'M' : 'L') + toX(point.x).toFixed(2) + ' ' + toY(point.y).toFixed(2)).join(' '),
              fill: 'none',
              stroke: color,
              'stroke-width': entry.width || '2.6',
              'stroke-linecap': 'round',
              'stroke-linejoin': 'round',
              'class': 'qx-series-path',
            });
            paths.push(path);
            svg.appendChild(path);
          } else if (segment.length === 1) {
            svg.appendChild(svgElement('circle', { cx: toX(segment[0].x), cy: toY(segment[0].y), r: '3', fill: color }));
          }
          segment = [];
        };
        entryPoints.forEach((point) => {
          if (!point || !Number.isFinite(point.x) || !Number.isFinite(point.y) || point.y < yMin || point.y > yMax || point.x < xMin || point.x > xMax) {
            flush();
            return;
          }
          segment.push(point);
        });
        flush();
        paths.forEach((path, i) => initSeriesAnimation(path, entryIndex * 180 + i * 90));
        if (entry.dots) {
          entryPoints.forEach((pt) => {
            if (pt && Number.isFinite(pt.x) && Number.isFinite(pt.y) && pt.y >= yMin && pt.y <= yMax && pt.x >= xMin && pt.x <= xMax) {
              svg.appendChild(svgElement('circle', { cx: toX(pt.x), cy: toY(pt.y), r: '3.2', fill: color, stroke: '#0b0e17', 'stroke-width': '1' }));
            }
          });
        }
        if (entry.label) {
          const labelPt = entry.labelPoint || entryPoints.find((pt) => pt && Number.isFinite(pt.x) && Number.isFinite(pt.y));
          if (labelPt && Number.isFinite(labelPt.x) && Number.isFinite(labelPt.y)) {
            let lx = Math.min(Math.max(toX(labelPt.x) + 8, pad.left + 4), pad.left + plotWidth - 8);
            const estW = String(entry.label).length * 7.2;
            let anchor = 'start';
            if (lx + estW > pad.left + plotWidth - 4) { anchor = 'end'; lx = pad.left + plotWidth - 4; }
            const ly = Math.max(toY(labelPt.y) - 10, pad.top + 14);
            const tEl = svgText(lx, ly, entry.label, { fill: color, size: '12', weight: '700', anchor: anchor });
            tEl.setAttribute('class', 'qx-annotation');
            svg.appendChild(tEl);
          }
        }
      });

      if (Array.isArray(opts.markers)) {
        opts.markers.forEach((marker, idx) => {
          if (!marker || !Number.isFinite(marker.x) || !Number.isFinite(marker.y)) return;
          if (marker.y < yMin || marker.y > yMax || marker.x < xMin || marker.x > xMax) return;
          const x = toX(marker.x);
          const y = toY(marker.y);
          const color = marker.color || '#ffb347';
          const g = svgElement('g', { 'class': 'qx-marker' });
          g.style.animationDelay = (250 + idx * 120) + 'ms';
          g.appendChild(svgElement('circle', { cx: x, cy: y, r: marker.r || '4.6', fill: color, stroke: '#0b0e17', 'stroke-width': '1.3' }));
          if (marker.label) {
            let lx = marker.labelDx !== undefined ? x + marker.labelDx : Math.min(x + 9, pad.left + plotWidth - 8);
            const ly = marker.labelDy !== undefined ? y + marker.labelDy : y - 9;
            let anchor = marker.anchor || (lx > x + 30 ? 'end' : 'start');
            const mEst = String(marker.label).length * 6.6;
            if (anchor === 'start' && lx + mEst > pad.left + plotWidth - 4) { anchor = 'end'; lx = pad.left + plotWidth - 4; }
            if (anchor === 'end' && lx - mEst < pad.left + 2) { anchor = 'start'; lx = pad.left + 2; }
            const textEl = svgText(lx, ly, marker.label, { fill: color, size: '11', weight: '600', anchor: anchor });
            g.appendChild(textEl);
          }
          svg.appendChild(g);
          if (marker.guides) {
            guideDash(svg, x, y, x, toY(Math.max(yMin, Math.min(0, yMax))), color);
            if (marker.y !== 0) guideDash(svg, pad.left, y, x, y, color);
          }
        });
      }

      if (opts.annotation && opts.annotation.lines && opts.annotation.lines.length) {
        const boxW = Math.max.apply(null, opts.annotation.lines.map((s) => String(s).length)) * 7.2 + 24;
        const ax = opts.annotation.anchor === 'left' ? pad.left + 10 : pad.left + plotWidth - boxW - 10;
        const ay = pad.top + 8;
        drawAnnotationBox(svg, ax, ay, opts.annotation.lines, opts.annotation.color);
      }
    }

    function themeColor(name, fallback) {
      const value = getComputedStyle(document.documentElement).getPropertyValue(name).trim();
      return value || fallback;
    }

    /* ---- vector animation helpers ---- */
    const SVG_TEXT_COLOR = '#8b94b3';

    function svgText(x, y, text, attrs) {
      const a = attrs || {};
      const el = svgElement('text', Object.assign({
        x: x, y: y, fill: a.fill || SVG_TEXT_COLOR,
        'font-family': 'monospace', 'font-size': a.size || '11',
      }, a.anchor ? { 'text-anchor': a.anchor } : {}, a.weight ? { 'font-weight': a.weight } : {}));
      el.textContent = String(text);
      return el;
    }

    /* nice 1/2/5-step for an axis range */
    function niceStep(range, divisions) {
      const raw = range / divisions;
      if (!Number.isFinite(raw) || raw <= 0) return 1;
      const mag = Math.pow(10, Math.floor(Math.log10(raw)));
      const norm = raw / mag;
      let step = 1;
      if (norm >= 5) step = 5; else if (norm >= 2) step = 2;
      const candidate = step * mag;
      return candidate > 0 ? candidate : 1;
    }

    function nearestTick(value, step) {
      return Math.round(value / step) * step;
    }

    function initSeriesAnimation(path, delay) {
      try {
        const len = path.getTotalLength();
        if (isFinite(len) && len > 0) {
          path.style.setProperty('--qx-len', len.toFixed(1));
          if (delay) path.style.animationDelay = delay + 'ms';
        }
      } catch (e) { /* getTotalLength unavailable */ }
    }

    function drawAxesFrame(svg, size, pad, xMin, xMax, yMin, yMax, opts) {
      const o = opts || {};
      const plotW = size.width - pad.left - pad.right;
      const plotH = size.height - pad.top - pad.bottom;
      const toX = (v) => pad.left + (v - xMin) * plotW / (xMax - xMin);
      const toY = (v) => pad.top + (yMax - v) * plotH / (yMax - yMin);
      const grid = svgElement('g', { stroke: '#7a84a6', 'stroke-opacity': '0.14', 'stroke-width': '1', 'class': 'qx-grid' });
      const labels = svgElement('g', { fill: SVG_TEXT_COLOR, 'font-family': 'monospace', 'font-size': '10' });
      const xStep = o.xStep || niceStep(xMax - xMin, 6);
      const yStep = o.yStep || niceStep(yMax - yMin, 5);
      const xStart = nearestTick(xMin, xStep);
      for (let v = xStart; v <= xMax + 1e-9; v += xStep) {
        const x = toX(v);
        grid.appendChild(svgElement('line', { x1: x, y1: pad.top, x2: x, y2: pad.top + plotH }));
        const lab = svgText(x, pad.top + plotH + 16, fmt(v, 2), { anchor: 'middle' });
        labels.appendChild(lab);
      }
      const yStart = nearestTick(yMin, yStep);
      for (let v = yStart; v <= yMax + 1e-9; v += yStep) {
        const y = toY(v);
        grid.appendChild(svgElement('line', { x1: pad.left, y1: y, x2: pad.left + plotW, y2: y }));
        const lab = svgText(pad.left - 8, y + 3, fmt(v, 2), { anchor: 'end' });
        labels.appendChild(lab);
      }
      svg.appendChild(grid);
      const axis = svgElement('g', { stroke: '#a9b3cc', 'stroke-width': '1.4' });
      if (yMin <= 0 && 0 <= yMax) {
        const y0 = toY(0);
        axis.appendChild(svgElement('line', { x1: pad.left, y1: y0, x2: pad.left + plotW, y2: y0 }));
        axis.appendChild(svgElement('polygon', { points: (pad.left + plotW) + ',' + y0 + ' ' + (pad.left + plotW - 7) + ',' + (y0 - 3.5) + ' ' + (pad.left + plotW - 7) + ',' + (y0 + 3.5), fill: '#a9b3cc', stroke: 'none' }));
      }
      if (xMin <= 0 && 0 <= xMax) {
        const x0 = toX(0);
        axis.appendChild(svgElement('line', { x1: x0, y1: pad.top, x2: x0, y2: pad.top + plotH }));
        axis.appendChild(svgElement('polygon', { points: x0 + ',' + pad.top + ' ' + (x0 - 3.5) + ',' + (pad.top + 7) + ' ' + (x0 + 3.5) + ',' + (pad.top + 7), fill: '#a9b3cc', stroke: 'none' }));
      }
      svg.appendChild(axis);
      svg.appendChild(labels);
      const xl = svgText(pad.left + plotW, size.height - 6, o.xLabel || 'x', { anchor: 'end', weight: '600' });
      svg.appendChild(xl);
      const yl = svgText(12, pad.top + 8, o.yLabel || 'y', { weight: '600' });
      svg.appendChild(yl);
      svg.appendChild(svgText(pad.left + plotW / 2, pad.top - 6, o.title || '', { anchor: 'middle', weight: '600', size: '12', fill: '#c3cadf' }));
      return { toX: toX, toY: toY, plotW: plotW, plotH: plotH, xStep: xStep, yStep: yStep };
    }

    function drawMarker(svg, x, y, color, label, labelDx, labelDy) {
      const g = svgElement('g', { 'class': 'qx-marker' });
      g.appendChild(svgElement('circle', { cx: x, cy: y, r: '4.4', fill: color, stroke: '#0b0e17', 'stroke-width': '1.3' }));
      if (label) {
        g.appendChild(svgText(x + (labelDx || 8), y + (labelDy || -8), label, { fill: color, size: '11', weight: '600' }));
      }
      svg.appendChild(g);
      return g;
    }

    function guideDash(svg, x1, y1, x2, y2, color) {
      svg.appendChild(svgElement('line', { x1: x1, y1: y1, x2: x2, y2: y2, stroke: color || '#8b94b3', 'stroke-width': '1.1', 'stroke-dasharray': '4 4', 'stroke-opacity': '0.75', 'class': 'qx-annotation' }));
    }

    function drawAnnotationBox(svg, x, y, lines, color) {
      const g = svgElement('g', { 'class': 'qx-annotation' });
      const w = Math.max.apply(null, lines.map((s) => String(s).length)) * 7.2 + 20;
      const h = lines.length * 17 + 12;
      g.appendChild(svgElement('rect', { x: x, y: y, width: w, height: h, rx: '8', fill: 'rgba(10,13,23,0.82)', stroke: color || '#3de0c8', 'stroke-opacity': '0.45' }));
      lines.forEach((line, i) => {
        g.appendChild(svgText(x + 10, y + 20 + i * 17, line, { fill: '#d7ddef', size: '11' }));
      });
      svg.appendChild(g);
    }

    /* Evaluate an expression string server-side is not available here;
       numeric evaluation of simple expressions in the browser. */
    function evalExpr(expr, x) {
      try {
        const s = String(expr || '')
          .replace(/\|([^|\n]+)\|/g, 'Math.abs($1)')
          .replace(/\^/g, '**')
          .replace(/\bsin\b/g, 'Math.sin').replace(/\bcos\b/g, 'Math.cos').replace(/\btan\b/g, 'Math.tan')
          .replace(/\bsqrt\b/g, 'Math.sqrt').replace(/\bexp\b/g, 'Math.exp')
          .replace(/\blog\b/g, 'Math.log10').replace(/\bln\b/g, 'Math.log').replace(/\babs\b/g, 'Math.abs')
          .replace(/\basin\b/g, 'Math.asin').replace(/\bacos\b/g, 'Math.acos').replace(/\batan\b/g, 'Math.atan')
          .replace(/\bsinh\b/g, 'Math.sinh').replace(/\bcosh\b/g, 'Math.cosh').replace(/\btanh\b/g, 'Math.tanh')
          .replace(/\bpi\b/g, 'Math.PI').replace(/\be\b/g, 'Math.E');
        if (!/^[0-9a-zA-Z()+\-*/%.\s]+$/.test(s)) return NaN;
        const fn = new Function('x', '"use strict"; return (' + s + ');');
        const v = fn(Number(x));
        return typeof v === 'number' ? v : NaN;
      } catch (e) { return NaN; }
    }

    function sampleExpr(expr, xMin, xMax, n) {
      const raw = [];
      const count = n || 160;
      for (let i = 0; i <= count; i++) {
        const x = xMin + (xMax - xMin) * i / count;
        const y = evalExpr(expr, x);
        raw.push(Number.isFinite(y) && Math.abs(y) < 1e7 ? { x: x, y: y } : null);
      }
      // Break the polyline at discontinuities: when consecutive valid points
      // jump by a large amount relative to the local slope, insert a gap so
      // drawSeries starts a new segment instead of drawing a near-vertical
      // slash across the chart (tan, 1/x, ...).
      const pts = [];
      let prev = null;
      for (let i = 0; i < raw.length; i++) {
        const cur = raw[i];
        if (cur === null) { prev = null; continue; }
        if (prev) {
          const jump = Math.abs(cur.y - prev.y);
          const scale = Math.max(1, Math.abs(prev.y), Math.abs(cur.y));
          if (jump > scale * 4 && jump > 2) { pts.push({ x: cur.x, y: NaN }); }
        }
        pts.push(cur);
        prev = cur;
      }
      return pts;
    }

    function drawBars(svg, items, valueMax, opts) {
      if (!svg) return;
      const o = opts || {};
      clearSvg(svg);
      const size = svgSize(svg);
      const pad = { left: 54, right: 20, top: 34, bottom: 46 };
      const plotW = size.width - pad.left - pad.right;
      const plotH = size.height - pad.top - pad.bottom;
      const top = valueMax || Math.max.apply(null, items.map((it) => Math.abs(it.value)).concat([1]));
      const yMax = top * 1.12;
      const f = drawAxesFrame(svg, size, pad, 0, items.length, 0, yMax, { xLabel: o.xLabel || 'k', yLabel: o.yLabel || '', title: o.title || '', xStep: 1, yStep: niceStep(yMax, 4) });
      const slot = plotW / Math.max(1, items.length);
      const barW = Math.min(34, slot * 0.62);
      const base = f.toY(0);
      items.forEach((it, idx) => {
        const cx = pad.left + slot * (idx + 0.5);
        const h = Math.abs(it.value) * f.plotH / yMax;
        const x = cx - barW / 2;
        const y = base - h;
        const rectAttrs = { x: x, y: y, width: barW, height: h, rx: '4', fill: it.color || '#3de0c8', 'fill-opacity': it.highlight ? '0.95' : '0.55', stroke: it.color || '#3de0c8', 'stroke-opacity': '0.8', 'class': 'qx-bar' };
        rectAttrs.style = 'animation-delay:' + (idx * 45) + 'ms';
        svg.appendChild(svgElement('rect', rectAttrs));
        const lab = svgText(cx, y - 6, it.label !== undefined ? it.label : fmt(it.value, 3), { anchor: 'middle', fill: it.highlight ? (it.color || '#3de0c8') : SVG_TEXT_COLOR, size: '10', weight: it.highlight ? '700' : '400' });
        lab.setAttribute('class', 'qx-annotation');
        svg.appendChild(lab);
        svg.appendChild(svgText(cx, pad.top + plotH + 30, it.tick !== undefined ? it.tick : String(idx), { anchor: 'middle', size: '10' }));
      });
    }

    /* ---- shared empty hint ---- */
    function drawEmptyHint(svg, text) {
      if (!svg) return;
      clearSvg(svg);
      const size = svgSize(svg);
      const pad = { left: 54, right: 20, top: 34, bottom: 46 };
      const plotW = size.width - pad.left - pad.right;
      const plotH = size.height - pad.top - pad.bottom;
      const f = drawAxesFrame(svg, size, pad, 0, 10, 0, 10, { xLabel: 'x', yLabel: 'y' });
      svg.appendChild(svgText(pad.left + plotW / 2, pad.top + plotH / 2, text || t('graph.empty', 'No data to plot.'), { anchor: 'middle', size: '13' }));
    }

    function polynomialRoots(coeffsDesc) {
      // numeric roots for degree <= 4 via sampling sign changes + bisection
      const roots = [];
      if (!coeffsDesc || !coeffsDesc.length) return roots;
      const val = (x) => coeffsDesc.reduce((acc, c) => acc * x + c, 0);
      const N = 400, lo = -20, hi = 20;
      let px = lo, pv = val(lo);
      for (let i = 1; i <= N; i++) {
        const x = lo + (hi - lo) * i / N;
        const v = val(x);
        if (isFinite(pv) && isFinite(v) && pv === 0) roots.push(px);
        else if (isFinite(pv) && isFinite(v) && pv * v < 0) {
          let a = px, b = x, fa = pv;
          for (let k = 0; k < 60; k++) {
            const m = (a + b) / 2, fm = val(m);
            if (fa * fm <= 0) b = m; else { a = m; fa = fm; }
          }
          roots.push((a + b) / 2);
        }
        px = x; pv = v;
      }
      return roots;
    }

    /* Scatter of the observations + the fitted line/curve. */


    /* ---- probability / statistics visuals ---- */
    function drawStatsChart(svg, dataArr, result) {
      if (!svg) return;
      result = result || {};
      const arr = (dataArr || []).map(Number).filter(Number.isFinite).sort((a, b) => a - b);
      if (!arr.length) { drawEmptyHint(svg); return; }
      clearSvg(svg);
      const size = svgSize(svg);
      const pad = { left: 52, right: 18, top: 36, bottom: 46 };
      const plotW = size.width - pad.left - pad.right;
      const plotH = size.height - pad.top - pad.bottom;
      const lo = Math.min(result && result.min !== undefined ? Number(result.min) : arr[0], arr[0]);
      const hi = Math.max(result && result.max !== undefined ? Number(result.max) : arr[arr.length - 1], arr[arr.length - 1]);
      const range = (hi - lo) || 1;
      const xMin = lo - range * 0.08, xMax = hi + range * 0.08;
      const _quant = (arr2, q) => { const s = arr2.slice().sort((a2, b2) => a2 - b2); const pos = q * (s.length - 1); const base = Math.floor(pos); const rest = pos - base; return s[base + 1] !== undefined ? s[base] + rest * (s[base + 1] - s[base]) : s[base]; };
      const q1 = Number.isFinite(Number(result.q1)) ? Number(result.q1) : _quant(arr, 0.25);
      const q2 = Number.isFinite(Number(result.q2)) ? Number(result.q2) : _quant(arr, 0.5);
      const q3 = Number.isFinite(Number(result.q3)) ? Number(result.q3) : _quant(arr, 0.75);
      const f = drawAxesFrame(svg, size, pad, xMin, xMax, 0, 10, { xLabel: 'x', yLabel: '', title: 'Box plot + точки данных', yStep: 5 });
      const toX = f.toX;
      const yBox = pad.top + plotH * 0.62;
      const boxH = plotH * 0.22;
      const yMid = yBox + boxH / 2;
      const accent = themeColor('--accent', '#3de0c8');
      const accent2 = themeColor('--accent-2', '#8b7cff');
      const accent3 = themeColor('--accent-3', '#ff7eb6');
      // whiskers
      svg.appendChild(svgElement('line', { x1: toX(lo), y1: yMid, x2: toX(q1), y2: yMid, stroke: accent, 'stroke-width': '2', 'class': 'qx-annotation' }));
      svg.appendChild(svgElement('line', { x1: toX(q3), y1: yMid, x2: toX(hi), y2: yMid, stroke: accent, 'stroke-width': '2', 'class': 'qx-annotation' }));
      svg.appendChild(svgElement('line', { x1: toX(lo), y1: yBox, x2: toX(lo), y2: yBox + boxH, stroke: accent, 'stroke-width': '2' }));
      svg.appendChild(svgElement('line', { x1: toX(hi), y1: yBox, x2: toX(hi), y2: yBox + boxH, stroke: accent, 'stroke-width': '2' }));
      // box
      const bx1 = toX(q1), bx2 = toX(q3);
      const rect = svgElement('rect', { x: bx1, y: yBox, width: Math.max(4, bx2 - bx1), height: boxH, rx: '6', fill: accent, 'fill-opacity': '0.18', stroke: accent, 'stroke-width': '2.2', 'class': 'qx-shape' });
      svg.appendChild(rect);
      // median
      svg.appendChild(svgElement('line', { x1: toX(q2), y1: yBox, x2: toX(q2), y2: yBox + boxH, stroke: accent3, 'stroke-width': '3' }));
      const mkLab = (x, y, text, color, anchor) => {
        const el = svgText(x, y, text, { fill: color, anchor: anchor || 'middle', size: '11', weight: '600' });
        el.setAttribute('class', 'qx-annotation');
        svg.appendChild(el);
      };
      mkLab(Math.max(toX(lo), pad.left + 4), yBox - 8, 'min ' + fmt(lo, 2), accent, 'start');
      mkLab(toX(q1), yBox + boxH + 18, 'Q1 ' + fmt(q1, 2), '#8b94b3');
      const medClose = Math.abs(toX(q2) - toX(lo)) < 70 || Math.abs(toX(q2) - toX(hi)) < 70;
      mkLab(toX(q2), yBox - (medClose ? 24 : 8), 'медиана ' + fmt(q2, 2), accent3);
      mkLab(toX(q3), yBox + boxH + 18, 'Q3 ' + fmt(q3, 2), '#8b94b3');
      mkLab(Math.min(toX(hi), pad.left + plotW - 4), yBox - 8, 'max ' + fmt(hi, 2), accent, 'end');
      // mean diamond
      const mean = Number(result.mean);
      if (Number.isFinite(mean)) {
        const mx = toX(mean);
        svg.appendChild(svgElement('polygon', { points: mx + ',' + (yMid - 9) + ' ' + (mx + 9) + ',' + yMid + ' ' + mx + ',' + (yMid + 9) + ' ' + (mx - 9) + ',' + yMid, fill: accent2, stroke: '#0b0e17', 'stroke-width': '1.2', 'class': 'qx-marker' }));
        mkLab(mx, yMid + 30, 'среднее ' + fmt(mean, 2), accent2);
      }
      // data points strip above
      const uniq = [];
      arr.forEach((v) => { const found = uniq.find((u) => u.v === v); if (found) found.n += 1; else uniq.push({ v: v, n: 1 }); });
      const maxN = Math.max.apply(null, uniq.map((u) => u.n).concat([1]));
      const stackBaseY = pad.top + plotH * 0.30;
      const stackMaxRows = Math.max(1, Math.floor((stackBaseY - pad.top - 8) / 13));
      uniq.forEach((u, ui) => {
        const shown = Math.min(u.n, stackMaxRows);
        for (let k = 0; k < shown; k++) {
          const c = svgElement('circle', { cx: toX(u.v), cy: stackBaseY - k * 13, r: '4', fill: accent2, 'fill-opacity': '0.85', stroke: '#0b0e17', 'stroke-width': '1', 'class': 'qx-marker' });
          c.style.animationDelay = (ui * 40 + k * 30) + 'ms';
          svg.appendChild(c);
        }
        if (u.n > stackMaxRows) {
          const more = svgText(toX(u.v), stackBaseY - shown * 13 - 2, '+' + (u.n - stackMaxRows), { anchor: 'middle', fill: accent2, size: '10', weight: '700' });
          more.setAttribute('class', 'qx-annotation');
          svg.appendChild(more);
        }
      });
      svg.appendChild(svgText(pad.left + 4, pad.top + 16, 'точки: ' + arr.length + '   IQR = ' + fmt(result.iqr, 3), { fill: '#c3cadf', size: '11', weight: '600' }));
    }

    function drawBayesChart(svg, prior, posterior) {
      if (!svg) return;
      clearSvg(svg);
      const size = svgSize(svg);
      const pad = { left: 54, right: 20, top: 40, bottom: 46 };
      const plotW = size.width - pad.left - pad.right;
      const plotH = size.height - pad.top - pad.bottom;
      const f = drawAxesFrame(svg, size, pad, 0, 1, 0, 1, { xLabel: 'P(A)', yLabel: 'вероятность', title: 'Приор → постериор (Байес)', xStep: 0.2, yStep: 0.2 });
      const accent = themeColor('--accent', '#3de0c8');
      const accent2 = themeColor('--accent-2', '#8b7cff');
      const accent3 = themeColor('--accent-3', '#ff7eb6');
      const baseY = f.toY(0);
      const bar = (val, color, delay, label) => {
        const x0 = f.toX(Math.max(0, val - 0.035));
        const x1 = f.toX(Math.min(1, val + 0.035));
        const topY = f.toY(val);
        const rect = svgElement('rect', { x: x0, y: baseY, width: Math.max(6, x1 - x0), height: 0, fill: color, 'fill-opacity': '0.75', stroke: color, 'stroke-width': '1.5', 'class': 'qx-bar' });
        // animate height via CSS transform-origin bottom + style height trick: use scaleY
        rect.setAttribute('y', topY);
        rect.setAttribute('height', Math.max(2, baseY - topY));
        rect.style.animationDelay = delay + 'ms';
        svg.appendChild(rect);
        const el = svgText((x0 + x1) / 2, topY - 8, label, { fill: color, anchor: 'middle', size: '12', weight: '700' });
        el.setAttribute('class', 'qx-annotation');
        svg.appendChild(el);
      };
      bar(Number(prior) || 0, accent2, 100, 'prior ' + fmt(prior, 3));
      bar(Number(posterior) || 0, accent3, 450, 'posterior ' + fmt(posterior, 3));
      mkArrow();
      function mkArrow() {
        const x1 = f.toX(Number(prior) || 0), y1 = f.toY(Number(prior) || 0) - 26;
        const x2 = f.toX(Number(posterior) || 0), y2 = f.toY(Number(posterior) || 0) - 26;
        if (Math.abs(x2 - x1) < 14) return;
        const line = svgElement('line', { x1: x1, y1: y1, x2: x2, y2: y2, stroke: '#fff', 'stroke-width': '2', 'class': 'qx-arrow' });
        line.style.setProperty('--qx-len', String(Math.abs(x2 - x1) + 20));
        line.style.animationDelay = '700ms';
        svg.appendChild(line);
        const dir = x2 >= x1 ? 1 : -1;
        svg.appendChild(svgElement('polygon', { points: x2 + ',' + y2 + ' ' + (x2 - dir * 10) + ',' + (y2 - 5) + ' ' + (x2 - dir * 10) + ',' + (y2 + 5), fill: '#fff', stroke: 'none', 'class': 'qx-marker' }));
      }
      drawAnnotationBox(svg, pad.left + 8, pad.top + 6, [
        'P(A) = ' + fmt(prior, 4),
        'P(A|B) = ' + fmt(posterior, 4),
      ], accent3);
    }

    function drawSimChart(svg, frequencies, theoretical, n, p) {
      if (!svg) return;
      const freq = (frequencies || []).map(Number).map((v) => (Number.isFinite(v) ? v : 0));
      const theo = (theoretical || []).map(Number).map((v) => (Number.isFinite(v) ? v : NaN));
      if (!freq.length) { drawEmptyHint(svg); return; }
      const items = freq.map((v, i) => ({ value: v, tick: String(i), label: fmt(v, 3), color: themeColor('--accent', '#3de0c8'), highlight: theo[i] !== undefined && Math.abs(v - theo[i]) < 1e-12 }));
      const vmax = Math.max.apply(null, freq.concat(theo).concat([0.01]));
      // custom: bars for empirical + dots for theoretical
      if (svg) {
        clearSvg(svg);
        const size = svgSize(svg);
        const pad = { left: 54, right: 20, top: 38, bottom: 46 };
        const plotW = size.width - pad.left - pad.right;
        const plotH = size.height - pad.top - pad.bottom;
        const yMax = vmax * 1.18;
        const f = drawAxesFrame(svg, size, pad, 0, freq.length, 0, yMax, { xLabel: 'k', yLabel: 'частота', title: 'Эмпирика vs теория  Bin(n=' + fmt(n) + '; p=' + fmt(p, 2) + ')', xStep: 1 });
        const slot = plotW / freq.length;
        const bw = Math.min(30, slot * 0.58);
        const baseY = f.toY(0);
        freq.forEach((v, i) => {
          const cx = pad.left + slot * (i + 0.5);
          const h = v * plotH / yMax;
          const rect = svgElement('rect', { x: cx - bw / 2, y: baseY - h, width: bw, height: h, rx: '4', fill: themeColor('--accent', '#3de0c8'), 'fill-opacity': '0.6', stroke: themeColor('--accent', '#3de0c8'), 'class': 'qx-bar' });
          rect.style.animationDelay = (i * 45) + 'ms';
          svg.appendChild(rect);
          if (theo[i] !== undefined && Number.isFinite(theo[i])) {
            const ty = f.toY(theo[i]);
            const dot = svgElement('circle', { cx: cx, cy: ty, r: '4.4', fill: '#ff7eb6', stroke: '#0b0e17', 'stroke-width': '1.2', 'class': 'qx-marker' });
            dot.style.animationDelay = (300 + i * 45) + 'ms';
            svg.appendChild(dot);
            svg.appendChild(svgElement('line', { x1: cx, y1: Math.min(baseY - h, ty), x2: cx, y2: Math.max(baseY - h, ty), stroke: '#ff7eb6', 'stroke-width': '1.4', 'stroke-dasharray': '3 3', 'class': 'qx-annotation' }));
          }
          const lab = svgText(cx, baseY - h - 6, fmt(v, 3), { anchor: 'middle', size: '9' });
          svg.appendChild(lab);
        });
        const leg1 = svgText(pad.left + 8, pad.top + 14, '■ эмпирика', { fill: themeColor('--accent', '#3de0c8'), size: '11', weight: '600' });
        svg.appendChild(leg1);
        svg.appendChild(svgText(pad.left + 110, pad.top + 14, '● теория', { fill: '#ff7eb6', size: '11', weight: '600' }));
      }
    }

    function drawCombChart(svg, n, k, result) {
      if (!svg) return;
      result = result || {};
      const items = [];
      let skippedBig = 0;
      const add = (label, val, color) => {
        if (val === null || val === undefined || val === '') return;
        const v = Number(val);
        if (Number.isFinite(v)) items.push({ value: v, tick: label, label: fmt(v, 0), color: color, highlight: false });
        else skippedBig += 1;
      };
      add('n!', result.factorial_n, '#3de0c8');
      add('P(n)', result.permutations, '#8b7cff');
      add('A(n,k)', result.arrangements, '#ff7eb6');
      add('C(n,k)', result.combinations, '#5ef0a0');
      add('C̄', result.combinations_with_repetition, '#ffb347');
      if (!items.length) { drawEmptyHint(svg, skippedBig ? 'Значения слишком велики для графика' : ''); return; }
      const maxAbs = Math.max.apply(null, items.map((i) => i.value).concat([1]));
      // When values span many orders of magnitude, small bars vanish; warn in the title.
      const minPos = Math.min.apply(null, items.map((i) => i.value).filter((v) => v > 0).concat([maxAbs]));
      const hugeSpread = maxAbs > 0 && minPos > 0 && maxAbs / minPos > 1e6;
      drawBars(svg, items.map((it) => ({ ...it, label: it.value >= 1e12 ? it.label : fmt(it.value, 0) })), maxAbs, {
        xLabel: '', yLabel: 'значение',
        title: 'n = ' + fmt(n) + ', k = ' + fmt(k) + (hugeSpread ? '  (масштаб логарифмический по смыслу — малые бары почти невидимы)' : '') + (skippedBig ? '  (пропущено слишком больших значений: ' + skippedBig + ')' : ''),
      });
    }

    function drawNtChart(svg, n, op, result) {
      if (!svg) return;
      clearSvg(svg);
      const size = svgSize(svg);
      const pad = { left: 8, right: 8, top: 36, bottom: 18 };
      const accent = themeColor('--accent', '#3de0c8');
      const accent2 = themeColor('--accent-2', '#8b7cff');
      const accent3 = themeColor('--accent-3', '#ff7eb6');
      svg.appendChild(svgText(size.width / 2, pad.top - 10, 'n = ' + fmt(n), { anchor: 'middle', fill: '#c3cadf', size: '13', weight: '700' }));
      const text = String(result === undefined || result === null ? '' : result);
      // factor / divisors chips layout
      let tokens;
      const dictMatch = text.match(/^\{(.+)\}$/);
      if (dictMatch) {
        tokens = dictMatch[1].split(',').map((part) => part.trim()).filter(Boolean).map((pair) => {
          const seg = pair.split(':').map((x) => x.trim());
          if (seg.length !== 2) return pair;
          const expNum = Number(seg[1]);
          return expNum === 1 ? seg[0] : seg[0] + '^' + seg[1];
        }).slice(0, 14);
      } else {
        tokens = text.split(/[^0-9a-zA-Z^*·×\-_]+/).filter(Boolean).slice(0, 14);
      }
      const cx = size.width / 2;
      const cy = pad.top + (size.height - pad.top) / 2;
      const cols = Math.min(5, Math.max(1, tokens.length));
      const rows = Math.ceil(tokens.length / cols) || 1;
      const cellW = Math.min(110, (size.width - 40) / cols);
      const cellH = 40;
      const x0 = cx - (cols * cellW) / 2;
      const y0 = cy - (rows * cellH) / 2;
      tokens.forEach((tok, i) => {
        const col = i % cols, row = Math.floor(i / cols);
        const x = x0 + col * cellW + 6, y = y0 + row * cellH;
        const rect = svgElement('rect', { x: x, y: y, width: cellW - 12, height: cellH - 10, rx: '10', fill: i % 3 === 0 ? accent : (i % 3 === 1 ? accent2 : accent3), 'fill-opacity': '0.16', stroke: i % 3 === 0 ? accent : (i % 3 === 1 ? accent2 : accent3), 'stroke-width': '1.6', 'class': 'qx-bar' });
        rect.style.animationDelay = (i * 70) + 'ms';
        svg.appendChild(rect);
        const el = svgText(x + (cellW - 12) / 2, y + (cellH - 10) / 2 + 5, tok, { anchor: 'middle', fill: '#e6ebf7', size: '13', weight: '700' });
        el.setAttribute('class', 'qx-annotation');
        svg.appendChild(el);
      });
      if (!tokens.length) {
        svg.appendChild(svgText(cx, cy + 5, text || '—', { anchor: 'middle', fill: '#c3cadf', size: '14', weight: '700' }));
      }
    }

    function parseComplexValue(str) {
      // {re, im} | null. Handles "a+bi", "a-bi", "bi", "i", "a", fractions "5i/2", "-1/2+5i/2".
      let s = String(str || '').trim().replace(/\s+/g, '').replace(/−/g, '-').toLowerCase();
      if (!s) return null;
      s = s.replace(/(?:([+-]?(?:\d+(?:\.\d+)?(?:e[+-]?\d+)?)))?i\/(\d+(?:\.\d+)?)/g, (whole, coef, den) => {
        const c = coef ? Number(coef) : 1;
        const v = c / Number(den);
        if (!Number.isFinite(v)) return whole;
        const sign = v < 0 ? '-' : (String(coef || '').startsWith('+') ? '+' : '');
        return sign + Math.abs(v) + 'i';
      });
      const num = '(?:\\d+(?:\\.\\d+)?(?:e[+-]?\\d+)?(?:/\\d+(?:\\.\\d+)?)?)';
      const val = (tok) => {
        if (tok === undefined || tok === null || tok === '') return 0;
        const parts = String(tok).split('/');
        const v = parts.length === 2 ? Number(parts[0]) / Number(parts[1]) : Number(tok);
        return Number.isFinite(v) ? v : NaN;
      };
      if (s === 'i' || s === '+i') return { re: 0, im: 1 };
      if (s === '-i') return { re: 0, im: -1 };
      let m = s.match(new RegExp('^([+-]?' + num + ')i$'));
      if (m) { const im = val(m[1]); return Number.isFinite(im) ? { re: 0, im: im } : null; }
      m = s.match(new RegExp('^([+-]?' + num + ')([+-]' + num + ')i$'));
      if (m) { const re = val(m[1]); const im = val(m[2]); return (Number.isFinite(re) && Number.isFinite(im)) ? { re: re, im: im } : null; }
      m = s.match(new RegExp('^([+-]?' + num + ')([+-])i$'));
      if (m) { const re = val(m[1]); return Number.isFinite(re) ? { re: re, im: m[2] === '-' ? -1 : 1 } : null; }
      m = s.match(new RegExp('^([+-]?' + num + ')$'));
      if (m) { const re = val(m[1]); return Number.isFinite(re) ? { re: re, im: 0 } : null; }
      return null;
    }

    function fmtComplexObj(z) {
      if (!z) return '—';
      const re = fmt(z.re, 3), imAbs = fmt(Math.abs(z.im), 3);
      if (Math.abs(z.im) < 1e-12) return re;
      if (Math.abs(z.re) < 1e-12) return (z.im < 0 ? '−' : '') + imAbs + 'i';
      return re + (z.im < 0 ? ' − ' : ' + ') + imAbs + 'i';
    }

    function drawComplexChart(svg, z1s, z2s, op, resultText) {
      if (!svg) return;
      clearSvg(svg);
      const size = svgSize(svg);
      const pad = { left: 56, right: 24, top: 38, bottom: 46 };
      const plotW = size.width - pad.left - pad.right;
      const plotH = size.height - pad.top - pad.bottom;
      const z1 = parseComplexValue(z1s);
      const z2 = parseComplexValue(z2s);
      let res = null;
      if (z1 && z2) {
        if (op === 'add') res = { re: z1.re + z2.re, im: z1.im + z2.im };
        else if (op === 'subtract') res = { re: z1.re - z2.re, im: z1.im - z2.im };
        else if (op === 'multiply') res = { re: z1.re * z2.re - z1.im * z2.im, im: z1.re * z2.im + z1.im * z2.re };
        else if (op === 'divide') { const d = z2.re * z2.re + z2.im * z2.im; if (d > 0) res = { re: (z1.re * z2.re + z1.im * z2.im) / d, im: (z1.im * z2.re - z1.re * z2.im) / d }; }
        else if (op === 'power') {
          // only integer powers are drawn as a point
          if (Number.isInteger(z2.re) && Math.abs(z2.im) < 1e-12 && Math.abs(z2.re) <= 12) {
            const exp = z2.re;
            let rr = 1, ri = 0;
            const eAbs = Math.abs(exp);
            for (let ii = 0; ii < eAbs; ii++) { const nr = rr * z1.re - ri * z1.im; const ni = rr * z1.im + ri * z1.re; rr = nr; ri = ni; }
            if (exp < 0) { const d = rr * rr + ri * ri; if (d > 0) { rr = rr / d; ri = -ri / d; } else res = null; }
            if (Number.isFinite(rr) && Number.isFinite(ri)) res = { re: rr, im: ri };
          }
        }
      }
      if (z1 && op === 'conjugate') res = { re: z1.re, im: -z1.im };
      if (z1 && op === 'modulus') res = { re: Math.hypot(z1.re, z1.im), im: 0 };
      if (z1 && op === 'argument') res = { re: Math.atan2(z1.im, z1.re), im: 0 };
      const parsedResult = parseComplexValue(String(resultText || '').replace(/\s/g, '').replace(/\*/g, '').replace(/I/g, 'i'));
      if (!res && parsedResult) res = parsedResult;
      const zs = [z1, z2, res].filter(Boolean);
      if (!zs.length) { drawEmptyHint(svg, 'Введите z1 и z2'); return; }
      const maxV = Math.max(2, Math.max.apply(null, zs.map((z) => Math.max(Math.abs(z.re), Math.abs(z.im))).concat([1]))) * 1.35;
      const xMin = -maxV, xMax = maxV * 1.25, yMin = -maxV, yMax = maxV * 1.25;
      const f = drawAxesFrame(svg, size, pad, xMin, xMax, yMin, yMax, { xLabel: 'Re', yLabel: 'Im', title: 'Комплексная плоскость' });
      const toX = (re) => pad.left + (re - xMin) * plotW / (xMax - xMin);
      const toY = (im) => pad.top + (yMax - im) * plotH / (yMax - yMin);
      const O = { x: toX(0), y: toY(0) };
      const accent = themeColor('--accent', '#3de0c8');
      const accent2 = themeColor('--accent-2', '#8b7cff');
      const accent3 = themeColor('--accent-3', '#ff7eb6');
      const arrow = (z, color, label, delay) => {
        const ex = toX(z.re), ey = toY(z.im);
        const line = svgElement('line', { x1: O.x, y1: O.y, x2: ex, y2: ey, stroke: color, 'stroke-width': '2.8', 'stroke-linecap': 'round', 'class': 'qx-arrow' });
        line.style.setProperty('--qx-len', String(Math.hypot(ex - O.x, ey - O.y)));
        line.style.animationDelay = delay + 'ms';
        svg.appendChild(line);
        const ang = Math.atan2(ey - O.y, ex - O.x);
        const head = 11;
        const pts = [ex + ' ' + ey, (ex - head * Math.cos(ang - Math.PI / 6)) + ' ' + (ey - head * Math.sin(ang - Math.PI / 6)), (ex - head * Math.cos(ang + Math.PI / 6)) + ' ' + (ey - head * Math.sin(ang + Math.PI / 6))].join(', ');
        svg.appendChild(svgElement('polygon', { points: pts, fill: color, 'class': 'qx-marker' }));
        const mod = Math.hypot(z.re, z.im);
        const argDeg = (Math.atan2(z.im, z.re) * 180 / Math.PI);
        drawMarker(svg, ex, ey, color, label + ' = ' + fmtComplexObj(z), ex >= O.x ? 10 : -10, ey >= O.y ? 16 : -10);
        // dashed projections
        guideDash(svg, ex, ey, ex, O.y, color);
        guideDash(svg, O.x, ey, ex, ey, color);
        // modulus circle
        const modPx = Math.hypot(ex - O.x, ey - O.y);
        svg.appendChild(svgElement('circle', { cx: O.x, cy: O.y, r: modPx, fill: 'none', stroke: color, 'stroke-opacity': '0.35', 'stroke-width': '1.2', 'stroke-dasharray': '4 4', 'class': 'qx-annotation' }));
        const lab = svgText(O.x + modPx * 0.72, O.y - modPx * 0.72 - 6, '|z| = ' + fmt(mod, 3) + (Math.abs(argDeg) > 0.01 ? '  arg ≈ ' + fmt(argDeg, 1) + '°' : ''), { fill: color, size: '11', weight: '600' });
        lab.setAttribute('class', 'qx-annotation');
        svg.appendChild(lab);
      };
      if (z1) arrow(z1, accent, 'z1', 100);
      if (z2) arrow(z2, accent2, 'z2', 400);
      if (res && op !== 'modulus' && op !== 'argument') {
        arrow(res, accent3, 'result', 700);
      } else if (res && z1) {
        const modTxt = op === 'modulus' ? '|z1| = ' + fmt(res.re, 3) : 'arg(z1) ≈ ' + fmt(res.re * 180 / Math.PI, 1) + '°';
        const labEl = svgText(O.x + 10, O.y - 12, modTxt, { fill: accent3, size: '12', weight: '700' });
        labEl.setAttribute('class', 'qx-annotation');
        svg.appendChild(labEl);
      }
      drawMarker(svg, O.x, O.y, '#a9b3cc', 'O', -16, 14);
    }

    function drawPolyChart(svg, expr) {
      if (!svg) return;
      const pts = sampleExpr(expr, -5, 5, 200);
      if (pts.length < 2) { drawEmptyHint(svg, 'Не удалось построить график'); return; }
      drawSeries(svg, [{ points: pts, color: themeColor('--accent', '#3de0c8'), label: 'y = f(x)' }], { xMin: -5, xMax: 5, xLabel: 'x', yLabel: 'f(x)', title: expr });
    }


    /* ---- calculus visuals ---- */
    function drawDerivChart(svg, expr, point, valueText) {
      if (!svg) return;
      const hasPoint = point !== undefined && point !== null && point !== '' && Number.isFinite(Number(point));
      const center = hasPoint ? Number(point) : 0;
      const span = 5;
      const pts = sampleExpr(expr, center - span, center + span, 160);
      if (pts.length < 2) { drawEmptyHint(svg); return; }
      const accent = themeColor('--accent', '#3de0c8');
      const accent2 = themeColor('--accent-2', '#8b7cff');
      const accent3 = themeColor('--accent-3', '#ff7eb6');
      // derivative numeric points
      const dpts = [];
      const hN = 0.02;
      for (let i = 0; i <= 80; i++) {
        const x = center - span + 2 * span * i / 80;
        const d = (evalExpr(expr, x + hN) - evalExpr(expr, x - hN)) / (2 * hN);
        if (Number.isFinite(d) && Math.abs(d) < 1e6) dpts.push({ x: x, y: d });
      }
      const markers = [];
      if (hasPoint) {
        const fx = evalExpr(expr, center);
        const dv = Number(String(valueText == null ? '' : valueText).replace(',', '.').replace('−', '-'));
        if (Number.isFinite(fx)) markers.push({ x: center, y: fx, color: accent2, label: 'f(' + fmt(center, 2) + ') = ' + fmt(fx, 3), guides: true });
        if (Number.isFinite(dv)) markers.push({ x: center, y: dv, color: accent3, label: "f' = " + fmt(dv, 3), guides: false });
      }
      // tangent line at point (for drawing inside drawSeries we add a 2-point lin series)
      const series = [{ points: pts, color: accent, label: 'f(x)' }];
      if (dpts.length > 1) series.push({ points: dpts, color: accent3, label: "f'(x)", width: '1.8' });
      if (hasPoint) {
        const fx = evalExpr(expr, center);
        const dv = Number(String(valueText == null ? '' : valueText).replace(',', '.').replace('−', '-'));
        if (Number.isFinite(fx) && Number.isFinite(dv)) {
          const x1 = center - span * 0.55, x2 = center + span * 0.55;
          series.push({ points: [{ x: x1, y: fx + dv * (x1 - center) }, { x: x2, y: fx + dv * (x2 - center) }], color: '#ffb347', width: '1.6', label: 'касательная' });
        }
      }
      drawSeries(svg, series, { markers: markers, xLabel: 'x', yLabel: 'y', title: hasPoint ? "f' в точке x = " + fmt(center, 2) : 'Производная' });
    }

    function drawIntegralChart(svg, expr, a, b) {
      if (!svg) return;
      const hasBounds = a !== undefined && b !== undefined && Number.isFinite(Number(a)) && Number.isFinite(Number(b));
      const lo = hasBounds ? Math.min(Number(a), Number(b)) : -4;
      const hi = hasBounds ? Math.max(Number(a), Number(b)) : 4;
      const pts = sampleExpr(expr, lo, hi, 160);
      if (pts.length < 2) { drawEmptyHint(svg); return; }
      const markers = [];
      if (hasBounds) {
        markers.push({ x: Number(a), y: evalExpr(expr, Number(a)), color: '#ffb347', label: 'a = ' + fmt(Number(a), 2), guides: true });
        markers.push({ x: Number(b), y: evalExpr(expr, Number(b)), color: '#ffb347', label: 'b = ' + fmt(Number(b), 2), guides: true });
      }
      drawSeries(svg, [{ points: pts, color: themeColor('--accent', '#3de0c8'), label: 'f(x)' }], {
        markers: markers, xLabel: 'x', yLabel: 'f(x)', title: hasBounds ? '∫[a, b] f(x) dx — площадь под графиком' : '∫ f(x) dx', fillUnder: hasBounds, xMin: lo, xMax: hi,
      });
    }

    function drawLimitChart(svg, expr, pointText, data) {
      if (!svg) return;
      const ptRaw = String(pointText || '').trim();
      let pt = evalExpr(ptRaw.replace(',', '.'), 0);
      if (!Number.isFinite(pt)) pt = Number(ptRaw.replace(',', '.'));
      if (!Number.isFinite(pt)) { drawEmptyHint(svg); return; }
      const span = Math.min(50, Math.max(2, Math.abs(pt) * 0.3));
      const lo = pt - span, hi = pt + span;
      const pts = [];
      const N = 200;
      for (let i = 0; i <= N; i++) {
        const x = lo + (hi - lo) * i / N;
        if (Math.abs(x - pt) < (hi - lo) / N * 0.6) continue;
        const y = evalExpr(expr, x);
        if (Number.isFinite(y) && Math.abs(y) < 1e6) pts.push({ x: x, y: y });
      }
      for (let gi = pts.length - 1; gi > 0; gi--) {
        const dyv = Math.abs(pts[gi].y - pts[gi - 1].y);
        const scv = Math.max(1, Math.abs(pts[gi].y), Math.abs(pts[gi - 1].y));
        if (dyv > scv * 4 && dyv > 2) pts.splice(gi, 0, { x: pts[gi].x, y: NaN });
      }
      if (pts.length < 4) { drawEmptyHint(svg); return; }
      const accent = themeColor('--accent', '#3de0c8');
      const accent3 = themeColor('--accent-3', '#ff7eb6');
      const markers = [];
      const limVal = data && (data.value !== undefined ? Number(String(data.value).replace('−', '-')) : (data.left !== undefined ? Number(String(data.left).replace('−', '-')) : NaN));
      const leftVal = data && data.left !== undefined ? Number(String(data.left).replace('−', '-')) : NaN;
      const rightVal = data && data.right !== undefined ? Number(String(data.right).replace('−', '-')) : NaN;
      const guides = [{ vertical: true, x: pt, label: 'x → ' + fmt(pt, 2), color: '#ffb347' }];
      if (Number.isFinite(leftVal)) guides.push({ vertical: false, y: leftVal, label: 'L− = ' + fmt(leftVal, 3), color: accent });
      if (Number.isFinite(rightVal) && Math.abs(rightVal - leftVal) > 1e-9) guides.push({ vertical: false, y: rightVal, label: 'L+ = ' + fmt(rightVal, 3), color: accent3 });
      const hasBothSides = data && data.left !== undefined && data.right !== undefined;
      const sidesEqual = !hasBothSides || data.equal === true || (Number.isFinite(leftVal) && Number.isFinite(rightVal) && Math.abs(leftVal - rightVal) <= 1e-9);
      if (sidesEqual) {
        if (Number.isFinite(limVal)) markers.push({ x: pt, y: limVal, color: '#ffb347', label: 'предел = ' + fmt(limVal, 3) });
      } else {
        if (Number.isFinite(leftVal)) markers.push({ x: pt, y: leftVal, color: accent, label: 'L− = ' + fmt(leftVal, 3) });
        if (Number.isFinite(rightVal)) markers.push({ x: pt, y: rightVal, color: accent3, label: 'L+ = ' + fmt(rightVal, 3) });
      }
      drawSeries(svg, [{ points: pts, color: accent, label: 'f(x)' }], { markers: markers, guides: guides, xLabel: 'x', yLabel: 'f(x)', title: 'x → ' + fmt(pt, 2) });
    }

    /* ---- numerical visuals ---- */
    function drawBisectChart(svg, expr, a, b, data) {
      if (!svg) return;
      data = data || {};
      const lo = Math.min(Number(a), Number(b)), hi = Math.max(Number(a), Number(b));
      const padX = (hi - lo) * 0.08 || 1;
      const pts = sampleExpr(expr, lo - padX, hi + padX, 160);
      const markers = [];
      const accent = themeColor('--accent', '#3de0c8');
      const accent3 = themeColor('--accent-3', '#ff7eb6');
      const tableRows = data.table || [];
      tableRows.forEach((row, i) => {
        const isLastRow = i === tableRows.length - 1;
        if ((i < 14 || isLastRow) && Number.isFinite(Number(row.x)) && Number.isFinite(Number(row.f_x))) {
          markers.push({ x: Number(row.x), y: Number(row.f_x), color: isLastRow ? accent3 : '#ffb347', label: i === 0 || isLastRow ? '(' + fmt(Number(row.x), 3) + '; ' + fmt(Number(row.f_x), 3) + ')' : '', labelDx: 8, labelDy: -8 });
        }
        if (Number.isFinite(Number(row.a)) && Number.isFinite(Number(row.f_x))) { /* interval hint below */ }
      });
      if (Number.isFinite(Number(data.root))) {
        markers.push({ x: Number(data.root), y: 0, color: accent3, label: 'x* ≈ ' + fmt(Number(data.root), 4), guides: true });
      }
      const series = [{ points: pts, color: accent, label: 'f(x)' }];
      // interval segments shrinking on x-axis
      (data.table || []).forEach((row, i) => {
        if (i % 3 !== 0) return;
        const ya = evalExpr(expr, Number(row.a)), yb = evalExpr(expr, Number(row.b));
        if (Number.isFinite(ya)) series.push({ points: [{ x: Number(row.a), y: ya }, { x: Number(row.a), y: 0 }], color: '#8b94b3', width: '1.1' });
        if (Number.isFinite(yb)) series.push({ points: [{ x: Number(row.b), y: yb }, { x: Number(row.b), y: 0 }], color: '#8b94b3', width: '1.1' });
      });
      drawSeries(svg, series, { markers: markers, xLabel: 'x', yLabel: 'f(x)', title: 'Бисекция: [a, b] сужается к корню', xMin: lo - padX, xMax: hi + padX });
    }

    function drawNewtonChart(svg, expr, data, x0) {
      if (!svg) return;
      data = data || {};
      const xs = (data.table || []).map((r) => Number(r.x)).filter(Number.isFinite);
      const base = xs.length ? xs[0] : Number(x0);
      const root = Number.isFinite(Number(data.root)) ? Number(data.root) : base;
      const lo = Math.min(base, root) - 1.5;
      const hi = Math.max(base, root) + 1.5;
      const pts = sampleExpr(expr, lo, hi, 160);
      const accent = themeColor('--accent', '#3de0c8');
      const accent3 = themeColor('--accent-3', '#ff7eb6');
      const series = [{ points: pts, color: accent, label: 'f(x)' }];
      const markers = [];
      (data.table || []).forEach((row, i) => {
        const x = Number(row.x), fx = Number(row.f_x), xn = Number(row.x_new);
        if (Number.isFinite(x) && Number.isFinite(fx)) markers.push({ x: x, y: fx, color: '#ffb347', label: i === 0 ? fmt(x, 3) : '' });
        if (Number.isFinite(x) && Number.isFinite(fx) && Number.isFinite(xn)) {
          const df = Number(row.df_x);
          // tangent segment
          const x1 = x - 0.7, x2 = xn;
          if (Number.isFinite(df)) {
            series.push({ points: [{ x: x1, y: fx + df * (x1 - x) }, { x: xn, y: 0 }], color: i === 0 ? accent3 : '#8b7cff', width: '1.8' });
          }
          series.push({ points: [{ x: xn, y: 0 }, { x: xn, y: evalExpr(expr, xn) }], color: '#5ef0a0', width: '1.4' });
        }
      });
      if (Number.isFinite(root)) markers.push({ x: root, y: 0, color: accent3, label: 'x* ≈ ' + fmt(root, 4), guides: true });
      drawSeries(svg, series, { markers: markers, xLabel: 'x', yLabel: 'f(x)', title: 'Ньютон: касательные сходятся к корню', xMin: lo, xMax: hi });
    }

    function drawNumIntChart(svg, expr, a, b, n, data) {
      if (!svg) return;
      data = data || {};
      const lo = Math.min(Number(a), Number(b)), hi = Math.max(Number(a), Number(b));
      const pts = sampleExpr(expr, lo, hi, 160);
      if (pts.length < 2) { drawEmptyHint(svg); return; }
      const accent = themeColor('--accent', '#3de0c8');
      const accent2 = themeColor('--accent-2', '#8b7cff');
      const series = [{ points: pts, color: accent, label: 'f(x)' }];
      const steps = Math.max(2, Math.min(28, Math.round(n) || 12));
      const h = (hi - lo) / steps;
      const markers = [];
      for (let i = 0; i <= steps; i++) {
        const x = lo + h * i;
        const y = evalExpr(expr, x);
        if (Number.isFinite(y)) {
          markers.push({ x: x, y: y, color: accent2, label: i === 0 || i === steps ? fmt(x, 2) : '' });
        }
        if (i < steps && Number.isFinite(y)) {
          const yNext = evalExpr(expr, x + h);
          const yAvg = (y + (Number.isFinite(yNext) ? yNext : y)) / 2;
          series.push({ points: [{ x: x, y: y }, { x: x, y: 0 }, { x: x + h, y: 0 }, { x: x + h, y: yNext }].filter((q) => Number.isFinite(q.y)), color: '#ffb347', width: '1.1' });
          void yAvg;
        }
      }
      drawSeries(svg, series, { markers: markers, xLabel: 'x', yLabel: 'f(x)', title: 'Трапеции: ∫ ≈ ' + fmt(data.trapezoidal, 4) + (data.simpson !== null && data.simpson !== undefined ? '  Simpson ≈ ' + fmt(data.simpson, 4) : ''), fillUnder: true, xMin: lo, xMax: hi, yMin: Math.min(0, Math.min.apply(null, pts.map((q) => q.y))) });
    }

    function drawDiffChart(svg, expr, x, h, data) {
      if (!svg) return;
      data = data || {};
      const xc = Number(x), hh = Math.abs(Number(h)) || 0.1;
      const span = Math.max(2.5, hh * 6);
      const pts = sampleExpr(expr, xc - span, xc + span, 160);
      if (pts.length < 2) { drawEmptyHint(svg); return; }
      const accent = themeColor('--accent', '#3de0c8');
      const accent2 = themeColor('--accent-2', '#8b7cff');
      const accent3 = themeColor('--accent-3', '#ff7eb6');
      const fx = evalExpr(expr, xc);
      const fPlus = evalExpr(expr, xc + hh), fMinus = evalExpr(expr, xc - hh);
      const series = [{ points: pts, color: accent, label: 'f(x)' }];
      const markers = [];
      if (Number.isFinite(fx)) markers.push({ x: xc, y: fx, color: accent2, label: 'f(' + fmt(xc, 3) + ')', guides: true });
      if (Number.isFinite(fPlus)) markers.push({ x: xc + hh, y: fPlus, color: accent3, label: 'x+h' });
      if (Number.isFinite(fMinus)) markers.push({ x: xc - hh, y: fMinus, color: accent3, label: 'x−h' });
      // secant through x-h, x, x+h extremes
      if (Number.isFinite(fMinus) && Number.isFinite(fPlus) && Number.isFinite(fx) && hh > 0) {
        const x1 = xc - span * 0.7, x2 = xc + span * 0.7;
        const slope = (fPlus - fMinus) / (2 * hh);
        series.push({ points: [{ x: x1, y: fx + slope * (x1 - xc) }, { x: x2, y: fx + slope * (x2 - xc) }], color: '#ffb347', width: '1.8', label: 'секущая' });
      }
      drawSeries(svg, series, { markers: markers, xLabel: 'x', yLabel: 'f(x)', title: "f'(" + fmt(xc, 3) + ") ≈ " + fmt(data.approx, 4) + '  (h = ' + fmt(hh, 5) + ')', xMin: xc - span, xMax: xc + span });
    }

    function drawInterpChart(svg, points, coefficients, xEval, value) {
      if (!svg) return;
      const pts = (points || []).map((pt) => ({ x: Number(pt.x), y: Number(pt.y) })).filter((pt) => Number.isFinite(pt.x) && Number.isFinite(pt.y)).sort((a, b) => a.x - b.x);
      if (!pts.length) { drawEmptyHint(svg); return; }
      const xMin = pts[0].x, xMax = pts[pts.length - 1].x;
      const span = (xMax - xMin) || 1;
      const lo = xMin - span * 0.12, hi = xMax + span * 0.12;
      // polynomial from coefficients descending
      const polyVal = (x) => (coefficients || []).reduce((acc, c) => acc * x + Number(c), 0);
      const curve = [];
      for (let i = 0; i <= 140; i++) {
        const x = lo + (hi - lo) * i / 140;
        const y = polyVal(x);
        if (Number.isFinite(y) && Math.abs(y) < 1e8) curve.push({ x: x, y: y });
      }
      const accent = themeColor('--accent', '#3de0c8');
      const accent2 = themeColor('--accent-2', '#8b7cff');
      const accent3 = themeColor('--accent-3', '#ff7eb6');
      const markers = pts.map((pt) => ({ x: pt.x, y: pt.y, color: accent2, label: '(' + fmt(pt.x, 2) + '; ' + fmt(pt.y, 2) + ')', guides: false }));
      const xe = Number(xEval);
      if (Number.isFinite(xe) && Number.isFinite(Number(value))) {
        markers.push({ x: xe, y: Number(value), color: accent3, label: 'P(' + fmt(xe, 2) + ') = ' + fmt(Number(value), 3), guides: true });
      }
      drawSeries(svg, [{ points: curve.length > 1 ? curve : pts, color: accent, label: 'P(x)', dots: true }], { markers: markers, xLabel: 'x', yLabel: 'y', title: 'Интерполяция P(x) через заданные точки', xMin: lo, xMax: hi });
    }


    /* ---- planimetry figures ---- */
    function drawPlanimetry(svg, shape, payload, data) {
      if (!svg) return;
      data = data || {}; payload = payload || {};
      if (data.area === undefined && data.volume === undefined) { drawEmptyHint(svg); return; }
      clearSvg(svg);
      const size = svgSize(svg);
      const pad = { left: 44, right: 24, top: 36, bottom: 44 };
      const plotW = size.width - pad.left - pad.right;
      const plotH = size.height - pad.top - pad.bottom;
      const cx = pad.left + plotW / 2;
      const cy = pad.top + plotH / 2;
      const accent = themeColor('--accent', '#3de0c8');
      const accent2 = themeColor('--accent-2', '#8b7cff');
      const mk = (tag, attrs, delay) => {
        const el = svgElement(tag, attrs);
        el.setAttribute('class', 'qx-shape');
        if (delay) el.style.animationDelay = delay + 'ms';
        svg.appendChild(el);
        return el;
      };
      const ann = (x, y, text, color, anchor, sizeF) => {
        const el = svgText(x, y, text, { fill: color, anchor: anchor || 'middle', size: sizeF || '12', weight: '600' });
        el.setAttribute('class', 'qx-annotation');
        svg.appendChild(el);
        return el;
      };
      const dimLine = (x1, y1, x2, y2, color) => {
        svg.appendChild(svgElement('line', { x1: x1, y1: y1, x2: x2, y2: y2, stroke: color, 'stroke-width': '1.6', 'class': 'qx-annotation' }));
        svg.appendChild(svgElement('line', { x1: x1 - 4, y1: y1 - 4, x2: x1 + 4, y2: y1 + 4, stroke: color, 'stroke-width': '1.6' }));
        svg.appendChild(svgElement('line', { x1: x2 - 4, y1: y2 - 4, x2: x2 + 4, y2: y2 + 4, stroke: color, 'stroke-width': '1.6' }));
      };

      svg.appendChild(svgText(pad.left + plotW / 2, pad.top - 8, t('result.area', 'Area') + ' = ' + fmt(data.area, 3) + (data.perimeter !== undefined ? '   P = ' + fmt(data.perimeter, 3) : ''), { anchor: 'middle', fill: '#c3cadf', size: '12', weight: '600' }));
      svg.appendChild(svgText(10, pad.top + 12, '', {}));

      if (shape === 'circle') {
        const r = Math.abs(Number(payload.r)) || 1;
        const Rpx = Math.min(plotW, plotH) * 0.42;
        const scale = Rpx / r;
        mk('circle', { cx: cx, cy: cy, r: Rpx, fill: accent, 'fill-opacity': '0.10', stroke: accent, 'stroke-width': '2.4' }, 100);
        // radius
        svg.appendChild(svgElement('line', { x1: cx, y1: cy, x2: cx + Rpx, y2: cy, stroke: accent2, 'stroke-width': '2', 'class': 'qx-arrow' }));
        ann(cx + Rpx / 2, cy - 8, 'R = ' + fmt(r, 3), accent2);
        // diameter (dashed)
        svg.appendChild(svgElement('line', { x1: cx - Rpx, y1: cy, x2: cx + Rpx, y2: cy, stroke: '#8b94b3', 'stroke-width': '1.2', 'stroke-dasharray': '5 4', 'class': 'qx-annotation' }));
        ann(cx, cy + Rpx + 22, 'd = 2R = ' + fmt(2 * r, 3), '#8b94b3');
        drawMarker(svg, cx, cy, accent, 'O', 8, 14);
        drawAnnotationBox(svg, pad.left + 6, pad.top + 6, ['C = ' + fmt(data.circumference, 3), 'S = ' + fmt(data.area, 3)], accent);
        return;
      }

      if (shape === 'rectangle') {
        const w = Math.abs(Number(payload.w)) || 1;
        const h = Math.abs(Number(payload.h)) || 1;
        const sc = Math.min(plotW * 0.8 / w, plotH * 0.72 / h);
        const W = w * sc, H = h * sc;
        const x0 = cx - W / 2, y0 = cy - H / 2;
        mk('rect', { x: x0, y: y0, width: W, height: H, rx: '6', fill: accent, 'fill-opacity': '0.10', stroke: accent, 'stroke-width': '2.4' }, 100);
        // diagonal
        svg.appendChild(svgElement('line', { x1: x0, y1: y0 + H, x2: x0 + W, y2: y0, stroke: accent2, 'stroke-width': '1.8', 'stroke-dasharray': '5 4', 'class': 'qx-annotation' }));
        if (data.diagonal !== undefined) ann(x0 + W / 2, y0 + H / 2 - 8, 'd = ' + fmt(data.diagonal, 3), accent2);
        dimLine(x0, y0 + H + 18, x0 + W, y0 + H + 18, accent);
        ann(cx, y0 + H + 34, 'a = ' + fmt(w, 3), accent);
        dimLine(x0 + W + 18, y0, x0 + W + 18, y0 + H, accent);
        const sideAnn = svgText(x0 + W + 26, cy + 4, 'b = ' + fmt(h, 3), { fill: accent, size: '12', weight: '600' });
        sideAnn.setAttribute('class', 'qx-annotation');
        svg.appendChild(sideAnn);
        ann(x0 + 12, y0 + H - 10, 'A', '#a9b3cc', 'start', '11');
        ann(x0 + W - 12, y0 + 16, 'C', '#a9b3cc', 'end', '11');
        drawAnnotationBox(svg, pad.left + 6, pad.top + 6, ['S = ' + fmt(data.area, 3), 'P = ' + fmt(data.perimeter, 3)], accent);
        return;
      }

      // triangle by three sides: place A=(0,0), B=(c,0), C by law of cosines
      const a = Math.abs(Number(payload.a)) || 1;
      const b = Math.abs(Number(payload.b)) || 1;
      const c = Math.abs(Number(payload.c)) || 1;
      let xC = (c * c + b * b - a * a) / (2 * c);
      let yC2 = b * b - xC * xC;
      let yC = yC2 > 0 ? Math.sqrt(yC2) : 0.01;
      const wRange = Math.max(c, xC) - Math.min(0, xC);
      const sc = Math.min(plotW * 0.82 / wRange, plotH * 0.72 / yC);
      const ox = cx - (Math.min(0, xC) + wRange / 2) * sc;
      const oy = cy + (yC / 2) * sc;
      const A = { x: ox, y: oy };
      const B = { x: ox + c * sc, y: oy };
      const C = { x: ox + xC * sc, y: oy - yC * sc };
      mk('polygon', { points: A.x + ',' + A.y + ' ' + B.x + ',' + B.y + ' ' + C.x + ',' + C.y, fill: accent, 'fill-opacity': '0.10', stroke: accent, 'stroke-width': '2.4' }, 100);
      // altitude from C
      svg.appendChild(svgElement('line', { x1: C.x, y1: C.y, x2: C.x, y2: oy, stroke: accent2, 'stroke-width': '1.6', 'stroke-dasharray': '5 4', 'class': 'qx-annotation' }));
      // right-angle mark at foot
      const s = 10;
      svg.appendChild(svgElement('polyline', { points: (C.x) + ',' + (oy - s) + ' ' + (C.x + s) + ',' + (oy - s) + ' ' + (C.x + s) + ',' + oy, fill: 'none', stroke: accent2, 'stroke-width': '1.4' }));
      // circumcircle + incenter hints
      if (data.circumradius) {
        const denom2 = 2 * (A.x * (B.y - C.y) + B.x * (C.y - A.y) + C.x * (A.y - B.y));
        if (Math.abs(denom2) > 1e-9) {
          const a2 = A.x * A.x + A.y * A.y, b2v = B.x * B.x + B.y * B.y, c2v = C.x * C.x + C.y * C.y;
          const ccx = (a2 * (B.y - C.y) + b2v * (C.y - A.y) + c2v * (A.y - B.y)) / denom2;
          const ccy = (a2 * (C.x - B.x) + b2v * (A.x - C.x) + c2v * (B.x - A.x)) / denom2;
          const Rpx = Math.hypot(A.x - ccx, A.y - ccy);
          if (Rpx <= Math.max(plotW, plotH) * 0.95) {
            svg.appendChild(svgElement('circle', { cx: ccx, cy: ccy, r: Rpx, fill: 'none', stroke: '#8b94b3', 'stroke-width': '1.1', 'stroke-dasharray': '4 4', 'class': 'qx-annotation' }));
            const labY = ccy - Rpx - 6 >= pad.top + 10 ? ccy - Rpx - 6 : ccy + Rpx + 16;
            ann(ccx, labY, 'R = ' + fmt(data.circumradius, 3), '#8b94b3');
          }
        }
      }
      ann((B.x + C.x) / 2 + 14, (B.y + C.y) / 2, 'a = ' + fmt(a, 3), accent, 'start');
      ann((A.x + C.x) / 2 - 14, (A.y + C.y) / 2, 'b = ' + fmt(b, 3), accent, 'end');
      ann((A.x + B.x) / 2, oy + 20, 'c = ' + fmt(c, 3), accent);
      ann(A.x - 6, A.y + 16, 'A', '#a9b3cc', 'end', '12');
      ann(B.x + 6, B.y + 16, 'B', '#a9b3cc', 'start', '12');
      ann(C.x, C.y - 10, 'C', '#a9b3cc', 'middle', '12');
      if (Array.isArray(data.angles) && data.angles.length >= 3) {
        ann(A.x + 26, A.y - 12, '∠A ' + fmt(data.angles[0], 1) + '°', accent2, 'start', '10');
        ann(B.x - 26, B.y - 12, '∠B ' + fmt(data.angles[1], 1) + '°', accent2, 'end', '10');
      }
      drawAnnotationBox(svg, pad.left + 6, pad.top + 6, [
        'S = ' + fmt(data.area, 3),
        'P = ' + fmt(data.perimeter, 3),
        ...(data.inradius ? ['r = ' + fmt(data.inradius, 3)] : []),
      ], accent);
    }

    /* ---- stereometry figures (axonometric) ---- */
    function drawStereometry(svg, shape, payload, data) {
      if (!svg) return;
      data = data || {}; payload = payload || {};
      if (data.volume === undefined) { drawEmptyHint(svg); return; }
      clearSvg(svg);
      const size = svgSize(svg);
      const pad = { left: 40, right: 24, top: 40, bottom: 40 };
      const plotW = size.width - pad.left - pad.right;
      const plotH = size.height - pad.top - pad.bottom;
      const cx = pad.left + plotW / 2;
      const cy = pad.top + plotH / 2;
      const accent = themeColor('--accent', '#3de0c8');
      const accent2 = themeColor('--accent-2', '#8b7cff');
      const ann = (x, y, text, color, anchor) => {
        const el = svgText(x, y, text, { fill: color, anchor: anchor || 'middle', size: '12', weight: '600' });
        el.setAttribute('class', 'qx-annotation');
        svg.appendChild(el);
      };
      svg.appendChild(svgText(pad.left + plotW / 2, pad.top - 10, t('result.volume', 'Volume') + ' = ' + fmt(data.volume, 3) + '   S = ' + fmt(data.surface_area, 3), { anchor: 'middle', fill: '#c3cadf', size: '12', weight: '600' }));

      const mk = (tag, attrs, delay) => {
        const el = svgElement(tag, attrs);
        el.setAttribute('class', 'qx-shape');
        if (delay) el.style.animationDelay = (delay || 0) + 'ms';
        svg.appendChild(el);
        return el;
      };

      if (shape === 'sphere') {
        const r = Math.abs(Number(payload.r)) || 1;
        const Rpx = Math.min(plotW, plotH) * 0.40;
        mk('circle', { cx: cx, cy: cy, r: Rpx, fill: accent, 'fill-opacity': '0.12', stroke: accent, 'stroke-width': '2.4' }, 100);
        mk('ellipse', { cx: cx, cy: cy, rx: Rpx, ry: Rpx * 0.34, fill: 'none', stroke: accent2, 'stroke-width': '1.4', 'stroke-dasharray': '5 4' }, 300);
        svg.appendChild(svgElement('line', { x1: cx, y1: cy, x2: cx + Rpx * 0.72, y2: cy - Rpx * 0.72, stroke: accent2, 'stroke-width': '2', 'class': 'qx-arrow' }));
        ann(cx + Rpx * 0.42, cy - Rpx * 0.42 - 8, 'R = ' + fmt(r, 3), accent2);
        drawMarker(svg, cx, cy, accent2, 'O', 8, 14);
        ann(cx, cy + Rpx + 24, 'd = ' + fmt(2 * r, 3), '#8b94b3');
        return;
      }

      if (shape === 'cylinder') {
        const r = Math.abs(Number(payload.r)) || 1;
        const h = Math.abs(Number(payload.h)) || 1;
        const sc = Math.min(plotW * 0.62 / (2 * r), plotH * 0.66 / h);
        const W = 2 * r * sc, H = h * sc;
        const x0 = cx - W / 2, x1 = cx + W / 2, yTop = cy - H / 2, yBot = cy + H / 2;
        mk('rect', { x: x0, y: yTop, width: W, height: H, fill: accent, 'fill-opacity': '0.08', stroke: 'none' }, 80);
        // body sides
        svg.appendChild(svgElement('line', { x1: x0, y1: yTop, x2: x0, y2: yBot, stroke: accent, 'stroke-width': '2.2' }));
        svg.appendChild(svgElement('line', { x1: x1, y1: yTop, x2: x1, y2: yBot, stroke: accent, 'stroke-width': '2.2' }));
        mk('ellipse', { cx: cx, cy: yTop, rx: W / 2, ry: W * 0.14, fill: accent, 'fill-opacity': '0.18', stroke: accent, 'stroke-width': '2' }, 150);
        mk('path', { d: 'M' + x0 + ' ' + yBot + ' A ' + (W / 2) + ' ' + (W * 0.14) + ' 0 0 0 ' + x1 + ' ' + yBot, fill: 'none', stroke: accent, 'stroke-width': '2' }, 250);
        svg.appendChild(svgElement('line', { x1: cx, y1: yTop, x2: cx + W / 2, y2: yTop, stroke: accent2, 'stroke-width': '1.8', 'class': 'qx-arrow' }));
        ann(cx + W / 4, yTop - 10, 'R = ' + fmt(r, 3), accent2);
        svg.appendChild(svgElement('line', { x1: x1 + 22, y1: yTop, x2: x1 + 22, y2: yBot, stroke: accent2, 'stroke-width': '1.8' }));
        const hAnn = svgText(x1 + 30, cy + 4, 'h = ' + fmt(h, 3), { fill: accent2, size: '12', weight: '600' });
        hAnn.setAttribute('class', 'qx-annotation');
        svg.appendChild(hAnn);
        return;
      }

      if (shape === 'cone') {
        const r = Math.abs(Number(payload.r)) || 1;
        const h = Math.abs(Number(payload.h)) || 1;
        const sc = Math.min(plotW * 0.60 / (2 * r), plotH * 0.68 / h);
        const W = 2 * r * sc, H = h * sc;
        const x0 = cx - W / 2, x1 = cx + W / 2, yTop = cy - H / 2, yBot = cy + H / 2;
        mk('polygon', { points: cx + ',' + yTop + ' ' + x0 + ',' + yBot + ' ' + x1 + ',' + yBot, fill: accent, 'fill-opacity': '0.10', stroke: accent, 'stroke-width': '2.2' }, 100);
        mk('ellipse', { cx: cx, cy: yBot, rx: W / 2, ry: W * 0.14, fill: accent, 'fill-opacity': '0.16', stroke: accent, 'stroke-width': '2' }, 200);
        // slant height
        if (data.slant_height !== undefined) {
          svg.appendChild(svgElement('line', { x1: cx, y1: yTop, x2: x1, y2: yBot, stroke: accent2, 'stroke-width': '1.8', 'stroke-dasharray': '5 4', 'class': 'qx-annotation' }));
          ann((cx + x1) / 2 + 16, (yTop + yBot) / 2, 'l = ' + fmt(data.slant_height, 3), accent2, 'start');
        }
        svg.appendChild(svgElement('line', { x1: cx + W / 2 + 18, y1: yTop, x2: cx + W / 2 + 18, y2: yBot, stroke: accent2, 'stroke-width': '1.8' }));
        const hAnn = svgText(cx + W / 2 + 26, cy + 4, 'h = ' + fmt(h, 3), { fill: accent2, size: '12', weight: '600' });
        svg.appendChild(hAnn);
        svg.appendChild(svgElement('line', { x1: cx, y1: yTop, x2: cx, y2: yBot, stroke: '#8b94b3', 'stroke-width': '1.2', 'stroke-dasharray': '4 4' }));
        ann(cx, yBot + 26, 'R = ' + fmt(r, 3), accent);
        return;
      }

      // box (axonometric)
      const a = Math.abs(Number(payload.a)) || 1;
      const b = Math.abs(Number(payload.b)) || 1;
      const c = Math.abs(Number(payload.c)) || 1;
      const depth = Math.min(a, b, c) * 0.55;
      const sc = Math.min(plotW * 0.62 / (a + depth * 0.7), plotH * 0.62 / (c + depth * 0.5));
      const W = a * sc, Hb = b * sc, D = c * sc, shX = depth * sc * 0.7, shY = depth * sc * 0.45;
      const x0 = cx - W / 2 - shX / 2, y0 = cy - Hb / 2 - shY / 2;
      const P = (x, y, z) => ({ x: x0 + x + z * shX, y: y0 + Hb - y - z * shY });
      const v = {
        A: P(0, 0, 0), B: P(W, 0, 0), C: P(W, Hb, 0), D: P(0, Hb, 0),
        A1: P(0, 0, D), B1: P(W, 0, D), C1: P(W, Hb, D), D1: P(0, Hb, D),
      };
      const faces = [
        [v.A, v.B, v.C, v.D], [v.B, v.B1, v.C1, v.C], [v.D, v.C, v.C1, v.D1], [v.B1, v.A1, v.D1, v.C1],
      ];
      faces.forEach((f, i) => {
        mk('polygon', { points: f.map((pt) => pt.x.toFixed(1) + ',' + pt.y.toFixed(1)).join(' '), fill: accent, 'fill-opacity': i === 3 ? '0.16' : '0.07', stroke: accent, 'stroke-width': '1.6' }, 100 + i * 90);
      });
      const edge = (p1, p2, color, w) => svg.appendChild(svgElement('line', { x1: p1.x, y1: p1.y, x2: p2.x, y2: p2.y, stroke: color || accent, 'stroke-width': w || '1.8' }));
      edge(v.A, v.B); edge(v.B, v.C); edge(v.C, v.D); edge(v.D, v.A);
      edge(v.A, v.A1, accent2); edge(v.B, v.B1, accent2); edge(v.C, v.C1, accent2); edge(v.D, v.D1, accent2);
      edge(v.A1, v.B1); edge(v.B1, v.C1); edge(v.C1, v.D1); edge(v.D1, v.A1);
      if (data.diagonal !== undefined) {
        svg.appendChild(svgElement('line', { x1: v.A.x, y1: v.A.y, x2: v.C1.x, y2: v.C1.y, stroke: '#ff7eb6', 'stroke-width': '2', 'stroke-dasharray': '6 4', 'class': 'qx-annotation' }));
        ann((v.A.x + v.C1.x) / 2, (v.A.y + v.C1.y) / 2 - 10, 'd = ' + fmt(data.diagonal, 3), '#ff7eb6');
      }
      ann(v.B.x - v.A.x > 0 ? (v.A.x + v.B.x) / 2 : cx, v.A.y + 22, 'a = ' + fmt(a, 3), accent);
      ann(v.B.x + 20, (v.B.y + v.C.y) / 2, 'b = ' + fmt(b, 3), accent, 'start');
      ann(v.A1.x - 16, (v.A1.y + v.A.y) / 2, 'c = ' + fmt(c, 3), accent, 'end');
    }


    function drawFitChart(svg, xs, ys, fitted, title) {
      if (!svg) return;
      const _xs = Array.isArray(xs) ? xs : [];
      const _ys = Array.isArray(ys) ? ys : [];
      const _fit = Array.isArray(fitted) ? fitted : [];
      const pairs = _xs.map((x, i) => ({ x: Number(x), yObs: Number(_ys[i]), yFit: Number(_fit[i]) }))
        .filter((d) => Number.isFinite(d.x) && Number.isFinite(d.yFit))
        .sort((a, b) => a.x - b.x);
      if (!pairs.length) { drawEmptyHint(svg); return; }
      const xMin = pairs.length ? pairs[0].x : 0;
      const xMax = pairs.length ? pairs[pairs.length - 1].x : 1;
      const span = (xMax - xMin) || 1;
      const padX = span * 0.06;
      // smooth fitted curve between the extreme observations
      const curve = [];
      for (let i = 0; i <= 80; i++) {
        const x = xMin - padX + (span + 2 * padX) * i / 80;
        const idx = pairs.reduce((best, d, di) => Math.abs(d.x - x) < Math.abs(pairs[best].x - x) ? di : best, 0);
        let y;
        if (pairs.length >= 2) {
          const j = Math.min(pairs.length - 2, Math.max(0, pairs.findIndex((d, k) => k < pairs.length - 1 && x >= d.x && x <= pairs[k + 1].x)));
          const a = pairs[j < 0 ? 0 : j], b = pairs[(j < 0 ? 0 : j) + 1] || a;
          const f = b.x === a.x ? 0 : (x - a.x) / (b.x - a.x);
          y = a.yFit + (b.yFit - a.yFit) * f;
        } else { y = pairs.length ? pairs[0].yFit : 0; }
        if (Number.isFinite(y)) curve.push({ x: x, y: y });
      }
      if (curve.length < 2 && pairs.length) curve.push.apply(curve, pairs.map((d) => ({ x: d.x, y: d.yFit })));
      const markers = pairs.map((d) => ({ x: d.x, y: d.yObs, color: themeColor('--accent-2', '#8b7cff'), label: '(' + fmt(d.x, 2) + '; ' + fmt(d.yObs, 2) + ')' }));
      drawSeries(svg, [{ points: curve, color: themeColor('--accent', '#3de0c8'), label: title || 'fit', dots: true }], {
        markers,
        xLabel: 'x',
        yLabel: 'y',
        title: title || '',
        xMin: xMin - padX, xMax: xMax + padX,
      });
    }

    function binomialPmf(n, k, p) {
      if (k < 0 || k > n) return 0;
      const nn = Number(n), kk = Number(k), pp = Number(p);
      if (!Number.isFinite(nn) || !Number.isFinite(kk) || !Number.isFinite(pp) || pp < 0 || pp > 1) return 0;
      if (pp === 0) return kk === 0 ? 1 : 0;
      if (pp === 1) return kk === nn ? 1 : 0;
      // log-space to avoid Infinity * 0 for large n
      let logC = 0;
      const m = Math.min(kk, nn - kk);
      for (let i = 1; i <= m; i++) logC += Math.log(nn - m + i) - Math.log(i);
      const v = Math.exp(logC + kk * Math.log(pp) + (nn - kk) * Math.log(1 - pp));
      return Number.isFinite(v) ? v : 0;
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
      const items = points.map((pt) => ({ value: pt.y, tick: String(pt.x), label: fmt(pt.y, 3), color: themeColor('--accent', '#3de0c8'), highlight: pt.x === k }));
      const pk = binomialPmf(n, k, p);
      drawBars(svg, items, Math.max(pk, Math.max.apply(null, points.map((pt) => pt.y).concat([0.01]))), {
        xLabel: 'k', yLabel: 'P(X = k)',
        title: 'Bin(' + n + '; ' + fmt(p, 3) + '),  P(X = ' + fmt(k) + ') = ' + fmt(pk, 4),
      });
    }

    function drawNormalChart(svg, x, mu, sigma) {
      if (!svg) return;
      const _mu = Number.isFinite(Number(mu)) ? Number(mu) : 0;
      const _sig = Number(sigma);
      const spread = Number.isFinite(_sig) && Math.abs(_sig) > 1e-9 ? Math.abs(_sig) : 1;
      mu = _mu;
      const points = [];
      for (let step = 0; step <= 120; step += 1) {
        const value = mu - 4 * spread + (8 * spread * step) / 120;
        const z = (value - mu) / spread;
        points.push({ x: value, y: Math.exp(-0.5 * z * z) / (spread * Math.sqrt(2 * Math.PI)) });
      }
      const z = (x - mu) / spread;
      const density = Math.exp(-0.5 * z * z) / (spread * Math.sqrt(2 * Math.PI));
      const peak = 1 / (spread * Math.sqrt(2 * Math.PI));
      drawSeries(svg, [{ points, color: themeColor('--accent', '#3de0c8'), label: 'φ(x)' }], {
        markers: [
          { x: mu, y: peak, color: themeColor('--accent-2', '#8b7cff'), label: 'μ = ' + fmt(mu, 2), guides: true },
          { x: x, y: density, color: themeColor('--accent-3', '#ff7eb6'), label: 'x = ' + fmt(x, 2) + ', φ = ' + fmt(density, 4), guides: true },
          { x: mu - spread, y: Math.exp(-0.5) * peak, color: '#5ef0a0', label: 'μ−σ' },
          { x: mu + spread, y: Math.exp(-0.5) * peak, color: '#5ef0a0', label: 'μ+σ' },
        ],
        xLabel: 'x',
        yLabel: 'φ(x)',
        title: 'N(μ = ' + fmt(mu, 2) + '; σ = ' + fmt(spread, 2) + ')',
        yMin: 0,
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


    function drawGeoGraph(svg, p, a, b, data) {
      if (!svg) return;
      data = data || {};
      clearSvg(svg);
      const size = svgSize(svg);
      const pad = { left: 54, right: 22, top: 36, bottom: 46 };
      const plotW = size.width - pad.left - pad.right;
      const plotH = size.height - pad.top - pad.bottom;
      const nums = (arr) => (arr || []).map((n) => Number(n) || 0);
      const P3 = nums(p), A3 = nums(a), B3 = nums(b);
      const all = P3.concat(A3, B3);
      const maxV = Math.max(3, Math.max.apply(null, all.map(Math.abs).concat([1]))) * 1.3;
      const proj = (pt) => ({ x: pad.left + plotW / 2 + (pt[0] + pt[2] * 0.45) * plotW / (2 * maxV), y: pad.top + plotH / 2 - (pt[1] + pt[2] * 0.35) * plotH / (2 * maxV) });
      const A = proj(A3), B = proj(B3), P = proj(P3);
      const Mpt = [ (A3[0]+B3[0])/2, (A3[1]+B3[1])/2, ((A3[2]||0)+(B3[2]||0))/2 ];
      const M = proj(Mpt);
      const frame = drawAxesFrame(svg, size, pad, -maxV, maxV, -maxV, maxV, { xLabel: 'x', yLabel: 'y', title: 'A, B, P (3D → проекция)' });

      const seg = (p1, p2, color, w, delay, dashed) => {
        const attrs = { x1: p1.x, y1: p1.y, x2: p2.x, y2: p2.y, stroke: color, 'stroke-width': w || '2', 'class': 'qx-arrow' };
        if (dashed) attrs['stroke-dasharray'] = '5 4';
        const line = svgElement('line', attrs);
        line.style.setProperty('--qx-len', String(Math.max(20, Math.hypot(p2.x - p1.x, p2.y - p1.y))));
        if (delay) line.style.animationDelay = delay + 'ms';
        svg.appendChild(line);
      };
      // triangle ABP fill
      svg.appendChild(svgElement('polygon', { points: A.x + ',' + A.y + ' ' + B.x + ',' + B.y + ' ' + P.x + ',' + P.y, fill: '#3de0c8', 'fill-opacity': '0.12', stroke: 'none', 'class': 'qx-shape' }));
      seg(A, B, '#3de0c8', 2.4, 100);
      seg(B, P, '#8b7cff', 2.2, 350);
      seg(P, A, '#ff7eb6', 2.2, 600);
      seg(A, M, '#a9b3cc', 1.4, 800, true);
      seg(P, M, '#ffb347', 1.8, 950, true);

      const dot = (pt, color, label, sub) => {
        drawMarker(svg, pt.x, pt.y, color, label + (sub ? ' ' + sub : ''), 9, -8);
      };
      dot(A, '#3de0c8', 'A', '(' + fmt(A3[0], 1) + '; ' + fmt(A3[1], 1) + '; ' + fmt(A3[2], 1) + ')');
      dot(B, '#8b7cff', 'B', '(' + fmt(B3[0], 1) + '; ' + fmt(B3[1], 1) + '; ' + fmt(B3[2], 1) + ')');
      dot(P, '#ff7eb6', 'P', '(' + fmt(P3[0], 1) + '; ' + fmt(P3[1], 1) + '; ' + fmt(P3[2], 1) + ')');
      dot(M, '#ffb347', 'M');
      const midAB = svgText((A.x + B.x) / 2, (A.y + B.y) / 2 - 10, '|AB| = ' + fmt(data.distance_ab, 3), { anchor: 'middle', fill: '#3de0c8', size: '12', weight: '700' });
      midAB.setAttribute('class', 'qx-annotation');
      svg.appendChild(midAB);
      drawAnnotationBox(svg, pad.left + 8, pad.top + 6, [
        'dist(P, AB) = ' + fmt(data.distance_p_line_ab, 3),
        'S(ABP) = ' + fmt(data.triangle_area_abp, 3),
      ], '#ffb347');
    }

    function drawVectorGraph(svg, u, v, sumVec, diffVec) {
      if (!svg) return;
      clearSvg(svg);
      const size = svgSize(svg);
      const width = size.width;
      const height = size.height;
      const pad = { left: 52, right: 22, top: 34, bottom: 44 };
      const plotW = width - pad.left - pad.right;
      const plotH = height - pad.top - pad.bottom;
      const toNum = (arr) => (arr || []).map((n) => Number(n) || 0);
      const U = toNum(u).slice(0, 3);
      const V = toNum(v).slice(0, 3);
      const is3d = U.length >= 3 || V.length >= 3;
      const ax = (arr, i) => (arr && arr.length > i ? Number(arr[i]) || 0 : 0);
      const ux = ax(U, 0), uy = ax(U, 1), uz = ax(U, 2);
      const vx = ax(V, 0), vy = ax(V, 1), vz = ax(V, 2);
      const sx = ax(toNum(sumVec), 0), sy = ax(toNum(sumVec), 1), sz = ax(toNum(sumVec), 2);
      const dx = ax(toNum(diffVec), 0), dy = ax(toNum(diffVec), 1), dz = ax(toNum(diffVec), 2);
      const pts2d = [];
      const proj = (x, y, z) => {
        if (is3d) return { x: x + z * 0.45, y: y + z * 0.35 };
        return { x: x, y: y };
      };
      [ux, uy, uz, vx, vy, vz, sx, sy, sz, dx, dy, dz].forEach((n) => pts2d.push(Math.abs(n)));
      const maxV = Math.max(2, Math.max.apply(null, pts2d.concat([1])));
      const xMin = -(maxV * 1.25), xMax = maxV * 1.55;
      const yMin = -(maxV * 1.15), yMax = maxV * 1.45;
      const toX = (val) => pad.left + (val - xMin) * plotW / (xMax - xMin);
      const toY = (val) => pad.top + (yMax - val) * plotH / (yMax - yMin);
      const P = (x, y, z) => { const q = proj(x, y, z); return { x: toX(q.x), y: toY(q.y) }; };

      const frame = drawAxesFrame(svg, size, pad, xMin, xMax, yMin, yMax, { xLabel: 'x', yLabel: 'y', title: is3d ? 'u, v (3D → проекция)' : 'u, v' });
      const O = P(0, 0, 0);

      const arrow = (from, toP, color, label, width, delay, dashed) => {
        const lineAttrs = { x1: from.x, y1: from.y, x2: toP.x, y2: toP.y, stroke: color, 'stroke-width': width || '2.8', 'stroke-linecap': 'round', 'class': 'qx-arrow' };
        if (dashed) { lineAttrs['stroke-dasharray'] = '6 4'; lineAttrs['class'] = 'qx-guide-slant'; }
        const line = svgElement('line', lineAttrs);
        svg.appendChild(line);
        const len = Math.hypot(toP.x - from.x, toP.y - from.y);
        line.style.setProperty('--qx-len', String(Math.max(20, len)));
        if (delay) line.style.animationDelay = delay + 'ms';
        const angle = Math.atan2(toP.y - from.y, toP.x - from.x);
        const head = 11;
        const pts = [toP.x + ' ' + toP.y,
          (toP.x - head * Math.cos(angle - Math.PI / 6)) + ' ' + (toP.y - head * Math.sin(angle - Math.PI / 6)),
          (toP.x - head * Math.cos(angle + Math.PI / 6)) + ' ' + (toP.y - head * Math.sin(angle + Math.PI / 6))].join(', ');
        const poly = svgElement('polygon', { points: pts, fill: color, 'class': 'qx-marker' });
        if (delay) poly.style.animationDelay = (delay + 350) + 'ms';
        svg.appendChild(poly);
        if (label) {
          const lx = toP.x + (toP.x >= from.x ? 8 : -8);
          const ly = toP.y + (toP.y >= from.y ? 16 : -8);
          const anchor = toP.x >= from.x ? 'start' : 'end';
          const te = svgText(lx, ly, label, { fill: color, size: '13', weight: '700', anchor: anchor });
          te.setAttribute('class', 'qx-annotation');
          svg.appendChild(te);
        }
      };

      // dashed guides from tips to axes
      const tipU = P(ux, uy, uz), tipV = P(vx, vy, vz);
      guideDash(svg, tipU.x, tipU.y, tipU.x, toY(0), '#3de0c8');
      guideDash(svg, O.x, tipU.y, tipU.x, tipU.y, '#3de0c8');
      guideDash(svg, tipV.x, tipV.y, tipV.x, toY(0), '#8b7cff');
      guideDash(svg, O.x, tipV.y, tipV.x, tipV.y, '#8b7cff');

      // parallelogram for the sum
      const tipS = P(sx, sy, sz);
      const midU = P(ux, uy, uz);
      const midV = P(vx, vy, vz);
      const parAttrs = { d: 'M' + O.x + ' ' + O.y + ' L' + midU.x + ' ' + midU.y + ' L' + tipS.x + ' ' + tipS.y + ' L' + midV.x + ' ' + midV.y + ' Z', fill: '#3de0c8', 'fill-opacity': '0.10', stroke: 'none', 'class': 'qx-shape' };
      svg.appendChild(svgElement('path', parAttrs));

      const cul = themeColor('--accent', '#3de0c8');
      const cvl = themeColor('--accent-2', '#8b7cff');
      const csum = themeColor('--accent-3', '#ff7eb6');
      arrow(O, tipU, cul, 'u (' + fmt(ux, 2) + '; ' + fmt(uy, 2) + (is3d ? '; ' + fmt(uz, 2) : '') + ')', 3, 100);
      arrow(O, tipV, cvl, 'v (' + fmt(vx, 2) + '; ' + fmt(vy, 2) + (is3d ? '; ' + fmt(vz, 2) : '') + ')', 3, 350);
      if (sumVec) arrow(O, tipS, csum, 'u+v', 2.6, 600);
      if (diffVec) {
        arrow(midV, midU, '#5ef0a0', 'u−v', 2.2, 800, true);
      }
      drawMarker(svg, O.x, O.y, '#a9b3cc', 'O', -16, 14);
      drawAnnotationBox(svg, pad.left + 8, pad.top + 6, [
        '|u| = ' + fmt(Math.hypot(ux, uy, uz), 3),
        '|v| = ' + fmt(Math.hypot(vx, vy, vz), 3),
      ], cul);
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
          return '\\operatorname{rank} A = ' + num(data.rank) + '\\\\ \\det A = ' + num(data.determinant) + '\\\\ \\operatorname{tr} A = ' + num(data.trace) + '\\\\ \\kappa(A) = ' + num(data.condition) + '\\\\ \\eta(A) = ' + num(data.nullity);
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
        drawDerivChart($('c-svg'), expr, payload.point, friendlyValue(data.value));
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
        drawIntegralChart($('i-svg'), expr, payload.a, payload.b);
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
        drawLimitChart($('lim-svg'), expr, point, data);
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
      if (data.zeros && data.zeros.length) {
        lines.push(t('graph.zeros', 'Zeros') + ':');
        data.zeros.forEach((v) => lines.push('  x = ' + fmt(v)));
      } else {
        lines.push(t('graph.zeros', 'Zeros') + ': ' + t('graph.none', 'none'));
      }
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
          (analysis.zeros || []).forEach((x) => markers.push({ x, y: 0, color: '#ffb347', label: 'x = ' + fmt(x, 2), guides: true }));
          (analysis.extrema || []).forEach((item) => {
            const isMax = item.kind === 'max';
            markers.push({
              x: item.x,
              y: item.y,
              color: isMax ? themeColor('--accent-3', '#ff7eb6') : '#5ef0a0',
              label: (isMax ? t('graph.max', 'maximum') : t('graph.min', 'minimum')) + ' (' + fmt(item.x, 2) + '; ' + fmt(item.y, 2) + ')',
              guides: true,
            });
          });
          (analysis.zeros || []).forEach((x) => {
            const idx = markers.findIndex((m) => Math.abs(m.x - x) < 1e-9 && Math.abs(m.y) < 1e-9);
            if (idx >= 0) markers[idx].label = 'x = ' + fmt(x, 2);
          });
          const guides = (analysis.asymptotes || []).map((item) => item.kind === 'vertical'
            ? { vertical: true, x: item.x, label: 'x = ' + fmt(item.x, 2) }
            : { vertical: false, y: item.y, label: 'y = ' + fmt(item.y, 2) });
          drawSeries(svg, [{ points: evaluation.points || [], color: themeColor('--accent', '#3de0c8'), label: 'f(x)' }], {
            xMin,
            xMax,
            markers,
            guides,
            xLabel: 'x',
            yLabel: 'f(x)',
            title: 'f(x) = ' + expr,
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
        drawFitChart($('reg-svg'), x, y, data.predictions || [], 'y = ' + fmt(data.slope, 3) + 'x ' + (data.intercept >= 0 ? '+ ' : '− ') + fmt(Math.abs(data.intercept), 3));
        return [
          'y = ' + fmt(data.slope) + 'x ' + (data.intercept >= 0 ? '+ ' : '− ') + fmt(Math.abs(data.intercept)),
          '',
          'R² = ' + fmt(data.r2),
          'MSE = ' + fmt(data.mse),
          'RMSE = ' + fmt(data.rmse),
          '',
          t('result.predictions', 'Predictions') + ':',
          ...(data.predictions || []).map((v, idx) => '  y' + (idx + 1) + ' = ' + fmt(v)),
          t('result.residuals', 'Residuals') + ':',
          ...(data.residuals || []).map((v, idx) => '  e' + (idx + 1) + ' = ' + fmt(v)),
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
        drawFitChart($('rp-svg'), x, y, data.predictions || [], 'y = ' + polynomialText(data.coefficients, 'x', true));
        return [
          'y = ' + polynomialText(data.coefficients, 'x', true),
          '',
          'R² = ' + fmt(data.r2),
          'R² adj. = ' + fmt(data.adjusted_r2),
          'MSE = ' + fmt(data.mse),
          'RMSE = ' + fmt(data.rmse),
          '',
          t('result.coefficients', 'Coefficients') + ' (a₀…aₙ):',
          ...(data.coefficients || []).map((v, idx) => '  a' + idx + ' = ' + fmt(v)),
          t('result.predictions', 'Predictions') + ':',
          ...(data.predictions || []).map((v, idx) => '  y' + (idx + 1) + ' = ' + fmt(v)),
          t('result.residuals', 'Residuals') + ':',
          ...(data.residuals || []).map((v, idx) => '  e' + (idx + 1) + ' = ' + fmt(v)),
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
          data.angle_deg === null || data.angle_deg === undefined
            ? '∠(u, v): ' + t('result.angle_undefined', 'undefined for the zero vector')
            : '∠(u, v) = ' + fmt(data.angle_deg) + '°',
          data.angle_rad === null || data.angle_rad === undefined ? '' : '∠(u, v) = ' + fmt(data.angle_rad) + ' rad',
          t('result.orthogonal', 'Orthogonal') + ': ' + fmt(data.orthogonal),
          t('result.collinear', 'Collinear') + ': ' + fmt(data.collinear),
          'proj_v(u) = ' + fmt(data.proj_u_on_v),
        ];
        if (data.cross !== undefined) lines.push('u × v = ' + fmt(data.cross));
        drawVectorGraph($('vec-svg'), u, v, data.add, data.sub);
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
        drawGeoGraph($('geo-svg'), p, a, b, data);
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
        drawPlanimetry($('pl-svg'), shape, payload, data);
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
        drawStereometry($('st-svg'), shape, payload, data);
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
        drawCombChart($('comb-svg'), n, k, data);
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
        drawStatsChart($('stats-svg'), data, result);
        return [
          'n = ' + fmt(result.n),
          t('result.mean', 'Mean') + ' = ' + fmt(result.mean),
          t('result.median', 'Median') + ' = ' + fmt(result.median),
          t('result.mode', 'Mode') + ' = ' + fmt(result.mode),
          t('result.variance_sample', 'Variance (sample)') + ' = ' + fmt(result.variance_sample),
          t('result.variance_population', 'Variance (population)') + ' = ' + fmt(result.variance_population),
          t('result.std_sample', 'Std (sample)') + ' = ' + fmt(result.std_sample),
          t('result.std_population', 'Std (population)') + ' = ' + fmt(result.std_population),
          'Q1 = ' + fmt(result.q1),
          'Q2 = ' + fmt(result.q2),
          'Q3 = ' + fmt(result.q3),
          'min = ' + fmt(result.min),
          'max = ' + fmt(result.max),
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
        drawBayesChart($('bayes-svg'), prior, data.posterior);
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
        drawSimChart($('sim-svg'), data.frequencies, data.theoretical, data.n, data.p);
        const rows = (data.frequencies || []).map((frequency, index) => [
          index,
          frequency,
          data.theoretical && data.theoretical[index] !== undefined ? data.theoretical[index] : '',
        ]);
        return [
          'n = ' + fmt(data.n),
          'p = ' + fmt(data.p),
          'runs = ' + fmt(data.trials),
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
        drawBisectChart($('bisect-svg'), expr, a, b, data);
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
        drawNewtonChart($('newton-svg'), expr, data, x0);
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
        drawNumIntChart($('numint-svg'), expr, a, b, Math.min(24, n), data);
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
        drawDiffChart($('nd-svg'), expr, x, h, data);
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
        drawInterpChart($('ni-svg'), data.points || [], data.coefficients, xEval, data.value);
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
        const plotPoints = points.length > 600
          ? points.filter((pt, idx) => idx % Math.ceil(points.length / 600) === 0 || idx === points.length - 1)
          : points;
        drawSeries(
          $('ode-svg'),
          [{ points: plotPoints, color: method === 'euler' ? (getComputedStyle(document.documentElement).getPropertyValue('--accent-3').trim() || '#ff7eb6') : (getComputedStyle(document.documentElement).getPropertyValue('--accent').trim() || '#3de0c8'), label: 'y(x)' }],
          { xLabel: 'x', yLabel: 'y', title: 'y(x), ' + methodLabel(method) + (last ? '  y(' + fmt(last.x, 2) + ') ≈ ' + fmt(last.y, 3) : '') }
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
        const out = $('complex-out');
        try {
          const data = await api('/api/advanced/complex', {
            z1: textValue('complex-z1'),
            z2: textValue('complex-z2'),
            op: $('complex-op').value,
          });
          drawComplexChart($('complex-svg'), textValue('complex-z1'), textValue('complex-z2'), $('complex-op').value, friendlyValue(data.result));
          if (out) {
            out.textContent = friendlyValue(data.result);
            if (data.latex && renderMathInto(out, data.latex)) {
              out.dataset.plain = friendlyValue(data.result);
            }
          }
        } catch (error) {
          if (out) out.textContent = t('common.error', 'Error') + ': ' + (error && error.message ? error.message : String(error));
          drawComplexChart($('complex-svg'), textValue('complex-z1'), textValue('complex-z2'), $('complex-op').value, '');
        }
      });
    }

    const ntForm = $('nt-form');
    if (ntForm) {
      ntForm.addEventListener('submit', async (event) => {
        event.preventDefault();
        const out = $('nt-out');
        try {
          const data = await api('/api/advanced/number-theory', {
            n: numberValue('nt-n', 'n'),
            m: textValue('nt-m'),
            op: $('nt-op').value,
          });
          drawNtChart($('nt-svg'), numberValue('nt-n', 'n'), $('nt-op').value, data.result);
          if (out) {
            out.textContent = friendlyValue(data.result);
            if (data.latex && renderMathInto(out, data.latex)) {
              out.dataset.plain = friendlyValue(data.result);
            }
          }
        } catch (error) {
          if (out) out.textContent = t('common.error', 'Error') + ': ' + (error && error.message ? error.message : String(error));
          drawEmptyHint($('nt-svg'), error && error.message ? String(error.message).slice(0, 60) : '');
        }
      });
    }

    const polyForm = $('poly-form');
    if (polyForm) {
      polyForm.addEventListener('submit', async (event) => {
        event.preventDefault();
        const out = $('poly-out');
        try {
          const data = await api('/api/advanced/polynomial', {
            expr: textValue('poly-expr'),
            op: $('poly-op').value,
            xval: textValue('poly-xval'),
          });
          drawPolyChart($('poly-svg'), textValue('poly-expr'));
          if (out) {
            out.textContent = friendlyValue(data.result);
            if (data.latex && renderMathInto(out, data.latex)) {
              out.dataset.plain = friendlyValue(data.result);
            }
          }
        } catch (error) {
          if (out) out.textContent = t('common.error', 'Error') + ': ' + (error && error.message ? error.message : String(error));
          drawEmptyHint($('poly-svg'), error && error.message ? String(error.message).slice(0, 60) : '');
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

