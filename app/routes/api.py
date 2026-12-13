import math
import re

import sympy as sp
from flask import Blueprint, jsonify, request
from sympy import symbols
from sympy.utilities.lambdify import lambdify

from app.math_core.advanced import (
    bayes,
    box_solution,
    circle_solution,
    combinatorics,
    cone_solution,
    cylinder_solution,
    euler_ode,
    lagrange_interpolation,
    matrix_add,
    matrix_multiply,
    matrix_scalar,
    matrix_subtract,
    numerical_derivative,
    polynomial_regression,
    rectangle_solution,
    rk4_ode,
    simulate_binomial,
    sphere_solution,
    triangle_solution,
)
from app.math_core.calculus import analyze_function, derivative, evaluate_function, integral, limit_value
from app.math_core.matrix import (
    adjugate,
    charpoly,
    condition_number,
    determinant,
    eigen,
    inverse,
    is_orthogonal,
    is_symmetric,
    lu_decomposition,
    matrix_norm,
    matrix_power,
    normalize_matrix_text,
    nullity,
    parse_matrix,
    random_matrix,
    rank,
    solve_linear_steps,
    trace,
    transpose,
)
from app.math_core.numerical import bisection, newton, simpson, trapezoidal
from app.math_core.probability import (
    binomial_cdf,
    binomial_coefficient,
    binomial_probability,
    correlation,
    covariance,
    mean,
    median,
    normal_cdf,
    normal_pdf,
    quantile,
    std_dev,
    variance,
)
from app.math_core.regression import linear_regression
from app.math_core.vectors import (
    are_collinear,
    are_orthogonal,
    cross_product,
    distance_point_line,
    distance_point_plane,
    dot_product,
    vector_add,
    vector_angle,
    vector_length,
    vector_projection,
    vector_sub,
)
from app.services import (
    ValidationError as sp_ValidationError,
)
from app.services import (
    explain as sp_explain,
)
from app.services import (
    expr_to_latex as sp_expr_to_latex,
)
from app.services import (
    matrix_to_latex as sp_matrix_to_latex,
)

# Сервисы с точной арифметикой SymPy (LaTeX, пошаговые решения, разложения)
from app.services import (
    parse_expression as sp_parse_expression,
)
from app.services import (
    parse_matrix as sp_parse_matrix,
)
from app.services import (
    solve_system as sp_solve_system,
)
from app.services import (
    steps_for_rref as sp_steps_rref,
)
from app.services import (
    steps_for_slau as sp_steps_slau,
)
from app.services.tutorial import build_tutorial as sp_build_tutorial
from app.validators.input import require_fields

bp = Blueprint("api", __name__)


def _ok(data):
    return jsonify({"ok": True, "data": data})


def _err(msg, code=400):
    return jsonify({"ok": False, "error": str(msg)}), code


# Guard rails for user-supplied matrix sizes: large enough for coursework,
# small enough that one request cannot exhaust the machine.
MAX_MATRIX_DIM = 50
MAX_RANDOM_DIM = MAX_MATRIX_DIM


def _nums(val):
    """Parse numbers from a space/comma-separated string or a JSON list."""
    if isinstance(val, (list, tuple)):
        return [float(x) for x in val]
    s = str(val).strip()
    if s == "":
        return []
    return [float(x) for x in s.replace(",", " ").split()]


@bp.route("/matrix/determinant", methods=["POST"])
def api_det():
    data = request.get_json(silent=True) or {}
    try:
        require_fields(data, ["matrix"])
        m = parse_matrix(data["matrix"])
        val = determinant(m)
        return _ok({"value": val, "latex": sp_expr_to_latex(sp.sympify(val))})
    except Exception as e:
        return _err(str(e))


@bp.route("/matrix/rank", methods=["POST"])
def api_rank():
    data = request.get_json(silent=True) or {}
    try:
        require_fields(data, ["matrix"])
        m = parse_matrix(data["matrix"])
        return _ok({"value": rank(m)})
    except Exception as e:
        return _err(str(e))


@bp.route("/matrix/inverse", methods=["POST"])
def api_inv():
    data = request.get_json(silent=True) or {}
    try:
        require_fields(data, ["matrix"])
        m = parse_matrix(data["matrix"])
        inv = inverse(m)
        return _ok({"matrix": inv.tolist(), "latex": sp_matrix_to_latex(sp.Matrix(inv)), "result_latex": sp_matrix_to_latex(sp.Matrix(inv))})
    except Exception as e:
        return _err(str(e))


@bp.route("/matrix/solve-steps", methods=["POST"])
def api_solve_steps():
    data = request.get_json(silent=True) or {}
    try:
        require_fields(data, ["a", "b"])
        A = parse_matrix(data["a"])
        raw_b = data["b"]
        if isinstance(raw_b, list):
            b = [float(x) for x in raw_b]
        else:
            b = [float(x) for x in str(raw_b).split()]
        x, steps = solve_linear_steps(A.tolist(), b)
        return _ok({"solution": x, "steps": steps})
    except Exception as e:
        return _err(str(e))


@bp.route("/matrix/transpose", methods=["POST"])
def api_transpose():
    data = request.get_json(silent=True) or {}
    try:
        require_fields(data, ["matrix"])
        m = parse_matrix(data["matrix"])
        tr = transpose(m)
        return _ok({"matrix": tr, "latex": sp_matrix_to_latex(sp.Matrix(tr))})
    except Exception as e:
        return _err(str(e))


@bp.route("/matrix/random", methods=["POST"])
def api_random():
    data = request.get_json(silent=True) or {}
    # Unbounded dimensions used to reach numpy straight away: "rows": -3 raised
    # ValueError (500) and 100000x100000 asked for tens of gigabytes.
    try:
        rows = int(data.get("rows", 2))
        cols = int(data.get("cols", 2))
    except (TypeError, ValueError):
        return _err("Размеры матрицы должны быть целыми числами.")
    if not (1 <= rows <= MAX_RANDOM_DIM) or not (1 <= cols <= MAX_RANDOM_DIM):
        return _err(f"Размеры матрицы должны быть от 1 до {MAX_RANDOM_DIM}.")
    return _ok({"matrix": random_matrix(rows, cols)})


@bp.route("/matrix/normalize", methods=["POST"])
def api_normalize():
    data = request.get_json(silent=True) or {}
    try:
        require_fields(data, ["text"])
        rows = int(data.get("rows", 2))
        cols = int(data.get("cols", 2))
        if not (1 <= rows <= MAX_MATRIX_DIM) or not (1 <= cols <= MAX_MATRIX_DIM):
            return _err(f"Размеры матрицы должны быть от 1 до {MAX_MATRIX_DIM}.")
        m = normalize_matrix_text(data["text"], rows, cols)
        return _ok({"matrix": m})
    except Exception as e:
        return _err(str(e))


@bp.route("/matrix/trace", methods=["POST"])
def api_trace():
    data = request.get_json(silent=True) or {}
    try:
        require_fields(data, ["matrix"])
        m = parse_matrix(data["matrix"])
        return _ok({"value": trace(m)})
    except Exception as e:
        return _err(str(e))


@bp.route("/matrix/eigen", methods=["POST"])
def api_eigen():
    data = request.get_json(silent=True) or {}
    try:
        require_fields(data, ["matrix"])
        m = parse_matrix(data["matrix"])
        w, v = eigen(m)
        def _cplx(z):
            z = complex(z)
            if abs(z.imag) < 1e-9:
                return z.real
            return {"re": z.real, "im": z.imag}
        return _ok({"values": [_cplx(x) for x in w], "vectors": [[_cplx(x) for x in row] for row in v.tolist()]})
    except Exception as e:
        return _err(str(e))


@bp.route("/matrix/charpoly", methods=["POST"])
def api_charpoly():
    data = request.get_json(silent=True) or {}
    try:
        require_fields(data, ["matrix"])
        m = parse_matrix(data["matrix"])
        return _ok({"coefficients": charpoly(m)})
    except Exception as e:
        return _err(str(e))


@bp.route("/matrix/adjugate", methods=["POST"])
def api_adjugate():
    data = request.get_json(silent=True) or {}
    try:
        require_fields(data, ["matrix"])
        m = parse_matrix(data["matrix"])
        return _ok({"matrix": adjugate(m)})
    except Exception as e:
        return _err(str(e))


@bp.route("/matrix/lu", methods=["POST"])
def api_lu():
    data = request.get_json(silent=True) or {}
    try:
        require_fields(data, ["matrix"])
        m = parse_matrix(data["matrix"])
        P, L, U = lu_decomposition(m)
        return _ok({"P": P, "L": L, "U": U})
    except Exception as e:
        return _err(str(e))


@bp.route("/matrix/condition", methods=["POST"])
def api_condition():
    data = request.get_json(silent=True) or {}
    try:
        require_fields(data, ["matrix"])
        m = parse_matrix(data["matrix"])
        return _ok({"value": condition_number(m)})
    except Exception as e:
        return _err(str(e))


@bp.route("/matrix/nullity", methods=["POST"])
def api_nullity():
    data = request.get_json(silent=True) or {}
    try:
        require_fields(data, ["matrix"])
        m = parse_matrix(data["matrix"])
        return _ok({"value": nullity(m)})
    except Exception as e:
        return _err(str(e))


@bp.route("/matrix/properties", methods=["POST"])
def api_properties():
    data = request.get_json(silent=True) or {}
    try:
        require_fields(data, ["matrix"])
        m = parse_matrix(data["matrix"])
        return _ok({
            "symmetric": is_symmetric(m),
            "orthogonal": is_orthogonal(m),
            "rank": rank(m),
            "nullity": nullity(m),
            "condition": condition_number(m),
            "trace": trace(m),
            "determinant": determinant(m),
        })
    except Exception as e:
        return _err(str(e))


@bp.route("/matrix/power", methods=["POST"])
def api_power():
    data = request.get_json(silent=True) or {}
    try:
        require_fields(data, ["matrix", "p"])
        m = parse_matrix(data["matrix"])
        p = int(data["p"])
        return _ok({"matrix": matrix_power(m, p)})
    except Exception as e:
        return _err(str(e))


@bp.route("/matrix/norm", methods=["POST"])
def api_norm():
    data = request.get_json(silent=True) or {}
    try:
        require_fields(data, ["matrix"])
        m = parse_matrix(data["matrix"])
        ord_ = data.get("ord")
        return _ok({"value": matrix_norm(m, ord=ord_ if ord_ else None)})
    except Exception as e:
        return _err(str(e))


@bp.route("/matrix/tutorial", methods=["POST"])
def api_matrix_tutorial():
    """Подробный пошаговый разбор матричной операции.

    Принимает те же поля, что и соответствующие калькуляторы, плюс
    необязательный ``data`` с уже вычисленным результатом. Это позволяет
    не пересчитывать тяжёлые операции (det, inverse, eigen) дважды.
    """
    data = request.get_json(silent=True) or {}
    try:
        operation = str(data.get("op") or data.get("operation") or "").strip().lower()
        if not operation:
            return _err("Укажите операцию для разбора.")
        matrix = _parse_matrix_sympy(data)
        b = None
        if data.get("b") not in (None, ""):
            # Matrix arithmetic takes a full second matrix; linear systems
            # take a single right-hand-side column vector.
            if operation in {"add", "sub", "subtract", "mul", "multiply"}:
                b = _parse_matrix_sympy({"matrix": data["b"]})
            else:
                b = _parse_vector_sympy(data["b"])
        scalar = data.get("scalar")
        power = data.get("power")
        if power is not None and power != "":
            try:
                power = int(power)
            except (TypeError, ValueError):
                power = None
        extra = data.get("data")
        if not isinstance(extra, dict):
            extra = None
        lang = str(data.get("lang") or "ru").lower()
        tutorial = sp_build_tutorial(
            operation,
            matrix,
            b=b,
            scalar=scalar,
            power=power,
            data=extra,
            lang=lang,
        )
        return _ok(tutorial)
    except Exception as e:
        return _err(str(e))


@bp.route("/calculus/derivative", methods=["POST"])
def api_deriv():
    data = request.get_json(silent=True) or {}
    try:
        require_fields(data, ["expr"])
        point = data.get("point")
        if point is not None:
            point = float(point)
        val = derivative(data["expr"], point=point)
        return _ok({"value": val, "latex": sp_expr_to_latex(sp.sympify(val)), "result_text": str(val)})
    except Exception as e:
        return _err(str(e))


@bp.route("/calculus/integral", methods=["POST"])
def api_integral():
    data = request.get_json(silent=True) or {}
    try:
        require_fields(data, ["expr"])
        a = data.get("a")
        b = data.get("b")
        if a is not None:
            a = float(a)
        if b is not None:
            b = float(b)
        val = integral(data["expr"], a=a, b=b)
        return _ok({"value": val, "latex": sp_expr_to_latex(sp.sympify(val)), "result_text": str(val)})
    except Exception as e:
        return _err(str(e))


@bp.route("/calculus/evaluate", methods=["POST"])
def api_evaluate():
    data = request.get_json(silent=True) or {}
    try:
        require_fields(data, ["expr"])
        expr = data["expr"]
        x_min = float(data.get("x_min", -10))
        x_max = float(data.get("x_max", 10))
        n = int(data.get("n", 200))
        if n < 2 or n > 2000:
            n = 200
        if x_max <= x_min:
            x_max = x_min + 1
        step = (x_max - x_min) / (n - 1)
        x_values = [x_min + i * step for i in range(n)]
        y_values = evaluate_function(expr, x_values)
        points = [{"x": round(xv, 6), "y": yv} for xv, yv in zip(x_values, y_values)]
        return _ok({"expr": expr, "x_min": x_min, "x_max": x_max, "points": points})
    except Exception as e:
        return _err(str(e))


@bp.route("/regression/linear", methods=["POST"])
def api_reg():
    data = request.get_json(silent=True) or {}
    try:
        require_fields(data, ["x", "y"])
        xs = _nums(data["x"])
        ys = _nums(data["y"])
        if len(xs) == 0 or len(ys) == 0:
            return _err("Provide x and y values")
        if len(xs) != len(ys):
            return _err("x and y must have same length")
        res = linear_regression(xs, ys)
        return _ok(res)
    except Exception as e:
        return _err(str(e))


# ============ VECTORS ============

@bp.route("/vector/operations", methods=["POST"])
def api_vector_ops():
    data = request.get_json(silent=True) or {}
    try:
        require_fields(data, ["u", "v"])
        u = _nums(data["u"])
        v = _nums(data["v"])
        if len(u) == 0 or len(v) == 0:
            return _err("Provide both vectors")
        if len(u) != len(v):
            return _err("Vectors must have the same dimension")
        len_u = vector_length(u)
        len_v = vector_length(v)
        angle_rad = vector_angle(u, v) if len_u > 0 and len_v > 0 else None
        res = {
            "length_u": len_u,
            "length_v": len_v,
            "add": vector_add(u, v),
            "sub": vector_sub(u, v),
            "dot": dot_product(u, v),
            "angle_rad": angle_rad,
            "angle_deg": math.degrees(angle_rad) if angle_rad is not None else None,
            "angle_defined": angle_rad is not None,
            "orthogonal": are_orthogonal(u, v),
            "collinear": are_collinear(u, v),
            "proj_u_on_v": vector_projection(u, v) if len_v > 0 else None,
        }
        if len(u) == 3:
            res["cross"] = cross_product(u, v)
        return _ok(res)
    except Exception as e:
        return _err(str(e))


@bp.route("/vector/distance-point-line", methods=["POST"])
def api_dist_point_line():
    data = request.get_json(silent=True) or {}
    try:
        require_fields(data, ["p", "line_point", "line_dir"])
        p = [float(x) for x in data["p"]]
        lp = [float(x) for x in data["line_point"]]
        ld = [float(x) for x in data["line_dir"]]
        if len(p) != 3 or len(lp) != 3 or len(ld) != 3:
            return _err("Requires 3D vectors")
        return _ok({"distance": distance_point_line(p, lp, ld)})
    except Exception as e:
        return _err(str(e))


@bp.route("/vector/distance-point-plane", methods=["POST"])
def api_dist_point_plane():
    data = request.get_json(silent=True) or {}
    try:
        require_fields(data, ["p", "plane_point", "plane_normal"])
        p = [float(x) for x in data["p"]]
        pp = [float(x) for x in data["plane_point"]]
        pn = [float(x) for x in data["plane_normal"]]
        return _ok({"distance": distance_point_plane(p, pp, pn)})
    except Exception as e:
        return _err(str(e))


# ============ PROBABILITY ============

@bp.route("/probability/binomial", methods=["POST"])
def api_binomial():
    data = request.get_json(silent=True) or {}
    try:
        require_fields(data, ["n", "k", "p"])
        n = int(data["n"])
        k = int(data["k"])
        p = float(data["p"])
        return _ok({
            "pmf": binomial_probability(n, k, p),
            "cdf": binomial_cdf(n, k, p),
            "coefficient": binomial_coefficient(n, k),
            "mean": n * p,
            "variance": n * p * (1 - p),
        })
    except Exception as e:
        return _err(str(e))


@bp.route("/probability/normal", methods=["POST"])
def api_normal():
    data = request.get_json(silent=True) or {}
    try:
        require_fields(data, ["x"])
        x = float(data["x"])
        mu = float(data.get("mu", 0))
        sigma = float(data.get("sigma", 1))
        if sigma <= 0:
            return _err("sigma must be positive")
        return _ok({
            "pdf": normal_pdf(x, mu, sigma),
            "cdf": normal_cdf(x, mu, sigma),
        })
    except Exception as e:
        return _err(str(e))


@bp.route("/probability/stats", methods=["POST"])
def api_stats():
    data = request.get_json(silent=True) or {}
    try:
        require_fields(data, ["data"])
        xs = _nums(data["data"])
        if len(xs) < 2:
            return _err("Need at least 2 data points")

        from collections import Counter

        counts = Counter(xs)
        max_count = max(counts.values())
        modes = [value for value, count in counts.items() if count == max_count]

        res = {
            "mean": mean(xs),
            "median": median(xs),
            "mode": modes,
            "variance": variance(xs),
            "std_dev": std_dev(xs),
            "variance_sample": variance(xs, sample=True),
            "variance_population": variance(xs, sample=False),
            "std_sample": std_dev(xs, sample=True),
            "std_population": std_dev(xs, sample=False),
            "q1": quantile(xs, 0.25),
            "q2": quantile(xs, 0.50),
            "q3": quantile(xs, 0.75),
            "min": min(xs),
            "max": max(xs),
            "range": max(xs) - min(xs),
            "iqr": quantile(xs, 0.75) - quantile(xs, 0.25),
            "n": len(xs),
        }
        if "data2" in data:
            ys = _nums(data["data2"])
            if len(ys) != len(xs):
                return _err("Datasets must have same length")
            res["covariance"] = covariance(xs, ys)
            res["correlation"] = correlation(xs, ys)
        return _ok(res)
    except Exception as e:
        return _err(str(e))


@bp.route("/probability/quantile", methods=["POST"])
def api_quantile():
    data = request.get_json(silent=True) or {}
    try:
        require_fields(data, ["data", "q"])
        xs = [float(x) for x in data["data"]]
        q = float(data["q"])
        return _ok({"quantile": quantile(xs, q)})
    except Exception as e:
        return _err(str(e))


# ============ NUMERICAL METHODS ============

@bp.route("/numerical/bisection", methods=["POST"])
def api_bisection():
    data = request.get_json(silent=True) or {}
    try:
        require_fields(data, ["expr", "a", "b"])
        expr = data["expr"]
        a = float(data["a"])
        b = float(data["b"])
        tol = float(data.get("tol", 1e-10))
        max_iter = int(data.get("max_iter", 100))
        f_expr, x_sym = _parse_expression_1d(expr)
        f = lambdify(x_sym, f_expr, modules=["math"])
        root, iters, table = bisection(f, a, b, tol=tol, max_iter=max_iter)
        def _num(v):
            try:
                r = float(v)
            except (TypeError, ValueError):
                return None
            return r if math.isfinite(r) else None
        table = [
            {k: _num(v) for k, v in row.items()}
            for row in table
        ]
        return _ok({
            "root": _num(root),
            "iterations": iters,
            "table": table,
            "f_root": _num(f(root)),
        })
    except Exception as e:
        return _err(str(e))


@bp.route("/numerical/newton", methods=["POST"])
def api_newton():
    data = request.get_json(silent=True) or {}
    try:
        require_fields(data, ["expr", "df_expr", "x0"])
        expr = data["expr"]
        df_expr = data["df_expr"]
        x0 = float(data["x0"])
        tol = float(data.get("tol", 1e-10))
        max_iter = int(data.get("max_iter", 100))
        f_expr, x_sym = _parse_expression_1d(expr)
        df, _ = _parse_expression_1d(df_expr)
        f = lambdify(x_sym, f_expr, modules=["math"])
        df_func = lambdify(x_sym, df, modules=["math"])
        root, iters, table = newton(f, df_func, x0, tol=tol, max_iter=max_iter)
        def _num(v):
            try:
                r = float(v)
            except (TypeError, ValueError):
                return None
            return r if math.isfinite(r) else None
        table = [
            {k: _num(v) for k, v in row.items()}
            for row in table
        ]
        return _ok({
            "root": _num(root),
            "iterations": iters,
            "table": table,
            "f_root": _num(f(root)),
        })
    except Exception as e:
        return _err(str(e))


@bp.route("/numerical/integrate", methods=["POST"])
def api_numerical_integrate():
    data = request.get_json(silent=True) or {}
    try:
        require_fields(data, ["expr", "a", "b"])
        expr = data["expr"]
        a = float(data["a"])
        b = float(data["b"])
        n = int(data.get("n", 1000))
        f_expr, x_sym = _parse_expression_1d(expr)
        f = lambdify(x_sym, f_expr, modules=["math"])
        trap = trapezoidal(f, a, b, n)
        simp = simpson(f, a, b, n) if n % 2 == 0 else None
        return _ok({
            "trapezoidal": trap,
            "simpson": simp,
            "n": n,
        })
    except Exception as e:
        return _err(str(e))


# SYMBOLIC_TEST_MARKER

def _parse_matrix_sympy(data, allow_symbols=False):
    """Разбирает матрицу из строки вида '1 2\\n3 4' в sympy.Matrix.

    ``allow_symbols=True`` разрешает ячейки с переменными (``x``, ``a+1``…) —
    его передают только символьные эндпоинты ``/api/symbolic/*``.
    """
    if isinstance(data, str):
        text = data
    elif isinstance(data, dict):
        require_fields(data, ["matrix"])
        text = data["matrix"]
    else:
        raise sp_ValidationError("Ожидалась строка или список с матрицей.", code="bad_type")
    if isinstance(text, str):
        rows = [r.strip() for r in text.strip().splitlines() if r.strip()]
        matrix = [row.replace(",", " ").split() for row in rows]
    elif isinstance(text, (list, tuple)):
        matrix = text
    else:
        raise sp_ValidationError("Ожидалась строка или список с матрицей.", code="bad_type")
    return sp_parse_matrix(matrix, allow_symbols=allow_symbols)


def _plain_matrix(matrix):
    """SymPy-матрица → список строк для JSON (без потери точности)."""
    return [[str(matrix[i, j]) for j in range(matrix.cols)] for i in range(matrix.rows)]


def _serialize_steps(step_list):
    """StepList → JSON-совместимый словарь."""
    return {
        "title": step_list.title,
        "task_text": step_list.task_text,
        "result_text": step_list.result_text,
        "result_latex": step_list.result_latex,
        "steps": [
            {
                "title": step.title,
                "text": step.text,
                "latex": step.latex,
                "matrices": step.matrices,
                "notes": step.notes,
            }
            for step in step_list.steps
        ],
        "checks": step_list.checks,
        "notes": step_list.notes,
    }


def _parse_expression_1d(text):
    x = symbols("x")
    return sp_parse_expression(text, {"x": x}), x


def _function_from_expr(expr):
    """SymPy-выражение → быстрая численная функция с обработкой ошибок."""
    return lambdify(symbols("x"), expr, modules=["math"])


@bp.route("/symbolic/determinant", methods=["POST"])
def api_sym_det():
    data = request.get_json(silent=True) or {}
    try:
        m = _parse_matrix_sympy(data, allow_symbols=True)
        val = m.det()
        return _ok({
            "ok": True,
            "result": sp_expr_to_latex(val),
            "result_text": str(val),
            "explain": sp_explain("determinant", {"value": val, "rows": m.rows, "cols": m.cols}),
        })
    except Exception as e:
        return _err(str(e))


@bp.route("/symbolic/inverse", methods=["POST"])
def api_sym_inv():
    data = request.get_json(silent=True) or {}
    try:
        m = _parse_matrix_sympy(data, allow_symbols=True)
        inv = m.inv()
        return _ok({
            "ok": True,
            "result": sp_matrix_to_latex(inv),
            "result_text": sp.pretty(inv),
            "explain": sp_explain("inverse", {"determinant": m.det()}),
        })
    except Exception as e:
        return _err(str(e))


@bp.route("/symbolic/rref", methods=["POST"])
def api_sym_rref():
    data = request.get_json(silent=True) or {}
    try:
        m = _parse_matrix_sympy(data, allow_symbols=True)
        rref_mat, pivots = m.rref()
        return _ok({
            "ok": True,
            "result": sp_matrix_to_latex(rref_mat),
            "result_text": sp.pretty(rref_mat),
            "pivots": list(pivots),
            "explain": sp_explain("rref"),
        })
    except Exception as e:
        return _err(str(e))


@bp.route("/symbolic/solve", methods=["POST"])
def api_sym_solve():
    data = request.get_json(silent=True) or {}
    try:
        # The symbolic panel posts {"matrix": …, "b": …}; "a" is kept as an
        # alias because other solvers in this API use it.
        require_fields(data, ["b"])
        matrix_source = data.get("a") if data.get("a") is not None else data.get("matrix")
        if matrix_source is None:
            raise sp_ValidationError("Матрица не задана: передайте 'a' или 'matrix'.", code="empty")
        if not isinstance(matrix_source, str):
            matrix_source = {"matrix": matrix_source}
        A = _parse_matrix_sympy(matrix_source, allow_symbols=True)
        b = _parse_vector_sympy(data["b"], allow_symbols=True)
        if A.rows != b.rows:
            return _err(
                f"Число строк A ({A.rows}) должно совпадать с длиной b ({b.rows})."
            )
        sol = sp.linsolve((A, b))
        return _ok({
            "ok": True,
            "result": sp_expr_to_latex(sol),
            "result_text": str(sol),
            "explain": sp_explain("solve_gauss", {"kind": str(sol)}),
        })
    except Exception as e:
        return _err(str(e))


@bp.route("/symbolic/eigen", methods=["POST"])
def api_sym_eigen():
    data = request.get_json(silent=True) or {}
    try:
        m = _parse_matrix_sympy(data, allow_symbols=True)
        eigenvals = m.eigenvals()
        eigenvects = m.eigenvects()
        return _ok({
            "ok": True,
            "eigenvalues": [sp_expr_to_latex(val) for val, mult in eigenvals.items() for _ in range(mult)],
            "eigenvectors": [sp_matrix_to_latex(vec[2][0]) for vec in eigenvects],
            "explain": sp_explain("eigenvalues"),
        })
    except Exception as e:
        return _err(str(e))


@bp.route("/symbolic/lu", methods=["POST"])
def api_sym_lu():
    data = request.get_json(silent=True) or {}
    try:
        m = _parse_matrix_sympy(data, allow_symbols=True)
        result = m.LUdecomposition()
        if len(result) == 3:
            L, U, perm = result
        else:
            L, U = result
            perm = None
        return _ok({
            "ok": True,
            "valid": True,
            "parts": {"L": sp_matrix_to_latex(L), "U": sp_matrix_to_latex(U)},
            "latex": {"L": sp_expr_to_latex(L), "U": sp_expr_to_latex(U)},
            "permutation": list(perm) if perm is not None else None,
            "description": "LU-разложение матрицы",
            "explain": sp_explain("lu"),
        })
    except Exception as e:
        return _err(str(e))


@bp.route("/symbolic/properties", methods=["POST"])
def api_sym_properties():
    data = request.get_json(silent=True) or {}
    try:
        m = _parse_matrix_sympy(data, allow_symbols=True)
        det = m.det()
        trace = m.trace()
        rank = m.rank()
        nullity = m.cols - rank
        is_sym = m == m.T
        is_orth = m * m.T == sp.eye(m.rows)
        return _ok({
            "ok": True,
            "symmetric": bool(is_sym),
            "orthogonal": bool(is_orth),
            "rank": int(rank),
            "nullity": int(nullity),
            "determinant": sp_expr_to_latex(det),
            "trace": sp_expr_to_latex(trace),
            "condition": sp_expr_to_latex(m.condition_number()),
            "explain": sp_explain("properties", {
                "rank": int(rank),
                "rows": m.rows,
                "cols": m.cols,
                "determinant": det,
            }),
        })
    except Exception as e:
        return _err(str(e))
# =============================================================================
# Дополнительные инструменты библиотеки
# =============================================================================

def _parse_vector_sympy(value, allow_symbols=False):
    """Вектор из строки/списка в sympy.Matrix (с сохранением дробей)."""
    if isinstance(value, str):
        tokens = value.replace(",", " ").split()
    elif isinstance(value, (list, tuple)):
        tokens = []
        for item in value:
            if isinstance(item, (list, tuple)):
                tokens.extend(item)
            else:
                tokens.append(item)
    else:
        raise sp_ValidationError("Вектор должен быть строкой или списком.", code="bad_type")
    if not tokens:
        raise sp_ValidationError("Вектор пуст.", code="empty")
    return sp.Matrix([
        sp_parse_expression(str(token)) if allow_symbols else sp_parse_expression(str(token), {})
        for token in tokens
    ])


@bp.route("/matrix/operations", methods=["POST"])
def api_matrix_operations():
    data = request.get_json(silent=True) or {}
    try:
        require_fields(data, ["a", "op"])
        a = parse_matrix(data["a"]).tolist()
        op = str(data.get("op", "add")).lower()
        if op == "add":
            require_fields(data, ["b"])
            return _ok({"matrix": matrix_add(a, parse_matrix(data["b"]).tolist())})
        if op in {"sub", "subtract"}:
            require_fields(data, ["b"])
            return _ok({"matrix": matrix_subtract(a, parse_matrix(data["b"]).tolist())})
        if op in {"mul", "multiply"}:
            require_fields(data, ["b"])
            return _ok({"matrix": matrix_multiply(a, parse_matrix(data["b"]).tolist())})
        if op in {"scalar", "scale"}:
            require_fields(data, ["scalar"])
            return _ok({"matrix": matrix_scalar(a, float(data["scalar"]))})
        if op in {"transpose", "t"}:
            return _ok({"matrix": transpose(parse_matrix(data["a"]))})
        return _err("Неизвестная матричная операция")
    except Exception as e:
        return _err(str(e))


@bp.route("/matrix/rref", methods=["POST"])
def api_matrix_rref():
    data = request.get_json(silent=True) or {}
    try:
        m = _parse_matrix_sympy(data)
        rref_matrix, pivots = m.rref()
        steps = sp_steps_rref(m)
        return _ok({
            "matrix": _plain_matrix(rref_matrix),
            "latex": sp_matrix_to_latex(rref_matrix),
            "pivots": list(pivots),
            "steps": _serialize_steps(steps),
        })
    except Exception as e:
        return _err(str(e))


@bp.route("/matrix/system", methods=["POST"])
def api_matrix_system():
    data = request.get_json(silent=True) or {}
    try:
        require_fields(data, ["a", "b"])
        a = _parse_matrix_sympy(data["a"])
        b = _parse_vector_sympy(data["b"])
        if a.rows != b.rows:
            return _err(
                f"Число строк A ({a.rows}) должно совпадать с длиной b ({b.rows})."
            )
        solution = sp_solve_system(a, b)
        steps = sp_steps_slau(a, b, method="gauss")
        return _ok({
            "kind": solution.kind,
            "solution": [
                {"variable": str(var), "value": str(value)}
                for var, value in solution.solution.items()
            ],
            "parametric": [
                {"variable": str(var), "value": str(value)}
                for var, value in solution.parametric.items()
            ],
            "free_variables": [str(var) for var in solution.free_variables],
            "rank_a": int(solution.rank_a),
            "rank_aug": int(solution.rank_aug),
            "n_vars": int(solution.n_vars),
            "check_ok": solution.check_ok,
            "check_matrix": _plain_matrix(solution.check_matrix) if solution.check_matrix is not None else None,
            "explanation": solution.explanation,
            "steps": _serialize_steps(steps),
        })
    except Exception as e:
        return _err(str(e))


@bp.route("/calculus/limit", methods=["POST"])
def api_limit():
    data = request.get_json(silent=True) or {}
    try:
        require_fields(data, ["expr", "point"])
        direction = str(data.get("direction", "+"))
        if direction not in {"+", "-", "both"}:
            direction = "+"
        if direction == "both":
            left = limit_value(data["expr"], data["point"], "-")
            right = limit_value(data["expr"], data["point"], "+")
            return _ok({
                "left": left, "right": right, "equal": left == right,
                "left_latex": sp_expr_to_latex(sp.sympify(left)),
                "right_latex": sp_expr_to_latex(sp.sympify(right)),
            })
        value = limit_value(data["expr"], data["point"], direction)
        return _ok({"value": value, "direction": direction, "latex": sp_expr_to_latex(sp.sympify(value))})
    except Exception as e:
        return _err(str(e))


@bp.route("/calculus/analyze", methods=["POST"])
def api_analyze():
    data = request.get_json(silent=True) or {}
    try:
        require_fields(data, ["expr"])
        x_min = float(data.get("x_min", -10))
        x_max = float(data.get("x_max", 10))
        if x_max <= x_min:
            return _err("x_max должен быть больше x_min")
        return _ok(analyze_function(data["expr"], x_min, x_max))
    except Exception as e:
        return _err(str(e))


@bp.route("/regression/polynomial", methods=["POST"])
def api_reg_polynomial():
    data = request.get_json(silent=True) or {}
    try:
        require_fields(data, ["x", "y"])
        xs = _nums(data["x"])
        ys = _nums(data["y"])
        if len(xs) != len(ys):
            return _err("x и y должны иметь одинаковую длину")
        return _ok(polynomial_regression(xs, ys, int(data.get("degree", 2))))
    except Exception as e:
        return _err(str(e))


@bp.route("/geometry/analyze", methods=["POST"])
def api_geometry_analyze():
    data = request.get_json(silent=True) or {}
    try:
        require_fields(data, ["p", "a", "b"])
        p = [float(v) for v in data["p"]]
        a = [float(v) for v in data["a"]]
        b = [float(v) for v in data["b"]]
        if len(p) != 3 or len(a) != 3 or len(b) != 3:
            return _err("Точки должны быть трёхмерными")
        direction = vector_sub(b, a)
        if vector_length(direction) == 0:
            return _err("Точки A и B должны быть различны")
        ap = vector_sub(p, a)
        ab = direction
        area = 0.5 * vector_length(cross_product(ab, ap))
        angle = vector_angle(ab, ap) if vector_length(ap) > 0 else None
        return _ok({
            "distance_ab": vector_length(ab),
            "midpoint_ab": [(a[i] + b[i]) / 2 for i in range(3)],
            "direction_ab": ab,
            "distance_p_line_ab": distance_point_line(p, a, ab),
            "distance_p_plane_ab": distance_point_plane(p, a, ab),
            "distance_ap": vector_length(ap),
            "angle_ab_ap_deg": math.degrees(angle) if angle is not None else None,
            "triangle_area_abp": area,
            "line_parametric": {
                "point": a,
                "direction": ab,
                "equations": [f"x = {a[0]} + {ab[0]}t", f"y = {a[1]} + {ab[1]}t", f"z = {a[2]} + {ab[2]}t"],
            },
        })
    except Exception as e:
        return _err(str(e))


@bp.route("/geometry/planimetry", methods=["POST"])
def api_planimetry():
    data = request.get_json(silent=True) or {}
    try:
        shape = str(data.get("shape", "triangle")).lower()
        if shape == "triangle":
            return _ok(triangle_solution(data["a"], data["b"], data["c"]))
        if shape == "circle":
            return _ok(circle_solution(data["r"]))
        if shape == "rectangle":
            return _ok(rectangle_solution(data["w"], data["h"]))
        return _err("Фигура должна быть triangle, circle или rectangle")
    except Exception as e:
        return _err(str(e))


@bp.route("/geometry/stereometry", methods=["POST"])
def api_stereometry():
    data = request.get_json(silent=True) or {}
    try:
        shape = str(data.get("shape", "sphere")).lower()
        if shape == "sphere":
            return _ok(sphere_solution(data["r"]))
        if shape == "cylinder":
            return _ok(cylinder_solution(data["r"], data["h"]))
        if shape == "cone":
            return _ok(cone_solution(data["r"], data["h"]))
        if shape == "box":
            return _ok(box_solution(data["a"], data["b"], data["c"]))
        return _err("Фигура должна быть sphere, cylinder, cone или box")
    except Exception as e:
        return _err(str(e))


@bp.route("/probability/combinatorics", methods=["POST"])
def api_combinatorics():
    data = request.get_json(silent=True) or {}
    try:
        require_fields(data, ["n", "k"])
        return _ok(combinatorics(data["n"], data["k"]))
    except Exception as e:
        return _err(str(e))


@bp.route("/probability/bayes", methods=["POST"])
def api_bayes():
    data = request.get_json(silent=True) or {}
    try:
        require_fields(data, ["prior", "sensitivity", "specificity"])
        return _ok(bayes(data["prior"], data["sensitivity"], data["specificity"]))
    except Exception as e:
        return _err(str(e))


@bp.route("/probability/simulate", methods=["POST"])
def api_simulate():
    data = request.get_json(silent=True) or {}
    try:
        require_fields(data, ["n", "p"])
        seed = data.get("seed")
        seed = int(seed) if seed not in (None, "") else None
        n_req = int(data["n"])
        trials_req = int(data.get("trials", 1000))
        if not (0 <= n_req <= 200):
            return _err("n должно быть от 0 до 200")
        if not (1 <= trials_req <= 100000):
            return _err("Число прогонов должно быть от 1 до 100000")
        return _ok(simulate_binomial(
            n_req,
            data["p"],
            trials_req,
            seed,
        ))
    except Exception as e:
        return _err(str(e))


@bp.route("/numerical/differentiate", methods=["POST"])
def api_numerical_differentiate():
    data = request.get_json(silent=True) or {}
    try:
        require_fields(data, ["expr", "x"])
        expr, x_sym = _parse_expression_1d(data["expr"])
        f = lambdify(x_sym, expr, modules=["math"])
        x_value = float(data["x"])
        h = float(data.get("h", 1e-5))
        method = str(data.get("method", "central"))
        approx = numerical_derivative(f, x_value, h, method)
        exact = float(sp.N(sp.diff(expr, x_sym).subs(x_sym, x_value)))
        return _ok({
            "approx": approx,
            "exact": exact,
            "error": abs(approx - exact),
            "h": h,
            "method": method,
        })
    except Exception as e:
        return _err(str(e))


@bp.route("/numerical/interpolate", methods=["POST"])
def api_interpolate():
    data = request.get_json(silent=True) or {}
    try:
        require_fields(data, ["points", "x_eval"])
        raw = data["points"]
        if isinstance(raw, str):
            rows = [line.strip() for line in raw.strip().splitlines() if line.strip()]
            points = []
            for row in rows:
                parts = row.replace(",", " ").split()
                if len(parts) != 2:
                    return _err("Каждая строка должна содержать x и y")
                points.append((float(parts[0]), float(parts[1])))
        else:
            points = [(float(p[0]), float(p[1])) for p in raw]
        return _ok(lagrange_interpolation(points, float(data["x_eval"])))
    except Exception as e:
        return _err(str(e))


@bp.route("/numerical/ode", methods=["POST"])
def api_ode():
    data = request.get_json(silent=True) or {}
    try:
        require_fields(data, ["expr", "x0", "y0", "x_end", "h"])
        x_sym = symbols("x")
        y_sym = symbols("y")
        expr = sp_parse_expression(data["expr"], {"x": x_sym, "y": y_sym})
        f = lambdify((x_sym, y_sym), expr, modules=["math"])
        method = str(data.get("method", "rk4")).lower()
        if method == "euler":
            points = euler_ode(f, data["x0"], data["y0"], data["x_end"], data["h"])
        elif method == "rk4":
            points = rk4_ode(f, data["x0"], data["y0"], data["x_end"], data["h"])
        else:
            return _err("Метод должен быть euler или rk4")
        return _ok({"method": method, "points": points, "count": len(points)})
    except Exception as e:
        return _err(str(e))
# ---------------------------------------------------------------------------
# Advanced calculators
# ---------------------------------------------------------------------------

@bp.route("/advanced/complex", methods=["POST"])
def api_advanced_complex():
    data = request.get_json(silent=True) or {}
    try:
        def _complex(text, field):
            raw = str(text if text is not None else "").strip()
            if raw == "":
                raise ValueError(f"Введите число {field}")
            cleaned = raw.replace("i", "I").replace("j", "I")
            cleaned = re.sub(r"(\d)I", r"\1*I", cleaned)
            value = sp.sympify(cleaned)
            value = sp.expand_complex(value)
            if value.has(sp.Symbol) or value.free_symbols:
                raise ValueError(f"Некорректное комплексное число {field}: {raw}")
            return value

        op = str(data.get("op", "add")).lower()
        if op not in {"add", "subtract", "multiply", "divide", "power", "conjugate", "modulus", "argument"}:
            return _err("Неизвестная операция")
        z1 = _complex(data.get("z1", ""), "z1")
        if op == "conjugate":
            result = sp.conjugate(z1)
        elif op == "modulus":
            result = sp.Abs(z1)
        elif op == "argument":
            result = sp.arg(z1)
        else:
            z2 = _complex(data.get("z2", ""), "z2")
            if op == "add":
                result = z1 + z2
            elif op == "subtract":
                result = z1 - z2
            elif op == "multiply":
                result = z1 * z2
            elif op == "divide":
                if sp.simplify(z2) == 0:
                    return _err("Деление на ноль: z2 не может быть нулём")
                result = sp.simplify(z1 / z2)
            else:  # power
                if z1 == 0 and (z2 == 0 or (getattr(z2, 'is_number', False) and z2.is_real is not False and sp.N(z2).is_real and float(sp.re(sp.N(z2))) < 0)):
                    return _err("0 в отрицательной степени не существует")
                result = sp.simplify(z1 ** z2)
        if result is sp.zoo or result is sp.nan or getattr(result, "is_finite", None) is False or result.has(sp.zoo, sp.nan):
            return _err("Результат не существует (деление на ноль)")
        return _ok({
            "result": str(result),
            "latex": sp_expr_to_latex(result),
        })
    except Exception as e:
        return _err(str(e))


@bp.route("/advanced/number-theory", methods=["POST"])
def api_advanced_number_theory():
    data = request.get_json(silent=True) or {}
    try:
        n = int(data.get("n", 0))
        m = int(data.get("m", 0)) if data.get("m") not in (None, "") else None
        if abs(n) > 10**18 or (m is not None and abs(m) > 10**18):
            return _err("Числа слишком большие; введите значения до 10^18 по модулю")
        op = str(data.get("op", "gcd")).lower()
        if op in {"factor", "phi", "isprime", "divisors"} and n == 0:
            return _err("Нуль нельзя разложить на множители; введите ненулевое n")
        if op == "gcd":
            if m is None:
                return _err("Нужны два числа")
            result = sp.gcd(n, m)
        elif op == "lcm":
            if m is None:
                return _err("Нужны два числа")
            result = sp.lcm(n, m)
        elif op == "factor":
            result = sp.factorint(n)
        elif op == "phi":
            result = sp.totient(n)
        elif op == "modinv":
            if m is None:
                return _err("Нужны два числа")
            result = sp.mod_inverse(n, m)
        elif op == "isprime":
            result = bool(sp.isprime(n))
        elif op == "divisors":
            result = sp.divisors(n)
        else:
            return _err("Неизвестная операция")
        return _ok({"result": str(result), "latex": sp_expr_to_latex(sp.sympify(result)) if not isinstance(result, (dict, list, bool)) else str(result)})
    except Exception as e:
        return _err(str(e))


@bp.route("/advanced/polynomial", methods=["POST"])
def api_advanced_polynomial():
    data = request.get_json(silent=True) or {}
    try:
        expr_text = str(data.get("expr", "x**2 - 4"))
        if len(expr_text) > 2000:
            return _err("Выражение слишком длинное")
        x = sp.symbols("x")
        poly = sp.sympify(expr_text)
        op = str(data.get("op", "roots")).lower()
        if op in {"roots", "factor", "degree"}:
            try:
                _poly = sp.Poly(poly, x)
            except Exception:
                return _err("Нужен многочлен от x, например x**2 - 4")
            if _poly.degree() is not None and _poly.degree() > 12:
                return _err("Степень многочлена не должна превышать 12")
        xval = data.get("xval")
        if op == "roots":
            result = sp.solve(poly, x)
        elif op == "factor":
            result = sp.factor(poly)
        elif op == "expand":
            result = sp.expand(poly)
        elif op == "derivative":
            result = sp.diff(poly, x)
        elif op == "integral":
            result = sp.integrate(poly, x)
        elif op == "value":
            if xval is None or str(xval).strip() == "":
                return _err("Нужно значение x")
            result = poly.subs(x, sp.sympify(xval))
        elif op == "degree":
            result = sp.Poly(poly, x).degree()
        else:
            return _err("Неизвестная операция")
        return _ok({"result": str(result), "latex": sp_expr_to_latex(result)})
    except Exception as e:
        return _err(str(e))


@bp.route("/linalg3d/transform", methods=["POST"])
def linalg3d_transform():
    data = request.get_json(silent=True) or {}
    m = data.get("matrix")
    try:
        import numpy as np
        A = np.array(m, dtype=float)
        if A.shape != (3, 3):
            return jsonify({"ok": False, "error": "matrix must be 3x3"}), 400
        det = float(np.linalg.det(A))
        # eigen
        try:
            w, v = np.linalg.eig(A)
            eig = [{"value": complex(x), "vector": [complex(y) for y in vec]} for x, vec in zip(w, v.T)]
        except Exception:
            eig = []
        # svd
        try:
            U, S, Vt = np.linalg.svd(A)
            svd = {"U": U.tolist(), "S": S.tolist(), "Vt": Vt.tolist()}
        except Exception:
            svd = None
        # lu
        try:
            from scipy.linalg import lu
            P, L, U = lu(A)
            lu_res = {"P": P.tolist(), "L": L.tolist(), "U": U.tolist()}
        except Exception:
            lu_res = None
        return jsonify({
            "ok": True,
            "det": det,
            "eigen": [{"value": {"re": x.real, "im": x.imag}, "vector": [{"re": y.real, "im": y.imag} for y in vec]} for x, vec in zip(w, v.T)] if eig else [],
            "svd": svd,
            "lu": lu_res,
        })
    except Exception as e:
        return jsonify({"ok": False, "error": str(e)}), 400
