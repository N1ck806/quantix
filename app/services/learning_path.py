"""Учебный путь Quantix: темы, визуальные задания, адаптивность и план на день.

Модуль намеренно не зависит от Flask: он принимает sqlite-соединение и
пользователя, а возвращает обычные словари. Шаблоны получают уже готовые
данные (включая координаты для SVG-графиков), поэтому клиентскому JS остаётся
только ввод и подсветка, а не отрисовка математики.
"""

from __future__ import annotations

import json
import math
import random
import re
from datetime import date, datetime, timedelta
from fractions import Fraction

LEVELS = {1: "База", 2: "Средний", 3: "Продвинутый"}

TOPICS = [
    {
        "slug": "matrices",
        "title": "Матрицы и определители",
        "group": "Линейная алгебра",
        "icon": "▦",
        "minutes": 12,
        "summary": "Сложение, умножение матриц и определитель — фундамент всей линейной алгебры.",
        "objectives": [
            "Складывать и умножать матрицы, умножать на число",
            "Считать определители 2×2 и 3×3",
            "Заполнять матричный ответ по клеткам без ошибок в порядке",
        ],
        "theory": (
            "<p>Матрица — прямоугольная таблица чисел. Размер <em>m×n</em> означает "
            "<em>m</em> строк и <em>n</em> столбцов. Все операции выполняются поэлементно, "
            "кроме умножения: там работает правило «строка на столбец».</p>"
            "<p>Определитель 2×2 считается по диагоналям, а 3×3 раскладывается по первой "
            "строке на три определителя 2×2 — со знаками <strong>+ − +</strong>.</p>"
        ),
        "formulas": [
            ("Определитель 2×2", "det [[a, b], [c, d]] = ad − bc"),
            ("Умножение", "C[i][j] = Σ A[i][k] · B[k][j]"),
            ("Определитель 3×3", "a(ei − fh) − b(di − fg) + c(dh − eg)"),
        ],
        "format_note": (
            "Матричный ответ вводится по клеткам: сначала вся первая строка слева направо, "
            "затем вторая. Между клетками можно перемещаться стрелками и клавишей Tab."
        ),
        "example": {
            "kind": "matrix",
            "prompt": "Умножьте матрицу на число: 2 · [[1, 3], [−2, 0]]",
            "spec": {"rows": 2, "cols": 2, "given": [[1, 3], [-2, 0]], "given_label": "A ="},
            "answer": [[2, 6], [-4, 0]],
            "steps": [
                "Каждый элемент умножается на 2 независимо от соседей.",
                "2·1 = 2, 2·3 = 6 — первая строка готова.",
                "2·(−2) = −4, 2·0 = 0 — вторая строка готова.",
            ],
        },
    },
    {
        "slug": "systems",
        "title": "Системы линейных уравнений",
        "group": "Линейная алгебра",
        "icon": "⧉",
        "minutes": 14,
        "summary": "Решение систем 2×2 и 3×3 методом подстановки, Крамера и матричным способом.",
        "objectives": [
            "Записывать систему расширенной матрицей",
            "Решать системы 2×2 и 3×3",
            "Оформлять ответ как упорядоченный набор (x, y[, z])",
        ],
        "theory": (
            "<p>Система <em>n</em> уравнений с <em>n</em> неизвестными имеет единственное "
            "решение, если определитель матрицы коэффициентов не равен нулю. Метод Крамера "
            "даёт <em>x = Δx / Δ</em>: столбец нужной переменной заменяется столбцом "
            "свободных членов.</p>"
            "<p>Ответ всегда упорядочен: сначала <em>x</em>, затем <em>y</em>, затем <em>z</em>. "
            "Проверка — подстановка найденных чисел в исходные уравнения.</p>"
        ),
        "formulas": [
            ("Крамер", "x = Δx / Δ,  y = Δy / Δ"),
            ("Подстановка", "из одного уравнения выражаем переменную и подставляем в другое"),
            ("Проверка", "a·x + b·y = c должно обратиться в верное равенство"),
        ],
        "format_note": (
            "Ответ системы — таблица значений: по одной ячейке на каждую переменную, "
            "строго в порядке x, y, z. Дробные ответы вводите как 3/4 или 0.75."
        ),
        "example": {
            "kind": "table",
            "prompt": "Решите систему: x + y = 5; x − y = 1",
            "spec": {"row_labels": ["x", "y"], "column_labels": ["Значение"]},
            "answer": [3, 2],
            "steps": [
                "Сложим уравнения: 2x = 6, значит x = 3.",
                "Подставим в первое: 3 + y = 5, значит y = 2.",
                "Проверка: 3 − 2 = 1 — верно.",
            ],
        },
    },
    {
        "slug": "vectors",
        "title": "Векторы и геометрия",
        "group": "Аналитическая геометрия",
        "icon": "➤",
        "minutes": 10,
        "summary": "Длина, скалярное и векторное произведение, площадь и координаты точек.",
        "objectives": [
            "Находить длину вектора и расстояние между точками",
            "Считать скалярное произведение и угол",
            "Использовать векторное произведение для площади",
        ],
        "theory": (
            "<p>Длина вектора <em>(x, y)</em> — это <em>√(x² + y²)</em>, то есть расстояние "
            "от начала координат. Скалярное произведение <em>a·b = ax·bx + ay·by</em> "
            "показывает, насколько векторы сонаправлены.</p>"
            "<p>Модуль векторного произведения двух векторов на плоскости равен площади "
            "параллелограмма, а площадь треугольника — его половине.</p>"
        ),
        "formulas": [
            ("Длина", "|a| = √(x² + y²)"),
            ("Скалярное", "a·b = ax·bx + ay·by"),
            ("Площадь треугольника", "S = |ax·by − ay·bx| / 2"),
        ],
        "format_note": (
            "Координаты вектора или точки оформляются таблицей: одна ячейка на координату, "
            "порядок x, y, z. Площади и длины — обычное число, округляйте до сотых."
        ),
        "example": {
            "kind": "table",
            "prompt": "Найдите координаты вектора AB, если A(1, 2) и B(4, 6)",
            "spec": {"row_labels": ["x", "y"], "column_labels": ["Координата"]},
            "answer": [3, 4],
            "steps": [
                "Вектор AB = B − A, то есть из координат конца вычитаем координаты начала.",
                "x: 4 − 1 = 3.",
                "y: 6 − 2 = 4.",
            ],
        },
    },
    {
        "slug": "derivatives",
        "title": "Производная и касательная",
        "group": "Математический анализ",
        "icon": "∂",
        "minutes": 15,
        "summary": "Правила дифференцирования, значение производной в точке и уравнение касательной.",
        "objectives": [
            "Применять правило степени и линейность производной",
            "Считать производную в конкретной точке",
            "Составлять уравнение касательной y = kx + b",
        ],
        "theory": (
            "<p>Производная показывает мгновенную скорость изменения функции. Для степенной "
            "функции <em>(xⁿ)′ = n·xⁿ⁻¹</em>, константа при дифференцировании исчезает.</p>"
            "<p>Значение <em>f′(x₀)</em> — это угловой коэффициент касательной. Уравнение "
            "касательной: <em>y = f′(x₀)(x − x₀) + f(x₀)</em>.</p>"
        ),
        "formulas": [
            ("Степенная", "(xⁿ)′ = n·xⁿ⁻¹"),
            ("Линейность", "(a·f + b·g)′ = a·f′ + b·g′"),
            ("Касательная", "y = f′(x₀)·(x − x₀) + f(x₀)"),
        ],
        "format_note": (
            "Значение производной — одно число. Уравнение касательной оформляется таблицей "
            "из двух ячеек: сначала k (угловой коэффициент), затем b (свободный член)."
        ),
        "example": {
            "kind": "number",
            "prompt": "f(x) = x². Найдите f′(3).",
            "spec": {"suffix": "f′(3) =", "graph": {"expr": "x^2", "xmin": -1, "xmax": 5}},
            "answer": 6,
            "steps": [
                "f′(x) = 2x по правилу степени.",
                "Подставляем x = 3: f′(3) = 2·3 = 6.",
                "Это и есть угловой коэффициент касательной в точке x = 3.",
            ],
        },
    },
    {
        "slug": "integrals",
        "title": "Интегралы и площади",
        "group": "Математический анализ",
        "icon": "∫",
        "minutes": 14,
        "summary": "Первообразная, определённый интеграл и площадь под графиком.",
        "objectives": [
            "Находить первообразную степенной функции",
            "Вычислять определённый интеграл по формуле Ньютона — Лейбница",
            "Читать площадь под кривой по графику",
        ],
        "theory": (
            "<p>Первообразная степенной функции: <em>∫xⁿ dx = xⁿ⁺¹/(n+1) + C</em>. "
            "Определённый интеграл — это приращение первообразной на отрезке.</p>"
            "<p>Геометрически интеграл от неотрицательной функции равен площади под графиком. "
            "Именно поэтому площадь часто считают через интеграл, а не наоборот.</p>"
        ),
        "formulas": [
            ("Степенная", "∫xⁿ dx = xⁿ⁺¹/(n+1) + C"),
            ("Ньютон — Лейбниц", "∫ₐᵇ f(x) dx = F(b) − F(a)"),
            ("Площадь", "S = ∫ₐᵇ f(x) dx при f(x) ≥ 0"),
        ],
        "format_note": (
            "Определённый интеграл — число. Если задание просит таблицу первообразной, "
            "заполняйте её построчно: значение F(x) для каждого x из левого столбца."
        ),
        "example": {
            "kind": "number",
            "prompt": "Вычислите ∫₀² 3x² dx",
            "spec": {"suffix": "∫₀² 3x² dx =", "graph": {"expr": "3*x^2", "xmin": 0, "xmax": 2}},
            "answer": 8,
            "steps": [
                "Первообразная: F(x) = x³.",
                "F(2) − F(0) = 8 − 0 = 8.",
                "Площадь под параболой на [0, 2] равна 8.",
            ],
        },
    },
    {
        "slug": "probability",
        "title": "Вероятность",
        "group": "Вероятность и случайность",
        "icon": "◈",
        "minutes": 12,
        "summary": "Классическая вероятность, комбинаторика и распределение числа успехов.",
        "objectives": [
            "Считать вероятность как отношение благоприятных исходов",
            "Применять сочетания C(n, k)",
            "Оформлять закон распределения таблицей",
        ],
        "theory": (
            "<p>Классическая вероятность: <em>P = m / n</em>, где <em>m</em> — благоприятные "
            "исходы, а <em>n</em> — все равновозможные исходы. Число сочетаний "
            "<em>C(n, k)</em> считает, сколькими способами можно выбрать <em>k</em> объектов "
            "из <em>n</em> без учёта порядка.</p>"
            "<p>Для серии независимых испытаний вероятности по числу успехов удобно записывать "
            "таблицей распределения: строка значений <em>k</em> и строка вероятностей.</p>"
        ),
        "formulas": [
            ("Классическая", "P = m / n"),
            ("Сочетания", "C(n, k) = n! / (k!(n−k)!)"),
            ("Биномиальная", "P(X=k) = C(n,k)·pᵏ·(1−p)ⁿ⁻ᵏ"),
        ],
        "format_note": (
            "Вероятность вводите числом от 0 до 1 или в процентах, если это указано в задании. "
            "Распределение оформляется вертикальной таблицей: строка на каждое значение k."
        ),
        "example": {
            "kind": "table",
            "prompt": "Монету бросили 2 раза. Заполните вероятности числа орлов: 0, 1, 2.",
            "spec": {"row_labels": ["P(0)", "P(1)", "P(2)"], "column_labels": ["Вероятность"]},
            "answer": [0.25, 0.5, 0.25],
            "steps": [
                "Всего исходов 2² = 4: ОО, ОР, РО, РР.",
                "0 орлов — только РР: 1/4 = 0.25.",
                "1 орёл — ОР и РО: 2/4 = 0.5.",
                "2 орла — ОО: 1/4 = 0.25.",
            ],
        },
    },
    {
        "slug": "statistics",
        "title": "Статистика и данные",
        "group": "Анализ данных",
        "icon": "▤",
        "minutes": 12,
        "summary": "Среднее, медиана, размах и стандартное отклонение выборки.",
        "objectives": [
            "Считать среднее и медиану выборки",
            "Находить размах и дисперсию",
            "Читать сводку по таблице данных",
        ],
        "theory": (
            "<p>Среднее — сумма значений, делённая на их количество. Медиана — центральное "
            "значение упорядоченной выборки. Размах — разность максимума и минимума.</p>"
            "<p>Дисперсия — средний квадрат отклонения от среднего, а стандартное отклонение — "
            "корень из неё. Эти три числа дают быстрый портрет данных.</p>"
        ),
        "formulas": [
            ("Среднее", "x̄ = Σx / n"),
            ("Медиана", "центральное значение отсортированной выборки"),
            ("Дисперсия", "σ² = Σ(x − x̄)² / n"),
        ],
        "format_note": (
            "Сводка оформляется таблицей: одна строка на показатель, в том же порядке, "
            "что и в задании. Округляйте до сотых."
        ),
        "example": {
            "kind": "table",
            "prompt": "Выборка: 2, 4, 6. Заполните среднее и медиану.",
            "spec": {"row_labels": ["Среднее", "Медиана"], "column_labels": ["Значение"]},
            "answer": [4, 4],
            "steps": [
                "Среднее: (2 + 4 + 6) / 3 = 4.",
                "Упорядоченная выборка 2, 4, 6 — центральное значение 4.",
            ],
        },
    },
]

TOPIC_MAP = {t["slug"]: t for t in TOPICS}


# --------------------------------------------------------------------------
# Небольшие помощники
# --------------------------------------------------------------------------

def _num(value):
    """Компактная запись числа: 3.0 -> 3, 1.5 -> 1.5."""
    try:
        f = float(value)
    except (TypeError, ValueError):
        return str(value)
    if abs(f - round(f)) < 1e-9:
        return str(int(round(f)))
    return f"{f:.2f}".rstrip("0").rstrip(".")


def _rnd_int(rnd, low, high, avoid_zero=False):
    value = rnd.randint(low, high)
    if avoid_zero and value == 0:
        value = 1 if high > 0 else -1
    return value


def parse_num(raw):
    """Разбирает число, включая дроби 3/4 и десятичные с запятой."""
    if raw is None:
        return None
    text = str(raw).strip().replace(",", ".").replace(" ", "").replace("−", "-")
    if not text:
        return None
    try:
        return float(Fraction(text))
    except (ValueError, ZeroDivisionError):
        try:
            return float(text)
        except ValueError:
            return None


def _close(a, b):
    if a is None or b is None:
        return False
    return abs(a - b) <= 1e-6 * max(1.0, abs(b))


# --------------------------------------------------------------------------
# Графики: сервер считает координаты, шаблон только рисует
# --------------------------------------------------------------------------

GRAPH_W, GRAPH_H = 420.0, 240.0


def build_graph(expr, xmin, xmax, fn, asks=None, points=None, pad=0.18):
    """Готовит данные для SVG-графика функции и точек, которые надо найти.

    ``asks`` — список x, для которых пользователь вводит y (или наоборот).
    Все координаты уже переведены в пиксели viewBox, поэтому Jinja-шаблон
    рисует линии напрямую.
    """
    asks = asks or []
    samples = 160
    xs = [xmin + (xmax - xmin) * i / samples for i in range(samples + 1)]
    yvals = [fn(x) for x in xs]
    yvals = [v for v in yvals if v is not None and math.isfinite(v)]
    if not yvals:
        yvals = [0.0]
    ymin, ymax = min(yvals), max(yvals)
    if asks:
        for x in asks:
            v = fn(x)
            if v is None or not math.isfinite(v):
                continue
            ymin, ymax = min(ymin, v), max(ymax, v)
    span = ymax - ymin or 1.0
    ymin -= span * pad
    ymax += span * pad
    if ymin > 0:
        ymin = 0.0
    if ymax < 0:
        ymax = 0.0

    def px(x):
        return (x - xmin) / (xmax - xmin) * (GRAPH_W - 24) + 12

    def py(y):
        return GRAPH_H - 18 - (y - ymin) / (ymax - ymin) * (GRAPH_H - 36)

    steps = 90
    path = []
    for i in range(steps + 1):
        x = xmin + (xmax - xmin) * i / steps
        y = fn(x)
        if y is None or not math.isfinite(y):
            continue
        path.append(f"{px(x):.1f},{py(y):.1f}")

    zero_y = py(0) if ymin <= 0 <= ymax else GRAPH_H - 18
    zero_x = px(0) if xmin <= 0 <= xmax else 12

    ticks_x = []
    span_x = xmax - xmin
    step_x = 1 if span_x <= 8 else max(1, round(span_x / 6))
    t = math.ceil(xmin / step_x) * step_x
    while t <= xmax + 1e-9:
        ticks_x.append({"x": round(px(t), 1), "label": _num(t)})
        t += step_x

    return {
        "expr": expr,
        "xmin": xmin,
        "xmax": xmax,
        "ymin": ymin,
        "ymax": ymax,
        "w": GRAPH_W,
        "h": GRAPH_H,
        "path": " ".join(path),
        "zero_x": round(zero_x, 1),
        "zero_y": round(zero_y, 1),
        "ticks_x": ticks_x,
        "asks": [{"x": x, "px": round(px(x), 1), "py": None} for x in asks],
        "points": points or [],
        "labels": {"x1": xmin, "x2": xmax},
    }


# --------------------------------------------------------------------------
# Генераторы заданий
# --------------------------------------------------------------------------

def _task(slug, kind, difficulty, prompt, spec, answer, steps, hint, graph=None):
    topic = TOPIC_MAP[slug]
    return {
        "topic": slug,
        "topic_title": topic["title"],
        "topic_icon": topic["icon"],
        "kind": kind,
        "difficulty": difficulty,
        "prompt": prompt,
        "spec": spec,
        "answer": answer,
        "steps": steps,
        "hint": hint,
        "graph": graph,
    }


def _gen_matrices(rnd, d):
    if d == 1:
        m = [[_rnd_int(rnd, -5, 6) for _ in range(2)] for _ in range(2)]
        if rnd.random() < 0.5:
            k = rnd.randint(2, 4)
            answer = [[k * m[0][0], k * m[0][1]], [k * m[1][0], k * m[1][1]]]
            return _task(
                "matrices", "matrix", 1,
                f"Умножьте матрицу на число k = {k}. Заполните результат по клеткам.",
                {"rows": 2, "cols": 2, "given": m, "given_label": "A =", "scalar": k},
                answer,
                [f"Каждый элемент A умножается на {k}.", "Начинайте с первой строки, слева направо."],
                "Умножение на число не меняет размер матрицы.",
            )
        n = [[_rnd_int(rnd, -6, 6) for _ in range(2)] for _ in range(2)]
        answer = [[m[0][0] + n[0][0], m[0][1] + n[0][1]], [m[1][0] + n[1][0], m[1][1] + n[1][1]]]
        return _task(
            "matrices", "matrix", 1,
            "Сложите матрицы A + B. Ответ вводится по клеткам.",
            {"rows": 2, "cols": 2, "given": m, "given_label": "A =", "given2": n, "given2_label": "B ="},
            answer,
            ["Складываем элементы, стоящие на одинаковых местах.", "Порядок заполнения — построчно."],
            "Размеры матриц совпадают, значит сложение определено.",
        )
    if d == 2:
        if rnd.random() < 0.5:
            a = [[_rnd_int(rnd, -3, 3) for _ in range(2)] for _ in range(2)]
            b = [[_rnd_int(rnd, -3, 3) for _ in range(2)] for _ in range(2)]
            answer = [
                [a[0][0] * b[0][0] + a[0][1] * b[1][0], a[0][0] * b[0][1] + a[0][1] * b[1][1]],
                [a[1][0] * b[0][0] + a[1][1] * b[1][0], a[1][0] * b[0][1] + a[1][1] * b[1][1]],
            ]
            return _task(
                "matrices", "matrix", 2,
                "Вычислите произведение A · B. Ответ — матрица 2×2.",
                {"rows": 2, "cols": 2, "given": a, "given_label": "A =", "given2": b, "given2_label": "B ="},
                answer,
                [
                    "C[1][1] = строка 1 матрицы A · столбец 1 матрицы B.",
                    "C[1][2] = строка 1 · столбец 2, и так далее.",
                    "Сначала заполните первую строку результата.",
                ],
                "Умножение матриц некоммутативно: A·B ≠ B·A в общем случае.",
            )
        a, b, c, dd = (_rnd_int(rnd, -5, 5) for _ in range(4))
        det = a * dd - b * c
        return _task(
            "matrices", "number", 2,
            "Вычислите определитель матрицы 2×2.",
            {"given": [[a, b], [c, dd]], "given_label": "A =", "suffix": "det A ="},
            det,
            ["det = a·d − b·c.", f"det = {a}·{dd} − {b}·{c} = {det}."],
            "Главная диагональ идёт сверху слева вниз направо.",
        )
    # difficulty 3
    if rnd.random() < 0.55:
        m = [[_rnd_int(rnd, -3, 4) for _ in range(3)] for _ in range(3)]
        det = (
            m[0][0] * (m[1][1] * m[2][2] - m[1][2] * m[2][1])
            - m[0][1] * (m[1][0] * m[2][2] - m[1][2] * m[2][0])
            + m[0][2] * (m[1][0] * m[2][1] - m[1][1] * m[2][0])
        )
        return _task(
            "matrices", "number", 3,
            "Вычислите определитель матрицы 3×3.",
            {"given": m, "given_label": "A =", "suffix": "det A ="},
            det,
            [
                "Раскладываем по первой строке: a·M11 − b·M12 + c·M13.",
                "Каждый минор — определитель 2×2 из оставшихся строк и столбцов.",
                "Следите за знаками: + − +.",
            ],
            "Начните с минора элемента a11: вычеркните первую строку и первый столбец.",
        )
    a = [[_rnd_int(rnd, -3, 3) for _ in range(2)] for _ in range(2)]
    b = [[_rnd_int(rnd, -2, 3) for _ in range(2)] for _ in range(2)]
    c = [[_rnd_int(rnd, -2, 3) for _ in range(2)] for _ in range(2)]
    ab = [
        [a[i][0] * b[0][j] + a[i][1] * b[1][j] for j in range(2)]
        for i in range(2)
    ]
    answer = [[ab[i][j] + c[i][j] for j in range(2)] for i in range(2)]
    return _task(
        "matrices", "matrix", 3,
        "Вычислите A·B + C. Ответ — матрица 2×2.",
        {"rows": 2, "cols": 2, "given": a, "given_label": "A =", "given2": b, "given2_label": "B =",
         "given3": c, "given3_label": "C ="},
        answer,
        ["Сначала полностью посчитайте A·B.", "Затем сложите результат с C поэлементно."],
        "Не складывайте A и C до умножения — порядок операций важен.",
    )


def _gen_systems(rnd, d):
    if d == 1:
        x, y = _rnd_int(rnd, -5, 6), _rnd_int(rnd, -5, 6)
        s, t = rnd.choice([(1, 1), (2, 1), (1, 2)])
        e = s * x + t * y
        f = x - y
        return _task(
            "systems", "table", 1,
            f"Решите систему: {s}x + {t}y = {e};  x − y = {f}",
            {"row_labels": ["x", "y"], "column_labels": ["Значение"]},
            [x, y],
            [
                "Из второго уравнения выразите x = y + f.",
                "Подставьте в первое и найдите y.",
                "Вернитесь ко второму уравнению и найдите x.",
            ],
            "Сложите уравнения — одна переменная может сократиться.",
        )
    if d == 2:
        x, y = _rnd_int(rnd, -4, 5), _rnd_int(rnd, -4, 5)
        a, b = rnd.choice([(2, 3), (3, 2), (4, 1), (2, 5)])
        c, dd = rnd.choice([(1, -1), (2, -1), (1, 3), (3, -2)])
        e = a * x + b * y
        f = c * x + dd * y
        return _task(
            "systems", "table", 2,
            f"Решите систему: {a}x + {b}y = {e};  {c}x + {dd}y = {f}",
            {"row_labels": ["x", "y"], "column_labels": ["Значение"]},
            [x, y],
            [
                "Δ = a·d − b·c — определитель системы.",
                "Δx подставляем столбец свободных членов вместо x, затем x = Δx/Δ.",
                "Аналогично y = Δy/Δ и проверяем подстановкой.",
            ],
            "Определитель не равен нулю — решение единственное.",
        )
    x, y, z = _rnd_int(rnd, -3, 4), _rnd_int(rnd, -3, 4), _rnd_int(rnd, -3, 4)
    base = [[2, 1, 1], [1, 3, 1], [1, 1, 4]]
    rhs = [
        base[0][0] * x + base[0][1] * y + base[0][2] * z,
        base[1][0] * x + base[1][1] * y + base[1][2] * z,
        base[2][0] * x + base[2][1] * y + base[2][2] * z,
    ]
    return _task(
        "systems", "table", 3,
        "Решите систему трёх уравнений. Ответ — значения x, y, z по порядку.<br>"
        f"2x + y + z = {rhs[0]};  x + 3y + z = {rhs[1]};  x + y + 4z = {rhs[2]}",
        {"row_labels": ["x", "y", "z"], "column_labels": ["Значение"]},
        [x, y, z],
        [
            "Запишите расширенную матрицу 3×4.",
            "Исключайте переменные по одной: вычитайте ведущую строку из остальных.",
            "После приведения к треугольному виду идите снизу вверх.",
        ],
        "Можно начать с вычитания первого уравнения из второго.",
    )


def _gen_vectors(rnd, d):
    triples = [(3, 4, 5), (6, 8, 10), (5, 12, 13), (8, 15, 17), (7, 24, 25)]
    if d == 1:
        if rnd.random() < 0.5:
            a, b, c = rnd.choice(triples)
            return _task(
                "vectors", "number", 1,
                f"Найдите длину вектора a = ({a}, {b}).",
                {"given": [[a], [b]], "given_label": "a =", "suffix": "|a| ="},
                c,
                ["|a| = √(x² + y²).", f"√({a}² + {b}²) = √{a * a + b * b} = {c}."],
                "Это пифагорова тройка — корень извлекается нацело.",
            )
        ax, ay = _rnd_int(rnd, -4, 5), _rnd_int(rnd, -4, 5)
        bx, by = _rnd_int(rnd, -4, 5), _rnd_int(rnd, -4, 5)
        return _task(
            "vectors", "number", 1,
            f"Найдите скалярное произведение a·b для a = ({ax}, {ay}) и b = ({bx}, {by}).",
            {"suffix": "a·b ="},
            ax * bx + ay * by,
            ["a·b = ax·bx + ay·by.", f"{ax}·{bx} + {ay}·{by} = {ax * bx + ay * by}."],
            "Перемножаем одноимённые координаты и складываем.",
        )
    if d == 2:
        x1, y1 = _rnd_int(rnd, -3, 4), _rnd_int(rnd, -3, 4)
        dx, dy = rnd.choice([(3, 4), (6, 8), (5, 12), (-3, 4), (8, 6)])
        x2, y2 = x1 + dx, y1 + dy
        return _task(
            "vectors", "table", 2,
            f"Найдите координаты вектора AB, если A({x1}, {y1}) и B({x2}, {y2}).",
            {"row_labels": ["x", "y"], "column_labels": ["Координата"]},
            [dx, dy],
            ["AB = B − A.", f"x: {x2} − ({x1}) = {dx}.", f"y: {y2} − ({y1}) = {dy}."],
            "Из координат конца вычитаем координаты начала.",
        )
    ax, ay = rnd.choice([(2, 1), (3, 1), (1, 2), (4, 2), (1, 3)])
    bx, by = rnd.choice([(1, 2), (2, 1), (3, 4), (4, 3), (2, 5)])
    area2 = abs(ax * by - ay * bx)
    area = area2 / 2
    return _task(
        "vectors", "number", 3,
        f"Найдите площадь треугольника, построенного на векторах a = ({ax}, {ay}) и b = ({bx}, {by}).",
        {"suffix": "S ="},
        area,
        [
            "Модуль векторного произведения на плоскости: |ax·by − ay·bx|.",
            f"|{ax}·{by} − {ay}·{bx}| = {area2}.",
            f"Площадь треугольника вдвое меньше: {_num(area)}.",
        ],
        "Сначала считайте площадь параллелограмма, затем разделите на 2.",
    )


def _gen_derivatives(rnd, d):
    if d == 1:
        n = rnd.randint(2, 4)
        a = rnd.randint(1, 5)
        x0 = rnd.randint(1, 4)
        ans = a * n * x0 ** (n - 1)
        graph = build_graph(f"{a}*x^{n}", 0, max(4, x0 + 1), lambda x, a=a, n=n: a * x ** n, asks=[x0])
        return _task(
            "derivatives", "number", 1,
            f"f(x) = {a}x^{n}. Найдите f′({x0}). На графике отмечена точка x = {x0}.",
            {"suffix": f"f′({x0}) =", "graph": graph},
            ans,
            [f"f′(x) = {a}·{n}·x^{n - 1} = {a * n}x^{n - 1}.", f"Подставляем x = {x0}: {ans}."],
            "Степень уменьшается на единицу, коэффициент выносится вперёд.",
        )
    if d == 2:
        a = rnd.randint(1, 4)
        b = _rnd_int(rnd, -5, 5)
        c = _rnd_int(rnd, -4, 4)
        x0 = rnd.choice([-2, -1, 1, 2, 3])
        k = 2 * a * x0 + b
        fval = a * x0 ** 2 + b * x0 + c
        return _task(
            "derivatives", "table", 2,
            f"Для f(x) = {a}x² {'+' if b >= 0 else '−'} {abs(b)}x {'+' if c >= 0 else '−'} {abs(c)} "
            f"составьте уравнение касательной в точке x₀ = {x0}. Укажите k и b.",
            {"row_labels": ["k", "b"], "column_labels": ["Касательная y = kx + b"]},
            [k, fval - k * x0],
            [
                f"f′(x) = {2 * a}x {'+' if b >= 0 else '−'} {abs(b)}, значит k = f′({x0}) = {k}.",
                f"f({x0}) = {fval} — точка касания.",
                f"b = f(x₀) − k·x₀ = {fval} − {k}·({x0}) = {fval - k * x0}.",
            ],
            "k — это производная в точке, b находится из прохождения через точку касания.",
        )
    a = rnd.randint(2, 4)
    n = rnd.randint(3, 5)
    x0 = rnd.choice([-2, -1, 1, 2])
    ans = a * n * (n - 1) * x0 ** (n - 2)
    graph = build_graph(f"{a}*x^{n}", -3, 3, lambda x, a=a, n=n: a * x ** n, asks=[x0])
    return _task(
        "derivatives", "number", 3,
        f"f(x) = {a}x^{n}. Найдите f″({x0}) — вторую производную в точке.",
        {"suffix": f"f″({x0}) =", "graph": graph},
        ans,
        [
            f"f′(x) = {a * n}x^{n - 1}.",
            f"f″(x) = {a * n * (n - 1)}x^{n - 2}.",
            f"Подставляем x = {x0}: {ans}.",
        ],
        "Дифференцируйте дважды, каждый раз уменьшая степень.",
    )


def _gen_integrals(rnd, d):
    if d == 1:
        n = rnd.randint(1, 3)
        a = rnd.choice([n + 1, 2 * (n + 1), 3 * (n + 1)])
        b = rnd.choice([1, 2])
        ans = a / (n + 1) * b ** (n + 1)
        graph = build_graph(f"{a}*x^{n}", 0, b, lambda x, a=a, n=n: a * x ** n)
        return _task(
            "integrals", "number", 1,
            f"Вычислите ∫₀^{b} {a}x^{n} dx. Заштрихованная область — искомая площадь.",
            {"suffix": "Значение интеграла =", "graph": graph},
            ans,
            [f"F(x) = {a}/{n + 1} · x^{n + 1}.", f"F({b}) − F(0) = {_num(ans)}."],
            "Степень увеличивается на единицу, делим на новую степень.",
        )
    if d == 2:
        a = rnd.choice([3, 6, 9])
        b = rnd.choice([2, 4, 6])
        c = rnd.choice([3, 6])
        ans = a / 3 + b / 2 + c
        graph = build_graph(
            "a*x^2+b*x+c", 0, 1,
            lambda x, a=a, b=b, c=c: a * x ** 2 + b * x + c,
        )
        return _task(
            "integrals", "number", 2,
            f"Вычислите ∫₀¹ ({a}x² + {b}x + {c}) dx.",
            {"suffix": "Значение интеграла =", "graph": graph},
            ans,
            [
                f"F(x) = {_num(a / 3)}x³ + {_num(b / 2)}x² + {c}x.",
                "F(1) − F(0) = сумма коэффициентов первообразной.",
                f"Ответ: {_num(ans)}.",
            ],
            "Интеграл суммы — сумма интегралов каждого слагаемого.",
        )
    a = rnd.choice([2, 3, 4, 5])
    ans = a * math.log(2)
    graph = build_graph(f"{a}/x", 1, 2, lambda x, a=a: a / x)
    return _task(
        "integrals", "number", 3,
        f"Вычислите ∫₁² {a}/x dx. Ответ округлите до сотых.",
        {"suffix": "∫₁² =", "graph": graph},
        round(ans, 2),
        [f"Первообразная: {a}·ln x.", f"{a}(ln 2 − ln 1) = {a}·ln 2 ≈ {_num(round(ans, 2))}."],
        "ln 1 = 0, поэтому остаётся только ln 2 ≈ 0.693.",
    )


def _gen_probability(rnd, d):
    if d == 1:
        n = rnd.choice([2, 3, 4])
        k = rnd.randint(0, n)
        p = math.comb(n, k) / 2 ** n
        return _task(
            "probability", "number", 1,
            f"Монету бросают {n} раза. Найдите вероятность ровно {k} орлов. Ответ — число от 0 до 1.",
            {"suffix": "P ="},
            p,
            [
                f"Всего исходов 2^{n} = {2 ** n}.",
                f"Благоприятных: C({n}, {k}) = {math.comb(n, k)}.",
                f"P = {math.comb(n, k)}/{2 ** n} = {_num(p)}.",
            ],
            "Каждый набор орлов и решек равновероятен.",
        )
    if d == 2:
        n = rnd.randint(4, 7)
        k = rnd.randint(1, min(3, n))
        total = math.comb(n, k)
        without_special = math.comb(n - 1, k) if n - 1 >= k else 0
        p = 1 - (without_special / total) if total else 0
        return _task(
            "probability", "number", 2,
            f"Из {n} деталей выбирают {k}. Найдите вероятность, что среди выбранных есть хотя бы одна "
            "«особая», если особая ровно одна. Ответ — число от 0 до 1.",
            {"suffix": "P ="},
            round(p, 4),
            [
                f"Всего способов выбрать {k} из {n}: C({n}, {k}) = {total}.",
                f"Способов выбрать только неособые детали: C({n - 1}, {k}) = {without_special}.",
                f"Искомая вероятность = 1 − {without_special}/{total} = {round(p, 4)}.",
            ],
            "Считайте через противоположное событие: «особой нет».",
        )
    n = 3
    p = rnd.choice([0.5, 0.25, 0.2])
    rows = [round(math.comb(n, k) * p ** k * (1 - p) ** (n - k), 4) for k in range(n + 1)]
    return _task(
        "probability", "table", 3,
        f"Стрелок попадает с вероятностью p = {p}. Сделано {n} выстрела. "
        "Заполните закон распределения числа попаданий X = 0, 1, 2, 3.",
        {"row_labels": ["P(X=0)", "P(X=1)", "P(X=2)", "P(X=3)"], "column_labels": ["Вероятность"]},
        rows,
        [
            "Формула Бернулли: C(n, k)·pᵏ·(1−p)ⁿ⁻ᵏ.",
            "Считайте по одному k, начиная с 0.",
            "Сумма вероятностей должна равняться 1.",
        ],
        "P(X=0) = (1−p)³ — самый простой первый шаг.",
    )


def _gen_statistics(rnd, d):
    data = [_rnd_int(rnd, 1, 15) for _ in range(rnd.choice([4, 5, 6]))]
    if d == 1:
        mean = sum(data) / len(data)
        return _task(
            "statistics", "number", 1,
            "Найдите среднее значение выборки: " + ", ".join(str(v) for v in data) + ".",
            {"suffix": "Среднее =", "data": data},
            round(mean, 2),
            [f"Сумма = {sum(data)}.", f"Количество = {len(data)}.", f"Среднее = {_num(round(mean, 2))}."],
            "Сложите все значения и разделите на их количество.",
        )
    ordered = sorted(data)
    n = len(ordered)
    median = ordered[n // 2] if n % 2 else (ordered[n // 2 - 1] + ordered[n // 2]) / 2
    mean = sum(data) / n
    if d == 2:
        return _task(
            "statistics", "table", 2,
            "По выборке заполните сводку: среднее, медиана, размах.",
            {"row_labels": ["Среднее", "Медиана", "Размах"], "column_labels": ["Значение"], "data": data},
            [round(mean, 2), round(median, 2), max(data) - min(data)],
            [
                f"Сумма = {sum(data)}, среднее = {_num(round(mean, 2))}.",
                f"Отсортированная выборка: {', '.join(str(v) for v in ordered)}.",
                f"Медиана = {_num(round(median, 2))}, размах = {max(data)} − {min(data)} = {max(data) - min(data)}.",
            ],
            "Медиана — центр упорядоченной выборки; при чётном n берите полусумму двух центральных.",
        )
    var = sum((v - mean) ** 2 for v in data) / n
    std = math.sqrt(var)
    return _task(
        "statistics", "table", 3,
        "По выборке заполните сводку: среднее, дисперсия, стандартное отклонение. Округлите до сотых.",
        {"row_labels": ["Среднее", "Дисперсия", "Ст. отклонение"], "column_labels": ["Значение"], "data": data},
        [round(mean, 2), round(var, 2), round(std, 2)],
        [
            f"Среднее = {_num(round(mean, 2))}.",
            "Дисперсия — средний квадрат отклонения каждого значения от среднего.",
            f"σ² = {_num(round(var, 2))}, σ = √σ² = {_num(round(std, 2))}.",
        ],
        "Сначала найдите среднее, затем возводите отклонения в квадрат.",
    )


GENERATORS = {
    "matrices": _gen_matrices,
    "systems": _gen_systems,
    "vectors": _gen_vectors,
    "derivatives": _gen_derivatives,
    "integrals": _gen_integrals,
    "probability": _gen_probability,
    "statistics": _gen_statistics,
}


def generate_task(slug, difficulty, seed=None):
    """Создаёт задание темы нужной сложности."""
    topic = TOPIC_MAP.get(slug)
    if not topic:
        return None
    difficulty = max(1, min(3, int(difficulty or 1)))
    rnd = random.Random(seed)
    task = GENERATORS[slug](rnd, difficulty)
    task["key"] = f"{slug}-{difficulty}-{rnd.randint(100000, 999999)}"
    return task


# --------------------------------------------------------------------------
# Прогресс и адаптивность
# --------------------------------------------------------------------------

def _progress_row(conn, user_id, slug):
    return conn.execute(
        "SELECT * FROM learn_topic_progress WHERE user_id = ? AND topic_slug = ?",
        (user_id, slug),
    ).fetchone()


def get_topic_progress(conn, user_id, slug):
    row = _progress_row(conn, user_id, slug)
    if not row:
        return {
            "level": 1,
            "level_label": LEVELS[1],
            "mastery": 0,
            "attempts": 0,
            "solved": 0,
            "streak": 0,
            "correct_streak": 0,
            "wrong_streak": 0,
            "last_day": None,
            "next_level_in": 3,
        }
    last = conn.execute(
        "SELECT is_correct FROM learn_task_log WHERE user_id = ? AND topic_slug = ? "
        "ORDER BY id DESC LIMIT 12",
        (user_id, slug),
    ).fetchall()
    mastery = round(sum(1 for r in last if r["is_correct"]) / len(last) * 100) if last else 0
    level = row["level"] or 1
    correct_streak = row["correct_streak"] or 0
    return {
        "level": level,
        "level_label": LEVELS.get(level, LEVELS[1]),
        "mastery": mastery,
        "attempts": row["attempts"] or 0,
        "solved": row["solved"] or 0,
        "streak": row["day_streak"] or 0,
        "correct_streak": correct_streak,
        "wrong_streak": row["wrong_streak"] or 0,
        "last_day": row["last_day"],
        "next_level_in": max(0, 3 - correct_streak) if level < 3 else 0,
    }


def all_progress(conn, user_id):
    rows = {r["topic_slug"]: r for r in conn.execute(
        "SELECT * FROM learn_topic_progress WHERE user_id = ?", (user_id,)
    ).fetchall()}
    # One query for every topic's recent answers instead of one per topic.
    # The old loop issued up to len(TOPICS) SELECTs on this page. The
    # per-topic LIMIT 12 is kept on the server side with ROW_NUMBER() so
    # large logs are not shipped to the app just to be cut down again.
    recent = {}
    for r in conn.execute(
        "SELECT topic_slug, is_correct FROM ("
        "SELECT topic_slug, is_correct, "
        "ROW_NUMBER() OVER (PARTITION BY topic_slug ORDER BY id DESC) AS rn "
        "FROM learn_task_log WHERE user_id = ?"
        ") ranked WHERE rn <= 12", (user_id,)
    ).fetchall():
        recent.setdefault(r["topic_slug"], []).append(r)
    out = {}
    for topic in TOPICS:
        slug = topic["slug"]
        row = rows.get(slug)
        if not row:
            # get_topic_progress() would run two more SELECTs for this
            # topic; the recent-answers query above already has the data.
            last = recent.get(slug, [])
            mastery = round(sum(1 for r in last if r["is_correct"]) / len(last) * 100) if last else 0
            out[slug] = {
                "level": 1,
                "level_label": LEVELS[1],
                "mastery": mastery,
                "attempts": 0,
                "solved": 0,
                "streak": 0,
                "correct_streak": 0,
                "wrong_streak": 0,
                "last_day": None,
                "next_level_in": 3,
            }
            continue
        last = recent.get(slug, [])
        mastery = round(sum(1 for r in last if r["is_correct"]) / len(last) * 100) if last else 0
        level = row["level"] or 1
        out[slug] = {
            "level": level,
            "level_label": LEVELS.get(level, LEVELS[1]),
            "mastery": mastery,
            "attempts": row["attempts"] or 0,
            "solved": row["solved"] or 0,
            "streak": row["day_streak"] or 0,
            "correct_streak": row["correct_streak"] or 0,
            "wrong_streak": row["wrong_streak"] or 0,
            "last_day": row["last_day"],
            "next_level_in": max(0, 3 - (row["correct_streak"] or 0)) if level < 3 else 0,
        }
    return out


def record_task_result(conn, user_id, task, is_correct):
    """Пишет попытку и пересчитывает уровень темы.

    Логика усложнения: три верных ответа подряд повышают уровень, два неверных
    подряд — понижают. Так нагрузка подстраивается под реальные действия
    пользователя, а не под общий процент.
    """
    slug = task["topic"]
    today = date.today().isoformat()
    row = _progress_row(conn, user_id, slug)
    if row:
        level = row["level"] or 1
        solved = row["solved"] or 0
        attempts = row["attempts"] or 0
        correct_streak = row["correct_streak"] or 0
        wrong_streak = row["wrong_streak"] or 0
        day_streak = row["day_streak"] or 0
        last_day = row["last_day"]
    else:
        level, solved, attempts = 1, 0, 0
        correct_streak, wrong_streak, day_streak, last_day = 0, 0, 0, None

    attempts += 1
    if is_correct:
        solved += 1
        correct_streak += 1
        wrong_streak = 0
        if correct_streak >= 3 and level < 3:
            level += 1
            correct_streak = 0
    else:
        correct_streak = 0
        wrong_streak += 1
        if wrong_streak >= 2 and level > 1:
            level -= 1
            wrong_streak = 0

    yesterday = (date.today() - timedelta(days=1)).isoformat()
    if last_day != today:
        day_streak = (day_streak + 1) if last_day == yesterday else 1

    conn.execute(
        """
        INSERT INTO learn_topic_progress
            (user_id, topic_slug, level, solved, attempts, correct_streak, wrong_streak,
             day_streak, last_day, updated_at)
        VALUES (?,?,?,?,?,?,?,?,?,?)
        ON CONFLICT(user_id, topic_slug) DO UPDATE SET
            level=excluded.level, solved=excluded.solved, attempts=excluded.attempts,
            correct_streak=excluded.correct_streak, wrong_streak=excluded.wrong_streak,
            day_streak=excluded.day_streak, last_day=excluded.last_day,
            updated_at=excluded.updated_at
        """,
        (user_id, slug, level, solved, attempts, correct_streak, wrong_streak,
         day_streak, today, datetime.now().isoformat(timespec="seconds")),
    )
    conn.execute(
        "INSERT INTO learn_task_log (user_id, topic_slug, task_key, task_kind, difficulty, "
        "is_correct, prompt, answer_json, expected_json, day, created_at) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
        (
            user_id, slug, task["key"], task["kind"], task["difficulty"],
            1 if is_correct else 0, task["prompt"][:500],
            json.dumps(task.get("given_answer")), json.dumps(task["answer"]),
            today, datetime.now().isoformat(timespec="seconds"),
        ),
    )
    conn.commit()
    return get_topic_progress(conn, user_id, slug)


# --------------------------------------------------------------------------
# Проверка ответа
# --------------------------------------------------------------------------

def normalize(value):
    if isinstance(value, (int, float)):
        return round(float(value), 6)
    return str(value).strip().lower()


def check_answer(task, given):
    """Сверяет ответ любой формы: число, матрица, таблица, строка."""
    expected = task["answer"]
    kind = task["kind"]
    if kind == "number":
        return _close(parse_num(given), parse_num(expected))
    if kind == "matrix":
        rows = task["spec"].get("rows", len(expected))
        cols = task["spec"].get("cols", len(expected[0]) if expected else 0)
        for r in range(rows):
            for c in range(cols):
                cell = given[r][c] if r < len(given) and c < len(given[r]) else None
                if not _close(parse_num(cell), parse_num(expected[r][c])):
                    return False
        return True
    if kind in ("table", "graph"):
        if not isinstance(given, (list, tuple)) or len(given) != len(expected):
            return False
        for cand, exp in zip(given, expected):
            if not _close(parse_num(cand), parse_num(exp)):
                return False
        return True
    if kind == "choice":
        return normalize(given) == normalize(expected)
    return normalize(given) == normalize(expected)


def extract_answer(kind, spec, form):
    """Достаёт ответ из формы. Работает и без JS, и с JSON-полем ``answer``."""
    if kind == "matrix":
        rows = spec.get("rows", 1)
        cols = spec.get("cols", 1)
        return [
            [form.get(f"cell_{r}_{c}", "") for c in range(cols)]
            for r in range(rows)
        ]
    if kind in ("table", "graph"):
        count = len(spec.get("row_labels") or []) or len(spec.get("asks") or [])
        if kind == "graph":
            count = len(spec.get("asks") or [])
        return [form.get(f"row_{i}", "") for i in range(count)]
    return form.get("value", "")


# --------------------------------------------------------------------------
# Персональный план на день
# --------------------------------------------------------------------------

def _daily_payload(conn, user_id, day, progress):
    rnd = random.Random(f"{user_id}:{day}")
    ranked = sorted(
        TOPICS,
        key=lambda t: (
            progress.get(t["slug"], {}).get("mastery", 0),
            progress.get(t["slug"], {}).get("attempts", 0),
            t["slug"],
        ),
    )
    overall = round(
        sum(progress.get(t["slug"], {}).get("mastery", 0) for t in TOPICS) / len(TOPICS)
    )
    picks = []
    used = set()

    def add(topic, slot, difficulty=None):
        if topic["slug"] in used:
            return
        used.add(topic["slug"])
        level = difficulty or progress.get(topic["slug"], {}).get("level", 1)
        task = generate_task(topic["slug"], level, seed=rnd.random())
        task["slot"] = slot
        task["done"] = False
        task["correct"] = None
        picks.append(task)

    add(ranked[0], "Слабое место")
    add(ranked[1], "Слабое место")
    attempted = [t for t in TOPICS if progress.get(t["slug"], {}).get("attempts", 0) > 0]
    if attempted:
        review = sorted(
            attempted,
            key=lambda t: progress.get(t["slug"], {}).get("last_day") or "",
        )[0]
        add(review, "Повторение")
    else:
        add(ranked[2], "Новая тема")
    if overall >= 55:
        best = ranked[-1]
        add(best, "Вызов", difficulty=min(3, progress.get(best["slug"], {}).get("level", 1) + 1))
    else:
        add(ranked[3] if len(ranked) > 3 else ranked[0], "Закрепление")
    while len(picks) < 4:
        add(ranked[len(picks) % len(ranked)], "Закрепление")
    return {"day": day, "overall": overall, "tasks": picks}


def get_daily(conn, user_id, day=None, progress=None):
    day = day or date.today().isoformat()
    row = conn.execute(
        "SELECT * FROM learn_daily WHERE user_id = ? AND day = ?", (user_id, day)
    ).fetchone()
    if row:
        try:
            return json.loads(row["payload_json"])
        except (TypeError, ValueError):
            pass
    progress = progress if progress is not None else all_progress(conn, user_id)
    payload = _daily_payload(conn, user_id, day, progress)
    conn.execute(
        "INSERT OR REPLACE INTO learn_daily (user_id, day, payload_json, created_at) VALUES (?,?,?,?)",
        (user_id, day, json.dumps(payload, ensure_ascii=False), datetime.now().isoformat(timespec="seconds")),
    )
    conn.commit()
    return payload


def save_daily(conn, user_id, day, payload):
    conn.execute(
        "UPDATE learn_daily SET payload_json = ? WHERE user_id = ? AND day = ?",
        (json.dumps(payload, ensure_ascii=False), user_id, day),
    )
    conn.commit()


def daily_summary(conn, user_id, progress=None):
    payload = get_daily(conn, user_id, progress=progress)
    tasks = payload.get("tasks", [])
    return {
        "day": payload["day"],
        "overall": payload.get("overall", 0),
        "total": len(tasks),
        "done": sum(1 for t in tasks if t.get("done")),
        "correct": sum(1 for t in tasks if t.get("correct")),
        "next": next((t for t in tasks if not t.get("done")), None),
    }


def topic_stats(conn, user_id, slug, limit=8):
    rows = conn.execute(
        "SELECT * FROM learn_task_log WHERE user_id = ? AND topic_slug = ? ORDER BY id DESC LIMIT ?",
        (user_id, slug, limit),
    ).fetchall()
    return [dict(r) for r in rows]


def recent_tasks(conn, user_id, limit=8):
    rows = conn.execute(
        "SELECT * FROM learn_task_log WHERE user_id = ? ORDER BY id DESC LIMIT ?",
        (user_id, limit),
    ).fetchall()
    out = []
    for row in rows:
        item = dict(row)
        item["topic_title"] = TOPIC_MAP.get(row["topic_slug"], {}).get("title", row["topic_slug"])
        item["topic_icon"] = TOPIC_MAP.get(row["topic_slug"], {}).get("icon", "•")
        out.append(item)
    return out


def overall_streak(conn, user_id):
    """Дни занятий подряд по любым заданиям учебного пути."""
    rows = conn.execute(
        "SELECT DISTINCT day FROM learn_task_log WHERE user_id = ? AND day IS NOT NULL ORDER BY day DESC",
        (user_id,),
    ).fetchall()
    days = {r["day"] for r in rows if r["day"]}
    if not days:
        return 0
    cursor = date.today()
    if cursor.isoformat() not in days:
        cursor -= timedelta(days=1)
    streak = 0
    while cursor.isoformat() in days:
        streak += 1
        cursor -= timedelta(days=1)
    return streak


def due_review_count(conn, user_id):
    row = conn.execute(
        "SELECT COUNT(*) FROM srs_cards WHERE user_id = ? AND next_review <= ?",
        (user_id, date.today().isoformat()),
    ).fetchone()
    return row[0] if row else 0


def ensure_review_card(conn, user_id, task):
    """Ошибка в задании становится SRS-карточкой для интервального повторения."""
    prompt = re.sub(r"<[^>]+>", " ", str(task.get("prompt", "")))
    prompt = re.sub(r"\s+", " ", prompt).strip()[:300]
    if not prompt:
        return
    back = "Правильный ответ: " + json.dumps(task.get("answer"), ensure_ascii=False)
    steps = task.get("steps") or []
    if steps:
        back += "\n" + steps[0]
    conn.execute(
        "INSERT OR IGNORE INTO srs_cards (user_id, item_key, front, back, next_review) VALUES (?,?,?,?,?)",
        (user_id, f"learn:{task.get('topic')}:{task.get('kind')}", prompt, back, date.today().isoformat()),
    )
    conn.commit()


def report_data(conn, user_id):
    """Реальные данные пользователя для персонального PDF-отчёта."""
    progress = all_progress(conn, user_id)
    topics = []
    for topic in TOPICS:
        p = progress.get(topic["slug"], {})
        topics.append({
            "title": topic["title"],
            "mastery": p.get("mastery", 0),
            "level": p.get("level_label", LEVELS[1]),
            "solved": p.get("solved", 0),
            "attempts": p.get("attempts", 0),
        })
    overall = round(sum(t["mastery"] for t in topics) / len(topics)) if topics else 0
    totals = conn.execute(
        "SELECT COUNT(*) AS attempts, COALESCE(SUM(is_correct), 0) AS solved "
        "FROM learn_task_log WHERE user_id = ?", (user_id,)
    ).fetchone()
    tests = [dict(r) for r in conn.execute(
        """SELECT a.score, a.max_score, a.passed, a.finished_at, t.title
           FROM learning_attempts a JOIN learning_tests t ON t.id = a.test_id
           WHERE a.user_id = ? ORDER BY a.id DESC LIMIT 6""",
        (user_id,),
    ).fetchall()]
    passed = conn.execute(
        "SELECT COUNT(DISTINCT test_id) FROM learning_attempts WHERE user_id = ? AND passed = 1",
        (user_id,),
    ).fetchone()[0]
    cert = conn.execute("SELECT certified_at FROM users WHERE id = ?", (user_id,)).fetchone()
    daily = daily_summary(conn, user_id, progress)
    return {
        "overall": overall,
        "topics": topics,
        "task_attempts": totals["attempts"] if totals else 0,
        "tasks_solved": totals["solved"] if totals else 0,
        "tests": tests,
        "tests_passed": passed or 0,
        "streak": overall_streak(conn, user_id),
        "daily_done": daily["done"],
        "daily_total": daily["total"],
        "certified_at": cert["certified_at"] if cert else None,
        "date_label": date.today().strftime("%d.%m.%Y"),
    }
