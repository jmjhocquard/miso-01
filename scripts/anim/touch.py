"""Does anything go into anything? Lays the real skin on every frame of the solver, as sheet.py does, and measures it against the real meshes of eyes, lids, ladle, stalk, bean, bowl, body, legs, the other arm and what swims in the broth; the ladle and the pieces also against bowl and body.
blender -b scripts/blend/miso.blend --python scripts/anim/touch.py -- ABSOLUTE/OUT.json [clip ...]      no names: all moves
EVERY=1 every frame (else every 2nd)      NEAR=1 also says how close things came, up to .02
Depth: how far a point of one surface lies under the other one, in units (.0055 = 1 mm). It looks .03 deep; what goes in further shows as about .03. check.py measures the same moves against the plain form (bulb and bowl) and needs no Blender; this file sees fingers, lids, the neck of the ladle and the bean.
Nothing here knows his shape. The meshes and weights come from the file, the parts of the skin from the tree of bones (JOINTS), so a new arm needs no change as long as its bones hang on `upper_L` and `upper_R`. At the start the skin is compared with what Blender itself makes of it.
The solver needs some seconds a move, in plain Python beside Blender; its answers stay in the temporary folder until the text of that move or of the solver changes."""
import sys, os, re, json, time, hashlib, tempfile, subprocess
os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')
HERE = os.path.dirname(os.path.abspath(__file__)); BUILD = os.path.join(os.path.dirname(HERE), 'build'); sys.path[:0] = [HERE, BUILD]
import numpy as np
A = np.array; STORE = os.path.join(tempfile.gettempdir(), 'miso_touch'); MM = .0055
# ------------------------------------------------------------------ what may touch, and how deep: read from what one sees, not from what passes
# The skin gives a little: 1 mm on anything hard, half of it on the face. Nothing goes into an eye, open or shut: iris and pupil lie .0009 above the ball that is measured.
LIMIT = dict(eye=-.0010, lid=.0028, brow=.0028, tongue=.0028, ladle=MM, stalk=MM, bean=MM, bowl=MM, body=MM, arm=MM, leg=MM, foot=MM, food=MM)
MEANT = []                                                      # contacts the act needs, deeper than LIMIT: (move, pair, first frame, last frame, depth, why)
JOINTS = dict(shoulder='shoulder', arm='upper', leg=('leg', 'foot'))      # where the limbs begin; _L and _R are added. Everything that hangs below belongs to the limb
OBJECTS = dict(skin='skin', eyes='eyes', face='face', ladle='ladle', bean='bean', bowl='bowl', food='food'); FACE = dict(lid=('lid_up', 'lid_lo'), brow=('brow',))
# ------------------------------------------------------------------ the solver, in its own processes
def sources(name, seen=None):
    """The files a module of ours needs, and the ones those need."""
    seen = {} if seen is None else seen; f = next((p for d in (HERE, BUILD) for p in [os.path.join(d, name + '.py')] if os.path.exists(p)), None)
    if f and name not in seen: seen[name] = open(f, encoding='utf8').read(); [sources(x.strip().split(' ')[0], seen) for m in re.findall(r'(?m)^\s*(?:from|import) +([\w ,]+)', seen[name]) for x in m.split(' import')[0].split(',')]
    return seen
_src = {}
def key(name):
    """Changes with the solver and everything it needs, with the helpers of clips.py and with the text of this one move."""
    if not _src: _src.update(sources('puppet')); _src['clips'] = open(os.path.join(HERE, 'clips.py'), encoding='utf8').read()
    parts = re.split(r'(?m)^(?=@clip\()', _src['clips']); own = [p for p in parts if p.startswith(f"@clip('{name}'")]; rest = [parts[0]] + ['\n'.join(re.findall(r'(?m)^[A-Z]+ = .*$', p)) for p in parts[1:]]; return hashlib.sha1('\0'.join([_src[k] for k in sorted(_src) if k != 'clips'] + rest + own).encode()).hexdigest()[:16]
def place(name): return os.path.join(STORE, f'{name}_{key(name)}.npz')
def worlds(out):
    """All bones on all frames in the world: name -> N x 4 x 4."""
    from rig import BONES
    W = {}
    for b, (T, Q, S) in out.items():
        x, y, z, w = np.asarray(Q).T; R = A([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]).transpose(2, 0, 1); L = np.zeros((len(T), 4, 4)); L[:, :3, :3] = R * np.asarray(S)[:, None]; L[:, :3, 3] = T; L[:, 3, 3] = 1; p = BONES[b].parent; W[b] = L if p is None else W[p] @ L
    return W
def solve_one(name):
    f = place(name)
    if not os.path.exists(f): import puppet as P, clips; W = worlds(P.solve(clips.CLIPS[name]())[0]); np.savez(f + '.part.npz', names=A(list(W)), W=np.stack(list(W.values()), 1).astype(np.float32)); os.replace(f + '.part.npz', f)
    return name
def solved(names):
    """Starts plain Python for the moves that are not in the store."""
    os.makedirs(STORE, exist_ok=True); todo = [n for n in names if not os.path.exists(place(n))]
    if todo: exe = sys.executable if 'python' in os.path.basename(sys.executable).lower() else next(p for p in (os.path.join(sys.prefix, 'bin', 'python.exe'), os.path.join(sys.prefix, 'bin', 'python3'), os.path.join(sys.prefix, 'python.exe')) if os.path.exists(p)); subprocess.run([exe, os.path.abspath(__file__), 'solve', *todo], check=True)
    return len(todo)
# ------------------------------------------------------------------ the surfaces
def finer(U, F):
    """One round of Catmull-Clark, points on the final surface as Blender lays them. U: any numbers per point (they are mixed, never bent, so weights can go through as well); F: faces with any number of corners, open edges allowed. Returns the new numbers and the quads."""
    n, nf = len(U), len(F); size = A([len(f) for f in F]); v = A([i for f in F for i in f]); fc = np.repeat(np.arange(nf), size); first = np.r_[0, np.cumsum(size)[:-1]]; k = np.arange(len(v)); nxt = np.where(k - first[fc] + 1 < size[fc], k + 1, first[fc]); prv = np.empty_like(nxt); prv[nxt] = k
    def add(m, i, x): r = np.zeros((m, x.shape[1])); np.add.at(r, i, x); return r
    e, ec, cnt = np.unique(np.sort(np.stack([v, v[nxt]], 1), 1), axis=0, return_inverse=True, return_counts=True); ec = ec.ravel(); m = len(e); fp = add(nf, fc, U[v]) / size[:, None]; mid = U[e].mean(1); edge = cnt == 1; ep = np.where(edge[:, None], mid, (mid * 2 + add(m, ec, fp[fc])) / 4)
    val = np.maximum(np.bincount(v, minlength=n), 1)[:, None]; ne = np.maximum(np.bincount(e.ravel(), minlength=n), 1)[:, None]; vp = (add(n, v, fp[fc]) / val + 2 * add(n, e.ravel(), np.repeat(mid, 2, 0)) / ne + (val - 3) * U) / val; rim = e[edge]; on = np.zeros(n, bool); on[rim.ravel()] = True
    if on.any(): s = add(n, rim[:, 0], U[rim[:, 1]]) + add(n, rim[:, 1], U[rim[:, 0]]); vp[on] = (.75 * U + .125 * s)[on]
    X = np.concatenate([vp, ep, fp]); q = np.stack([v, n + ec, n + m + fc, n + ec[prv]], 1); N = len(X); val = np.maximum(np.bincount(q.ravel(), minlength=N), 1)[:, None]; near, far = np.zeros_like(X), np.zeros_like(X)      # and from there to the place where endless rounds would end
    for i in range(4): np.add.at(near, q[:, i], X[q[:, (i + 1) % 4]] + X[q[:, i - 1]]); np.add.at(far, q[:, i], X[q[:, (i + 2) % 4]])      # every neighbour is seen from two quads
    Y = (val * val * X + 2 * near + far) / (val * (val + 5))
    if on.any():
        e2, c2 = np.unique(np.sort(np.concatenate([q[:, [i, (i + 1) % 4]] for i in range(4)]), 1), axis=0, return_counts=True); rim = e2[c2 == 1]; s = add(N, rim[:, 0], X[rim[:, 1]]) + add(N, rim[:, 1], X[rim[:, 0]]); r = np.unique(rim); Y[r] = (4 * X[r] + s[r]) / 6
    return Y, q
def fans(F): return A([(f[0], f[i], f[i + 1]) for f in F for i in range(1, len(f) - 1)])
def pieces(E):
    """Which points hang together, from pairs: point -> number of its piece."""
    root = {}
    def up(i):
        while root.setdefault(i, i) != i: root[i] = root[root[i]]; i = root[i]
        return i
    for a, b in E: root[up(a)] = up(b)
    return {i: up(i) for i in list(root)}
def close(U, T):
    """Shells that are open at the back (eyeball, lids) get a floor there: only a closed surface has an inside. One new point per opening, in its middle."""
    have = {(int(a), int(b)) for a, b in np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]])}; edge = [(a, b) for a, b in have if (b, a) not in have]; of = pieces(edge)
    for r in sorted(set(of.values())): on = [(a, b) for a, b in edge if of[a] == r]; U = np.concatenate([U, U[[a for a, _ in on]].mean(0, keepdims=True)]); T = np.concatenate([T, A([(b, a, len(U) - 1) for a, b in on])])
    return U, T
def normals(V, T):
    """Normals of the points, weighted by the angle of each corner: their side is right also at an edge."""
    p = V[T]; a = p[:, [1, 2, 0]] - p; b = p[:, [2, 0, 1]] - p; f = np.cross(a[:, 0], b[:, 0]); f /= np.maximum(np.linalg.norm(f, axis=1, keepdims=True), 1e-12); w = np.arccos(np.clip((a * b).sum(2) / np.maximum(np.linalg.norm(a, axis=2) * np.linalg.norm(b, axis=2), 1e-12), -1, 1)); N = np.zeros_like(V)
    for i in range(3): np.add.at(N, T[:, i], f * w[:, i, None])
    return N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12)
def inside(P, V, T):
    """Is a point really inside? Counts how often the surface goes round it (sum of the solid angles): a crease in the palm, where the skin folds over itself, cannot fool this as it fools a normal."""
    q = V[T][None] - P[:, None, None]; l = np.linalg.norm(q, axis=3); a, b, c = q[:, :, 0], q[:, :, 1], q[:, :, 2]; dot = lambda x, y: (x * y).sum(2); return np.arctan2(dot(a, np.cross(b, c)), l.prod(2) + dot(a, b) * l[:, :, 2] + dot(b, c) * l[:, :, 0] + dot(c, a) * l[:, :, 1]).sum(1) / (2 * np.pi) > .5
class Surf:
    """A mesh with a tree; the tree is planted when somebody comes near. What never bends keeps the tree of its rest place (`home`), and the others go there (M: from there to the world). tag: the bone a point belongs to, -2 for skin that is only there because a cut surface has no inside."""
    def __init__(s, V, T, tag=None, home=None, M=None, whole=None): s.V, s.T, s.tag, s.home, s.M, s.whole = V, T, tag, home, M, whole; s.tree = s.N = None; s.lo, s.hi = (V.min(0), V.max(0)) if len(V) else (np.full(3, 9e9), np.full(3, -9e9))
    def crop(s, lo, hi):
        """Only what lies in this box."""
        on = ((s.V > lo) & (s.V < hi)).all(1); t = s.T[on[s.T].any(1)]; u, i = np.unique(t, return_inverse=True); return Surf(s.V[u], i.reshape(-1, 3), None if s.tag is None else s.tag[u], whole=s)
    def under(s, P, near, reach=.03):
        """Depth of points under the surface (negative: how far above, up to `near`), and the point of the surface each one is next to."""
        d = np.full(len(P), -9.); at = np.zeros(len(P), int); on = np.where(((P > s.lo - near) & (P < s.hi + near)).all(1))[0] if len(s.T) else []
        if not len(on): return d, at
        if s.home is not None: d[on], at[on] = s.home.under((P[on] - s.M[:3, 3]) @ s.M[:3, :3], 9., reach); d[d < -near] = -9.; return d, at
        if s.tree is None: from mathutils.bvhtree import BVHTree; s.tree = BVHTree.FromPolygons(s.V.tolist(), s.T.tolist()); s.N = normals(s.V, s.T)
        f = s.tree.find_nearest; R = [f(p, reach) for p in P[on].tolist()]; ok = [k for k, r in enumerate(R) if r[0] is not None]
        if not ok: return d, at
        i = on[ok]; L = A([R[k][0][:] for k in ok]); t = s.T[[R[k][2] for k in ok]]; a, b, c = (s.V[t[:, k]] for k in range(3)); u, v, w = b - a, c - a, L - a; uu, uv, vv, wu, wv = ((x * y).sum(1) for x, y in ((u, u), (u, v), (v, v), (w, u), (w, v))); D = np.maximum(uu * vv - uv * uv, 1e-18); y = np.clip((vv * wu - uv * wv) / D, 0, 1); z = np.clip((uu * wv - uv * wu) / D, 0, 1); bar = np.stack([np.clip(1 - y - z, 0, 1), y, z], 1); n = (s.N[t] * bar[..., None]).sum(1); g = P[i] - L; d[i] = np.linalg.norm(g, axis=1) * np.where((g * n).sum(1) < 0, 1, -1); at[i] = t[np.arange(len(t)), bar.argmax(1)]; return d, at
    def deepest(s, P, d):
        """The deepest point that is really inside; the ones whose normal lied are left out."""
        while len(d) and d.max() > .0004:
            k = np.argsort(-d)[:6]; k = k[d[k] > .0004]; w = s.home or s.whole or s; on = inside(P[k] if s.home is None else (P[k] - s.M[:3, 3]) @ s.M[:3, :3], w.V, w.T); d[k[:int(np.argmax(on)) if on.any() else len(k)]] = -9.
            if on.any(): return int(k[np.argmax(on)])
        return int(d.argmax()) if len(d) else 0
class Toy:
    def __init__(t):
        import bpy
        from rig import BONES
        t.B = list(BONES); t.up = {b: x.parent for b, x in BONES.items()}; t.inv = np.stack([np.linalg.inv(np.block([[b.R, b.p[:, None]], [np.zeros((1, 3)), np.ones((1, 1))]])) for b in BONES.values()]); t.part = {}
        for o, n in OBJECTS.items():
            ob = bpy.data.objects[n]; m = ob.data; V = np.empty(len(m.vertices) * 3, np.float32); m.vertices.foreach_get('co', V); V = V.reshape(-1, 3).astype(float); G = [t.B.index(g.name) if g.name in BONES else -1 for g in ob.vertex_groups]; W = np.zeros((len(V), len(t.B)))
            for v in m.vertices:
                for g in v.groups: W[v.index, G[g.group]] += g.weight * (G[g.group] >= 0)
            assert (W.sum(1) > .5).all(), f'{n}: points without a bone of rig.py'; t.part[o] = (V, W / W.sum(1, keepdims=True), [tuple(p.vertices) for p in m.polygons])
        t.skin(); t.things(); t.prove()
    def below(t, *tops):
        """The bones named and all that hang on them."""
        out = set(tops)
        for b in t.B:
            if t.up[b] in out: out.add(b)
        return [b for b in t.B if b in out]
    def bind(t, W, U):
        """What stays the same on all frames: per bone the weighted points in its rest place. Only the bones that are used."""
        b = np.where((W > 1e-6).any(0))[0]; return b, U.reshape(len(U), -1, 4)[:, b].reshape(len(U), -1)
    def lay(t, bound, M): b, U = bound; return U @ M[b, :3].transpose(0, 2, 1).reshape(-1, 3)
    def skin(t):
        V, W, F = t.part['skin']; U, q = finer((W[:, :, None] * np.c_[V, np.ones(len(V))][:, None]).reshape(len(V), -1), F); w = U.reshape(len(U), -1, 4)[:, :, 3]; T = fans(q); share = lambda names: w[:, [t.B.index(b) for b in names]].sum(1); most = w.argmax(1); t.fine = (w, U); t.reg = {}; J = JOINTS
        def region(name, on, tag): k = T[on[T].all(1)]; u, i = np.unique(k, return_inverse=True); t.reg[name] = (t.bind(w[u], U[u]), i.reshape(-1, 3), tag[u])
        arm = {S: share(t.below(f'{J["arm"]}_{S}')) for S in 'LR'}; own = {S: share(t.below(f'{J["shoulder"]}_{S}')) for S in 'LR'}; leg = {S: share(t.below(*(f'{b}_{S}' for b in J['leg']))) for S in 'LR'}; st = share([b for b in t.B if b.startswith('stalk')]); t.lower = {S: {t.B.index(b) for b in t.below(f'{J["arm"]}_{S}')[1:]} for S in 'LR'}      # lower: from the elbow on
        for S in 'LR': region('arm_' + S, own[S] > .05, np.where(arm[S] > .5, most, -2)); region('leg_' + S, leg[S] > .05, np.where(leg[S] > .5, most, -2)); region('body_' + S, (st <= .5) & (np.maximum.reduce([*leg.values(), *arm.values()]) <= .5), np.where(own[S] > .30, -2, most))      # his own shoulder is there and marked: a forearm may lie against it
        region('stalk', st > .02, np.where(st > .5, most, -2))
    def things(t):
        t.obj = {}
        def add(name, src, bones=None, big=False):
            V, W, F = t.part[src]; on = np.ones(len(V), bool) if bones is None else W[:, [t.B.index(b) for b in bones]].sum(1) > .5; F = [f for f in F if on[list(f)].all()]
            if big: of = pieces([(f[0], i) for f in F for i in f[1:]]); size = {r: np.ptp(V[[i for i in of if of[i] == r]], axis=0).sum() for r in set(of.values())}; r = max(size, key=size.get); F = [f for f in F if of[f[0]] == r]      # of an eye only the ball
            u, i = np.unique(fans(F), return_inverse=True); U, T = close((W[u][:, :, None] * np.c_[V[u], np.ones(len(u))][:, None]).reshape(len(u), -1), i.reshape(-1, 3)); w = U.reshape(len(U), -1, 4); bone = np.where((w[:, :, 3] > 1e-6).any(0))[0]; t.obj[name] = (t.bind(w[:, :, 3], U), T, Surf(w[:, :, :3].sum(1), T) if len(bone) == 1 and src in ('ladle', 'bean', 'bowl') else None)
        for S in 'LR': add('eye_' + S, 'eyes', ['eye_' + S], True); [add(f'{n}_{S}', 'face', [f'{b}_{S}' for b in bs]) for n, bs in FACE.items()]
        add('tongue', 'face', ['tongue']); [add(n, n) for n in ('ladle', 'bean', 'bowl', 'food')]; t.swim = [f'food_{j}' for j in range(len([b for b in t.B if b.startswith('float_')]))]; [add(n, 'food', [n.replace('food', 'float')]) for n in t.swim]
    def prove(t):
        """The bones of rig.py against those in the file, then our skin at rest against the one Blender makes with its own subdivision."""
        import bpy
        from rig import BONES
        own = max((o.data.bones for o in bpy.data.objects if o.type == 'ARMATURE'), key=lambda b: len(set(b.keys()) & set(BONES))); off = max((float(np.linalg.norm(A(own[n].head_local[:]) - x.p)) if n in own else 9., n) for n, x in BONES.items()); assert off[0] < 5e-4, f'{off[1]} is {off[0]:.4f} away from where rig.py has it: this file was made with another rig, build it again first'
        from mathutils.kdtree import KDTree
        o = bpy.data.objects[OBJECTS['skin']]; c = o.copy(); c.data = o.data; c.modifiers.clear(); s = c.modifiers.new('s', 'SUBSURF'); s.levels = 1; bpy.context.scene.collection.objects.link(c); dg = bpy.context.evaluated_depsgraph_get(); dg.update(); m = c.evaluated_get(dg).to_mesh(); V = np.empty(len(m.vertices) * 3, np.float32); m.vertices.foreach_get('co', V); V = V.reshape(-1, 3); bpy.data.objects.remove(c); X = t.fine[1].reshape(len(t.fine[1]), -1, 4)[:, :, :3].sum(1); k = KDTree(len(V)); [k.insert(p, i) for i, p in enumerate(V.tolist())]; k.balance(); far = max(k.find(p)[2] for p in X.tolist()); print(f'SKIN {len(X)} points, at most {far:.6f} from the one of Blender'); assert len(X) == len(V) and far < 5e-4, 'the skin is not the one Blender makes'
    def at(t, W):
        """Everything on one frame. W: bones in the world, 4 x 4."""
        M = W @ t.inv; F = {n: Surf(t.lay(b, M), i, None, home, M[b[0][0]] if home else None) for n, (b, i, home) in t.obj.items()}; F.update({n: Surf(t.lay(b, M), i, tag) for n, (b, i, tag) in t.reg.items()}); return F
def both(a, b, near):
    """Deepest point of two surfaces that go into each other: points of a under b and of b under a. Gives the depth and the nearest point of a."""
    if (a.lo > b.hi + near).any() or (b.lo > a.hi + near).any(): return -9., 0
    d, m = b.under(a.V, near); e, k = a.under(b.V, near)
    for x, y, u, v in ((a, b, d, m), (b, a, e, k)):                                                   # the marked rims do not count
        if x.tag is not None: u[x.tag == -2] = -9.
        if y.tag is not None: u[y.tag[v] == -2] = -9.
    i, j = b.deepest(a.V, d), a.deepest(b.V, e); return (float(d[i]), i) if d[i] >= e[j] else (float(e[j]), int(k[j]))
def frame(t, F, near=.0005):
    """pair -> (depth, bone). Pairs are named after his sides: 'L lid_R' is his left arm on his right lid, 'L foot bowl' his left leg in the clay."""
    R = {}; near = max(near, .0011); say = lambda s, i: re.sub('_[LR]$', '', t.B[s.tag[i]]) if s.tag is not None else ''
    def pair(name, a, b):
        d, i = both(a, b, near)
        if d > -near: R[name] = (d, say(a, i))
    for S in 'LR':
        arm = F['arm_' + S]
        for n in (*(f'{x}_{s}' for x in ('eye', *FACE, 'leg') for s in 'LR'), 'tongue', 'ladle', 'stalk', 'bean', 'bowl', 'food'): pair(f'{S} {n}', arm, F[n])
        low = np.where(np.isin(arm.tag, list(t.lower[S])))[0]; P = arm.V[low]; body = F['body_' + S].crop(P.min(0) - .03, P.max(0) + .03)
        if len(body.T):
            d, k = body.under(P, near); d = np.where(body.tag[k] == -2, -9., d); i = body.deepest(P, d)
            if d[i] > -near: R[f'{S} body'] = (float(d[i]), say(arm, low[i]))
        pair(f'{S} foot bowl', F['leg_' + S], F['bowl'])
    for x in ('ladle', 'food'):                                                                      # both against the clay and against his own skin
        pair(f'{x} bowl', F[x], F['bowl']); P = F[x].V; body = F['body_L'].crop(P.min(0) - .03, P.max(0) + .03)
        if len(body.T): d, k = body.under(P, near); d = np.where(body.tag[k] == -2, -9., d); i = body.deepest(P, d); d[i] > -near and R.__setitem__(f'{x} body', (float(d[i]), ''))
    for x, a, b in [(f'{o} food', F[o], F[p]) for o in ('bean', 'ladle') for p in t.swim] + [('food food', F[p], F[q]) for k, p in enumerate(t.swim) for q in t.swim[k + 1:]]:      # piece by piece: bean, ladle and the other pieces
        d, i = both(a, b, near)
        if d > max(-near, R.get(x, (-9.,))[0]): R[x] = (d, '')
    pair('L arm R', F['arm_L'], F['arm_R']); pair('L foot R', F['leg_L'], F['leg_R']); [pair(f'{a} {x}_{s}', F[a], F[f'{x}_{s}']) for a in ('ladle', 'bean') for x in ('eye', *FACE) for s in 'LR']; return R
def limit(name, pair, f):
    """What this pair may do in this move on this frame."""
    return max([LIMIT[re.sub('_[LR]$', '', pair.split(' ')[1])]] + [d for n, p, a, b, d, _ in MEANT if n == name and p == pair and a <= f <= b])
def measure(t, name, every, near):
    z = np.load(place(name)); W = z['W'].astype(float); assert list(z['names']) == t.B; res = {}
    for f in range(0, len(W), every):
        for p, (d, w) in frame(t, t.at(W[f]), near).items():
            r = res.setdefault(p, dict(depth=-9., frame=0, bone='', over=[]))
            if d > r['depth']: r.update(depth=round(d, 5), frame=f, bone=w)
            if d > limit(name, p, f) + 1e-6: r['over'].append((f, round(d, 5)))
    return res, len(range(0, len(W), every))
def spans(fr, every=1):
    out = []
    for f in fr: out[-1].__setitem__(1, f) if out and f - out[-1][1] <= every else out.append([f, f])
    return ' '.join(f'{a}-{b}' if a != b else str(a) for a, b in out)
def main(a):
    import clips
    OUT, names = a[0], a[1:] or list(clips.CLIPS); wrong = [n for n in names if n not in clips.CLIPS]; assert not wrong and OUT.endswith('.json'), wrong or 'first the file to write'; every = int(os.environ.get('EVERY', 2)); near = .02 if os.environ.get('NEAR') else .0005; t0 = time.time(); k = solved(names); t1 = time.time(); print('SOLVED', k, 'moves,', round(t1 - t0), 's; the others were in the store', flush=True); toy = Toy(); res = {}; total = 0
    for n in names:
        t2 = time.time(); r, m = measure(toy, n, every, near); res[n] = r; total += m; bad = sorted(((x['depth'], p) for p, x in r.items() if x['over']), reverse=True); ok = sorted(((x['depth'], p) for p, x in r.items() if not x['over'] and (x['depth'] > .0008 or near > .01)), reverse=True)
        print(f'TOUCH {n:15s}', 'BAD ' + ' | '.join(f"{p} ({r[p]['bone']}) {d:.4f} at {r[p]['frame']}, frames {spans([f for f, _ in r[p]['over']], every)}" for d, p in bad) if bad else 'ok', '  touches ' + ', '.join(f"{p} {d:.4f} at {r[p]['frame']}" for d, p in ok) if ok else '', f'  {time.time() - t2:.0f} s', flush=True)
    json.dump(res, open(OUT, 'w'), indent=0); print(len(res), 'moves,', total, 'frames,', sum(any(x['over'] for x in r.values()) for r in res.values()), 'with findings; solver', round(t1 - t0), 's, measuring', round(time.time() - t1), 's')
if __name__ == '__main__':
    if 'solve' in sys.argv[1:2]:
        from concurrent.futures import ProcessPoolExecutor
        with ProcessPoolExecutor(int(os.environ.get('JOBS', 12))) as ex: [print('SOLVED', n, flush=True) for n in ex.map(solve_one, sys.argv[2:])]
    else: main(sys.argv[sys.argv.index('--') + 1:])
