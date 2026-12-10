import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from app import create_app
from app.math_core.calculus import derivative, integral
from app.math_core.matrix import determinant


def test_det():
    assert abs(determinant([[1,2],[3,4]]) + 2) < 1e-9


def test_derivative():
    assert derivative("x**2", point=3) == 6.0


def test_integral():
    assert abs(integral("x", a=0, b=2) - 2.0) < 1e-9


def test_client():
    app = create_app()
    c = app.test_client()
    r = c.post("/api/matrix/determinant", json={"matrix": "1 2\n3 4"})
    assert r.status_code == 200
    assert r.get_json()["ok"] is True
