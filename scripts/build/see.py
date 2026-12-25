"""Pictures of a cage without Blender and without the graphics card: two rounds of Catmull and Clark, then a plain depth buffer in numpy. For judging form only.
<blender>/5.3/python/bin/python.exe scripts/build/see.py OUT.png view[,view] [size] [wire]        parts: the skin alone, or with -all bowl, broth and feet"""
import sys, os, math, zlib, struct
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
A = np.asarray; unit = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)
def refine(V, Q):
    """One round of Catmull and Clark; open borders stay smooth curves."""
    n, m = len(V), len(Q); E = np.sort(np.stack([Q, np.roll(Q, -1, 1)], 2).reshape(-1, 2), axis=1); key = E[:, 0].astype(np.int64) * n + E[:, 1]; u, idx, cnt = np.unique(key, return_inverse=True, return_counts=True); e = np.stack([u // n, u % n], 1); ne = len(e)
    F = V[Q].mean(1); mid = V[e].mean(1); s = np.zeros((ne, 3)); np.add.at(s, idx, np.repeat(F, 4, 0)); rim = cnt == 1; EP = np.where(rim[:, None], mid, (V[e].sum(1) + s) / 4)
    val = np.zeros(n); np.add.at(val, e.ravel(), 1); fs, fn = np.zeros((n, 3)), np.zeros(n); np.add.at(fs, Q.ravel(), np.repeat(F, 4, 0)); np.add.at(fn, Q.ravel(), 1); ms = np.zeros((n, 3)); np.add.at(ms, e[:, 0], mid); np.add.at(ms, e[:, 1], mid)
    k = np.maximum(val, 1)[:, None]; P = (fs / np.maximum(fn, 1)[:, None] + 2 * ms / k + (k - 3) * V) / k; bs, bn = np.zeros((n, 3)), np.zeros(n); np.add.at(bs, e[rim].ravel(), np.repeat(mid[rim], 2, 0)); np.add.at(bn, e[rim].ravel(), 1); P = np.where((bn == 2)[:, None], bs / 4 + V / 2, P); P = np.where((bn > 2)[:, None], V, P)
    i = idx.reshape(m, 4); f = np.arange(m) + n + ne; return np.r_[P, EP, F], np.stack([np.stack([Q[:, c], n + i[:, c], f, n + i[:, c - 1]], 1) for c in range(4)], 1).reshape(-1, 4)
def normals(V, Q): N = np.cross(V[Q[:, 2]] - V[Q[:, 0]], V[Q[:, 3]] - V[Q[:, 1]]); O = np.zeros_like(V); [np.add.at(O, Q[:, c], N) for c in range(4)]; return unit(O)
def camera(d, t, w): f = -unit(A(d, float)); r = unit(np.cross(f, [0, 0, 1.])); return A(t, float), r, np.cross(r, f), f, w
def draw(parts, cam, size, wire=False, floor=False, rounds=2):
    """parts: (V, Q, colour). A long lens: parallel projection. Shading: one key, one soft sky, a little rim."""
    t, r, u, f, w = cam; Z = np.full(size * size, 1e9, np.float32); I = np.full((size * size, 3), .93, np.float32); key = unit(-f * .55 + u * .75 - r * .55); side = unit(r * .9 + u * .1 - f * .2)
    if floor and f[2] < -.01:                                                                                # the floor as a plane, with the soft dark of a contact under whatever stands lower than .03
        y, x = np.mgrid[:size, :size]; P = t + ((x.ravel() + .5) / size - .5)[:, None] * w * r + (.5 - (y.ravel() + .5) / size)[:, None] * w * u; k = -P[:, 2] / f[2]; P = P + k[:, None] * f; Z[:] = k; low = np.concatenate([v[v[:, 2] < .05] for v, _, _ in parts]); low = low[::max(1, len(low) // 260)]; d = np.full(len(P), 9.); near = np.hypot(P[:, 0], P[:, 1]) < .34; h = np.zeros(len(P)); Q_ = P[near]
        for q in low: h[near] = np.maximum(h[near], np.exp(-((Q_[:, 0] - q[0]) ** 2 + (Q_[:, 1] - q[1]) ** 2) / (.0002 + (.020 + q[2]) ** 2)) * np.exp(-q[2] / .025))
        fade = np.clip(1.25 - np.hypot(P[:, 0], P[:, 1]) * .75, 0, 1); I[:] = .93 - .10 * fade[:, None] - .42 * h[:, None]
    for V, Q, col in parts:
        base = np.zeros(len(V), bool); q0 = Q; ne = None
        for k in range(rounds): V, Q = refine(V, Q)
        N = normals(V, Q); D = V - t; X = np.stack([(D @ r / w + .5) * size, (.5 - D @ u / w) * size, D @ f], 1); P = X[Q]; lo, hi = P[..., :2].min(1), P[..., :2].max(1); on = (hi > 0).all(1) & (lo < size).all(1); Q, P, lo, hi = Q[on], P[on], lo[on], hi[on]; ring = (np.where(on)[0]) ; k = np.clip(np.ceil((hi - lo).max(1) * 1.5), 2, 60).astype(int)
        for n in np.unique(k):
            m = k == n; g = (np.arange(n) + .5) / n; a, b = np.meshgrid(g, g); a, b = a.ravel(), b.ravel(); W = np.stack([(1 - a) * (1 - b), a * (1 - b), a * b, (1 - a) * b], 1).astype(np.float32)
            for c0 in range(0, m.sum(), 60000 // (n * n) + 1):
                sel = np.where(m)[0][c0:c0 + 60000 // (n * n) + 1]; S = np.einsum('gk,qkc->qgc', W, P[sel]).reshape(-1, 3); M = np.einsum('gk,qkc->qgc', W, N[Q[sel]]).reshape(-1, 3); ix, iy = np.floor(S[:, 0]).astype(int), np.floor(S[:, 1]).astype(int); ok = (ix >= 0) & (ix < size) & (iy >= 0) & (iy < size); p = iy[ok] * size + ix[ok]; z = S[ok, 2].astype(np.float32); o = np.argsort(-z, kind='stable'); p, z, M = p[o], z[o], M[ok][o]; first = np.full(size * size, -1); first[p] = np.arange(len(p)); hit = np.where(first >= 0)[0]; j = first[hit]; near = z[j] < Z[hit]; hit, j = hit[near], j[near]; Z[hit] = z[j]
                nn = unit(M[j]); nn = np.where((nn @ f > .25)[:, None], -nn, nn); sh = .30 + .52 * np.maximum(nn @ key, 0) + .16 * (.5 + .5 * nn[:, 2]) + .14 * np.maximum(nn @ side, 0) + .10 * np.maximum((nn @ unit(key - f)), 0) ** 30; I[hit] = np.minimum(sh[:, None] * A(col), 1)
                if wire: ln = np.broadcast_to((np.minimum(np.minimum(a, 1 - a), np.minimum(b, 1 - b)) * 0)[None], (len(sel), n * n))
        if wire:
            E = np.unique(np.sort(np.stack([q0, np.roll(q0, -1, 1)], 2).reshape(-1, 2), axis=1), axis=0); VV = X[:len(base)]; mids = None; ne0 = None
            # on the limit surface the old edge runs through its two halves: old point, edge point, old point
            V1, Q1 = refine(parts_v0[id(q0)], q0); n0 = len(base); key_ = np.sort(np.stack([q0, np.roll(q0, -1, 1)], 2).reshape(-1, 2), axis=1); uq = np.unique(key_[:, 0].astype(np.int64) * n0 + key_[:, 1]); a_, b_ = uq // n0, uq % n0; e_ = n0 + np.arange(len(uq))
            for s0, s1 in ((a_, e_), (e_, b_)):
                for h in np.linspace(0, 1, 40): S = X[s0] * (1 - h) + X[s1] * h; ix, iy = np.floor(S[:, 0]).astype(int), np.floor(S[:, 1]).astype(int); ok = (ix >= 0) & (ix < size) & (iy >= 0) & (iy < size); p = iy[ok] * size + ix[ok]; see = S[ok, 2] < Z[p] + .0022; I[p[see]] = I[p[see]] * .25 + A([.10, .16, .30]) * .6
    return (np.clip(I, 0, 1) ** (1 / 1.15) * 255).astype(np.uint8).reshape(size, size, 3)
parts_v0 = {}
def png(path, a): h, w = a.shape[:2]; raw = np.concatenate([np.zeros((h, 1), np.uint8), a.reshape(h, -1)], 1).tobytes(); c = lambda t, d: struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d)); open(path, 'wb').write(b'\x89PNG\r\n\x1a\n' + c(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 2, 0, 0, 0)) + c(b'IDAT', zlib.compress(raw, 6)) + c(b'IEND', b''))
VIEW = dict(lips=((.25, -1, .22), (.02, -.225, .385), .14), lipside=((1, -.45, .15), (.02, -.225, .385), .14), scoop=((-.35, -1, .33), (.33, -.04, .665), .30), scooplow=((-.2, -1, -.35), (.33, -.04, .665), .30), sit=((-.42, -.9, .315), (0, 0, .30), .72), flank=((1, -.05, .12), (0, 0, .5), 1.1), face=((-.10, -1, .05), (0, -.1, .47), .46), browL=((.75, -.8, .35), (.09, -.19, .49), .26), browR=((-.75, -.8, .35), (-.09, -.19, .49), .26), cup=((-.35, -1, -.12), (.33, -.04, .64), .30), cupside=((.9, -.5, .35), (.33, -.04, .64), .30), arm=((.35, -1, .35), (.22, -.12, .35), .36), armside=((1, -.35, .3), (.22, -.12, .35), .36), armback=((.8, .8, .3), (.22, -.08, .35), .36), armtop=((.5, -.4, 1), (.22, -.13, .35), .36), pit=((-.1, -1, .9), (.20, -.12, .36), .20), hand=((.5, -.3, .9), (.197, -.262, .312), .17), palm=((.3, -.5, -.9), (.197, -.262, .312), .17), tips=((0, -1, .15), (.197, -.262, .312), .17), thumb=((-1, -.3, .3), (.197, -.262, .312), .17), front=((0, -1, .1), (0, 0, .5), 1.1), hero=((-.42, -.9, .315), (0, 0, .5), 1.1), low=((-.25, -1, -.55), (0, -.02, .06), .42), under=((-.0, -.35, -1), (0, -.01, .02), .40), feet=((-.42, -.9, .30), (.0, -.10, .06), .42), bowl=((-.42, -.9, .55), (0, 0, .20), .72), soup=((-.42, -.9, 1.1), (0, -.08, .25), .60), side=((1, 0, .1), (0, 0, .5), 1.1), back=((0, 1, .15), (0, 0, .5), 1.1))
if __name__ == '__main__':
    import skin, time
    t0 = time.time(); a = [x for x in sys.argv[1:] if x[:1] != '-']; V, Q, F = skin.build(); print('CAGE', skin.quality(V, Q), round(time.time() - t0, 1), 's'); parts = [(V, Q, (.86, .82, .76))]; parts_v0[id(Q)] = V; '-noskin' in sys.argv and parts.clear(); size = int(a[2]) if len(a) > 2 else 480
    if '-all' in sys.argv:
        import props; COL = dict(bowl=(.62, .22, .14), broth=(.80, .55, .26), ladle=(.62, .22, .14), stub=(.62, .22, .14), bean=(.8, .66, .42), pod=(.45, .60, .22), lash=(.75, .6, .3), garnish=(.93, .92, .84))
        for k, (v, q, f) in props.all_props().items():
            if k in COL and k not in ' '.join(x for x in sys.argv if x[:6] == '-hide='): parts.append((v, q, COL[k])); parts_v0[id(q)] = v; print('PART', k, {a: b for a, b in skin.quality(v, q).items() if a in ('quads', 'border', 'nonmanifold', 'flipped', 'angle')})
    P = V[Q]; e1 = unit(np.roll(P, -1, 1) - P); e0 = -np.roll(e1, 1, 1); an = np.degrees(np.arccos(np.clip((e0 * e1).sum(2), -1, 1))).min(1); M = np.stack([skin.HX, skin.FWD, skin.HZ], 1); left = P.mean(1)[:, 0] > 0
    for i in [i for i in np.argsort(an) if left[i]][:6]: print('THIN', round(float(an[i]), 1), 'at', np.round(P[i].mean(0), 3).tolist(), 'hand', np.round((P[i].mean(0) - skin.WRI) @ M, 3).tolist(), 'digit', F['digit'][Q[i]].tolist(), 's', np.round(F['arm_s'][Q[i]], 3).tolist())
    vs = a[1].split(','); w = [draw(parts, camera(*VIEW[v.rstrip('#')]), size, v[-1] == '#') for v in vs]; k = 4 if len(w) > 4 else len(w); w += [np.full_like(w[0], 255)] * (-len(w) % k); png(a[0], np.concatenate([np.concatenate(w[i:i + k], 1) for i in range(0, len(w), k)], 0)); print('SEEN', len(vs), round(time.time() - t0, 1), 's')
