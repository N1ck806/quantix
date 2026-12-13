"""Дополнительные вычисления для разделов платформы.

Модуль не дублирует существующие math_core-модули, а добавляет операции,
которых не было: матричная арифметика, полиномиальная регрессия,
численное дифференцирование, интерполяция, ОДУ, планиметрия, стереометрия,
комбинаторика, Байес и симуляции.
"""

from __future__ import annotations

import math
import random

import numpy as np

# =============================================================================
# Матричная арифметика
# =============================================================================

def _matrix(value, name="матрица"):
    a = np.asarray(value, dtype=float)
    if a.ndim != 2 or a.shape[0] == 0 or a.shape[1] == 0:
        raise ValueError(f"{name} должна быть непустой двумерной матрицей")
    return a


def matrix_add(a, b):
    a = _matrix(a, "A")
    b = _matrix(b, "B")
    if a.shape != b.shape:
        raise ValueError(f"Размеры не совпадают: A {a.shape}, B {b.shape}")
    return (a + b).tolist()


def matrix_subtract(a, b):
    a = _matrix(a, "A")
    b = _matrix(b, "B")
    if a.shape != b.shape:
        raise ValueError(f"Размеры не совпадают: A {a.shape}, B {b.shape}")
    return (a - b).tolist()


def matrix_multiply(a, b):
    a = _matrix(a, "A")
    b = _matrix(b, "B")
    if a.shape[1] != b.shape[0]:
        raise ValueError(
            f"Умножение невозможно: число столбцов A ({a.shape[1]}) "
            f"должно равняться числу строк B ({b.shape[0]})"
        )
    return (a @ b).tolist()


def matrix_scalar(a, scalar):
    a = _matrix(a, "A")
    return (a * float(scalar)).tolist()


# =============================================================================
# Регрессия
# =============================================================================

def polynomial_regression(x, y, degree=2):
    """МНК для полинома заданной степени (устойчиво через lstsq)."""
    xs = np.asarray(x, dtype=float).ravel()
    ys = np.asarray(y, dtype=float).ravel()
    if xs.shape != ys.shape or xs.size < 2:
        raise ValueError("x и y должны быть одинаковой длины (минимум 2 точки)")
    degree = int(degree)
    if degree < 1 or degree > 12:
        raise ValueError("Степень полинома должна быть от 1 до 12")
    if xs.size <= degree:
        raise ValueError("Для выбранной степени нужно больше точек")

    # Столбцы: 1, x, x^2, ... — коэффициенты по возрастанию степени.
    design = np.vstack([xs ** power for power in range(degree + 1)]).T
    coefficients, *_ = np.linalg.lstsq(design, ys, rcond=None)
    predictions = design @ coefficients
    residuals = ys - predictions
    mse = float(np.mean(residuals ** 2))
    rmse = float(math.sqrt(mse))
    ss_res = float(np.sum(residuals ** 2))
    ss_tot = float(np.sum((ys - ys.mean()) ** 2))
    r2 = 1.0 - ss_res / ss_tot if ss_tot > 0 else 0.0

    n = xs.size
    p = degree + 1
    adjusted_r2 = None
    if n > p:
        adjusted_r2 = 1.0 - (1.0 - r2) * (n - 1) / (n - p)

    return {
        "degree": degree,
        "coefficients": [float(c) for c in coefficients],
        "predictions": [float(v) for v in predictions],
        "residuals": [float(v) for v in residuals],
        "mse": mse,
        "rmse": rmse,
        "r2": float(r2),
        "adjusted_r2": adjusted_r2,
        "n": int(n),
    }


# =============================================================================
# Численное дифференцирование
# =============================================================================

def numerical_derivative(function, x, h=1e-5, method="central"):
    """Приближённая производная функции в точке."""
    x = float(x)
    h = float(h)
    if h <= 0:
        raise ValueError("Шаг h должен быть положительным")
    if h > 1:
        raise ValueError("Шаг h слишком большой; используйте h < 1")

    if method == "forward":
        value = (function(x + h) - function(x)) / h
    elif method == "backward":
        value = (function(x) - function(x - h)) / h
    elif method == "central":
        value = (function(x + h) - function(x - h)) / (2 * h)
    elif method == "richardson":
        d1 = (function(x + h) - function(x - h)) / (2 * h)
        d2 = (function(x + h / 2) - function(x - h / 2)) / h
        value = (4 * d2 - d1) / 3
    else:
        raise ValueError("Метод должен быть central, forward, backward или richardson")

    return float(value)


# =============================================================================
# Интерполяция
# =============================================================================

def divided_differences(points):
    """Таблица разделённых разностей для точек [(x, y), ...]."""
    pts = sorted((float(x), float(y)) for x, y in points)
    if len(pts) < 2:
        raise ValueError("Нужно минимум две точки")
    xs = [p[0] for p in pts]
    if len(set(xs)) != len(xs):
        raise ValueError("Значения x должны быть различными")

    n = len(pts)
    table = [[0.0] * n for _ in range(n)]
    for i, (_, y) in enumerate(pts):
        table[i][0] = y
    for level in range(1, n):
        for i in range(n - level):
            denominator = xs[i + level] - xs[i]
            table[i][level] = (table[i + 1][level - 1] - table[i][level - 1]) / denominator
    return xs, table


def lagrange_interpolation(points, x_eval):
    """Значение интерполяционного многочлена Лагранжа в точке x_eval."""
    xs, table = divided_differences(points)
    x_eval = float(x_eval)

    # Схема Горнера для формы Ньютона.
    result = table[0][len(xs) - 1]
    for i in range(len(xs) - 2, -1, -1):
        result = result * (x_eval - xs[i]) + table[0][i]

    # Коэффициенты через polyfit — удобно для отображения формулы.
    coefficients = np.polyfit(xs, [p[1] for p in sorted((float(x), float(y)) for x, y in points)], len(xs) - 1)
    return {
        "value": float(result),
        "coefficients": [float(c) for c in coefficients],
        "points": [{"x": float(x), "y": float(y)} for x, y in sorted((float(x), float(y)) for x, y in points)],
    }


# =============================================================================
# ОДУ
# =============================================================================

def _ode_grid(x0, x_end, h):
    x0 = float(x0)
    x_end = float(x_end)
    h = float(h)
    if h <= 0:
        raise ValueError("Шаг h должен быть положительным")
    if x_end <= x0:
        raise ValueError("x_end должен быть больше x0")
    steps = math.ceil((x_end - x0) / h)
    if steps > 100000:
        raise ValueError("Слишком много шагов; увеличьте h")
    return x0, x_end, h, steps


def euler_ode(function, x0, y0, x_end, h):
    """Явный метод Эйлера для y' = f(x, y)."""
    x0, x_end, h, steps = _ode_grid(x0, x_end, h)
    points = [{"x": x0, "y": float(y0)}]
    x, y = x0, float(y0)
    for _ in range(steps):
        y = y + h * function(x, y)
        x = x + h
        if not math.isfinite(y):
            raise ValueError("Решение ушло в бесконечность; уменьшите шаг h")
        points.append({"x": x, "y": float(y)})
    return points


def rk4_ode(function, x0, y0, x_end, h):
    """Классический метод Рунге—Кутты 4-го порядка для y' = f(x, y)."""
    x0, x_end, h, steps = _ode_grid(x0, x_end, h)
    points = [{"x": x0, "y": float(y0)}]
    x, y = x0, float(y0)
    for _ in range(steps):
        k1 = function(x, y)
        k2 = function(x + h / 2, y + h * k1 / 2)
        k3 = function(x + h / 2, y + h * k2 / 2)
        k4 = function(x + h, y + h * k3)
        y = y + h * (k1 + 2 * k2 + 2 * k3 + k4) / 6
        x = x + h
        if not math.isfinite(y):
            raise ValueError("Решение ушло в бесконечность; уменьшите шаг h")
        points.append({"x": x, "y": float(y)})
    return points


# =============================================================================
# Планиметрия
# =============================================================================

def triangle_solution(a, b, c):
    a, b, c = float(a), float(b), float(c)
    if min(a, b, c) <= 0:
        raise ValueError("Стороны треугольника должны быть положительными")
    if a + b <= c or a + c <= b or b + c <= a:
        raise ValueError("Треугольник с такими сторонами не существует")

    p = (a + b + c) / 2
    area = math.sqrt(max(0.0, p * (p - a) * (p - b) * (p - c)))
    angle_a = math.degrees(math.acos((b * b + c * c - a * a) / (2 * b * c)))
    angle_b = math.degrees(math.acos((a * a + c * c - b * b) / (2 * a * c)))
    angle_c = 180.0 - angle_a - angle_b
    sides = sorted([a, b, c])
    if abs(sides[0] - sides[1]) < 1e-9 and abs(sides[1] - sides[2]) < 1e-9:
        kind = "equilateral"
    elif abs(sides[0] - sides[1]) < 1e-9 or abs(sides[1] - sides[2]) < 1e-9:
        kind = "isosceles"
    else:
        kind = "scalene"
    angles = sorted([angle_a, angle_b, angle_c])
    if abs(angles[2] - 90) < 1e-7:
        angle_kind = "right"
    elif angles[2] > 90:
        angle_kind = "obtuse"
    else:
        angle_kind = "acute"
    return {
        "area": area,
        "perimeter": a + b + c,
        "semiperimeter": p,
        "angles": [angle_a, angle_b, angle_c],
        "kind": kind,
        "angle_kind": angle_kind,
        "circumradius": a * b * c / (4 * area) if area > 0 else None,
        "inradius": area / p if p > 0 else None,
    }


def circle_solution(radius):
    r = float(radius)
    if r <= 0:
        raise ValueError("Радиус должен быть положительным")
    return {
        "area": math.pi * r * r,
        "circumference": 2 * math.pi * r,
        "diameter": 2 * r,
    }


def rectangle_solution(width, height):
    w, h = float(width), float(height)
    if w <= 0 or h <= 0:
        raise ValueError("Стороны должны быть положительными")
    return {
        "area": w * h,
        "perimeter": 2 * (w + h),
        "diagonal": math.hypot(w, h),
    }


# =============================================================================
# Стереометрия
# =============================================================================

def sphere_solution(radius):
    r = float(radius)
    if r <= 0:
        raise ValueError("Радиус должен быть положительным")
    return {
        "volume": 4 / 3 * math.pi * r ** 3,
        "surface_area": 4 * math.pi * r * r,
    }


def cylinder_solution(radius, height):
    r, h = float(radius), float(height)
    if r <= 0 or h <= 0:
        raise ValueError("Радиус и высота должны быть положительными")
    return {
        "volume": math.pi * r * r * h,
        "lateral_area": 2 * math.pi * r * h,
        "surface_area": 2 * math.pi * r * (r + h),
    }


def cone_solution(radius, height):
    r, h = float(radius), float(height)
    if r <= 0 or h <= 0:
        raise ValueError("Радиус и высота должны быть положительными")
    slant = math.hypot(r, h)
    return {
        "volume": math.pi * r * r * h / 3,
        "slant_height": slant,
        "lateral_area": math.pi * r * slant,
        "surface_area": math.pi * r * (r + slant),
    }


def box_solution(length, width, height):
    a, b, c = float(length), float(width), float(height)
    if min(a, b, c) <= 0:
        raise ValueError("Измерения должны быть положительными")
    return {
        "volume": a * b * c,
        "surface_area": 2 * (a * b + a * c + b * c),
        "diagonal": math.sqrt(a * a + b * b + c * c),
    }


# =============================================================================
# Аналитическая геометрия на плоскости
# =============================================================================

def line_intersection(p1, p2, p3, p4):
    """Пересечение прямых p1p2 и p3p4 на плоскости."""
    x1, y1 = float(p1[0]), float(p1[1])
    x2, y2 = float(p2[0]), float(p2[1])
    x3, y3 = float(p3[0]), float(p3[1])
    x4, y4 = float(p4[0]), float(p4[1])

    denominator = (x1 - x2) * (y3 - y4) - (y1 - y2) * (x3 - x4)
    if abs(denominator) < 1e-12:
        return {"parallel": True, "point": None}

    px = ((x1 * y2 - y1 * x2) * (x3 - x4) - (x1 - x2) * (x3 * y4 - y3 * x4)) / denominator
    py = ((x1 * y2 - y1 * x2) * (y3 - y4) - (y1 - y2) * (x3 * y4 - y3 * x4)) / denominator
    return {"parallel": False, "point": [float(px), float(py)]}


def point_line_distance_2d(point, line_point, line_dir):
    px, py = float(point[0]), float(point[1])
    ax, ay = float(line_point[0]), float(line_point[1])
    dx, dy = float(line_dir[0]), float(line_dir[1])
    length = math.hypot(dx, dy)
    if length == 0:
        raise ValueError("Направляющий вектор не может быть нулевым")
    return abs(dx * (ay - py) - (ax - px) * dy) / length


# =============================================================================
# Комбинаторика и вероятность
# =============================================================================

def combinatorics(n, k):
    n, k = int(n), int(k)
    if n < 0 or k < 0:
        raise ValueError("n и k должны быть неотрицательными")
    if n > 1000:
        raise ValueError("n слишком большое; максимум 1000")
    if k > n:
        raise ValueError("k не может быть больше n")
    return {
        "factorial_n": math.factorial(n),
        "permutations": math.factorial(n),
        "arrangements": math.perm(n, k),
        "combinations": math.comb(n, k),
        "combinations_with_repetition": math.comb(n + k - 1, k) if n + k - 1 >= k else None,
    }


def bayes(prior, sensitivity, specificity):
    """Апостериорная вероятность P(A|B) по формуле Байеса."""
    p_a = float(prior)
    p_b_given_a = float(sensitivity)
    p_not_b_given_not_a = float(specificity)
    if not (0 <= p_a <= 1 and 0 <= p_b_given_a <= 1 and 0 <= p_not_b_given_not_a <= 1):
        raise ValueError("Все вероятности должны быть в диапазоне [0, 1]")
    p_not_a = 1 - p_a
    p_b_given_not_a = 1 - p_not_b_given_not_a
    p_b = p_b_given_a * p_a + p_b_given_not_a * p_not_a
    if p_b <= 0:
        raise ValueError("Событие B имеет нулевую вероятность")
    posterior = p_b_given_a * p_a / p_b
    return {
        "posterior": posterior,
        "p_b": p_b,
        "p_not_a": p_not_a,
        "p_b_given_not_a": p_b_given_not_a,
        "true_positive": p_b_given_a,
        "false_positive": p_b_given_not_a,
        "false_negative": 1 - p_b_given_a,
        "true_negative": p_not_b_given_not_a,
    }


def simulate_binomial(n, p, trials=1000, seed=None):
    n, trials = int(n), int(trials)
    p = float(p)
    if n < 0 or n > 200 or trials < 1 or trials > 100000:
        raise ValueError("Проверьте n (0..200) и число испытаний (1..100000)")
    if not (0 <= p <= 1):
        raise ValueError("p должно быть в диапазоне [0, 1]")
    rng = random.Random(seed)
    counts = [0] * (n + 1)
    for _ in range(trials):
        successes = sum(1 for _ in range(n) if rng.random() < p)
        counts[successes] += 1
    frequencies = [c / trials for c in counts]
    theoretical = [
        math.comb(n, k) * p ** k * (1 - p) ** (n - k)
        for k in range(n + 1)
    ]
    return {
        "n": n,
        "p": p,
        "trials": trials,
        "seed": seed,
        "counts": counts,
        "frequencies": frequencies,
        "theoretical": theoretical,
        "mean": n * p,
        "variance": n * p * (1 - p),
    }
