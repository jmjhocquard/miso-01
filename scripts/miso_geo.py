"""MISO / 01 - geometry kernel.

Every vinyl part is an original signed distance field (SDF) authored in
height-normalised units (toy height = 1.0, front = -Y, +X = character left).
The field is polygonised to quads with OpenVDB, relaxed tangentially and
re-projected on the exact iso-surface. Paint masks are stored as signed
distances per vertex, so the shader can cut razor-sharp "tampo" edges that
are finer than the mesh.
"""
import numpy as np
import openvdb as vdb

A = np.array


# ------------------------------------------------------------------ helpers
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


def catmull(pts, n=10):
    """Centripetal-ish Catmull-Rom resampling of N-d control points."""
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


def polyline(p, pts):
    """Nearest distance and normalised arc parameter to a polyline."""
    pts = A(pts, float)
    seg = np.linalg.norm(np.diff(pts, axis=0), axis=1)
    cum = np.concatenate([[0], np.cumsum(seg)]) / seg.sum()
    best = np.full(p.shape[0], 1e9)
    tt = np.zeros(p.shape[0])
    for i in range(len(pts) - 1):
        a, b = pts[i], pts[i + 1]
        ab = b - a
        t = np.clip(((p - a) @ ab) / (ab @ ab + 1e-12), 0, 1)
        d = np.linalg.norm(p - (a + t[:, None] * ab), axis=1)
        m = d < best
        best[m] = d[m]
        tt[m] = (cum[i] + t * (cum[i + 1] - cum[i]))[m]
    return best, tt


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


def curve1(x, xs, ys):
    """Smooth interpolation of a small table (monotone cubic), so profiles never show rings."""
    xs, ys = A(xs, float), A(ys, float)
    h, dl = np.diff(xs), np.diff(ys) / np.diff(xs)
    m = np.concatenate([[dl[0]], np.where(dl[1:] * dl[:-1] > 0, 2 * dl[1:] * dl[:-1] / np.where(dl[1:] + dl[:-1] == 0, 1, dl[1:] + dl[:-1]), 0), [dl[-1]]])
    x = np.clip(x, xs[0], xs[-1])
    i = np.clip(np.searchsorted(xs, x, side='right') - 1, 0, len(h) - 1)
    t = (x - xs[i]) / h[i]
    return ((2 * t ** 3 - 3 * t ** 2 + 1) * ys[i] + (t ** 3 - 2 * t ** 2 + t) * h[i] * m[i]
            + (-2 * t ** 3 + 3 * t ** 2) * ys[i + 1] + (t ** 3 - t ** 2) * h[i] * m[i + 1])


def sstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def rot(axis, deg):
    a = np.radians(deg)
    c, s = np.cos(a), np.sin(a)
    return {'X': A([[1, 0, 0], [0, c, -s], [0, s, c]]),
            'Y': A([[c, 0, s], [0, 1, 0], [-s, 0, c]]),
            'Z': A([[c, -s, 0], [s, c, 0], [0, 0, 1]])}[axis]


def grad(f, p, e=6e-4):
    k = A([[1, -1, -1], [-1, -1, 1], [-1, 1, -1], [1, 1, 1]], float)
    g = sum(ki * f(p + e * ki)[:, None] for ki in k)
    return g / (4 * e)


def mesh_sdf(f, lo, hi, h, relax=8):
    """Polygonise f=0 inside [lo, hi] with cell h -> (verts, quads, normals)."""
    lo, hi = A(lo, float), A(hi, float)
    n = np.ceil((hi - lo) / h).astype(int) + 1
    ax = [lo[i] + h * np.arange(n[i]) for i in range(3)]
    G = np.stack(np.meshgrid(*ax, indexing='ij'), -1).reshape(-1, 3)
    # sparse evaluation: a coarse pass finds the shell, only that shell is sampled finely
    b = 4
    ci = [np.minimum((np.arange(n[i]) // b) * b + b // 2, n[i] - 1) for i in range(3)]
    cu = [np.unique(c) for c in ci]
    CG = np.stack(np.meshgrid(*[ax[i][cu[i]] for i in range(3)], indexing='ij'), -1).reshape(-1, 3)
    CD = f(CG).reshape([len(c) for c in cu])
    up = CD[np.ix_(*[np.searchsorted(cu[i], ci[i]) for i in range(3)])].reshape(-1)
    near = np.abs(up) < h * b * 2.4
    D = up.copy()
    ids = np.nonzero(near)[0]
    for part in np.array_split(ids, max(1, len(ids) // 200000)):
        D[part] = f(G[part])
    D = np.clip(D, -4 * h, 4 * h).reshape(n).astype(np.float32)
    g = vdb.FloatGrid(4 * h)
    g.copyFromArray(D)
    g.transform = vdb.createLinearTransform(voxelSize=float(h))
    V, Q = g.convertToQuads(isovalue=0.0)
    V = V.astype(float) + lo
    Q = Q.astype(int)
    # drop unreferenced vertices, orient outward
    used = np.unique(Q)
    remap = -np.ones(len(V), int)
    remap[used] = np.arange(len(used))
    V, Q = V[used], remap[Q]
    E = np.vstack([Q[:, [0, 1]], Q[:, [1, 2]], Q[:, [2, 3]], Q[:, [3, 0]]])
    E = np.unique(np.sort(E, 1), axis=0)
    deg = np.bincount(E.ravel(), minlength=len(V)).astype(float)
    for it in range(relax + 3):
        gr = grad(f, V)
        gl = np.linalg.norm(gr, axis=1) + 1e-9
        nn = gr / gl[:, None]
        V = V - nn * np.clip(f(V) / gl, -h, h)[:, None]
        if it < relax:
            acc = np.stack([np.bincount(E[:, 0], V[E[:, 1], i], len(V)) +
                            np.bincount(E[:, 1], V[E[:, 0], i], len(V)) for i in range(3)], 1)
            L = acc / deg[:, None] - V
            V = V + 0.55 * (L - nn * np.sum(L * nn, 1)[:, None])
    fn = np.cross(V[Q[:, 2]] - V[Q[:, 0]], V[Q[:, 3]] - V[Q[:, 1]])
    if np.mean(np.sum(fn * nn[Q[:, 0]], 1)) < 0:
        Q = Q[:, ::-1]
    return V, Q, nn


# ------------------------------------------------------------ character form
EYE_R = 0.0600
LID_R = 0.0655          # mid-surface of the eyelid shell
LID_T = 0.0050          # half thickness
SOCKET = 0.0745


def _head_core(p):
    x, y, z = p[:, 0], p[:, 1], p[:, 2]
    s = 1.0 - 0.62 * (z - 0.60) - 0.9 * np.clip(z - 0.68, 0, 1) ** 2 * 4
    s = np.clip(s, 0.6, 1.25)
    q = np.stack([x / s, y / (0.5 + 0.5 * s), z], -1)
    d = sellip(q, (0, 0, 0.615), (0.308, 0.240, 0.192), 2.45)
    # soft muzzle and one heavier jowl: deliberate asymmetry
    d = smin(d, sellip(p, (0.012, -0.196, 0.520), (0.112, 0.058, 0.052)), 0.07)
    d = smin(d, sellip(p, (-0.205, -0.085, 0.522), (0.105, 0.105, 0.072)), 0.115)
    d = smin(d, sellip(p, (0.205, -0.085, 0.530), (0.098, 0.100, 0.066)), 0.115)
    return d


def _front_y(f, x, z):
    ys = np.linspace(-0.40, 0.0, 1601)
    d = f(np.stack([np.full_like(ys, x), ys, np.full_like(ys, z)], -1))
    return ys[np.argmax(d < 0)]


def surf_point(f, x, z, back=False):
    ys = np.linspace(0.40, 0.0, 1601) if back else np.linspace(-0.40, 0.0, 1601)
    d = f(np.stack([np.full_like(ys, x), ys, np.full_like(ys, z)], -1))
    return A([x, ys[np.argmax(d < 0)], z])


EYES = {}
for _s, _x, _z in (('L', 0.128, 0.603), ('R', -0.128, 0.603)):
    EYES[_s] = A([_x, _front_y(_head_core, _x, _z) + 0.0265, _z])

BOWL_C = A([0.334, -0.140, 0.850])
BOWL_R = 0.1040
CREST = [(-0.0120, 0.0060, 0.690, 0.1350), (-0.0270, 0.0110, 0.790, 0.0985), (-0.0345, 0.0130, 0.872, 0.0600), (-0.0330, 0.0115, 0.932, 0.0400),
         (-0.0080, 0.0035, 0.986, 0.0318), (0.0470, -0.0150, 1.0085, 0.0262), (0.1230, -0.0440, 1.003, 0.0228),
         (0.1910, -0.0750, 0.979, 0.0205), (0.2300, -0.0950, 0.942, 0.0192), (0.2415, -0.1000, 0.906, 0.0186)]
KNUCKLE = A(CREST[-1][:3])                 # ladle joint: the stalk ends in the middle of a ball, so it stays seated at any angle


def head(p):
    d = _head_core(p)
    # skull and crest are one casting: a single drawn-out drop, no collar
    d = smin(d, crest(p), 0.085)
    for s in 'LR':
        d = smax(d, -sphere(p, EYES[s], SOCKET), 0.014)
    # neck recess so the body plugs into the head like a real assembled toy
    d = smax(d, -sellip(p, (0, 0.0, 0.405), (0.148, 0.124, 0.056)), 0.012)
    return d


def crest(p):
    """The stalk stops inside the ladle ball, short of its centre, so it never shows through on the bowl side."""
    e = A(CREST[-1][:3]) - A(CREST[-2][:3])
    c = KNUCKLE + e / np.linalg.norm(e) * 0.046                          # a local ball cut: a plane would also slice the crest's root
    return smax(tube(p, CREST), 0.060 - np.linalg.norm(p - c, axis=1), 0.010)


def calyx(p, s):
    """Olive ball cap centred on the pod's pivot, flaring where it is glued to the skull."""
    q = p * A([1 if s == 'L' else -1, 1, 1])
    d = sphere(q, POD_CTRL[s][0], 0.0385)
    flare = tube(q, [(0.262, 0.030, 0.672, 0.0470), (0.284, 0.028, 0.671, 0.0405)], 4)
    return smin(d, flare, 0.012)


BOWL_TILT = rot('Y', 9) @ rot('X', -8)


def _bowl_section(r, z):
    """Cross-section of the ladle bowl: distance to the resin wall at radius r, height z."""
    shell = np.abs(np.hypot(r, z * 1.14) - BOWL_R) - 0.0052
    d = smax(shell, z - 0.010, 0.010)
    return smin(d, np.hypot(r - BOWL_R + 0.0002, z - 0.009) - 0.0092, 0.008)


def bowl(p):
    q = (p - BOWL_C) @ BOWL_TILT
    return _bowl_section(np.linalg.norm(q[:, :2], axis=1), q[:, 2])


def bowl_lathe(seg=168, turn=8.0, step=0.0075):
    """The bowl is a solid of revolution, so it is turned on a lathe: even rings refract cleanly."""
    a = np.radians(np.linspace(-90, 0, 200))
    out = np.stack([np.cos(a) * (BOWL_R + 0.0052), np.sin(a) * (BOWL_R + 0.0052) / 1.14], 1)
    b = np.radians(np.linspace(-20, 200, 160))
    lip = np.stack([BOWL_R - 0.0002 + 0.0092 * np.cos(b), 0.009 + 0.0092 * np.sin(b)], 1)
    inn = np.stack([np.cos(a) * (BOWL_R - 0.0052), np.sin(a) * (BOWL_R - 0.0052) / 1.14], 1)[::-1]
    c = np.vstack([out[out[:, 1] < 0.0], lip, inn[inn[:, 1] < 0.0]])
    f = lambda q: _bowl_section(np.abs(q[:, 0]), q[:, 1])
    e = 2e-5
    for _ in range(30):
        g = np.stack([f(c + [e, 0]) - f(c - [e, 0]), f(c + [0, e]) - f(c - [0, e])], 1) / (2 * e)
        c = c - g * (f(c) / (np.sum(g * g, 1) + 1e-9))[:, None]
    c[[0, -1], 0] = 0
    ds = np.linalg.norm(np.diff(c, axis=0), axis=1)
    c = c[np.concatenate([[True], ds > 1e-7])]
    ds = np.linalg.norm(np.diff(c, axis=0), axis=1)
    th = np.unwrap(np.arctan2(*np.diff(c, axis=0).T[::-1]))
    bend = np.convolve(np.pad(np.abs(np.concatenate([[0], np.diff(th)])), 4, mode='edge'), np.ones(9) / 9, 'valid')
    need = np.concatenate([[0], np.cumsum(ds / step + bend / np.radians(turn))])
    n = int(np.ceil(need[-1]))
    k = np.linspace(0, need[-1], n + 1)
    c = np.stack([np.interp(k, need, c[:, i]) for i in range(2)], 1)
    ang = 2 * np.pi * np.arange(seg) / seg
    ring = np.stack([np.cos(ang), np.sin(ang)], 1)
    V = [np.column_stack([ring * r, np.full(seg, z)]) for r, z in c[1:-1]]
    m = len(V)
    V = np.vstack(V + [[[0, 0, c[0, 1]], [0, 0, c[-1, 1]]]])
    F = [(i * seg + j, i * seg + (j + 1) % seg, (i + 1) * seg + (j + 1) % seg, (i + 1) * seg + j) for i in range(m - 1) for j in range(seg)]
    F += [(m * seg, (j + 1) % seg, j) for j in range(seg)]
    F += [(m * seg + 1, (m - 1) * seg + j, (m - 1) * seg + (j + 1) % seg) for j in range(seg)]
    return V @ BOWL_TILT.T + BOWL_C, F


def collar(p):
    """Ball knuckle on the stalk tip with one leaf tongue that grips the bowl from outside."""
    a = KNUCKLE - BOWL_C
    az = np.arctan2(a[1], a[0])
    R = BOWL_R + 0.0100
    pts = []
    for k, r in zip(np.linspace(0, 1, 7), (0.0225, 0.0225, 0.0218, 0.0200, 0.0172, 0.0140, 0.0110)):
        e = np.radians(16 - 66 * k)
        pts.append((*(BOWL_C + A([np.cos(e) * np.cos(az), np.cos(e) * np.sin(az), np.sin(e) / 1.14]) * R), r))
    c = catmull(pts, 10)
    rad = np.linalg.norm((p - BOWL_C) * A([1, 1, 1.14]), axis=1)
    dd, t = polyline(p, c[:, :3])
    w = np.interp(t, np.linspace(0, 1, len(c)), c[:, 3])
    leaf = smax(dd - w, np.abs(rad - R) - 0.0062, 0.007)
    o = A([np.cos(az), np.sin(az), 0])
    knob = tube(p, [(*KNUCKLE, 0.0290), (*(KNUCKLE + o * 0.005 - A([0, 0, 0.021])), 0.0250), (*(KNUCKLE + o * 0.011 - A([0, 0, 0.042])), 0.0185)], 8)
    knob = smax(knob, BOWL_R + 0.0015 - rad, 0.006)                      # it sits on the rim, nothing hangs inside
    return smin(knob, leaf, 0.018)


BEAN_C = BOWL_C + A([0.004, -0.008, -0.0300])


def _bean_frame():
    n = A([-0.20, -0.16, 0.96]) / np.linalg.norm([-0.20, -0.16, 0.96])     # hilum looks up, clear of the rim's refraction
    l = A([0.80, -0.35, 0.40])
    l = l - n * (l @ n)
    l /= np.linalg.norm(l)
    return np.stack([l, -n, np.cross(l, -n)], 1)


BEAN_R = _bean_frame()


def bean(p):
    q = (p - BEAN_C) @ BEAN_R
    d = sellip(q, (0, 0, 0), (0.0700, 0.0540, 0.0560), 2.15)
    d = smin(d, sellip(q, (0.0, -0.030, 0.0), (0.050, 0.026, 0.036)), 0.020)
    return smax(d, -sellip(q, (0.0, -0.0600, 0.0), (0.026, 0.0065, 0.0090)), 0.006)


def bean_gap(v):
    """Clearance between bean points (bowl rest space) and the inside of the bowl; negative = through the wall.
    Measured from the bowl's centre: the wall is so thin that a point beyond it looks 'outside' to a plain distance test."""
    q = (v - BOWL_C) @ BOWL_TILT
    r = np.linalg.norm(q * A([1, 1, 1.14]), axis=1)
    wall = BOWL_R - 0.0052 - r
    lip = np.where(np.linalg.norm(q[:, :2], axis=1) < BOWL_R, bowl(v), wall)
    g = np.where(q[:, 2] < 0.0, wall, np.where(q[:, 2] < 0.020, np.minimum(lip, wall + 0.0060), 1.0))
    return float(g.min())


def m_hilum(p):
    return sellip((p - BEAN_C) @ BEAN_R, (0.0, -0.0540, 0.0), (0.0230, 0.0130, 0.0072))


FOOT_C = {'L': A([0.136, 0.0, 0.0]), 'R': A([-0.136, 0.0, 0.0])}
ANKLE = A([0.0, 0.004, 0.112])             # ball joint, foot space: the leg ends in a sphere that turns inside the shoe
ANKLE_R = 0.0640
SOLE_H = 0.0280


def foot_local(p, s):
    sg = 1 if s == 'L' else -1
    return (p - FOOT_C[s]) @ rot('Z', 11 * sg) * A([sg, 1, 1])


def ankle(s):
    return foot_point(s, *ANKLE)


TOE_Y, HEEL_Y = -0.2548, 0.0948            # where the flat of the sole ends: roll pivots, foot space


def foot_point(s, x, y, z=0.0):
    """Foot space to toy space."""
    sg = 1 if s == 'L' else -1
    return FOOT_C[s] + rot('Z', 11 * sg) @ (A([x, y, z]) * A([sg, 1, 1]))


def foot_plan(q):
    """Footprint, seen from above: broad bulb toe, narrower heel, slightly fuller on the outside."""
    y = q[:, 1]
    w = 0.1130 - 0.0280 * sstep(-0.150, 0.045, y)
    x = (q[:, 0] - 0.0035) * 0.1130 / w
    return sellip(np.stack([x, y, np.zeros(len(q))], 1), (0, -0.0800, 0), (0.1130, 0.1740, 1.0), 2.5)


def foot(p, s):
    """Bulb-toed clog: a high round toe, a lower instep and a snug heel; two notches echo the finger grooves."""
    q = foot_local(p, s)
    x, y, z = q[:, 0], q[:, 1], q[:, 2]
    top = 0.0840 + 0.0270 * np.exp(-((y + 0.158) / 0.066) ** 2)
    zz = (z - SOLE_H + 0.004) / (top - SOLE_H + 0.004)
    front = 1 - sstep(-0.215, -0.150, y)
    lobe = 0.5 + 0.5 * np.cos(2 * np.pi * (x - 0.0015) / 0.0690)
    pl = foot_plan(q) + 0.0045 - 0.0050 * front * lobe
    lift = np.clip(zz, 0, None)
    # dome: the plan shrinks towards the top along a superellipse
    d = (np.clip(1 + pl / 0.1130, 0, None) ** 2.6 + lift ** 2.6) ** (1 / 2.6) - 1
    d = d * 0.0900
    for x0 in (-0.0330, 0.0360):
        t = np.clip((y + 0.262) / 0.080, 0, 1)
        d = smax(d, -(np.hypot(x - x0 * (1 - 0.10 * t), d) - 0.0046 * (1 - t ** 2)) - 0.03 * sstep(0.80, 1.0, t), 0.0130)
    d = smax(d, -(np.linalg.norm(q - ANKLE, axis=1) - ANKLE_R - 0.0022), 0.006)       # cup for the ankle ball
    return smax(d, SOLE_H - 0.004 - z, 0.006)


def sole(p, s):
    """Separate cream outsole: upright wall, crisp welt, shallow arch and the maker's mark pressed in."""
    q = foot_local(p, s)
    z = q[:, 2]
    pl = foot_plan(q)
    d = smax(pl - 0.0045, np.abs(z - SOLE_H / 2) - SOLE_H / 2, 0.0065)
    d = smax(d, -(np.hypot(pl - 0.0048, z - 0.0200) - 0.0036), 0.0050)                 # welt line
    arch = smax(pl + 0.0240, np.abs(q[:, 1] + 0.022) - 0.040, 0.045)
    d = smax(d, -smax(arch, z - 0.0060, 0.006), 0.007)
    sg = 1 if s == 'L' else -1
    k = 0.68
    line, soup = ladle_mark(sg * (q[:, 0] - 0.0035) / k - 0.043, (-q[:, 1] - 0.162) / k + 0.038)
    return smax(d, -smax(line * k, z - 0.0036, 0.0040), 0.0046)


SHOULDER = {'L': A([0.188, 0.000, 0.337]), 'R': A([-0.188, 0.000, 0.337])}
SHOULDER_R = 0.0480
ARM = [(0.188, 0.000, 0.337, 0.0415), (0.252, -0.010, 0.326, 0.0424), (0.307, -0.020, 0.300, 0.0385),
       (0.345, -0.024, 0.258, 0.0345)]
WRIST = A(ARM[3][:3])
MITT_R = rot('Z', 10) @ rot('Y', -26)      # hand frame: x across (thumb at -x), y towards the palm, -z along the fingers
CUFF_R, CUFF_H = 0.0425, 0.0070
# cloves: x and y of the centre line, half width and half thickness, against distance s from the wrist
CLOVE_S = [-0.012, 0.010, 0.035, 0.062, 0.092, 0.122, 0.160]
CLOVES = [dict(x=[-0.006, -0.0110, -0.0262, -0.0385, -0.0470, -0.0520, -0.0560], w=[0.0100, 0.0140, 0.0218, 0.0256, 0.0258, 0.0240, 0.0200], tip=0.1450),
          dict(x=[0.000, 0.0000, 0.0005, 0.0010, 0.0015, 0.0020, 0.0024], w=[0.0110, 0.0155, 0.0240, 0.0284, 0.0290, 0.0270, 0.0224], tip=0.1570),
          dict(x=[0.006, 0.0110, 0.0268, 0.0395, 0.0490, 0.0550, 0.0600], w=[0.0100, 0.0140, 0.0216, 0.0252, 0.0249, 0.0229, 0.0190], tip=0.1390)]
CLOVE_T = [0.0140, 0.0190, 0.0330, 0.0405, 0.0370, 0.0300, 0.0226]
CLOVE_Y = [0.000, 0.000, -0.001, 0.000, 0.004, 0.011, 0.023]


def _clove(x, y, sd, c):
    """One garlic clove: a plump finger that narrows into the wrist and closes in one round cap, with no knuckle ring."""
    r_end = 0.0360
    f = 0.157 / c['tip']
    cx, cy = curve1(sd * f, CLOVE_S, c['x']), curve1(sd * f, CLOVE_S, CLOVE_Y)
    w, th = curve1(sd * f, CLOVE_S, c['w']), curve1(sd * f, CLOVE_S, CLOVE_T)
    cap = np.clip(sd - (c['tip'] - r_end), 0, None) / r_end
    return (np.sqrt(((x - cx) / w) ** 2 + ((y - cy) / th) ** 2 + cap ** 2.6 + 1e-9) - 1) * w


def arm_w(V, s):
    """Skin weights (arm, fore, mitt) of an arm mesh in toy space. The shoulder ball and the hand are rigid. The wrist's turn is spread over
    the lower half of the arm only: half a turn about the wrist would push the skin beside the shoulder sideways and dent the arm."""
    t = lambda a, b, x: (lambda u: u * u * (3 - 2 * u))(np.clip((x - a) / (b - a), 0, 1))
    h = hand_local(V * A([1 if s == 'L' else -1, 1, 1]))[:, 2]
    a = np.maximum(t(.020, .085, h), 1 - t(.054, .066, np.linalg.norm(V - SHOULDER[s], axis=1)))
    m = np.minimum(1 - t(-.010, .045, h), 1 - a)
    return a, np.clip(1 - a - m, 0, 1), m


def hand_local(q):
    return (q - WRIST) @ MITT_R


def hand(m):
    """Clove hand: three cloves split from one bulb and a separate thumb clove."""
    x, y, sd = m[:, 0], m[:, 1], -m[:, 2]
    k = 0.0072 + 0.0400 * (1 - sstep(0.020, 0.104, sd))          # grooves fade out towards the wrist
    a, b, c = (_clove(x, y, sd, cl) for cl in CLOVES)
    d = smin(smin(a, b, k), c, k)
    d = smax(d, -sellip(m, (0.004, 0.058, -0.074), (0.040, 0.0260, 0.034)), 0.022)      # palm dish
    d = smin(d, sellip(m, (-0.030, 0.018, -0.048), (0.026, 0.025, 0.032)), 0.020)       # thumb pad
    th = tube(m, [(-0.022, 0.008, -0.026, 0.0225), (-0.052, 0.015, -0.036, 0.0250), (-0.082, 0.026, -0.045, 0.0238), (-0.103, 0.040, -0.056, 0.0180)], 8)
    return smin(d, th, 0.0120)


def hand_solid(m):
    """The hand alone, closed at the cuff, and the cuff itself: valid everywhere, so it can be used for contact tests."""
    return np.minimum(np.maximum(hand(m), m[:, 2] - 0.004), cuff(m))


def cuff(m):
    """Rolled cuff, in hand space."""
    h, rad = m[:, 2] + 0.001, np.hypot(m[:, 0], m[:, 1])
    return np.hypot(np.maximum(rad - CUFF_R + CUFF_H, 0), np.maximum(np.abs(h) - 0.0005, 0)) - CUFF_H


def arm(p, s):
    """Tapered vinyl arm, a rolled cuff and a clove hand."""
    q = p * A([1 if s == 'L' else -1, 1, 1])
    d = smin(tube(q, ARM), sphere(q, ARM[0][:3], SHOULDER_R), 0.016)      # a true ball: turning it never scrapes the socket
    m = hand_local(q)
    h = m[:, 2] + 0.001
    d = np.where(h > 0, d, np.maximum(d, -h - 0.004))
    hd = smax(hand(m), h - 0.004, 0.003)
    return smin(smin(d, cuff(m), 0.0030), hd, 0.0030)


HOOP_Z, HOOP_TILT = 0.2150, np.tan(np.radians(7.0))


def hoop_plane(p):
    return p[:, 2] - (HOOP_Z - HOOP_TILT * p[:, 0]) + 0.05 * (p[:, 1] + 0.02)


def _body_core(p):
    d = sellip(p, (0, -0.012, 0.2220), (0.260, 0.202, 0.1260), 2.05)
    return smin(d, sellip(p, (0, 0.010, 0.350), (0.142, 0.136, 0.108)), 0.150)


def hoop_ring(n=360):
    """Closed path of the barrel hoop on the torso: points, outward and up vectors."""
    a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    dr = np.stack([np.cos(a), np.sin(a)], 1)
    lo, hi = np.full(n, 0.05), np.full(n, 0.45)
    for _ in range(40):
        mid = (lo + hi) / 2
        xy = dr * mid[:, None] + A([0, -0.02])
        P = np.column_stack([xy, HOOP_Z - HOOP_TILT * xy[:, 0] - 0.05 * (xy[:, 1] + 0.02)])
        ins = _body_core(P) < 0
        lo, hi = np.where(ins, mid, lo), np.where(ins, hi, mid)
    out = grad(_body_core, P)
    out /= np.linalg.norm(out, axis=1)[:, None]
    tan = np.roll(P, -1, 0) - np.roll(P, 1, 0)
    tan /= np.linalg.norm(tan, axis=1)[:, None]
    up = np.cross(tan, -out)
    return P, out, up * np.sign(up[:, 2:3])


def hoop_braid(cycles=17, per=44, m=30):
    """Three-strand flat braid swept round the hoop path -> quads and per-vertex ring index."""
    n = cycles * per
    P, out, up = hoop_ring(n)
    V, F, R = [], [], []
    for k in range(3):
        ph = 2 * np.pi * np.arange(n) / per + 2 * np.pi * k / 3
        c = P + up * (0.0128 * np.sin(ph))[:, None] + out * (-0.0115 + 0.0056 * np.sin(2 * ph))[:, None]
        tg = np.roll(c, -1, 0) - np.roll(c, 1, 0)
        tg /= np.linalg.norm(tg, axis=1)[:, None]
        sd = np.cross(tg, out)
        sd /= np.linalg.norm(sd, axis=1)[:, None]
        nr = np.cross(sd, tg)
        o = len(V) * n * m
        phi = 2 * np.pi * np.arange(m) / m
        ang = np.arctan2(0.0066 * np.sin(phi), 0.0122 * np.cos(phi))      # even steps of the normal
        ring = c[:, None] + sd[:, None] * (0.0122 * np.cos(ang))[None, :, None] + nr[:, None] * (0.0066 * np.sin(ang))[None, :, None]
        V.append(ring.reshape(-1, 3))
        R.append(np.repeat(np.arange(n), m))
        i, j = np.meshgrid(np.arange(n), np.arange(m), indexing='ij')
        a, b = i * m + j, i * m + (j + 1) % m
        c2, d2 = ((i + 1) % n) * m + (j + 1) % m, ((i + 1) % n) * m + j
        F.append(np.stack([a, b, c2, d2], -1).reshape(-1, 4) + o)
    return np.vstack(V), np.vstack(F), P, np.concatenate(R)


def body(p):
    """Low-slung sack: miso paste settling inside its barrel hoop, on two short legs."""
    d = _body_core(p)
    d = smax(d, -(np.hypot(d * 0.9, hoop_plane(p) * 0.55) - 0.0170), 0.034)      # hoop bites in, belly bulges round it
    for s in 'LR':
        a = ankle(s)
        d = smin(d, tube(p, [(a[0] * 0.88, a[1], 0.190, 0.0560), (*a[:2], a[2] + .014, ANKLE_R - 0.0030), (*a, ANKLE_R)], 4), 0.026)
        d = smax(d, -sphere(p, SHOULDER[s], SHOULDER_R + 0.0030), 0.0055)       # even joint line round the shoulder ball
    return d


# Pods: two level pea pods, three peas each
POD_CTRL = [(0.298, 0.027, 0.670), (0.350, 0.021, 0.664), (0.388, 0.012, 0.618), (0.404, 0.003, 0.552), (0.408, -0.004, 0.480), (0.399, -0.012, 0.398)]
POD_CTRL = {'L': POD_CTRL, 'R': POD_CTRL}
POD_BEANS = (0.345, 0.590, 0.815)


def pod_curve(s):
    return catmull(POD_CTRL[s], 26)


def pod(p, s):
    q = p * A([1 if s == 'L' else -1, 1, 1])
    c = pod_curve(s)
    d, t = polyline(q, c)
    d = d - curve1(t, [0, 0.12, 0.35, 0.80, 0.92, 1.0], [0.0270, 0.0275, 0.0300, 0.0290, 0.0190, 0.0065])
    for b0 in POD_BEANS:
        i = int(round(b0 * (len(c) - 1)))
        d = smin(d, sphere(q, c[i], 0.0425), 0.0220)
    # one moulded bead along the outer edge, like the suture of a real pod
    tg = np.gradient(c, axis=0)
    tg /= np.linalg.norm(tg, axis=1)[:, None]
    cu = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))])
    cu /= cu[-1]
    lt = np.stack([-tg[:, 2], 0 * tg[:, 0], tg[:, 0]], 1)
    ci = np.stack([np.interp(t, cu, c[:, i]) for i in range(3)], 1)
    li = np.stack([np.interp(t, cu, lt[:, i]) for i in range(3)], 1)
    v = q - ci
    out = np.sum(v * li, 1)
    on = sstep(0.10, 0.22, t) * (1 - sstep(0.90, 0.99, t))
    bead = np.hypot(d, v[:, 1]) - 0.0036 * on + 0.0120 * (1 - on)          # fades out completely before both ends
    return smin(d, np.where(out > 0, bead, 0.05), 0.0050)


def lid(p, s):
    """Upper eyelid dome, modelled fully open-neutral: edge on the eye equator."""
    q = p - EYES[s]
    d = np.abs(np.linalg.norm(q, axis=1) - LID_R) - LID_T
    return smax(d, -(q[:, 2]), 0.0075)


LID_SHUT = 33.0                            # upper lid angle (degrees) at full closure


def _lid_edge(q):
    """Distance along the eyeball past the lower lid's edge: the lip in front, a hidden cut behind."""
    a = np.radians(LID_SHUT + 0.6)
    n, y = A([0, -np.sin(a), np.cos(a)]), A([0, 1.0, 0])
    h, b = q @ n, q[:, 1] - 0.022
    w = np.clip(0.5 + 0.5 * (b - h) / 0.040, 0, 1)
    g, d = (1 - w)[:, None] * n + w[:, None] * y, q / np.linalg.norm(q, axis=1)[:, None]
    along = np.linalg.norm(g - np.sum(g * d, 1)[:, None] * d, axis=1)
    return smax(h, b, 0.040) / np.clip(along, 0.35, None)


LOW_IN, LOW_OUT = EYE_R + 0.0005, LID_R + LID_T - 0.0001      # as thick as the upper lid, so shut lids lie flush
LIP_OUT, LIP_IN = 0.0075, LOW_OUT - LOW_IN - 0.0075          # edge radii: a full round lip outside, a small one on the eyeball


def lowlid(p, s):
    """Lower lid: the upper edge follows the shut position of the upper lid, so a closed eye is one calm, downward arc.
    It hugs the eyeball and ends in a soft lip, so there is no beak in profile."""
    q = p - EYES[s]
    v, r = _lid_edge(q), np.linalg.norm(q, axis=1)
    c = LOW_IN + LIP_IN                                       # both edge arcs meet here
    outer = np.hypot(np.clip(r - c, 0, None), np.clip(v + LIP_OUT, 0, None)) - LIP_OUT
    inner = np.hypot(np.clip(c - r, 0, None), np.clip(v + LIP_IN, 0, None)) - LIP_IN
    return np.where(r > c, outer, inner)


def lowlid_mesh(s, seg=144, face=30, edge=(10, 20), back=22):
    """Ordered rings from the middle of the lid over its lip and back inside, placed by the true distance to the edge,
    then projected onto the exact field."""
    c = A([0, -0.42, -1.0]) / np.linalg.norm([0.42, 1.0])
    e1 = A([1.0, 0, 0])
    e2 = np.cross(c, e1)
    ps = 2 * np.pi * np.arange(seg) / seg
    t = np.cos(ps)[:, None] * e1 + np.sin(ps)[:, None] * e2
    th = np.linspace(0.15, 2.2, 700)
    on = lambda a: np.cos(a)[:, None] * c + np.sin(a)[:, None] * t                    # one point per meridian
    R = (LOW_IN + LOW_OUT) / 2
    v = np.maximum.accumulate(np.stack([_lid_edge(on(np.full(seg, a)) * R) for a in th]), axis=0)
    at = lambda x: np.array([np.interp(x, v[:, k], th) for k in range(seg)])          # polar angle where the edge distance is x
    grade = lambda n: 1 - (1 - np.linspace(0, 1, n + 1)[1:-1]) ** 1.7                 # rings close up towards the edge
    mid = LOW_IN + LIP_IN
    rows = [(at(-LIP_OUT) * k, LOW_OUT) for k in grade(face)]
    rows += [(at(-LIP_OUT * (1 - np.sin(f))), mid + LIP_OUT * np.cos(f)) for f in np.linspace(0, np.pi / 2, edge[1] + 1)]
    rows += [(at(-LIP_IN * (1 - np.cos(f))), mid - LIP_IN * np.sin(f)) for f in np.linspace(0, np.pi / 2, edge[0] + 1)[1:]]
    rows += [(at(-LIP_IN) * k, LOW_IN) for k in grade(back)[::-1]]
    V = np.vstack([on(a) * r for a, r in rows] + [[c * LOW_OUT, c * LOW_IN]]) + EYES[s]
    for _ in range(12):
        f, g = lowlid(V, s), grad(lambda q: lowlid(q, s), V, 1e-4)
        V = V - (f / (np.sum(g * g, 1) + 1e-12))[:, None] * g
    m = len(rows)
    F = [(i * seg + j, (i + 1) * seg + j, (i + 1) * seg + (j + 1) % seg, i * seg + (j + 1) % seg) for i in range(m - 1) for j in range(seg)]
    F += [(m * seg, j, (j + 1) % seg) for j in range(seg)] + [(m * seg + 1, (m - 1) * seg + (j + 1) % seg, (m - 1) * seg + j) for j in range(seg)]
    return V, F


def eye_mesh(seg=96, turn=3.0, front=100.0):
    """Eyeball around the gaze axis (-Y). UVs: one undistorted disc for everything that can ever be seen, a small one behind."""
    n = int(180 / turn)
    th = np.radians(np.linspace(0, 180, n + 1))[1:-1]
    ph = 2 * np.pi * np.arange(seg) / seg
    V = np.vstack([np.stack([np.sin(t) * np.cos(ph), np.full(seg, -np.cos(t)), np.sin(t) * np.sin(ph)], 1) for t in th] + [[[0, -1.0, 0], [0, 1.0, 0]]])
    m = len(th)
    F = [(i * seg + j, i * seg + (j + 1) % seg, (i + 1) * seg + (j + 1) % seg, (i + 1) * seg + j) for i in range(m - 1) for j in range(seg)]
    F += [(m * seg, (j + 1) % seg, j) for j in range(seg)]
    F += [(m * seg + 1, (m - 1) * seg + j, (m - 1) * seg + (j + 1) % seg) for j in range(seg)]
    F = [f[::-1] for f in F]
    T = np.degrees(np.concatenate([np.repeat(th, seg), [0, np.pi]]))
    P = np.concatenate([np.tile(ph, m), [0, 0]])
    uv = []
    for f in F:
        t, p_ = T[list(f)], P[list(f)]
        if t.max() <= front + 1e-6:
            r, c = 0.40 * t / front, (0.41, 0.59)
        else:
            r, c = 0.15 * (180 - t) / (180 - front), (0.84, 0.16)
        uv += np.stack([c[0] + r * np.cos(p_), c[1] + r * np.sin(p_)], 1).tolist()
    return V * EYE_R, F, np.array(uv)


# ------------------------------------------------------------- paint masks
def _eye_angle(p, d):
    q = (p - EYES['L']) / np.linalg.norm(p - EYES['L'], axis=1)[:, None]
    return np.arccos(np.clip(q @ (A(d, float) / np.linalg.norm(d)), -1, 1)) * EYE_R


def m_iris(p):
    return _eye_angle(p, (0, -1, 0)) - 0.0400


def m_pupil(p):
    return _eye_angle(p, (0, -1, 0.10)) - 0.0345


def m_dot(p):
    return _eye_angle(p, (-0.24, -1, -0.13)) - 0.0080
def m_lash(p, s='L'):
    """Printed lash line riding the lid edge: sleeping eyes read as calm arcs."""
    q = p - EYES[s]
    return np.where(q[:, 1] < 0.012, np.abs(q[:, 2] - 0.0098) - 0.0030, 0.05)


def snap(f, p, n=14):
    """Pull free points onto the f=0 surface."""
    p = A(p, float).reshape(-1, 3)
    for _ in range(n):
        g = grad(f, p)
        p = p - g / (np.sum(g * g, 1)[:, None] + 1e-9) * f(p)[:, None]
    return p


_SW = None
_BK = None


def m_swash(p):
    """Orange brush stroke: poured from the crest, over the camera-left eye,
    leaving round the cheek with a slanted lift-off and two dry-brush slits."""
    global _SW
    f = _head_core
    if _SW is None:
        guide = [(-0.040, -0.075, 0.800), (-0.070, -0.190, 0.720), (-0.122, -0.240, 0.620),
                 (-0.205, -0.200, 0.560), (-0.272, -0.120, 0.530), (-0.312, -0.030, 0.522)]
        c = snap(f, catmull(guide, 30))
        tg = np.gradient(c, axis=0)
        tg /= np.linalg.norm(tg, axis=1)[:, None]
        nn = grad(f, c)
        nn /= np.linalg.norm(nn, axis=1)[:, None]
        _SW = (c, np.cross(nn, tg))
    c, side = _SW
    d, t = polyline(p, c)
    cum = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))])
    cum /= cum[-1]
    ci = np.stack([np.interp(t, cum, c[:, i]) for i in range(3)], 1)
    si = np.stack([np.interp(t, cum, side[:, i]) for i in range(3)], 1)
    u = np.sum((p - ci) * si, 1)
    w = curve1(t, [0, 0.20, 0.45, 0.72, 1.0], [0.074, 0.074, 0.080, 0.064, 0.050])
    m = np.abs(u) - w
    L = 0.47                               # stroke length, for the slanted cut
    m = smax(m, (t - 0.93) * L + 0.42 * u, 0.012)
    y_ = np.clip(p[:, 1] + 0.010, 0, None)                                      # the stroke lives on the face only and fades without a corner
    m = smax(m, d - 0.118, 0.020) + 1.5 * np.where(y_ < 0.05, y_ ** 2 / 0.10, y_ - 0.025)
    for u0, t0 in ((0.016, 0.70), (-0.019, 0.79)):
        sl = np.hypot(u - u0, np.minimum(t - t0, 0) * L) - np.interp(t, [t0, 1.0], [0.0032, 0.0085])
        m = smax(m, -sl, 0.004)
    # the crest root is fully dipped; the pour melts into the stroke
    dip = 0.812 + 0.012 * np.sin(3 * np.arctan2(p[:, 1], p[:, 0] + 0.03) + 0.6) - p[:, 2]
    m = smin(m, dip, 0.060)
    ring = 0.0120 + SOCKET - np.linalg.norm(p - EYES['R'], axis=1)
    m = smax(m, ring, 0.014)
    # one drip of the pour runs down the back of the skull: a single curve per side, from the dipped cap to a round end
    z = p[:, 2]
    line = lambda h: -0.052 + 1.35 * (h - 0.668) ** 2                     # one parabola: a slope that jumps shows as a step in the printed edge
    slope = lambda h: 2.70 * (h - 0.668)
    side_ = np.abs(p[:, 0] - line(z)) / np.sqrt(1 + slope(z) ** 2)
    z0 = 0.608                                                            # round end, square to the leaning centre line
    side_ = np.where((p[:, 0] - line(z0)) * slope(z0) + (z - z0) < 0, np.hypot(p[:, 0] - line(z0), z - z0), side_)
    drip = side_ - 0.0205 + 6.0 * np.clip(0.070 - p[:, 1], 0, None) ** 2      # on the back of the skull only
    return smin(m, drip, 0.075)                                           # a wide fillet: one continuous edge from the cap into the drip


def ladle_mark(u, v):
    """MISO maker's mark on a unit grid (bowl radius 0.050): ladle in profile, long hooked handle, one bean peeking over the rim.
    Returns (line work, bowl interior)."""
    P2 = np.stack([u, v], 1)
    soup = smax(np.hypot(u, v) - 0.0500, v, 0.006)
    rim = np.abs(soup) - 0.0056
    hd, t = polyline(P2, catmull([(-0.0460, -0.006), (-0.0660, 0.036), (-0.0860, 0.082), (-0.1040, 0.118), (-0.1250, 0.126), (-0.1360, 0.108)], 16))
    bean_ = smax((np.hypot((u - 0.006) / 0.0290, (v - 0.0080) / 0.0300) - 1) * 0.0290, 0.0125 - v, 0.004)
    handle = np.maximum(hd - np.interp(t, [0, 1], [0.0076, 0.0060]), -soup - 0.0050)      # stops at the rim
    return np.minimum(np.minimum(rim, handle), bean_), soup


def m_mist_head(p):
    """Airbrushed warmth on the cheeks (soft mask)."""
    a = np.linalg.norm((p - A([0.196, -0.205, 0.522])) * A([1, 1, 1.25]), axis=1) - 0.055
    b = np.linalg.norm((p - A([-0.196, -0.205, 0.500])) * A([1, 1, 1.25]), axis=1) - 0.050
    sock = SOCKET + 0.030 - np.minimum(np.linalg.norm(p - EYES['L'], axis=1), np.linalg.norm(p - EYES['R'], axis=1))
    return smax(np.minimum(a, b), 3.0 * sock, 0.05)


def m_mist_body(p):
    """Airbrushed shadow colour rising from the feet and under the head."""
    return p[:, 2] - 0.085


def m_mist_pod(p):
    return p[:, 2] - 0.395


def m_grains(p):
    """Three grain marks on the camera-right cheek (echo of the back glyph)."""
    m = np.full(len(p), 1.0)
    for x, z, a in ((0.190, 0.522, 22), (0.217, 0.545, 22), (0.226, 0.505, 22)):
        c = surf_point(_head_core, x, z)
        q = (p - c) @ rot('Y', a)
        m = np.minimum(m, sellip(q, (0, 0, 0), (0.0068, 0.030, 0.0125)))
    return m


def m_glyph(p):
    """The maker's mark on the back."""
    k = 0.78
    line, soup = ladle_mark((-p[:, 0] - 0.028) / k, (p[:, 2] - 0.2950) / k)
    d = np.minimum(line, soup) * k                                       # solid bowl on the vinyl
    return np.where(p[:, 1] > 0.02, d, 1.0)


def m_heel(p, s='R'):
    """'01' edition number on the heel (reads correctly from behind)."""
    q = foot_local(p, s)
    sg = 1 if s == 'L' else -1
    k = 0.52                                # 0.028 H tall, centred between the welt and the ankle
    u, v = -q[:, 0] * sg / k, (q[:, 2] - 0.0480) / k
    w = 0.0062
    # 0: stadium outline
    a = np.hypot(u + 0.020, v - np.clip(v, -0.009, 0.009))
    d = np.abs(a - 0.0125) - w * 0.9
    P2 = np.stack([u, v], 1)
    d1, _ = polyline(P2, A([(0.010, 0.0125), (0.0195, 0.0205), (0.0195, -0.0215)]))
    d = np.minimum(d, d1 - w * 0.9)
    return np.where(q[:, 1] > 0.03, d * k, 1.0)
