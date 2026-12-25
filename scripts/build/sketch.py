"""Contact sheet of a clip without Blender: the bowl moves exactly as in the film (roll.py), body, stalk and arms are simplified. For timing and poses only; stalk, ladle and broth do not answer here.
<python> scripts/build/sketch.py OUT.png clip from to count [size] [azimuth of the camera]"""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, see, skin, props, roll, clips
from curves import value, SUB
from skin import sstep
A = np.asarray; out, nm, f0, f1, m = sys.argv[1], sys.argv[2], *map(int, sys.argv[3:6]); size = int(sys.argv[6]) if len(sys.argv) > 6 else 240; az = float(sys.argv[7]) if len(sys.argv) > 7 else -25
COL = dict(skin=(.86, .82, .76), bowl=(.62, .22, .14), broth=(.80, .55, .26), ladle=(.72, .47, .16), stub=(.72, .47, .16), bean=(.8, .66, .42), pod=(.45, .60, .22), lash=(.75, .6, .3), garnish=(.93, .92, .84)); SV, SQ, F = skin.build(); P = {k: v[:2] for k, v in props.all_props().items() if k in COL}; P['skin'] = (SV, SQ)
n, K, o = clips.CLIPS[nm](); ff = np.arange(n * SUB + 1) / SUB; at = lambda k: value(K.get(k, [(0, clips.REST[k]), (n, clips.REST[k])]), ff); a, b = roll.rattle(ff, K.get('wob', [])); kx, ky, yaw, up = at('kx') + a, at('ky') + b, at('brz'), at('bz'); x, y, z = roll.path(roll.ring(props.FOOT), kx, ky, yaw, up > 2e-4, at('bx'), at('by')); x, y, e = roll.home(x, y, kx, ky, yaw); rx, ry, rz, bz, sq = (at(k) for k in ('rx', 'ry', 'rz', 'z', 'sq'))
free = np.where(F['arm'] != 0, 1 - sstep(.02, .16, F['arm_s']), sstep(.086, .150, F['s_line'])); free = np.where(F['digit'] > 0, 0, free); c = A([0, 0, .19]); eye = lambda s: skin.EYES[s]; pics = []; r = math.radians(az); cam = see.camera((math.sin(r), -math.cos(r), .24), (0, -.02, .47), 1.24)
def eyeball():
    t = 2 * math.pi * np.arange(16) / 16; C = props.Cage(); R_ = [C.add(np.c_[math.sin(q) * np.sin(t), -math.sin(q) * np.cos(t), np.full(16, math.cos(q))]) for q in np.linspace(.2, math.pi - .2, 9)]; [C.band(p, q) for p, q in zip(R_[1:], R_)]; return props.out(C)[:2]
EV, EQ = eyeball()
for f in np.linspace(f0, f1, m):
    i = int(round(f * SUB)); M = roll.turn(kx[i], ky[i], yaw[i]); T = A([x[i], y[i], z[i]]) + (0, 0, up[i]); S = A([1 / math.sqrt(sq[i]), 1 / math.sqrt(sq[i]), sq[i]]); B = roll.turn(rx[i], ry[i], rz[i]); body = lambda V: ((V - c) * S) @ B.T + c + (0, 0, bz[i]); parts = []
    for k, (V, Q) in P.items(): W = V + (body(V) - V) * free[:, None] if k == 'skin' else body(V) if k in ('ladle', 'stub', 'bean', 'lash') else V; parts.append((W @ M.T + T, Q, COL[k]))
    for s in (1, -1): parts.append((body(EV * skin.ER + eye(s).c) @ M.T + T, EQ, (.16, .11, .08)))
    pics.append(see.draw(parts, cam, size, floor=True, rounds=1))
k = min(8, len(pics)); pics += [np.full_like(pics[0], 255)] * (-len(pics) % k); see.png(out, np.concatenate([np.concatenate(pics[q:q + k], 1) for q in range(0, len(pics), k)], 0)); print('SKETCH', nm, m, 'pictures, path', round(float(np.hypot(x, y).max()), 3))
