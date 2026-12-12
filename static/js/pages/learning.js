/* Quantix · обучение: визуальные ответы, предпросмотр, графики,
   reveal-анимации, spotlight/tilt, счётчики и тоггл рельса. */
(function () {
  "use strict";

  var motionOK = !window.matchMedia("(prefers-reduced-motion: reduce)").matches
    && document.documentElement.getAttribute("data-animations-off") !== "1";

  function allCells(root) {
    return Array.prototype.slice.call(root.querySelectorAll(".lw-cell"));
  }

  /* ---------- навигация по сетке: стрелки и Tab ---------- */
  function bindGridNavigation(root) {
    allCells(root).forEach(function (cell) {
      cell.addEventListener("input", function () {
        cell.classList.toggle("is-filled", cell.value.trim() !== "");
        updateGraphs(root);
      });
      cell.addEventListener("keydown", function (event) {
        var key = event.key;
        if (["ArrowRight", "ArrowLeft", "ArrowUp", "ArrowDown", "Enter"].indexOf(key) === -1) {
          return;
        }
        var cells = allCells(root);
        var index = cells.indexOf(cell);
        var step = 1;
        if (key === "ArrowRight" || key === "Enter") step = 1;
        else if (key === "ArrowLeft") step = -1;
        else if (key === "ArrowUp" || key === "ArrowDown") {
          var r = parseInt(cell.dataset.r, 10);
          var c = parseInt(cell.dataset.c, 10);
          if (!isNaN(r) && !isNaN(c)) {
            var cols = 0;
            cells.forEach(function (el) {
              cols = Math.max(cols, parseInt(el.dataset.c, 10) + 1 || 0);
            });
            var target = (key === "ArrowUp" ? r - 1 : r + 1) * cols + c;
            if (target >= 0 && target < cells.length) {
              event.preventDefault();
              cells[target].focus();
              cells[target].select();
            }
          }
          return;
        }
        var next = index + step;
        if (next >= 0 && next < cells.length) {
          event.preventDefault();
          cells[next].focus();
          cells[next].select();
        }
      });
    });
  }

  /* ---------- точки на графике по введённым значениям ---------- */
  function updateGraphs(root) {
    var figures = root.querySelectorAll(".lw-graph");
    Array.prototype.forEach.call(figures, function (figure) {
      var raw = figure.getAttribute("data-graph");
      if (!raw) return;
      var data;
      try { data = JSON.parse(raw); } catch (e) { return; }
      var layer = figure.querySelector("[data-points-layer]");
      if (!layer) return;
      layer.innerHTML = "";
      var cells = allCells(root);
      cells.forEach(function (cell, i) {
        if (cell.dataset.graphRow === undefined) return;
        var value = parseFloat(String(cell.value).replace(",", "."));
        if (isNaN(value)) return;
        var x = parseFloat(cell.dataset.x);
        if (isNaN(x)) return;
        var svg = figure.querySelector("svg");
        var width = data.w || 420;
        var height = data.h || 240;
        var px = (x - data.xmin) / (data.xmax - data.xmin) * (width - 24) + 12;
        var py = height - 18 - (value - data.ymin) / (data.ymax - data.ymin) * (height - 36);
        if (!svg) return;
        var dot = document.createElementNS("http://www.w3.org/2000/svg", "circle");
        dot.setAttribute("cx", px.toFixed(1));
        dot.setAttribute("cy", py.toFixed(1));
        dot.setAttribute("r", "4");
        layer.appendChild(dot);
      });
    });
  }

  /* ---------- предпросмотр отправляемого ответа ---------- */
  function buildPreview(form) {
    var holder = form.querySelector("[data-answer-kind]");
    var body = form.querySelector("[data-preview-body]");
    var note = form.querySelector("[data-preview-note]");
    if (!holder || !body) return;
    body.innerHTML = "";
    var kind = holder.dataset.answerKind;
    var filled = 0;
    var total = 0;

    if (kind === "matrix") {
      var cells = allCells(holder);
      var rows = 0;
      var cols = 0;
      cells.forEach(function (cell) {
        rows = Math.max(rows, parseInt(cell.dataset.r, 10) + 1);
        cols = Math.max(cols, parseInt(cell.dataset.c, 10) + 1);
      });
      var table = document.createElement("table");
      table.className = "lw-grid";
      table.style.setProperty("--cols", cols);
      var tbody = document.createElement("tbody");
      for (var r = 0; r < rows; r++) {
        var tr = document.createElement("tr");
        for (var c = 0; c < cols; c++) {
          var td = document.createElement("td");
          var input = holder.querySelector('[data-r="' + r + '"][data-c="' + c + '"]');
          var value = input ? input.value.trim() : "";
          td.textContent = value || "—";
          td.className = "lw-matrix__cell";
          total += 1;
          if (value) filled += 1;
          tr.appendChild(td);
        }
        tbody.appendChild(tr);
      }
      table.appendChild(tbody);
      body.appendChild(table);
    } else if (kind === "table" || kind === "graph") {
      var rowsEls = holder.querySelectorAll("tbody tr");
      var tbl = document.createElement("table");
      tbl.className = "lw-table lw-table--readonly";
      var tb = document.createElement("tbody");
      Array.prototype.forEach.call(rowsEls, function (row) {
        var label = row.querySelector("th");
        var input = row.querySelector("input");
        var tr = document.createElement("tr");
        var th = document.createElement("th");
        th.textContent = label ? label.textContent : "";
        var td = document.createElement("td");
        var value = input ? input.value.trim() : "";
        td.textContent = value || "—";
        total += 1;
        if (value) filled += 1;
        tr.appendChild(th);
        tr.appendChild(td);
        tb.appendChild(tr);
      });
      tbl.appendChild(tb);
      body.appendChild(tbl);
    } else {
      var field = holder.querySelector("input, select, textarea");
      var box = document.createElement("div");
      box.className = "lw-display__number";
      var val = "";
      if (field) {
        if (field.type === "radio") {
          var checked = holder.querySelector("input:checked");
          val = checked ? checked.value : "";
        } else {
          val = field.value.trim();
        }
      }
      box.textContent = val || "—";
      body.appendChild(box);
      total = 1;
      filled = val ? 1 : 0;
    }

    if (note) {
      note.textContent = filled === total
        ? "Заполнено " + filled + " из " + total + " — можно сдавать."
        : "Заполнено " + filled + " из " + total + " — пустые ячейки будут отправлены как ошибка.";
    }
  }

  function bindPreview(form) {
    var toggle = form.querySelector("[data-preview-toggle]");
    var box = form.querySelector("[data-preview]");
    if (!toggle || !box) return;
    toggle.addEventListener("click", function () {
      var willShow = box.hasAttribute("hidden");
      if (willShow) {
        buildPreview(form);
        box.removeAttribute("hidden");
        toggle.textContent = "Скрыть проверку";
      } else {
        box.setAttribute("hidden", "");
        toggle.textContent = "Проверить заполнение";
      }
    });
    form.addEventListener("submit", function () {
      form.setAttribute("aria-busy", "true");
      var submit = form.querySelector('button[type="submit"]');
      if (submit) {
        submit.disabled = true;
        submit.textContent = "Проверяем…";
      }
    });
  }

  /* ---------- rail: тоггл глав quicknav-дерева ---------- */
  function bindRailToggle() {
    document.querySelectorAll(".nav-chapter[data-toggle]").forEach(function (btn) {
      btn.addEventListener("click", function () {
        var panel = document.getElementById(btn.getAttribute("data-toggle"));
        if (!panel) return;
        var willOpen = !panel.classList.contains("open");
        panel.classList.toggle("open", willOpen);
        btn.classList.toggle("active", willOpen);
        btn.setAttribute("aria-expanded", willOpen ? "true" : "false");
      });
      btn.setAttribute("aria-expanded", btn.classList.contains("active") ? "true" : "false");
    });
  }

  /* ---------- reveal: секции, панели, карточки и бары ---------- */
  var REVEAL_SELECTORS = [
    ".lh-hero", ".lh-stats", ".lh-section", ".lh-cta",
    ".lpath__hero", ".lpath__daily", ".lpath__how",
    ".lt-hero", ".lt-sec", ".lt-page",
    ".lm-hero", ".lm-toolbar", ".lm-grid", ".lm-empty", ".lm-detail", ".lm-comments", ".lm-form", ".lm-own",
    ".ltopic__hero", ".ltopic__body", ".ltask__grid",
    ".ldaily__hero", ".ldaily__stats",
    ".rs-hero", ".rs-card", ".rs-empty",
    ".lpanel", ".lhow", ".ltopic-card", ".lh-stat", ".lh-module", ".ra-card",
    ".rl-table-wrap", ".feature-card", ".lresult",
    ".learning-rail__daily", ".lh-certificate"
  ];

  function markReveals() {
    var seen = new Set();
    REVEAL_SELECTORS.forEach(function (sel) {
      document.querySelectorAll(sel).forEach(function (el) {
        if (seen.has(el)) return;
        seen.add(el);
        if (el.classList.contains("reveal-on-scroll") || el.classList.contains("lrn-reveal")) return;
        if (!motionOK) return;
        // элементы со своей анимацией входа (.lh-anim) не трогаем: она сама
        // ведёт opacity/transform, reveal-конфликт только прячет блоки
        if (el.classList.contains("lh-anim")) return;
        el.classList.add("lrn-reveal");
        var siblings = el.parentElement ? el.parentElement.children : [];
        var idx = 0;
        for (var i = 0; i < siblings.length; i++) {
          if (siblings[i] === el) { idx = i; break; }
        }
        el.style.setProperty("--i", Math.min(idx, 8));
      });
    });
    // карточки внутри сеток тоже получают каскад — по позиции внутри родителя
    document.querySelectorAll(".lpath__grid > *, .lt-grid > *, .lm-grid > *, .lh-mats > *, .lh-modules > *, .lpath__how-grid > *").forEach(function (el) {
      if (!el.classList.contains("lrn-reveal") && !el.classList.contains("reveal-on-scroll") && !el.classList.contains("lh-anim") && motionOK) {
        el.classList.add("lrn-reveal");
        var p = Array.prototype.indexOf.call(el.parentElement.children, el);
        el.style.setProperty("--i", Math.min(p, 8));
      }
    });
  }

  function observeReveals() {
    var targets = document.querySelectorAll(".lrn-reveal:not(.reveal-on-scroll), .reveal-on-scroll");
    if (!("IntersectionObserver" in window) || !motionOK) {
      targets.forEach(function (el) { el.classList.add("is-visible", "is-settled"); });
      return;
    }
    var pending = new Set(targets);
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (entry.isIntersecting) revealEl(entry.target);
      });
    }, { threshold: 0.12, rootMargin: "0px 0px -6% 0px" });
    function revealEl(el) {
      if (!pending.has(el)) return;
      pending.delete(el);
      el.classList.add("is-visible");
      window.setTimeout(function () { el.classList.add("is-settled"); }, 900);
      io.unobserve(el);
    }
    targets.forEach(function (el) { io.observe(el); });
    // страховка: синхронно показать то, что уже во вьюпорте (вкладка могла
    // стартовать скрытой — IO в таком случае молчит до первого скролла)
    function sweep() {
      var vh = window.innerHeight || 0;
      pending.forEach(function (el) {
        var r = el.getBoundingClientRect();
        if (r.bottom > 0 && r.top < vh * 0.94) revealEl(el);
      });
    }
    sweep();
    window.addEventListener("scroll", sweep, { passive: true });
    window.addEventListener("resize", sweep, { passive: true });
  }

  var BAR_SELECTORS = ".lbar, .lh-bar, .ldaily__bar, .learning-rail__daily-bar, .lpath__daily-progress, .lh-attempt__bar";
  function observeBars() {
    var bars = document.querySelectorAll(BAR_SELECTORS);
    if (!motionOK || !("IntersectionObserver" in window)) {
      bars.forEach(function (b) { b.classList.add("is-visible"); });
      return;
    }
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (e) {
        if (e.isIntersecting) { e.target.classList.add("is-visible"); io.unobserve(e.target); }
      });
    }, { threshold: 0.4 });
    bars.forEach(function (b) { io.observe(b); });
    // та же страховка для баров во вьюпорте
    var bvh = window.innerHeight || 0;
    bars.forEach(function (b) {
      var r = b.getBoundingClientRect();
      if (r.bottom > 0 && r.top < bvh) b.classList.add("is-visible");
    });
  }

  /* ---------- spotlight + лёгкий tilt на карточках ---------- */
  var SPOTLIGHT_SELECTORS = ".ltopic-card, .lm-card, .lt-card, .lh-stat, .lh-module, .ra-card, .lhow, .feature-card, .lh-focus__card, .lh-certificate, .lpanel, .lm-detail, .rs-card, .ltopic__hero, .lpath__hero, .lh-hero, .lt-hero, .lm-hero";
  var TILT_SELECTORS = ".ltopic-card, .lm-card, .lt-card, .lh-stat, .lh-module, .ra-card, .lhow, .feature-card, .lh-focus__card";
  var finePointer = window.matchMedia("(hover: hover) and (pointer: fine)").matches;

  function bindSpotlightTilt() {
    if (!motionOK || !finePointer) return;
    document.querySelectorAll(SPOTLIGHT_SELECTORS).forEach(function (card) {
      card.addEventListener("pointermove", function (e) {
        var rect = card.getBoundingClientRect();
        var x = ((e.clientX - rect.left) / rect.width) * 100;
        var y = ((e.clientY - rect.top) / rect.height) * 100;
        card.style.setProperty("--mx", x.toFixed(1) + "%");
        card.style.setProperty("--my", y.toFixed(1) + "%");
      });
    });
    document.querySelectorAll(TILT_SELECTORS).forEach(function (card) {
      card.addEventListener("pointerenter", function () { card.classList.add("lrn-tilting"); });
      card.addEventListener("pointermove", function (e) {
        var rect = card.getBoundingClientRect();
        var px = (e.clientX - rect.left) / rect.width - 0.5;
        var py = (e.clientY - rect.top) / rect.height - 0.5;
        card.style.transform = "perspective(900px) rotateX(" + (-py * 4).toFixed(2) + "deg) rotateY(" + (px * 5).toFixed(2) + "deg) translateY(-2px)";
      });
      card.addEventListener("pointerleave", function () {
        card.classList.remove("lrn-tilting");
        card.style.transform = "";
      });
    });
  }

  /* ---------- счётчики в hero-статах ---------- */
  var easeOut = function (t) { return 1 - Math.pow(1 - t, 3); };
  function animateCount(el) {
    var raw = el.textContent.trim();
    var match = raw.match(/^([^\d]*)([\d][\d\s.,]*)(.*)$/);
    if (!match) return;
    var prefix = match[1], numPart = match[2].replace(/\s/g, ""), suffix = match[3];
    var target = parseFloat(numPart.replace(",", "."));
    if (isNaN(target)) return;
    var dec = (numPart.split(/[.,]/)[1] || "").length;
    var dur = 1100, start = null;
    function frame(ts) {
      if (!start) start = ts;
      var p = Math.min((ts - start) / dur, 1);
      var val = target * easeOut(p);
      el.textContent = prefix + val.toFixed(dec).replace(".", ",") + suffix;
      if (p < 1) requestAnimationFrame(frame);
      else el.textContent = raw;
    }
    requestAnimationFrame(frame);
  }
  function bindCounters() {
    var selectors = ".lh-stat__body strong, .lm-hero__stats strong, .lt-hero__stats dd, .lh-hero__today-value, .ldaily__progress-top strong, .lpath__stats b";
    var els = document.querySelectorAll(selectors);
    if (!motionOK) return;
    var io = ("IntersectionObserver" in window)
      ? new IntersectionObserver(function (entries) {
          entries.forEach(function (e) {
            if (e.isIntersecting) { animateCount(e.target); io.unobserve(e.target); }
          });
        }, { threshold: 0.5 })
      : null;
    els.forEach(function (el) {
      if (io) io.observe(el); else animateCount(el);
    });
  }

  /* ---------- кольцо прогресса: плавная доводка --p ---------- */
  function animateRings() {
    var rings = document.querySelectorAll(".lh-ring, .lpath__ring, .ldaily__ring");
    rings.forEach(function (ring) {
      var p = parseFloat(getComputedStyle(ring).getPropertyValue("--p")) || 0;
      if (!motionOK || p <= 0) return;
      var start = null, dur = 1200;
      function frame(ts) {
        if (!start) start = ts;
        var t = Math.min((ts - start) / dur, 1);
        ring.style.setProperty("--p", (p * easeOut(t)).toFixed(1));
        if (t < 1) requestAnimationFrame(frame);
      }
      requestAnimationFrame(frame);
    });
  }

  function init() {
    var forms = document.querySelectorAll("form[data-task-form]");
    Array.prototype.forEach.call(forms, function (form) {
      bindGridNavigation(form);
      bindPreview(form);
    });
    // заполненные при загрузке ячейки подсвечиваем сразу
    document.querySelectorAll(".lw-cell").forEach(function (cell) {
      cell.classList.toggle("is-filled", cell.value.trim() !== "");
    });
    updateGraphs(document);
    bindRailToggle();
    markReveals();
    observeReveals();
    observeBars();
    bindSpotlightTilt();
    bindCounters();
    animateRings();
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
