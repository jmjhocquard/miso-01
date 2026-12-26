"""The pictures of the eight bowls: R first drawing colour, G second colour (gold, slip, accent), B relief. python bowls.py [id ...]
The sheet is the outside of the bowl unrolled without distortion: x runs once round (2 pi), y from the foot (0) to the lip (Q), both in units of the local radius. A motif drawn round here is round on the pot.
All drawings are original. They look at old Japanese ways of filling a surface (waves, hemp leaf, checks, stripes, mending with gold) and at what is in the soup."""
import os, sys, math, json
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__))]
import numpy as np
import parts, form
from fields import sstep, catmull
A = np.array; TAU = 2 * math.pi; ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); OUT = os.path.join(ROOT, 'textures', 'bowls')
s_, i0, i1 = parts.bowl_v(); Q = float(s_[i1] - s_[i0]); W = 4096; Hh = int(round(W * Q / TAU / 16) * 16); PX = TAU / W
def sheet(): return np.meshgrid((np.arange(W) + .5) * PX, (np.arange(Hh) + .5) / Hh * Q)                 # x, y; row 0 at the foot
z_of = lambda y: np.interp(y, s_[i0:i1 + 1] - s_[i0], A(form.SEC)[i0:i1 + 1, 1])
def value(X, Y, n, seed):
    """Smooth noise that closes round the pot: n cells round."""
    r = np.random.default_rng(seed); m = max(2, int(math.ceil(n * Q / TAU)) + 2); G = r.random((m, n)); u, v = X / TAU * n, Y / TAU * n; i, j = np.floor(u).astype(int), np.floor(v).astype(int); a, b = u - i, v - j; a, b = a * a * (3 - 2 * a), b * b * (3 - 2 * b); g = lambda p, q: G[np.clip(q, 0, m - 1), p % n]; return (g(i, j) * (1 - a) + g(i + 1, j) * a) * (1 - b) + (g(i, j + 1) * (1 - a) + g(i + 1, j + 1) * a) * b
def fbm(X, Y, n, seed, o=3): return sum(value(X, Y, n * 2 ** k, seed + k) * .5 ** k for k in range(o)) / sum(.5 ** k for k in range(o))
cover = lambda d, soft=1.2: np.clip(.5 - d / (PX * soft), 0, 1)                                         # share of a pixel inside d < 0
wrap = lambda x: (x + math.pi) % TAU - math.pi
def brush(c, X, Y, seed, dry=.22): return c * (1 - dry * sstep(.45, .8, fbm(X, Y, 90, seed)))             # colour lies thicker and thinner
def seal(X, Y, k):
    """The stamp all bowls share, at the back near the foot: his bath from above, the bean in it, and eight dots of which the number of the edition is filled."""
    x, y = wrap(X), Y - .20; r = np.hypot(x, y); a = np.arctan2(x, y); d = np.abs(r - .052) - .0058; bean = np.hypot(x * math.cos(.5) + (y) * math.sin(.5), (-(x) * math.sin(.5) + y * math.cos(.5)) * 1.45) - .021; out = np.minimum(d, bean)
    for i in range(8): t = TAU * i / 8; e = np.hypot(x - .084 * math.sin(t), y - .084 * math.cos(t)); out = np.minimum(out, e - .0085 if i < k else np.abs(e - .0062) - .0018)
    return cover(out), r < .108
def cells(X, Y, n, seed):
    """Net of irregular cells that closes round the pot: distance to the nearest wall between two cells."""
    r = np.random.default_rng(seed); m = int(math.ceil(n * Q / TAU)) + 3; J = r.random((m, n, 2)); w = TAU / n; i, j = np.floor(X / w).astype(int), np.floor(Y / w).astype(int) + 1; f1, f2 = np.full(X.shape, 9.), np.full(X.shape, 9.)
    for a in (-1, 0, 1):
        for b in (-1, 0, 1): q = J[np.clip(j + b, 0, m - 1), (i + a) % n]; d = np.hypot(X - (i + a + .1 + .8 * q[..., 0]) * w, Y - (j + b - 1 + .1 + .8 * q[..., 1]) * w); f2 = np.minimum(np.maximum(d, f1), f2); f1 = np.minimum(f1, d)
    return (f2 - f1) / 2
def stroke(X, Y, pts, warp=None):
    """Distance to a brush stroke through (x, y, half width), round the pot."""
    c = catmull([(*p, 0) for p in pts], 8)[:, :3]; x0, x1 = c[:, 0].min() - .2, c[:, 0].max() + .2; best = np.full(X.shape, 9., np.float32); mid = (x0 + x1) / 2; Xw = wrap(X - mid) + mid; box = (Xw > x0) & (Xw < x1) & (Y > c[:, 1].min() - .2) & (Y < c[:, 1].max() + .2); px, py = Xw[box], Y[box]; b = np.full(px.shape, 9.)
    for p, q in zip(c[:-1], c[1:]): e = q[:2] - p[:2]; t = np.clip(((px - p[0]) * e[0] + (py - p[1]) * e[1]) / max(e @ e, 1e-12), 0, 1); b = np.minimum(b, np.hypot(px - p[0] - t * e[0], py - p[1] - t * e[1]) - (p[2] + (q[2] - p[2]) * t))
    best[box] = b; return best
def ripple():
    X, Y = sheet(); X0 = X + .010 * (fbm(X, Y, 14, 3) - .5); Y0 = Y + .010 * (fbm(X, Y, 14, 9) - .5); n = 13; R = TAU / n; rowh = R * .40; best = np.zeros(X.shape); done = np.zeros(X.shape, bool); gold = np.zeros(X.shape)
    top = .62 + .17 * np.sin(X + .9) + .06 * np.sin(3 * X + 1.)                                          # the water stands higher on one side, as in a carried bowl
    for j in range(int(Q / rowh) + 3, -3, -1) if False else range(-2, int(Q / rowh) + 3):               # rows from the foot up: a lower scale lies over the one behind
        cy = j * rowh - .06; off = (j % 2) * R / 2; k = np.round((X0 - off) / R); cx = k * R + off; r = np.hypot(X0 - cx, Y0 - cy); inside = (r < R * .5) & ~done; q = r / (R * .5); a = np.zeros(X.shape)
        for c, w in ((.975, .040), (.76, .034), (.56, .034), (.37, .034)): a = np.maximum(a, cover((np.abs(q - c) - w) * R * .5))
        bean = np.hypot((X0 - cx) / 1.35, Y0 - cy - R * .045) - R * .044; a = np.maximum(a, cover(bean)); live = cy < np.interp(0, [0], [0]) + (1.03 + .15 * np.sin(cx + .9) + .05 * np.sin(3 * cx + 1.)); a = np.where(live, a, 0); lone = (~live) & (cy < (1.24 + .15 * np.sin(cx + .9))) & (np.sin(cx * 91 + j * 7) > .55); a = np.where(lone, cover(bean), a); gold = np.where(inside & live & (np.sin(cx * 57.3 + j * 13.1) > .86), np.maximum(gold, cover(bean)), gold); best = np.where(inside, a, best); done |= inside & live
    line = np.maximum(cover(np.abs(Y0 - Q * .945) - .0065), cover(np.abs(Y0 - Q * .905) - .0025)); return np.maximum(brush(best, X, Y, 5), line) * (1 - gold), gold, np.zeros(X.shape)
def barrel():
    X, Y = sheet(); r = np.random.default_rng(7); n = 22; w = r.uniform(.75, 1.25, n); e = np.r_[0, np.cumsum(w)] / w.sum() * TAU; gap = np.full(X.shape, 9.); tone = np.zeros(X.shape)
    for i in range(n): x = np.abs(wrap(X - e[i])); gap = np.minimum(gap, x); tone += ((X >= e[i]) & (X < e[i + 1])) * r.random()
    grain = fbm(X * 1., Y * .10, 160, 2); rel = .55 + .10 * tone - .55 * np.exp(-(gap / .011) ** 2) + .10 * (grain - .5); ink = .85 * np.exp(-(gap / .0075) ** 2) + .30 * sstep(.62, .85, grain) * (tone > .5); sec = np.zeros(X.shape)
    for y0, h in ((Q * .20, .044), (Q * .285, .044), (Q * .74, .040)):                                  # hoops of twisted rope
        t = (Y - y0) / h; on = np.abs(t) < 1; tw = np.sin((X * 46 + t * 1.5)); prof = np.sqrt(np.clip(1 - t * t, 0, 1)); rel = np.where(on, .62 + .38 * prof * (.72 + .28 * np.abs(tw)), rel); sec = np.where(on, cover((np.abs(t) - 1) * h) * (.72 + .28 * np.abs(tw)), sec); ink = np.where(on, .70 * (np.abs(tw) < .22) * prof, ink)
    return np.clip(ink, 0, 1), sec * (1 - ink * .7), rel
def pod():
    X, Y = sheet(); Xw = X + .006 * (fbm(X, Y, 40, 1) - .5); d1, d2 = np.full(X.shape, 9.), np.full(X.shape, 9.); r = np.random.default_rng(11); vein = np.full(X.shape, 9.)
    def one_pod(x, y, a, L):                                                                             # three swellings on a bent line, a tip and a calyx
        nonlocal d1, d2, vein
        P = lambda t: (x + L * (t * math.sin(a) + .16 * math.sin(math.pi * t) * math.cos(a)), y - L * (t * math.cos(a) - .16 * math.sin(math.pi * t) * math.sin(a))); body = [(*P(-.02), L * .05), (*P(.10), L * .12), (*P(.24), L * .175), (*P(.37), L * .140), (*P(.50), L * .180), (*P(.63), L * .140), (*P(.76), L * .160), (*P(.90), L * .08), (*P(1.04), L * .018)]; b = stroke(Xw, Y, body); d2 = np.minimum(d2, b); d1 = np.minimum(d1, np.abs(b) - .0042 - .0026 * np.sin(X * 60))
        for t in (.24, .50, .76): q = P(t); vein = np.minimum(vein, np.abs(np.hypot(wrap(X - q[0]), Y - q[1]) - L * .085) - .0032)
        d1 = np.minimum(d1, stroke(Xw, Y, [(*P(-.02), .006), (*P(-.12), .010), (*P(-.24), .006)]))
    def leaf(x, y, a, L, fill):
        nonlocal d1, d2, vein
        P = lambda t, s=0: (x + L * (t * math.sin(a) + s * math.cos(a)), y + L * (t * math.cos(a) - s * math.sin(a))); b = stroke(Xw, Y, [(*P(0), .003), (*P(.22), L * .17), (*P(.45), L * .23), (*P(.70), L * .15), (*P(1.), .003)]); 
        if fill: d1 = np.minimum(d1, b); vein = np.minimum(vein, 9.)
        else: d1 = np.minimum(d1, np.abs(b) - .0040); d2 = np.minimum(d2, b)
        v = stroke(Xw, Y, [(*P(.04), .003), (*P(.5), .0022), (*P(.95), .001)]); cut.append(v) if fill else None; vein = vein if fill else np.minimum(vein, v)
    cut = []; top = Q * .97
    # five hanging branches, no two alike: (where, length of the twig, sway, pods (along the twig, lean, length), leaves (along the twig, lean, length, filled))
    for x, L, sw, pods, leaves in ((.05, .92, .20, ((.55, .10, .52), (.30, -.65, .36)), ((.16, 1.75, .30, True), (.75, -2.0, .26, False), (.98, 2.8, .18, True))),
                                   (1.35, .42, -.10, ((.85, -.20, .42),), ((.45, -1.5, .30, False), (.70, 1.9, .26, True))),
                                   (3.22, .74, -.22, ((.40, .55, .46), (.80, -.12, .50)), ((.12, -1.9, .26, True), (.60, -2.3, .24, True))),
                                   (4.45, 1.10, .26, ((.34, .30, .40), (.66, -.40, .54), (.95, .25, .38)), ((.12, 1.6, .33, False), (.48, 2.2, .24, True), (.80, -2.1, .22, True))),
                                   (5.55, .36, .14, ((.90, .22, .50),), ((.40, 1.8, .26, True), (.80, -1.6, .30, False)))):
        T = lambda t: (x + sw * math.sin(t * 2.0), top + .04 - L * t); d1 = np.minimum(d1, stroke(Xw, Y, [(*T(0), .0105), (*T(.33), .0090), (*T(.66), .0075), (*T(1.), .0045)]))
        for t, a, l in pods: one_pod(*T(t), a, l)
        for t, a, l, f in leaves: leaf(*T(t), a, l, f)
    for a, y in ((.75, .16), (.85, .34), (1.9, .30), (2.15, .46), (2.3, .22), (2.45, .62), (3.75, .24), (3.9, .52), (5.1, .24), (5.3, .40), (6.0, .16)): d1 = np.minimum(d1, np.hypot(wrap(X - a) / 1.3, Y - y * Q) - .019)
    ink = np.maximum(cover(d1), cover(vein)); 
    for v in cut: ink = ink * (1 - .85 * cover(v))
    return brush(ink, X, Y, 8, .45), cover(d2) * .55 * (1 - ink), np.zeros(X.shape)
def koji():
    X, Y = sheet(); n = 12; a = TAU / n; h = a * math.sqrt(3) / 2; d = np.full(X.shape, 9.); P = np.stack([X, Y], -1)
    j = np.floor(Y / h); u = X - (j % 2) * a / 2; i = np.floor(u / a); fx, fy = u - i * a, Y - j * h; up = (fy < math.sqrt(3) * np.minimum(fx, a - fx)); down = ~up                       # triangles of the lattice; each is split from its middle, which gives the hemp leaf
    lx = np.where(up, fx, np.where(fx < a / 2, fx, fx - a)); ly = np.where(up, fy, h - fy); vx = [(0., 0.), (a, 0.), (a / 2, h)] ; vd = [(-a / 2, 0.), (a / 2, 0.), (0., h)]
    for k in range(3):
        ax, ay = np.where(up, vx[k][0], vd[k][0]), vx[k][1]; bx, by = np.where(up, vx[(k + 1) % 3][0], vd[(k + 1) % 3][0]), vx[(k + 1) % 3][1]; cx, cy = np.where(up, a / 2, 0.), h / 3
        for (px, py, qx, qy) in ((ax, ay, bx, by), (ax, ay, cx, cy)): ex, ey = qx - px, qy - py; t = np.clip(((lx - px) * ex + (ly - py) * ey) / (ex * ex + ey * ey), 0, 1); d = np.minimum(d, np.hypot(lx - px - t * ex, ly - py - t * ey))
    m = fbm(X, Y, 9, 21); level = Y / Q + .30 * (m - .5); keep = sstep(.86, .52, level); w = .0062 * keep; ink = np.where(keep > .02, cover(d - w), 0) * sstep(.0, .12, keep)
    r = np.random.default_rng(3); dots = np.zeros(X.shape); red = np.zeros(X.shape)
    for _ in range(560):
        x, y = r.uniform(0, TAU), r.uniform(.24, .97) * Q; lv = y / Q; p = sstep(.48, .74, lv) * (1 - .55 * sstep(.80, .98, lv))
        if r.random() > p: continue
        s = r.uniform(.0055, .019) * (1.25 - .7 * lv); R = 3 * s; X_ = wrap(X - x); box = (np.abs(X_) < R) & (np.abs(Y - y) < R); e = np.hypot(X_[box], Y[box] - y); c = cover(e - s); 
        if s > .0125 and r.random() < .5: c = np.maximum(cover(np.abs(e - s) - .0030), cover(e - s * .35))
        (red if r.random() < .07 else dots)[box] = np.maximum((dots if True else red)[box], c)
    return np.maximum(brush(ink, X, Y, 4, .15), dots) * (1 - red), red, np.zeros(X.shape)
def tofu():
    X, Y = sheet(); n = 18; a = TAU / n; i, j = np.floor(X / a), np.floor((Y - .06) / a); fx, fy = (X / a - i - .5) * a, ((Y - .06) / a - j - .5) * a; odd = (i + j) % 2 == 0; box = np.maximum(np.abs(fx), np.abs(fy)) - a * .5; q = np.maximum(np.abs(fx), np.abs(fy)); rr = np.hypot(np.maximum(np.abs(fx) - a * .40, 0), np.maximum(np.abs(fy) - a * .40, 0)) - a * .085; live = (j >= 1) & (j < 4); rel = np.where(odd & live, sstep(.010, -.012, rr), 0.); shift = (np.sin(i * 12.9 + j * 78.2) * .5 + .5)
    ink = np.where(odd & live & (shift > .80), cover(np.maximum(np.abs(fx), np.abs(fy)) - a * .30) * .85, 0.); line = cover(np.abs(Y - .035) - .0040) * .8; return np.maximum(brush(ink, X, Y, 3, .3), line), np.zeros(X.shape), rel
def kabocha():
    X, Y = sheet(); n = 14; t = X * n / TAU + .10 * np.sin(Y * 2.5); f = t - np.floor(t) - .5; rib = np.sqrt(np.clip(1 - (2 * f) ** 2 * .96, 0, 1)); fade = sstep(Q, Q * .80, Y); rel = 1 - (1 - rib) * fade; d = np.full(X.shape, 9.)
    for k, (o, rows, sz) in enumerate(((0., 9, .0135), (.20, 8, .0085), (-.20, 8, .0085))):
        yy = (Y / Q - .10 - .04 * k) * rows / .74; j = np.round(yy); on = (j >= 0) & (j < rows); w = TAU / n; size = sz * (1.15 - .55 * j / rows); d = np.where(on, np.minimum(d, np.hypot((f - o) * w, (yy - j) * Q * .74 / rows) - size), d)
    top = cover(Q * .93 + .018 * np.sin(X * 14 - math.pi / 2) - Y); return cover(d) * (1 - top) * .95, brush(top, X, Y, 6, .15), rel
def dashi():
    X, Y = sheet(); n = 40; w = TAU / n; X0 = X + .012 * (fbm(X, Y * .5, 18, 5) - .5); i = np.floor(X0 / w); f = (X0 / w - i - .5) * w; kind = i.astype(int) % 5; wid = np.choose(kind, [.022, .0085, .022, .0085, 0.]) * (1 + .22 * np.sin(Y * 9 + i)); y0, y1 = .05, Q * .93; end = np.maximum(y0 - Y, Y - y1); d = np.where(kind < 4, np.hypot(np.maximum(np.abs(f), 0), np.maximum(end + wid, 0)) - wid, 9.)
    ink = np.where((kind == 0) | (kind == 2), cover(d), 0); sec = np.where((kind == 1) | (kind == 3), cover(d), 0); fish = np.zeros(X.shape); eye = np.zeros(X.shape)                    # the fish swim up and down in the free stripe
    for k in range(4, n, 5):
        up = 1 if (k // 5) % 2 else -1; y = Q * (.36 + .27 * ((k * .37) % 1)); x = wrap(X - (k + .5) * w); v = (Y - y) * up; bend = .012 * np.sin(v * 16); x = x - bend; L = .165; b = np.abs(x) - .046 * np.sqrt(np.clip(1 - ((v - .02) / L) ** 2, 0, 1)) * np.where(v > .02, 1, .92); body = np.maximum(b, np.abs(v - .02) - L); tail = np.maximum(np.abs(x) - (.012 + (-v - L * .80) * .75), np.abs(v + L * 1.05) - .042); tail = np.maximum(tail, -v - L * 1.05 - .042 + np.abs(x) * -.5 + .012); c = np.maximum(cover(body), cover(tail)); cut = cover(np.abs(x) - .0030 - 9 * (np.abs(v + .01) > L * .72)); fish = np.maximum(fish, c); eye = np.maximum(eye, cover(np.hypot(np.abs(x) - .0, v - .118) - .0095)); gill = cover(np.abs(np.hypot(x, v - .125) - .055) - .0030) * (v < .11) * c; eye = np.maximum(eye, np.maximum(gill, 0))
    ink = np.maximum(ink, 0); sec = np.maximum(sec, fish * (1 - eye)); return brush(ink, X, Y, 6, .5), brush(sec, X, Y, 9, .40), np.zeros(X.shape)
def mended():
    X, Y = sheet(); r = np.random.default_rng(19); ripple_ink, _, _ = ripple(); gold = np.full(X.shape, 9.); wob = lambda x, y, k: (x + .035 * math.sin(k * 2.1 + y * 9), y)
    def seam(pts, w): nonlocal gold; q = []; [q.append((p[0] + r.normal(0, .016), p[1] + r.normal(0, .010), w * r.uniform(.7, 1.35))) for p in pts]; gold = np.minimum(gold, stroke(X, Y, q))
    c = (4.05, .50 * Q); shard = [(c[0] - .02, Q * 1.02), (c[0] + .52, Q * 1.02), (c[0] + .46, Q * .70), (c[0] + .30, Q * .44), (c[0] - .06, Q * .34), (c[0] - .22, Q * .62)]
    inside = np.zeros(X.shape, bool); n = len(shard); Xw = wrap(X - c[0]) + c[0]
    for i in range(n): a, b = shard[i], shard[i - 1]; hit = ((a[1] > Y) != (b[1] > Y)) & (Xw < (b[0] - a[0]) * (Y - a[1]) / (b[1] - a[1] + 1e-12) + a[0]); inside ^= hit
    dense = lambda a, b, m=5: [(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t) for t in np.linspace(0, 1, m)]
    st = np.random.get_state(); 
    for i in range(1, n): gold = np.minimum(gold, stroke(X, Y, [(x, y, .0095 + .0035 * math.sin(i * 3 + k * 1.7)) for k, (x, y) in enumerate(dense(shard[i], shard[(i + 1) % n]))]))
    seam(dense(shard[3], (c[0] + .75, Q * .20)) + dense((c[0] + .75, Q * .20), (c[0] + 1.35, -.05))[1:], .0085); seam(dense(shard[4], (c[0] - .42, Q * .12)) + [(c[0] - .62, -.05)], .0085); seam(dense(shard[5], (c[0] - .85, Q * .72)) + dense((c[0] - .85, Q * .72), (c[0] - 1.40, Q * 1.05))[1:], .0080); seam(dense((c[0] - .85, Q * .72), (c[0] - 1.25, Q * .30)), .0060); seam(dense(shard[2], (c[0] + 1.05, Q * .82)) + dense((c[0] + 1.05, Q * .82), (c[0] + 1.35, Q * 1.05))[1:], .0075); seam(dense((c[0] + 1.05, Q * .82), (c[0] + 1.75, Q * .55)), .0055)
    g = cover(gold); u, v = X + .03 * (fbm(X, Y, 30, 40, 2) - .5), Y + .03 * (fbm(X, Y, 30, 50, 2) - .5); big = cells(u, v, 34, 5); small = cells(u, v, 74, 8); crack = np.maximum(cover(big - .0011) * .34, cover(small - .0007) * .20 * sstep(.45, .62, fbm(X, Y, 6, 3))) * (1 - inside); return np.where(inside, .10 + .90 * (1 - ripple_ink), crack) * (1 - g), g, np.clip(sstep(.018, -.004, gold), 0, 1)
DRAW = dict(ripple=ripple, barrel=barrel, pod=pod, koji=koji, tofu=tofu, kabocha=kabocha, dashi=dashi, mended=mended)
def save(path, a):
    """Eight bit PNG without any library. a: rows from the foot up, as in a picture whose v runs up."""
    import zlib, struct
    b = (np.clip(a[::-1], 0, 1) * 255 + .5).astype(np.uint8); h, w = b.shape[:2]; raw = np.c_[np.zeros((h, 1), np.uint8), b.reshape(h, -1)].tobytes(); ch = lambda t, d: struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d)); open(path, 'wb').write(b'\x89PNG\r\n\x1a\n' + ch(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 2, 0, 0, 0)) + ch(b'IDAT', zlib.compress(raw, 6)) + ch(b'IEND', b''))
if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True); eds = json.load(open(os.path.join(ROOT, 'data', 'editions.json'), encoding='utf8')); X, Y = sheet(); print('sheet', W, Hh, 'Q', round(Q, 3))
    for k, e in enumerate(eds, 1):
        if len(sys.argv) > 1 and e['id'] not in sys.argv[1:]: continue
        r, g, b = DRAW[e['id']](); s, clear = seal(X, Y, k); free = 1 - sstep(.118, .100, np.hypot(wrap(X), Y - .20)); r = r * free; g = g * free; mark = e['id'] in ('barrel', 'tofu', 'kabocha'); b = b * free + (1 - free) * (.5 if mark else 0); r = np.maximum(r, s * (.9)); save(os.path.join(OUT, e['id'] + '.png'), np.stack([r, g, b], -1)); print(e['id'], 'done')
