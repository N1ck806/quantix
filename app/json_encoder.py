"""
JSON-сериализация для SymPy-объектов.

Превращает sympy.Expr, sympy.Matrix и прочие типы в структуры,
которые можно отдать через Flask jsonify (int, float, str, list, dict).
"""
from __future__ import annotations

from typing import Any

import sympy as sp


def _to_jsonable(value: Any) -> Any:
    """Рекурсивно превращает sympy-объекты в JSON-сериализуемые."""
    if value is None or isinstance(value, (bool, int, float, str)):
        return value

    # sympy.Integer / sympy.Rational -> int или float
    if isinstance(value, sp.Basic):
        # 숫자
        if value.is_Number:
            try:
                f = float(value)
                # если целое — отдаём int
                if f == int(f):
                    return int(f)
                return f
            except (TypeError, ValueError):
                return str(value)
        # матрица
        if isinstance(value, sp.MatrixBase):
            return [[_to_jsonable(cell) for cell in row] for row in value.tolist()]
        # символ и выражение — строку
        return sp.latex(value)

    if isinstance(value, (list, tuple)):
        return [_to_jsonable(v) for v in value]

    if isinstance(value, dict):
        return {str(k): _to_jsonable(v) for k, v in value.items()}

    return str(value)


def to_jsonable(obj: Any) -> Any:
    """Публичная обёртка над _to_jsonable."""
    return _to_jsonable(obj)
