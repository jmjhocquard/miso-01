"""Turns the keys of clips.py into actions on the controls. Hand-set channels become sparse Bezier keys that can be edited; the masses that answer them are solved here and written on every frame.
blender -b scripts/blend/wip.blend --python scripts/build/anim.py -- OUT.blend [clip,clip]"""
import sys, os, math, time
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__))]
import bpy, numpy as np
from bpy_extras import anim_utils
from mathutils import Matrix, Vector, Quaternion, Euler
import pose, props, clips, skin, slosh, roll, arms
from skin import A
from curves import SUB, FPS, Loop, tangents, value, spring, acc
SEG = 8
def cup():
    """Inner surface of the ladle as height over radius, in its own frame, and the bean inside it."""
    p = [(r, z) for r, z in props.LSEC]; i = max(range(len(p)), key=lambda k: p[k][1]); inn = p[i:][::-1]; R = np.array(props.rot('Y', props.LTILT)); V = (props.bean()[0] - props.LC) @ R / props.LS; return A([q[0] for q in inn]), A([q[1] for q in inn]), V, R
class Film:
    def __init__(f, toy): f.t = toy; f.P = toy.P; f.r, f.z, f.bean, f.R = cup(); f.c0 = f.bean.mean(0); rel = lambda n: toy.B[n].matrix_local.copy(); f.L0, f.B0, f.S8 = rel('CTRL_ladle'), rel('CTRL_bean'), rel('CTRL_stalk_8'); f.H0 = rel('MCH_hand_L'); f.foot = roll.ring(props.FOOT)
    def update(f): f.t.arm.update_tag(); bpy.context.view_layer.update()
    def rest_in_cup(f, ox, oy, roll):
        """Lowest place of the bean at an offset in the cup: turned by rolling, then lifted until it only touches."""
        a = Vector((-oy, ox, 0)); q = Quaternion(a.normalized(), roll) if a.length > 1e-9 else Quaternion(); M = np.array(q.to_matrix()); V = (f.bean - f.c0) @ M.T; rr = np.hypot(V[:, 0] + f.c0[0] + ox, V[:, 1] + f.c0[1] + oy); dz = float((np.interp(rr, f.r, f.z) - V[:, 2]).max()); return A([ox, oy, dz + .004]), q
    def make(f, name, n, K, loop=False, own={}, droop={}):
        """All channels of one clip as arrays over the frames 0..n."""
        ch = {k: K.get(k, [(0, v), (n, v)]) for k, v in clips.REST.items()}; ch = {k: Loop(v) for k, v in ch.items()} if loop else ch; warm = n if loop else 0; ff = np.arange(-warm * SUB, n * SUB + 1) / SUB; fr = np.arange(n + 1); idx = (fr + warm) * SUB; at = lambda k, q=None: value(ch[k], ((ff if q is None else q) % n if loop else (ff if q is None else q)))
        fade = np.ones(n + 1) if loop else 1 - pose_sstep(n - 13, n - 1, fr); t = f.t; push = np.zeros(len(ff))
        for g, a in K.get('push', []): push += a * np.exp(-.5 * (((ff % n if loop else ff) - g) / 1.2) ** 2)
        G = f.floor(name, K, at, ff, n, loop); az = acc(at('z') + G['z'], 13); ax = acc(G['x'] + .55 * np.radians(G['ky']), 11); ay = acc(G['y'] - .55 * np.radians(G['kx']), 11); arx, ary, arz = (acc(np.radians(at(k)), 60) for k in ('rx', 'ry', 'rz')); adz = acc(np.radians(at('dz')), 40)
        sy = spring(3.4 * az - .55 * ary + 1.6 * ax + 6 * push, 2.4, .20); sx = spring(.45 * arx - .30 * (arz + adz) - 1.6 * ay, 2.2, .20); D = {}
        look = lambda s, d: np.interp(ff[idx] - d, ff, s)                                                         # each segment of the stalk answers a little later than the one below
        for i in range(1, SEG + 1):
            k = 1.15 ** (i - 4.5) / sum(1.15 ** (j - 4.5) for j in range(1, SEG + 1)); wy, wx = look(sy, 1.0 * i) * k * fade, look(sx, 1.0 * i) * k * fade; B = t.B[f'CTRL_stalk_{i}'].matrix_local.to_3x3(); D[f'CTRL_stalk_{i}'] = [(B.inverted() @ Matrix.Rotation(b, 3, 'Y') @ Matrix.Rotation(a, 3, 'X') @ B).to_euler() for a, b in zip(wx, wy)]
        S = dict({k: v[idx] for k, v in G.items()}, walk=arms.walk(lambda k, i: float(value(ch[k], i)), n, pose.GRIP, loop, own=own, droop=droop), drops=f.drops(K.get('drops', []), n)); f.soup(S, at, ff, idx, n, loop, fade, G, K); pod = spring(1.4 * az + 1.2 * ax + .5 * np.radians(np.gradient(G['ky'])) * SUB * FPS, 2.0, .16); S['pod'] = (look(pod, 1) * fade, look(pod, 3) * fade)
        J, Dl = [], []
        for i in fr: f.pose_main(ch, D, S, i, n); f.update(); M = f.P['CTRL_stalk_8'].matrix @ f.S8.inverted(); J.append(M @ f.L0.translation); Dl.append(M.to_3x3().to_quaternion())
        J = A([list(q) for q in J]); fine = lambda a: np.stack([np.interp(ff % n if loop else ff, fr, a[:, k]) for k in range(3)], 1); from_ = fine(J); ker = np.hanning(2 * SUB + 1); ker /= ker.sum(); sm = np.stack([np.convolve(np.pad(from_[:, k], SUB, mode='wrap' if loop else 'edge'), ker, 'valid') for k in range(3)], 1); aj = np.stack([acc(sm[:, k], 11) for k in range(3)], 1)
        ty = spring(2.6 * aj[:, 2] + 1.5 * aj[:, 0], 1.9, .15); tx = spring(-1.5 * aj[:, 1], 1.8, .15); L, bean, last = [], [], None
        lad = []
        for i in fr:
            q = Dl[i]; w, z = q.w, q.z; h = math.hypot(w, z); Z = Quaternion((w / h, 0, 0, z / h)); sw = q @ Z.inverted(); v = Vector(sw.axis) * sw.angle * .45; r3 = Z.to_matrix() @ Vector((tx[idx][i] * fade[i] + math.radians(value(ch['lx'], i)), ty[idx][i] * fade[i] + math.radians(value(ch['ly'], i)), 0)); v += r3; W = (Quaternion(v.normalized(), v.length) if v.length > 1e-9 else Quaternion()) @ Z; loc = q.inverted() @ W; lad.append(loc); L.append((W, J[i]))
        tilt = []                                                                                                       # the bean: rolls to the low side of the cup, pushed by the same accelerations
        for W, p in L: g = W.inverted() @ Vector((0, 0, -1)); g = Matrix(f.R.T.tolist()) @ g; tilt.append((g.x, g.y))
        tilt = A(tilt) - A(Matrix(f.R.T.tolist()) @ Vector((0, 0, -1)))[:2]; tf = np.stack([np.interp(ff % n if loop else ff, fr, tilt[:, k]) for k in range(2)], 1); w2 = (2 * math.pi * 1.7) ** 2; ox, oy = spring(w2 * .20 * tf[:, 0] - .10 * aj[:, 0], 1.7, .22)[idx] * fade, spring(w2 * .20 * tf[:, 1] - .10 * aj[:, 1], 1.7, .22)[idx] * fade; far = np.hypot(ox, oy); cl = np.minimum(1, .155 / np.maximum(far, 1e-9)); ox, oy = ox * cl, oy * cl
        for a, b, ex, ey in K.get('lip', []):                                                                       # rolls up the wall and over the lip before it falls
            for i in range(a, b + 1): u = ((i - a) / (b - a)) ** 1.6; ox[i], oy[i] = ox[a] * (1 - u) + (ex - f.c0[0]) * u, oy[a] * (1 - u) + (ey - f.c0[1]) * u
        cells = [f.rest_in_cup(a, b, math.hypot(a, b) / .21) for a, b in zip(ox, oy)]; R4 = Matrix(f.R.tolist()).to_4x4(); base = f.L0.translation; world = []
        for i in fr:
            o, q = cells[i]; W, p = L[i]; c = Matrix(f.R.tolist()) @ Vector(((f.c0[0] + o[0]) * props.LS, (f.c0[1] + o[1]) * props.LS, o[2] * props.LS)) + Vector(props.LC); off = Matrix(f.R.tolist()) @ q.to_matrix() @ Matrix(f.R.T.tolist()); world.append([Vector(p) + W @ (c - base), W @ off.to_quaternion()])
        f.fly(name, K, n, world, ch, D, S, lad)
        out = [];
        for i in fr:
            W, p = L[i]; inv = (Matrix.Translation(p) @ W.to_matrix().to_4x4()).inverted(); c, q = world[i]; m0 = Vector(props.LC) + Matrix(f.R.tolist()) @ Vector((f.c0 * props.LS).tolist()); lq = W.inverted() @ q; lp = inv @ c + f.L0.translation; bone = f.B0.translation; loc = lp + lq @ (bone - m0) - bone; out.append((loc, lq))
        return dict(ch=ch, D=D, S=S, lad=lad, bean=out, n=n, loop=loop, world=world)
    def floor(f, name, K, at, ff, n, loop):
        """The bowl on the table: keyed leans and turns, the rattle after a hard landing, and the way that follows from them without sliding (roll.py). bz, bx and by are for the air."""
        a, b = roll.rattle(ff, K.get('wob', [])); kx, ky, yaw, up = at('kx') + a, at('ky') + b, at('brz'), at('bz'); x, y, z = roll.path(f.foot, kx, ky, yaw, up > 2e-4, at('bx'), at('by')); x, y, e = roll.home(x, y, kx, ky, yaw)
        if max(map(abs, e)) > 1e-4: print('FLOOR', name, 'left over', np.round(e, 4).tolist(), 'farthest', round(float(np.hypot(x, y).max()), 3), 'largest lean', round(float(np.hypot(kx, ky).max()), 1))
        return dict(kx=kx, ky=ky, yaw=yaw, x=x, y=y, z=z + up)
    def soup(f, S, at, ff, idx, n, loop, fade, G, K):
        """Runs the broth solver along the clip: level, six waves, edge at his skin, floating pieces."""
        A2 = 60.; bx, by, bz, kx, ky, yaw = acc(G['x'], A2), acc(G['y'], A2), acc(G['z'], A2), np.radians(G['kx']), np.radians(G['ky']), np.radians(G['yaw']); wx, wy = acc(kx, 400), acc(ky, 400); dt = 1 / FPS / SUB; b = slosh.Broth(props.floats()); out = dict(m=[], lv=[], shore=[], float=[]); keep = set(idx.tolist()); c = {q: at(q) for q in ('x', 'y', 'z', 'rx', 'ry', 'rz', 'sq')}; jobs = [(a, math.radians(q), h, w) for a, q, h, w in K.get('soup', [])] + [(e, math.radians(q), .0035, .30) for _, _, e, _, q, _ in K.get('drops', [])]; F = [f.t.B[f'CTRL_float_{i}'].matrix_local.to_3x3().inverted() for i in range(len(props.FLOATS))]
        for i in range(len(ff)):
            t = ff[i] % n if loop else ff[i]; [b.push(q, h, w) for a, q, h, w in jobs if t <= a < t + 1 / SUB - 1e-9]; R = Euler((kx[i], ky[i], 0)).to_matrix(); R = Matrix.Rotation(yaw[i], 3, 'Z') @ R; g = R.transposed() @ Vector((bx[i], by[i], bz[i] + slosh.G)); sq = c['sq'][i]; rx, ry, rz = (math.radians(c[q][i]) for q in ('rx', 'ry', 'rz')); travel = c['z'][i] + .10 * (sq - 1); lv = slosh.interp(travel, slosh.LEVEL_Z, slosh.LEVEL_H); sh = props.shore(lv, c['z'][i], sq, rx, ry, c['x'][i], c['y'][i], rz); b.step((g.x + .247 * wy[i], g.y - .247 * wx[i], g.z), sh[:2], rz, travel, dt, sh[2])
            if i in keep and len(out['lv']) <= n: j = len(out['lv']); e = fade[j] * (1 - math.exp(-(min(j, n - j) / 7) ** 2) if loop else 1); out['m'].append([v * e for v in b.a]); out['lv'].append(b.level); out['shore'].append((*sh, rz)); out['float'].append([(F[k] @ Vector((q['x'] * e, q['y'] * e, q['z'] * e + b.level * (1 - e))), (math.atan(q['ty']) * e, -math.atan(q['tx']) * e)) for k, q in enumerate(b.floats)])
        S.update(out)
    def drops(f, jobs, n):
        """Drops thrown out of the broth: (drop, first frame, last frame, azimuth from, azimuth to, height above the broth). Between flights they wait under the surface."""
        out = np.zeros((len(props.DROPS), n + 1, 3))
        for k, a, b, p, q, h in jobs:
            home = f.t.B[f'CTRL_drop_{k}'].head_local; z0 = skin.BROTH - .016
            for i in range(int(math.ceil(a)), int(math.floor(b)) + 1): u = (i - a) / (b - a); w = math.radians(p + (q - p) * u); r = .271 + .004 * 4 * u * (1 - u); out[k, i] = f.t.B[f'CTRL_drop_{k}'].matrix_local.to_3x3().inverted() @ (Vector((r * math.sin(w), -r * math.cos(w), z0 + 4 * (h + .016) * u * (1 - u))) - home)
        return out
    def fly(f, name, K, n, world, ch, D, S, lad):
        """Free flight of the bean between two places, and its rest on the back of the hand."""
        at = lambda x: (world[int(x)][0].lerp(world[min(int(x) + 1, n)][0], x - int(x)), world[int(x)][1]); hand = None
        for a, b in K.get('rest', []):
            hand = {}; prev = None
            for i in range(int(a), int(math.ceil(b)) + 1):
                f.pose_main(ch, D, S, i, n); f.update(); hand[i] = f.on_hand(prev); prev = hand[i][0]
        def anchor(x):
            for a, b in K.get('rest', []):
                if a <= x <= b: i = int(x); p, q = hand[i]; p2, _ = hand[min(i + 1, max(hand))]; return p.lerp(p2, x - i), q
            return at(x)
        if hand:
            for i in hand:
                if K['rest'][0][0] <= i <= K['rest'][0][1]: world[i] = [hand[i][0], hand[i][1]]
        for a, b in K.get('fly', []):
            (p0, q0), (p1, q1) = anchor(a), anchor(b); T = (b - a) / FPS; g = 9.0 if name == 'Startle' else 5.2; spin = -1 if name == 'LostBean' and a > 30 else 1
            for i in range(int(math.ceil(a)), int(math.floor(b)) + 1): u = (i - a) / (b - a); p = p0.lerp(p1, u); p.z += .5 * g * (T * T) * u * (1 - u) * (1 if T > .28 else 1); q = q0.slerp(q1, u); world[i] = [p, Quaternion(Vector((.3, 1, .15)).normalized(), spin * 2 * math.pi * u * (1 if b - a > 7 else 0)) @ q]
    def on_hand(f, prev=None):
        """Place of the bean on the back of the left hand: dropped from above onto the posed skin."""
        dg = bpy.context.evaluated_depsgraph_get(); o = bpy.data.objects['skin'].evaluated_get(dg); m = f.P['MCH_hand_L'].matrix; p = m @ (f.H0.inverted() @ Vector((skin.WRI + skin.HX * .006).tolist())); ok, hit, nor, _ = o.ray_cast(Vector((p.x, p.y, .60)), Vector((0, 0, -1))); q = Quaternion((0, 1, 0), .35); B = (f.bean - f.c0) * props.LS @ np.array((q.to_matrix() @ Matrix(f.R.tolist())).transposed()); lift = -9.
        for v in B[B[:, 2] < 0][::3]:
            ok, h, _, _ = o.ray_cast(Vector((hit.x + v[0], hit.y + v[1], .60)), Vector((0, 0, -1)))
            if ok: lift = max(lift, h.z - v[2])
        return Vector((hit.x, hit.y, lift + .0004)), q
    def pose_main(f, ch, D, S, i, n):
        t = f.t; g = lambda k: float(value(ch[k], i)); t.neutral(); t.set('body', loc=(g('x'), g('y'), g('z')), rot=(g('rx'), g('ry'), g('rz')), squash=g('sq')); t.set('bowl', loc=(S['x'][i], S['y'][i], g('bz')), rot=(0, 0, g('brz')), rock_x=S['kx'][i], rock_y=S['ky'][i])
        t.set('face', blink_L=g('bL'), blink_R=g('bR'), squint_L=g('qL'), squint_R=g('qR'), lids_follow=clips_follow(g)); t.set('gaze', loc=(g('gx') + S['x'][i], g('gy') + S['y'][i], g('gz'))); t.set('mouth', open=g('op'), smile=g('sm'), wide=g('wi'))
        for s in 'LR':                                                                                     # the hand stays on the rim when he rises, so the shoulder comes down to it and the arm keeps its angle
            v = g('s' + s); b = {k: g(k) for k in ('z', 'sq', 'rx', 'ry')}; b['dz'] = g(s + 'dz') + S['walk'][s][1][i]; t.set('shoulder_' + s, loc=(0, .44 * v, v - arms.lower(b, 1 if s == 'L' else -1))); t.set('elbow_' + s, loc=t.B['CTRL_elbow_' + s].matrix_local.to_3x3().inverted() @ Vector((0, 0, float(S['walk'][s][4][i]))))
        t.set('bend', rot=(g('dx'), g('dy'), g('dz'))); t.set('broth', loc=(0, 0, S['lv'][i]), **{f'm{q // 2 + 1}{"cs"[q % 2]}': S['m'][i][q] for q in range(12)}); x, y, k, w = S['shore'][i]; p = f.P['CTRL_shore']; p.location, p.scale, p.rotation_euler = (x, y, S['lv'][i]), (k, k, 1), (0, 0, w)
        for q, (l, (a, b)) in enumerate(S['float'][i]): p = f.P[f'CTRL_float_{q}']; p.location, p.rotation_euler = l, (a, b, 0)
        [t.set(f'drop_{k}', loc=S['drops'][k][i]) for k in range(len(props.DROPS))]
        for k, e in D.items(): t.P[k].rotation_euler = e[i]
        for k in (1, 2): t.P[f'CTRL_pod_{k}'].rotation_euler = (0, 0, 0); t.P[f'CTRL_pod_{k}'].rotation_euler[0] = float(S['pod'][k - 1][i]) * (1 if k == 1 else .8)
        h = lambda s: {q: g(s + q) + (S['walk'][s][0][i] if q == 'az' else S['walk'][s][1][i] if q == 'dz' else 0) for q in ('az', *pose.PART)}; pose.hang(t, **h('L')); pose.lie(t, **h('R'))
    def pose_all(f, M, i):
        f.pose_main(M['ch'], M['D'], M['S'], i, M['n']); f.P['CTRL_ladle'].rotation_euler = M['lad'][i].to_euler(); p, q = M['bean'][i]; f.P['CTRL_bean'].location = p; f.P['CTRL_bean'].rotation_euler = q.to_euler()
def pose_sstep(a, b, x): u = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1); return u * u * (3 - 2 * u)
def clips_follow(g): return .35 * (1 - max(0, min(1, (max(g('bL'), g('bR')) - .3) / .7)))
KEYED = {('CTRL_body', 'location'): 'x y z', ('CTRL_body', 'rotation_euler'): 'rx ry rz', ('CTRL_body', 'scale'): '. . sq', ('CTRL_bowl', 'location'): '. . bz', ('CTRL_bowl', 'rotation_euler'): '. . brz', ('CTRL_bend', 'rotation_euler'): 'dx dy dz'}
KPROP = {('CTRL_face', 'blink_L'): 'bL', ('CTRL_face', 'blink_R'): 'bR', ('CTRL_face', 'squint_L'): 'qL', ('CTRL_face', 'squint_R'): 'qR', ('CTRL_mouth', 'open'): 'op', ('CTRL_mouth', 'smile'): 'sm', ('CTRL_mouth', 'wide'): 'wi', **{(f'CTRL_hand_ik_{s}', p): s + c for s in 'LR' for p, c in (('curl_1', 'c1'), ('curl_2', 'c2'), ('spread', 'sp'), ('thumb', 'th'))}}
KBASE = {s + c: pose.GRIP[s][pose.PART[c]] for s in 'LR' for c in ('c1', 'c2', 'sp', 'th')}                          # the channels count from the grip, the curves hold the full value
ANGLE = {'rx', 'ry', 'rz', 'brz', 'dx', 'dy', 'dz'}
SAMPLED = [(f'CTRL_elbow_{s}', 'location', 3) for s in 'LR'] + [('CTRL_broth', 'location', 3), ('CTRL_shore', 'location', 3), ('CTRL_shore', 'scale', 3), ('CTRL_shore', 'rotation_euler', 3)] + [('CTRL_broth', f'["m{m}{p}"]', 1) for m in range(1, 7) for p in 'cs'] + [(f'CTRL_float_{k}', p, 3) for k in range(len(props.FLOATS)) for p in ('location', 'rotation_euler')] + [(f'CTRL_drop_{k}', 'location', 3) for k in range(len(props.DROPS))] + [('CTRL_bowl', 'location', 2), ('CTRL_bowl', '["rock_x"]', 1), ('CTRL_bowl', '["rock_y"]', 1), ('CTRL_face', '["lids_follow"]', 1), ('CTRL_gaze', 'location', 3), ('CTRL_shoulder_L', 'location', 3), ('CTRL_shoulder_R', 'location', 3), ('CTRL_ladle', 'rotation_euler', 3), ('CTRL_bean', 'location', 3), ('CTRL_bean', 'rotation_euler', 3), ('CTRL_pod_1', 'rotation_euler', 3), ('CTRL_pod_2', 'rotation_euler', 3), ('CTRL_hand_ik_L', 'location', 3), ('CTRL_hand_ik_L', 'rotation_quaternion', 4), ('CTRL_hand_ik_R', 'location', 3), ('CTRL_hand_ik_R', 'rotation_quaternion', 4)] + [(f'CTRL_stalk_{i}', 'rotation_euler', 3) for i in range(1, SEG + 1)]
def write(film, name, M):
    """One action per clip, one slot for the rig."""
    arm = film.t.arm; n = M['n']; old = bpy.data.actions.get(name); old and bpy.data.actions.remove(old); ac = bpy.data.actions.new(name); ac.use_fake_user = True; slot = ac.slots.new(id_type='OBJECT', name='MISO'); bag = anim_utils.action_ensure_channelbag_for_slot(ac, slot); ac.use_frame_range = True; ac.frame_start, ac.frame_end = 0, n; ac.use_cyclic = M['loop']
    def curve(b, path, i=0, sub=''):
        return bag.fcurves.new(f'pose.bones["{b}"]{path}', index=i, group_name=b)
    def sparse(b, path, i, c):
        ks = M['ch'][c]; s = math.pi / 180 if c in ANGLE else 1; t, v, m = tangents(ks); v, m = v * s + KBASE.get(c, 0), m * s; fc = curve(b, path, i); fc.keyframe_points.add(len(ks))
        for j, k in enumerate(fc.keyframe_points): a, z = (t[j] - t[j - 1]) / 3 if j else 1, (t[j + 1] - t[j]) / 3 if j < len(ks) - 1 else 1; k.co = (t[j], v[j]); k.interpolation = 'BEZIER'; k.handle_left_type = k.handle_right_type = 'FREE'; k.handle_left = (t[j] - a, v[j] - m[j] * a); k.handle_right = (t[j] + z, v[j] + m[j] * z)
    for (b, p), cs in KEYED.items():
        for i, c in enumerate(cs.split()): c != '.' and sparse(b, '.' + p, i, c)
    for (b, p), c in KPROP.items(): sparse(b, f'["{p}"]', 0, c)
    data = {(b, p, i): np.empty(n + 1) for b, p, k in SAMPLED for i in range(k)}; prev = {}
    for f in range(n + 1):
        film.pose_all(M, f)
        for b, p, k in SAMPLED:
            pb = film.P[b]
            if p[0] == '[': data[b, p, 0][f] = pb[p[2:-2]]; continue
            v = getattr(pb, p)
            if p == 'rotation_euler' and (b, p) in prev: v = v.copy(); v.make_compatible(prev[b, p])
            if p == 'rotation_quaternion' and (b, p) in prev and v.dot(prev[b, p]) < 0: v = -v
            prev[b, p] = v.copy()
            for i in range(k): data[b, p, i][f] = v[i]
    if M['loop']:
        for a in data.values(): a[n] = a[0]
    for (b, p, i), a in data.items(): fc = curve(b, p if p[0] == '[' else '.' + p, i); fc.keyframe_points.add(n + 1); fc.keyframe_points.foreach_set('co', np.stack([np.arange(n + 1), a], 1).astype(np.float32).ravel()); [setattr(k, 'interpolation', 'LINEAR') for k in fc.keyframe_points]
    for fc in bag.fcurves: fc.update()
    return ac, slot
def assign(arm, ac): arm.animation_data_create(); arm.animation_data.action = ac; arm.animation_data.action_slot = ac.slots[0]
if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:]; t0 = time.time(); toy = pose.Toy(); toy.arm.animation_data and setattr(toy.arm.animation_data, 'action', None); film = Film(toy); names = a[1].split(',') if len(a) > 1 else list(clips.CLIPS); first = None
    for nm in names: n, K, o = clips.CLIPS[nm](); M = film.make(nm, n, K, **o); ac, _ = write(film, nm, M); print('CLIP', nm, n, 'frames', len(ac.layers[0].strips[0].channelbags[0].fcurves), 'curves', round(time.time() - t0, 1), 's')
    toy.neutral(); assign(toy.arm, bpy.data.actions[names[0]]); s = bpy.context.scene; s.render.fps = FPS; s.frame_start, s.frame_end = 0, clips.CLIPS[names[0]]()[0]; s.frame_set(0); bpy.ops.wm.save_as_mainfile(filepath=a[0], compress=True); print('ANIMATED', round(time.time() - t0, 1), 's')
