"""Stage 2 of the checks (plain Python + NumPy, no scene): every vertex, every loop frame, every pose, both exact fields.
usage: ./run.sh check   (= miso_dump.py, then this)      exits 1 if any threshold is missed
Depths are toy heights x 1000 (1 unit = 0.18 mm on the 18 cm toy); negative = overlap."""
import sys, os, time
os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')      # one thread per worker: the pool is the parallelism
import numpy as np
from multiprocessing import Pool
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.dont_write_bytecode = True
import miso_geo as G
Z = {}
SG = {'L': np.array([1.0, 1, 1]), 'R': np.array([-1.0, 1, 1])}
LIFT, LAND = 66, 76
IMPACTS = {35, 36, 37, 38, 39, 40, 76, 77, 78, 79, 80}          # bonk, startle and landing are meant to be sudden

TOSS = [(37, 46), (64, 79)]                                    # the startle and the jump throw the bean
HOOP = 15                                                     # how far the hoop stands out of its groove in the sculpt, x1000 H
OPENING = 8                                                   # shoulder cup, x1000 H

# pair: (limit, why). -8 is v1.0's limit and stays the ceiling for every pair; most pairs are now held much tighter.
LIMIT = {
    'pod > skull': -2, 'ladle > skull': -2, 'ladle joint > skull': -2, 'pod > ladle': -1, 'pod > arm': -1, 'pod > hand': -1, 'pod > torso': -1,
    'arm > torso': -2, 'shoulder ball > its socket': -12, 'arm > arm': -1, 'shoe > shoe': -1, 'upper lid > lower lid': -1, 'eye > lids': 0, 'lids > socket': 0, 'hand > torso': -1, 'hoop > hand': -1, 'hoop > arm': -1, 'arm > head': -8, 'body > head': -8, 'hand > shoe': -1, 'shoe > belly': -2,
    'bean > bowl wall': -.5, 'bean > ladle joint': -1, 'stalk hidden in joint': 0, 'stalk > ladle bowl': -1, 'sole > floor': -.5, 'pod > head shell': -2}


SKINNED = ('MISO_Body', 'MISO_Head', 'MISO_Arm.L', 'MISO_Arm.R', 'MISO_Pod.L', 'MISO_Pod.R', 'MISO_Barrel_Hoop')       # parts that bend
STRETCH = 2.0                                                 # longest edge of a bending part against its rest length; body and hoop: after the body's own squash and stretch
SHRINK = .25                                                  # shortest edge against its rest length
TAKEOFF = {63, 64}                                            # the crouch turns into the jump
HOP = 6                                                       # way out and straight back within one frame, x1000 H
JERK = {'bowl': 22}                                           # change of a joint's turn from one frame to the next, degrees; 15 for all others


def sst(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def app(a, p):
    return p @ a[:3, :3].T + a[:3, 3]


def init(path):
    z = np.load(path)
    Z['path'] = path
    for k in z.files:
        if k.startswith('T:') and k[2:] not in SKINNED:
            continue
        Z[k] = z[k]
    Z['ix'] = {n: i for i, n in enumerate(Z['bones'].tolist())}


def posed(name, M, idx=None):
    V, W = Z['V:' + name], Z['W:' + name]
    if idx is not None:
        V, W = V[idx], W[idx]
    use = np.nonzero(W.max(0) > 0)[0]
    out = np.zeros(V.shape)
    for b in use:
        out += (V @ M[b, :3, :3].T + M[b, :3, 3]) * W[:, b][:, None]
    return out


def print_radius(V, T, m, where, c=.0075):
    """Tightest radius of a printed edge (zero line of m) on a mesh, inside a region. Returns (radius, position)."""
    cut = T[(m[T] > 0).any(1) & (m[T] <= 0).any(1) & where(V[T].mean(1))]
    P, adj = {}, {}
    for t in cut:
        e = []
        for i in range(3):
            a, b = sorted((int(t[i]), int(t[(i + 1) % 3])))
            if (m[a] > 0) != (m[b] > 0):
                k = m[a] / (m[a] - m[b])
                P[a, b] = V[a] * (1 - k) + V[b] * k
                e.append((a, b))
        adj.setdefault(e[0], []).append(e[1])
        adj.setdefault(e[1], []).append(e[0])
    seen, best = set(), (9.0, None, 0.0)
    for k0 in adj:
        if k0 in seen:
            continue
        L = [k0]
        seen.add(k0)
        for _ in range(2):
            while (n := next((x for x in adj[L[-1]] if x not in seen), None)) is not None:
                L.append(n)
                seen.add(n)
            L.reverse()
        q = np.array([P[k] for k in L])
        d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))])
        if d[-1] < 4 * c:
            continue
        s = np.arange(0, d[-1], c / 5)
        r = np.stack([np.convolve(np.pad(np.interp(s, d, q[:, i]), 2, mode='reflect', reflect_type='odd'), np.ones(5) / 5, 'valid') for i in range(3)], 1)
        a, b = r[5:-5] - r[:-10], r[10:] - r[5:-5]
        an = np.arccos(np.clip(np.sum(a * b, 1) / np.linalg.norm(a, axis=1) / np.linalg.norm(b, axis=1), -1, 1))
        i = int(an.argmax())
        best = min(best, (c / max(an[i], 1e-6), r[i + 5].round(3).tolist(), 0), key=lambda x: x[0])
    return best[:2]


def rear_edge(V, T, m):
    """Tightest bend of the orange edge round the crest and down the back: over wide bends and over short steps. The round end of the drip lies lower."""
    region = lambda c: (c[:, 2] > .64) & (c[:, 1] > -.05) & (np.linalg.norm(c - G.KNUCKLE, axis=1) > .09)
    return min(print_radius(V, T, m, region, c) for c in (.0075, .003))


def joint_links():
    links = [('head', 'chest'), ('chest', 'body'), ('crest_1', 'head'), ('crest_2', 'crest_1'), ('crest_3', 'crest_2'), ('crest_4', 'crest_3'), ('bowl', 'crest_4')]
    for s in 'LR':
        links += [(f'arm.{s}', 'chest'), (f'mitt.{s}', f'arm.{s}'), (f'pod_1.{s}', 'head'), (f'pod_2.{s}', f'pod_1.{s}'), (f'pod_3.{s}', f'pod_2.{s}')]
    return links


def joint_jerk(L, ix):
    """Change of every joint's turn from one frame to the next, outside the impacts: [(share of its limit, joint, frame, degrees)].
    A flick out and back within a frame or two reverses the turn, however large its neighbours are."""
    U = L[:144, :, :3, :3] / np.linalg.norm(L[:144, :, :3, :3], axis=2, keepdims=True)
    out = []
    for c, p in joint_links() + [(f'fore.{s}', f'arm.{s}') for s in 'LR']:
        rel = np.einsum('nji,njk->nik', U[:, ix[p]], U[:, ix[c]])
        d = np.einsum('nij,nkj->nik', np.roll(rel, -1, 0), rel)
        v = np.stack([d[:, 2, 1] - d[:, 1, 2], d[:, 0, 2] - d[:, 2, 0], d[:, 1, 0] - d[:, 0, 1]], 1)
        v *= (rot_step(rel, np.roll(rel, -1, 0)) / (np.linalg.norm(v, axis=1) + 1e-12))[:, None]
        w = np.linalg.norm(np.roll(v, -1, 0) - v, axis=1)
        out += [(float(w[i]) / JERK.get(c, 15), c, i + 2, round(float(w[i]), 1)) for i in range(144) if i + 1 not in IMPACTS and i + 2 not in IMPACTS]
    return out


def hops(L, ix):
    """How far a part goes out and straight back from one frame to the next, outside the impacts and the take-off: [(x1000 H, part, frame)].
    Turns are measured by joint_jerk; this one sees a part that is shifted without turning. All other parts are held to these by their pivots."""
    out = []
    for b, p in {'body': (0, 0, .25), 'chest': (0, 0, .35), 'head': (0, 0, .5), 'foot.L': G.ankle('L'), 'foot.R': G.ankle('R')}.items():
        x = app_all(L[:144, ix[b]], np.asarray(p, float))
        a, c = x - np.roll(x, 1, 0), np.roll(x, -1, 0) - x
        r = np.sqrt(np.maximum(0, -(a * c).sum(1))) * 1000
        out += [(float(r[i]), b, i + 1) for i in range(144) if i + 1 not in IMPACTS | TAKEOFF]
    return out


def app_all(M, p):
    return M[:, :3, :3] @ p + M[:, :3, 3]


def near(f, P, far=.045):
    """Field values at P. When a random tenth of these dense points is already far away, the rest cannot touch: skip them."""
    if len(P) > 4000:
        c = f(P[RNG.permutation(len(P))[:len(P) // 10]])
        if c.min() > far:
            return c
    return f(P)


RNG = np.random.default_rng(7)


def nearest(P, Q):
    """Distance from each point of P to the closest point of Q."""
    q2 = np.sum(Q * Q, 1)
    return np.concatenate([np.sqrt(np.maximum(np.sum(p * p, 1)[:, None] + q2 - 2 * p @ Q.T, 0).min(1)) for p in np.array_split(P, max(1, len(P) // 256))])


def edges(name):
    if name not in EDGE:
        T = Z['T:' + name]
        e = np.unique(np.sort(np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), axis=1), axis=0)
        V = Z['V:' + name].astype(float)
        n = np.linalg.norm(V[e[:, 0]] - V[e[:, 1]], axis=1)
        EDGE[name] = e[n > 1e-5], n[n > 1e-5]
    return EDGE[name]


EDGE = {}


def width(p):
    """Thinnest width of a slice of points, across its own plane."""
    p = p - p.mean(0)
    q = p @ np.linalg.svd(p, full_matrices=False)[2][:2].T
    a = np.linspace(0, np.pi, 60, endpoint=False)
    return float(np.ptp(q @ np.stack([np.cos(a), np.sin(a)]), axis=0).min())


def torso_w(V):
    """Same weights as miso_build.torso_w."""
    wf, side, ch = 1 - sst(.112, .215, V[:, 2]), sst(-.05, .05, V[:, 0]), sst(.19, .33, V[:, 2])
    cup = {s: 1 - sst(.056, .110, np.linalg.norm(V - G.SHOULDER[s], axis=1)) for s in 'LR'}
    k = 1 - cup['L'] - cup['R']
    return {'body': k * (1 - wf) * (1 - ch) + 1e-9, 'chest': k * (1 - wf) * ch, 'foot.L': k * wf * side, 'foot.R': k * wf * (1 - side), 'cup.L': cup['L'], 'cup.R': cup['R']}


def frame(job):
    kind, i = job
    M = Z[kind][i]
    B = lambda n: M[Z['ix'][n]]
    I = lambda n: np.linalg.inv(B(n))
    R = {}

    def put(k, d, what):
        if len(d):
            j = int(np.argmin(d))
            if k not in R or d[j] < R[k][0]:
                R[k] = (float(d[j]), what)

    def unskin(p):
        x = app(I('chest'), p)
        for _ in range(5):
            w = torso_w(x)
            x = sum(app(I(n), p) * w[n][:, None] for n in w)
        return x
    bowl_solid = lambda q: np.maximum(np.linalg.norm((q - G.BOWL_C) @ G.BOWL_TILT * [1, 1, 1.14], axis=1) - G.BOWL_R - .0052, ((q - G.BOWL_C) @ G.BOWL_TILT)[:, 2] - .0182)
    for n, k in (('MISO_Ladle_Bowl', 'ladle > skull'), ('MISO_Ladle_Calyx', 'ladle joint > skull')):
        put(k, G._head_core(app(I('head'), posed(n, M))), '')
    bean = posed('MISO_Soybean', M)
    q = app(I('bowl'), bean)
    X = {'bean gap': G.bean_gap(q) * 1000}
    put('bean > bowl wall', np.array([G.bean_gap(q)]), '')
    put('bean > ladle joint', np.minimum(G.collar(q), G.tube(app(I('crest_4'), bean), G.CREST[-4:])), '')
    r = np.linalg.norm(Z['V:MISO_Head'] - G.KNUCKLE, axis=1)
    q = app(I('bowl'), posed('MISO_Head', M, r < .0280))             # the stalk tip and its rim: covered by the ball from every side
    put('stalk hidden in joint', -G.collar(q), '')
    q = app(I('bowl'), posed('MISO_Head', M, (r >= .0280) & (Z['V:MISO_Head'][:, 2] > .86)))
    put('stalk > ladle bowl', G.bowl(q), '')
    for s in 'LR':
        mir = SG[s]
        V = Z[f'V:MISO_Pod.{s}']
        root = G.A(G.POD_CTRL[s][0]) * mir
        P = posed(f'MISO_Pod.{s}', M, np.linalg.norm(V - root, axis=1) > .056)
        put('pod > skull', G._head_core(app(I('head'), P)), s)
        put('pod > head shell', G.head(app(I('head'), P[::3])), s)
        put('pod > arm', near(lambda q: G.tube(q, G.ARM), app(I(f'arm.{s}'), P) * mir), s)
        put('pod > hand', near(G.hand_solid, G.hand_local(app(I(f'mitt.{s}'), P) * mir)), s)
        x = unskin(P)
        put('pod > torso', near(lambda q: np.minimum(G.body(q), G._body_core(q) - .0007), x), s)
        if s == 'L':
            q = app(I('bowl'), P)
            put('pod > ladle', near(lambda q: np.minimum(bowl_solid(q), G.collar(q)), q), s)
        V = Z[f'V:MISO_Arm.{s}']
        near_ = np.linalg.norm(V - G.SHOULDER[s], axis=1)
        far = near_ > .058
        h = G.hand_local(V * mir)[:, 2]
        A = posed(f'MISO_Arm.{s}', M)
        x_ = unskin(A)
        x = x_[far]
        d = np.minimum(G.body(x), G._body_core(x) - .0007)
        put('hand > torso', d[h[far] < .008], s)
        r = np.linalg.norm(V[far] - G.SHOULDER[s], axis=1)
        put('arm > torso', d[(h[far] >= .008) & (r >= .080)], s)        # v1.0 only looked beyond .089
        k = near_ < .080                                               # ball and root of the arm turning in the cup, against the body with that cup
        d = G.body(x_[k])
        i = np.nonzero(d < 0)[0]
        if len(i):                                                     # real depth: the way to the nearest point of the posed skin (the field flattens near the rim)
            d[i] = -nearest(A[k][i], posed('MISO_Body', M, np.linalg.norm(Z['V:MISO_Body'] - G.SHOULDER[s], axis=1) < .125))
        put('shoulder ball > its socket', d, s)
        V_ = Z['V:MISO_Body']
        rim = (np.linalg.norm(V_ - G.SHOULDER[s], axis=1) < .054) & (G._body_core(V_) > -.006)
        q = posed('MISO_Body', M, rim)
        e = app(I(f'arm.{s}'), q) * mir
        e = np.minimum(G.tube(e, G.ARM), G.sphere(e, G.ARM[0][:3], G.SHOULDER_R)) > 0      # rim points the arm passes over are contacts, measured above
        X['shoulder opening ' + s] = float(nearest(q[e], A[near_ < .085]).max()) * 1000    # how far the cup's rim stands off the arm as posed
        q = app(I(f'arm.{s}'), A[near_ < .054])
        X['ball drift ' + s] = float(np.linalg.norm(q - V[near_ < .054], axis=1).max()) * 1000
        X['arm pushed ' + s] = arm_push(V[near_ < .085], app(I(f'arm.{s}'), A[near_ < .085]))
        o = 'R' if s == 'L' else 'L'
        put('arm > arm', near(lambda q: np.minimum(G.tube(app(I(f'arm.{o}'), q) * SG[o], G.ARM), G.hand_solid(G.hand_local(app(I(f'mitt.{o}'), q) * SG[o]))), A), s)
        lid = posed(f'MISO_Eyelid.{s}', M)
        q = app(I('head'), lid)
        put('upper lid > lower lid', G.lowlid(app(I(f'lowlid.{s}'), lid), s)[q[:, 1] < G.EYES[s][1] - .004], s)      # the visible front half
        E = posed(f'MISO_Eye.{s}', M)
        put('eye > lids', np.minimum(G.lid(app(I(f'lid.{s}'), E), s), G.lowlid(app(I(f'lowlid.{s}'), E), s)), s)
        put('lids > socket', G.head(np.vstack([q, app(I('head'), posed(f'MISO_Eyelid_Lower.{s}', M))])), s)
        L_ = (I('head') @ B(f'lid.{s}'))[:3, :3]
        X['lid angle ' + s] = float(np.degrees(np.arctan2(L_[2, 1], np.hypot(L_[1, 1], L_[0, 1]))))
        put('arm > head', near(G.head, app(I('head'), A)), s)
        hand = A[h < .008]
        for t in 'LR':
            q = G.foot_local(app(I(f'foot.{t}'), hand), t)
            low = q[:, 2] < .16
            if low.any():
                w = app(I(f'foot.{t}'), hand)[low]
                put('hand > shoe', np.minimum(G.foot(w, t), G.sole(w, t)), s + t)
        H = posed('MISO_Barrel_Hoop', M)
        put('hoop > hand', G.hand_solid(G.hand_local(app(I(f'mitt.{s}'), H) * mir)), s)
        put('hoop > arm', G.tube(app(I(f'arm.{s}'), H) * mir, G.ARM), s)
        F = posed(f'MISO_Foot.{s}', M)
        put('shoe > belly', G._body_core(unskin(F)), s)                # the belly as it is deformed, not a rigid copy of it
        So = posed(f'MISO_Sole.{s}', M)
        put('sole > floor', So[:, 2], s)
        put('shoe > shoe', near(lambda q: np.minimum(G.foot(q, o), G.sole(q, o)), app(I(f'foot.{o}'), np.vstack([F, So]))), s)
    for n in SKINNED:
        e, l0 = edges(n)
        P = posed(n, M)
        k_ = np.linalg.norm(P[e[:, 0]] - P[e[:, 1]], axis=1) / l0
        X['stretch ' + n] = float(k_.max()) / max(1.0, float(np.linalg.norm(B('body')[:3, :3], axis=0).max()) if n in ('MISO_Body', 'MISO_Barrel_Hoop') else 1.0)
        X['shrink ' + n] = float(k_.min())
    H = Z['V:MISO_Barrel_Hoop']
    if 'hoop' not in EDGE:
        a = np.arctan2(H[:, 1] - H[:, 1].mean(), H[:, 0] - H[:, 0].mean())
        EDGE['hoop'] = ((a + np.pi) / (2 * np.pi) * 24).astype(int) % 24
    d, k = G.body(unskin(posed('MISO_Barrel_Hoop', M))) * 1000, EDGE['hoop']           # against the belly with its groove
    X['hoop proud'], X['hoop seated'] = float(min(d[k == i].max() for i in range(24))), float(max(d[k == i].min() for i in range(24)))
    V = Z['V:MISO_Body']
    Bp = posed('MISO_Body', M)
    top = V[:, 2] > .30
    put('body > head', G.head(app(I('head'), Bp[top])), '')
    put('body > head', G.body(unskin(posed('MISO_Head', M, Z['V:MISO_Head'][:, 2] < .52))), 'rev')
    q = G._head_core(app(I('head'), posed('MISO_Mouth', M)))
    X['mouth nearest'], X['mouth farthest'] = float(np.abs(q).min()) * 1000, float(np.abs(q).max()) * 1000
    J = [('arm.L', 'chest', G.SHOULDER['L']), ('arm.R', 'chest', G.SHOULDER['R'])]
    for s in 'LR':                                                   # every pivot stays where its parent holds it
        J += [(f'{k}.{s}', 'head', G.EYES[s]) for k in ('eye', 'lid', 'lowlid')] + [(f'pod_1.{s}', 'head', G.A(G.POD_CTRL[s][0]) * SG[s])]
        J += [(f'fore.{s}', f'arm.{s}', G.WRIST * SG[s]), (f'mitt.{s}', f'fore.{s}', G.WRIST * SG[s])]
    X['worst seat'] = max((float(np.linalg.norm(app(B(c), p[None]) - app(B(a), p[None]))) * 1000, c) for c, a, p in J)
    T = Z['T:MISO_Body']
    vol = float(np.einsum('ij,ij->', Bp[T[:, 0]], np.cross(Bp[T[:, 1]], Bp[T[:, 2]])) / 6)
    sole = {s: posed(f'MISO_Sole.{s}', M, Z[f'V:MISO_Sole.{s}'][:, 2] < .0016) for s in 'LR'}
    wrist = {}
    for s in 'LR':
        ang = lambda a, b: float(np.degrees(np.arccos(np.clip((np.trace(U(a).T @ U(b)) - 1) / 2, -1, 1))))
        U = lambda n: B(n)[:3, :3] / np.linalg.norm(B(n)[:3, :3], axis=0)
        V = Z[f'V:MISO_Arm.{s}'].astype(float)
        h = G.hand_local(V * SG[s])[:, 2]
        thin = min(width(posed(f'MISO_Arm.{s}', M, m)) / width(V[m]) for m in (np.abs(h - c) < .0015 for c in np.arange(.012, .11, .012)))
        wrist[s] = (ang(f'arm.{s}', f'fore.{s}'), ang(f'fore.{s}', f'mitt.{s}'), thin / float(np.linalg.norm(B(f'arm.{s}')[:3, :3], axis=0).mean()))
    seat = float(np.linalg.norm(app(B('crest_4'), G.KNUCKLE[None]) - app(B('bowl'), G.KNUCKLE[None])))
    return job, {k: (v[0] * 1000, v[1]) for k, v in R.items()}, vol, {s: v.astype(np.float32) for s, v in sole.items()}, wrist, seat, X


def arm_push(V, Q):
    """Largest shift of upper-arm skin against its own bone, x1000: V as sculpted, Q as posed and seen from the arm bone."""
    return float(np.linalg.norm(Q - V, axis=1).max()) * 1000


def static(name):
    """Mesh against the field it was made from, plus closedness."""
    V = Z['V:' + name].astype(float)
    T = np.load(Z['path'])['T:' + name]
    e = np.sort(np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), 1)
    key = e[:, 0].astype(np.int64) * len(V) + e[:, 1]
    _, c = np.unique(key, return_counts=True)
    n = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
    ar = np.linalg.norm(n, axis=1) / 2
    out = {'open': int((c != 2).sum()), 'zero': int((ar < 1e-10).sum()), 'volume': float(np.einsum('ij,ij->', V[T[:, 0]], np.cross(V[T[:, 1]], V[T[:, 2]])) / 6)}
    s = name[-1]
    f = {'MISO_Head': G.head, 'MISO_Body': G.body, 'MISO_Ladle_Calyx': G.collar, 'MISO_Soybean': G.bean, 'MISO_Ladle_Bowl': G.bowl}.get(name)
    part = {'MISO_Foot': G.foot, 'MISO_Sole': G.sole, 'MISO_Arm': G.arm, 'MISO_Pod': G.pod, 'MISO_Pod_Calyx': G.calyx, 'MISO_Eyelid': G.lid, 'MISO_Eyelid_Lower': G.lowlid}.get(name[:-2])
    if part:
        f = lambda q: part(q, s)
    if f:
        vn = np.zeros_like(V)
        for k in range(3):
            np.add.at(vn, T[:, k], n)
        vn /= np.linalg.norm(vn, axis=1)[:, None] + 1e-20
        i = np.arange(0, len(V), max(1, len(V) // 12000))
        g = G.grad(f, V[i])
        gl = np.linalg.norm(g, axis=1) + 1e-9
        C = V[T[::max(1, len(T) // 24000)]].mean(1)                     # face centres: vertices lie on the field by construction
        D = C.copy()
        for _ in range(4):                                              # walk to the surface: the true distance, also in tight creases
            gd = G.grad(f, D, 1e-4)
            D -= (f(D) / (np.sum(gd * gd, 1) + 1e-9))[:, None] * gd
        out['err_mm'] = float(max(np.abs(f(V[i]) / gl).max(), np.linalg.norm(D - C, axis=1).max()) * 180)
        out['normal'] = float(np.percentile(np.degrees(np.arccos(np.clip(np.sum(vn[i] * g, 1) / gl, -1, 1))), 99))        # signed: an inverted mesh reads 180
    return name, out


def rot_step(A, B):
    return np.degrees(np.arccos(np.clip((np.einsum('nij,nij->n', A, B) - 1) / 2, -1, 1)))


def run(job):
    return static(job[1]) if job[0] == 'static' else frame(job)


if __name__ == '__main__':
    PATH = os.path.abspath(sys.argv[1])
    t0, bad = time.time(), []
    init(PATH)

    def say(ok, txt):
        print(('ok    ' if ok else 'FAIL  ') + txt)
        if not ok:
            bad.append(txt)
    names = Z['pose_names'].tolist()
    jobs = [('static', n) for n in Z['parts'].tolist()] + [('poses', i) for i in range(len(names))] + [('loop', i) for i in range(144)]
    with Pool(int(os.environ.get('MISO_JOBS', 6)), init, (PATH,)) as pool:
        res = pool.map(run, jobs, chunksize=1)
    st = {r[0]: r[1] for r in res if len(r) == 2}
    fr = {r[0]: r[1:] for r in res if len(r) == 7}
    say(Z['skin_error'].max() < 1e-5, f"skinning used here equals Blender's evaluated meshes (worst {Z['skin_error'].max() * 1000:.4f})")
    print('\nCONTACTS (x1000 H)                 loop          poses                        limit')
    for k, lim in LIMIT.items():
        a = min(((v[0][k][0], j[1] + 1, v[0][k][1]) for j, v in fr.items() if j[0] == 'loop' and k in v[0]), default=(9e3, 0, ''))
        b = min(((v[0][k][0], names[j[1]][5:], v[0][k][1]) for j, v in fr.items() if j[0] == 'poses' and k in v[0]), default=(9e3, '', ''))
        n = sum(v[0][k][0] < lim for j, v in fr.items() if j[0] == 'loop' and k in v[0])
        say(min(a[0], b[0]) >= lim, f'{k:24s} {a[0]:7.1f} f{a[1]:<4d}{a[2]:2s} {b[0]:7.1f} {b[1]:16s}{b[2]:2s}  >= {lim}' + (f'   ({n} frames)' if n else ''))
    print('\nMOTION')
    L = Z['loop']
    ix, C = Z['ix'], Z['loop_ctrl']
    z = C[:, Z['ctrl'].tolist().index('master'), 2, 3]
    step = np.diff(z[LIFT - 1:LAND])
    say(np.argmin(step) == len(step) - 1 and step[-1] < 0, f'landing: the last airborne step is the largest ({(-step[-4:] * 1000).round(1).tolist()} x1000 per frame)')
    low = np.array([min(fr[('loop', i)][2][s][:, 2].min() for s in 'LR') for i in range(144)])
    say(low[LIFT:LAND - 1].min() > .002 and max(low[LIFT - 1], low[LAND - 1]) < .001, f'shoes leave the floor after f{LIFT} and meet it exactly on f{LAND}')
    slide = []
    for i in range(143):
        for s in 'LR':
            a, b = fr[('loop', i)][2][s], fr[('loop', i + 1)][2][s]
            m = (a[:, 2] < .0008) & (b[:, 2] < .0008)
            if m.any():
                slide.append((float(np.linalg.norm((a - b)[m][:, :2], axis=1).max()) * 1000, i + 1, s))
    say(max(slide)[0] <= .2, f'planted soles do not slide: worst {max(slide)[0]:.3f} at f{max(slide)[1]} {max(slide)[2]} (<= 0.2)')
    links = joint_links()
    U = L[:144, :, :3, :3] / np.linalg.norm(L[:144, :, :3, :3], axis=2, keepdims=True)
    pops = []
    for c, p in links:
        rel = np.einsum('nji,njk->nik', U[:, ix[p]], U[:, ix[c]])
        for n, lim in ((1, 15), (2, 30)):
            w = rot_step(rel, np.roll(rel, -n, 0))
            for i in np.nonzero(w > lim)[0]:
                if w[i] > 2 * w[i - n] and w[i] > 2 * w[(i + n) % 144]:
                    pops.append((c, int(i) + 1, n, round(float(w[i]), 1)))
    say(not [x for x in pops if x[1] not in IMPACTS and x[1] + x[2] - 1 not in IMPACTS], f'no joint pops outside the impacts (over 15 deg in one frame or 30 in two, and twice both neighbours): {pops}')
    jerk = joint_jerk(L, ix)
    a = max(jerk)
    say(a[0] <= 1, f'joints speed up and slow down smoothly outside the impacts: hardest change {a[3]} deg per frame, {a[1]} at f{a[2]} (<= {JERK.get(a[1], 15)}), ladle {max(x[3] for x in jerk if x[1] == "bowl")} (<= {JERK["bowl"]})')
    a = max(hops(L, ix))
    say(a[0] <= HOP, f'body, head and feet never hop out and back in a single frame: at most {a[0]:.1f}, {a[1]} at f{a[2]} (<= {HOP})')
    seam = np.abs(L[0] - L[144]).max()
    say(seam < 1e-5, f'loop closes: frame 145 equals frame 1 ({seam:.1e})')
    v = np.array([fr[('loop', i)][1] for i in range(144)])
    r0 = Z['V:MISO_Body'][Z['T:MISO_Body']]
    v0 = float(np.einsum('ij,ij->', r0[:, 0].astype(float), np.cross(r0[:, 1], r0[:, 2])) / 6)
    say(.95 <= v.min() / v0 and v.max() / v0 <= 1.05, f'body volume {v.min() / v0:.3f} .. {v.max() / v0:.3f} (0.95 .. 1.05)')
    w = {(j, s): x for j, r in fr.items() for s, x in r[3].items()}
    m1, m3 = max(w.items(), key=lambda t: max(t[1][:2])), min(w.items(), key=lambda t: t[1][2])
    say(max(m1[1][:2]) <= 45 and m3[1][2] >= .95, f'wrist: bend per joint {max(m1[1][:2]):.1f} deg (<= 45), thinnest section {m3[1][2]:.3f} of its rest width at {m3[0]} (>= 0.95)')
    X = {j: r[5] for j, r in fr.items()}
    where = lambda j: f'f{j[1] + 1}' if j[0] == 'loop' else names[j[1]]
    m = max((x['worst seat'], j) for j, x in X.items())
    say(m[0][0] <= 1, f'eyes, lids, pods, arms and hands stay on their pivots: worst {m[0][0]:.2f} {m[0][1]} at {where(m[1])} (<= 1)')
    a, b = max((x['mouth nearest'], j) for j, x in X.items()), max((x['mouth farthest'], j) for j, x in X.items())
    say(a[0] <= .5 and b[0] <= 8, f'mouth lies on the face: nearest point {a[0]:.2f} (<= 0.5), highest point {b[0]:.1f} (<= 8)')
    a = [(x['lid angle ' + s], j, s) for j, x in X.items() for s in 'LR']
    say(min(a)[0] >= -47 and max(a)[0] <= G.LID_SHUT + 1.6, f'upper lids stay between open and shut: {min(a)[0]:.1f} .. {max(a)[0]:.1f} deg (-47 .. {G.LID_SHUT + 1.6})')
    a = max((x['ball drift ' + s], j, s) for j, x in X.items() for s in 'LR')
    say(a[0] <= .5, f'shoulder ball turns as one rigid piece: skin drifts {a[0]:.2f} at most, at {where(a[1])} {a[2]} (<= 0.5)')
    a = max((x['arm pushed ' + s], j, s) for j, x in X.items() for s in 'LR')
    say(a[0] <= 12, f'the wrist does not dent the upper arm: skin beside the shoulder is pushed {a[0]:.1f} at most, at {where(a[1])} {a[2]} (<= 12)')
    a = max((x['stretch ' + n], n, j) for j, x in X.items() for n in SKINNED)
    say(a[0] <= STRETCH, f'no skin tears: longest edge {a[0]:.2f} times its rest length, {a[1][5:]} at {where(a[2])} (<= {STRETCH}; body and hoop apart from the squash)')
    a = min((x['shrink ' + n], n, j) for j, x in X.items() for n in SKINNED)
    say(a[0] >= SHRINK, f'no skin collapses: shortest edge {a[0]:.2f} times its rest length, {a[1][5:]} at {where(a[2])} (>= {SHRINK})')
    a, b = min((x['hoop proud'], j) for j, x in X.items()), max((x['hoop seated'], j) for j, x in X.items())
    n_ = X[('poses', names.index('POSE_Neutral'))]
    say(a[0] >= .8 * HOOP and b[0] <= 0, f'hoop lies on the belly all round: stands proud by {a[0]:.1f} at least, at {where(a[1])} (>= {.8 * HOOP:.1f}; neutral {n_["hoop proud"]:.1f}), inner side {b[0]:.1f} at most, at {where(b[1])} (<= 0)')
    a = max((x['shoulder opening ' + s], j, s) for j, x in X.items() for s in 'LR')
    n_ = max(X[('poses', names.index('POSE_Neutral'))]['shoulder opening ' + s] for s in 'LR')
    say(a[0] <= OPENING, f'shoulder cup stands off the arm by {a[0]:.1f} at most, at {where(a[1])} {a[2]} (<= {OPENING}); neutral {n_:.1f}')
    a = max((x['bean gap'], j) for j, x in X.items() if j[0] == 'poses' or not any(p <= j[1] + 1 <= q for p, q in TOSS))
    say(a[0] <= 1, f'bean lies in the bowl except during its hops {TOSS}: worst gap {a[0]:.2f} at {where(a[1])} (<= 1)')
    seat = max(r[4] for r in fr.values())
    say(seat < .0005, f'stalk tip stays in the centre of the ladle ball: worst {seat * 1000:.3f}')
    A, B_ = Z['scale_a'], Z['scale_b']
    k = np.linalg.norm(B_[:, :3, :3], axis=1).mean(1) / np.linalg.norm(A[:, :3, :3], axis=1).mean(1)
    say(k.max() - k.min() < 1e-4 and np.abs(B_[:, :3, 3] - 1.2 * A[:, :3, 3]).max() < 1e-4, f'master scale moves the toy as one piece ({k.min():.4f} .. {k.max():.4f})')
    RAW = np.load(Z['path'])
    r_, at_ = rear_edge(Z['V:MISO_Head'].astype(float), RAW['T:MISO_Head'], RAW['print:MISO_Head'].astype(float))
    say(r_ >= .030, f'orange edge runs round the crest without a corner: tightest radius {r_:.3f} at {at_} (>= 0.030)')
    print('\nMESHES')
    for n, o in sorted(st.items()):
        ok = o['open'] == 0 and o['zero'] == 0 and o['volume'] > 0 and o.get('err_mm', 0) <= .1 and o.get('normal', 0) <= 8
        say(ok, f"{n[5:]:18s} open edges {o['open']}, zero-area {o['zero']}{'' if o['volume'] > 0 else ', INSIDE OUT'}" + (f", off the sculpt {o['err_mm']:.3f} mm (<= 0.1), normals {o['normal']:.1f} deg (<= 8)" if 'normal' in o else ''))
    print(f'\nRESULT {"FAIL " + str(len(bad)) if bad else "PASS"}  {round(time.time() - t0, 1)} s')
    sys.exit(1 if bad else 0)
