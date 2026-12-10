"""Math core: least squares regression."""

import numpy as np


def linear_regression(x, y):
    x = np.asarray(x, dtype=float).ravel()
    y = np.asarray(y, dtype=float).ravel()
    if x.shape != y.shape or x.size < 2:
        raise ValueError("invalid data")
    # QR-based stable solve
    A = np.vstack([x, np.ones_like(x)]).T
    coef = np.linalg.lstsq(A, y, rcond=None)[0]
    slope, intercept = coef
    pred = A @ coef
    resid = y - pred
    mse = float(np.mean(resid ** 2))
    rmse = float(np.sqrt(mse))
    ss_res = float(np.sum(resid ** 2))
    ss_tot = float(np.sum((y - y.mean()) ** 2))
    r2 = 1.0 - ss_res / ss_tot if ss_tot != 0 else 0.0
    return {
        "slope": float(slope),
        "intercept": float(intercept),
        "predictions": [float(v) for v in pred],
        "residuals": [float(v) for v in resid],
        "mse": mse,
        "rmse": rmse,
        "r2": r2,
    }
