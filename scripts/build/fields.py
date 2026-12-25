"""Distances to round forms and how to melt them together. Pure numpy. The sculpt, the bowl and everything in it are written with these."""
from functools import lru_cache
import numpy as np
A = np.array

def smin(a, b, k):
    h = np.maximum(k - np.abs(a - b), 0.0) / k
    return np.minimum(a, b) - h * h * k * 0.25
def smax(a, b, k):
    return -smin(-a, -b, k)
def sphere(p, c, r):
    return np.linalg.norm(p - A(c), axis=-1) - r
def sellip(p, c, r, e=2.0):
    """Super-ellipsoid, first-order corrected to a near-Euclidean distance."""
    r = A(r, float)
    q = np.abs(p - A(c)) / r + 1e-9
    rr = np.sum(q ** e, -1) ** (1.0 / e)
    g = np.linalg.norm(q ** (e - 1) / r * rr[..., None] ** (1 - e), axis=-1)
    return (rr - 1.0) / g
@lru_cache(None)
def _catmull(pts, n):
    P = A(pts, float)
    P = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]])
    out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1:i + 3]
        for t in np.linspace(0, 1, n, endpoint=False):
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t
                              + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    out.append(P[-2])
    return A(out)
def catmull(pts, n=10):
    """Catmull-Rom curve through points of any dimension. The same curves are asked for thousands of times, so they are kept."""
    return _catmull(tuple(tuple(float(x) for x in p) for p in pts), n)
def tube(p, ctrl, n=10):
    """Round tube through (x, y, z, radius) control points. Works in cache-sized blocks, one axis at a time."""
    c = catmull(ctrl, max(n, 24))
    p = np.asarray(p, float)
    out = np.empty(p.shape[0])
    for s in range(0, len(p), 4096):
        x, y, z = p[s:s + 4096].T.copy()
        best = np.full(len(x), 1e9)
        for a, e in zip(c[:-1], np.diff(c, axis=0)):
            u, v, w = x - a[0], y - a[1], z - a[2]
            t = u * e[0]
            t += v * e[1]
            t += w * e[2]
            t /= e[0] * e[0] + e[1] * e[1] + e[2] * e[2] + 1e-12
            np.clip(t, 0, 1, out=t)
            u -= t * e[0]
            v -= t * e[1]
            w -= t * e[2]
            u *= u
            v *= v
            w *= w
            u += v
            u += w
            np.sqrt(u, out=u)
            t *= e[3]
            u -= t
            u -= a[3]
            np.minimum(best, u, out=best)
        out[s:s + 4096] = best
    return out
def sstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)
def rot(axis, deg):
    a = np.radians(deg)
    c, s = np.cos(a), np.sin(a)
    return {'X': A([[1, 0, 0], [0, c, -s], [0, s, c]]),
            'Y': A([[c, 0, s], [0, 1, 0], [-s, 0, c]]),
            'Z': A([[c, -s, 0], [s, c, 0], [0, 0, 1]])}[axis]
