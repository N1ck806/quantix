/* ===== Quantix — matrix grid helper =====
 * A small, null-safe API used by the laboratory. It only manages the
 * visual matrix grid; calculations are handled by laboratory.js.
 */
(function () {
  'use strict';

  const MIN_SIZE = 1;
  const MAX_SIZE = 20;

  function cellMin(cols) {
    if (cols > 16) return 40;
    if (cols > 12) return 46;
    if (cols > 8) return 50;
    return 58;
  }

  function clampSize(value, fallback) {
    const number = parseInt(value, 10);
    if (!Number.isFinite(number)) return fallback;
    return Math.max(MIN_SIZE, Math.min(MAX_SIZE, number));
  }

  function getGrid(container) {
    return container || document.getElementById('m-grid');
  }

  function getSize(container) {
    const grid = getGrid(container);
    const rowsInput = document.getElementById('m-rows');
    const colsInput = document.getElementById('m-cols');
    const firstRow = grid && grid.querySelector('input[data-r="0"]');
    const rows = rowsInput ? clampSize(rowsInput.value, 2) : 2;
    const cols = colsInput ? clampSize(colsInput.value, 2) : 2;
    if (!rowsInput && firstRow) {
      const maxRow = Math.max(...Array.from(grid.querySelectorAll('input')).map((el) => parseInt(el.dataset.r, 10) || 0));
      return { rows: maxRow + 1, cols };
    }
    return { rows, cols };
  }

  function bindKeyboard(grid, rows, cols) {
    grid.dataset.rows = String(rows);
    grid.dataset.cols = String(cols);
    if (grid.dataset.keyboard === '1') return;
    grid.dataset.keyboard = '1';
    grid.addEventListener('keydown', (event) => {
      const input = event.target.closest('input[data-r][data-c]');
      if (!input) return;
      const row = parseInt(input.dataset.r, 10) || 0;
      const col = parseInt(input.dataset.c, 10) || 0;
      const totalRows = parseInt(grid.dataset.rows, 10) || rows;
      const totalCols = parseInt(grid.dataset.cols, 10) || cols;
      let nextRow = row;
      let nextCol = col;
      if (event.key === 'ArrowUp') nextRow = Math.max(0, row - 1);
      else if (event.key === 'ArrowDown' || event.key === 'Enter') nextRow = Math.min(totalRows - 1, row + 1);
      else if (event.key === 'ArrowLeft' && input.selectionStart === 0) nextCol = Math.max(0, col - 1);
      else if (event.key === 'ArrowRight' && input.selectionStart === input.value.length) nextCol = Math.min(totalCols - 1, col + 1);
      else return;
      event.preventDefault();
      const next = grid.querySelector(`input[data-r="${nextRow}"][data-c="${nextCol}"]`);
      if (next) {
        next.focus();
        next.select();
      }
    });
  }

  function buildGrid(rows, cols, container, cellClass) {
    const grid = getGrid(container);
    if (!grid) return;
    const safeRows = clampSize(rows, 2);
    const safeCols = clampSize(cols, 2);
    const className = cellClass || 'matrix-input__cell';

    grid.innerHTML = '';
    grid.style.setProperty('--cell-min', `${cellMin(safeCols)}px`);
    grid.style.gridTemplateColumns = `repeat(${safeCols}, minmax(var(--cell-min), 1fr))`;
    grid.dataset.rows = String(safeRows);
    grid.dataset.cols = String(safeCols);
    grid.dataset.dense = safeCols > 10 || safeRows > 10 ? 'true' : 'false';

    for (let row = 0; row < safeRows; row += 1) {
      for (let col = 0; col < safeCols; col += 1) {
        const input = document.createElement('input');
        input.type = 'text';
        input.inputMode = 'text';
        input.autocomplete = 'off';
        input.className = className;
        input.value = '0';
        input.dataset.r = String(row);
        input.dataset.c = String(col);
        input.setAttribute('aria-label', `A[${row + 1},${col + 1}]`);
        input.addEventListener('focus', () => input.select());
        grid.appendChild(input);
      }
    }
    bindKeyboard(grid, safeRows, safeCols);

    const rowsInput = document.getElementById('m-rows');
    const colsInput = document.getElementById('m-cols');
    if (rowsInput) rowsInput.value = String(safeRows);
    if (colsInput) colsInput.value = String(safeCols);
  }

  function setGrid(matrix, container) {
    // Accept both setGrid(matrix, container) and the legacy
    // setGrid(container, matrix) order used by older callers.
    if (!Array.isArray(matrix) && Array.isArray(container)) {
      const legacyContainer = matrix;
      matrix = container;
      container = legacyContainer;
    }
    const grid = getGrid(container);
    if (!grid || !Array.isArray(matrix) || matrix.length === 0) return;
    const rows = matrix.length;
    const cols = Math.max(...matrix.map((row) => (Array.isArray(row) ? row.length : 1)));
    buildGrid(rows, cols, grid);
    matrix.forEach((row, rowIndex) => {
      const values = Array.isArray(row) ? row : [row];
      values.forEach((value, colIndex) => {
        const input = grid.querySelector(`input[data-r="${rowIndex}"][data-c="${colIndex}"]`);
        if (input) input.value = value == null || value === '' ? '0' : String(value);
      });
    });
  }

  function readGrid(container) {
    const grid = getGrid(container);
    if (!grid) return '';
    const inputs = Array.from(grid.querySelectorAll('input'));
    if (!inputs.length) return '';
    const rows = Math.max(...inputs.map((el) => parseInt(el.dataset.r, 10) || 0)) + 1;
    const cols = Math.max(...inputs.map((el) => parseInt(el.dataset.c, 10) || 0)) + 1;
    const lines = [];
    for (let row = 0; row < rows; row += 1) {
      const values = [];
      for (let col = 0; col < cols; col += 1) {
        const input = grid.querySelector(`input[data-r="${row}"][data-c="${col}"]`);
        const raw = input && input.value != null ? input.value.trim() : '';
        values.push(raw === '' ? '0' : raw);
      }
      lines.push(values.join(' '));
    }
    return lines.join('\n');
  }

  function gridValues(container) {
    return readGrid(container)
      .split('\n')
      .map((line) => line.split(/\s+/).map((value) => Number(value)));
  }

  function clearGrid(container) {
    const grid = getGrid(container);
    if (!grid) return;
    grid.querySelectorAll('input').forEach((input) => {
      input.value = '0';
    });
  }

  function ensureGrid(container) {
    const grid = getGrid(container);
    if (!grid) return;
    if (!grid.querySelector('input')) {
      const rowsInput = document.getElementById('m-rows');
      const colsInput = document.getElementById('m-cols');
      buildGrid(
        rowsInput ? rowsInput.value : 2,
        colsInput ? colsInput.value : 2,
        grid
      );
    }
  }

  window.QxMatrix = {
    buildGrid,
    setGrid,
    readGrid,
    gridValues,
    clearGrid,
    ensureGrid,
    getSize,
  };

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', () => ensureGrid());
  } else {
    ensureGrid();
  }
})();
