"""MISO v4, the skin as a mesh: one continuous quad cage for bulb, stalk, mouth, arms, hands, legs and feet.
Every loop is placed on purpose, then settled on the distances of form.py. The per-point fields written here are the only source of the weights (rig.py).
The grid, the patches and the hand go back to the skin of version 3; new are the face without holes for the eyes, a mouth with a room behind it, the arms and the feet."""
import math
import numpy as np
from fields import smin, smax, sellip, sstep, rot
import form
from form import A, TAU, unit, surf, surf0, normal, normal0, prof, col, row, N, UEND, SHO, ELB, WRI, UL, FL, HX, FWD, HZ, HAND, arm_point, near_arm, hand, bulb, left_form, SH_COL, SH_ROW, ARM_A, MOUTH_W
AZ = ARM_A
def palm(q):
    """Forearm and hand in the axes of the hand."""
    d = near_arm(WRI + q @ HAND.T)[0]; on = q[:, 0] > -.045; d[on] = smin(d[on], hand(q[on]), .014); return d

class Cage:
    """Growing list of points, quads and per-point fields."""
    def __init__(s): s.v, s.q, s.f = [], [], []
    def add(s, P, **f):
        P = np.asarray(P, float).reshape(-1, 3); i = len(s.v); s.v += list(P)
        s.f += [{k: (float(x[j]) if np.ndim(x) else x) for k, x in f.items()} for j in range(len(P))]; return np.arange(i, i + len(P))
    def quad(s, *q): s.q.append(tuple(int(i) for i in q))
    def band(s, a, b, close=True):
        n = len(a)
        for k in range(n if close else n - 1): s.quad(a[k], a[(k + 1) % n], b[(k + 1) % n], b[k])
    def cap(s, ring, w, P=None, **f):
        """Fills a ring of 2(w+h) points with a w x h grid."""
        n = len(ring); h = n // 2 - w; g = -np.ones((h + 1, w + 1), int); path = [(0, x) for x in range(w)] + [(y, w) for y in range(h)] + [(h, x) for x in range(w, 0, -1)] + [(y, 0) for y in range(h, 0, -1)]
        for r, (y, x) in zip(ring, path): g[y, x] = r
        V = A(s.v)
        for y in range(1, h):
            for x in range(1, w):
                p = ((h - y) * V[g[0, x]] + y * V[g[h, x]]) / h * .5 + ((w - x) * V[g[y, 0]] + x * V[g[y, w]]) / w * .5; g[y, x] = s.add([p if P is None else P(p, y / h * 2 - 1, x / w * 2 - 1)], **f)[0]
        for y in range(h):
            for x in range(w): s.quad(g[y, x], g[y, x + 1], g[y + 1, x + 1], g[y + 1, x])
        return g

def cast(f, o, d, far=.12):
    """First crossing of the surface along rays that start inside it."""
    lo, hi = np.zeros(len(o)), np.full(len(o), far); t = np.linspace(0, far, 25); inside = np.ones(len(o), bool)
    for x in t[1:]: v = f(o + d * x) < 0; hit = inside & ~v; hi[hit] = x; lo[hit] = x - t[1]; inside &= v
    for _ in range(17): m = (lo + hi) / 2; v = f(o + d * m[:, None]) < 0; lo = np.where(v, m, lo); hi = np.where(v, hi, m)
    return o + d * lo[:, None]
# ------------------------------------------------------------------ mouth: a closed line, two soft lips and a room behind them
LIPS = ((.26, .0), (.50, .16), (.72, .46), (.88, .78))                                                  # rings between the grid and the lips, and how far they follow
ROOM = ((.0010, -.0030, 1.0, 1.0), (.0040, -.0075, .98, .95), (.0110, -.0170, .98, .85), (.0170, -.0300, .95, .70), (.0165, -.0430, .80, .55), (.0100, -.0520, .55, .45))      # half height, depth, share of the width, how far it follows the lips
def mouth_patch(c, ring):
    n = len(ring); a, u = 0., form.MOUTH_U; p = form.MOUTH; nn = form.MOUTH_N; x = A([1., 0, 0]); y = np.cross(nn, x); ph = TAU * np.arange(n) / n; P0 = A([c.v[i] for i in ring]); a0, b0 = (P0 - p) @ x, (P0 - p) @ y; ca, sa = np.cos(ph), np.sin(ph); prev = ring; W = MOUTH_W
    def on(a_, b_):
        """Point of the bulb under the tangent coordinates."""
        th, uu = np.degrees(A(a_) / .24), u + A(b_, float)
        for _ in range(14):
            P = surf(th, uu) - p; ra, rb = P @ x - a_, P @ y - b_; d = 1e-4; Ja, Jb = (surf(th + 57.3 * d / .2, uu) - surf(th, uu)) / d, (surf(th, uu + d) - surf(th, uu)) / d
            m11, m12, m21, m22 = Ja @ x, Jb @ x, Ja @ y, Jb @ y; D = m11 * m22 - m12 * m21; th = th - np.degrees((m22 * ra - m12 * rb) / D / .2); uu = uu - (m11 * rb - m21 * ra) / D
        return surf(th, uu)
    mid = np.abs(sa) ** .6; put = lambda t_, f, **k: dict(lip=f, lip_t=t_, lip_up=(sa > -1e-6) * 1., lip_y=sa, **k)
    for t, f in LIPS:
        ta, tb = W * 1.10 * ca, .0085 * sa; aa, bb = a0 + (ta - a0) * t, b0 + (tb - b0) * t; h = .0010 * sstep(.6, .9, t) * mid
        new = c.add(on(aa, bb) + nn * A(h)[..., None] if np.ndim(h) else on(aa, bb), bulb=1., **put(np.clip(aa / W, -1, 1), f)); c.band(prev, new); prev = new
    for off, h in ((.0044, .0022), (.0016, .0015)):
        aa, bb = W * ca * (1.05 if off > .003 else 1.), off * np.sign(sa) * np.abs(sa) ** .7; new = c.add(on(aa, bb) + nn * (h * mid)[:, None], bulb=1., lipline=float(off < .003), **put(ca, 1.)); c.band(prev, new); prev = new
    for h, dep, w, f in ROOM:
        aa, bb = W * ca * w, h * np.sign(sa) * np.abs(sa) ** .8; new = c.add(p + x * aa[:, None] + y * bb[:, None] + nn * dep, mouth=1., room=float(-dep / .052), **put(ca * w, f)); c.band(prev, new); prev = new
    c.cap(np.roll(prev, 3), 6, mouth=1., lip=.45, lip_t=0., lip_up=.5, lip_y=0., room=1.)

def eye_patch(c, ring, sd):
    """Rings round one eye: the soft rim that hugs the lids, then the skin dives under the ball. Rims and lids move together because the socket bone carries both."""
    e = form.EYES[sd]; n = len(ring); P0 = A([c.v[i] for i in ring]); L = e.local(P0); sx, sz = form.EYE_SQ[0], form.EYE_SQ[2]; x0, z0 = L[:, 0] / sx, L[:, 2] / sz; r0 = np.hypot(x0, z0); ph = np.unwrap(np.arctan2(z0, x0)); sg = np.sign(ph[-1] - ph[0]); even = ph.mean() + sg * TAU / n * (np.arange(n) - (n - 1) / 2); a, u = np.full(n, e.a), np.full(n, e.u); prev = ring
    def on(x, z, a, u):
        for _ in range(12):
            q = e.local(surf0(a, u)); d = 1e-4; Ja, Ju = (e.local(surf0(a + 57.3 * d / .2, u)) - q) / d, (e.local(surf0(a, u + d)) - q) / d; rx_, rz_ = q[:, 0] - x, q[:, 2] - z; D = Ja[:, 0] * Ju[:, 2] - Ju[:, 0] * Ja[:, 2]; a = a - np.degrees((Ju[:, 2] * rx_ - Ju[:, 0] * rz_) / D / .2); u = u - (Ja[:, 0] * rz_ - Ja[:, 2] * rx_) / D
        return a, u
    for r, h, b in ((.0535, None, .55), (.0480, None, .9), (.0445, .0040, 1.), (.0395, -.0095, 1.), (.0290, -.0170, 1.)):
        t = ph * (1 - b) + even * b; rr = r if b > .6 else r0 * .45 + r * .55; a, u = on(rr * np.cos(t) * sx, rr * np.sin(t) * sz, a, u); p = surf(a, u) if h is None else surf0(a, u) + normal0(a, u) * h; new = c.add(p, bulb=1., eye=1., eye_r=rr); c.band(prev, new); prev = new
    c.cap(np.roll(prev, 5), 9, bulb=1., eye=1., eye_r=.01)

# ------------------------------------------------------------------ arm and hand, his left side
def arm(c, ring):
    n = 16; al = TAU * np.arange(n) / n; side = dict(arm=1.); ring = np.roll(ring, -8); B0 = A([c.v[i] for i in ring]); n0 = normal(A(AZ), A(row(SH_ROW))); n0 = n0 if n0[0] > 0 else -n0
    def turned(e, a, b): v = np.cross(a, b); k = a @ b; return e * k + np.cross(v, e) + np.outer(e @ v, v) / (1 + k)                                                 # smallest turn from a to b
    g = np.linspace(.004, .09, 200); s0 = float(g[np.argmax(bulb(A([arm_point(x)[0] for x in g])) > 0)]); send = UL + FL - .021; S = [s0 + x for x in (.004, .011, .019, .029)]; S += list(S[-1] + (send - S[-1]) * np.linspace(0, 1, 12)[1:-1])
    # every ring lies in a plane; the planes turn from the skin of the bulb into the section of the arm, the columns turn evenly on the way to the hand
    e = np.linalg.svd(n0[None])[2][1:]; e = e if np.cross(e[0], e[1]) @ n0 > 0 else e[::-1]; D = B0 - arm_point(s0)[0]; th = np.unwrap(np.arctan2(D @ e[1], D @ e[0])); sg = np.sign(th[-1] - th[0]); even = th.mean() + sg * TAU / n * (np.arange(n) - (n - 1) / 2); m = n0; plan = []
    for s in S + [send]: t = unit(n0 * (1 - sstep(s0, s0 + .050, s)) + arm_point(s)[1] * sstep(s0, s0 + .050, s)); e = turned(e, m, t); m = t; plan.append((s, m, e))
    H = np.cos(al)[:, None] * FWD - np.sin(al)[:, None] * HZ; last = np.arctan2(H @ e[1], H @ e[0]); turn = (last - even + math.pi) % TAU - math.pi; turn = np.degrees(np.angle(np.exp(1j * (turn - np.angle(np.exp(1j * turn).mean())))) + np.angle(np.exp(1j * turn).mean())); prev = ring; None
    for j, (s, m, e) in enumerate(plan[:-1]):
        b1 = min(1, (j + 1) / 4); an = th * (1 - b1) + even * b1 + np.radians(turn) * sstep(s0, send, s); d = unit(np.cos(an)[:, None] * e[0] + np.sin(an)[:, None] * e[1] - m * .20 * (1 - sstep(s0, s0 + .03, s))); new = c.add(cast(left_form, np.tile(arm_point(s)[0], (n, 1)), d, .14), arm_s=s, root=max(0, 1 - (s - s0) / .04), **side); c.band(prev, new); prev = new
    M = np.stack([HX, FWD, HZ], 1); w = lambda q: WRI + q @ M.T; rings = []
    for x in (-.0210, -.0080, .0060, .0185, .0310, .0415, .0505, .0585):                                                 # palm, one ring in each plane x
        o = np.tile(A([x, 0, .0]), (n, 1)); wd = np.interp(x, [-.006, .005, .03, .06], [1, .9, .62, .55]); d = unit(np.c_[np.zeros(n), np.cos(al), -np.sin(al) * wd]); body = lambda q: smax(palm(q), q[:, 1] - .0365, .004); q = cast(body, o, d); new = c.add(w(q), arm_s=UL + FL + x, palm=1., **side); rings.append(new)
        if len(rings) in (4, 5):                                                                   # rows 2-4 leave the opening of the thumb: columns -2..2
            for k in range(n):
                if k in (14, 15, 0, 1): continue
                c.quad(prev[k], prev[(k + 1) % n], new[(k + 1) % n], new[k])
        else: c.band(prev, new)
        prev = new
    end = rings[-1]; webs = [c.add(w(cast(palm, np.tile(A([.041, y, 0]), (3, 1)), unit(A([[1, 0, -.30], [1, 0, 0], [1, 0, .30]])))), arm_s=UL + FL + .066, palm=1., web=1., **side) for y in (.0115, -.0125)]
    def digit(loop, axis, stops, fid, w0=3, far=.03):
        ax = A(axis); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(ax, axis=0), axis=1))]; n_ = len(loop); prev = loop; V = lambda ids: (A([c.v[i] for i in ids]) - WRI) @ M
        g = lambda x: np.stack([np.interp(x, L, ax[:, k]) for k in range(3)], -1) + np.minimum(x, 0)[..., None] * unit(ax[1] - ax[0]); tan = lambda x: unit(g(x + .003) - g(x - .003))
        P = V(loop); t0 = unit(ax[1] - ax[0]); a0 = np.minimum((P - ax[0]) @ t0, L[-1] * (.6 if fid != 3 else .3)); y0 = unit(np.cross([0, 0, 1.], t0)); z0 = np.cross(t0, y0); D = P - g(a0); ang = np.unwrap(np.arctan2(D @ z0, D @ y0)); sgn = np.sign(ang[-1] - ang[0]); even = ang.mean() + sgn * TAU / n_ * (np.arange(n_) - (n_ - 1) / 2)
        for j, f in enumerate(stops):                                                                         # every column starts where it stands (web or side) and all arrive together at the tip
            x = a0 + (L[-1] - a0) * f; t = tan(x); y = unit(np.cross([0, 0, 1.], t)); z = np.cross(t, y); b = min(1, (j + 1) / 2); an = ang * (1 - b) + even * b; new = c.add(w(cast(palm, g(x), np.cos(an)[:, None] * y + np.sin(an)[:, None] * z, far)), digit=fid, ds=np.maximum(x, 0) / L[-1], **side); c.band(prev, new); prev = new
        t = tan(L[-1:])[0]
        tip = g(L[-1:])[0]; y = unit(np.cross([0, 0, 1.], t)); z = np.cross(t, y); la = math.radians(46)                # one ring half-way up the dome: without it the last faces close to a cone
        new = c.add(w(cast(palm, np.tile(tip, (n_, 1)), math.cos(la) * (np.cos(even)[:, None] * y + np.sin(even)[:, None] * z) + math.sin(la) * t, .03)), digit=fid, ds=1.05, **side); c.band(prev, new); prev = new
        c.cap(np.roll(prev, w0 // 2), 3, P=lambda p, a, b: w(cast(palm, tip[None], unit(((p - WRI) @ M - tip) + t * .003)[None], .03))[0], digit=fid, ds=1.1, **side)
    e, (wa, wb) = list(end), (list(k) for k in webs)
    digit(A(e[13:] + e[:4] + wa), [(.0550, .0262, .0010), (.0675, .0337, .0020), (.0826, .0410, -.0008)], (.20, .41, .62, .82, 1.0), 1.)
    digit(A([e[13]] + wa[::-1] + e[3:6] + wb + e[11:13]), [(.0580, -.0005, .0010), (.0750, -.0005, .0022), (.0925, -.0005, -.0008)], (.19, .39, .60, .81, 1.0), 2.)
    digit(A(e[5:12] + wb[::-1]), [(.0545, -.0282, .0010), (.0655, -.0351, .0020), (.0782, -.0420, -.0008)], (.20, .41, .62, .82, 1.0), 4.)
    r3, r4, r5 = rings[2], rings[3], rings[4]; loop = [r3[14], r3[15], r3[0], r3[1], r3[2], r4[2], r5[2], r5[1], r5[0], r5[15], r5[14], r4[14]]; digit(A(loop), [(.0150, .0235, -.0046), (.0235, .0402, -.0073), (.0357, .0578, -.0100)], (.22, .43, .63, .82, 1.0), 3., far=.0165)

# ------------------------------------------------------------------ the underside and the legs, his left side
def underside(c, ring):
    """16 x 16 cells across the bottom of the bulb. Each leg takes 6 x 6 of them; returns the rims of both openings, counted from the front to his left."""
    m = 8; edge = lambda k: (k, m) if k <= 8 else (m, 16 - k) if k <= 24 else (32 - k, -m) if k <= 40 else (-m, k - 48) if k <= 56 else (k - 64, m); g = {edge(k): int(i) for k, i in enumerate(ring)}; X = {p: A([c.v[i][0], c.v[i][1]]) for p, i in g.items()}; R = {}
    rim = [(4 + x, 3) for x in range(0, 3)] + [(7, y) for y in range(3, -3, -1)] + [(4 + x, -3) for x in range(3, -3, -1)] + [(1, y) for y in range(-3, 3)] + [(4 + x, 3) for x in range(-3, 0)]
    for k, (x, y) in enumerate(rim): t = TAU * k / 24; p = form.HIP[:2] + A([math.sin(t) * .080, -math.cos(t) * .084]) + A([.004, 0]); X[x, y] = p; X[-x, y] = p * A([-1, 1])
    out = lambda x, y: not (1 < abs(x) < 7 and abs(y) < 3); free = [(x, y) for x in range(1 - m, m) for y in range(1 - m, m) if out(x, y) and (x, y) not in X]; X.update({p: A([p[0], -p[1]]) * .19 / m for p in free})
    for _ in range(400): X.update({(x, y): (X[x - 1, y] + X[x + 1, y] + X[x, y - 1] + X[x, y + 1]) / 4 for x, y in free})
    pl = [p for p in X if p not in g]; B = A([X[p] for p in pl]); az = np.degrees(np.arctan2(B[:, 0], -B[:, 1] / .93)); rr = np.hypot(B[:, 0], B[:, 1] / .93); us = np.linspace(.001, form.u_at(.30), 600); zs, rs = prof(us); ids = c.add(surf0(az, np.interp(rr, rs, us)), bulb=1., under=1.); g.update({p: int(i) for p, i in zip(pl, ids)})
    for x in range(-m, m):
        for y in range(-m, m):
            if not (1 <= abs(x + .5) < 7 and abs(y + .5) < 3): c.quad(g[x + 1, y], g[x + 1, y + 1], g[x, y + 1], g[x, y])
    return {1: A([g[p] for p in rim]), -1: A([g[-x, y] for x, y in rim])}
def leg(c, rim):
    """Rings down the leg, over the foot and round its sole. The columns crowd in front, where the toes are."""
    n = len(rim); q0 = len(c.q); f = left_form; ph = TAU * np.arange(n) / n; P0 = A([c.v[i] for i in rim]); O = form.ANK * A([1, 1, 0]); dirs = np.c_[np.sin(ph), -np.cos(ph), np.zeros(n)]; ank = cast(f, np.tile(O + A([0, -.002, .054]), (n, 1)), dirs, .12); prev = rim
    for t in (.22, .42, .60, .80): w = 1 - (1 - t) ** 1.0; P = P0 * (1 - w) + ank * w; mid = O + A([0, 0, 1.]) * P[:, [2]]; P = mid + (P - mid) * (1 - .22 * math.sin(math.pi * t)); new = c.add(P, leg=1., leg_s=t, bulb=0.); c.band(prev, new); prev = new
    new = c.add(ank, leg=1., leg_s=1.); c.band(prev, new); prev = new
    C = form.FOOT_C + A([0, -.012, .023]); D = ank - C; e0 = np.arctan2(D[:, 2], np.hypot(D[:, 0], D[:, 1])); a0 = np.unwrap(np.arctan2(D[:, 0], -D[:, 1])); a0 = a0 - TAU * round(a0.mean() / TAU - .479); turn = math.radians(form.FOOT_TURN)
    k = np.arange(n); k = np.where(k > n / 2, k - n, k); a1 = np.sign(k) * np.interp(np.abs(k), [0, 5, 12], [0, math.radians(50), math.pi]) + turn; a0 = np.where(k < 0, a0 - TAU * (a0 > math.pi), a0); a0 = a1 + (a0 - a1 + math.pi) % TAU - math.pi
    for j, w in enumerate((.17, .34, .50, .64, .77, .89, 1.0)):
        e = e0 + (math.radians(-17) - e0) * w; a = a0 + (a1 - a0) * min(1, .25 + w); d = np.c_[np.cos(e) * np.sin(a), -np.cos(e) * np.cos(a), np.sin(e)]; new = c.add(cast(form.leg, np.tile(C, (n, 1)), d, .16), leg=1., leg_s=1 + w, foot=1.); c.band(prev, new); prev = new
    P = A([c.v[i] for i in prev]); m = P.mean(0); new = c.add((m + (P - m) * A([.86, .86, 1])) * A([1, 1, 0]) + A([0, 0, .0004]), leg=1., leg_s=2.2, foot=1., sole=1.); c.band(prev, new); c.cap(np.roll(new, 3), 6, leg=1., leg_s=2.4, foot=1., sole=1.); c.q[q0:] = [q[::-1] for q in c.q[q0:]]
# ------------------------------------------------------------------ the whole skin
J0, J1 = -8, 9
FACE = (-8, 8, -4, 8)                                                                                 # the part of the grid that is twice as fine: 32 x 24 cells for eyes and mouth
def surf_near(p):
    """The point of the skin beside p."""
    for _ in range(3): g = A([bulb((p + e)[None])[0] - bulb((p - e)[None])[0] for e in np.eye(3) * 1e-3]) / 2e-3; p = p - g * bulb(p[None])[0] / max(g @ g, .2)
    return p
def build():
    c = Cage(); an = col(np.arange(N)); blocks = [FACE] + [(SH_COL * s - 2, SH_COL * s + 2, SH_ROW - 2, SH_ROW + 2) for s in (1, -1)]
    inside = lambda k, j, strict: next((b for b in blocks for kk in (k, k - N) if (b[0] < kk < b[1] and b[2] < j < b[3] if strict else b[0] <= kk < b[1] and b[2] <= j < b[3])), None); G = {}
    for j in range(J0, J1 + 1):
        for k in range(N):
            if not inside(k, j, True): G[k, j] = c.add([surf(A(an[k]), A(row(j)))], bulb=1.)[0]
    for j in range(J0, J1):
        for k in range(N):
            if not inside(k, j, False): c.quad(G[k, j], G[(k + 1) % N, j], G[(k + 1) % N, j + 1], G[k, j + 1])
    def border(b):                                                                                         # counter-clockwise from the middle of the right side
        a0, a1, j0, j1 = b; m = (j0 + j1) // 2; p = [(a1, j) for j in range(m, j1)] + [(k, j1) for k in range(a1, a0, -1)] + [(a0, j) for j in range(j1, j0, -1)] + [(k, j0) for k in range(a0, a1)] + [(a1, j) for j in range(j0, m)]; return A([G[k % N, j] for k, j in p])
    a0, a1, j0, j1 = FACE; D = {}; hole = [(12, 20, 5, 11), (20, 29, 7, 19), (3, 12, 7, 19)]; deg = lambda i: (-7.5 + 15 * i / 32) * 360 / N; ru = lambda j: row(-3.6667 + .45833 * j)
    for j in range(25):
        for i in range(33):
            if not any(h[0] < i < h[1] and h[2] < j < h[3] for h in hole): D[i, j] = c.add([surf(A(deg(i)), A(ru(j)))], bulb=1.)[0]
    for j in range(24):
        for i in range(32):
            if not any(h[0] <= i < h[1] and h[2] <= j < h[3] for h in hole): c.quad(D[i, j], D[i + 1, j], D[i + 1, j + 1], D[i, j + 1])
    def edge(T, b, mod=None):                                                                              # counter-clockwise from the lower right corner
        x0, x1, y0, y1 = b; p = [(x1, y) for y in range(y0, y1)] + [(x, y1) for x in range(x1, x0, -1)] + [(x0, y) for y in range(y1, y0, -1)] + [(x, y0) for x in range(x0, x1)]; return A([T[x % mod if mod else x, y] for x, y in p])
    fine, wide = edge(D, (0, 32, 0, 24)), edge(G, FACE, N); V_ = lambda i: A(c.v[i])
    for g in range(0, len(fine), 8):                                                                       # 8 fine edges meet 4 wide ones: 3-1, 1-1, 1-1, 3-1; the corners fall between two groups
        b = [fine[(g + i) % len(fine)] for i in range(9)]; t = [wide[(g // 2 + i) % len(wide)] for i in range(5)]
        for b0, t0, t1, k in ((0, t[0], t[1], 0), (5, t[3], t[4], 1)):
            m = [c.add([surf_near((V_(b[b0 + 1 + q]) * .56 + (V_(t0) * (2 - q) + V_(t1) * (1 + q)) / 3 * .44))], bulb=1.)[0] for q in (0, 1)]; c.quad(t0, m[0], b[b0 + 1], b[b0]); c.quad(m[0], m[1], b[b0 + 2], b[b0 + 1]); c.quad(m[1], t1, b[b0 + 3], b[b0 + 2]); c.quad(t0, t1, m[1], m[0])
        c.quad(t[1], t[2], b[4], b[3]); c.quad(t[2], t[3], b[5], b[4])
    ring = lambda b: np.roll(edge(D, b), -((b[3] - b[2]) // 2)); mouth_patch(c, ring(hole[0])); eye_patch(c, ring(hole[1]), 1); eye_patch(c, ring(hole[2]), -1)
    def thin(ring, u0, u1, n):                                                                              # halves the columns: 3-1, 1-1, 1-1, 3-1
        um = (u0 + u1) / 2; a = 360 / n * np.arange(n); new = c.add(surf(a[::2], np.full(n // 2, u1)), bulb=1.); up = u1 > u0; q = lambda *i: c.quad(*(i if up else i[::-1]))
        for g in range(0, n, 8):
            b = [ring[(g + i) % n] for i in range(9)]; t = [new[(g // 2 + i) % (n // 2)] for i in range(5)]
            for i, (b0, t0, t1) in ((0, (0, t[0], t[1])), (5, (5, t[3], t[4]))):
                o = a[(g + b0) % n]; w = 360 / n; m = c.add(surf(A([o + w * 1.05, o + w * 1.95]) + (w * .1 if i == 0 else -w * .1), A([um, um])), bulb=1.); q(b[b0], b[b0 + 1], m[0], t0); q(b[b0 + 1], b[b0 + 2], m[1], m[0]); q(b[b0 + 2], b[b0 + 3], t1, m[1]); q(t0, m[0], m[1], t1)
            q(b[3], b[4], t[2], t[1]); q(b[4], b[5], t[3], t[2])
        return new
    def climb(ring, us, n):
        a = 360 / n * np.arange(n)
        for u in us: new = c.add(surf(a, np.full(n, u)), bulb=1.); c.band(ring, new) if u > row(0) else c.band(new, ring); ring = new
        return ring
    top = A([G[k, J1] for k in range(N)]); u = row(J1); top = climb(top, [u + .0240], 64); top = thin(top, u + .0240, u + .052, 64); us = [u + .076, u + .100]; top = climb(top, us, 32); top = thin(top, us[-1], us[-1] + .026, 32); u = us[-1] + .026; m = 42; top = climb(top, u + (UEND - u) * np.arange(1, m + 1) / m, 16); c.cap(top, 4, bulb=1.)
    hole = underside(c, A([G[k, J0] for k in range(N)]))
    q0, i0 = len(c.q), len(c.v); rb = border(blocks[1]); arm(c, rb); mirror = {}; rl = border(blocks[2]); half = len(rb); rl = [rl[(half // 2 - i) % half] for i in range(half)]                    # the right arm mirrors the left one, point by point
    for x, y in zip(rb, rl): mirror[int(x)] = int(y)
    leg(c, hole[1])
    for x, y in zip(hole[1], hole[-1]): mirror[int(x)] = int(y)
    n1 = len(c.v)
    for i in range(i0, n1): f = {k: -x if k in ('arm', 'leg') else x for k, x in c.f[i].items()}; mirror[i] = int(c.add([c.v[i] * A([-1, 1, 1])], **f)[0])
    for q in c.q[q0:len(c.q)]: c.quad(*[mirror[i] for i in q[::-1]])
    V, Q = A(c.v), A(c.q); keys = sorted({k for f in c.f for k in f}); F = {k: A([f.get(k, 0.) for f in c.f]) for k in keys}; V = relax(V, Q, F); u = np.unique(Q); m = -np.ones(len(V), int); m[u] = np.arange(len(u)); return V[u], m[Q], {k: x[u] for k, x in F.items()}
def _edges(Q): return np.unique(np.sort(np.concatenate([Q[:, [i, (i + 1) % 4]] for i in range(4)]), axis=1), axis=0)
def settle(V, E, free, f, rounds, pull=.55, slide=None):
    """Evens the points in `free` along the surface f = 0: towards the neighbours, then back on the form."""
    T4 = A([[1, 1, 1], [1, -1, -1], [-1, 1, -1], [-1, -1, 1.]]) / math.sqrt(3); grad = lambda P: sum(f(P + e * 1.2e-3)[:, None] * e for e in T4) * .75 / 1.2e-3; W = V.copy(); deg = np.bincount(E.ravel(), minlength=len(W))
    for turn in range(rounds):
        S = np.stack([np.bincount(E.ravel(), W[E[:, ::-1]].reshape(-1, 3)[:, k], len(W)) for k in range(3)], 1)[free] / np.maximum(deg[free], 1)[:, None]; P = W[free]; d = S - P
        if slide is not None and turn > slide: g = unit(grad(P)); d = d - g * (d * g).sum(1)[:, None]
        P = P + pull * d
        for _ in range(2): g = grad(P); P = P - g * (f(P) / np.maximum((g * g).sum(1), .2))[:, None]
        W[free] = P
    return W
def relax(V, Q, F):
    E = _edges(Q); sg = np.where(F['arm'] > 0, 1., np.where(F['arm'] < 0, -1., np.where(V[:, 0] >= 0, 1., -1.))); flip = np.c_[sg, np.ones((len(V), 2))]; L = ((V * flip) - WRI) @ HAND
    free = np.where(((F['palm'] > 0) & (F['arm_s'] > UL + FL - .024)) | ((F['digit'] > 0) & (F['ds'] < np.where(F['digit'] == 3, 1., .45))))[0]; L = settle(L, E, free, palm, 14); V = V.copy(); V[free] = ((L @ HAND.T + WRI) * flip)[free]
    root = surf(A(AZ), A(row(SH_ROW))); W = V * flip; plain = (F['bulb'] > 0) & (F['lip'] == 0) & (F['arm'] == 0) & (F['eye'] == 0); fil = np.union1d(np.where((F['arm'] != 0) & (F['digit'] == 0) & (F['arm_s'] < UL + FL + .008))[0], np.where(plain & (np.linalg.norm(W - root, axis=1) < .125))[0])
    W = settle(W, E, fil, left_form, 26, .5, 3); V[fil] = (W * flip)[fil]
    # legs: first the soft way out of the underside, then the foot; the sole stays flat on the table
    mid = np.abs(V[:, 0]) < 1e-5; pair = lambda P: left_form(np.abs(P) * A([1, 0, 0]) + P * A([0, 1, 1])); one = lambda P: form.leg(np.abs(P) * A([1, 0, 0]) + P * A([0, 1, 1])); low = np.where(((F['under'] > 0) | ((F['leg'] != 0) & (F['leg_s'] <= 1.2)) | ((F['bulb'] > 0) & (V[:, 2] < .19))) & (F['arm'] == 0))[0]; V = settle(V, E, low, pair, 30, .5, 4); V[mid, 0] = 0
    foot = np.where((F['foot'] > 0) & (F['sole'] == 0))[0]; V = settle(V, E, foot, one, 2, .30, 0); sole = F['sole'] > 0; Z = V.copy(); Z[:, 2] = np.where(sole, 0, Z[:, 2]); Z = settle(Z, E, np.where(sole)[0], lambda P: P[:, 2], 12, .5); V[sole] = Z[sole] * A([1, 1, 0]) + A([0, 0, .0004])
    soft = np.where(((F['digit'] > 0) | (F['palm'] > 0) | (F['foot'] > 0)) & (F['sole'] == 0))[0]; return firm(V, Q, F, soft, lambda P: np.where(P[:, 2] > .115, pair_all(P), one(P)))
def pair_all(P): Q_ = np.abs(P) * A([1, 0, 0]) + P * A([0, 1, 1]); return palm((Q_ - WRI) @ HAND)
def even(V, Q):
    """Where the points of the cage come to lie when it is made fine once (Catmull and Clark)."""
    n = len(V); f = V[Q].mean(1); val = np.maximum(np.bincount(Q.ravel(), minlength=n), 1)[:, None]; E = _edges(Q); m = (V[E[:, 0]] + V[E[:, 1]]) / 2; deg = np.maximum(np.bincount(E.ravel(), minlength=n), 1)[:, None]; Fp, R = np.zeros((n, 3)), np.zeros((n, 3))
    for i in range(4): np.add.at(Fp, Q[:, i], f)
    for i in (0, 1): np.add.at(R, E[:, i], m)
    return (Fp / val + 2 * R / deg + (deg - 3) * V) / deg
def firm(V, Q, F, ids, f, rounds=5):
    """Small round things lose size when the cage is made fine. Here fingers and toes get back what they lose: the fine skin lies on the form, not the cage."""
    T4 = A([[1, 1, 1], [1, -1, -1], [-1, 1, -1], [-1, -1, 1.]]) / math.sqrt(3); W = V.copy()
    for _ in range(rounds): S = even(W, Q)[ids]; g = sum(f(S + e * 1.0e-3)[:, None] * e for e in T4) * .75 / 1.0e-3; W[ids] = W[ids] - g * np.clip(f(S) / np.maximum((g * g).sum(1), .3), -.006, .006)[:, None]
    return W

def quality(V, Q):
    from collections import Counter
    E = Counter(tuple(sorted((q[i], q[(i + 1) % 4]))) for q in Q for i in range(4)); val = Counter(); 
    for a, b in E: val[a] += 1; val[b] += 1
    P = V[Q]; e1 = unit(np.roll(P, -1, 1) - P); e0 = -np.roll(e1, 1, 1); an = np.degrees(np.arccos(np.clip((e0 * e1).sum(2), -1, 1))); d = np.linalg.norm(np.roll(P, -1, 1) - P, axis=2); D = Counter((q[i], q[(i + 1) % 4]) for q in Q for i in range(4))
    return dict(verts=len(V), quads=len(Q), valence=dict(sorted(Counter(val.values()).items())), regular=round(100 * sum(v == 4 for v in val.values()) / len(V), 1), border=sum(n == 1 for n in E.values()), nonmanifold=sum(n > 2 for n in E.values()), flipped=sum(n > 1 for n in D.values()), used=len(val), angle=(round(float(an.min()), 1), round(float(an.max()), 1)), aspect=round(float((d.max(1) / d.min(1)).max()), 1))
if __name__ == '__main__':
    V, Q, F = build(); print('SKIN', quality(V, Q))
