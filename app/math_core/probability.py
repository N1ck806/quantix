"""Math core: probability and statistics."""
import math


def factorial(n):
    """n! for non-negative integer n."""
    if n < 0:
        raise ValueError("Factorial is not defined for negative numbers")
    return math.factorial(n)


def binomial_coefficient(n, k):
    """Binomial coefficient n choose k."""
    if n < 0 or k < 0 or k > n:
        raise ValueError("Invalid n or k for binomial coefficient")
    return math.comb(n, k)


def binomial_probability(n, k, p):
    """P(X = k) for Binomial(n, p)."""
    if n < 0 or k < 0 or k > n:
        raise ValueError("Invalid n or k")
    if not (0.0 <= p <= 1.0):
        raise ValueError("p must be in [0, 1]")
    return math.comb(n, k) * (p ** k) * ((1 - p) ** (n - k))


def binomial_cdf(n, k, p):
    """P(X <= k) for Binomial(n, p)."""
    return sum(binomial_probability(n, i, p) for i in range(k + 1))


def normal_pdf(x, mu=0.0, sigma=1.0):
    """Probability density function of Normal(mu, sigma)."""
    if sigma <= 0:
        raise ValueError("sigma must be positive")
    return (1.0 / (sigma * math.sqrt(2 * math.pi))) * math.exp(-0.5 * ((x - mu) / sigma) ** 2)


def normal_cdf(x, mu=0.0, sigma=1.0):
    """Cumulative distribution function of Normal(mu, sigma)."""
    if sigma <= 0:
        raise ValueError("sigma must be positive")
    return 0.5 * (1 + math.erf((x - mu) / (sigma * math.sqrt(2))))


def mean(data):
    """Arithmetic mean."""
    if not data:
        raise ValueError("Data is empty")
    return sum(data) / len(data)


def median(data):
    """Median."""
    if not data:
        raise ValueError("Data is empty")
    s = sorted(data)
    n = len(s)
    mid = n // 2
    if n % 2 == 1:
        return s[mid]
    return (s[mid - 1] + s[mid]) / 2


def variance(data, sample=True):
    """Variance (sample by default)."""
    if len(data) < 2:
        raise ValueError("Need at least 2 data points")
    m = mean(data)
    ss = sum((x - m) ** 2 for x in data)
    denom = len(data) - 1 if sample else len(data)
    return ss / denom


def std_dev(data, sample=True):
    """Standard deviation."""
    return math.sqrt(variance(data, sample))


def covariance(x, y, sample=True):
    """Covariance between two datasets."""
    if len(x) != len(y):
        raise ValueError("Datasets must have same length")
    if len(x) < 2:
        raise ValueError("Need at least 2 data points")
    mx, my = mean(x), mean(y)
    ss = sum((a - mx) * (b - my) for a, b in zip(x, y))
    denom = len(x) - 1 if sample else len(x)
    return ss / denom


def correlation(x, y):
    """Pearson correlation coefficient."""
    if len(x) != len(y):
        raise ValueError("Datasets must have same length")
    if len(x) < 2:
        raise ValueError("Need at least 2 data points")
    cov = covariance(x, y)
    sx, sy = std_dev(x), std_dev(y)
    if sx == 0 or sy == 0:
        raise ValueError("One dataset has zero variance")
    return cov / (sx * sy)


def quantile(data, q):
    """Quantile q in [0, 1] using linear interpolation."""
    if not data:
        raise ValueError("Data is empty")
    if not (0.0 <= q <= 1.0):
        raise ValueError("q must be in [0, 1]")
    s = sorted(data)
    n = len(s)
    pos = q * (n - 1)
    lo = math.floor(pos)
    hi = math.ceil(pos)
    if lo == hi:
        return s[lo]
    frac = pos - lo
    return s[lo] * (1 - frac) + s[hi] * frac
