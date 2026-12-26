"""MISO v4, everything that is not the continuous skin: eyes, lids, brows, tongue, bowl, broth, food, ladle and bean. Plain numpy.
A part is a dict: V points, P faces, C colour (linear RGB per point), W weights (bone -> share), and UV per point where a picture is needed."""
import os, sys, math
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'anim')]
import numpy as np
import form, rig
from form import A, unit, EYES, ER
from fields import sstep, rot, catmull, sellip, smin, smax
def lin(h): return A([((c / 12.92) if c <= .04045 else ((c + .055) / 1.055) ** 2.4) for c in (int(h[i:i + 2], 16) / 255 for i in (1, 3, 5))])
PAL = {k: lin(v) for k, v in dict(cream='#F3E6CB', red='#D93A1A', blush='#F0977A', ink='#2A1710', white='#FDF8EC', iris_dark='#4A200C', iris='#A9551A', iris_light='#E9A23B', pupil='#160B07', mouth='#6E1F1C', tongue='#E8705F', bean='#F2DDA8', bean_dark='#E2C07E', hilum='#5A3320', wood='#C98527', wood_dark='#8E4A1B', wood_light='#E6B257',
    tofu='#FBF6E6', tofu_edge='#F0E3C0', leek='#7DB93A', leek_in='#E9F2B8', wakame='#2F5B34', wakame_light='#6B9A45').items()}
def grid(nu, nv, f, close_u=True):
    """Net of nu x nv points; f gets the two shares as arrays."""
    u, v = np.meshgrid(np.arange(nu) / (nu if close_u else nu - 1), np.arange(nv) / (nv - 1), indexing='ij'); V = f(u.ravel(), v.ravel()); F = []
    for i in range(nu if close_u else nu - 1):
        for j in range(nv - 1): a, b = i * nv + j, ((i + 1) % nu) * nv + j; F.append((a, b, b + 1, a + 1))
    return V, F
def orient(V, F, c):
    """Faces look away from c."""
    P = A([V[list(f)[:3]] for f in F]); n = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); s = (n * (P.mean(1) - c)).sum(); return F if s > 0 else [tuple(f[::-1]) for f in F]
def part(V, F, C, W, UV=None, **k): n = len(V); C = np.broadcast_to(A(C, float), (n, 3)).copy(); W = {W: np.ones(n)} if isinstance(W, str) else W; return dict(V=np.asarray(V, float), P=[tuple(int(x) for x in f) for f in F], C=C, W=W, UV=UV, **k)
def join(ps):
    V, P, C, W, UV, o = [], [], [], {}, [], 0; n = sum(len(p['V']) for p in ps)
    for p in ps:
        V.append(p['V']); P += [tuple(x + o for x in f) for f in p['P']]; C.append(p['C']); UV.append(p['UV'] if p['UV'] is not None else np.zeros((len(p['V']), 2)))
        for b, w in p['W'].items(): W.setdefault(b, np.zeros(n))[o:o + len(w)] = w
        o += len(p['V'])
    N = np.concatenate([p.get('N', np.zeros((len(p['V']), 3))) for p in ps])                               # 0: whatever the form gives
    return dict(V=np.concatenate(V), P=P, C=np.concatenate(C), W=W, UV=np.concatenate(UV) if any(p['UV'] is not None for p in ps) else None, **(dict(N=N) if N.any() else {}))
def blob(n, f):
    """Round body from a cube of quads: f turns unit directions into points."""
    ids, D, Q = {}, [], []; g = np.tan(np.linspace(-1, 1, n + 1) * math.pi / 4)
    def pt(v):
        k = tuple(np.round(v, 6))
        if k not in ids: ids[k] = len(D); D.append(v)
        return ids[k]
    for ax in range(3):
        for sg in (1, -1):
            for i in range(n):
                for j in range(n):
                    q = []
                    for a, b in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)): v = np.zeros(3); v[ax] = sg; v[(ax + 1) % 3] = g[a]; v[(ax + 2) % 3] = g[b]; q.append(pt(v))
                    Q.append(tuple(q if sg > 0 else q[::-1]))
    return f(unit(A(D))), Q, unit(A(D))
# ------------------------------------------------------------------ eyes: a ball in its rest pose (the socket bone squashes it), iris and pupil as shells on it
def cap(e, r, a0, bone, col, n=40, k=10, off=(0, 0), hole=0.):
    """Round cap of half angle a0 on the ball; off: where its middle lies (degrees to the side, up)."""
    def f(u, v): t = np.radians(hole + (a0 - hole) * v); p = 2 * math.pi * u; return np.stack([np.sin(t) * np.cos(p), -np.cos(t), np.sin(t) * np.sin(p)], 1)
    D, F = grid(n, k, f); T = rot('Z', off[0]) @ rot('X', -off[1]); V = (D @ T.T * r) @ e.M.T + e.c; v = np.tile(np.arange(k) / (k - 1), n); C = col(D, v) if callable(col) else np.tile(col, (len(V), 1)); return part(V, orient(V, F, e.c), C, bone)
def iris_colour(D, v):
    down = sstep(-.15, .60, -D[:, 2] / math.sin(math.radians(52))); c = PAL['iris'] * (1 - down[:, None]) + PAL['iris_light'] * down[:, None]; edge = sstep(.74, 1., v)[:, None]; top = (1 - down)[:, None] * .45; c = c * (1 - top) + PAL['iris_dark'] * top; return c * (1 - edge) + PAL['iris_dark'] * edge
def eyes():
    out, gl = [], []
    for S, s in rig.SIDES: e = EYES[int(s)]; out += [cap(e, ER, 88, 'eye_' + S, PAL['white'], 40, 12), cap(e, ER * 1.007, 51, 'eye_' + S, iris_colour, 44, 12), cap(e, ER * 1.016, 35, 'pupil_' + S, PAL['pupil'], 36, 7)]; gl += [cap(e, ER * 1.030, 11.5, 'socket_' + S, PAL['white'], 20, 4, (-15, 21)), cap(e, ER * 1.030, 5.2, 'socket_' + S, PAL['white'], 14, 3, (15, -19))]
    return join(out), join(gl)
LID_IN, LID_OUT = 1.036, 1.092; LID_FACE = (14., 26.)             # degrees: closed lids are turned down by more than they are turned up
def lid(S, up):
    """Half shell round the ball. In rest its edge lies on the middle line of the ball; the upper one covers what is above, the lower one what is below."""
    s = 1 if S == 'L' else -1; e = EYES[s]; n, k = 33, 12; g = 1 if up else -1; prof = []                 # along the arc from corner to corner, across from the edge over the outside to the back
    for r, a in [(LID_IN, 150), (LID_IN, 60), (LID_IN, 8)] + [(LID_IN + (LID_OUT - LID_IN) * x, -2.2 * math.sin(math.pi * x) + 1.) for x in (.08, .3, .5, .7, .92)] + [(LID_OUT, a) for a in (3, 6.5, 8, 14, 24, 42, 64, 90, 120, 150)]: prof.append((r * ER, math.radians(a)))
    V, ink = [], []
    for i in range(n):
        t = math.pi * i / (n - 1); cx, sx = -math.cos(t), math.sin(t)                                      # corner on one side, edge in front, corner on the other
        for r, a in prof: V.append((cx * r, -sx * math.cos(a) * r, sx * math.sin(a) * r * g)); ink.append(1. if r > (LID_IN + 1e-4) * ER and math.degrees(a) < 7 else 0.)
    m = len(prof); F = [(i * m + j, (i + 1) * m + j, (i + 1) * m + j + 1, i * m + j + 1) for i in range(n - 1) for j in range(m - 1)]; V = A(V) @ e.M.T + e.c; ink = A(ink)[:, None]; col = PAL['red'] if s < 0 else PAL['cream']; C = col * (1 - ink * (.93 if up else .18)) + PAL['ink'] * ink * (.93 if up else .18)
    F = orient(V, F, e.c); D = unit((V - e.c) @ e.M); out = np.tile(np.arange(m) >= 8, n); w = np.where(out, .56 + .34 * sstep(.90, .45, -D[:, 1]), 0.)[:, None]; B = unit(A([0, -1., math.tan(math.radians(LID_FACE[up]))]))      # a closed lid takes the light like the skin round it, not like a ball laid on it
    return part(V, F, C, f'lid_{"up" if up else "lo"}_{S}', N=unit(D * (1 - w) + B * w) @ e.M.T * out[:, None])
def brow(S):
    s = 1 if S == 'L' else -1; b = rig.BONES['brow_' + S]; V, F, D = blob(6, lambda d: d * A([.0185, .0085, .0108])); return part(V @ b.R.T + b.p - b.R[:, 1] * .0012, F, PAL['red'] if s > 0 else PAL['cream'], 'brow_' + S)
def tongue():
    b = rig.BONES['tongue']
    def f(d): p = d * A([.0215, .0225, .0088]); p[:, 2] -= .0016 * np.exp(-(p[:, 0] / .005) ** 2) * (d[:, 2] > 0); return p
    V, F, D = blob(7, f); return part(V @ b.R.T + b.p, F, PAL['tongue'], 'tongue')
def face(): return join([lid(S, u) for S in 'LR' for u in (True, False)] + [brow('L'), brow('R'), tongue()])
# ------------------------------------------------------------------ bowl: turned from its section. V of the picture runs so that a drawn motif keeps its shape and only shrinks with the radius, as on a real pot
def bowl(n=112):
    S = A(form.SEC); m = len(S); V = np.zeros((n * m, 3)); a = 2 * math.pi * np.arange(n) / n - math.pi; F = []
    for i in range(n): V[i * m:(i + 1) * m] = np.c_[S[:, 0] * math.sin(a[i]), -S[:, 0] * math.cos(a[i]), S[:, 1]]
    wob = .0011 * np.sin(3 * np.repeat(a, m) + .6) * sstep(.20, .345, V[:, 2]) + .0008 * np.sin(2 * np.repeat(a, m)) * sstep(.10, .345, V[:, 2]); r = np.hypot(V[:, 0], V[:, 1]); V[:, :2] *= (1 + wob / np.maximum(r, .05))[:, None]      # thrown by hand: not a perfect circle
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(S, axis=0), axis=1) / np.maximum((S[1:, 0] + S[:-1, 0]) / 2, .045))]; UVv = s
    ids = np.arange(n * m).reshape(n, m); keep = np.ones(n * m, bool); first, last = ids[0, 0], ids[0, m - 1]
    for i in range(n):
        j = (i + 1) % n
        for k in range(m - 1):
            if k == 0: F.append((first, ids[j, 1], ids[i, 1]))
            elif k == m - 2: F.append((ids[i, k], ids[j, k], last))
            else: F.append((ids[i, k], ids[j, k], ids[j, k + 1], ids[i, k + 1]))
    return dict(V=V, P=[tuple(int(x) for x in f) for f in F], C=np.ones((n * m, 3)), W={'bowl': np.ones(n * m)}, UV=None, ring=(np.repeat(np.arange(n), m), np.tile(np.arange(m), n), n, UVv))
def bowl_v():
    """Range of the picture on the section: (start, end, table z -> v) with v = 0 at the foot ring and 1 at the lip."""
    S = A(form.SEC); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(S, axis=0), axis=1) / np.maximum((S[1:, 0] + S[:-1, 0]) / 2, .045))]; i0 = min(i for i, p in enumerate(form.SEC) if p[0] > .155 and p[1] > .02); i1 = max(range(len(S)), key=lambda i: S[i, 1]); return s, i0, i1
def broth():
    rings = np.r_[0, np.linspace(.07, .20, 4), np.linspace(.215, .3540, 15)]; n = 72; V = [(0, 0, form.BROTH)]; F = []
    for r in rings[1:]: V += [(r * math.sin(2 * math.pi * i / n), -r * math.cos(2 * math.pi * i / n), form.BROTH) for i in range(n)]
    id_ = lambda j, i: 0 if j == 0 else 1 + (j - 1) * n + i % n
    for i in range(n): F.append((0, id_(1, i), id_(1, i + 1)))
    for j in range(1, len(rings) - 1):
        for i in range(n): F.append((id_(j, i), id_(j + 1, i), id_(j + 1, i + 1), id_(j, i + 1)))
    V = A(V); return part(V, F, lin('#C98A3C'), 'broth')
# ------------------------------------------------------------------ what floats in it
def food():
    out = []; rng = np.random.default_rng(4)
    for i, (kind, a, r, own) in enumerate(rig.FLOATS):
        c = rig.BONES[f'float_{i}'].p; T = rot('Z', own)
        if kind == 'tofu':
            sz = A([.0300, .0265, .0215]) * (1 + .08 * rng.uniform(-1, 1, 3))
            def f(d): e = 5.5; q = np.abs(d) + 1e-9; k = (q ** e).sum(1) ** (-1 / e); p = d * k[:, None]; return p * sz * (1 + .010 * np.sin(p[:, [1]] * 7 + i) * np.cos(p[:, [0]] * 5))
            V, F, D = blob(9, f); edge = sstep(1.18, 1.5, np.abs(V / sz).clip(0, 1) @ np.ones(3) / 1.45)[:, None]; C = PAL['tofu'] * (1 - .35 * edge) + PAL['tofu_edge'] * .35 * edge; V = V @ (T @ rot('X', 5 * (-1) ** i)).T + c + A([0, 0, -.0080])
        elif kind == 'leek':
            R = .0225 + .004 * rng.random(); h = .0068; w = .0050; vs, fs, cs, o = [], [], [], 0
            for R_, w_, h_ in ((R, w, h), (R * .60, w * .72, h * .88), (R * .24, w * .60, h * .75)):
                def f(u, v, R_=R_, w_=w_, h_=h_): p = 2 * math.pi * u; t = 2 * math.pi * v; k = 1 + .05 * np.sin(2 * p + i) + .03 * np.sin(3 * p); x = np.sign(np.cos(t)) * np.abs(np.cos(t)) ** .7 * w_; z = np.sign(np.sin(t)) * np.abs(np.sin(t)) ** .7 * h_; return np.stack([(R_ * k + x) * np.sin(p), -(R_ * k + x) * np.cos(p), z], 1)
                V, F = grid(28, 11, f); F = [tuple(x) for x in F]; q = np.hypot(V[:, 0], V[:, 1]); g = sstep(R_ - w_ * .2, R_ + w_ * .9, q) * (.35 + .65 * (R_ > R * .9)); vs.append(V); fs += [tuple(x + o for x in q_) for q_ in F]; cs.append(PAL['leek_in'] * (1 - g[:, None]) + PAL['leek'] * g[:, None]); o += len(V)
            V = np.concatenate(vs); F = fs; C = np.concatenate(cs); V = V @ (T @ rot('X', 6 * math.sin(i))).T + c + A([0, 0, .0022]); F = fix_torus(V, F, c)
        else:
            def f(u, v): x = (u - .5) * .15; w = .024 * (1 - (2 * u - 1) ** 4) * (1 + .22 * np.sin(u * 19)) + .003; y = (v - .5) * 2 * w; return np.stack([x, y + .018 * np.sin(u * 5.4), .0065 * np.sin(u * 13) * np.cos(v * 4) + .0055 * np.sin(v * 9 + u * 6)], 1)
            Va, Fa = grid(34, 9, f, False); n = len(Va); V = np.concatenate([Va + [0, 0, .0013], Va - [0, 0, .0013]]); F = list(Fa) + [tuple(x + n for x in q[::-1]) for q in Fa]; rim = [i_ * 9 for i_ in range(34)] + [33 * 9 + j for j in range(1, 9)] + [i_ * 9 + 8 for i_ in range(32, -1, -1)] + [j for j in range(7, 0, -1)]
            F += [(rim[k], rim[(k + 1) % len(rim)], rim[(k + 1) % len(rim)] + n, rim[k] + n)[::-1] for k in range(len(rim))]; sh = sstep(-.004, .008, V[:, 2])[:, None]; C = PAL['wakame'] * (1 - .55 * sh) + PAL['wakame_light'] * .55 * sh; V = V @ T.T + c + A([0, 0, .0035])
            nrm = np.cross(V[F[0][1]] - V[F[0][0]], V[F[0][2]] - V[F[0][0]]); F = F if nrm[2] > 0 else [q[::-1] for q in F]
        out.append(part(V, F, C, f'float_{i}'))
    return join(out)
def fix_torus(V, F, c):
    """Turns the faces of rings outwards, ring by ring."""
    out = []; n = 28 * 10
    for k in range(0, len(F), n): f = F[k:k + n]; P = A([V[list(q)[:3]] for q in f]); vol = np.einsum('ij,ij->i', P[:, 0] - c, np.cross(P[:, 1] - c, P[:, 2] - c)).sum(); out += f if vol > 0 else [q[::-1] for q in f]
    return out
# ------------------------------------------------------------------ ladle and bean
def ladle_sdf(P):
    """The knuckle of the stalk runs into a short neck and opens into the cup: one piece, grown, nothing tied on."""
    q = (P - form.CUP) @ rot('Y', form.CUP_TILT); R, D = form.CUP_R, form.CUP_D; out = sellip(q, (0, 0, .004), (R + .0035, R * .95 + .0035, D + .0110), 2.15); inn = sellip(q, (0, 0, .010), (R - .0035, R * .95 - .0035, D + .0055), 2.15); d = smax(smax(out, -inn, .0045), q[:, 2] - .0060, .0060)
    t = form.TIP; C = [(*(t + A([0, 0, .030])), .0235), (*(t + A([0, 0, .006])), .0255), (*(t + A([.0010, -.0010, -.016])), .0238), (*(t + A([.0025, -.0030, -.034])), .0218), (*(t + A([.0060, -.0060, -.052])), .0205), (*(t + A([.0160, -.0090, -.070])), .0170)]
    from fields import tube
    n = tube(P, C, 8); return smax(smin(d, n, .024), -inn, .0045)
def ladle_points(h):
    """Points all over the surface of the ladle, neck and cup, about h apart: what the solver and the checks feel with."""
    lo, hi = form.TIP + A([-.045, -.125, -.125]), form.CUP + A([.115, .115, .030]); X = np.stack(np.meshgrid(*(np.arange(a, b, h) for a, b in zip(lo, hi)), indexing='ij'), -1).reshape(-1, 3); X = X[np.abs(ladle_sdf(X)) < h * .55]
    for _ in range(6): g = np.stack([ladle_sdf(X + e) - ladle_sdf(X - e) for e in np.eye(3) * 6e-4], 1) / 1.2e-3; X = X - g * (ladle_sdf(X) / np.maximum((g ** 2).sum(1), .3))[:, None]
    return X[np.abs(ladle_sdf(X)) < 5e-4]
def sip(n=40):
    """Soup in the ladle: a round surface that the bone `sip` widens as it rises."""
    V = [(0, 0, 0)] + [(r * (form.CUP_R - .0035) * math.sin(2 * math.pi * i / n), -r * (form.CUP_R * .95 - .0035) * math.cos(2 * math.pi * i / n), 0) for r in (.35, .7, .9, 1.) for i in range(n)]; F = [(0, 1 + i, 1 + (i + 1) % n) for i in range(n)] + [(1 + j * n + i, 1 + (j + 1) * n + i, 1 + (j + 1) * n + (i + 1) % n, 1 + j * n + (i + 1) % n) for j in range(3) for i in range(n)]; return part(A(V) + form.CUP, F, lin('#C98A3C'), 'sip')
def bean():
    def f(d): p = d * form.BEAN_R; p[:, 1] += .0045 * np.exp(-(p[:, 0] / .020) ** 2) * (d[:, 1] < -.2) * np.abs(d[:, 1]); return p                      # a light dent where it hung in the pod
    V, F, D = blob(28, f); h = np.hypot(V[:, 0] / .0150, (V[:, 2] - .009) / .0062); front = D[:, 1] < 0; ink = np.where(front, 1 - sstep(.75, 1.10, h), 0.)[:, None]; line = np.where(front, np.exp(-((h - 1.25) / .22) ** 2) * .5, 0.)[:, None]; sh = (.5 + .5 * np.sin(D[:, [0]] * 3 + D[:, [2]] * 2)) * .30
    C = PAL['bean'] * (1 - sh) + PAL['bean_dark'] * sh; C = C * (1 - line) + PAL['bean_dark'] * line; C = C * (1 - ink) + PAL['hilum'] * ink; return part(V + form.BEAN, F, C, 'bean')
