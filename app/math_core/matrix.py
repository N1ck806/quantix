"""Math core: matrix operations with step-by-step solving."""

import numpy as np


def parse_matrix(text):
    rows = [r.strip() for r in text.strip().splitlines() if r.strip()]
    if not rows:
        raise ValueError("empty matrix")
    matrix = []
    for row in rows:
        parts = row.replace(",", " ").split()
        if not parts:
            raise ValueError("empty row")
        matrix.append([float(x) for x in parts])
    widths = {len(r) for r in matrix}
    if len(widths) != 1:
        raise ValueError("inconsistent row lengths")
    return np.array(matrix, dtype=float)


def normalize_matrix_text(text, rows=2, cols=2):
    # заполняем пустые клетки нулями
    lines = [line for line in text.splitlines() if line.strip() != ""]
    out = []
    for i in range(rows):
        if i < len(lines):
            parts = lines[i].replace(",", " ").split()
        else:
            parts = []
        row = []
        for j in range(cols):
            if j < len(parts) and parts[j] != "":
                try:
                    row.append(float(parts[j]))
                except ValueError:
                    row.append(0.0)
            else:
                row.append(0.0)
        out.append(row)
    return out


def determinant(m):
    a = np.asarray(m, dtype=float)
    if a.ndim != 2 or a.shape[0] != a.shape[1]:
        raise ValueError("matrix must be square")
    return float(np.linalg.det(a))


def solve_linear_steps(A, b):
    A = np.asarray(A, dtype=float).copy()
    b = np.asarray(b, dtype=float).ravel().copy()
    # Elimination overwrites both, so keep the originals for the final check.
    original_a = A.copy()
    original_b = b.copy()
    n = A.shape[0]
    steps = []
    # прямой ход
    for k in range(n):
        # выбор ведущего
        pivot = np.argmax(np.abs(A[k:, k])) + k
        if abs(A[pivot, k]) < 1e-12:
            raise ValueError("system has no unique solution")
        if pivot != k:
            A[[k, pivot]] = A[[pivot, k]]
            b[[k, pivot]] = b[[pivot, k]]
            steps.append(f"swap rows {k+1} and {pivot+1}")
        for i in range(k + 1, n):
            factor = A[i, k] / A[k, k]
            A[i, k:] -= factor * A[k, k:]
            b[i] -= factor * b[k]
            steps.append(f"R{i+1} = R{i+1} - ({factor:.4f}) R{k+1}")
    # обратный ход
    x = np.zeros(n)
    for i in range(n - 1, -1, -1):
        x[i] = (b[i] - np.dot(A[i, i + 1:], x[i + 1:])) / A[i, i]
    residual = float(np.linalg.norm(original_a @ x - original_b))
    steps.append(f"check: ||A*x - b|| = {residual:.3e}")
    return [float(v) for v in x], steps


def transpose(m):
    return np.asarray(m, dtype=float).T.tolist()


def random_matrix(rows, cols, lo=-5, hi=5):
    return np.random.randint(lo, hi + 1, size=(rows, cols)).astype(float).tolist()


def rank(m):
    a = np.asarray(m, dtype=float)
    return int(np.linalg.matrix_rank(a))

def inverse(m):
    a = np.asarray(m, dtype=float)
    if a.ndim != 2 or a.shape[0] != a.shape[1]:
        raise ValueError('matrix must be square')
    det = np.linalg.det(a)
    if abs(det) < 1e-12:
        raise ValueError('matrix is singular')
    return np.linalg.inv(a)

def solve_linear(A, b):
    A = np.asarray(A, dtype=float)
    b = np.asarray(b, dtype=float).ravel()
    if A.ndim != 2 or A.shape[0] != A.shape[1]:
        raise ValueError('A must be square')
    if b.shape[0] != A.shape[0]:
        raise ValueError('dimension mismatch')
    det = np.linalg.det(A)
    if abs(det) < 1e-12:
        raise ValueError('system has no unique solution')
    x = np.linalg.solve(A, b)
    residual = A @ x - b
    return x, float(np.linalg.norm(residual))

def eigen(m):
    a = np.asarray(m, dtype=float)
    if a.ndim != 2 or a.shape[0] != a.shape[1]:
        raise ValueError('matrix must be square')
    w, v = np.linalg.eig(a)
    return w, v


def trace(m):
    a = np.asarray(m, dtype=float)
    if a.ndim != 2 or a.shape[0] != a.shape[1]:
        raise ValueError('matrix must be square')
    return float(np.trace(a))


def charpoly(m):
    a = np.asarray(m, dtype=float)
    if a.ndim != 2 or a.shape[0] != a.shape[1]:
        raise ValueError('matrix must be square')
    # coefficients of det(lambda*I - A) from highest to lowest degree
    coeffs = np.poly(a)  # returns [1, c1, ..., cn]
    return [float(c) for c in coeffs]


def adjugate(m):
    a = np.asarray(m, dtype=float)
    if a.ndim != 2 or a.shape[0] != a.shape[1]:
        raise ValueError('matrix must be square')
    det = float(np.linalg.det(a))
    if abs(det) < 1e-12:
        # adjugate exists even for singular via cofactor transpose
        pass
    inv = None
    try:
        inv = np.linalg.inv(a)
    except np.linalg.LinAlgError:
        inv = None
    if inv is not None:
        return (det * inv).tolist()
    # fallback cofactor transpose for small matrices
    n = a.shape[0]
    cof = np.zeros((n, n))
    for i in range(n):
        for j in range(n):
            minor = np.delete(np.delete(a, i, axis=0), j, axis=1)
            cof[i, j] = ((-1) ** (i + j)) * float(np.linalg.det(minor))
    return cof.T.tolist()


def lu_decomposition(m):
    a = np.asarray(m, dtype=float)
    if a.ndim != 2 or a.shape[0] != a.shape[1]:
        raise ValueError('matrix must be square')
    n = a.shape[0]
    L = np.zeros((n, n))
    U = a.copy()
    P = np.eye(n)
    for k in range(n):
        pivot = np.argmax(np.abs(U[k:, k])) + k
        if abs(U[pivot, k]) < 1e-12:
            raise ValueError('matrix is singular for LU')
        if pivot != k:
            U[[k, pivot]] = U[[pivot, k]]
            P[[k, pivot]] = P[[pivot, k]]
            L[[k, pivot]] = L[[pivot, k]]
        for i in range(k + 1, n):
            factor = U[i, k] / U[k, k]
            L[i, k] = factor
            U[i, k:] -= factor * U[k, k:]
    np.fill_diagonal(L, 1.0)
    return P.tolist(), L.tolist(), U.tolist()


def condition_number(m):
    a = np.asarray(m, dtype=float)
    if a.ndim != 2 or a.shape[0] != a.shape[1]:
        raise ValueError('matrix must be square')
    return float(np.linalg.cond(a))


def nullity(m):
    a = np.asarray(m, dtype=float)
    return int(a.shape[1] - int(np.linalg.matrix_rank(a)))


def is_symmetric(m):
    a = np.asarray(m, dtype=float)
    if a.ndim != 2 or a.shape[0] != a.shape[1]:
        return False
    return bool(np.allclose(a, a.T, atol=1e-9))


def is_orthogonal(m):
    a = np.asarray(m, dtype=float)
    if a.ndim != 2 or a.shape[0] != a.shape[1]:
        return False
    return bool(np.allclose(a @ a.T, np.eye(a.shape[0]), atol=1e-7))


def matrix_power(m, p):
    a = np.asarray(m, dtype=float)
    if a.ndim != 2 or a.shape[0] != a.shape[1]:
        raise ValueError('matrix must be square')
    p = int(p)
    return np.linalg.matrix_power(a, p).tolist()


def matrix_norm(m, ord=None):
    a = np.asarray(m, dtype=float)
    return float(np.linalg.norm(a, ord=ord))
