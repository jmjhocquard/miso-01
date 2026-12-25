"""The strings of the pose lab on the exported model: do hands and arms stay out of the bowl and out of him, alone and in any mixture?
<python of Blender> scripts/tests/strings_check.py [mixtures] [seed]      The mixing is the same as in web/src/stage/strings.ts."""
import sys, os, types, json; H = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [H, os.path.join(os.path.dirname(H), 'build')]; sys.modules.setdefault('bpy', types.ModuleType('bpy'))
import numpy as np, glb_pose, props, textures, skin
from glb_pose import trs, B
def qmul(a, b): x, y, z, w = a; X, Y, Z, W = b; return np.array([w * X + x * W + y * Z - z * Y, w * Y - x * Z + y * W + z * X, w * Z + x * Y - y * X + z * W, w * W - x * X - y * Y - z * Z])
def turn(q, v): p = qmul(qmul(q, np.array([*v, 0.])), np.array([-q[0], -q[1], -q[2], q[3]])); return p[:3]
ARM = ('clav', 'delt', 'uppe', 'elbo', 'fore', 'hand', 'twis', 'wris', 'f1a_', 'f1b_', 'f2a_', 'f2b_', 'f3a_', 'f3b_', 'f4a_', 'f4b_'); LOOSE, ROOM = .7, 1.1        # a hand in the air goes with him, a hand on the rim stays there
def ease(x): x = min(1, max(0, x)); return x * x * (3 - 2 * x)
class Strings:
    def __init__(s, path): s.d = json.load(open(path)); s.by = {q['id']: q for q in s.d['strings']}
    def one(s, q, v):
        """The rigid motions of one string at a value, between its measured values."""
        at = q['at']; way = q['way']; I = [0, 0, 0, 0, 0, 0, 1, 1, 1, 1]; k = sorted([(a, i) for i, a in enumerate(at)] + [(q['home'], -1)]); j = int(np.searchsorted([a for a, _ in k], v, 'right')) - 1; j = min(max(j, 0), len(k) - 2); (a, i0), (b, i1) = k[j], k[j + 1]; u = min(1, max(0, (v - a) / (b - a)))
        g = lambda i, n: np.array((way[i][n] + [1, 1, 1])[:10] if i >= 0 else I, float); out = {}
        for n, name in enumerate(q['bones']): e = g(i0, n) * (1 - u) + g(i1, n) * u; e[3:7] /= np.linalg.norm(e[3:7]); out[name] = e
        return out
    def share(s, vals):
        """There is only so much room between him and the rim: the movements of the body share it. The page moves the other sliders back in the same way."""
        k = [q for q in s.d['strings'] if q['joint'] == 'body']; far = sum(vals.get(q['id'], 0) / (q['hi'] if vals.get(q['id'], 0) > 0 else q['lo']) for q in k); return vals if far <= ROOM else {**vals, **{q['id']: vals[q['id']] * ROOM / far for q in k if q['id'] in vals}}
    def pose(s, vals):
        """Later strings of the list lie further out: each is carried out in the space of the parent after the ones before it."""
        loc = {n: [np.array(r[:3]), np.array(r[3:7]), np.array(r[7:])] for n, r in s.d['rest'].items()}; free = {h: ease(vals.get('lift_' + h, 0) / LOOSE) for h in 'LR'}; order = s.d.get('order') or [q['id'] for q in reversed(s.d['strings'])]
        for id_ in order:
            q = s.by[id_]; v = vals.get(id_, q['home']); v = v * ease((vals.get('lift_' + id_[-1], 0) - .45) / .55) if id_[:4] == 'wave' else v
            if abs(v - q['home']) < 1e-9: continue
            for n, e in s.one(q, v).items():
                if q['joint'] in ('bowl', 'body') and n[-2:] in ('_L', '_R') and n[4:8] in ARM: k = 1 - free[n[-1]]; e[:3] *= k; e[3:7] = e[3:7] * k + np.array([0, 0, 0, 1 - k]); e[3:7] /= np.linalg.norm(e[3:7]); e[7:] = 1 + (e[7:] - 1) * k
                l = loc[n]; l[0] = turn(e[3:7], l[0]) + e[:3]; l[1] = qmul(e[3:7], l[1]); l[2] = l[2] * e[7:]
        return loc
def main():
    root = os.path.dirname(H); m = glb_pose.Model(os.path.join(root, 'exports/source/miso_raw.glb')); S = Strings(os.path.join(root, 'exports/strings.json')); rng = np.random.default_rng(int(sys.argv[2]) if len(sys.argv) > 2 else 1); many = int(sys.argv[1]) if len(sys.argv) > 1 else 900
    m.pose('Soak', 0); base = [[np.array(x.get('translation', (0, 0, 0)), float), np.array(x.get('rotation', (0, 0, 0, 1)), float), np.array(x.get('scale', (1, 1, 1)), float)] for x in m.nodes]
    for node, path, T, V, how in m.clips['Soak']: base[node][dict(translation=0, rotation=1, scale=2)[path]] = V[0]
    far = max((float(np.abs(base[m.name[n]][0] - np.array(r[:3])).max()), n) for n, r in S.d['rest'].items() if n != 'DEF_bowl'); turn_ = max((1 - abs(float(base[m.name[n]][1] @ np.array(r[3:7]))), n) for n, r in S.d['rest'].items() if n != 'DEF_bowl'); print('REST against the clip: place', far, 'turn', turn_)
    arm = m.share('skin', ('clav', 'delt', 'upper', 'elbow', 'fore', 'twist', 'hand', 'wrist', 'f1', 'f2', 'f3', 'f4')) > .6; low = m.share('skin', ('elbow', 'fore', 'twist', 'hand', 'wrist', 'f1', 'f2', 'f3', 'f4')) > .9
    names = [a + '_' + b for b in 'LR' for a in ('clav', 'delt', 'upper', 'elbow', 'fore', 'twist', 'hand', 'wrist', 'f1', 'f2', 'f3', 'f4')]; which = np.stack([m.share('skin', tuple(f'DEF_{n[:-2]}{e}_{n[-1]}' for e in ('', 'a', 'b'))) for n in names]).argmax(0); part = {}
    def show(vals):
        loc = [list(x) for x in base]
        for n, l in S.pose(vals).items(): loc[m.name[n]] = l if n != 'DEF_bowl' else [turn(np.array([1., 0, 0, 1]) / 2 ** .5 * 0 + np.array([0, 0, 0, 1.]), l[0]), l[1], l[2]]
        W = {}
        def world(i):
            if i not in W: x = trs(*loc[i]); W[i] = world(m.up[i]) @ x if i in m.up else x
            return W[i]
        m.W = np.stack([world(j) for j in m.joints]); m.D = m.W @ m.ibm
    def depth():
        P = m.mesh('skin'); q = m.local(P, 'DEF_bowl'); d = textures.polygon(np.hypot(q[:, 0], q[:, 1]), q[:, 2], props.SEC, 0); b = m.local(P, 'DEF_body')[low]; inside = np.interp(b[:, 2], skin._p[skin._k:, 0], skin._p[skin._k:, 1]) - np.hypot(b[:, 0], b[:, 1] / .91); inside[(b[:, 2] < .20) | (b[:, 2] > .52)] = -1
        part['is'] = names[int(which[np.nonzero(arm)[0][d[arm].argmax()]])]; return float(d[arm].max()), float(d[~arm].max()), float(inside.max())
    show({}); print('at rest: arm in bowl, body in bowl, arm in body', [round(x, 4) for x in depth()]); bad = []
    for q in S.d['strings']:
        r = []
        for v in (q['lo'], q['hi'], *q['at']): show({q['id']: v, **({'lift_' + q['id'][-1]: 1} if q['id'][:4] == 'wave' else {})}); r.append((depth(), v))
        w = [max(r, key=lambda x: x[0][k]) for k in range(3)]; print(f"{q['id']:8}", ' | '.join(f'{x[0][k]:.4f} at {x[1]:.3f}' for k, x in enumerate(w)), flush=True)
    worst = []
    for i in range(many):
        vals = {q['id']: float(rng.uniform(q['lo'], q['hi'])) for q in S.d['strings'] if q['joint'] in ('bowl', 'body', 'hand_L', 'hand_R') and rng.random() < .6}; vals = S.share(vals); show(vals); worst.append((depth(), {part['is']: 0., **vals}))
    top = [max(x[0][k] for x in worst) for k in range(3)]; ok = top[0] <= .0065 and top[2] <= -.0060; print('MIX', many, 'arm in bowl', round(top[0], 4), 'limit .0065, arm in body', round(top[2], 4), 'limit -.0060')
    if not ok: [print('   ', {a: round(b, 3) for a, b in x[1].items()}) for x in sorted(worst, key=lambda x: -x[0][0])[:4]]
    print('RESULT', 'PASS' if ok else 'FAIL'); return 0 if ok else 1
if __name__ == '__main__': sys.exit(main())
