"""Measures every clip, frame by frame: joints inside their limits, no jerks, no skin inside the bowl or the body, feet on the ground, the ladle where it should be, the bean never lost.
python check.py [clip ...]   Writes build/check.json. The numbers in TOL are the promise; they are not to be loosened to make a clip pass.
This is the plain form without Blender; fingers, eyes, lids, ladle and bean against each other: touch.py."""
import sys, os, json, math, time
os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')                      # one thread each: many processes at once, half the time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(os.path.dirname(HERE), 'build')]
import numpy as np, form, rig, puppet as P
from form import A
from rig import BONES, unit
TOL = dict(clay=.0065, body=.0060, floor=.0040, under=.0080, miss=.006, ladle=.012, cup_clay=.0040, cup_body=.0060, stem_clay=.0040, stem_body=.0060, food_clay=.0040, food_arm=.0040, food_body=.0060, swim=.0200, leg=1.65, leg_jump=.80, step=46., hand_step=60., slide=.0030, stretch=1.045, jolt=22., gaze=23.01, gaze_up=19.01, ends=.0015, turn=.6, joint=0)
# stretch, leg: what the pose asks for, before the solver holds the arm at STRETCH and the leg at LEG_MAX. More than this and the hand or the foot is not where the move puts it.
# gaze, gaze_up: these two cannot fail while the solver cuts every look at LIMITS['gaze']; they prove that it does. Moves may ask for more (r['asked']): then the eyes wait at their stop.
# ends, turn: every bone against the rest pose of its place, and a loop against itself as well. .6 degrees move a point half a unit from its joint by .0052, less than 1 mm. The bean may roll in its ladle.
# joint: frames on which an arm, as it goes out, is past LIMITS. natural() is soft and pushing and smoothing come after it, so this can happen.
_c = {}
def skin():
    if not _c:
        import cage
        import hashlib
        b_ = os.path.join(os.path.dirname(HERE), 'build'); f = os.path.join(b_, 'cache', 'check_' + hashlib.sha1(b''.join(open(q, 'rb').read() for q in (b_ + '/cage.py', b_ + '/form.py', b_ + '/fields.py', HERE + '/rig.py'))).hexdigest()[:12] + '.npz')
        if not os.path.exists(f): V, Q, F = cage.build(); W = rig.skin_weights(V, Q, F); os.makedirs(os.path.dirname(f), exist_ok=True); np.savez(f + '.%d.npz' % os.getpid(), V=V, names=A(list(W)), M=np.stack(list(W.values()), 1), **{'F_' + k: x for k, x in F.items()}); os.replace(f + '.%d.npz' % os.getpid(), f)
        z = np.load(f); V, M, names = z['V'], z['M'], [str(n) for n in z['names']]; F = {k[2:]: z[k] for k in z.files if k.startswith('F_')}; _c.update(V=V, F=F, names=names, M=M); _c['foot'] = {S: np.where((F['leg'] * s > 0) & (F['leg_s'] > .9))[0] for S, s in P.SIDES}; q = V[:, :3]; _c['free'] = form.bulb(q) > .004; _c['stem'] = np.where((M[:, [names.index(f'stalk_{i}') for i in range(4, 9)]].sum(1) > .9) & (form.bulb(q) > .03))[0]      # the stalk where it hangs free
    return _c
def cup_points():
    """The whole ladle: cup, rim and neck."""
    if 'cup' not in _c: import parts; _c['cup'] = parts.ladle_points(.007)
    return _c['cup']
def food():
    """What swims in the broth: points, and which piece each belongs to."""
    if 'food' not in _c: import parts; o = parts.food(); q = A(o['V']); c = A([BONES[f'float_{j}'].p for j in range(len(rig.FLOATS))]); own = np.linalg.norm(q[:, None] - c[None], axis=2).argmin(1); _c['food'] = (q[::4], own[::4])
    return _c['food']
def lbs(V, W, B): return np.einsum('nb,bij,nj->ni', W, B[:, :3, :3], V) + W @ B[:, :3, 3]
REST = {n: np.block([[b.R, b.p[:, None]], [np.zeros((1, 3)), np.ones((1, 1))]]) for n, b in BONES.items()}; INV = {n: np.linalg.inv(m) for n, m in REST.items()}
def ang(a, b): return np.degrees(np.arccos(np.clip((a * b).sum(-1), -1, 1)))
def rot_ang(A_, B_): return np.degrees(np.arccos(np.clip((np.einsum('nij,nij->n', A_, B_) - 1) / 2, -1, 1)))
def past(q):
    """The first joint of an arm that is past what his body allows: name, value, limit. q: angles() of one frame."""
    L = P.LIMITS; back = L['back'] + (L['back_up'] - L['back']) * P.sstep(0, 35, q['raise_'])
    for k, lo, hi in (('raise_', -90, L['raise_']), ('back', -1, back), ('across', L['across'], 1), ('elbow', *L['elbow']), ('roll', *(L['roll'] if q['elbow'] > 3 else (-180, 180))), ('wrist', 0, L['wrist']), ('twist', *L['twist'])):
        if q[k] < lo - 1e-3 or q[k] > hi + 1e-3: return k, round(float(q[k]), 2), round(float(lo if q[k] < lo else hi), 2)
def rest(place):
    """The pose a place promises. In bed the stalk hangs loose."""
    c = P.Clip('h', 2, place); c = c.k('stf', 0, .05, 2, .05) if place == 'bed' else c; return {n: [x[0] for x in v] for n, v in P.solve(c)[0].items()}
def apart(a, b):
    """Two poses: the largest way between two bones, and the largest turn in degrees. Compared in their parents."""
    ks = [n for n in a if n != 'bean' and not n.startswith('float')]; way = max((float(np.abs(a[n][0] - b[n][0]).max()), n) for n in ks); return way, max((float(2 * np.degrees(np.arccos(np.clip(abs(a[n][1] @ b[n][1]), 0, 1)))), n) for n in ks)
def measure(c, every=int(os.environ.get('EVERY', 2))):
    out, rep = P.solve(c); K = skin(); F = K['F']; N = c.n + 1; r = dict(miss=max([m[2] for m in rep['miss']] or [0]), ladle=max([m[1] for m in rep['reach']] or [0]), limit=len(rep['limit'])); W = [P.worlds(out, i) for i in range(N)]
    ext = {}; at = {}; r['joint'] = 0
    for S, s in P.SIDES:
        C = A([w['chest'][:3, :3] for w in W]); C = C / np.linalg.norm(C, axis=1, keepdims=True); j = lambda b: A([w[b + S][:3, 3] for w in W]); d1, d2 = unit(j('fore_') - j('upper_')), unit(j('hand_') - j('fore_')); L = np.linalg.norm(j('fore_') - j('upper_'), axis=1) / form.UL; H = A([w['hand_' + S][:3, :3] for w in W]); Cd = lambda d: np.einsum('nji,nj->ni', C, d)
        a, b = Cd(d1), Cd(d2); Hc = np.einsum('nji,njk->nik', C, H); q = [P.angles(s, a[i], b[i], Hc[i]) for i in range(N)]
        for i, x in enumerate(map(past, q)):
            if x: r['joint'] += 1; at.setdefault('joint', (i, S, *x))
        for k in q[0]: v = [x[k] for x in q]; o = ext.get(k, (9e9, -9e9)); ext[k] = (min(o[0], *v), max(o[1], *v))
        r['step'] = max(r.get('step', 0), ang(a[1:], a[:-1]).max(), ang(b[1:], b[:-1]).max()); jl = max(np.degrees(np.linalg.norm(v[2:] - 2 * v[1:-1] + v[:-2], axis=1)).max() for v in (a, b)); r['jolt'] = max(r.get('jolt', 0), float(jl)); hs = rot_ang(Hc[1:], Hc[:-1]); r['hand_step'] = max(r.get('hand_step', 0), hs.max()); r['stretch'] = max(r.get('stretch', 0), float(L.max()))
    r['joints'] = {k: (round(v[0], 2), round(v[1], 2)) for k, v in ext.items()}
    arm = np.where((F['arm'] != 0) & ((F['arm_s'] > .055) | (F['digit'] > 0) | (F['palm'] > 0)) & K['free'])[0]; low = np.where((F['bulb'] > 0) & (K['V'][:, 2] < .40))[0]; pts = np.r_[arm, low]; na = len(arm); clay = body = under = 0.; G0 = np.r_[np.where((F['bulb'] > 0) & (K['V'][:, 2] < 9))[0], arm]
    floor = 0.
    for i in range(0, N, every):
        B = np.stack([W[i][n] @ INV[n] for n in K['names']]); X = lbs(K['V'][pts], K['M'][pts], B); Bw = np.linalg.inv(W[i]['bowl'] @ INV['bowl']); Y = X @ Bw[:3, :3].T + Bw[:3, 3]; d = form.bowl(Y); m = -d.min()
        if m > clay: clay = m; at['clay'] = (i, 'arm' if d.argmin() < na else 'body', [round(float(v), 3) for v in Y[d.argmin()]])
        X2 = lbs(K['V'][G0], K['M'][G0], B); v_ = np.where(np.hypot(*((X2 - W[i]['bowl'][:3, 3])[:, :2].T)) > .42, -X2[:, 2], -9); m = v_.max(); q_ = G0[v_.argmax()]
        if m > under: under = float(m); at['under'] = (i, 'arm' if F['arm'][q_] else 'body', K['V'][q_].round(2).tolist())
        Cw = np.linalg.inv(W[i]['torso'] @ INV['torso'])                                            # the body as it is in this frame, squashed or stretched
        Z = X[:na] @ Cw[:3, :3].T + Cw[:3, 3]; d = form.bulb(Z); m = -d.min()
        if m > body: body = m; at['body'] = (i, int(arm[d.argmin()]), round(float(F['arm_s'][arm[d.argmin()]]), 3), int(F['digit'][arm[d.argmin()]]), 'L' if F['arm'][arm[d.argmin()]] > 0 else 'R')
        L4 = W[i]['ladle'] @ INV['ladle']; X = cup_points() @ L4[:3, :3].T + L4[:3, 3]; Y = X @ Bw[:3, :3].T + Bw[:3, 3]; m = -form.bowl(Y).min(); Z = X @ Cw[:3, :3].T + Cw[:3, 3]; m2 = -form.bulb(Z).min()
        if m > r.get('cup_clay', 0): r['cup_clay'] = float(m); at['cup_clay'] = (i, Y[form.bowl(Y).argmin()].round(3).tolist())
        if m2 > r.get('cup_body', 0): r['cup_body'] = float(m2); at['cup_body'] = (i, Z[form.bulb(Z).argmin()].round(3).tolist())
        X = lbs(K['V'][K['stem']], K['M'][K['stem']], B); Y = X @ Bw[:3, :3].T + Bw[:3, 3]; Z = X @ Cw[:3, :3].T + Cw[:3, 3]
        for k, d, q_ in (('stem_clay', form.bowl(Y), Y), ('stem_body', form.bulb(Z), Z)):
            if -d.min() > r.get(k, 0): r[k] = float(-d.min()); at[k] = (i, q_[d.argmin()].round(3).tolist())
        q_, own = food(); M_ = np.stack([np.linalg.inv(W[i]['bowl']) @ W[i][f'float_{j}'] @ INV[f'float_{j}'] for j in range(len(rig.FLOATS))])[own]; Y = np.einsum('nij,nj->ni', M_[:, :3, :3], q_) + M_[:, :3, 3]; swims = np.abs(M_[:, 2, 3] + (M_[:, 2, :3] * A([BONES[f'float_{j}'].p for j in range(len(rig.FLOATS))])[own]).sum(1) - form.BROTH) < .02; Y_ = Y; d = np.where(swims, form.bowl(Y), 9)      # only while it swims
        if -d.min() > r.get('food_clay', 0): r['food_clay'] = float(-d.min()); at['food_clay'] = (i, rig.FLOATS[own[d.argmin()]][0], Y[d.argmin()].round(3).tolist())
        Z = ((Y_ @ W[i]['bowl'][:3, :3].T + W[i]['bowl'][:3, 3]) @ Cw[:3, :3].T + Cw[:3, 3]); d = np.where(swims, form.bulb(Z), 9)
        if -d.min() > r.get('food_body', 0): r['food_body'] = float(-d.min()); at['food_body'] = (i, rig.FLOATS[own[d.argmin()]][0], int(own[d.argmin()]))
        for S, s in P.SIDES:                                                                        # an arm in the broth: its balls against the pieces that swim
            J, E_, H_ = (W[i][b + S][:3, 3] for b in ('upper_', 'fore_', 'hand_')); d1, d2 = unit(E_ - J), unit(H_ - E_); k_ = np.linalg.norm(E_ - J) / form.UL; R_ = W[i]['hand_' + S][:3, :3]; Q, rq = P.hand_pts(s, P.HAND['relax']); b_ = np.concatenate([A([np.r_[P.arm_place(J, d1, d2, k_, x), np.interp(x, *form.ARM_R)] for x in P.ALONG]), np.c_[H_ + Q[:P.PALM_N] @ R_.T, rq[:P.PALM_N]]]); b_[:, :3] = b_[:, :3] @ Bw[:3, :3].T + Bw[:3, 3]; d = b_[:, 3] - np.linalg.norm(Y_[:, None] - b_[None, :, :3], axis=2); d = np.where(swims[:, None], d, -9)
            if d.max() > r.get('food_arm', 0): j_ = np.unravel_index(d.argmax(), d.shape); r['food_arm'] = float(d.max()); at['food_arm'] = (i, S, rig.FLOATS[own[j_[0]]][0], int(j_[1]))
        for S, s in P.SIDES:
            f_ = K['foot'][S]; X = lbs(K['V'][f_], K['M'][f_], B); Y = X @ Bw[:3, :3].T + Bw[:3, 3]; inside = (np.hypot(Y[:, 0], Y[:, 1]) < .30) & (Y[:, 2] > .02) & (Y[:, 2] < .30)
            f0 = max(np.max(np.where(inside, form.FLOOR - Y[:, 2], -9)), np.max(np.where(~inside & (np.hypot(Y[:, 0], Y[:, 1]) > .40), -X[:, 2], -9)))
            if f0 > floor: floor = float(f0); at['floor'] = (i, S)
    # how far the eyes turn, and how far a foot that stands on the table moves over it from one frame to the next: the point of the sole that keeps the ground best
    look = up = 0.
    for S, s in P.SIDES:
        E = A([np.linalg.inv(w['socket_' + S][:3, :3]) @ w['eye_' + S][:3, :3] for w in W]); look = max(look, float(np.abs(np.degrees(np.arctan2(-E[:, 0, 1], E[:, 1, 1])) + 6 * s).max())); up = max(up, float(np.abs(np.degrees(np.arctan2(E[:, 2, 1], E[:, 2, 2]))).max()))
    r['gaze'], r['gaze_up'] = look, up; r['asked'] = dict(gaze=rep['gaze'], stretch=rep['stretch'][0], leg=rep['leg'][0]); r['stretch'] = max(r['stretch'], rep['stretch'][0]); at['stretch'], at['leg'] = rep['stretch'][1:], rep['leg'][1:]; far = max(rep['off'], key=lambda x: x[2], default=('', 0, 0.)); r['off'] = far[2]; at['off'] = far[1::-1]; slide = 0.; old = {}
    for i in range(N):
        B = np.stack([W[i][n] @ INV[n] for n in K['names']])
        for S, s in P.SIDES:
            f_ = K['foot'][S]; X = lbs(K['V'][f_], K['M'][f_], B); on = (X[:, 2] < .004) & (np.hypot(*((X - W[i]['bowl'][:3, 3])[:, :2].T)) > .42)
            if S in old:
                both = on & old[S][1]
                if both.any():
                    m = float(np.linalg.norm((X - old[S][0])[both, :2], axis=1).min())
                    if m > slide: slide = m; at['slide'] = (i, S)
            old[S] = (X, on)
    r['slide'] = slide
    r['leg'] = float(max(rep['leg'][0], *(out['leg_' + S][2][:, 1].max() for S in 'LR'))); r['leg_jump'] = float(max(np.abs(np.diff(out['leg_' + S][2][:, 1])).max() for S in 'LR'))
    r.update(under=under, clay=float(clay), body=float(body), floor=floor, at=at); first, last = ({n: [x[i] for x in v] for n, v in out.items()} for i in (0, -1)); meet = [(0, *apart(first, rest(c.start))), (N - 1, *apart(last, rest(c.end)))] + ([(N - 1, *apart(first, last))] if c.loop else [])
    X = np.stack([np.asarray(out[f'float_{j}'][0]) for j in range(len(rig.FLOATS))], 1); free = np.ones(X.shape[:2], bool)      # swim: how much a piece in the broth changes its speed from one frame to the next, and whether it begins and ends where it does in the moves before and after
    for f0, j, where, t_, k in c.foods: free[max(0, f0 - 1) if where not in ('back', 'new') else f0 + t_ + 2:, j] = where in ('back', 'new')
    a_ = np.linalg.norm(np.diff(X, 2, axis=0), axis=2) * (free[2:] & free[1:-1] & free[:-2]); j_ = np.unravel_index(a_.argmax(), a_.shape); r['swim'] = float(a_.max()); at['swim'] = (int(j_[0]) + 1, rig.FLOATS[j_[1]][0], int(j_[1])); swam = lambda a, b: max((float(np.abs(a[f'float_{j}'][0] - b[f'float_{j}'][0]).max()), f'float_{j}') for j in range(len(rig.FLOATS))); meet = [(f, max(w, swam(p, q)), t) for (f, w, t), (p, q) in zip(meet, [(first, rest(c.start)), (last, rest(c.end)), (first, last)])]
    for k, j in (('ends', 1), ('turn', 2)): m = max(meet, key=lambda x: x[j][0]); r[k] = m[j][0]; at[k] = (m[0], m[j][1])
    r['bad'] = [k for k, t in TOL.items() if r.get(k, 0) > t]; return r, out, rep
def one(name):
    import clips
    try: r = measure(clips.CLIPS[name]())[0]
    except Exception as e: import traceback; r = dict(bad=['failed'], error=traceback.format_exc(limit=-3))
    return name, r
if __name__ == '__main__':
    import clips
    from concurrent.futures import ProcessPoolExecutor
    names = [n for n in clips.CLIPS if len(sys.argv) < 2 or n in sys.argv[1:]]; t = time.time(); skin(); res = {}
    with ProcessPoolExecutor(int(os.environ.get('JOBS', 12))) as ex:
        for n, r in ex.map(one, names):
            res[n] = r
            if 'error' in r: print(n, r['error']); continue
            print(f"{n:15s} arm step {r['step']:4.0f} hand {r['hand_step']:4.0f} jolt {r['jolt']:4.1f} | clay {r['clay']:.4f} body {r['body']:.4f} floor {r['floor']:.4f} under {r['under']:.4f} | short {r['miss']:.3f} ladle {r['ladle']:.3f} leg {r['leg']:.2f} {r['leg_jump']:.2f} cup {r.get('cup_clay', 0):.4f} {r.get('cup_body', 0):.4f} stem {r.get('stem_clay', 0):.4f} {r.get('stem_body', 0):.4f} food {r.get('food_clay', 0):.4f} {r.get('food_arm', 0):.4f} {r.get('food_body', 0):.4f} swim {r['swim']:.4f} ends {r['ends']:.4f} {r['turn']:.1f} off {r['off']:.3f} | {' '.join(r['bad']) or 'ok'}  {[(k, r['at'].get(k)) for k in r['bad'] if k in r['at']] or ''}")
    p = os.path.join(os.path.dirname(HERE), 'build', 'check.json'); old = json.load(open(p)) if os.path.exists(p) and len(sys.argv) > 1 else {}; old.update(res); json.dump(old, open(p, 'w'), indent=0, default=float); print(len(res), 'clips,', sum(bool(r['bad']) for r in res.values()), 'with findings,', round(time.time() - t, 1), 's')
    sys.exit(any(r['bad'] for r in res.values()))
