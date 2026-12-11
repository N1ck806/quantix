"""Automatic higher-mathematics tests.

Every task returns already prepared choices: the user presses one ready
answer and typing brackets or fractions by hand is never needed.
"""

import math
import random
from fractions import Fraction

LEVELS = ("easy", "medium", "hard")


def _F(value):
    """Format a Fraction/int as a short ready string (no spaces needed)."""
    if isinstance(value, Fraction):
        if value.denominator == 1:
            return str(value.numerator)
        return f"{value.numerator}/{value.denominator}"
    return str(value)


def _numeric_options(correct, rng):
    """Four ready choices: one correct, three plausible wrong numbers."""
    seen = {correct}
    out = [correct]
    tries = 0
    while len(out) < 4 and tries < 80:
        tries += 1
        if isinstance(correct, Fraction) or (isinstance(correct, int) and rng.random() < 0.35):
            step = rng.choice([1, 2, 3, Fraction(1, 2), Fraction(1, 3), -1, -2])
            cand = correct + step
        else:
            cand = correct + rng.choice([-5, -3, -2, -1, 1, 2, 3, 5, 7])
        if cand not in seen:
            seen.add(cand)
            out.append(cand)
    rng.shuffle(out)
    return [_F(x) for x in out], _F(correct)


def _text_options(correct, wrongs, rng):
    pool = [correct] + [w for w in wrongs if w != correct]
    uniq = list(dict.fromkeys(pool))
    while len(uniq) < 4:
        uniq.append("нет правильного ответа")
    opts = uniq[:4]
    # move correct away from obvious first position sometimes
    rng.shuffle(opts)
    return opts, correct


# ---------------------------------------------------------------- tasks
# Each task: (question_text, correct_answer_string, options_list)

def _t_det2(diff, rng):
    lim = {"easy": 4, "medium": 6, "hard": 9}[diff]
    a, b, c, d = (rng.randint(-lim, lim) for _ in range(4))
    return (f"det [[{a}, {b}], [{c}, {d}]] = ?", *_numeric_options(a * d - b * c, rng))


def _t_trace(diff, rng):
    lim = {"easy": 5, "medium": 8, "hard": 12}[diff]
    if diff == "easy":
        a, d = rng.randint(-lim, lim), rng.randint(-lim, lim)
        return (f"tr A для A = [[{a}, *], [*, {d}]] (след) = ?", *_numeric_options(a + d, rng))
    a, b, c, d, e, f = (rng.randint(-lim, lim) for _ in range(6))
    return (f"tr A для A = [[{a},{b},{c}],[{d},{e},{f}],[{c},{d},{e}]] = ?", *_numeric_options(a + e + e, rng))


def _t_rank2(diff, rng):
    if diff == "easy":
        k = rng.randint(2, 4)
        a, b = rng.randint(-4, 4), rng.randint(-4, 4)
        return (f"Ранг матрицы [[{a}, {b}], [{k * a}, {k * b}]] = ?", *_numeric_options(1, rng))
    lim = {"medium": 4, "hard": 7}[diff]
    while True:
        a, b, c, d = (rng.randint(-lim, lim) for _ in range(4))
        det = a * d - b * c
        if det != 0:
            return (f"Ранг матрицы [[{a}, {b}], [{c}, {d}]] = ?", *_numeric_options(2, rng))


def _t_det3(diff, rng):
    while True:
        m = [[rng.randint(-3, 3) for _ in range(3)] for _ in range(3)]
        det = (m[0][0] * (m[1][1] * m[2][2] - m[1][2] * m[2][1])
               - m[0][1] * (m[1][0] * m[2][2] - m[1][2] * m[2][0])
               + m[0][2] * (m[1][0] * m[2][1] - m[1][1] * m[2][0]))
        if diff == "easy" and abs(det) > 30:
            continue
        rows = ", ".join("[" + ", ".join(str(x) for x in r) + "]" for r in m)
        return (f"det [[{rows}]] = ?", *_numeric_options(det, rng))


def _t_inv_det(diff, rng):
    return _t_det2(diff, rng)


def _t_eigen2(diff, rng):
    # symmetric-ish matrix with known integer eigenvalues: [[p+q,0],[0,p-q]] rotated by swap
    p = rng.randint(-3, 5)
    q = rng.randint(1, 4)
    l1, l2 = p + q, p - q
    if rng.random() < 0.5:
        text = f"Собственные значения диагональной матрицы diag({l1}, {l2}). Наименьшее = ?"
    else:
        text = f"Матрица [[{l1}, 0], [0, {l2}]]. Наименьшее собственное значение = ?"
    return (text, *_numeric_options(min(l1, l2), rng))


def _t_solve2(diff, rng):
    while True:
        a, b, c, d = (rng.randint(-5, 5) for _ in range(4))
        det = a * d - b * c
        if det == 0:
            continue
        x = rng.randint(-4, 4)
        y = rng.randint(-4, 4)
        e = a * x + b * y
        f = c * x + d * y
        return (
            f"Система: {a}x + {b}y = {e}; {c}x + {d}y = {f}. Чему равен x?",
            *_numeric_options(x, rng),
        )


def _t_rank3(diff, rng):
    if diff == "easy":
        return _t_rank2("easy", rng)
    # matrix with proportional rows -> rank <= 2; make second row a multiple
    while True:
        r1 = [rng.randint(-4, 4) for _ in range(3)]
        k = rng.randint(2, 3)
        r2 = [k * v for v in r1]
        r3 = [rng.randint(-4, 4) for _ in range(3)]
        # rank is 2 unless r3 is also proportional
        if r3 != r1 and all(v != 0 for v in r1):
            rows = ", ".join("[" + ", ".join(str(x) for x in r) + "]" for r in (r1, r2, r3))
            return (f"Ранг матрицы [[{rows}]] = ?", *_numeric_options(2, rng))


def _pow(diff):
    return {"easy": 2, "medium": 3, "hard": 4}[diff]


def _t_limit(diff, rng):
    if diff == "easy":
        x = rng.randint(1, 9)
        a = rng.randint(2, 6)
        b = rng.randint(-5, 9)
        return (f"lim (x→{x}) ({a}x + {b}) = ?", *_numeric_options(a * x + b, rng))
    if diff == "medium":
        a, b, c = rng.randint(1, 6), rng.randint(-8, 8), rng.randint(-6, 6)
        x = rng.randint(1, 7)
        return (f"lim (x→{x}) ({a}x² + {b}x + {c}) = ?", *_numeric_options(a * x * x + b * x + c, rng))
    a = rng.randint(1, 5)
    x = rng.randint(1, 5)
    b = rng.randint(-5, 5)
    return (f"lim (x→{x}) ({a}x³ + 2x² − x + {b}) = ?", *_numeric_options(a * x ** 3 + 2 * x * x - x + b, rng))


def _t_deriv(diff, rng):
    n = _pow(diff) + rng.choice([0, 1])
    a = rng.randint(1, 6)
    x = rng.randint(1, 4)
    ans = a * n * x ** (n - 1)
    return (f"f(x) = {a}x^{n}. Чему равно f'({x})?", *_numeric_options(ans, rng))


def _t_deriv_poly(diff, rng):
    a, b, c = rng.randint(1, 5), rng.randint(-6, 6), rng.randint(-5, 5)
    k = {"easy": 2, "medium": 3, "hard": 4}[diff]
    x = rng.randint(1, 4)
    ans = a * k * x ** (k - 1) + b
    return (f"f(x) = {a}x^{k} + {b}x + {c}. Чему равно f'({x})?", *_numeric_options(ans, rng))


def _t_deriv_product(diff, rng):
    a, b = rng.randint(2, 5), rng.randint(1, 4)
    x = rng.randint(1, 3)
    # (a*x^2)*(x) -> derivative of a x^3 at x
    ans = 3 * a * x * x
    return (f"(uv)' для u = {a}x², v = x в точке x = {x}: значение производной произведения = ?", *_numeric_options(ans, rng))


def _t_deriv_exp(diff, rng):
    a = rng.randint(1, 9)
    b = rng.randint(-3, 3)
    x = rng.randint(0, 3)
    sign = f"+{b}" if b > 0 else f"{b}" if b < 0 else ""
    exp_at = a * x + b
    correct = f"{a}·e^({a}x{sign})"
    wrongs = [
        f"e^({a}x{sign})",
        f"{a}·x·e^({a}x{sign})",
        f"{a}·e^({a}x{sign}+1)",
    ]
    text = f"f(x) = e^({a}x{sign}). Какая формула у f'(x)?"
    return (text, *_text_options(correct, wrongs, rng))


def _t_integral(diff, rng):
    a = rng.choice([3, 6, 9, 12, 15, 18]) if diff != "easy" else rng.choice([3, 6, 9, 12, 15])
    b = rng.choice([2, 4, 6, 8, 10])
    ans = Fraction(a, 3) + Fraction(b, 2)
    return (f"∫₀¹ ({a}x² + {b}x) dx = ?", *_numeric_options(ans, rng))


def _t_integral_pow(diff, rng):
    n = _pow(diff)
    a = (n + 1) * rng.randint(1, 9)
    ans = Fraction(a, n + 1)
    return (f"∫₀¹ {a}x^{n} dx = ?", *_numeric_options(ans, rng))


def _t_integral_bounds(diff, rng):
    lo = rng.randint(0, 2)
    hi = lo + rng.randint(1, 3)
    a = (hi - lo) * rng.randint(1, 4)
    ans = Fraction(a * (hi ** 2 - lo ** 2), 2)
    return (f"∫ от {lo} до {hi} {a}x dx = ?", *_numeric_options(ans, rng))


def _t_extremum(diff, rng):
    b = rng.randint(-12, 12)
    x0 = Fraction(-b, 2)
    if diff == "easy":
        return (f"f(x) = x² + {b}x. В какой точке x минимум параболы?", *_numeric_options(x0, rng))
    val = x0 * x0 + b * x0
    return (f"f(x) = x² + {b}x. Чему равно минимальное значение f?", *_numeric_options(val, rng))


def _t_tangent(diff, rng):
    a = rng.randint(1, 4)
    x0 = rng.randint(1, 3)
    slope = 2 * a * x0
    return (f"f(x) = {a}x². Чему равен наклон касательной (f') в точке x = {x0}?", *_numeric_options(slope, rng))


def _t_series(diff, rng):
    if diff == "easy":
        a = rng.randint(2, 5)
        k = rng.randint(1, 6)
        return (f"Что делает ряд 1/{k} + 1/{k + 1} + 1/{k + 2} + ... при n → ∞? (гармонический хвост)", *_text_options(
            "расходится", ["сходится к 1", "сходится к 2", "равен 0"], rng))
    if diff == "medium":
        r_num = rng.randint(1, 3)
        return (f"Геометрический ряд с отношением q = {r_num}/4. Ряд сходится?", *_text_options(
            "да, |q| < 1", ["нет, |q| ≥ 1", "только при n чётном", "неизвестно"], rng))
    return ("Ряд ∑ (−1)ⁿ/n (знакочередующийся). Он ...?" + (f" Начните тест с оценки aₙ = 1/{rng.randint(2, 9)} для Лейбница." if rng.random() < 0.5 else ""), *_text_options(
        "сходится по Лейбницу", ["расходится", "сходится абсолютно к ∞", "равен нулю"], rng))


def _t_dot(diff, rng):
    lim = {"easy": 4, "medium": 7, "hard": 10}[diff]
    a = [rng.randint(-lim, lim) for _ in range(3)]
    b = [rng.randint(-lim, lim) for _ in range(3)]
    ans = sum(x * y for x, y in zip(a, b))
    return (f"Скалярное произведение a·b для a = {a}, b = {b} = ?", *_numeric_options(ans, rng))


def _t_cross_z(diff, rng):
    a = [rng.randint(-4, 4) for _ in range(3)]
    b = [rng.randint(-4, 4) for _ in range(3)]
    ans = a[0] * b[1] - a[1] * b[0]
    return (f"z-компонента a×b для a = {a}, b = {b} = ?", *_numeric_options(ans, rng))


def _t_dist(diff, rng):
    triples = [(3, 4, 5), (6, 8, 10), (5, 12, 13), (8, 15, 17), (7, 24, 25), (9, 12, 15), (12, 16, 20), (20, 21, 29), (9, 40, 41), (1, 0, 1), (0, 5, 5)]
    dx, dy, d = rng.choice(triples)
    x1, y1 = rng.randint(-3, 3), rng.randint(-3, 3)
    x2, y2 = x1 + dx, y1 + dy
    if diff == "hard":
        return (f"Расстояние между ({x1}, {y1}) и ({x2}, {y2}) в плоскости = ?", *_numeric_options(d, rng))
    return (f"Расстояние между ({x1}, {y1}) и ({x2}, {y2}) = ?", *_numeric_options(d, rng))


def _t_angle(diff, rng):
    k = rng.randint(2, 5)
    return (f"Угол между a = (1, 0) и b = ({k}, 0) (один вектор — кратный другому) равен:", *_numeric_options(0, rng))


def _t_prob(diff, rng):
    n = {"easy": rng.randint(2, 4), "medium": rng.randint(4, 6), "hard": rng.randint(6, 9)}[diff]
    k = rng.randint(0, n)
    p = Fraction(math.comb(n, k), 2 ** n)
    pct = p * 100
    ans = pct if pct.denominator == 1 else round(float(pct), 1)
    if isinstance(ans, float) and ans == int(ans):
        ans = int(ans)
    text = f"Монета брошена {n} раз. Вероятность ровно {k} орлов, в процентах = ?"
    if isinstance(ans, int):
        return (text, *_numeric_options(ans, rng))
    opts, corr = _text_options(str(ans), [str(round(float(pct) + 5, 1)), str(round(float(pct) - 5, 1)), "50"], rng)
    return (text + " (выберите готовое значение)", opts, corr)


def _t_binom(diff, rng):
    n = rng.randint(5, 9) if diff != "easy" else rng.randint(4, 6)
    k = rng.randint(1, n - 1)
    return (f"C({n}, {k}) = ?", *_numeric_options(math.comb(n, k), rng))


def _t_perm(diff, rng):
    n = {"easy": rng.randint(3, 4), "medium": rng.randint(4, 6), "hard": rng.randint(5, 7)}[diff]
    return (f"P({n}) = число перестановок = ?", *_numeric_options(math.factorial(n), rng))


def _t_expect(diff, rng):
    if diff == "easy":
        n = rng.randint(2, 10)
        return (f"Монета: выигрыш {n} или 0 с вероятностью 1/2 каждая. Матожидание = ?", *_numeric_options(Fraction(n, 2), rng))
    n = rng.randint(4, 20)
    return (f"Игра: выигрыш {n} с вероятностью 1/2, проигрыш 0. Матожидание выигрыша = ?", *_numeric_options(Fraction(n, 2), rng))


def _t_euler(diff, rng):
    h = {"easy": rng.choice([Fraction(1, 2), Fraction(1, 4), Fraction(1, 5), Fraction(1, 10)]), "medium": rng.choice([Fraction(1, 4), Fraction(1, 5), Fraction(1, 10), Fraction(2, 5)]), "hard": rng.choice([Fraction(1, 5), Fraction(2, 5), Fraction(1, 10), Fraction(3, 10)])}[diff]
    y0 = rng.randint(1, 4)
    ans = y0 + h * y0
    return (f"y' = y, y(0) = {y0}, шаг Эйлера h = {_F(h)}. y₁ ≈ ?", *_numeric_options(ans, rng))


def _t_trapezoid(diff, rng):
    k = rng.randint(1, 20)
    hi = rng.randint(1, 4)
    return (f"Площадь под прямой y = {k}x на [0, {hi}] по трапециям (1 отрезок) = ?", *_numeric_options(Fraction(k * hi * hi, 2), rng))


def _t_newton(diff, rng):
    if diff == "easy":
        return ("Метод Ньютона для x² − 2 = 0 стартует с x₀ = 1. x₁ = ? (1 шаг)", *_numeric_options(Fraction(3, 2), rng))
    cval = rng.choice([2, 3, 5, 7, 10])
    x0 = Fraction(rng.choice([1, 2, 3, 4, 5]))
    # f = x^2-cval, x1 = x0 - (x0^2-cval)/(2x0)
    x1 = x0 - (x0 * x0 - cval) / (2 * x0)
    return (f"Метод Ньютона для x² − {cval} = 0, x₀ = {_F(x0)}. x₁ = ?", *_numeric_options(x1, rng))


def _t_complex(diff, rng):
    a, b = rng.randint(-4, 6), rng.randint(-4, 6)
    c, d = rng.randint(-3, 4), rng.randint(-3, 4)
    if diff == "easy":
        s = rng.choice([(2, 3, 5), (1, 1, 2), (4, -1, 3), (3, 0, 3)])
        return (f"Re((2 + 3i) + (1 − i)) = действительная часть суммы = ?", *_numeric_options(3, rng))
    re = a + c
    return (f"Re(({a} + {b}i) + ({c} + {d}i)) = ?", *_numeric_options(re, rng))


def _t_complex_easy(diff, rng):
    a = rng.randint(-4, 6)
    b = rng.randint(-4, 6)
    return (f"Re({a} + {b}i) = действительная часть = ?", *_numeric_options(a, rng))


def _t_modulus(diff, rng):
    a, b = rng.randint(1, 6), rng.randint(1, 6)
    if diff == "easy":
        return ("|3 + 4i| = модуль = ?", *_numeric_options(5, rng))
    triples = [(3, 4, 5), (6, 8, 10), (5, 12, 13), (9, 12, 15), (12, 16, 20), (8, 15, 17), (7, 24, 25), (20, 21, 29)]
    x, y, m = rng.choice(triples)
    sx = rng.choice([-1, 1])
    return (f"|{sx * x} + {y}i| = модуль = ?", *_numeric_options(m, rng))


def _t_limit_inf(diff, rng):
    if diff == "easy":
        return ("lim (x→∞) 1/x = ?", *_numeric_options(0, rng))
    a = rng.randint(2, 12)
    b = rng.randint(-9, 20)
    # (a x^2 + b x)/(x^2) -> a
    return (f"lim (x→∞) ({a}x² + {b}x) / x² = ?", *_numeric_options(a, rng))


def _t_continuity(diff, rng):
    a = rng.randint(1, 9)
    return (f"Функция f(x) = {a}x + 2 в точке x = 3 непрерывна. f(3) = ?", *_numeric_options(3 * a + 2, rng))


TOPICS = [
    {"slug": "determinants", "title": "Определители и свойства матриц", "icon": "∑", "group": "Линейная алгебра",
     "desc": "det 2×2 и 3×3, след, обратная матрица, ранг, собственные значения.",
     "tasks": {"easy": _t_det2, "medium": _t_det3, "hard": _t_rank3}},
    {"slug": "linear-systems", "title": "Системы линейных уравнений", "icon": "≡", "group": "Линейная алгебра",
     "desc": "Решения 2×2 по Крамеру, единственность, ранг системы.",
     "tasks": {"easy": _t_solve2, "medium": _t_solve2, "hard": _t_rank2}},
    {"slug": "vectors", "title": "Векторы и геометрия", "icon": "→", "group": "Аналитическая геометрия",
     "desc": "Скалярное и векторное произведение, расстояния, углы.",
     "tasks": {"easy": _t_dist, "medium": _t_dot, "hard": _t_cross_z}},
    {"slug": "limits", "title": "Пределы и непрерывность", "icon": "lim", "group": "Математический анализ",
     "desc": "Пределы в точке и на бесконечности, непрерывность.",
     "tasks": {"easy": _t_limit, "medium": _t_limit_inf, "hard": _t_continuity}},
    {"slug": "derivatives", "title": "Производные", "icon": "ƒ′", "group": "Математический анализ",
     "desc": "Степенные функции, полиномы, произведение, eˣ и другие правила.",
     "tasks": {"easy": _t_deriv, "medium": _t_deriv_poly, "hard": _t_deriv_exp}},
    {"slug": "integrals", "title": "Интегралы", "icon": "∫", "group": "Математический анализ",
     "desc": "Определённые интегралы степенных функций и полиномов.",
     "tasks": {"easy": _t_integral, "medium": _t_integral_pow, "hard": _t_integral_bounds}},
    {"slug": "functions-analysis", "title": "Исследование функций и ряды", "icon": "ƒ", "group": "Математический анализ",
     "desc": "Экстремумы, касательные, сходимость рядов.",
     "tasks": {"easy": _t_extremum, "medium": _t_tangent, "hard": _t_series}},
    {"slug": "probability", "title": "Комбинаторика и вероятность", "icon": "P", "group": "Вероятность и случайность",
     "desc": "Биномиальные коэффициенты, перестановки, монета, матожидание.",
     "tasks": {"easy": _t_binom, "medium": _t_prob, "hard": _t_expect}},
    {"slug": "numerical", "title": "Численные методы", "icon": "≈", "group": "Анализ данных",
     "desc": "Шаг Эйлера, трапеции, метод Ньютона.",
     "tasks": {"easy": _t_euler, "medium": _t_trapezoid, "hard": _t_newton}},
    {"slug": "complex", "title": "Комплексные числа", "icon": "i", "group": "Линейная алгебра",
     "desc": "Действительная часть, модуль, простые действия с i.",
     "tasks": {"easy": _t_complex_easy, "medium": _t_modulus, "hard": _t_complex}},
]

TOPIC_BY_SLUG = {t["slug"]: t for t in TOPICS}

# Разделы для страницы тестов: порядок и подписи секций.
GROUPS = [
    {"title": "Линейная алгебра", "desc": "Матрицы, определители, системы уравнений и комплексные числа."},
    {"title": "Аналитическая геометрия", "desc": "Векторы, углы и расстояния в пространстве."},
    {"title": "Математический анализ", "desc": "Пределы, производные, интегралы и исследование функций."},
    {"title": "Вероятность и случайность", "desc": "Комбинаторика, монета и математическое ожидание."},
    {"title": "Анализ данных", "desc": "Численные методы: шаг Эйлера, трапеции, метод Ньютона."},
]


def grouped_topics():
    """TOPICS, разбитые по разделам GROUPS (порядок разделов сохраняется)."""
    out = []
    for g in GROUPS:
        topics = [t for t in TOPICS if t.get("group") == g["title"]]
        if topics:
            out.append({**g, "topics": topics})
    return out



def generate(slug, level, count=8, seed=None):
    """Return list of questions {text, answer, options} for a topic+level."""
    if level not in LEVELS:
        raise ValueError(f"bad level: {level}")
    topic = TOPIC_BY_SLUG.get(slug)
    if not topic:
        raise ValueError(f"bad topic: {slug}")
    rng = random.Random(seed)
    fn = topic["tasks"][level]
    out = []
    seen = set()
    guard = 0
    while len(out) < count and guard < count * 12:
        guard += 1
        result = fn(level, rng)
        text, options, answer = result[0], result[1], result[2]
        if not isinstance(text, str):
            # defensive: flatten unexpected nesting
            text = str(text)
        if not isinstance(options, (list, tuple)):
            options = [options, answer]
        options = list(options)
        key = (text, answer)
        if key in seen:
            continue
        seen.add(key)
        out.append({"text": text, "answer": answer, "options": options, "points": 1})
    return out
