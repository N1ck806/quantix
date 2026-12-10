/* Quantix · учебный путь: ввод визуальных ответов, предпросмотр и графики. */
(function () {
  "use strict";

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
          // для матрицы двигаемся по строкам, используя data-r / data-c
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

  function init() {
    var forms = document.querySelectorAll("form[data-task-form]");
    Array.prototype.forEach.call(forms, function (form) {
      bindGridNavigation(form);
      bindPreview(form);
    });
    updateGraphs(document);
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
