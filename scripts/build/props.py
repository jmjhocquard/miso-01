"""MISO v3: everything that is not skin. Bowl, broth, ladle, lashing, soybean, edamame. Quad cages like skin.py."""
import math
import numpy as np
from skin import Cage, A, TAU, unit, cast, catmull, sstep, smin, smax, tube, sellip, BROTH, surf, _c, at, SEND, _l, _p, _k
from fields import rot, sphere
# Section of the bowl: outside drawn, inside offset from it by the thickness of thrown stoneware (lip .0165, wall .021, hip .029, floor .042). 1 unit = 18.1 cm.
RIM, FLOOR, UNDER = .300, .0820, .0452
FOOT = [(.048, .0452), (.061, .0452), (.074, .0449), (.086, .0440), (.0945, .0422), (.0995, .0380), (.1015, .0300), (.1025, .0180), (.1045, .0070), (.1080, .0014), (.1130, 0), (.1180, .0004), (.1230, .0018), (.1280, .0046), (.1325, .0092), (.1355, .0155), (.1372, .0230), (.1400, .0372)]      # one whole ring. Its outer edge is a slow curve: he leans on it, rolls over it and walks on it (roll.py)
OUTER = catmull([(*q, 0, 0) for q in ((.1300, .0290), (.1400, .0372), (.1640, .0445), (.1950, .0530), (.2240, .0675), (.2505, .0890), (.2725, .1170), (.2890, .1500), (.3005, .1870), (.3080, .2260), (.3125, .2600), (.3155, .2800), (.3170, .2900))], 24)[24:, :2]
LIP = [(.3168, .2920), (.3142, .2972), (.3094, .3000), (.3045, .2982), (.3012, .2935)]
WIDE = lambda q: [(r * (1 + .05 * float(sstep(.040, .135, z))), z) for r, z in q]                                   # v3.1: the bowl opens 5 % wider above the same foot, so that he sits in soup and not in a cup
OUTER, LIP = A(WIDE(OUTER)), WIDE(LIP)
def _inner():
    d = unit(np.gradient(OUTER, axis=0)); q = OUTER + np.c_[-d[:, 1], d[:, 0]] * np.interp(OUTER[:, 1], (.045, .070, .110, .160, .200, .247, .275), (.034, .031, .0275, .0235, .0215, .0193, .0168))[:, None]; q = q[(q[:, 1] < .284) & (q[:, 0] > .2236)][::-1]; l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]; m = 11
    return [tuple(np.interp(x, l, q[:, k]) for k in (0, 1)) for x in l[-1] * np.linspace(0, 1, m)]
def _outer(n=13): l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(OUTER, axis=0), axis=1))]; return [tuple(np.interp(x, l, OUTER[:, k]) for k in (0, 1)) for x in l[-1] * np.linspace(0, 1, n)[1:-1]]
SEC = [(0, UNDER)] + FOOT + _outer() + LIP + _inner() + [(.1946, .0905), (.1580, .0850), (.1200, .0825), (.0850, .0820), (.0500, .0820), (0, .0820)]
WALL_R = float(np.interp(BROTH, [z for r, z in _inner()][::-1], [r for r, z in _inner()][::-1])); WALL = float((np.interp(BROTH + .012, [z for r, z in _inner()][::-1], [r for r, z in _inner()][::-1]) - WALL_R) / .012)      # radius of the wall at the broth, and how much it opens
_round = lambda q, n: [tuple(p[:2]) for p in catmull([(r, z, 0, 0) for r, z in q], n)]
# The ladle is a scoop, not a small bowl: no foot, a low round wall, thin at the lip, a shallow hollow in which the bean can be seen
LSEC = [(0, .0300)] + _round(((.028, .0304), (.075, .0345), (.128, .0465), (.180, .0690), (.225, .1030), (.258, .1460), (.279, .1900), (.291, .2240)), 3) + [(.2935, .2325), (.2905, .2382), (.2845, .2398), (.2785, .2370), (.2745, .2300)] + _round(((.2705, .2150), (.258, .1760), (.236, .1350), (.203, .1010), (.160, .0760), (.112, .0610), (.062, .0540), (.024, .0530)), 2) + [(0, .0530)]; LRIM = .2398; TIP = at(_c, SEND)
LS, LTILT = .330, 6; LC = TIP + A([.1000, -.003, -.130])
def lathe(sec, n, warp=None, under=None, **f):
    c = Cage(); a = TAU * np.arange(n) / n; P = lambda r, z: (lambda q: q if warp is None else warp(q, a, r, z))(np.c_[r * np.sin(a), -r * np.cos(a), np.full(n, z)]); rings = [c.add(P(r, z), **f) for r, z in sec if r > 0]
    for i in range(len(rings) - 1): c.band(rings[i], rings[i + 1])
    c.cap(rings[0][::-1], n // 4, P=under, **f); c.cap(rings[-1], n // 4, **f); return c
def out(c):
    keys = sorted({k for f in c.f for k in f}); return A(c.v), A(c.q), {k: A([f.get(k, 0.) for f in c.f]) for k in keys}
def bowl():
    """A closed shell that can be looked at alone and from below: whole foot ring, bare floor inside it with the small nib that the potter's knife leaves."""
    def shape(P, a, r, z): P[:, :2] *= (1 + (.0028 * np.cos(2 * a + .7) + .0012 * np.cos(3 * a - 1.1)) * sstep(.15, .30, z))[:, None]; return P      # the lip of a thrown bowl is never quite round: .9 thousandths, .16 mm
    return out(lathe(SEC, 64, shape, under=lambda p, x, y: A([p[0], p[1], UNDER - .0030 * math.exp(-(p[0] ** 2 + p[1] ** 2) / .012 ** 2)])))
STUB = [(*(TIP + A(o)), r) for o, r in (((-.0012, 0, .0105), .0172), ((.0010, -.0002, -.010), .0168), ((.0028, -.0010, -.030), .0164), ((.0046, -.0020, -.048), .0160), ((.0090, -.0025, -.064), .0150), ((.0190, -.0028, -.0790), .0112), ((.0272, -.0030, -.0905), .0042))]
def ladle():
    V, Q, F = out(lathe(LSEC, 48)); V = (V * LS) @ rot('Y', LTILT).T + LC; q = V - LC; n = unit(q * A([1, 1, 0]) + 1e-9); outer = np.hypot(q[:, 0], q[:, 1]) > .5 * LS * .16; up = V[:, 2] - (TIP[2] - .098); w = np.exp(-(np.abs(q[:, 1]) / .0240) ** 4) * (q[:, 0] < 0) * sstep(0, .030, up) * outer
    return V + (n * .0052 + A([0, 0, .0105]) * sstep(.036, .048, up)[:, None]) * w[:, None], Q, F          # the wall swells where the handle joins, so both read as one piece
MEN_W, MEN_B, MEN_L = .0110, .0130, .0130                                                                     # meniscus: height at the bowl, height at the body, length over which it fades
BODY_X = float(np.interp(BROTH, _p[_k:, 0], _p[_k:, 1])); BODY_Y = BODY_X * .91
def broth():
    """A ring of liquid from under his skin to the wall. The inner edge belongs to the body (bone DEF_shore), the outer one to the bowl."""
    c = Cage(); n = 72; a = TAU * np.arange(n) / n; u = np.c_[np.sin(a), -np.cos(a)]; rb = 1 / np.sqrt((u[:, 0] / BODY_X) ** 2 + (u[:, 1] / BODY_Y) ** 2); ring = None; gap = WALL_R - rb
    rows = [(rb + d, w) for d, w in ((-.0080, 1), (0, 1), (.0028, 1), (.0070, .97), (.0135, .90), (.0230, .76))] + [(rb + gap * .5, .45)] + [(np.full(n, WALL_R - d), w) for d, w in ((.0230, .16), (.0135, .06), (.0070, 0), (.0028, 0), (0, 0), (-.0025, 0))]
    for r, w in rows:
        z = BROTH + MEN_W * np.exp(-np.maximum(WALL_R - r, 0) / MEN_L) + MEN_B * np.exp(-np.maximum(r - rb, 0) / MEN_L); r = r + WALL * MEN_W * np.exp(-np.maximum(WALL_R - r, 0) / .004); new = c.add(np.c_[u * r[:, None], z], shore=w, dw=np.maximum(WALL_R - r, 0), db=np.maximum(r - rb, 0))
        if ring is not None: c.band(ring, new)
        ring = new
    c.q = [f[::-1] for f in c.q]; return out(c)                                                            # faces up: a browser draws front sides only
def volume(travel, level):
    """Liquid between floor, wall and body when the body stands higher by travel and the surface by level."""
    z = np.linspace(FLOOR, BROTH + level, 400); inn = _inner() + [(.1946, .0905), (.1580, .0850), (.1200, .0825), (.0850, .0820)]; w = np.interp(z, [q[1] for q in inn][::-1], [q[0] for q in inn][::-1]); lift = lambda q: q + travel * sstep(.086, .150, q); rest = _p[_p[:, 1] > 0]; b = np.interp(z, lift(rest[:, 0]), rest[:, 1]); f = math.pi * (w * w - .91 * b * b); return float(((f[1:] + f[:-1]) / 2 * np.diff(z)).sum())
def levels():
    v = volume(0, 0); out_ = []
    for t in slosh.LEVEL_Z:
        a, b = -.09, .06
        for _ in range(40): m = (a + b) / 2; a, b = (m, b) if volume(t, m) < v else (a, m)
        out_.append(round((a + b) / 2, 5) + 0.)
    return out_
import slosh
slosh.R, slosh.WALL, slosh.GAP, slosh.MEAN = round(WALL_R, 5), round(WALL, 4), round(WALL_R - (BODY_X + BODY_Y) / 2, 4), round((WALL_R + (BODY_X + BODY_Y) / 2) / 2, 4); slosh.BODY = (round(BODY_X, 5), round(BODY_Y, 5)); slosh.LEVEL_H[:] = levels()
_T4 = np.linspace(.05, .33, 113); _DIR = np.array([[math.cos(a), math.sin(a), 0] for a in np.arange(12) * math.pi / 6])
def shore(level, travel, sq=1., rx=0., ry=0., x=0., y=0., rz=0.):
    """Where his skin meets the surface: middle and size of the outline against the resting one."""
    from arms import euler
    w = 1 / math.sqrt(sq); q = np.array([g * _T4[:, None] for g in _DIR]) + np.array([0, 0, BROTH + level - .19 - travel]); q = q @ euler(math.degrees(rx), math.degrees(ry), 0) / np.array([w, w, sq]); f = np.hypot(q[..., 0], q[..., 1] / .91) - np.interp(q[..., 2] + .19, _p[_k:, 0], _p[_k:, 1]); t = []
    for g in f: i = int(np.nonzero(g < 0)[0].max()) if (g < 0).any() else 0; i = min(i, len(_T4) - 2); t.append(float(_T4[i] + (_T4[1] - _T4[0]) * min(1, max(0, g[i] / (g[i] - g[i + 1] - 1e-12)))))      # the outermost place where the surface cuts him, in twelve directions
    ray = lambda c: np.array([slosh.skin(u[0], u[1], c[0], c[1], 0., c[2]) for u in _DIR]); t = np.array(t); w4 = (t / t.max()) ** 6; c = np.array([0., 0., 1.])      # the ellipse that fits best where he comes closest to the wall
    for _ in range(4): f0 = ray(c); J = np.stack([(ray(c + e) - f0) / 1e-5 for e in np.eye(3) * 1e-5], 1); c = c + np.linalg.lstsq(J * w4[:, None], (t - f0) * w4, rcond=None)[0]; c[2] = max(.3, c[2])
    dx, dy, k = c; return x + dx * math.cos(rz) - dy * math.sin(rz), y + dx * math.sin(rz) + dy * math.cos(rz), float(k)
MODES, SKEW = 6, lambda m: 1. if m == 1 else 0.
def slosh_key(V, m, part):
    """Displacement of the surface for one unit of the mode m, cosine or sine part, sliding along the wall."""
    r = np.hypot(V[:, 0], V[:, 1]); q = np.arctan2(V[:, 0], -V[:, 1]); h = (r / WALL_R) ** SKEW(m) * (np.cos(m * q) if part == 'c' else np.sin(m * q)); w = sstep(WALL_R - .03, WALL_R, r) * WALL * h / np.maximum(r, 1e-6); return np.c_[V[:, :2] * w[:, None], h]
# What floats: (kind, azimuth, radius, turned by, size)
FLOATS = [('tofu', 15, .2470, 24, 1.), ('leek', 33, .2560, 10, 1.), ('leek', -9, .2640, 80, .82), ('wakame', -76, .2530, -76, 1.), ('tofu', 160, .2470, 200, .9), ('leek', 184, .2560, 30, .95)]
REACH, LOW = dict(leek=.021, wakame=.018), dict(tofu=.033, leek=.015, wakame=.014)                          # room a piece needs on both sides, and how deep it hangs in the broth
def floats():
    """Azimuth, radius, room and depth of every piece, for the solver. The cube needs more room the more its corner points outwards."""
    out = []
    for k, az, r, yaw, f in FLOATS: d = math.radians(yaw - az); size = .0225 * abs(math.cos(d)) + .0265 * abs(math.sin(d)) if k == 'tofu' else REACH[k]; out.append((az, r, round(size * f, 5), round(LOW[k] * f, 5)))
    return out
def garnish():
    """Tofu, spring onion, wakame: one mesh, one bone for each piece. Local origin of a piece: middle of it, on the level of the broth."""
    c = Cage()
    def put(P, az, r, yaw, k): return P @ rot('Z', yaw).T + A([r * math.sin(math.radians(az)), -r * math.cos(math.radians(az)), BROTH])
    for k, (kind, az, r, yaw, f) in enumerate(FLOATS):
        w = lambda P: put(np.atleast_2d(P) * f, az, r, yaw, k); tag = dict(piece=float(k), piece_kind=float(kind == 'leek'))
        if kind == 'tofu':                                                                                  # a cut cube with soft edges and one broken corner
            h = A([.0265, .0225, .0190]); e = .0042; sq = [(x, -1) for x in (-1, -.8, 0, .8)] + [(1, y) for y in (-1, -.8, 0, .8)] + [(x, 1) for x in (1, .8, 0, -.8)] + [(-1, y) for y in (1, .8, 0, -.8)]
            def soft(P): P = P * h; q = np.clip(P, -(h - e), h - e); d = P - q; l = np.linalg.norm(d, axis=1, keepdims=True); P = q + d / np.maximum(l, 1e-9) * np.minimum(l, e); x = P / h; P = P - x * h * .16 * np.exp(-(((x - A([1, -1, 1])) ** 2).sum(1) / .35))[:, None]; return P + A([0, 0, -.0065]) + np.c_[.0016 * x[:, 2], .0010 * x[:, 0], .0012 * x[:, 1] * x[:, 0]]
            ring = first = None
            for z in (-1, -.8, 0, .8, 1):
                new = c.add(w(soft(A([(x, y, z) for x, y in sq]))), **tag)
                if ring is None: first = new
                else: c.band(ring, new)
                ring = new
            back = lambda x, y, z: w(soft(A([[x, y, z]])))[0]; g = {-1: -.8, 0: 0, 1: .8}
            c.cap(ring, 4, P=lambda p, y, x: back(A([-1, -.8, 0, .8, 1])[int(round((x + 1) * 2))], A([-1, -.8, 0, .8, 1])[int(round((y + 1) * 2))], 1), **tag); c.cap(first[::-1], 4, P=lambda p, y, x: back(A([-1, -.8, 0, .8, 1])[int(round((1 - x) * 2))] if False else (lambda q: q[0])(np.clip(((p - w(A([[0, 0, 0]]))[0]) @ rot('Z', yaw)) / f / h, -1, 1)), (lambda q: q[1])(np.clip(((p - w(A([[0, 0, 0]]))[0]) @ rot('Z', yaw)) / f / h, -1, 1)), -1), **tag)
        elif kind == 'leek':                                                                                # a slice of spring onion: a cut tube with a flat face and thin edges, green outside, white inside, two thirds of it under water
            m = 20; a = TAU * np.arange(m) / m; loops = []; cut = [(.0197, -.0106, 1.), (.0199, .0034, 1.), (.0190, .0050, .82), (.0143, .0050, .30), (.0133, .0036, 0.), (.0133, -.0106, 0.), (.0143, -.0118, .3), (.0190, -.0118, .82)]; b = len(cut)
            for R, z, gr in cut: loops.append(c.add(w(np.c_[R * 1.06 * np.sin(a), -R * .95 * np.cos(a), z + .0010 * np.cos(2 * a) - .0006]), green=gr, **tag))
            for i in range(b): c.band(loops[i], loops[(i + 1) % b])
        else:                                                                                               # wakame: a soft ribbon with a frilled edge, lying in the surface
            nu, nv = 14, 5; u = np.linspace(-1, 1, nu); G = []
            for sd in (1, -1):
                for v in np.linspace(-1, 1, nv) * sd: wd = .0165 * np.sqrt(np.maximum(1 - (u * .97) ** 4, .02)) * (1 + .16 * np.sin(5 * u + 1)); G.append(c.add(w(np.c_[.043 * u + .004 * v * v, wd * v + .010 * u * u, .0034 * np.sin(9 * u + 2.2 * v) * v * v + .0024 * np.cos(3.5 * u) - .0006 + sd * .0009 * (1 - .5 * v * v)]), dark=1., **tag))
            for i in range(2 * nv): c.band(G[i], G[(i + 1) % (2 * nv)], close=False)
            for k0 in (0, -1):
                col_ = [G[i][k0] for i in range(nv)]; und = [G[2 * nv - 1 - i][k0] for i in range(nv)]
                for i in range(nv - 1): q = (col_[i], col_[i + 1], und[i + 1], und[i]); c.quad(*(q if k0 == 0 else q[::-1]))
    V, Q, F = out(c); [F.setdefault(k, np.zeros(len(V))) for k in ('green', 'dark')]; return V, Q, F
def sweep(pts, rows, n, sec, X0=None):
    """Tube along a path; sec(t, angle) gives the radius factors in the two directions of the section."""
    q = catmull(pts, 40); P, R = q[:, :3], q[:, 3]; l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; T = unit(np.gradient(P, axis=0)); X = np.zeros_like(T); X[0] = unit(np.cross(T[0], [.13, .2, 1.])) if X0 is None else unit(A(X0) - T[0] * (T[0] @ A(X0)))
    for i in range(1, len(T)): x = X[i - 1] - T[i] * (X[i - 1] @ T[i]); X[i] = x / np.linalg.norm(x)
    c = Cage(); a = TAU * np.arange(n) / n; ring = first = None
    for t in rows:
        s = t * l[-1]; g = lambda M: A([np.interp(s, l, M[:, k]) for k in range(3)]); p, x, d = g(P), unit(g(X)), unit(g(T)); y = np.cross(d, x); u, v = sec(t, a); r = np.interp(s, l, R); new = c.add(p + r * (u[:, None] * x + v[:, None] * y), t=t)
        if ring is None: first = new
        else: c.band(ring, new)
        ring = new
    c.cap(ring, n // 4, t=1.); c.cap(first[::-1], n // 4, t=0.); return out(c)
def pod():
    """Edamame: a short stem over the rim, then a flat, full pod with three beans. Its broad side faces along the rim, so the front view sees it."""
    e = A([math.sin(math.radians(-118)), -math.cos(math.radians(-118)), 0]); pt = [(.272, .240, .0056), (.291, .284, .0072), (.313, .3190, .0080), (.341, .3240, .0100), (.3640, .305, .0190), (.3800, .272, .0300), (.3870, .232, .0325), (.3885, .192, .0305), (.3865, .158, .0215), (.3835, .136, .0085), (.3835, .126, .0034)]
    bump = lambda t: .80 + .26 * sum(math.exp(-((t - m) / .060) ** 2) for m in (.525, .670, .805))
    def sec(t, a): k = bump(t); f = float(sstep(.34, .46, t)); return np.cos(a) * (.96 * (1 - f) + (.70 + .30 * k) * f), np.sin(a) * (.92 * (1 - f) + .60 * k ** 1.7 * f) + np.sign(np.sin(a)) * .0 
    return sweep([(*(e * r + A([0, 0, z])), w) for r, z, w in pt], np.linspace(0, 1, 34), 16, sec, X0=-e)
DROPS, DROP_R = [(math.radians(a), .255) for a in (-48, 24, 112, -96, 168)], .0105
def drops():
    """Drops of broth, one bone each. At rest they lie under the surface, where nobody sees them."""
    c = Cage(); n = 12
    for a, r in DROPS:
        o = A([r * math.sin(a), -r * math.cos(a), BROTH - .040]); b = TAU * np.arange(n) / n; ring = first = None
        for v in np.radians(np.linspace(-62, 62, 6)):
            new = c.add(o + DROP_R * np.c_[np.cos(v) * np.cos(b), np.cos(v) * np.sin(b), np.full(n, np.sin(v))])
            if ring is None: first = new
            else: c.band(ring, new)
            ring = new
        P = lambda p, x, y: o + DROP_R * unit(p - o); c.cap(ring, 3, P=P); c.cap(first[::-1], 3, P=P)
    V, Q, F = out(c); k = np.argmin(np.stack([np.hypot(V[:, 0] - r * math.sin(a), V[:, 1] + r * math.cos(a)) for a, r in DROPS]), 0); F['drop'] = k.astype(float); return V, Q, F
def stub():
    """Handle of the ladle: socket around the end of the stalk, then a blade that runs into the wall."""
    def sec(t, a): f = float(sstep(.22, .62, t)); return np.cos(a) * (1 + .42 * f), np.sin(a) * (1 - .52 * f)
    return sweep(STUB, np.linspace(0, 1, 16), 16, sec, X0=(0, 1., 0))
def lash():
    p1 = at(_c, SEND - .020); T = unit(at(_c, SEND) - p1); x = unit(np.cross(T, [0, 1., 0])); y = np.cross(T, x); k = np.linspace(0, 1, 90); a = TAU * 4.25 * k; h = (k - .5) * .0300; r = .0196 + .0016 * sstep(.93, 1, k) - .003 * (1 - sstep(0, .07, k))
    return sweep([(*(p1 + T * (h[i] + .010) + r[i] * (math.cos(a[i]) * x + math.sin(a[i]) * y)), .0040) for i in range(90)], np.linspace(0, 1, 121), 8, lambda t, a: (np.cos(a), np.sin(a)))
BEAN_C, BEAN_R = LC + A([.004, -.004, .0520]), A([.0345, .0290, .0270]); BEAN_F = unit(A([-.45, -1, .62]))
def bean():
    """Soybean: plump on the back, flatter at the seam, with a pressed eye (hilum)."""
    c = Cage(); n = 32; a = TAU * np.arange(n) / n; ring = first = None
    for v in np.radians(np.linspace(-76, 76, 17)):
        new = c.add(np.c_[np.cos(v) * np.cos(a), np.cos(v) * np.sin(a), np.full(n, np.sin(v))])
        if ring is None: first = new
        else: c.band(ring, new)
        ring = new
    c.cap(ring, 8, P=lambda p, x, y: unit(p)); c.cap(first[::-1], 8, P=lambda p, x, y: unit(p)); V, Q, F = out(c); X = unit(np.cross(BEAN_F, [0, 0, 1.])); f, u, w = V @ BEAN_F, V @ X, V @ np.cross(X, BEAN_F); on = f > 0
    F['hilum'] = np.exp(-((u / .40) ** 4 + (w / .13) ** 4)) * on; r = 1 - .035 * np.exp(-((w / .20) ** 2 + (u / .62) ** 4)) * on + .018 * np.exp(-((np.sqrt((u / .40) ** 2 + (w / .13) ** 2) - 1.05) / .22) ** 2) * on; return (V * r[:, None] * BEAN_R) @ rot('Y', 9).T + BEAN_C, Q, F
def all_props(): return dict(bowl=bowl(), broth=broth(), garnish=garnish(), ladle=ladle(), stub=stub(), lash=lash(), bean=bean(), pod=pod(), drops=drops())
