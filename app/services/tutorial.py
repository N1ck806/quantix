"""Подробные пошаговые разборы для лаборатории.

Модуль строит локализованные «человеческие» решения для матричных
операций. В отличие от ``step_solver`` здесь важны не только формулы,
но и объяснение каждого шага: что делаем, зачем и как проверить ответ.

Публичная точка входа::

    build_tutorial(operation, matrix, *, b=None, scalar=None, power=None,
                   data=None, lang="ru") -> dict

Результат — JSON-совместимый словарь:

    {
      "title": str,
      "intro": str,
      "steps": [{"title", "text", "formula", "matrix", "note"}],
      "result": {"label", "text", "matrix"},
      "insight": str,
      "notes": [str]
    }

Матрицы передаются как ``{"rows": [[...]], "label": "...", "split": int|None}``.
``split`` — номер столбца, после которого рисуется вертикальная черта
(расширенная матрица [A | b] или [A | I]).
"""
from __future__ import annotations

from typing import Any

import sympy as sp

# =============================================================================
# Локализация и форматирование
# =============================================================================

def T(lang: str, ru: str, en: str, uz: str) -> str:
    """Выбрать строку нужного языка."""
    return {"ru": ru, "en": en, "uz": uz}.get((lang or "ru").lower(), ru)


def _s(value: Any) -> str:
    """Компактное строковое представление числа/выражения."""
    if value is None:
        return "—"
    if isinstance(value, bool):
        return "да" if value else "нет"
    if isinstance(value, dict) and ("re" in value or "im" in value):
        real = value.get("re", 0)
        imag = value.get("im", 0)
        try:
            if abs(float(imag)) < 1e-9:
                return _s(real)
            if abs(float(real)) < 1e-9:
                return f"{_s(imag)}i"
            sign = "+" if float(imag) >= 0 else "−"
            return f"{_s(real)} {sign} {_s(abs(float(imag)))}i"
        except Exception:
            return str(value)
    try:
        if value == int(value):
            return str(int(value)).replace("-", "−")
    except Exception:
        pass
    text = sp.sstr(value)
    return text.replace("-", "−")


def _matrix_rows(matrix: sp.MatrixBase) -> list[list[str]]:
    return [[_s(matrix[i, j]) for j in range(matrix.cols)] for i in range(matrix.rows)]


def _mat(matrix: sp.MatrixBase | None, label: str, split: int | None = None) -> dict | None:
    if matrix is None:
        return None
    return {"rows": _matrix_rows(matrix), "label": label, "split": split}


def _matrix_text(matrix: sp.MatrixBase) -> str:
    rows = _matrix_rows(matrix)
    if not rows:
        return ""
    widths = [0] * len(rows[0])
    for row in rows:
        for index, cell in enumerate(row):
            widths[index] = max(widths[index], len(cell))
    return "\n".join(
        "  ".join(cell.rjust(widths[index]) for index, cell in enumerate(row))
        for row in rows
    )


def _step(
    title: str,
    text: str,
    *,
    formula: str | None = None,
    matrix: dict | None = None,
    note: str | None = None,
) -> dict:
    return {
        "title": title,
        "text": text,
        "formula": formula,
        "matrix": matrix,
        "note": note,
    }


_SUB_DIGITS = {
    "\u2080": "0", "\u2081": "1", "\u2082": "2", "\u2083": "3", "\u2084": "4",
    "\u2085": "5", "\u2086": "6", "\u2087": "7", "\u2088": "8", "\u2089": "9",
}


def _formula_to_latex(formula: str | None) -> str:
    """Best-effort LaTeX for a human formula string (KaTeX input)."""
    if not formula:
        return ""
    text = str(formula)
    text = text.replace("\u2212", "-").replace("\u00b7", "\\cdot ")
    text = text.replace("\u00d7", "\\times ").replace("\u2192", "\\to ")
    text = text.replace("\u221e", "\\infty")
    text = text.replace("λ", "\\lambda ")
    text = text.replace("\u207b", "^{-1}")
    out = []
    i = 0
    while i < len(text):
        ch = text[i]
        if ch in _SUB_DIGITS:
            digs = ""
            while i < len(text) and text[i] in _SUB_DIGITS:
                digs += _SUB_DIGITS[text[i]]
                i += 1
            out.append("_{" + digs + "}")
        else:
            out.append(ch)
            i += 1
    return "".join(out)


def _decorate_tutorial(payload: dict) -> dict:
    """Attach formula_latex / result latex so the page can use KaTeX."""
    if not isinstance(payload, dict):
        return payload
    for step in payload.get("steps") or []:
        if isinstance(step, dict) and step.get("formula") and not step.get("formula_latex"):
            step["formula_latex"] = _formula_to_latex(step["formula"])
    result = payload.get("result")
    if isinstance(result, dict) and result.get("text") and not result.get("latex"):
        result["latex"] = _formula_to_latex(result["text"])
    return payload


def _op_name(lang: str, operation: str) -> str:
    names = {
        "det": T(lang, "Определитель", "Determinant", "Determinant"),
        "rank": T(lang, "Ранг", "Rank", "Rang"),
        "inv": T(lang, "Обратная матрица", "Inverse matrix", "Teskari matritsa"),
        "transpose": T(lang, "Транспонирование", "Transpose", "Transponirlash"),
        "trace": T(lang, "След матрицы", "Matrix trace", "Matritsa izi"),
        "solve": T(lang, "Решение системы", "Solving a system", "Sistemani yechish"),
        "eigen": T(lang, "Собственные значения", "Eigenvalues", "Xos qiymatlar"),
        "charpoly": T(lang, "Характеристический многочлен", "Characteristic polynomial", "Xarakteristik ko‘phad"),
        "adjugate": T(lang, "Присоединённая матрица", "Adjugate matrix", "Qo‘shma matritsa"),
        "lu": T(lang, "LU-разложение", "LU decomposition", "LU yoyilma"),
        "condition": T(lang, "Число обусловленности", "Condition number", "Shartlilik soni"),
        "nullity": T(lang, "Дефект матрицы", "Nullity", "Defekt"),
        "properties": T(lang, "Свойства матрицы", "Matrix properties", "Matritsa xossalari"),
        "power": T(lang, "Степень матрицы", "Matrix power", "Matritsa darajasi"),
        "norm": T(lang, "Норма матрицы", "Matrix norm", "Matritsa normasi"),
        "add": T(lang, "Сложение матриц", "Matrix addition", "Matritsalarni qo‘shish"),
        "sub": T(lang, "Вычитание матриц", "Matrix subtraction", "Matritsalarni ayirish"),
        "mul": T(lang, "Умножение матриц", "Matrix multiplication", "Matritsalarni ko‘paytirish"),
        "scalar": T(lang, "Умножение на скаляр", "Scalar multiplication", "Skalyarga ko‘paytirish"),
    }
    return names.get(operation, operation)


# =============================================================================
# Общие шаги приведения матрицы
# =============================================================================

def _find_pivot(matrix: sp.Matrix, col: int, start_row: int) -> int | None:
    for row in range(start_row, matrix.rows):
        if matrix[row, col] != 0:
            return row
    return None


def _swap_rows(matrix: sp.Matrix, first: int, second: int) -> None:
    if first == second:
        return
    matrix[first, :], matrix[second, :] = matrix[second, :], matrix[first, :]


def _row_ops_to_zero(matrix: sp.Matrix, pivot_row: int, col: int, lang: str) -> list[str]:
    """Обнулить элементы ниже ведущего, вернуть описание операций."""
    ops: list[str] = []
    pivot = matrix[pivot_row, col]
    for row in range(pivot_row + 1, matrix.rows):
        value = matrix[row, col]
        if value == 0:
            continue
        factor = sp.simplify(value / pivot)
        matrix[row, :] = matrix[row, :] - factor * matrix[pivot_row, :]
        ops.append(f"R{row + 1} ← R{row + 1} − ({_s(factor)})·R{pivot_row + 1}")
    return ops


def _rref_steps(
    matrix: sp.Matrix,
    lang: str,
    *,
    max_snapshots: int = 10,
) -> tuple[sp.Matrix, list[dict], list[int]]:
    """Приведение к RREF с человекочитаемыми шагами."""
    m = matrix.copy()
    rows, cols = m.shape
    pivot_row = 0
    pivots: list[int] = []
    steps: list[dict] = []

    for col in range(cols):
        if pivot_row >= rows:
            break
        pivot = _find_pivot(m, col, pivot_row)
        if pivot is None:
            continue

        ops: list[str] = []
        if pivot != pivot_row:
            _swap_rows(m, pivot_row, pivot)
            ops.append(f"R{pivot_row + 1} ↔ R{pivot + 1}")
        pivot_value = m[pivot_row, col]
        if pivot_value != 1:
            m.row_op(pivot_row, lambda value, _j, pv=pivot_value: value / pv)
            ops.append(f"R{pivot_row + 1} ← R{pivot_row + 1} / ({_s(pivot_value)})")

        for row in range(rows):
            if row == pivot_row:
                continue
            value = m[row, col]
            if value == 0:
                continue
            m.row_op(row, lambda v, j, value=value, pivot_row=pivot_row, m=m: v - value * m[pivot_row, j])
            ops.append(f"R{row + 1} ← R{row + 1} − ({_s(value)})·R{pivot_row + 1}")

        pivots.append(col)
        show_matrix = m.rows <= max_snapshots or pivot_row == min(rows, len(pivots)) - 1
        steps.append(
            _step(
                T(
                    lang,
                    f"Шаг {len(steps) + 1}. Ведущий элемент в столбце {col + 1}",
                    f"Step {len(steps) + 1}. Pivot in column {col + 1}",
                    f"{len(steps) + 1}-qadam. {col + 1}-ustundagi yetakchi element",
                ),
                T(
                    lang,
                    "Делаем ведущий элемент единицей и обнуляем остальные элементы этого столбца. "
                    "Так переменная закрепляется за строкой, а остальные уравнения освобождаются от неё.",
                    "Make the pivot equal to one and clear the rest of the column. "
                    "This assigns the variable to one row and removes it from the others.",
                    "Yetakchi elementni birga aylantiramiz va ustunning qolgan elementlarini nolga keltiramiz. "
                    "Shunda o‘zgaruvchi bitta satrga biriktiriladi, qolgan tenglamalardan chiqariladi.",
                ),
                formula="\n".join(ops) if ops else T(lang, "Преобразования не требуются.", "No operations needed.", "O‘zgartirishlar talab qilinmaydi."),
                matrix=_mat(m, "RREF", None) if show_matrix else None,
            )
        )
        pivot_row += 1

    return m, steps, pivots


# =============================================================================
# Определитель
# =============================================================================

def _tutorial_det(matrix: sp.Matrix, data: dict | None, lang: str) -> dict:
    n = matrix.rows
    steps: list[dict] = []
    value = data.get("value") if isinstance(data, dict) else None

    if n > 10 and value is not None:
        return {
            "title": _op_name(lang, "det"),
            "intro": T(
                lang,
                "Определитель — одно число, которое показывает, как матрица меняет площадь или объём. "
                "Для большой матрицы мы показываем стратегию и итог, не выписывая десятки промежуточных матриц.",
                "The determinant is a single number showing how the matrix changes area or volume. "
                "For a large matrix we show the strategy and the result without dozens of intermediate matrices.",
                "Determinant — matritsa yuza yoki hajmni qanday o‘zgartirishini ko‘rsatadigan bitta son. "
                "Katta matritsa uchun o‘nlab oraliq matritsalarni yozmasdan, strategiya va natijani ko‘rsatamiz.",
            ),
            "steps": [
                _step(
                    T(lang, "Шаг 1. Выбираем метод", "Step 1. Choose the method", "1-qadam. Usulni tanlaymiz"),
                    T(
                        lang,
                        f"Матрица имеет размер {n}×{n}. Раскрывать все миноры вручную слишком долго, поэтому используем приведение к треугольному виду.",
                        f"The matrix is {n}×{n}. Expanding every minor by hand is too slow, so we use reduction to triangular form.",
                        f"Matritsa {n}×{n} o‘lchamda. Barcha minorlarni qo‘lda yoyish juda uzoq, shuning uchun uchburchak ko‘rinishga keltiramiz.",
                    ),
                    formula="det(A) = (−1)^s · a₁₁ · a₂₂ · … · aₙₙ",
                    matrix=_mat(matrix, "A"),
                ),
                _step(
                    T(lang, "Шаг 2. Прямой ход Гаусса", "Step 2. Forward elimination", "2-qadam. Gaussning to‘g‘ri yo‘li"),
                    T(
                        lang,
                        "Обнуляем элементы под главной диагональю. Каждая перестановка строк меняет знак, а прибавление кратной строки определитель не меняет.",
                        "Clear the entries below the main diagonal. Each row swap flips the sign, while adding a multiple of a row leaves the determinant unchanged.",
                        "Bosh diagonal ostidagi elementlarni nolga keltiramiz. Har bir satr almashtirish ishorani o‘zgartiradi, satrga karrali qo‘shish esa determinantni o‘zgartirmaydi.",
                    ),
                    formula=T(lang, "Получаем верхнетреугольную матрицу U.", "We obtain an upper triangular matrix U.", "Yuqori uchburchak U matritsani olamiz."),
                ),
                _step(
                    T(lang, "Шаг 3. Перемножаем диагональ", "Step 3. Multiply the diagonal", "3-qadam. Diagonalni ko‘paytiramiz"),
                    T(
                        lang,
                        "Определитель треугольной матрицы равен произведению диагональных элементов с учётом знака перестановок. Это и есть ответ.",
                        "The determinant of a triangular matrix is the product of its diagonal entries, with the sign from row swaps. That is the answer.",
                        "Uchburchak matritsa determinanti diagonal elementlar ko‘paytmasiga, satr almashtirishlar ishorasini hisobga olgan holda teng. Bu javob.",
                    ),
                    formula=f"det(A) = {_s(value)}",
                ),
            ],
            "result": {"label": "det A", "text": f"det(A) = {_s(value)}", "matrix": None},
            "insight": T(
                lang,
                f"Проверка: det(A) ≠ 0 означает, что строки независимы и обратная матрица существует. "
                f"Для матрицы {n}×{n} удобнее численные методы, но точная арифметика SymPy сохраняет дроби.",
                f"Check: det(A) ≠ 0 means the rows are independent and the inverse exists. "
                f"For an {n}×{n} matrix numerical methods are convenient, but SymPy keeps exact fractions.",
                f"Tekshirish: det(A) ≠ 0 satrlar erkli ekanini va teskari matritsa mavjudligini bildiradi. "
                f"{n}×{n} matritsa uchun raqamli usullar qulay, ammo SymPy aniq kasrlarni saqlaydi.",
            ),
            "notes": [],
        }

    if n == 1:
        value = matrix[0, 0]
        steps.append(
            _step(
                T(lang, "Шаг 1. Матрица 1×1", "Step 1. A 1×1 matrix", "1-qadam. 1×1 matritsa"),
                T(
                    lang,
                    "У матрицы 1×1 определитель равен единственному элементу.",
                    "For a 1×1 matrix the determinant is its only entry.",
                    "1×1 matritsada determinant yagona elementga teng.",
                ),
                formula=f"det(A) = a₁₁ = {_s(value)}",
            )
        )
    elif n == 2:
        a, b = matrix[0, 0], matrix[0, 1]
        c, d = matrix[1, 0], matrix[1, 1]
        value = sp.simplify(a * d - b * c)
        steps.extend(
            [
                _step(
                    T(lang, "Шаг 1. Формула для 2×2", "Step 1. The 2×2 formula", "1-qadam. 2×2 formula"),
                    T(
                        lang,
                        "Определитель матрицы 2×2 считается по формуле «произведение главной диагонали минус произведение побочной».",
                        "The determinant of a 2×2 matrix is the main diagonal product minus the other diagonal product.",
                        "2×2 matritsa determinanti bosh diagonal ko‘paytmasidan yon diagonal ko‘paytmasini ayirish orqali topiladi.",
                    ),
                    formula="det [[a, b], [c, d]] = ad − bc",
                ),
                _step(
                    T(lang, "Шаг 2. Подставляем элементы", "Step 2. Substitute the entries", "2-qadam. Elementlarni qo‘yamiz"),
                    T(
                        lang,
                        "Берём числа из матрицы и аккуратно подставляем в формулу.",
                        "Take the numbers from the matrix and substitute them into the formula.",
                        "Matritsadagi sonlarni olib, formulaga ehtiyotkorlik bilan qo‘yamiz.",
                    ),
                    formula=f"det(A) = ({_s(a)})·({_s(d)}) − ({_s(b)})·({_s(c)})",
                ),
                _step(
                    T(lang, "Шаг 3. Считаем", "Step 3. Compute", "3-qadam. Hisoblaymiz"),
                    T(
                        lang,
                        "Выполняем умножение и вычитание. Это и есть определитель.",
                        "Multiply and subtract. The result is the determinant.",
                        "Ko‘paytirish va ayirishni bajaramiz. Natija determinant bo‘ladi.",
                    ),
                    formula=f"det(A) = {_s(value)}",
                ),
            ]
        )
    elif n == 3:
        a, b, c = matrix[0, 0], matrix[0, 1], matrix[0, 2]
        d, e, f = matrix[1, 0], matrix[1, 1], matrix[1, 2]
        g, h, i = matrix[2, 0], matrix[2, 1], matrix[2, 2]
        m11 = sp.simplify(e * i - f * h)
        m12 = sp.simplify(d * i - f * g)
        m13 = sp.simplify(d * h - e * g)
        value = sp.simplify(a * m11 - b * m12 + c * m13)
        steps.extend(
            [
                _step(
                    T(lang, "Шаг 1. Раскладываем по первой строке", "Step 1. Expand along the first row", "1-qadam. Birinchi satr bo‘yicha yoyamiz"),
                    T(
                        lang,
                        "Определитель 3×3 удобно разложить по первой строке: каждый элемент умножается на свой минор и на знак (−1)^(1+j).",
                        "A 3×3 determinant is conveniently expanded along the first row: each entry is multiplied by its minor and the sign (−1)^(1+j).",
                        "3×3 determinantni birinchi satr bo‘yicha yoyish qulay: har bir element o‘z minoriga va (−1)^(1+j) ishorasiga ko‘paytiriladi.",
                    ),
                    formula="det(A) = a₁₁·M₁₁ − a₁₂·M₁₂ + a₁₃·M₁₃",
                ),
                _step(
                    T(lang, "Шаг 2. Находим миноры", "Step 2. Find the minors", "2-qadam. Minorlarni topamiz"),
                    T(
                        lang,
                        "Минор — определитель матрицы 2×2, которая остаётся после вычёркивания первой строки и нужного столбца.",
                        "A minor is the determinant of the 2×2 matrix left after deleting the first row and the chosen column.",
                        "Minor — birinchi satr va kerakli ustunni o‘chirgandan keyin qolgan 2×2 matritsa determinanti.",
                    ),
                    formula=(
                        f"M₁₁ = det [[{_s(e)}, {_s(f)}], [{_s(h)}, {_s(i)}]] = {_s(m11)}\n"
                        f"M₁₂ = det [[{_s(d)}, {_s(f)}], [{_s(g)}, {_s(i)}]] = {_s(m12)}\n"
                        f"M₁₃ = det [[{_s(d)}, {_s(e)}], [{_s(g)}, {_s(h)}]] = {_s(m13)}"
                    ),
                ),
                _step(
                    T(lang, "Шаг 3. Подставляем и считаем", "Step 3. Substitute and compute", "3-qadam. Qo‘yamiz va hisoblaymiz"),
                    T(
                        lang,
                        "Подставляем элементы первой строки и найденные миноры. Следим за знаками: второй член берётся со знаком минус.",
                        "Substitute the first-row entries and the minors. Watch the signs: the second term is negative.",
                        "Birinchi satr elementlari va topilgan minorlarni qo‘yamiz. Ishorlarni kuzatamiz: ikkinchi had manfiy.",
                    ),
                    formula=(
                        f"det(A) = ({_s(a)})·({_s(m11)}) − ({_s(b)})·({_s(m12)}) "
                        f"+ ({_s(c)})·({_s(m13)}) = {_s(value)}"
                    ),
                ),
            ]
        )
    else:
        a = matrix.copy()
        sign = 1
        steps.append(
            _step(
                T(lang, "Шаг 1. Приводим к треугольному виду", "Step 1. Reduce to triangular form", "1-qadam. Uchburchak ko‘rinishga keltiramiz"),
                T(
                    lang,
                    "Для матрицы больше 3×3 раскрывать все миноры долго. Используем метод Гаусса: обнуляем элементы под диагональю. "
                    "Определитель треугольной матрицы равен произведению диагональных элементов, а перестановка строк меняет знак.",
                    "For matrices larger than 3×3 expanding all minors is slow. Use Gaussian elimination: clear entries below the diagonal. "
                    "The determinant of a triangular matrix is the product of its diagonal, and swapping rows changes the sign.",
                    "3×3 dan katta matritsalar uchun barcha minorlarni yoyish uzoq. Gauss usulidan foydalanamiz: diagonal ostidagi elementlarni nolga keltiramiz. "
                    "Uchburchak matritsa determinanti diagonal elementlar ko‘paytmasiga teng, satrlarni almashtirish ishorani o‘zgartiradi.",
                ),
                formula="det(A) = (−1)^s · a₁₁ · a₂₂ · … · aₙₙ",
            )
        )

        zero_column = False
        for k in range(n - 1):
            pivot = _find_pivot(a, k, k)
            if pivot is None:
                zero_column = True
                break
            ops: list[str] = []
            if pivot != k:
                _swap_rows(a, k, pivot)
                sign *= -1
                ops.append(f"R{k + 1} ↔ R{pivot + 1}  (знак × −1)")
            ops.extend(_row_ops_to_zero(a, k, k, lang))
            show_matrix = n <= 10 or k == n - 2
            steps.append(
                _step(
                    T(
                        lang,
                        f"Шаг {len(steps) + 1}. Столбец {k + 1}",
                        f"Step {len(steps) + 1}. Column {k + 1}",
                        f"{len(steps) + 1}-qadam. {k + 1}-ustun",
                    ),
                    T(
                        lang,
                        f"Берём элемент a({k + 1},{k + 1}) как ведущий и обнуляем всё, что ниже него. "
                        "Если ведущий элемент был нулевым, сначала меняем строки местами.",
                        f"Use a({k + 1},{k + 1}) as the pivot and clear everything below it. "
                        "If the pivot was zero, swap rows first.",
                        f"a({k + 1},{k + 1}) elementini yetakchi qilib, uning ostidagi barcha elementlarni nolga keltiramiz. "
                        "Agar yetakchi nol bo‘lsa, avval satrlarni almashtiramiz.",
                    ),
                    formula="\n".join(ops) if ops else T(lang, "Преобразования не требуются.", "No operations needed.", "O‘zgartirishlar talab qilinmaydi."),
                    matrix=_mat(a, T(lang, "Текущая матрица", "Current matrix", "Joriy matritsa")) if show_matrix else None,
                )
            )

        if zero_column:
            value = sp.Integer(0)
            steps.append(
                _step(
                    T(lang, "Столбец обнулился", "A column became zero", "Ustun nolga aylandi"),
                    T(
                        lang,
                        "Под диагональю не осталось ненулевого ведущего элемента. Значит, строки линейно зависимы, и определитель равен нулю.",
                        "No nonzero pivot remains below the diagonal. The rows are linearly dependent, so the determinant is zero.",
                        "Diagonal ostida nolmas yetakchi element qolmadi. Demak, satrlar chiziqli bog‘liq va determinant nolga teng.",
                    ),
                    formula="det(A) = 0",
                )
            )
        else:
            diagonal = [a[i, i] for i in range(n)]
            value = sp.simplify(sign * sp.prod(diagonal))
            steps.append(
                _step(
                    T(lang, "Шаг последний. Перемножаем диагональ", "Final step. Multiply the diagonal", "Oxirgi qadam. Diagonalni ko‘paytiramiz"),
                    T(
                        lang,
                        "Матрица стала треугольной. Перемножаем диагональные элементы и учитываем знак перестановок.",
                        "The matrix is now triangular. Multiply the diagonal entries and include the sign from row swaps.",
                        "Matritsa uchburchak ko‘rinishga keldi. Diagonal elementlarni ko‘paytiramiz va satr almashtirishlar ishorasini hisobga olamiz.",
                    ),
                    formula=(
                        f"det(A) = ({sign:+d}) · "
                        + " · ".join(f"({_s(item)})" for item in diagonal)
                        + f" = {_s(value)}"
                    ),
                    matrix=_mat(a, T(lang, "Треугольная форма", "Triangular form", "Uchburchak ko‘rinish")),
                )
            )

    if value is None:
        try:
            value = matrix.det()
        except Exception:
            value = data.get("value") if isinstance(data, dict) else None

    return {
        "title": _op_name(lang, "det"),
        "intro": T(
            lang,
            "Определитель — одно число, которое показывает, как матрица меняет площадь или объём. "
            "Если det A = 0, матрица «схлопывает» пространство и обратной у неё нет.",
            "The determinant is a single number showing how the matrix changes area or volume. "
            "If det A = 0, the matrix collapses space and has no inverse.",
            "Determinant — matritsa yuza yoki hajmni qanday o‘zgartirishini ko‘rsatadigan bitta son. "
            "Agar det A = 0 bo‘lsa, matritsa fazoni «siqadi» va teskarisi mavjud emas.",
        ),
        "steps": steps,
        "result": {
            "label": "det A",
            "text": f"det(A) = {_s(value)}",
            "matrix": None,
        },
        "insight": T(
            lang,
            "Проверка: определитель не меняется при транспонировании, а det(AB) = det(A)·det(B). "
            "Для треугольной матрицы он равен произведению диагонали — это мы и использовали.",
            "Check: the determinant is unchanged by transposition, and det(AB) = det(A)·det(B). "
            "For a triangular matrix it equals the diagonal product — exactly what we used.",
            "Tekshirish: transponirlashda determinant o‘zgarmaydi va det(AB) = det(A)·det(B). "
            "Uchburchak matritsa uchun u diagonal ko‘paytmasiga teng — biz shundan foydalandik.",
        ),
        "notes": [],
    }


# =============================================================================
# Ранг
# =============================================================================

def _tutorial_rank(matrix: sp.Matrix, data: dict | None, lang: str) -> dict:
    value = data.get("value") if isinstance(data, dict) else None
    if matrix.rows > 10 and value is not None:
        rank_value = int(value)
        return {
            "title": _op_name(lang, "rank"),
            "intro": T(
                lang,
                "Ранг — максимальное число линейно независимых строк или столбцов. "
                "Для большой матрицы показываем идею приведения и итог, не выписывая каждый промежуточный шаг.",
                "Rank is the maximum number of linearly independent rows or columns. "
                "For a large matrix we show the reduction idea and the result without every intermediate step.",
                "Rang — chiziqli erkli satrlar yoki ustunlarning maksimal soni. "
                "Katta matritsa uchun har bir oraliq qadamni yozmasdan, keltirish g‘oyasi va natijani ko‘rsatamiz.",
            ),
            "steps": [
                _step(
                    T(lang, "Шаг 1. Приводим к ступенчатому виду", "Step 1. Reduce to echelon form", "1-qadam. Pog‘onali ko‘rinishga keltiramiz"),
                    T(
                        lang,
                        "Метод Гаусса обнуляет элементы под ведущими. Ненулевые строки полученной формы и есть независимая часть матрицы.",
                        "Gaussian elimination clears entries below the pivots. The nonzero rows of the resulting form are the independent part of the matrix.",
                        "Gauss usuli yetakchilar ostidagi elementlarni nolga keltiradi. Hosil bo‘lgan ko‘rinishning nolmas satrlari matritsaning erkli qismidir.",
                    ),
                    formula="rank(A) = число ненулевых строк",
                    matrix=_mat(matrix, "A"),
                ),
                _step(
                    T(lang, "Шаг 2. Считаем ведущие элементы", "Step 2. Count the pivots", "2-qadam. Yetakchi elementlarni sanaymiz"),
                    T(
                        lang,
                        f"В ступенчатой форме оказалось {rank_value} ведущих элементов. Значит, ранг равен {rank_value}.",
                        f"The echelon form has {rank_value} pivots, so the rank is {rank_value}.",
                        f"Pog‘onali ko‘rinishda {rank_value} ta yetakchi element bor. Demak, rang {rank_value} ga teng.",
                    ),
                    formula=f"rank(A) = {rank_value}",
                ),
            ],
            "result": {"label": "rank A", "text": f"rank(A) = {rank_value}", "matrix": None},
            "insight": T(
                lang,
                f"Проверка по теореме о ранге и дефекте: rank + nullity = {matrix.cols}, поэтому nullity = {matrix.cols - rank_value}.",
                f"Rank–nullity check: rank + nullity = {matrix.cols}, so nullity = {matrix.cols - rank_value}.",
                f"Rang–defekt tekshiruvi: rank + nullity = {matrix.cols}, demak nullity = {matrix.cols - rank_value}.",
            ),
            "notes": [],
        }

    rref, steps, pivots = _rref_steps(matrix, lang)
    rank_value = len(pivots)
    steps.insert(
        0,
        _step(
            T(lang, "Шаг 0. Что такое ранг", "Step 0. What rank means", "0-qadam. Rang nima"),
            T(
                lang,
                "Ранг — максимальное число линейно независимых строк (или столбцов). "
                "Он равен числу ненулевых строк в ступенчатой форме и показывает размерность образа матрицы.",
                "Rank is the maximum number of linearly independent rows (or columns). "
                "It equals the number of nonzero rows in echelon form and is the dimension of the matrix image.",
                "Rang — chiziqli erkli satrlar (yoki ustunlar)ning maksimal soni. "
                "U pog‘onali ko‘rinishdagi nolmas satrlar soniga teng va matritsa obrazining o‘lchamini ko‘rsatadi.",
            ),
            formula="rank(A) = число ведущих элементов",
        ),
    )
    steps.append(
        _step(
            T(lang, "Финальный шаг. Считаем ведущие элементы", "Final step. Count the pivots", "Yakuniy qadam. Yetakchi elementlarni sanaymiz"),
            T(
                lang,
                f"В приведённой форме найдено {rank_value} ведущих элементов. Значит, ранг равен {rank_value}.",
                f"The reduced form has {rank_value} pivots, so the rank is {rank_value}.",
                f"Keltirilgan ko‘rinishda {rank_value} ta yetakchi element topildi. Demak, rang {rank_value} ga teng.",
            ),
            formula=f"rank(A) = {rank_value}",
            matrix=_mat(rref, "RREF"),
        )
    )
    return {
        "title": _op_name(lang, "rank"),
        "intro": T(
            lang,
            "Ранг отвечает на вопрос: сколько независимой информации хранит матрица? "
            "Если ранг меньше числа столбцов, часть переменных можно выразить через остальные.",
            "Rank answers the question: how much independent information does the matrix carry? "
            "If rank is less than the number of columns, some variables can be expressed through the others.",
            "Rang savolga javob beradi: matritsa qancha mustaqil ma’lumot saqlaydi? "
            "Agar rang ustunlar sonidan kichik bo‘lsa, ba’zi o‘zgaruvchilarni boshqalari orqali ifodalash mumkin.",
        ),
        "steps": steps,
        "result": {
            "label": "rank A",
            "text": f"rank(A) = {rank_value}",
            "matrix": None,
        },
        "insight": T(
            lang,
            f"Проверка по теореме о ранге и дефекте: rank + nullity = числу столбцов, то есть {matrix.cols} − {rank_value} = {matrix.cols - rank_value}.",
            f"Rank–nullity check: rank + nullity = number of columns, i.e. {matrix.cols} − {rank_value} = {matrix.cols - rank_value}.",
            f"Rang–defekt tekshiruvi: rank + nullity = ustunlar soni, ya’ni {matrix.cols} − {rank_value} = {matrix.cols - rank_value}.",
        ),
        "notes": [],
    }


# =============================================================================
# Обратная матрица
# =============================================================================

def _tutorial_inverse(matrix: sp.Matrix, data: dict | None, lang: str) -> dict:
    n = matrix.rows
    det_value = sp.simplify(matrix.det())
    if det_value == 0:
        return {
            "title": _op_name(lang, "inv"),
            "intro": T(
                lang,
                "Обратная матрица существует только у невырожденной матрицы, то есть при det A ≠ 0.",
                "An inverse exists only for a nonsingular matrix, that is, when det A ≠ 0.",
                "Teskari matritsa faqat xosmas matritsa uchun, ya’ni det A ≠ 0 bo‘lganda mavjud.",
            ),
            "steps": [
                _step(
                    T(lang, "Шаг 1. Проверяем определитель", "Step 1. Check the determinant", "1-qadam. Determinantni tekshiramiz"),
                    T(
                        lang,
                        "Сначала считаем определитель. Он равен нулю, поэтому обратной матрицы не существует.",
                        "First compute the determinant. It is zero, so the inverse does not exist.",
                        "Avval determinantni hisoblaymiz. U nolga teng, shuning uchun teskari matritsa mavjud emas.",
                    ),
                    formula=f"det(A) = {_s(det_value)}",
                ),
                _step(
                    T(lang, "Шаг 2. Вывод", "Step 2. Conclusion", "2-qadam. Xulosa"),
                    T(
                        lang,
                        "Матрица вырождена: её строки линейно зависимы, и преобразование нельзя обратить.",
                        "The matrix is singular: its rows are linearly dependent, and the transformation cannot be inverted.",
                        "Matritsa xos: satrlari chiziqli bog‘liq va almashtirishni teskarilab bo‘lmaydi.",
                    ),
                    formula="A⁻¹ не существует",
                ),
            ],
            "result": {"label": "A⁻¹", "text": T(lang, "Обратной матрицы нет", "No inverse exists", "Teskari matritsa yo‘q"), "matrix": None},
            "insight": T(
                lang,
                "Если det A = 0, система Ax = b либо не имеет решений, либо имеет бесконечно много решений — единственного решения быть не может.",
                "If det A = 0, the system Ax = b either has no solutions or infinitely many — it cannot have a unique solution.",
                "Agar det A = 0 bo‘lsa, Ax = b sistema yo yechimga ega emas, yo cheksiz ko‘p yechimga ega — yagona yechim bo‘lishi mumkin emas.",
            ),
            "notes": [],
        }

    data_inverse = None
    if isinstance(data, dict) and isinstance(data.get("matrix"), list):
        try:
            data_inverse = sp.Matrix(data["matrix"])
        except Exception:
            data_inverse = None

    if n > 10 and data_inverse is not None:
        return {
            "title": _op_name(lang, "inv"),
            "intro": T(
                lang,
                "Обратная матрица «отменяет» преобразование: A⁻¹·A = A·A⁻¹ = I. "
                "Для большой матрицы показываем метод и готовый результат.",
                "The inverse undoes the transformation: A⁻¹·A = A·A⁻¹ = I. "
                "For a large matrix we show the method and the final result.",
                "Teskari matritsa almashtirishni «bekor qiladi»: A⁻¹·A = A·A⁻¹ = I. "
                "Katta matritsa uchun usul va tayyor natijani ko‘rsatamiz.",
            ),
            "steps": [
                _step(
                    T(lang, "Шаг 1. Проверяем определитель", "Step 1. Check the determinant", "1-qadam. Determinantni tekshiramiz"),
                    T(
                        lang,
                        f"det(A) = {_s(det_value)} ≠ 0, значит обратная матрица существует.",
                        f"det(A) = {_s(det_value)} ≠ 0, so the inverse exists.",
                        f"det(A) = {_s(det_value)} ≠ 0, demak teskari matritsa mavjud.",
                    ),
                    formula=f"det(A) = {_s(det_value)}",
                ),
                _step(
                    T(lang, "Шаг 2. Дописываем единичную матрицу", "Step 2. Append the identity", "2-qadam. Birlik matritsani qo‘shamiz"),
                    T(
                        lang,
                        "Составляем [A | I] и выполняем одинаковые преобразования строк слева и справа. Слева должна получиться I.",
                        "Form [A | I] and apply the same row operations on both sides. The left side must become I.",
                        "[A | I] ni tuzamiz va ikkala tomonda bir xil satr almashtirishlarini bajaramiz. Chap tomonda I hosil bo‘lishi kerak.",
                    ),
                    formula="[A | I]  →  [I | A⁻¹]",
                    matrix=_mat(matrix.row_join(sp.eye(n)), "[A | I]", n),
                ),
                _step(
                    T(lang, "Шаг 3. Записываем результат", "Step 3. Write the result", "3-qadam. Natijani yozamiz"),
                    T(
                        lang,
                        "Правая часть расширенной матрицы — это A⁻¹. Проверьте умножением: A·A⁻¹ = I.",
                        "The right block of the augmented matrix is A⁻¹. Verify by multiplying: A·A⁻¹ = I.",
                        "Kengaytirilgan matritsaning o‘ng bloki A⁻¹ bo‘ladi. Ko‘paytirish bilan tekshiring: A·A⁻¹ = I.",
                    ),
                    formula="A · A⁻¹ = I",
                    matrix=_mat(data_inverse, "A⁻¹"),
                ),
            ],
            "result": {"label": "A⁻¹", "text": "A⁻¹ =", "matrix": _mat(data_inverse, "A⁻¹")},
            "insight": T(
                lang,
                "Проверка: умножьте A на найденную матрицу — должна получиться единичная. "
                "Для больших матриц обратная матрица чувствительна к ошибкам округления.",
                "Check: multiply A by the result — you should get the identity. "
                "For large matrices the inverse is sensitive to rounding errors.",
                "Tekshirish: A ni topilgan matritsaga ko‘paytiring — birlik matritsa chiqishi kerak. "
                "Katta matritsalarda teskari matritsa yaxlitlash xatolariga sezgir.",
            ),
            "notes": [],
        }

    aug = matrix.row_join(sp.eye(n))
    steps = [
        _step(
            T(lang, "Шаг 1. Дописываем единичную матрицу", "Step 1. Append the identity matrix", "1-qadam. Birlik matritsani qo‘shamiz"),
            T(
                lang,
                "Составляем расширенную матрицу [A | I]. Дальше будем делать одинаковые преобразования строк слева и справа. "
                "Когда слева получится I, справа окажется A⁻¹.",
                "Form the augmented matrix [A | I]. Apply the same row operations to both sides. "
                "When the left side becomes I, the right side becomes A⁻¹.",
                "Kengaytirilgan [A | I] matritsani tuzamiz. Keyin ikkala tomonga bir xil satr almashtirishlarini qo‘llaymiz. "
                "Chap tomonda I hosil bo‘lganda, o‘ng tomonda A⁻¹ bo‘ladi.",
            ),
            matrix=_mat(aug, "[A | I]", n),
        )
    ]

    for col in range(n):
        pivot = _find_pivot(aug, col, col)
        if pivot is None:
            continue
        ops: list[str] = []
        if pivot != col:
            _swap_rows(aug, col, pivot)
            ops.append(f"R{col + 1} ↔ R{pivot + 1}")
        pivot_value = aug[col, col]
        if pivot_value != 1:
            aug.row_op(col, lambda value, _j, pv=pivot_value: value / pv)
            ops.append(f"R{col + 1} ← R{col + 1} / ({_s(pivot_value)})")
        for row in range(n):
            if row == col:
                continue
            value = aug[row, col]
            if value == 0:
                continue
            aug.row_op(row, lambda v, j, value=value, col=col, aug=aug: v - value * aug[col, j])
            ops.append(f"R{row + 1} ← R{row + 1} − ({_s(value)})·R{col + 1}")

        show_matrix = n <= 8 or col == n - 1
        steps.append(
            _step(
                T(
                    lang,
                    f"Шаг {len(steps) + 1}. Обрабатываем столбец {col + 1}",
                    f"Step {len(steps) + 1}. Process column {col + 1}",
                    f"{len(steps) + 1}-qadam. {col + 1}-ustunni qayta ishlaymiz",
                ),
                T(
                    lang,
                    "Делаем диагональный элемент единицей и обнуляем остальные элементы столбца — и слева, и справа.",
                    "Make the diagonal entry one and clear the rest of the column — on both sides.",
                    "Diagonal elementni birga aylantiramiz va ustunning qolgan elementlarini nolga keltiramiz — ikkala tomonda ham.",
                ),
                formula="\n".join(ops) if ops else T(lang, "Преобразования не требуются.", "No operations needed.", "O‘zgartirishlar talab qilinmaydi."),
                matrix=_mat(aug, "[A | I]", n) if show_matrix else None,
            )
        )

    inverse = aug[:, n:]
    steps.append(
        _step(
            T(lang, "Финальный шаг. Отделяем правую часть", "Final step. Take the right-hand block", "Yakuniy qadam. O‘ng blokni ajratamiz"),
            T(
                lang,
                "Слева получилась единичная матрица, значит справа — обратная. Проверяем: A·A⁻¹ = I.",
                "The left block is now the identity, so the right block is the inverse. Check: A·A⁻¹ = I.",
                "Chap blok birlik matritsaga aylandi, demak o‘ng blok teskari matritsa. Tekshirish: A·A⁻¹ = I.",
            ),
            formula="A · A⁻¹ = I",
            matrix=_mat(inverse, "A⁻¹"),
        )
    )

    return {
        "title": _op_name(lang, "inv"),
        "intro": T(
            lang,
            "Обратная матрица «отменяет» преобразование: A⁻¹·A = A·A⁻¹ = I. "
            "Она существует только тогда, когда det A ≠ 0.",
            "The inverse undoes the transformation: A⁻¹·A = A·A⁻¹ = I. "
            "It exists only when det A ≠ 0.",
            "Teskari matritsa almashtirishni «bekor qiladi»: A⁻¹·A = A·A⁻¹ = I. "
            "U faqat det A ≠ 0 bo‘lganda mavjud.",
        ),
        "steps": steps,
        "result": {
            "label": "A⁻¹",
            "text": "A⁻¹ =",
            "matrix": _mat(inverse, "A⁻¹"),
        },
        "insight": T(
            lang,
            "Проверка: умножьте A на найденную матрицу — должна получиться единичная. "
            "Если det A = 0, обратной матрицы нет, и система Ax = b не имеет единственного решения.",
            "Check: multiply A by the result — you should get the identity. "
            "If det A = 0, there is no inverse and Ax = b has no unique solution.",
            "Tekshirish: A ni topilgan matritsaga ko‘paytiring — birlik matritsa chiqishi kerak. "
            "Agar det A = 0 bo‘lsa, teskari matritsa yo‘q va Ax = b yagona yechimga ega emas.",
        ),
        "notes": [],
    }


# =============================================================================
# Транспонирование, след, степень
# =============================================================================

def _tutorial_transpose(matrix: sp.Matrix, data: dict | None, lang: str) -> dict:
    result = matrix.T
    steps = [
        _step(
            T(lang, "Шаг 1. Что меняется", "Step 1. What changes", "1-qadam. Nima o‘zgaradi"),
            T(
                lang,
                "При транспонировании строки становятся столбцами, а столбцы — строками. "
                "Элемент a(i,j) переходит на место a(j,i).",
                "Transposing turns rows into columns and columns into rows. "
                "The entry a(i,j) moves to position a(j,i).",
                "Transponirlashda satrlar ustunlarga, ustunlar satrlarga aylanadi. "
                "a(i,j) element a(j,i) o‘rniga o‘tadi.",
            ),
            formula="(Aᵀ)ᵢⱼ = aⱼᵢ",
        ),
        _step(
            T(lang, "Шаг 2. Переносим элементы", "Step 2. Move the entries", "2-qadam. Elementlarni ko‘chiramiz"),
            T(
                lang,
                f"Было {matrix.rows} строк и {matrix.cols} столбцов, станет {matrix.cols} строк и {matrix.rows} столбцов.",
                f"The matrix had {matrix.rows} rows and {matrix.cols} columns; it will have {matrix.cols} rows and {matrix.rows} columns.",
                f"Matritsada {matrix.rows} satr va {matrix.cols} ustun bor edi; endi {matrix.cols} satr va {matrix.rows} ustun bo‘ladi.",
            ),
            matrix=_mat(matrix, "A"),
        ),
        _step(
            T(lang, "Шаг 3. Записываем результат", "Step 3. Write the result", "3-qadam. Natijani yozamiz"),
            T(
                lang,
                "Каждая строка исходной матрицы стала столбцом результата.",
                "Each row of the original matrix became a column of the result.",
                "Asl matritsaning har bir satri natijaning ustuniga aylandi.",
            ),
            matrix=_mat(result, "Aᵀ"),
        ),
    ]
    return {
        "title": _op_name(lang, "transpose"),
        "intro": T(
            lang,
            "Транспонирование — зеркальное отражение матрицы относительно главной диагонали.",
            "Transposition is a mirror reflection of the matrix across its main diagonal.",
            "Transponirlash — matritsani bosh diagonalga nisbatan ko‘zgu kabi aks ettirish.",
        ),
        "steps": steps,
        "result": {"label": "Aᵀ", "text": "Aᵀ =", "matrix": _mat(result, "Aᵀ")},
        "insight": T(
            lang,
            "Полезные свойства: (Aᵀ)ᵀ = A, (A + B)ᵀ = Aᵀ + Bᵀ, (AB)ᵀ = BᵀAᵀ. "
            "Транспонирование часто встречается в методе наименьших квадратов.",
            "Useful properties: (Aᵀ)ᵀ = A, (A + B)ᵀ = Aᵀ + Bᵀ, (AB)ᵀ = BᵀAᵀ. "
            "Transposition is common in least-squares problems.",
            "Foydali xossalar: (Aᵀ)ᵀ = A, (A + B)ᵀ = Aᵀ + Bᵀ, (AB)ᵀ = BᵀAᵀ. "
            "Transponirlash eng kichik kvadratlar usulida ko‘p uchraydi.",
        ),
        "notes": [],
    }


def _tutorial_trace(matrix: sp.Matrix, data: dict | None, lang: str) -> dict:
    diagonal = [matrix[i, i] for i in range(min(matrix.rows, matrix.cols))]
    value = sp.simplify(sum(diagonal)) if diagonal else sp.Integer(0)
    if isinstance(data, dict) and data.get("value") is not None:
        try:
            value = sp.sympify(data["value"])
        except Exception:
            pass
    return {
        "title": _op_name(lang, "trace"),
        "intro": T(
            lang,
            "След — сумма элементов главной диагонали. Он равен сумме собственных значений матрицы.",
            "The trace is the sum of the main-diagonal entries. It equals the sum of the eigenvalues.",
            "Iz — bosh diagonal elementlarining yig‘indisi. U matritsa xos qiymatlarining yig‘indisiga teng.",
        ),
        "steps": [
            _step(
                T(lang, "Шаг 1. Находим диагональ", "Step 1. Find the diagonal", "1-qadam. Diagonalni topamiz"),
                T(
                    lang,
                    "Выписываем элементы, у которых номер строки совпадает с номером столбца.",
                    "List the entries whose row index equals their column index.",
                    "Satr va ustun raqamlari teng bo‘lgan elementlarni yozamiz.",
                ),
                formula=", ".join(f"a{i + 1}{i + 1} = {_s(item)}" for i, item in enumerate(diagonal)),
                matrix=_mat(matrix, "A"),
            ),
            _step(
                T(lang, "Шаг 2. Складываем", "Step 2. Add them", "2-qadam. Qo‘shamiz"),
                T(
                    lang,
                    "След — это просто сумма этих чисел.",
                    "The trace is just the sum of these numbers.",
                    "Iz shu sonlarning yig‘indisidir.",
                ),
                formula=" + ".join(f"({_s(item)})" for item in diagonal) + f" = {_s(value)}",
            ),
        ],
        "result": {"label": "tr A", "text": f"tr(A) = {_s(value)}", "matrix": None},
        "insight": T(
            lang,
            "След не меняется при циклической перестановке множителей: tr(ABC) = tr(BCA). "
            "Вместе с определителем он даёт первые коэффициенты характеристического многочлена.",
            "The trace is invariant under cyclic permutations: tr(ABC) = tr(BCA). "
            "Together with the determinant it gives the first coefficients of the characteristic polynomial.",
            "Iz siklik almashtirishda o‘zgarmaydi: tr(ABC) = tr(BCA). "
            "Determinant bilan birga u xarakteristik ko‘phadning birinchi koeffitsiyentlarini beradi.",
        ),
        "notes": [],
    }


def _tutorial_power(matrix: sp.Matrix, data: dict | None, power: int | None, lang: str) -> dict:
    p = int(power if power is not None else 2)
    result = None
    if isinstance(data, dict) and isinstance(data.get("matrix"), list):
        try:
            result = sp.Matrix(data["matrix"])
        except Exception:
            result = None
    if result is None:
        result = matrix ** p
    return {
        "title": _op_name(lang, "power"),
        "intro": T(
            lang,
            "Степень матрицы — это многократное умножение матрицы на себя. Aⁿ = A·A·…·A (n раз).",
            "A matrix power is repeated multiplication: Aⁿ = A·A·…·A (n times).",
            "Matritsa darajasi — matritsani o‘ziga bir necha marta ko‘paytirish: Aⁿ = A·A·…·A (n marta).",
        ),
        "steps": [
            _step(
                T(lang, "Шаг 1. Понимаем степень", "Step 1. Understand the power", "1-qadam. Darajani tushunamiz"),
                T(
                    lang,
                    f"Нужно умножить матрицу A на себя {p} раз. При этом A⁰ = I, а A¹ = A.",
                    f"Multiply A by itself {p} times. Note that A⁰ = I and A¹ = A.",
                    f"A matritsani {p} marta o‘ziga ko‘paytirish kerak. A⁰ = I, A¹ = A.",
                ),
                formula=f"A^{p} = A · A · … · A",
                matrix=_mat(matrix, "A"),
            ),
            _step(
                T(lang, "Шаг 2. Умножаем последовательно", "Step 2. Multiply step by step", "2-qadam. Ketma-ket ko‘paytiramiz"),
                T(
                    lang,
                    "Умножение матриц не коммутативно, но степень одной и той же матрицы считается однозначно: "
                    "сначала A², затем A³ и так далее.",
                    "Matrix multiplication is not commutative, but powers of the same matrix are unambiguous: "
                    "first A², then A³, and so on.",
                    "Matritsalar ko‘paytmasi kommutativ emas, lekin bir xil matritsaning darajalari aniq: "
                    "avval A², keyin A³ va hokazo.",
                ),
                formula=f"A^{p} = " + _matrix_text(result),
                matrix=_mat(result, f"A^{p}"),
            ),
        ],
        "result": {"label": f"A^{p}", "text": f"A^{p} =", "matrix": _mat(result, f"A^{p}")},
        "insight": T(
            lang,
            "Для диагонализируемой матрицы A = P·D·P⁻¹ степень считается быстро: Aⁿ = P·Dⁿ·P⁻¹.",
            "For a diagonalizable matrix A = P·D·P⁻¹ powers are fast: Aⁿ = P·Dⁿ·P⁻¹.",
            "Diagonallashtiriladigan A = P·D·P⁻¹ matritsa uchun daraja tez hisoblanadi: Aⁿ = P·Dⁿ·P⁻¹.",
        ),
        "notes": [],
    }


# =============================================================================
# Решение СЛАУ
# =============================================================================

def _tutorial_solve(matrix: sp.Matrix, b: sp.Matrix | None, data: dict | None, lang: str) -> dict:
    if b is None:
        raise ValueError("vector b is required")
    n_vars = matrix.cols
    aug = matrix.row_join(b)

    if n_vars > 10 and isinstance(data, dict) and data.get("kind"):
        kind = str(data["kind"])
        rank_a = int(data.get("rank_a") or 0)
        rank_aug = int(data.get("rank_aug") or 0)
        result_lines = [f"{item['variable']} = {item['value']}" for item in data.get("solution", [])]
        result_lines += [f"{item['variable']} = {item['value']}" for item in data.get("parametric", [])]
        if data.get("free_variables"):
            result_lines.append(
                T(lang, "Свободные переменные: ", "Free variables: ", "Erkin o‘zgaruvchilar: ")
                + ", ".join(str(var) for var in data["free_variables"])
            )
        if not result_lines:
            result_lines = [T(lang, "Решений нет", "No solutions", "Yechim yo‘q")] if kind == "none" else [T(lang, "Бесконечно много решений", "Infinitely many solutions", "Cheksiz ko‘p yechim")]
        result_text = "; ".join(result_lines)
        return {
            "title": _op_name(lang, "solve"),
            "intro": T(
                lang,
                "Решаем систему Ax = b. Для большой системы показываем расширенную матрицу, ранги и итоговый вывод.",
                "Solve Ax = b. For a large system we show the augmented matrix, the ranks and the final conclusion.",
                "Ax = b sistemani yechamiz. Katta sistema uchun kengaytirilgan matritsa, ranglar va yakuniy xulosani ko‘rsatamiz.",
            ),
            "steps": [
                _step(
                    T(lang, "Шаг 1. Составляем [A | b]", "Step 1. Form [A | b]", "1-qadam. [A | b] ni tuzamiz"),
                    T(
                        lang,
                        "Коэффициенты при неизвестных образуют A, правая часть — столбец b. Вместе они дают расширенную матрицу.",
                        "The coefficients form A and the right-hand side is column b. Together they give the augmented matrix.",
                        "Koeffitsiyentlar A ni, o‘ng tomon b ustunini beradi. Birgalikda kengaytirilgan matritsa hosil bo‘ladi.",
                    ),
                    matrix=_mat(aug, "[A | b]", n_vars),
                ),
                _step(
                    T(lang, "Шаг 2. Сравниваем ранги", "Step 2. Compare the ranks", "2-qadam. Ranglarni solishtiramiz"),
                    T(
                        lang,
                        "По теореме Кронекера–Капелли система совместна тогда и только тогда, когда ранг A равен рангу [A | b].",
                        "By the Kronecker–Capelli theorem the system is consistent exactly when rank A equals rank [A | b].",
                        "Kroneker–Kapelli teoremasi bo‘yicha sistema faqat rank A = rank [A | b] bo‘lganda birgalikda bo‘ladi.",
                    ),
                    formula=f"rank(A) = {rank_a},  rank([A|b]) = {rank_aug},  n = {n_vars}",
                ),
                _step(
                    T(lang, "Шаг 3. Делаем вывод", "Step 3. Draw the conclusion", "3-qadam. Xulosa qilamiz"),
                    T(
                        lang,
                        "Если ранги не совпадают — решений нет. Если совпадают и равны n — решение единственно. Если меньше n — решений бесконечно много.",
                        "If the ranks differ there is no solution. If they agree and equal n the solution is unique. If they are less than n there are infinitely many solutions.",
                        "Agar ranglar mos kelmasa yechim yo‘q. Agar mos va n ga teng bo‘lsa yechim yagona. Agar n dan kichik bo‘lsa cheksiz ko‘p yechim bor.",
                    ),
                    formula=result_text,
                ),
            ],
            "result": {"label": T(lang, "Решение", "Solution", "Yechim"), "text": result_text, "matrix": None},
            "insight": T(
                lang,
                "Проверка: подставьте найденные значения в исходные уравнения. Для больших систем удобно проверять невязку ‖Ax − b‖.",
                "Check: substitute the values into the original equations. For large systems, verify the residual ‖Ax − b‖.",
                "Tekshirish: topilgan qiymatlarni asl tenglamalarga qo‘ying. Katta sistemalarda ‖Ax − b‖ qoldig‘ini tekshirish qulay.",
            ),
            "notes": result_lines,
        }

    rref, steps, _pivots = _rref_steps(aug, lang, max_snapshots=8)
    rank_a = matrix.rank()
    rank_aug = aug.rank()

    if rank_a != rank_aug:
        kind = "none"
    elif rank_a == n_vars:
        kind = "unique"
    else:
        kind = "infinite"

    result_lines: list[str] = []
    result_matrix = None
    if kind == "unique":
        solution = matrix.LUsolve(b)
        result_lines = [f"x{i + 1} = {_s(solution[i])}" for i in range(n_vars)]
        result_text = "; ".join(result_lines)
    elif kind == "infinite":
        # Используем сервис, который уже умеет аккуратно строить параметрическое решение.
        try:
            from .matrix_solver import solve_system

            solved = solve_system(matrix, b)
            result_lines = [f"{var} = {_s(value)}" for var, value in solved.parametric.items()]
            if not result_lines:
                result_lines = [f"{var} = {_s(value)}" for var, value in solved.solution.items()]
            if solved.free_variables:
                result_lines.append(
                    T(lang, "Свободные переменные: ", "Free variables: ", "Erkin o‘zgaruvchilar: ")
                    + ", ".join(str(var) for var in solved.free_variables)
                )
        except Exception:
            result_lines = [T(lang, "Бесконечно много решений", "Infinitely many solutions", "Cheksiz ko‘p yechim")]
        result_text = "; ".join(result_lines)
    else:
        result_text = T(lang, "Решений нет", "No solutions", "Yechim yo‘q")
        result_lines = [result_text]

    steps.insert(
        0,
        _step(
            T(lang, "Шаг 0. Составляем расширенную матрицу", "Step 0. Form the augmented matrix", "0-qadam. Kengaytirilgan matritsa"),
            T(
                lang,
                "Записываем коэффициенты при неизвестных в матрицу A, а правую часть — в столбец b. "
                "Вместе они образуют [A | b].",
                "Put the coefficients into A and the right-hand side into column b. "
                "Together they form [A | b].",
                "Koeffitsiyentlarni A matritsaga, o‘ng tomonni b ustuniga yozamiz. "
                "Birgalikda [A | b] hosil bo‘ladi.",
            ),
            matrix=_mat(aug, "[A | b]", n_vars),
        )
    )
    steps.append(
        _step(
            T(lang, "Финальный шаг. Анализируем ранги", "Final step. Analyse the ranks", "Yakuniy qadam. Ranglarni tahlil qilamiz"),
            T(
                lang,
                "Сравниваем ранг матрицы коэффициентов и ранг расширенной матрицы. "
                "По теореме Кронекера–Капелли это сразу говорит, сколько решений у системы.",
                "Compare the rank of the coefficient matrix with the rank of the augmented matrix. "
                "By the Kronecker–Capelli theorem this tells us how many solutions exist.",
                "Koeffitsiyent matritsasi rangi va kengaytirilgan matritsa rangini solishtiramiz. "
                "Kroneker–Kapelli teoremasi bo‘yicha bu yechimlar sonini darhol ko‘rsatadi.",
            ),
            formula=(
                f"rank(A) = {rank_a},  rank([A|b]) = {rank_aug},  n = {n_vars}\n"
                + (
                    T(lang, "Ранги совпадают и равны n → единственное решение.", "Ranks agree and equal n → unique solution.", "Ranglar mos va n ga teng → yagona yechim.")
                    if kind == "unique"
                    else T(lang, "Ранги совпадают, но меньше n → бесконечно много решений.", "Ranks agree but are less than n → infinitely many solutions.", "Ranglar mos, lekin n dan kichik → cheksiz ko‘p yechim.")
                    if kind == "infinite"
                    else T(lang, "Ранги не совпадают → система несовместна.", "Ranks differ → the system is inconsistent.", "Ranglar mos emas → sistema birgalikda emas.")
                )
            ),
            matrix=_mat(rref, "RREF([A|b])", n_vars),
        )
    )

    return {
        "title": _op_name(lang, "solve"),
        "intro": T(
            lang,
            "Решаем систему Ax = b. Метод Гаусса последовательно убирает переменные, "
            "пока решение не станет очевидным.",
            "Solve Ax = b. Gaussian elimination removes variables one by one until the solution becomes obvious.",
            "Ax = b sistemani yechamiz. Gauss usuli o‘zgaruvchilarni ketma-ket yo‘q qiladi va yechim oydinlashadi.",
        ),
        "steps": steps,
        "result": {
            "label": T(lang, "Решение", "Solution", "Yechim"),
            "text": result_text,
            "matrix": result_matrix,
        },
        "insight": T(
            lang,
            "Проверка: подставьте найденные x в исходные уравнения — левая часть должна совпасть с правой. "
            "Если система несовместна, в ступенчатой форме появится строка вида 0 = c, где c ≠ 0.",
            "Check: substitute the found x into the original equations — both sides must match. "
            "If the system is inconsistent, the echelon form contains a row 0 = c with c ≠ 0.",
            "Tekshirish: topilgan x ni asl tenglamalarga qo‘ying — chap va o‘ng tomon mos kelishi kerak. "
            "Agar sistema birgalikda bo‘lmasa, pog‘onali ko‘rinishda 0 = c (c ≠ 0) satri paydo bo‘ladi.",
        ),
        "notes": result_lines,
    }


# =============================================================================
# Собственные значения и характеристический многочлен
# =============================================================================

def _poly_text(coefficients: list[Any], variable: str = "λ") -> str:
    terms: list[str] = []
    degree = len(coefficients) - 1
    for index, raw in enumerate(coefficients):
        coefficient = sp.simplify(raw)
        if coefficient == 0:
            continue
        power = degree - index
        body = _s(abs(coefficient))
        if power > 0 and abs(coefficient) == 1:
            body = ""
        if power > 0:
            body += variable + (f"^{power}" if power > 1 else "")
        sign = "−" if coefficient < 0 else "+"
        terms.append((sign, body))
    if not terms:
        return "0"
    text = ("−" if terms[0][0] == "−" else "") + terms[0][1]
    for sign, body in terms[1:]:
        text += f" {sign} {body}"
    return text


def _tutorial_charpoly(matrix: sp.Matrix, data: dict | None, lang: str) -> dict:
    n = matrix.rows
    coefficients = None
    if isinstance(data, dict) and isinstance(data.get("coefficients"), list):
        coefficients = data["coefficients"]
    elif n <= 8:
        try:
            coefficients = list(matrix.charpoly().all_coeffs())
        except Exception:
            coefficients = list((matrix - sp.Symbol("λ") * sp.eye(n)).det().as_poly().all_coeffs())

    if coefficients is None:
        return {
            "title": _op_name(lang, "charpoly"),
            "intro": T(
                lang,
                "Характеристический многочлен p(λ) = det(A − λI). Его корни — собственные значения матрицы A.",
                "The characteristic polynomial p(λ) = det(A − λI). Its roots are the eigenvalues of A.",
                "Xarakteristik ko‘phad p(λ) = det(A − λI). Uning ildizlari A matritsaning xos qiymatlari.",
            ),
            "steps": [
                _step(
                    T(lang, "Шаг 1. Составляем A − λI", "Step 1. Form A − λI", "1-qadam. A − λI ni tuzamiz"),
                    T(
                        lang,
                        "Вычитаем λ из каждого диагонального элемента. Получается матрица, зависящая от λ.",
                        "Subtract λ from every diagonal entry. The result is a matrix depending on λ.",
                        "Har bir diagonal elementdan λ ni ayiramiz. λ ga bog‘liq matritsa hosil bo‘ladi.",
                    ),
                    formula="A − λI",
                ),
                _step(
                    T(lang, "Шаг 2. Почему не раскрываем вручную", "Step 2. Why we do not expand by hand", "2-qadam. Nega qo‘lda ochmaymiz"),
                    T(
                        lang,
                        f"Для матрицы {n}×{n} многочлен имеет степень {n}. Раскрывать такой определитель вручную долго; коэффициенты надёжнее найти численно.",
                        f"For an {n}×{n} matrix the polynomial has degree {n}. Expanding such a determinant by hand is slow; the coefficients are more reliably found numerically.",
                        f"{n}×{n} matritsa uchun ko‘phad {n} darajaga ega. Bunday determinantni qo‘lda ochish uzoq; koeffitsiyentlarni raqamli topish ishonchliroq.",
                    ),
                    formula=T(lang, "Используйте численные методы или разложение по строке.", "Use numerical methods or cofactor expansion.", "Raqamli usullar yoki satr bo‘yicha yoyishdan foydalaning."),
                ),
                _step(
                    T(lang, "Шаг 3. Что делать дальше", "Step 3. What next", "3-qadam. Keyingi qadam"),
                    T(
                        lang,
                        "Корни p(λ) = 0 — собственные значения. Их сумма равна следу, а произведение — определителю.",
                        "The roots of p(λ) = 0 are the eigenvalues. Their sum is the trace and their product is the determinant.",
                        "p(λ) = 0 ildizlari xos qiymatlardir. Ularning yig‘indisi izga, ko‘paytmasi determinantga teng.",
                    ),
                ),
            ],
            "result": {"label": "p(λ)", "text": T(lang, "Многочлен степени ", "Polynomial of degree ", "Darajali ko‘phad ") + str(n), "matrix": None},
            "insight": T(
                lang,
                "Теорема Гамильтона–Кэли: p(A) = 0. Это значит, что матрица удовлетворяет своему характеристическому многочлену.",
                "The Cayley–Hamilton theorem: p(A) = 0. The matrix satisfies its own characteristic polynomial.",
                "Gamilton–Keyli teoremasi: p(A) = 0. Matritsa o‘z xarakteristik ko‘phadini qanoatlantiradi.",
            ),
            "notes": [],
        }

    polynomial = _poly_text(coefficients)
    return {
        "title": _op_name(lang, "charpoly"),
        "intro": T(
            lang,
            "Характеристический многочлен p(λ) = det(A − λI). Его корни — собственные значения матрицы A.",
            "The characteristic polynomial p(λ) = det(A − λI). Its roots are the eigenvalues of A.",
            "Xarakteristik ko‘phad p(λ) = det(A − λI). Uning ildizlari A matritsaning xos qiymatlari.",
        ),
        "steps": [
            _step(
                T(lang, "Шаг 1. Составляем A − λI", "Step 1. Form A − λI", "1-qadam. A − λI ni tuzamiz"),
                T(
                    lang,
                    "Вычитаем λ из каждого диагонального элемента. Получается матрица, зависящая от λ.",
                    "Subtract λ from every diagonal entry. The result is a matrix depending on λ.",
                    "Har bir diagonal elementdan λ ni ayiramiz. λ ga bog‘liq matritsa hosil bo‘ladi.",
                ),
                matrix=_mat(matrix - sp.Symbol("λ") * sp.eye(matrix.rows), "A − λI"),
            ),
            _step(
                T(lang, "Шаг 2. Раскрываем определитель", "Step 2. Expand the determinant", "2-qadam. Determinantni ochamiz"),
                T(
                    lang,
                    "Считаем определитель этой матрицы. Получается многочлен степени n.",
                    "Compute the determinant. The result is a polynomial of degree n.",
                    "Bu matritsaning determinantini hisoblaymiz. n darajali ko‘phad hosil bo‘ladi.",
                ),
                formula=f"p(λ) = det(A − λI) = {polynomial}",
            ),
            _step(
                T(lang, "Шаг 3. Что делать дальше", "Step 3. What next", "3-qadam. Keyingi qadam"),
                T(
                    lang,
                    "Корни p(λ) = 0 — собственные значения. Их сумма равна следу, а произведение — определителю.",
                    "The roots of p(λ) = 0 are the eigenvalues. Their sum is the trace and their product is the determinant.",
                    "p(λ) = 0 ildizlari xos qiymatlardir. Ularning yig‘indisi izga, ko‘paytmasi determinantga teng.",
                ),
                formula=(
                    f"tr(A) = {_s(matrix.trace())},  det(A) = {_s(matrix.det())}"
                    if n <= 8
                    else T(lang, "Сумма корней = tr(A), произведение = det(A).", "Sum of roots = tr(A), product = det(A).", "Ildizlar yig‘indisi = tr(A), ko‘paytmasi = det(A).")
                ),
            ),
        ],
        "result": {"label": "p(λ)", "text": f"p(λ) = {polynomial}", "matrix": None},
        "insight": T(
            lang,
            "Теорема Гамильтона–Кэли: p(A) = 0. Это значит, что матрица удовлетворяет своему характеристическому многочлену.",
            "The Cayley–Hamilton theorem: p(A) = 0. The matrix satisfies its own characteristic polynomial.",
            "Gamilton–Keyli teoremasi: p(A) = 0. Matritsa o‘z xarakteristik ko‘phadini qanoatlantiradi.",
        ),
        "notes": [],
    }


def _tutorial_eigen(matrix: sp.Matrix, data: dict | None, lang: str) -> dict:
    n = matrix.rows
    values: list[Any] = []
    if isinstance(data, dict) and isinstance(data.get("values"), list):
        values = data["values"]
    elif n <= 8:
        try:
            values = list(matrix.eigenvals().keys())
        except Exception:
            values = []
    else:
        values = []

    steps = [
        _step(
            T(lang, "Шаг 1. Характеристическое уравнение", "Step 1. The characteristic equation", "1-qadam. Xarakteristik tenglama"),
            T(
                lang,
                "Собственные значения λ ищутся из уравнения det(A − λI) = 0. "
                "Оно получается, если потребовать, чтобы у системы (A − λI)x = 0 был ненулевой вектор x.",
                "Eigenvalues λ come from det(A − λI) = 0. "
                "This condition ensures that (A − λI)x = 0 has a nonzero vector x.",
                "Xos qiymatlar λ det(A − λI) = 0 tenglamadan topiladi. "
                "Bu shart (A − λI)x = 0 sistemaning nolmas x vektoriga ega bo‘lishini ta’minlaydi.",
            ),
            formula="det(A − λI) = 0",
            matrix=_mat(matrix, "A"),
        )
    ]

    if n <= 6:
        try:
            char_poly = _poly_text(list(matrix.charpoly().all_coeffs()))
            steps.append(
                _step(
                    T(lang, "Шаг 2. Раскрываем определитель", "Step 2. Expand the determinant", "2-qadam. Determinantni ochamiz"),
                    T(
                        lang,
                        "Получаем характеристический многочлен степени n и приравниваем его к нулю.",
                        "We get a characteristic polynomial of degree n and set it to zero.",
                        "n darajali xarakteristik ko‘phadni olamiz va uni nolga tenglashtiramiz.",
                    ),
                    formula=f"{char_poly} = 0",
                )
            )
        except Exception:
            pass
    else:
        steps.append(
            _step(
                T(lang, "Шаг 2. Почему не раскрываем вручную", "Step 2. Why we do not expand by hand", "2-qadam. Nega qo‘lda ochmaymiz"),
                T(
                    lang,
                    f"Для матрицы {n}×{n} характеристический многочлен имеет степень {n}. "
                    "Его корни находят численно — это быстрее и устойчивее, чем раскрывать определитель вручную.",
                    f"For an {n}×{n} matrix the characteristic polynomial has degree {n}. "
                    "Its roots are found numerically — faster and more stable than expanding the determinant by hand.",
                    f"{n}×{n} matritsa uchun xarakteristik ko‘phad {n} darajaga ega. "
                    "Uning ildizlari raqamli topiladi — determinantni qo‘lda ochishdan tezroq va turg‘unroq.",
                ),
            )
        )

    steps.append(
        _step(
            T(lang, "Шаг 3. Находим корни", "Step 3. Find the roots", "3-qadam. Ildizlarni topamiz"),
            T(
                lang,
                "Корни характеристического уравнения — это собственные значения. "
                "Для каждого λ решаем (A − λI)x = 0, чтобы найти собственные векторы.",
                "The roots of the characteristic equation are the eigenvalues. "
                "For each λ solve (A − λI)x = 0 to find eigenvectors.",
                "Xarakteristik tenglama ildizlari xos qiymatlardir. "
                "Har bir λ uchun (A − λI)x = 0 ni yechib, xos vektorlarni topamiz.",
            ),
            formula="λ: " + ", ".join(_s(item) for item in values) if values else "—",
        )
    )

    return {
        "title": _op_name(lang, "eigen"),
        "intro": T(
            lang,
            "Собственные значения показывают, во сколько раз матрица растягивает векторы вдоль особых направлений. "
            "Эти направления называются собственными векторами.",
            "Eigenvalues show how much the matrix stretches vectors along special directions. "
            "Those directions are called eigenvectors.",
            "Xos qiymatlar matritsa vektorlarni maxsus yo‘nalishlar bo‘yicha necha marta cho‘zishini ko‘rsatadi. "
            "Bu yo‘nalishlar xos vektorlar deyiladi.",
        ),
        "steps": steps,
        "result": {
            "label": T(lang, "Собственные значения", "Eigenvalues", "Xos qiymatlar"),
            "text": ", ".join(f"λ{i + 1} = {_s(item)}" for i, item in enumerate(values)) if values else "—",
            "matrix": None,
        },
        "insight": T(
            lang,
            "Проверка: сумма λ равна следу матрицы, произведение — определителю. "
            "У симметричной вещественной матрицы все собственные значения вещественны.",
            "Check: the sum of λ equals the trace, and the product equals the determinant. "
            "A real symmetric matrix has only real eigenvalues.",
            "Tekshirish: λ yig‘indisi izga, ko‘paytmasi determinantga teng. "
            "Haqiqiy simmetrik matritsaning barcha xos qiymatlari haqiqiy bo‘ladi.",
        ),
        "notes": [],
    }


# =============================================================================
# Присоединённая, LU, обусловленность, дефект, свойства, норма
# =============================================================================

def _tutorial_adjugate(matrix: sp.Matrix, data: dict | None, lang: str) -> dict:
    result = None
    if isinstance(data, dict) and isinstance(data.get("matrix"), list):
        try:
            result = sp.Matrix(data["matrix"])
        except Exception:
            result = None
    if result is None and matrix.rows <= 8:
        result = matrix.adjugate()
    if result is None:
        return {
            "title": _op_name(lang, "adjugate"),
            "intro": T(
                lang,
                "Присоединённая матрица связана с обратной: A⁻¹ = adj(A) / det(A).",
                "The adjugate is related to the inverse: A⁻¹ = adj(A) / det(A).",
                "Qo‘shma matritsa teskari matritsa bilan bog‘liq: A⁻¹ = adj(A) / det(A).",
            ),
            "steps": [
                _step(
                    T(lang, "Шаг 1. Алгебраические дополнения", "Step 1. Cofactors", "1-qadam. Algebraik to‘ldiruvchilar"),
                    T(
                        lang,
                        "Для каждого элемента вычёркиваем строку и столбец, считаем определитель остатка и умножаем на (−1)^(i+j).",
                        "For each entry, delete its row and column, compute the determinant of the remainder and multiply by (−1)^(i+j).",
                        "Har bir element uchun satr va ustunni o‘chiramiz, qolgan determinantni hisoblaymiz va (−1)^(i+j) ga ko‘paytiramiz.",
                    ),
                    formula="Cᵢⱼ = (−1)^(i+j) · Mᵢⱼ",
                ),
                _step(
                    T(lang, "Шаг 2. Транспонируем", "Step 2. Transpose", "2-qadam. Transponirlaymiz"),
                    T(
                        lang,
                        f"Для матрицы {matrix.rows}×{matrix.cols} удобнее использовать связь с обратной матрицей: adj(A) = det(A)·A⁻¹.",
                        f"For a {matrix.rows}×{matrix.cols} matrix it is easier to use adj(A) = det(A)·A⁻¹.",
                        f"{matrix.rows}×{matrix.cols} matritsa uchun adj(A) = det(A)·A⁻¹ bog‘lanishidan foydalanish qulay.",
                    ),
                    formula="adj(A) = det(A) · A⁻¹",
                ),
            ],
            "result": {"label": "adj A", "text": T(lang, "Вычислите через det(A)·A⁻¹", "Compute via det(A)·A⁻¹", "det(A)·A⁻¹ orqali hisoblang"), "matrix": None},
            "insight": T(
                lang,
                "Главное тождество: A·adj(A) = adj(A)·A = det(A)·I.",
                "Key identity: A·adj(A) = adj(A)·A = det(A)·I.",
                "Asosiy ayniyat: A·adj(A) = adj(A)·A = det(A)·I.",
            ),
            "notes": [],
        }
    steps = [
        _step(
            T(lang, "Шаг 1. Алгебраические дополнения", "Step 1. Cofactors", "1-qadam. Algebraik to‘ldiruvchilar"),
            T(
                lang,
                "Для каждого элемента a(i,j) вычёркиваем его строку и столбец, считаем определитель оставшейся матрицы и умножаем на (−1)^(i+j).",
                "For each entry a(i,j), delete its row and column, compute the determinant of the remainder and multiply by (−1)^(i+j).",
                "Har bir a(i,j) uchun satr va ustunni o‘chiramiz, qolgan matritsa determinantini hisoblaymiz va (−1)^(i+j) ga ko‘paytiramiz.",
            ),
            formula="Cᵢⱼ = (−1)^(i+j) · Mᵢⱼ",
        ),
        _step(
            T(lang, "Шаг 2. Транспонируем", "Step 2. Transpose", "2-qadam. Transponirlaymiz"),
            T(
                lang,
                "Присоединённая матрица — это транспонированная матрица алгебраических дополнений.",
                "The adjugate is the transpose of the cofactor matrix.",
                "Qo‘shma matritsa algebraik to‘ldiruvchilar matritsasining transponirlanganidir.",
            ),
            formula="adj(A) = C(A)ᵀ",
            matrix=_mat(result, "adj(A)"),
        ),
    ]
    return {
        "title": _op_name(lang, "adjugate"),
        "intro": T(
            lang,
            "Присоединённая матрица связана с обратной: A⁻¹ = adj(A) / det(A).",
            "The adjugate is related to the inverse: A⁻¹ = adj(A) / det(A).",
            "Qo‘shma matritsa teskari matritsa bilan bog‘liq: A⁻¹ = adj(A) / det(A).",
        ),
        "steps": steps,
        "result": {"label": "adj A", "text": "adj(A) =", "matrix": _mat(result, "adj(A)")},
        "insight": T(
            lang,
            "Главное тождество: A·adj(A) = adj(A)·A = det(A)·I. "
            "Если det(A) = 0, это тождество всё равно выполняется, но обратной матрицы нет.",
            "Key identity: A·adj(A) = adj(A)·A = det(A)·I. "
            "If det(A) = 0 the identity still holds, but there is no inverse.",
            "Asosiy ayniyat: A·adj(A) = adj(A)·A = det(A)·I. "
            "Agar det(A) = 0 bo‘lsa, ayniyat bajariladi, lekin teskari matritsa yo‘q.",
        ),
        "notes": [],
    }


def _tutorial_lu(matrix: sp.Matrix, data: dict | None, lang: str) -> dict:
    if isinstance(data, dict) and data.get("L") and data.get("U"):
        try:
            L = sp.Matrix(data["L"])
            U = sp.Matrix(data["U"])
        except Exception:
            L, U = matrix.LUdecomposition()[:2]
    else:
        decomposition = matrix.LUdecomposition()
        L, U = decomposition[0], decomposition[1]

    return {
        "title": _op_name(lang, "lu"),
        "intro": T(
            lang,
            "LU-разложение представляет матрицу как произведение нижней треугольной L и верхней треугольной U. "
            "Это результат метода Гаусса, сохранённый в виде двух матриц.",
            "LU decomposition writes the matrix as a product of a lower triangular L and an upper triangular U. "
            "It is Gaussian elimination stored as two matrices.",
            "LU yoyilma matritsani quyi uchburchak L va yuqori uchburchak U ko‘paytmasi sifatida yozadi. "
            "Bu Gauss usulining ikki matritsa ko‘rinishidagi natijasidir.",
        ),
        "steps": [
            _step(
                T(lang, "Шаг 1. Прямой ход Гаусса", "Step 1. Forward Gaussian elimination", "1-qadam. Gaussning to‘g‘ri yo‘li"),
                T(
                    lang,
                    "Обнуляем элементы ниже диагонали. Множители, на которые умножались строки, запоминаем — из них собирается L.",
                    "Clear entries below the diagonal. Remember the multipliers used for row operations — they form L.",
                    "Diagonal ostidagi elementlarni nolga keltiramiz. Satrlarga qo‘llangan ko‘paytuvchilarni eslab qolamiz — ulardan L tuziladi.",
                ),
                formula="A = L · U",
            ),
            _step(
                T(lang, "Шаг 2. Собираем L и U", "Step 2. Assemble L and U", "2-qadam. L va U ni yig‘amiz"),
                T(
                    lang,
                    "На диагонали L стоят единицы, ниже — множители; U — полученная верхняя треугольная матрица.",
                    "L has ones on the diagonal and multipliers below it; U is the resulting upper triangular matrix.",
                    "L diagonalida birlar, ostida ko‘paytuvchilar; U esa hosil bo‘lgan yuqori uchburchak matritsa.",
                ),
                matrix=_mat(L, "L"),
            ),
            _step(
                T(lang, "Шаг 3. Проверяем", "Step 3. Check", "3-qadam. Tekshiramiz"),
                T(
                    lang,
                    "Перемножьте L и U — должна получиться исходная матрица A.",
                    "Multiply L and U — you should get the original matrix A.",
                    "L va U ni ko‘paytiring — asl A matritsa chiqishi kerak.",
                ),
                matrix=_mat(U, "U"),
            ),
        ],
        "result": {"label": "LU", "text": "L =", "matrix": _mat(L, "L")},
        "insight": T(
            lang,
            "LU удобно для многократного решения систем с одной матрицей A: разложение делается один раз, а затем решаются две треугольные системы.",
            "LU is convenient for solving many systems with the same A: factor once, then solve two triangular systems.",
            "LU bir xil A bilan ko‘p sistemalarni yechishda qulay: bir marta yoyilma qilinadi, keyin ikkita uchburchak sistema yechiladi.",
        ),
        "notes": [],
    }


def _tutorial_condition(matrix: sp.Matrix, data: dict | None, lang: str) -> dict:
    value = data.get("value") if isinstance(data, dict) else None
    if value is None:
        try:
            value = matrix.condition_number()
        except Exception:
            value = None
    return {
        "title": _op_name(lang, "condition"),
        "intro": T(
            lang,
            "Число обусловленности κ(A) показывает, насколько сильно ошибки во входных данных могут вырасти в решении. "
            "Чем больше κ, тем менее устойчива система.",
            "The condition number κ(A) shows how much input errors can grow in the solution. "
            "The larger κ, the less stable the system.",
            "Shartlilik soni κ(A) kirish ma’lumotlaridagi xatolar yechimda qanchalik kuchayishini ko‘rsatadi. "
            "κ qancha katta bo‘lsa, sistema shuncha turg‘un emas.",
        ),
        "steps": [
            _step(
                T(lang, "Шаг 1. Формула", "Step 1. The formula", "1-qadam. Formula"),
                T(
                    lang,
                    "Для обратимой матрицы число обусловленности равно произведению нормы A и нормы A⁻¹.",
                    "For an invertible matrix the condition number is the product of the norm of A and the norm of A⁻¹.",
                    "Teskarilanuvchan matritsa uchun shartlilik soni A normasi va A⁻¹ normasi ko‘paytmasiga teng.",
                ),
                formula="κ(A) = ‖A‖ · ‖A⁻¹‖",
            ),
            _step(
                T(lang, "Шаг 2. Результат", "Step 2. Result", "2-qadam. Natija"),
                T(
                    lang,
                    "Значение κ ≈ 1 соответствует хорошо обусловленной матрице; очень большие значения говорят о близости к вырождению.",
                    "κ ≈ 1 means a well-conditioned matrix; very large values indicate near-singularity.",
                    "κ ≈ 1 yaxshi shartlangan matritsani bildiradi; juda katta qiymatlar xoslikka yaqinlikni ko‘rsatadi.",
                ),
                formula=f"κ(A) = {_s(value)}",
            ),
        ],
        "result": {"label": "κ(A)", "text": f"κ(A) = {_s(value)}", "matrix": None},
        "insight": T(
            lang,
            "Если κ(A) велико, небольшая ошибка в b может сильно изменить x. В таких задачах используют устойчивые методы и проверяют решение.",
            "If κ(A) is large, a small error in b can change x significantly. Use stable methods and verify the solution.",
            "Agar κ(A) katta bo‘lsa, b dagi kichik xato x ni sezilarli o‘zgartirishi mumkin. Turg‘un usullardan foydalaning va yechimni tekshiring.",
        ),
        "notes": [],
    }


def _tutorial_nullity(matrix: sp.Matrix, data: dict | None, lang: str) -> dict:
    rank_value = data.get("rank") if isinstance(data, dict) else None
    if rank_value is None:
        rank_value = matrix.rank()
    rank_value = int(rank_value)
    value = data.get("value") if isinstance(data, dict) else None
    if value is None:
        value = matrix.cols - rank_value
    value = int(value)
    return {
        "title": _op_name(lang, "nullity"),
        "intro": T(
            lang,
            "Дефект (nullity) — размерность ядра матрицы, то есть число свободных переменных в системе Ax = 0.",
            "Nullity is the dimension of the kernel, i.e. the number of free variables in Ax = 0.",
            "Defekt — yadro o‘lchami, ya’ni Ax = 0 sistemasidagi erkin o‘zgaruvchilar soni.",
        ),
        "steps": [
            _step(
                T(lang, "Шаг 1. Считаем ранг", "Step 1. Compute the rank", "1-qadam. Rangni hisoblaymiz"),
                T(
                    lang,
                    "Сначала приводим матрицу к ступенчатому виду и считаем число ведущих элементов.",
                    "First reduce the matrix to echelon form and count the pivots.",
                    "Avval matritsani pog‘onali ko‘rinishga keltiramiz va yetakchi elementlarni sanaymiz.",
                ),
                formula=f"rank(A) = {rank_value}",
            ),
            _step(
                T(lang, "Шаг 2. Теорема о ранге и дефекте", "Step 2. Rank–nullity theorem", "2-qadam. Rang–defekt teoremasi"),
                T(
                    lang,
                    "Число столбцов равно сумме ранга и дефекта. Отсюда сразу получаем дефект.",
                    "The number of columns equals rank plus nullity. This gives the nullity immediately.",
                    "Ustunlar soni rang va defekt yig‘indisiga teng. Bundan defektni darhol topamiz.",
                ),
                formula=f"nullity(A) = n − rank(A) = {matrix.cols} − {rank_value} = {value}",
            ),
        ],
        "result": {"label": "nullity A", "text": f"nullity(A) = {value}", "matrix": None},
        "insight": T(
            lang,
            "Дефект показывает, сколько независимых направлений матрица «теряет». Если nullity > 0, уравнение Ax = 0 имеет ненулевые решения.",
            "Nullity shows how many independent directions the matrix loses. If nullity > 0, Ax = 0 has nonzero solutions.",
            "Defekt matritsa qancha mustaqil yo‘nalishni «yo‘qotishini» ko‘rsatadi. Agar nullity > 0 bo‘lsa, Ax = 0 nolmas yechimlarga ega.",
        ),
        "notes": [],
    }


def _tutorial_norm(matrix: sp.Matrix, data: dict | None, lang: str) -> dict:
    value = data.get("value") if isinstance(data, dict) else None
    if value is None:
        try:
            value = matrix.norm()
        except Exception:
            value = None
    return {
        "title": _op_name(lang, "norm"),
        "intro": T(
            lang,
            "Норма матрицы — числовая мера её «размера». Она нужна для оценки ошибок и устойчивости вычислений.",
            "A matrix norm is a numerical measure of its size. It is used to estimate errors and stability.",
            "Matritsa normasi uning «o‘lchami»ning sonli o‘lchovi. U xatolar va turg‘unlikni baholashda ishlatiladi.",
        ),
        "steps": [
            _step(
                T(lang, "Шаг 1. Формула Фробениуса", "Step 1. Frobenius formula", "1-qadam. Frobenius formulasi"),
                T(
                    lang,
                    "Норма Фробениуса — квадратный корень из суммы квадратов всех элементов матрицы.",
                    "The Frobenius norm is the square root of the sum of squares of all entries.",
                    "Frobenius normasi barcha elementlar kvadratlari yig‘indisining kvadrat ildizidir.",
                ),
                formula="‖A‖_F = √(Σᵢ Σⱼ aᵢⱼ²)",
            ),
            _step(
                T(lang, "Шаг 2. Подставляем и считаем", "Step 2. Substitute and compute", "2-qadam. Qo‘yamiz va hisoblaymiz"),
                T(
                    lang,
                    "Возводим каждый элемент в квадрат, складываем и извлекаем корень.",
                    "Square every entry, add them up and take the root.",
                    "Har bir elementni kvadratga ko‘taramiz, qo‘shamiz va ildiz chiqaramiz.",
                ),
                formula=f"‖A‖ = {_s(value)}",
            ),
        ],
        "result": {"label": "‖A‖", "text": f"‖A‖ = {_s(value)}", "matrix": None},
        "insight": T(
            lang,
            "Норма удобна для оценки близости матриц: если ‖A − B‖ мала, матрицы близки поэлементно.",
            "Norms measure closeness: if ‖A − B‖ is small, the matrices are close entrywise.",
            "Normalar yaqinlikni o‘lchaydi: agar ‖A − B‖ kichik bo‘lsa, matritsalar elementma-element yaqin.",
        ),
        "notes": [],
    }


def _tutorial_properties(matrix: sp.Matrix, data: dict | None, lang: str) -> dict:
    data = data if isinstance(data, dict) else {}
    det_value = data.get("determinant")
    if det_value is None:
        det_value = matrix.det() if matrix.rows == matrix.cols else None
    rank_value = data.get("rank")
    if rank_value is None:
        rank_value = matrix.rank()
    rank_value = int(rank_value)
    nullity = data.get("nullity")
    if nullity is None:
        nullity = matrix.cols - rank_value
    nullity = int(nullity)
    trace_value = data.get("trace")
    if trace_value is None:
        trace_value = matrix.trace() if matrix.rows == matrix.cols else None
    symmetric = data.get("symmetric")
    if symmetric is None:
        symmetric = matrix == matrix.T
    orthogonal = data.get("orthogonal")
    if orthogonal is None:
        try:
            orthogonal = matrix * matrix.T == sp.eye(matrix.rows)
        except Exception:
            orthogonal = False
    rows = [
        (T(lang, "Симметричная", "Symmetric", "Simmetrik"), symmetric),
        (T(lang, "Ортогональная", "Orthogonal", "Ortogonal"), orthogonal),
        ("rank", rank_value),
        ("nullity", nullity),
        ("det", det_value),
        ("trace", trace_value),
    ]
    lines = [f"{name}: {_s(value)}" for name, value in rows]
    return {
        "title": _op_name(lang, "properties"),
        "intro": T(
            lang,
            "Сводка главных характеристик матрицы: симметрия, ортогональность, ранг, дефект, определитель и след.",
            "A summary of key matrix properties: symmetry, orthogonality, rank, nullity, determinant and trace.",
            "Matritsaning asosiy xossalari: simmetriya, ortogonallik, rang, defekt, determinant va iz.",
        ),
        "steps": [
            _step(
                T(lang, "Шаг 1. Проверяем структуру", "Step 1. Check the structure", "1-qadam. Tuzilishni tekshiramiz"),
                T(
                    lang,
                    "Сравниваем матрицу с её транспонированной: A = Aᵀ означает симметрию. "
                    "Для ортогональной матрицы A·Aᵀ = I.",
                    "Compare the matrix with its transpose: A = Aᵀ means symmetry. "
                    "For an orthogonal matrix A·Aᵀ = I.",
                    "Matritsani transponirlangani bilan solishtiramiz: A = Aᵀ simmetriyani bildiradi. "
                    "Ortogonal matritsa uchun A·Aᵀ = I.",
                ),
                formula=f"A = Aᵀ: {_s(symmetric)}\nA·Aᵀ = I: {_s(orthogonal)}",
            ),
            _step(
                T(lang, "Шаг 2. Считаем инварианты", "Step 2. Compute invariants", "2-qadam. Invariantlarni hisoblaymiz"),
                T(
                    lang,
                    "Ранг, дефект, определитель и след — основные числовые характеристики, которые не зависят от выбора базиса.",
                    "Rank, nullity, determinant and trace are key numerical characteristics independent of the basis.",
                    "Rang, defekt, determinant va iz bazis tanlashga bog‘liq bo‘lmagan asosiy sonli xarakteristikalardir.",
                ),
                formula="\n".join(lines),
            ),
        ],
        "result": {"label": T(lang, "Свойства", "Properties", "Xossalar"), "text": "; ".join(lines), "matrix": None},
        "insight": T(
            lang,
            "Симметричная матрица всегда диагонализируема ортогонально, а её собственные значения вещественны. "
            "Ортогональная матрица сохраняет длины и углы.",
            "A symmetric matrix is orthogonally diagonalizable and has real eigenvalues. "
            "An orthogonal matrix preserves lengths and angles.",
            "Simmetrik matritsa ortogonal diagonallashtiriladi va uning xos qiymatlari haqiqiy. "
            "Ortogonal matritsa uzunlik va burchaklarni saqlaydi.",
        ),
        "notes": [],
    }


# =============================================================================
# Арифметика матриц
# =============================================================================

def _tutorial_matrix_operation(
    operation: str,
    a: sp.Matrix,
    b: sp.Matrix | None,
    scalar: Any,
    data: dict | None,
    lang: str,
) -> dict:
    result_override = None
    if isinstance(data, dict) and isinstance(data.get("matrix"), list):
        try:
            result_override = sp.Matrix(data["matrix"])
        except Exception:
            result_override = None

    if operation in {"add", "sub"}:
        if b is None:
            raise ValueError("matrix B is required")
        result = result_override if result_override is not None else (a + b if operation == "add" else a - b)
        sign = "+" if operation == "add" else "−"
        example = (
            f"({_s(a[0, 0])}) {sign} ({_s(b[0, 0])}) = {_s(result[0, 0])}"
            if a.rows and a.cols
            else ""
        )
        return {
            "title": _op_name(lang, operation),
            "intro": T(
                lang,
                "Матрицы складываются и вычитаются поэлементно. Размеры должны совпадать.",
                "Matrices are added and subtracted entrywise. Their sizes must match.",
                "Matritsalar elementma-element qo‘shiladi va ayiriladi. O‘lchamlari mos bo‘lishi kerak.",
            ),
            "steps": [
                _step(
                    T(lang, "Шаг 1. Проверяем размеры", "Step 1. Check the sizes", "1-qadam. O‘lchamlarni tekshiramiz"),
                    T(
                        lang,
                        f"A имеет размер {a.rows}×{a.cols}, B — {b.rows}×{b.cols}. Они совпадают, поэтому операция допустима.",
                        f"A is {a.rows}×{a.cols}, B is {b.rows}×{b.cols}. They match, so the operation is allowed.",
                        f"A {a.rows}×{a.cols}, B {b.rows}×{b.cols}. Ular mos, shuning uchun amal joiz.",
                    ),
                    formula=f"({a.rows}×{a.cols}) {sign} ({b.rows}×{b.cols}) = {a.rows}×{a.cols}",
                ),
                _step(
                    T(lang, "Шаг 2. Складываем элементы", "Step 2. Combine the entries", "2-qadam. Elementlarni birlashtiramiz"),
                    T(
                        lang,
                        "Каждый элемент результата — это сумма (или разность) соответствующих элементов A и B.",
                        "Each result entry is the sum (or difference) of the corresponding entries of A and B.",
                        "Natijaning har bir elementi A va B ning mos elementlari yig‘indisi (yoki ayirmasi).",
                    ),
                    formula=f"cᵢⱼ = aᵢⱼ {sign} bᵢⱼ\nНапример: {example}",
                    matrix=_mat(result, "A " + sign + " B"),
                ),
            ],
            "result": {"label": "A " + sign + " B", "text": "A " + sign + " B =", "matrix": _mat(result, "A " + sign + " B")},
            "insight": T(
                lang,
                "Сложение коммутативно, вычитание — нет. Нулевая матрица играет роль нуля.",
                "Addition is commutative; subtraction is not. The zero matrix plays the role of zero.",
                "Qo‘shish kommutativ, ayirish esa yo‘q. Nol matritsa nol rolini o‘ynaydi.",
            ),
            "notes": [],
        }

    if operation == "scalar":
        k = sp.sympify(scalar)
        result = result_override if result_override is not None else k * a
        return {
            "title": _op_name(lang, "scalar"),
            "intro": T(
                lang,
                "При умножении на скаляр каждый элемент матрицы умножается на это число.",
                "Scalar multiplication multiplies every entry by the number.",
                "Skalyarga ko‘paytirishda matritsaning har bir elementi shu songa ko‘paytiriladi.",
            ),
            "steps": [
                _step(
                    T(lang, "Шаг 1. Умножаем каждый элемент", "Step 1. Multiply every entry", "1-qadam. Har bir elementni ko‘paytiramiz"),
                    T(
                        lang,
                        f"Берём k = {_s(k)} и умножаем на него все элементы A.",
                        f"Take k = {_s(k)} and multiply every entry of A by it.",
                        f"k = {_s(k)} ni olamiz va A ning barcha elementlarini unga ko‘paytiramiz.",
                    ),
                    formula=f"(kA)ᵢⱼ = k · aᵢⱼ = ({_s(k)})·({_s(a[0, 0])}) = {_s(result[0, 0])}",
                ),
            ],
            "result": {"label": "kA", "text": f"{_s(k)}·A =", "matrix": _mat(result, "kA")},
            "insight": T(
                lang,
                "Умножение на скаляр масштабирует преобразование: при |k| > 1 оно растягивает, при |k| < 1 — сжимает.",
                "Scalar multiplication scales the transformation: |k| > 1 stretches, |k| < 1 shrinks.",
                "Skalyarga ko‘paytirish almashtirishni masshtablaydi: |k| > 1 cho‘zadi, |k| < 1 siqadi.",
            ),
            "notes": [],
        }

    if operation in {"mul", "multiply"}:
        if b is None:
            raise ValueError("matrix B is required")
        result = result_override if result_override is not None else a * b
        if a.cols != b.rows:
            raise ValueError("shape mismatch")
        example_terms = " + ".join(f"({_s(a[0, k])})·({_s(b[k, 0])})" for k in range(a.cols))
        return {
            "title": _op_name(lang, "mul"),
            "intro": T(
                lang,
                "Матрицы умножаются по правилу «строка на столбец»: элемент результата — сумма произведений элементов строки A и столбца B.",
                "Matrices multiply row-by-column: each result entry is the sum of products of a row of A and a column of B.",
                "Matritsalar «satr ustunga» qoidasi bo‘yicha ko‘paytiriladi: natija elementi A satri va B ustuni elementlari ko‘paytmalarining yig‘indisidir.",
            ),
            "steps": [
                _step(
                    T(lang, "Шаг 1. Проверяем размеры", "Step 1. Check the sizes", "1-qadam. O‘lchamlarni tekshiramiz"),
                    T(
                        lang,
                        f"Число столбцов A ({a.cols}) должно равняться числу строк B ({b.rows}). У нас {a.cols} = {b.rows}, значит умножение возможно.",
                        f"The number of columns of A ({a.cols}) must equal the number of rows of B ({b.rows}). Here {a.cols} = {b.rows}, so multiplication is possible.",
                        f"A ustunlari soni ({a.cols}) B satrlari soniga ({b.rows}) teng bo‘lishi kerak. Bu yerda {a.cols} = {b.rows}, demak ko‘paytirish mumkin.",
                    ),
                    formula=f"({a.rows}×{a.cols}) · ({b.rows}×{b.cols}) = {a.rows}×{b.cols}",
                ),
                _step(
                    T(lang, "Шаг 2. Считаем элемент (1,1)", "Step 2. Compute entry (1,1)", "2-qadam. (1,1) elementni hisoblaymiz"),
                    T(
                        lang,
                        "Берём первую строку A и первый столбец B, перемножаем соответствующие элементы и складываем.",
                        "Take the first row of A and the first column of B, multiply corresponding entries and add.",
                        "A ning birinchi satri va B ning birinchi ustunini olamiz, mos elementlarni ko‘paytiramiz va qo‘shamiz.",
                    ),
                    formula=f"c₁₁ = {example_terms} = {_s(result[0, 0])}",
                ),
                _step(
                    T(lang, "Шаг 3. Повторяем для всех элементов", "Step 3. Repeat for every entry", "3-qadam. Barcha elementlar uchun takrorlaymiz"),
                    T(
                        lang,
                        "Так же считаем каждый элемент результата. Порядок важен: AB и BA — разные матрицы.",
                        "Compute every result entry the same way. Order matters: AB and BA are different matrices.",
                        "Har bir natija elementini shu tarzda hisoblaymiz. Tartib muhim: AB va BA turli matritsalar.",
                    ),
                    matrix=_mat(result, "A·B"),
                ),
            ],
            "result": {"label": "A·B", "text": "A·B =", "matrix": _mat(result, "A·B")},
            "insight": T(
                lang,
                "Умножение матриц — композиция преобразований. Оно ассоциативно, но не коммутативно.",
                "Matrix multiplication is composition of transformations. It is associative but not commutative.",
                "Matritsalar ko‘paytmasi almashtirishlar kompozitsiyasidir. U assotsiativ, lekin kommutativ emas.",
            ),
            "notes": [],
        }

    raise ValueError(f"unsupported operation: {operation}")


# =============================================================================
# Публичная функция
# =============================================================================

def _build_tutorial_core(
    operation: str,
    matrix: sp.Matrix,
    *,
    b: sp.Matrix | None = None,
    scalar: Any = None,
    power: int | None = None,
    data: dict | None = None,
    lang: str = "ru",
) -> dict:
    """Построить подробный разбор матричной операции."""
    op = (operation or "").lower()
    lang = (lang or "ru").lower()
    if lang not in {"ru", "en", "uz"}:
        lang = "ru"

    if op in {"det", "determinant"}:
        return _tutorial_det(matrix, data, lang)
    if op in {"rank"}:
        return _tutorial_rank(matrix, data, lang)
    if op in {"inv", "inverse"}:
        return _tutorial_inverse(matrix, data, lang)
    if op in {"transpose", "t"}:
        return _tutorial_transpose(matrix, data, lang)
    if op in {"trace"}:
        return _tutorial_trace(matrix, data, lang)
    if op in {"solve", "system"}:
        return _tutorial_solve(matrix, b, data, lang)
    if op in {"eigen", "eigenvalues"}:
        return _tutorial_eigen(matrix, data, lang)
    if op in {"charpoly", "char_poly"}:
        return _tutorial_charpoly(matrix, data, lang)
    if op in {"adjugate", "adj"}:
        return _tutorial_adjugate(matrix, data, lang)
    if op in {"lu"}:
        return _tutorial_lu(matrix, data, lang)
    if op in {"condition"}:
        return _tutorial_condition(matrix, data, lang)
    if op in {"nullity"}:
        return _tutorial_nullity(matrix, data, lang)
    if op in {"norm"}:
        return _tutorial_norm(matrix, data, lang)
    if op in {"properties"}:
        return _tutorial_properties(matrix, data, lang)
    if op in {"power"}:
        return _tutorial_power(matrix, data, power, lang)
    if op in {"add", "sub", "mul", "multiply", "scalar"}:
        return _tutorial_matrix_operation(
            "mul" if op == "multiply" else op,
            matrix,
            b,
            scalar,
            data,
            lang,
        )

    return {
        "title": _op_name(lang, op),
        "intro": T(
            lang,
            "Для этой операции доступен пошаговый разбор основных этапов.",
            "A step-by-step walkthrough of the main stages is available for this operation.",
            "Bu amal uchun asosiy bosqichlarning qadam-baqadam tahlili mavjud.",
        ),
        "steps": [
            _step(
                T(lang, "Шаг 1. Исходные данные", "Step 1. Input", "1-qadam. Kirish ma’lumotlari"),
                T(lang, "Записываем матрицу и выполняем выбранную операцию.", "Write down the matrix and perform the chosen operation.", "Matritsani yozamiz va tanlangan amalni bajaramiz."),
                matrix=_mat(matrix, "A"),
            ),
            _step(
                T(lang, "Шаг 2. Результат", "Step 2. Result", "2-qadam. Natija"),
                T(lang, "Результат вычисления показан выше.", "The computation result is shown above.", "Hisoblash natijasi yuqorida ko‘rsatilgan."),
            ),
        ],
        "result": {"label": _op_name(lang, op), "text": "", "matrix": None},
        "insight": "",
        "notes": [],
    }


def build_tutorial(
    operation: str,
    matrix: sp.Matrix,
    *,
    b: sp.Matrix | None = None,
    scalar: Any = None,
    power: int | None = None,
    data: dict | None = None,
    lang: str = "ru",
) -> dict:
    """Public entry: same tutorial, with LaTeX attached for KaTeX."""
    return _decorate_tutorial(
        _build_tutorial_core(
            operation,
            matrix,
            b=b,
            scalar=scalar,
            power=power,
            data=data,
            lang=lang,
        )
    )
