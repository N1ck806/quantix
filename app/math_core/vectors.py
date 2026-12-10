"""Math core: vectors and analytic geometry."""
import math


def vector_length(v):
    """Euclidean norm of a vector."""
    return math.sqrt(sum(x * x for x in v))


def vector_add(u, v):
    """Component-wise addition."""
    if len(u) != len(v):
        raise ValueError("Vectors must have the same dimension")
    return [a + b for a, b in zip(u, v)]


def vector_sub(u, v):
    """Component-wise subtraction."""
    if len(u) != len(v):
        raise ValueError("Vectors must have the same dimension")
    return [a - b for a, b in zip(u, v)]


def vector_scale(s, v):
    """Scalar multiplication."""
    return [s * x for x in v]


def dot_product(u, v):
    """Scalar (dot) product."""
    if len(u) != len(v):
        raise ValueError("Vectors must have the same dimension")
    return sum(a * b for a, b in zip(u, v))


def cross_product(u, v):
    """Vector (cross) product in 3D."""
    if len(u) != 3 or len(v) != 3:
        raise ValueError("Cross product requires 3D vectors")
    return [
        u[1] * v[2] - u[2] * v[1],
        u[2] * v[0] - u[0] * v[2],
        u[0] * v[1] - u[1] * v[0],
    ]


def vector_angle(u, v):
    """Angle between two vectors in radians."""
    if len(u) != len(v):
        raise ValueError("Vectors must have the same dimension")
    d = dot_product(u, v)
    lu = vector_length(u)
    lv = vector_length(v)
    if lu == 0 or lv == 0:
        raise ValueError("Zero vector has no defined angle")
    cos = d / (lu * lv)
    cos = max(-1.0, min(1.0, cos))
    return math.acos(cos)


def vector_projection(u, v):
    """Projection of u onto v."""
    if len(u) != len(v):
        raise ValueError("Vectors must have the same dimension")
    lv2 = dot_product(v, v)
    if lv2 == 0:
        raise ValueError("Cannot project onto zero vector")
    coef = dot_product(u, v) / lv2
    return vector_scale(coef, v)


def are_orthogonal(u, v, tol=1e-12):
    """Check orthogonality."""
    return abs(dot_product(u, v)) < tol


def are_collinear(u, v, tol=1e-12):
    """Check collinearity (2D or 3D)."""
    if len(u) != len(v):
        raise ValueError("Vectors must have the same dimension")
    if len(u) == 2:
        cross = u[0] * v[1] - u[1] * v[0]
        return abs(cross) < tol
    # 3D: cross product is zero vector
    cp = cross_product(u, v)
    return vector_length(cp) < tol


def line_from_points(p1, p2):
    """Line through two points: returns (point, direction)."""
    if len(p1) != len(p2):
        raise ValueError("Points must have same dimension")
    return p1, vector_sub(p2, p1)


def distance_point_line(p, line_point, line_dir):
    """Distance from point to line in 3D."""
    w = vector_sub(p, line_point)
    cross = cross_product(w, line_dir)
    return vector_length(cross) / vector_length(line_dir)


def distance_point_plane(p, plane_point, plane_normal):
    """Distance from point to plane."""
    if len(p) != 3 or len(plane_point) != 3 or len(plane_normal) != 3:
        raise ValueError("Requires 3D vectors")
    normal_len = vector_length(plane_normal)
    if normal_len == 0:
        raise ValueError("Plane normal cannot be zero")
    w = vector_sub(p, plane_point)
    return abs(dot_product(w, plane_normal)) / normal_len
