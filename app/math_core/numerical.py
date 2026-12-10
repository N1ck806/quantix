"""Math core: numerical methods."""
import math


def bisection(f, a, b, tol=1e-12, max_iter=100):
    """Bisection method for root finding on [a, b]. Returns (root, iterations, table)."""
    fa = f(a)
    fb = f(b)
    if fa == 0:
        return a, 0, [{"iter": 0, "a": a, "b": b, "x": a, "f_x": fa, "error": 0.0}]
    if fb == 0:
        return b, 0, [{"iter": 0, "a": a, "b": b, "x": b, "f_x": fb, "error": 0.0}]
    if fa * fb > 0:
        raise ValueError("Function must have opposite signs at endpoints")
    table = []
    for i in range(1, max_iter + 1):
        x = (a + b) / 2
        fx = f(x)
        err = abs(b - a) / 2
        table.append({"iter": i, "a": a, "b": b, "x": x, "f_x": fx, "error": err})
        if abs(fx) < tol or err < tol:
            return x, i, table
        if fa * fx < 0:
            b = x
            fb = fx
        else:
            a = x
            fa = fx
    return (a + b) / 2, max_iter, table


def newton(f, df, x0, tol=1e-12, max_iter=100):
    """Newton's method. Returns (root, iterations, table).

    The loop used to hand back the last guess no matter what happened, so a
    diverging or oscillating start produced ``nan``/``inf`` that the UI showed
    as if it were a root. Non-finite steps and a non-converged result now raise.
    """
    table = []
    x = float(x0)
    for i in range(1, max_iter + 1):
        fx = f(x)
        dfx = df(x)
        if not (math.isfinite(fx) and math.isfinite(dfx)):
            raise ValueError("Function left the real line; choose another x0")
        if abs(dfx) < 1e-15:
            raise ValueError("Derivative is zero; Newton's method fails")
        x_new = x - fx / dfx
        if not math.isfinite(x_new):
            raise ValueError("Newton's method diverged; choose another x0")
        err = abs(x_new - x)
        table.append({"iter": i, "x": x, "f_x": fx, "df_x": dfx, "x_new": x_new, "error": err})
        if err < tol or abs(fx) < tol:
            return x_new, i, table
        x = x_new
    residual = abs(f(x))
    if not math.isfinite(residual) or residual > max(tol * 100, 1e-6):
        raise ValueError(
            f"Newton's method did not converge in {max_iter} iterations; choose another x0"
        )
    return x, max_iter, table


def trapezoidal(f, a, b, n=1000):
    """Trapezoidal rule for numerical integration."""
    if n < 1:
        raise ValueError("n must be positive")
    h = (b - a) / n
    s = 0.5 * (f(a) + f(b))
    for i in range(1, n):
        s += f(a + i * h)
    return s * h


def simpson(f, a, b, n=1000):
    """Simpson's rule for numerical integration."""
    if n < 2 or n % 2 != 0:
        raise ValueError("n must be even and at least 2")
    h = (b - a) / n
    s = f(a) + f(b)
    for i in range(1, n):
        coeff = 4 if i % 2 == 1 else 2
        s += coeff * f(a + i * h)
    return s * h / 3
