"""MISO v3, production skin: one continuous quad cage for bulb, stalk, eyelids, mouth, arms and hands.
Every loop is placed on purpose (no remesh). Units: 1 = floor to the top of the stalk, front = -y, ladle on +x (.L).
Per-vertex fields written here are the only source of the skin weights: see rig.py.
"""
import os, sys, math
from functools import lru_cache
import numpy as np
from fields import smin, smax, tube, sellip, catmull, sstep
A = np.array; TAU = 2 * math.pi; unit = lambda v: v / np.linalg.norm(v, axis=-1, keepdims=True)

# ------------------------------------------------------------------ the form
BROTH = .247
LINE = [(0, 0, .07), (0, 0, .24), (-.0004, .0001, .34), (-.0026, .0006, .440), (-.0072, .0017, .530), (-.0140, .0033, .610), (-.0208, .0046, .680), (-.0235, .0047, .745), (-.0110, .0010, .813), (.024, -.006, .876), (.080, -.016, .916), (.140, -.026, .918), (.192, -.036, .882), (.222, -.043, .824), (.230, -.046, .764)]
PROF = [(.0785, 0), (.0787, .045), (.0800, .0800), (.0860, .0860), (.0980, .0735), (.1150, .0665), (.1330, .0730), (.1480, .0900), (.1600, .1090), (.1820, .1360), (.215, .1630), (.260, .1880), (.310, .2125), (.360, .2310), (.412, .2425), (.462, .2400), (.506, .2270), (.545, .1980), (.580, .1610), (.614, .1235), (.650, .0905), (.690, .0660), (.738, .0478), (.800, .0355), (.870, .0275), (.950, .0222), (1.030, .0187), (1.110, .0164), (1.180, .0150), (1.250, .0143)]
GROOVES = (-46.7, 46.7, 113.3, -113.3, 180.0)
_c = catmull([(*p, 0) for p in LINE], 40)[:, :3]; _l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(_c, axis=0), axis=1))] + .07     # s equals z while the line is straight
def _frames():
    T = unit(np.gradient(_c, axis=0)); X = np.zeros_like(T); X[0] = (1, 0, 0)
    for i in range(1, len(T)): x = X[i - 1] - T[i] * (X[i - 1] @ T[i]); X[i] = x / np.linalg.norm(x)
    return T, X, np.cross(X, T)                                                                              # X right, F towards the front
_T, _X, _F = _frames(); SEND = _l[-1]; _w = sstep(.54, .72, _l)[:, None]; _X = unit(_X * _w + A([1., 0, 0]) * (1 - _w)); _F = unit(_F * _w + A([0, -1., 0]) * (1 - _w))     # the rings of the bulb stay level and only slide with the axis, they tip in the neck: tipped rings would crowd the lid of one eye
at = lambda arr, s: np.stack([np.interp(s, _l, arr[:, k]) for k in range(3)], -1)
_p = catmull([(a, b, 0, 0) for a, b in PROF], 30)[:, :2]; _p[:, 1] = np.maximum(_p[:, 1], 0); _u = np.r_[0, np.cumsum(np.linalg.norm(np.diff(_p, axis=0), axis=1))]; UEND = _u[-1]
prof = lambda u: (np.interp(u, _u, _p[:, 0]), np.interp(u, _u, _p[:, 1]))
def lobes(a, s):
    """Five onion-like swellings: soft grooves, deepest at the shoulder, gone above the broth and in the neck, turning into the stalk."""
    a = a - 13 * sstep(.55, .78, s); g = sum(np.exp(-(((a - c + 180) % 360 - 180) / 14.0) ** 2) for c in GROOVES)
    return .026 * g * sstep(.310, .490, s) * (1 - sstep(.56, .745, s))
DEPTH = lambda s: .91 + .09 * sstep(.50, .74, s)                                                           # the bulb is a little flatter from front to back, the stalk is round
def surf(a, u):
    s, r = prof(u); r = r * (1 - lobes(a, s)); t = np.radians(a); return at(_c, s) + r[..., None] * (np.sin(t)[..., None] * unit(at(_X, s)) + (np.cos(t) * DEPTH(s))[..., None] * unit(at(_F, s)))
def normal(a, u, e=1e-3): return unit(np.cross(surf(a + e * 60, u) - surf(a - e * 60, u), surf(a, u + e) - surf(a, u - e)))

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

# ------------------------------------------------------------------ eyes
N, DU = 64, .0255; EYE_S, EYE_COL = .470, 4; ER, EH, LID = .100, .0064, .0035
UE = float(np.interp(EYE_S, _p[np.argmax(_p[:, 0] > .16):, 0], _u[np.argmax(_p[:, 0] > .16):])); col = lambda c: c * 360 / N; row = lambda j: UE + j * DU
class Eye:
    def __init__(e, sd):
        e.sd, e.a, e.u = sd, col(EYE_COL * sd), UE; e.p = surf(A(e.a), A(e.u)); e.n = normal(A(e.a), A(e.u)); e.x = unit(np.cross([0, 0, 1.], e.n)); e.y = np.cross(e.n, e.x); e.c = e.p - e.n * (ER - EH)
        if sd < 0: m = A([-1, 1, 1]); o = Eye(1); e.p, e.n, e.y, e.c = o.p * m, o.n * m, o.y * m, o.c * m; e.x = np.cross(e.y, e.n)      # exact mirror, so both rigs match
    def on(e, a, b):
        """Point of the bulb below the tangent-plane coordinates (a, b)."""
        th, u = np.full(np.shape(a), float(e.a)), np.full(np.shape(a), e.u); th += np.degrees(A(a) / .22); u += b
        for _ in range(12):
            P = surf(th, u) - e.p; ra, rb = P @ e.x - a, P @ e.y - b; d = 1e-4; Ja, Jb = (surf(th + 57.3 * d / .2, u) - surf(th, u)) / d, (surf(th, u + d) - surf(th, u)) / d
            m11, m12, m21, m22 = Ja @ e.x, Jb @ e.x, Ja @ e.y, Jb @ e.y; D = m11 * m22 - m12 * m21; th -= np.degrees((m22 * ra - m12 * rb) / D / .2); u -= (m11 * rb - m21 * ra) / D
        return surf(th, u)
    def under(e, a, b): P = e.on(a, b); return dict(px=P[:, 0], py=P[:, 1], pz=P[:, 2])
    def ball(e, a, b, r): return e.c + e.x * A(a)[..., None] + e.y * A(b)[..., None] + e.n * np.sqrt(np.maximum(r * r - A(a) ** 2 - A(b) ** 2, 1e-9))[..., None]
    def skin(e, a, b):
        """Bulb and eyelid as one surface: soft maximum of both heights with a light fold where the lid begins."""
        P = e.on(a, b); h = (P - e.p) @ e.n; hs = np.sqrt(np.maximum((ER + LID) ** 2 - a * a - b * b, 1e-9)) - (ER - EH); k = .0085; m = np.maximum(h, hs) + np.maximum(k - np.abs(h - hs), 0) ** 2 / (4 * k)
        fade = 1 - sstep(.046, .068, np.hypot(a, b)); return P + e.n * (fade * (m - h) - .0004 * np.exp(-(np.abs(h - hs) / .0036) ** 2) * fade)[..., None]      # nothing of the lid is left where the patch meets the grid
EYES = {1: Eye(1), -1: Eye(-1)}
def eye_patch(c, ring, e):
    """28 columns: corners of the eye at column 0 and 14. Rings run from the grid to the fold, over the lid to its edge and back under it."""
    n = len(ring); ph = TAU * np.arange(n) / n; P0 = A([c.v[i] for i in ring]) - e.p; a0, b0 = P0 @ e.x, P0 @ e.y; R1 = .0690; ca, sa = np.cos(ph), np.sin(ph)
    ro = math.radians(-6.5 * e.sd); W, UP, LO, BC = .0515, .0190, .0245, -.0020; sg = np.sign(sa) * np.abs(sa) ** .80; ma, mb = W * ca, BC + np.where(sa > 0, UP, LO) * sg; ma, mb = ma * math.cos(ro) - mb * math.sin(ro), ma * math.sin(ro) + mb * math.cos(ro)
    pitch = lambda b, a: np.arcsin(b / np.sqrt((ER + LID) ** 2 - a * a)); gap = pitch(mb[(-np.arange(n)) % n], ma) - pitch(mb, ma); e.close = math.degrees(np.abs(gap[n // 4])); w = np.abs(gap) / np.abs(gap[n // 4]); up = sa > 1e-6; lo = sa < -1e-6
    prev = ring; F = lambda f: dict(lid_up=w * up * f, lid_lo=w * lo * f, eye=float(e.sd))
    for t in (.36, .70, 1.0): a, b = a0 + (R1 * ca - a0) * t, b0 + (R1 * sa - b0) * t; new = c.add(e.skin(a, b), **F(0), **e.under(a, b)); c.band(prev, new); prev = new
    for t in (.13, .30, .50, .70, .87, 1.0): a, b = R1 * ca + (ma - R1 * ca) * t, R1 * sa + (mb - R1 * sa) * t; new = c.add(e.skin(a, b) if t < .8 else e.ball(a, b, ER + LID), **F(float(sstep(0, .92, t))), **e.under(a, b), edge=float(t == 1)); c.band(prev, new); prev = new
    for dr, k in ((.0021, -.0011), (.0007, -.0012), (.0006, .0060)): d = unit(np.stack([ma, mb - BC], -1)); new = c.add(e.ball(ma + d[:, 0] * k, mb + d[:, 1] * k, ER + dr), **F(1.0), edge=1.0 if k < 0 else 0.0, **e.under(ma, mb)); c.band(prev, new); prev = new

# ------------------------------------------------------------------ mouth: a closed line with a real cavity behind it
def mouth_patch(c, ring, a, u):
    n = len(ring); p = surf(A(a), A(u)); nn = normal(A(a), A(u)); x = unit(np.cross([0, 0, 1.], nn)); y = np.cross(nn, x); ph = TAU * np.arange(n) / n; P0 = A([c.v[i] for i in ring]); a0, b0 = (P0 - p) @ x, (P0 - p) @ y
    e = Eye.__new__(Eye); e.a, e.u, e.p, e.n, e.x, e.y = a, u, p, nn, x, y; ca, sa = np.cos(ph), np.sin(ph); W = .0265; line = lambda q: -.0010 * q / W; up, lo = (sa > 1e-6) * 1., (sa < -1e-6) * 1.; prev = ring; mid = np.abs(sa) ** .6
    lips = {.45: (.0002, -.0007, -.0003), .80: (.0012, .0013, -.0014), .0030: (.0022, .0026, -.0008), .0009: (.0011, .0015, -.0010)}                 # height above the skin over the line, under it and at the corners: two soft lips, a crease under the lower one, a dimple at each end
    for t, off, dep in ((.45, None, 0), (.80, None, 0), (1, .0030, 0), (1, .0009, 0), (1, .0006, -.0030), (1, .0060, -.0110), (1, .0060, -.0200)):
        h = lips.get(t if off is None else off if dep == 0 else None); h = 0. if h is None else (h[0] * up + h[1] * lo) * mid + h[2] * (1 - mid)
        if off is None: ta, tb = W * 1.12 * ca, line(W * ca) + .0062 * sa; aa, bb = a0 + (ta - a0) * t, b0 + (tb - b0) * t; Pn = e.on(aa, bb) + nn * A(h)[..., None]; f = float(sstep(.3, 1, t)) * .75
        else: aa, bb = W * ca * (1.04 if off == .0030 else 1 if dep > -.01 else .8), line(W * ca) + off * np.sign(sa) * np.abs(sa) ** .7; Pn = e.on(aa, bb) + nn * (dep + A(h)[..., None]); f = 1.
        new = c.add(Pn, lip_up=up * mid * f, lip_lo=lo * mid * f, lip_side=ca * np.abs(ca) * f, mouth=float(dep < -.001), lipline=float(off == .0009)); c.band(prev, new); prev = new
    c.cap(np.roll(prev, 2), 4, lip_up=0., lip_lo=.3, mouth=1.)

# ------------------------------------------------------------------ arm and hand, left side; the right side is its mirror
# The arm is modelled in the pose it lives in: it leaves the bulb high, flows forward and down along the rim, elbow a little out. No pose has to fold it at the root.
SH_COL, SH_ROW = 14, -4; AZ = col(SH_COL); UPZ = A([0, 0, 1.]); SHO, ELB, WRI = A([.190, -.040, .390]), A([.2790, -.1010, .3480]), A([.2030, -.2070, .3300]); UL, FL = float(np.linalg.norm(ELB - SHO)), float(np.linalg.norm(WRI - ELB))
_az, _el = math.radians(-6), math.radians(-18); _D = A([math.sin(_az), -math.cos(_az), 0]); HX, HZ, FWD = _D * math.cos(_el) + UPZ * math.sin(_el), -_D * math.sin(_el) + UPZ * math.cos(_el), A([-math.cos(_az), -math.sin(_az), 0])
ARM_R = ([0, .054, .112, .176, .248, .264], [.0405, .0368, .0335, .0288, .0226, .0190])                                     # only ever thinner from the bulb outwards: a swelling outside the skin would read as a ball joint
FINGERS = {1: ((.050, .0206), (.0915, .0318), .0144), 2: ((.054, -.0004), (.1010, -.0002), .0136), 4: ((.050, -.0212), (.0860, -.0325), .0124)}      # 3 is the thumb
def chain(P, K, R):
    """Distance to a chain of round cones; also the place on the chain that is nearest (piece plus share)."""
    a, b = K[:-1], np.diff(K, axis=0); w = P[:, None] - a[None]; t = np.clip((w * b).sum(2) / (b * b).sum(1), 0, 1); d = np.sqrt(((w - b * t[..., None]) ** 2).sum(2)) - (R[:-1] + np.diff(R) * t); i = d.argmin(1); k = np.arange(len(P)); return d[k, i], i + t[k, i]
@lru_cache(None)
def _rod(key): c = catmull([list(p) for p in key], 7); return c[:, :3], c[:, 3]
rod = lambda q, pts: chain(q, *_rod(tuple(pts)))[0]
def hand_sdf(q):
    """Local frame: x to the finger tips, y to the thumb side, z back of the hand. A full palm, three tapering fingers, a thumb that grows out of its pad."""
    d = smin(sellip(q, (.038, -.001, .0005), (.0345, .0332, .0176), 2.3), sellip(q, (.018, 0, -.001), (.027, .0255, .0190)), .018)
    for (x0, y0), (x1, y1), r in FINGERS.values(): d = smin(d, rod(q, [(x0, y0, .0008, r), ((x0 + x1) / 2, (y0 + y1) / 2, .0018, r * .97), (x1, y1, -.0012, r * .80)]), .0074)
    d = smin(d, sellip(q, (.019, .0165, -.0080), (.0205, .0165, .0120)), .012); d = smin(d, rod(q, [(.008, .010, -.004, .0150), (.0225, .0345, -.0070, .0146), (.0365, .0540, -.0105, .0118)]), .020)
    return smax(d, -sellip(q, (.041, -.003, -.0305), (.026, .021, .0158)), .010)                              # the hollow of the palm
def limb(q):
    """Forearm and hand in the same local frame."""
    d = near_arm(WRI + q @ HAND.T)[0]; on = q[:, 0] > -.045; d[on] = smin(d[on], hand_sdf(q[on]), .014); return d
def cast(f, o, d, far=.12):
    """First crossing of the surface along rays that start inside it."""
    lo, hi = np.zeros(len(o)), np.full(len(o), far); t = np.linspace(0, far, 25); inside = np.ones(len(o), bool)
    for x in t[1:]: v = f(o + d * x) < 0; hit = inside & ~v; hi[hit] = x; lo[hit] = x - t[1]; inside &= v
    for _ in range(17): m = (lo + hi) / 2; v = f(o + d * m[:, None]) < 0; lo = np.where(v, m, lo); hi = np.where(v, hi, m)
    return o + d * lo[:, None]
def _axis(R=.050, n=40):
    """Middle line of the arm: straight, one round bend at the elbow, straight, and a soft turn into the hand. The bend is wider than the arm is thick, so the rings on its inner side never cross."""
    out = [SHO]; P = [SHO, ELB, WRI, WRI + HX * .06]
    for a, b, c, r in ((P[0], P[1], P[2], R), (P[1], P[2], P[3], .040)):
        u, v = unit(a - b), unit(c - b); h = math.acos(float(np.clip(u @ v, -1, 1))) / 2; t = min(r / math.tan(h), .046); r = t * math.tan(h); m = b + unit(u + v) * (r / math.sin(h)); p, q = b + u * t - m, b + v * t - m; w = math.acos(float(np.clip(p @ q / r / r, -1, 1))); f = np.linspace(0, 1, n)[:, None]; out += list(m + (p * np.sin((1 - f) * w) + q * np.sin(f * w)) / math.sin(w))
    P = A(out + [P[3]]); l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; x = np.linspace(0, l[-1], 400); return x / l[-1] * (UL + FL + .06), np.stack([np.interp(x, l, P[:, k]) for k in range(3)], 1)
AX_S, AX_P = _axis(); AX_T = unit(np.gradient(AX_P, axis=0))
def arm_point(s):
    """Axis, direction and radius at the length s from the shoulder."""
    g = lambda M: A([np.interp(s, AX_S, M[:, k]) for k in range(3)]); return g(AX_P), unit(g(AX_T)), float(np.interp(s, *ARM_R))
def near_arm(P):
    """Signed distance to the arm and the length at which the nearest point of its axis lies."""
    d, k = chain(P, _AK, _AR); return d, np.interp(k, np.arange(len(_AS)), _AS)
_AS = AX_S[(AX_S < UL + FL + .014)][::8]; _AK = A([arm_point(x)[0] for x in _AS]); _AR = np.interp(_AS, *ARM_R)
_k = np.argmax(_p[:, 0] > .16); HAND = np.stack([HX, FWD, HZ], 1)
_up = slice(0, int(np.argmax(_c[:, 2])))
def bulb_form(P, m=1.):
    """The axis leans to his right, so the two shoulders do not see the same bulb: m is 1 on his left, -1 where the point has been mirrored."""
    z = P[:, 2]; x = P[:, 0] - m * np.interp(z, _c[_up, 2], _c[_up, 0]); y = (P[:, 1] - np.interp(z, _c[_up, 2], _c[_up, 1])) / .91; return (np.hypot(x, y) - np.interp(z, _p[_k:, 0], _p[_k:, 1]) * (1 - lobes(np.degrees(np.arctan2(x, -y)), z))) * .97
def form(P, m=1.):
    """Bulb, arm and hand as one form. The union is widest at the root and gone at the elbow, so that shoulder and bulb are one thing, forearm and belly two."""
    d, at_ = near_arm(P); body = smin(bulb_form(P, m), d, .014 + .040 * (1 - sstep(.050, .120, at_)))
    L_ = (P - WRI) @ HAND; on = L_[:, 0] > -.045; body[on] = smin(body[on], hand_sdf(L_[on]), .014); return body
def arm(c, ring):
    n = 16; al = TAU * np.arange(n) / n; side = dict(arm=1.); ring = np.roll(ring, -8); B0 = A([c.v[i] for i in ring]); n0 = normal(A(AZ), A(row(SH_ROW))); n0 = n0 if n0[0] > 0 else -n0
    def turned(e, a, b): v = np.cross(a, b); k = a @ b; return e * k + np.cross(v, e) + np.outer(e @ v, v) / (1 + k)                                                 # smallest turn from a to b
    g = np.linspace(.02, .09, 200); s0 = float(g[np.argmax(bulb_form(A([arm_point(x)[0] for x in g])) > 0)]); send = UL + FL - .021; S = [s0 + x for x in (.004, .011, .019, .029)]; S += list(S[-1] + (send - S[-1]) * np.linspace(0, 1, 12)[1:-1])
    # every ring lies in a plane; the planes turn from the skin of the bulb into the section of the arm, the columns turn evenly on the way to the hand
    e = np.linalg.svd(n0[None])[2][1:]; e = e if np.cross(e[0], e[1]) @ n0 > 0 else e[::-1]; D = B0 - arm_point(s0)[0]; th = np.unwrap(np.arctan2(D @ e[1], D @ e[0])); sg = np.sign(th[-1] - th[0]); even = th.mean() + sg * TAU / n * (np.arange(n) - (n - 1) / 2); m = n0; plan = []
    for s in S + [send]: t = unit(n0 * (1 - sstep(s0, s0 + .050, s)) + arm_point(s)[1] * sstep(s0, s0 + .050, s)); e = turned(e, m, t); m = t; plan.append((s, m, e))
    H = np.cos(al)[:, None] * FWD - np.sin(al)[:, None] * HZ; last = np.arctan2(H @ e[1], H @ e[0]); turn = (last - even + math.pi) % TAU - math.pi; turn = np.degrees(np.angle(np.exp(1j * (turn - np.angle(np.exp(1j * turn).mean())))) + np.angle(np.exp(1j * turn).mean())); prev = ring; print('ARM leaves the skin at', round(s0, 3), 'columns turn', np.round(turn[[0, 4, 8, 12]]).tolist())
    for j, (s, m, e) in enumerate(plan[:-1]):
        b1 = min(1, (j + 1) / 4); an = th * (1 - b1) + even * b1 + np.radians(turn) * sstep(s0, send, s); d = unit(np.cos(an)[:, None] * e[0] + np.sin(an)[:, None] * e[1] - m * .20 * (1 - sstep(s0, s0 + .03, s))); new = c.add(cast(form, np.tile(arm_point(s)[0], (n, 1)), d, .14), arm_s=s, root=max(0, 1 - (s - s0) / .04), **side); c.band(prev, new); prev = new
    M = np.stack([HX, FWD, HZ], 1); w = lambda q: WRI + q @ M.T; rings = []
    for x in (-.0210, -.0080, .0060, .0185, .0310, .0415, .0505, .0585):                                                 # palm, one ring in each plane x
        o = np.tile(A([x, 0, .0]), (n, 1)); wd = np.interp(x, [-.006, .005, .03, .06], [1, .9, .62, .55]); d = unit(np.c_[np.zeros(n), np.cos(al), -np.sin(al) * wd]); body = lambda q: smax(limb(q), q[:, 1] - .0305, .004); q = cast(body, o, d); new = c.add(w(q), arm_s=UL + FL + x, palm=1., **side); rings.append(new)
        if len(rings) in (4, 5):                                                                   # rows 2-4 leave the opening of the thumb: columns -2..2
            for k in range(n):
                if k in (14, 15, 0, 1): continue
                c.quad(prev[k], prev[(k + 1) % n], new[(k + 1) % n], new[k])
        else: c.band(prev, new)
        prev = new
    end = rings[-1]; webs = [c.add(w(cast(limb, np.tile(A([.045, y, 0]), (3, 1)), unit(A([[1, 0, -.30], [1, 0, 0], [1, 0, .30]])))), arm_s=UL + FL + .066, palm=1., web=1., **side) for y in (.0102, -.0108)]
    def digit(loop, axis, stops, fid, w0=3, far=.03):
        ax = A(axis); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(ax, axis=0), axis=1))]; n_ = len(loop); prev = loop; V = lambda ids: (A([c.v[i] for i in ids]) - WRI) @ M
        g = lambda x: np.stack([np.interp(x, L, ax[:, k]) for k in range(3)], -1) + np.minimum(x, 0)[..., None] * unit(ax[1] - ax[0]); tan = lambda x: unit(g(x + .003) - g(x - .003))
        P = V(loop); t0 = unit(ax[1] - ax[0]); a0 = np.minimum((P - ax[0]) @ t0, L[-1] * (.6 if fid != 3 else .3)); y0 = unit(np.cross([0, 0, 1.], t0)); z0 = np.cross(t0, y0); D = P - g(a0); ang = np.unwrap(np.arctan2(D @ z0, D @ y0)); sgn = np.sign(ang[-1] - ang[0]); even = ang.mean() + sgn * TAU / n_ * (np.arange(n_) - (n_ - 1) / 2)
        for j, f in enumerate(stops):                                                                         # every column starts where it stands (web or side) and all arrive together at the tip
            x = a0 + (L[-1] - a0) * f; t = tan(x); y = unit(np.cross([0, 0, 1.], t)); z = np.cross(t, y); b = min(1, (j + 1) / 2); an = ang * (1 - b) + even * b; new = c.add(w(cast(limb, g(x), np.cos(an)[:, None] * y + np.sin(an)[:, None] * z, far)), digit=fid, ds=np.maximum(x, 0) / L[-1], **side); c.band(prev, new); prev = new
        t = tan(L[-1:])[0]
        tip = g(L[-1:])[0]; y = unit(np.cross([0, 0, 1.], t)); z = np.cross(t, y); la = math.radians(46)                # one ring half-way up the dome: without it the last faces close to a cone
        new = c.add(w(cast(limb, np.tile(tip, (n_, 1)), math.cos(la) * (np.cos(even)[:, None] * y + np.sin(even)[:, None] * z) + math.sin(la) * t, .03)), digit=fid, ds=1.05, **side); c.band(prev, new); prev = new
        c.cap(np.roll(prev, w0 // 2), 3, P=lambda p, a, b: w(cast(limb, tip[None], unit(((p - WRI) @ M - tip) + t * .003)[None], .03))[0], digit=fid, ds=1.1, **side)
    e, (wa, wb) = list(end), (list(k) for k in webs)
    digit(A(e[13:] + e[:4] + wa), [(.0580, .0220, .0010), (.0745, .0261, .0016), (.0910, .0302, -.0012)], (.20, .41, .62, .82, 1.0), 1.)
    digit(A([e[13]] + wa[::-1] + e[3:6] + wb + e[11:13]), [(.0580, -.0004, .0010), (.0790, -.0003, .0018), (.1010, -.0002, -.0012)], (.19, .39, .60, .81, 1.0), 2.)
    digit(A(e[5:12] + wb[::-1]), [(.0570, -.0228, .0010), (.0715, -.0270, .0016), (.0860, -.0312, -.0012)], (.20, .41, .62, .82, 1.0), 4.)
    r3, r4, r5 = rings[2], rings[3], rings[4]; loop = [r3[14], r3[15], r3[0], r3[1], r3[2], r4[2], r5[2], r5[1], r5[0], r5[15], r5[14], r4[14]]; digit(A(loop), [(.0160, .0225, -.0040), (.0250, .0380, -.0073), (.0365, .0540, -.0105)], (.22, .43, .63, .82, 1.0), 3., far=.0165)

# ------------------------------------------------------------------ the whole skin
def build():
    c = Cage(); J0, J1 = -11, 4; an = col(np.arange(N)); blocks = [(EYE_COL * s - 4, EYE_COL * s + 4, -3, 3) for s in (1, -1)] + [(0, 4, -5, -3)] + [(SH_COL * s - 2, SH_COL * s + 2, SH_ROW - 2, SH_ROW + 2) for s in (1, -1)]
    inside = lambda k, j, strict: next((b for b in blocks for kk in (k, k - N) if (b[0] < kk < b[1] and b[2] < j < b[3] if strict else b[0] <= kk < b[1] and b[2] <= j < b[3])), None); G = {}
    for j in range(J0, J1 + 1):
        for k in range(N):
            if not inside(k, j, True): u = row(j); G[k, j] = c.add([surf(A(an[k]), A(u))], s_line=float(prof(u)[0]), bulb=1.)[0]
    for j in range(J0, J1):
        for k in range(N):
            if not inside(k, j, False): c.quad(G[k, j], G[(k + 1) % N, j], G[(k + 1) % N, j + 1], G[k, j + 1])
    def border(b):                                                                                         # counter-clockwise from the middle of the right side
        a0, a1, j0, j1 = b; m = (j0 + j1) // 2; p = [(a1, j) for j in range(m, j1)] + [(k, j1) for k in range(a1, a0, -1)] + [(a0, j) for j in range(j1, j0, -1)] + [(k, j0) for k in range(a0, a1)] + [(a1, j) for j in range(j0, m)]; return A([G[k % N, j] for k, j in p])
    for s, b in zip((1, -1), blocks): eye_patch(c, border(b), EYES[s])
    mouth_patch(c, border(blocks[2]), col(2), row(-4))
    def thin(ring, u0, u1, n):                                                                              # halves the columns: 3-1, 1-1, 1-1, 3-1
        um = (u0 + u1) / 2; a = 360 / n * np.arange(n); f = lambda x: dict(s_line=float(prof(x)[0]), bulb=1.); new = c.add(surf(a[::2], np.full(n // 2, u1)), **f(u1)); up = u1 > u0; q = lambda *i: c.quad(*(i if up else i[::-1]))
        for g in range(0, n, 8):
            b = [ring[(g + i) % n] for i in range(9)]; t = [new[(g // 2 + i) % (n // 2)] for i in range(5)]
            for i, (b0, t0, t1) in ((0, (0, t[0], t[1])), (5, (5, t[3], t[4]))):
                o = a[(g + b0) % n]; w = 360 / n; m = c.add(surf(A([o + w * 1.05, o + w * 1.95]) + (w * .1 if i == 0 else -w * .1), A([um, um])), **f(um)); q(b[b0], b[b0 + 1], m[0], t0); q(b[b0 + 1], b[b0 + 2], m[1], m[0]); q(b[b0 + 2], b[b0 + 3], t1, m[1]); q(t0, m[0], m[1], t1)
            q(b[3], b[4], t[2], t[1]); q(b[4], b[5], t[3], t[2])
        return new
    def climb(ring, us, n):
        a = 360 / n * np.arange(n)
        for u in us: new = c.add(surf(a, np.full(n, u)), s_line=float(prof(u)[0]), bulb=1.); c.band(ring, new) if u > row(0) else c.band(new, ring); ring = new
        return ring
    top = A([G[k, J1] for k in range(N)]); u = row(J1); top = climb(top, [u + .0235], 64); top = thin(top, u + .0235, u + .050, 64); us = [u + .073, u + .096, u + .119]; top = climb(top, us, 32); top = thin(top, us[-1], us[-1] + .025, 32); u = us[-1] + .025; m = 32; top = climb(top, u + (UEND - u) * np.arange(1, m + 1) / m, 16); c.cap(top, 4, s_line=float(prof(UEND)[0]), bulb=1.)
    bot = A([G[k, J0] for k in range(N)]); u = row(J0); bot = climb(bot, [u - .020], 64); bot = thin(bot, u - .020, u - .044, 64); bot = thin(bot, u - .044, u - .068, 32); u = u - .068; bot = climb(bot, [.183, .156, .130, .109, .0905, .080], 16); c.cap(bot[::-1], 4, s_line=.0795, bulb=1.)
    i0 = len(c.v); q0 = len(c.q); rb = border(blocks[3]); arm(c, rb); mirror = {}; rl = border(blocks[4]); half = len(rb); rl = [rl[(half // 2 - i) % half] for i in range(half)]                    # the right arm mirrors the left one, point by point
    for x, y in zip(rb, rl): mirror[int(x)] = int(y)
    for i in range(i0, len(c.v)): f = dict(c.f[i]); f['arm'] = -1.; mirror[i] = None
    n1 = len(c.v)
    for i in range(i0, n1): f = dict(c.f[i]); f['arm'] = -1.; mirror[i] = int(c.add([c.v[i] * A([-1, 1, 1])], **f)[0])
    for q in c.q[q0:len(c.q)]: c.quad(*[mirror[i] for i in q[::-1]])
    V, Q = A(c.v), A(c.q); keys = sorted({k for f in c.f for k in f}); F = {k: A([f.get(k, 0.) for f in c.f]) for k in keys}; V = relax(V, Q, F); patch = (F['bulb'] == 0) & (F['arm'] == 0); lidded = F['pz'] > 0; base = np.where(lidded[:, None], np.stack([F['px'], F['py'], F['pz']], 1), V); F['s_line'] = np.where(patch, base[:, 2], F['s_line']); d = base - at(_c, F['s_line']); az = np.arctan2((d * unit(at(_X, F['s_line']))).sum(1), (d * unit(at(_F, F['s_line']))).sum(1)) - np.radians(13 * sstep(.55, .78, F['s_line'])); F['ax'], F['ay'] = np.sin(az), np.cos(az); u = np.unique(Q); m = -np.ones(len(V), int); m[u] = np.arange(len(u)); return V[u], m[Q], {k: x[u] for k, x in F.items()}
def relax(V, Q, F, rounds=14):
    """Evens the hand mesh without leaving its surface: neighbour average, then back along the gradient. Tips and wrist stay."""
    free = np.where(((F['palm'] > 0) & (F['arm_s'] > UL + FL - .024)) | ((F['digit'] > 0) & (F['ds'] < np.where(F['digit'] == 3, 1., .45))))[0]; E = np.unique(np.sort(np.concatenate([Q[:, [i, (i + 1) % 4]] for i in range(4)]), axis=1), axis=0); M = np.stack([HX, FWD, HZ], 1); sg = np.where(F['arm'] > 0, 1., -1.)[:, None]; flip = np.c_[sg, np.ones((len(V), 2))]
    L = (V * flip - WRI) @ M; f = limb
    for _ in range(rounds):
        S, n = np.zeros_like(L), np.zeros(len(L)); np.add.at(S, E[:, 0], L[E[:, 1]]); np.add.at(S, E[:, 1], L[E[:, 0]]); np.add.at(n, E.ravel(), 1); P = L[free] * .45 + .55 * S[free] / np.maximum(n[free], 1)[:, None]
        for _ in range(3): g = np.stack([f(P + e) - f(P - e) for e in np.eye(3) * 5e-4], 1) / 1e-3; P = P - g * (f(P) / np.maximum((g * g).sum(1), .2))[:, None]
        L[free] = P
    V = V.copy(); V[free] = ((L @ M.T + WRI) * flip)[free]; fil = np.where((F['arm'] != 0) & (F['digit'] == 0) & (F['arm_s'] < UL + FL + .010))[0]                 # shoulder: bulb and arm melted into one form, then the mesh evened on it
    root = surf(A(AZ), A(row(SH_ROW))); mir = np.where(F['arm'] != 0, sg[:, 0], np.where(V[:, 0] >= 0, 1., -1.)); flip = np.c_[mir, np.ones((len(V), 2))]; W = V * flip; plain = (F['bulb'] > 0) & (F.get('eye', np.zeros(len(V))) == 0) & (F.get('lip_side', np.zeros(len(V))) == 0); fil = np.union1d(fil, np.where(plain & (np.linalg.norm(W - root, axis=1) < .150))[0])
    T4 = A([[1, 1, 1], [1, -1, -1], [-1, 1, -1], [-1, -1, 1.]]) / math.sqrt(3); side = mir[fil]; grad = lambda P: sum(form(P + e * 1.5e-3, side)[:, None] * e for e in T4) * .75 / 1.5e-3; total = lambda X: np.stack([np.bincount(E.ravel(), X[E[:, ::-1]].reshape(-1, 3)[:, k], len(X)) for k in range(3)], 1); deg = np.bincount(E.ravel(), minlength=len(W)); 
    for turn in range(20):
        P = W[fil]; d = total(W)[fil] / np.maximum(deg[fil], 1)[:, None] - P; g = unit(grad(P)); P = P + .5 * (d - (g * (d * g).sum(1)[:, None] if turn > 3 else 0))      # slides along the form only: a plain average would gather the points in the hollow
        for _ in range(2): g = grad(P); P = P - g * (form(P, side) / np.maximum((g * g).sum(1), .2))[:, None]
        W[fil] = P
    V[fil] = (W * flip)[fil]
    return V

def quality(V, Q):
    from collections import Counter
    E = Counter(tuple(sorted((q[i], q[(i + 1) % 4]))) for q in Q for i in range(4)); val = Counter(); 
    for a, b in E: val[a] += 1; val[b] += 1
    P = V[Q]; e1 = unit(np.roll(P, -1, 1) - P); e0 = -np.roll(e1, 1, 1); an = np.degrees(np.arccos(np.clip((e0 * e1).sum(2), -1, 1))); d = np.linalg.norm(np.roll(P, -1, 1) - P, axis=2); D = Counter((q[i], q[(i + 1) % 4]) for q in Q for i in range(4))
    return dict(verts=len(V), quads=len(Q), valence=dict(sorted(Counter(val.values()).items())), regular=round(100 * sum(v == 4 for v in val.values()) / len(V), 1), border=sum(n == 1 for n in E.values()), nonmanifold=sum(n > 2 for n in E.values()), flipped=sum(n > 1 for n in D.values()), used=len(val), angle=(round(float(an.min()), 1), round(float(an.max()), 1)), aspect=round(float((d.max(1) / d.min(1)).max()), 1))
if __name__ == '__main__': V, Q, F = build(); print(quality(V, Q)); print('fields', list(F)); print('lid travel', {s: round(e.close, 2) for s, e in EYES.items()})
