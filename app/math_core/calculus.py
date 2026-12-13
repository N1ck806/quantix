"""Math core: calculus with SymPy."""

import math
from itertools import pairwise

import sympy as sp
from sympy import diff, integrate, limit, oo, symbols

from app.services.parser import parse_expression


def _parse_expr(expr_str):
    x = symbols("x")
    expr = parse_expression(expr_str, {"x": x})
    return x, expr


def derivative(expr_str, point=None, order=1):
    x, expr = _parse_expr(expr_str)
    d = diff(expr, x, order)
    if point is None:
        return str(d)
    val = d.subs(x, point)
    if val.has(sp.zoo, sp.nan, sp.oo, -sp.oo) or val.is_finite is False:
        raise ValueError("Производная не существует в этой точке (особенность или разрыв)")
    return float(val.evalf())


def integral(expr_str, a=None, b=None):
    x, expr = _parse_expr(expr_str)
    if a is None and b is None:
        return str(integrate(expr, x))
    if a is None or b is None:
        raise ValueError("both limits required for definite integral")
    val = integrate(expr, (x, a, b))
    if val.has(sp.Integral) or val.has(sp.zoo, sp.nan) or val.is_finite is False:
        raise ValueError("Интеграл не сходится или не берётся через особенность внутри отрезка")
    return float(val.evalf())


def limit_value(expr_str, point, direction="+"):
    x, expr = _parse_expr(expr_str)

    if isinstance(point, str):
        token = point.strip().lower()
        if token in {"oo", "+oo", "inf", "+inf", "infinity"}:
            pt = oo
        elif token in {"-oo", "-inf", "-infinity"}:
            pt = -oo
        else:
            # Точка может быть выражением: pi/2, sqrt(2), 1/3.
            pt = parse_expression(point, {})
    else:
        pt = point

    val = limit(expr, x, pt, dir=direction)
    return str(val)


def _real_values(values):
    """Оставить только конечные вещественные значения SymPy."""
    out = []
    for value in values:
        try:
            if value.is_real is False:
                continue
            number = float(sp.N(value))
            if number == number and abs(number) != float("inf"):
                out.append(number)
        except Exception:
            continue
    return out


def _unique_sorted(values, tol=1e-9):
    out = []
    for value in sorted(values):
        if not out or abs(value - out[-1]) > tol:
            out.append(value)
    return out


def analyze_function(expr_str, x_min=-10.0, x_max=10.0):
    """Исследовать функцию: область определения, нули, экстремумы, интервалы.

    Возвращает словарь с данными, пригодными для JSON. Точные значения
    дополнительно дублируются строками SymPy.
    """
    x, expr = _parse_expr(expr_str)
    derivative = sp.simplify(sp.diff(expr, x))
    second = sp.simplify(sp.diff(derivative, x))

    result = {
        "expr": str(expr),
        "derivative": str(derivative),
        "second_derivative": str(second),
        "domain": None,
        "zeros": [],
        "critical_points": [],
        "extrema": [],
        "inflection_points": [],
        "monotonicity": [],
        "asymptotes": [],
        "warnings": [],
    }

    # Область определения на вещественной оси.
    try:
        from sympy.calculus.util import continuous_domain

        domain = continuous_domain(expr, x, sp.S.Reals)
        result["domain"] = str(domain)
    except Exception:
        result["warnings"].append("Не удалось определить область определения аналитически.")

    # Нули функции.
    try:
        zeros = sp.solveset(expr, x, domain=sp.S.Reals)
        if zeros.is_FiniteSet:
            result["zeros"] = _real_values(zeros.args)
        elif zeros is sp.S.Reals:
            result["warnings"].append("Функция равна нулю на всей области определения.")
    except Exception:
        result["warnings"].append("Не удалось найти все нули функции.")

    # Критические точки.
    try:
        critical = sp.solveset(derivative, x, domain=sp.S.Reals)
        if critical.is_FiniteSet:
            result["critical_points"] = _real_values(critical.args)
    except Exception:
        result["warnings"].append("Не удалось найти критические точки.")

    # Классификация критических точек.
    for point in result["critical_points"]:
        try:
            second_value = float(sp.N(second.subs(x, point)))
            if second_value > 1e-9:
                kind = "min"
            elif second_value < -1e-9:
                kind = "max"
            else:
                kind = "saddle"
            result["extrema"].append({
                "x": point,
                "y": float(sp.N(expr.subs(x, point))),
                "kind": kind,
                "second_derivative": second_value,
            })
        except Exception:
            continue

    # Точки перегиба.
    try:
        inflections = sp.solveset(second, x, domain=sp.S.Reals)
        if inflections.is_FiniteSet:
            result["inflection_points"] = _real_values(inflections.args)
    except Exception:
        result["warnings"].append("Не удалось найти точки перегиба.")

    # Интервалы монотонности между критическими точками.
    points = _unique_sorted(result["critical_points"] + [x_min, x_max])
    for left, right in pairwise(points):
        if right - left < 1e-9:
            continue
        probe = (left + right) / 2
        try:
            sign = float(sp.N(derivative.subs(x, probe)))
            if sign > 1e-9:
                trend = "increasing"
            elif sign < -1e-9:
                trend = "decreasing"
            else:
                trend = "constant"
            result["monotonicity"].append({
                "from": left,
                "to": right,
                "trend": trend,
            })
        except Exception:
            continue

    # Вертикальные асимптоты — нули знаменателя.
    try:
        _numerator, denominator = sp.fraction(sp.together(expr))
        if denominator != 1:
            poles = sp.solveset(denominator, x, domain=sp.S.Reals)
            if poles.is_FiniteSet:
                for pole in _real_values(poles.args):
                    result["asymptotes"].append({
                        "kind": "vertical",
                        "x": pole,
                    })
    except Exception:
        pass

    # Горизонтальные асимптоты.
    for side, label in ((sp.oo, "+oo"), (-sp.oo, "-oo")):
        try:
            value = sp.limit(expr, x, side)
            if value.is_finite:
                result["asymptotes"].append({
                    "kind": "horizontal",
                    "side": label,
                    "y": float(sp.N(value)),
                })
        except Exception:
            continue

    return result


def evaluate_function(expr_str, x_values):
    """Безопасное вычисление значений функции через SymPy lambdify."""
    x, expr = _parse_expr(expr_str)
    f = sp.lambdify(x, expr, modules=["numpy", {"sin": sp.sin, "cos": sp.cos, "tan": sp.tan, "exp": sp.exp, "log": sp.log, "sqrt": sp.sqrt}])
    results = []
    for xv in x_values:
        try:
            yv = f(xv)
            yv = float(sp.N(yv))
            if not math.isfinite(yv) or abs(yv) > 1e300:
                yv = None
        except Exception:
            yv = None
        results.append(yv)
    return results
