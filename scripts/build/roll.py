"""How a bowl without feet gets about. He leans it on the edge of its foot ring and turns it there, as one walks a heavy jar over a floor.
Only lean and turn are animated. Where the bowl goes follows from one rule: the clay that touches the floor does not slide. Pure numpy, no Blender.
Lean kx: front edge down (he faces -y). ky: his left edge down (+x). yaw: from above, counterclockwise. Degrees, frames, units of the toy.
Leans on alternate sides with turns in opposite directions carry him forward, with turns in the same direction they turn him on the spot."""
import math
import numpy as np
A = np.asarray
def ring(sec, n=72):
    """Points of the foot that can touch the floor."""
    q = A([p for p in sec if p[1] < .030 and p[0] > .100]); l = np.r_[0, np.cumsum(np.hypot(*np.diff(q, axis=0).T))]; x = np.linspace(0, l[-1], 60); r, z = np.interp(x, l, q[:, 0]), np.interp(x, l, q[:, 1]); a = 2 * math.pi * np.arange(n) / n
    return np.stack([np.outer(np.sin(a), r).ravel(), np.outer(-np.cos(a), r).ravel(), np.tile(z, n)], 1)
def turn(kx, ky, yaw=0.):
    a, b, c = np.radians([kx, ky, yaw]); ca, sa, cb, sb, cc, sc = math.cos(a), math.sin(a), math.cos(b), math.sin(b), math.cos(c), math.sin(c)
    return A([[cc, -sc, 0], [sc, cc, 0], [0, 0, 1.]]) @ A([[cb, 0, sb], [0, 1, 0], [-sb, 0, cb]]) @ A([[1, 0, 0], [0, ca, -sa], [0, sa, ca]])
def lift(sec, deg):
    """How far the bowl rises when it leans by deg, so that its lowest point stays on the floor."""
    q = A([p for p in sec if p[1] < .06]); t = np.radians(np.atleast_1d(deg))[:, None]; return (q[:, 0] * np.sin(t) - q[:, 1] * np.cos(t)).max(1)
def fit(sec, top=16):
    """The same as a polynomial in the sine of the lean, for a driver: coefficients of s, s2, s3 and the largest error."""
    d = np.linspace(0, top, 200); s = np.sin(np.radians(d)); y = lift(sec, d); M = np.stack([s, s * s, s ** 3], 1); c = np.linalg.lstsq(M, y, rcond=None)[0]; return c, float(np.abs(M @ c - y).max())
def path(P, kx, ky, yaw, free=None, dx=None, dy=None, soft=.0005):
    """Places of the bowl for given leans and turns. free: 1 while he is in the air. dx, dy: keyed moves, meant for the air. Returns x, y and the height over the floor that the lean asks for."""
    n = len(kx); X = np.zeros((n, 2)); Z = np.zeros(n); last = None
    for i in range(n):
        M = turn(kx[i], ky[i], yaw[i]); h = P @ M[2]; Z[i] = -h.min(); w = np.exp(-(h - h.min()) / soft); c = (w[:, None] * P).sum(0) / w.sum()
        if last is not None:
            M0, c0 = last; m = (c + c0) / 2; go = ((M0 - M) @ m)[:2] if free is None or free[i] < .5 else np.zeros(2); X[i] = X[i - 1] + go
            if dx is not None: X[i] += (dx[i] - dx[i - 1], dy[i] - dy[i - 1])
        last = M, c
    return X[:, 0], X[:, 1], Z
def home(x, y, kx, ky, yaw):
    """He has to end where he began. What is left over is given back in small parts while he moves, never while he stands."""
    v = np.abs(np.gradient(kx)) + np.abs(np.gradient(ky)) + np.abs(np.gradient(yaw)); u = np.cumsum(v); u = u / u[-1] if u[-1] > 0 else u; e = (float(x[-1]), float(y[-1])); return x - e[0] * u, y - e[1] * u, e
def rattle(ff, jobs, K=26., e=.76, fps=24):
    """A bowl set down hard: it tips from edge to edge, each time less and quicker, and stops. jobs: (frame, lean in degrees, azimuth of the first edge). Returns kx and ky to add."""
    kx, ky = np.zeros(len(ff)), np.zeros(len(ff))
    for f0, amp, az in jobs:
        t0, side, a = f0, 1., math.radians(abs(amp)); b = az
        while a > math.radians(.12):
            v = math.sqrt(2 * K * a); T = 2 * v / K * fps; u = (ff - t0) / fps; on = (ff >= t0) & (ff < t0 + T); th = np.degrees(v * u - K * u * u / 2) * on * side; kx += th * math.cos(math.radians(b)); ky += th * math.sin(math.radians(b)); t0 += T; a *= e * e; side = -side; b += 13      # the edge it falls on wanders, as with a coin
    return kx, ky
