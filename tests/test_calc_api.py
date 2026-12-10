"""Calculation-API regressions found by the audit.

Locks in:
* the symbolic panel could not accept variables at all — the parser rejected
  every cell containing ``x``/``a``, so ``/api/symbolic/*`` was numeric-only;
* ``/api/symbolic/solve`` demanded ``a`` while the panel posts ``matrix``;
* ``/api/matrix/random`` passed user dimensions straight to numpy (500 on
  negatives, tens of gigabytes on large ones);
* Newton's method returned ``nan`` as if it were a root when it diverged;
* attribute access (``x.__class__``) escaped the SymPy sandbox.
"""
import pytest


def _post(client, path, payload):
    response = client.post(path, json=payload)
    return response.status_code, (response.get_json() or {})


def test_symbolic_endpoints_accept_variables(client):
    symbolic = "x 1\n2 y"
    status, body = _post(client, "/api/symbolic/determinant", {"matrix": symbolic})
    assert status == 200, body.get("error")
    assert "x" in body["data"]["result_text"]

    status, body = _post(client, "/api/symbolic/inverse", {"matrix": symbolic})
    assert status == 200, body.get("error")
    assert "x" in body["data"]["result_text"]

    # rref of a generic 2x2 is the identity, so only assert it computed.
    status, body = _post(client, "/api/symbolic/rref", {"matrix": symbolic})
    assert status == 200, body.get("error")


def test_symbolic_determinant_is_correct(client):
    status, body = _post(client, "/api/symbolic/determinant", {"matrix": "x 1\n2 y"})
    assert status == 200
    assert body["data"]["result_text"] == "x*y - 2"


def test_symbolic_solve_accepts_matrix_key(client):
    """The panel posts {"matrix": …, "b": …}; "a" must keep working too."""
    status, body = _post(client, "/api/symbolic/solve", {"matrix": "x 1\n2 y", "b": "5 11"})
    assert status == 200, body.get("error")
    assert "x*y - 2" in body["data"]["result_text"]

    status, body = _post(client, "/api/symbolic/solve", {"a": "1 2\n3 4", "b": "5 11"})
    assert status == 200, body.get("error")
    assert body["data"]["result_text"] == "{(1, 2)}"


def test_numeric_matrix_endpoints_stay_strict(client):
    """/api/matrix/* must still refuse variables — they compute floats."""
    status, body = _post(client, "/api/matrix/rref", {"matrix": "x 1\n2 3"})
    assert status == 400
    assert "переменн" in body["error"]


@pytest.mark.parametrize("payload", [
    {"rows": -3, "cols": 4},
    {"rows": 0, "cols": 2},
    {"rows": 100000, "cols": 100000},
    {"rows": "abc", "cols": 2},
    {"rows": None},
])
def test_random_matrix_rejects_bad_dimensions(client, payload):
    status, body = _post(client, "/api/matrix/random", payload)
    assert status == 400, f"{payload} produced {status}"
    assert body["ok"] is False


def test_random_matrix_returns_requested_shape(client):
    status, body = _post(client, "/api/matrix/random", {"rows": 3, "cols": 4})
    assert status == 200
    matrix = body["data"]["matrix"]
    assert len(matrix) == 3 and all(len(row) == 4 for row in matrix)


def test_normalize_rejects_huge_dimensions(client):
    status, _body = _post(client, "/api/matrix/normalize", {"text": "1 2", "rows": 10**7, "cols": 10**7})
    assert status == 400


@pytest.mark.parametrize("expression,derivative,x0", [
    ("x**3 - 3*x + 1", "3*x**2 - 3", 0.0),
    ("x**3 - 2*x + 2", "3*x**2 - 2", 0.0),   # classic cycling start
    ("exp(x)", "exp(x)", -700.0),            # derivative underflows to zero
    ("x**2 + 1", "2*x", 1.0),                # no real root at all
])
def test_newton_never_returns_a_fake_root(client, expression, derivative, x0):
    """Either a genuine root or a clear 400 — never nan presented as an answer.

    Before the fix the loop handed back its last guess unconditionally, so a
    diverging start produced ``nan``/``inf`` in the ``root`` field with a 200.
    """
    import math

    status, body = _post(client, "/api/numerical/newton", {
        "expr": expression, "df_expr": derivative, "x0": x0, "max_iter": 40,
    })
    if status == 400:
        assert body["ok"] is False and body["error"]
        return
    root = body["data"]["root"]
    assert math.isfinite(root), f"{expression} from {x0} returned {root}"


def test_newton_acceptable_residual(client):
    """When it does report a root, the residual really is small."""
    import math

    status, body = _post(client, "/api/numerical/newton", {
        "expr": "x**3 - 3*x + 1", "df_expr": "3*x**2 - 3", "x0": 0.0,
    })
    assert status == 200, body.get("error")
    root = body["data"]["root"]
    assert math.isfinite(root)
    assert abs(root**3 - 3 * root + 1) < 1e-9


def test_newton_still_finds_a_root(client):
    status, body = _post(client, "/api/numerical/newton", {
        "expr": "x**2 - 2", "df_expr": "2*x", "x0": 1.0,
    })
    assert status == 200, body.get("error")
    assert body["data"]["root"] == pytest.approx(2 ** 0.5, abs=1e-9)


@pytest.mark.parametrize("cell", ["x.__class__", "1.0.__class__.__bases__", "x.__class__.mro()"])
def test_attribute_access_is_refused(client, cell):
    status, body = _post(client, "/api/symbolic/determinant", {"matrix": f"{cell} 1\n2 3"})
    assert status == 400
    assert "Недопустимые символы" in body["error"]


def test_gauss_steps_report_a_real_residual(client):
    status, body = _post(client, "/api/matrix/solve-steps", {
        "a": "4 -2 1\n3 6 -4\n2 1 8", "b": [1, 2, 3],
    })
    assert status == 200, body.get("error")
    check = [step for step in body["data"]["steps"] if step.startswith("check:")]
    assert check, "the elimination steps no longer verify the solution"
    assert float(check[0].split("=")[1]) < 1e-9
