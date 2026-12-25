"""Finds the two grips of pose.py: the hand comes down on the rim until the hollow of the palm lies on the lip and the pad of every finger touches the wall, pressed in by about a tenth of a millimetre on the toy.
blender -b scripts/blend/wip.blend --python scripts/build/grip.py -- L|R|LR [turns]"""
import sys, os, math, time
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__))]
import bpy, numpy as np, pose, props, skin, textures
from skin import A
KEYS = ('r', 'z', 'yaw', 'pitch', 'roll', 'curl_1', 'curl_2', 'thumb', 'spread'); STEP = A([.006, .006, 6, 8, 6, .15, .15, .2, .2]); PRESS = .0008
def zones(me, S):
    """Which vertices of the evaluated skin are palm and pads, from their place at rest."""
    R = np.empty(len(me.vertices) * 3, np.float32); me.attributes['rest'].data.foreach_get('vector', R); R = R.reshape(-1, 3).astype(float); R[:, 0] *= 1 if S == 'L' else -1; q = (R - skin.WRI) @ np.stack([skin.HX, skin.FWD, skin.HZ], 1); near = (R[:, 0] > 0) & (np.abs(q).max(1) < .15) & (q[:, 0] > -.05) & (np.abs(q[:, 2]) < .035)
    x, y, z = q.T; u = near & (z < -.003); return dict(all=near, palm=u & (x > .004) & (x < .052) & (np.abs(y) < .026), f1=u & (x > .074) & (y > .014), f2=u & (x > .080) & (np.abs(y) < .012), f4=u & (x > .068) & (y < -.018), th=near & (y > .040) & (x < .062))
FAST = 45                                                                                                     # seconds for one search
def main(S, turns, yaw0=None, want=None):
    t = pose.Toy(); t.arm.animation_data and setattr(t.arm.animation_data, 'action', None); ob = bpy.data.objects['skin']; dg = bpy.context.evaluated_depsgraph_get(); want = want or (54 if S == 'L' else -40)                    # the place on the rim is given: the clips count from it
    for o in bpy.data.objects:
        for m in o.modifiers:
            if m.type == 'SUBSURF': m.levels = 1 if o.name == 'skin' else 0
    zn = None; calls = 0
    def look(g):
        nonlocal zn, calls; calls += 1; t.neutral(); pose.settled(t); pose.grip(t, S, **g); t.arm.update_tag(); bpy.context.view_layer.update(); e = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
        if zn is None: zn = zones(e, S)
        V = np.empty(len(e.vertices) * 3, np.float32); e.vertices.foreach_get('co', V); V = V.reshape(-1, 3).astype(float); d = {k: -textures.polygon(np.hypot(V[m, 0], V[m, 1]), V[m, 2], props.SEC, 0) for k, m in zn.items()}; f, h = t.P['MCH_fore_' + S].matrix.to_3x3().col[1], t.P['MCH_hand_' + S].matrix.to_3x3().col[1]; return {k: float(v.min()) for k, v in d.items()}, math.degrees(f.angle(h))
    def cost(x):
        g = dict(zip(KEYS, x), az=want); d, bend = look(g); e = sum(((d[k] + PRESS) / .001) ** 2 * w for k, w in (('palm', 1), ('f1', .5), ('f2', 1), ('f4', .35), ('th', .1))) + (max(0, -d['all'] - .0020) / .0004) ** 2 + (max(0, bend - 32) / 5) ** 2
        return e + ((g['curl_1'] - .6) / .35) ** 2 + ((g['curl_2'] - .7) / .20) ** 2 + 4 * ((g['curl_1'] - g['curl_2'] + .08) / .3) ** 2 + ((g['yaw'] - 45) / 16) ** 2 + (g['roll'] / 8) ** 2 + ((g['thumb'] - .35) / .35) ** 2 + ((g['spread'] - .25) / .3) ** 2
    x0 = A([dict(pose.GRIP[S], **({'yaw': yaw0} if yaw0 else {}))[k] for k in KEYS]); X = np.stack([x0] + [x0 + STEP * (np.arange(len(KEYS)) == i) for i in range(len(KEYS))]); F = A([cost(x) for x in X]); n = len(KEYS); t0 = time.time(); d, bend = look(dict(zip(KEYS, x0), az=want)); print('START', S, {k: round(v, 4) for k, v in d.items()}, 'wrist', round(bend), 'cost', round(float(F[0]), 1))
    for turn in range(turns):                                                                                  # Nelder and Mead
        o = np.argsort(F); X, F = X[o], F[o]; c = X[:-1].mean(0); r = c + (c - X[-1]); fr = cost(r)
        if fr < F[0]: e = c + 2 * (c - X[-1]); fe = cost(e); X[-1], F[-1] = (e, fe) if fe < fr else (r, fr)
        elif fr < F[-2]: X[-1], F[-1] = r, fr
        else:
            k = c + .5 * ((r if fr < F[-1] else X[-1]) - c); fk = cost(k)
            if fk < min(fr, F[-1]): X[-1], F[-1] = k, fk
            else: X[1:] = X[0] + .5 * (X[1:] - X[0]); F[1:] = [cost(x) for x in X[1:]]
        if time.time() - t0 > FAST: break
    b = X[F.argmin()]; g = {k: round(float(v), 4) for k, v in zip(KEYS, b)}; g['az'] = want; d, bend = look(g); print('GRIP', S, g, 'cost', round(float(F.min()), 2), 'gaps', {k: round(v, 4) for k, v in d.items()}, 'wrist', round(bend), 'calls', calls, round(time.time() - t0), 's')
a = sys.argv[sys.argv.index('--') + 1:]
for S in a[0]:
    for y in (None, 38, 55): main(S, int(a[1]) if len(a) > 1 else 700, y)
