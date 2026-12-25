"""The bowl on the table, without Blender: how far it goes, whether it slides, sinks or leans too far.  <python> scripts/tests/roll_check.py [clip,clip]
Limits: the touching clay slides less than .0010 of the toy in a frame, the ring never sinks by more than .0004, the lean stays below 7.5 degrees (above it the soup would reach the lip), every clip ends where it began."""
import sys, os; sys.path[:0] = [os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'build')]
import numpy as np, clips, roll, props
from curves import value, SUB, FPS, Loop
P = roll.ring(props.FOOT); bad = 0; c = roll.fit(props.FOOT)[0]
for nm in (sys.argv[1].split(',') if len(sys.argv) > 1 else clips.CLIPS):
    n, K, o = clips.CLIPS[nm](); un = [k for k in K if k not in clips.REST and k not in ('soup', 'drops', 'fly', 'rest', 'lip', 'push', 'wob')]; ends = {k: (K[k][0], K[k][-1]) for k in K if k in clips.REST and (abs(K[k][0][1] - clips.REST[k]) > .004 or abs(K[k][-1][1] - clips.REST[k]) > .004 or K[k][0][0] != 0 or K[k][-1][0] != n)}; order = [k for k in K if k in clips.REST and any(b[0] <= a[0] for a, b in zip(K[k], K[k][1:]))]
    ff = np.arange(n * SUB + 1) / SUB; at = lambda k: value(K.get(k, [(0, clips.REST[k]), (n, clips.REST[k])]), ff); a, b = roll.rattle(ff, K.get('wob', [])); kx, ky, yaw, up = at('kx') + a, at('ky') + b, at('brz'), at('bz'); x, y, z = roll.path(P, kx, ky, yaw, up > 2e-4, at('bx'), at('by')); x, y, e = roll.home(x, y, kx, ky, yaw)
    slide = 0.; sink = 0.; last = None; free = 0
    for i in range(0, len(ff), SUB):
        M = roll.turn(kx[i], ky[i], yaw[i]); s = np.sqrt(max(0, 1 - M[2, 2] ** 2)); W = P @ M.T + (x[i], y[i], ((c[2] * s + c[1]) * s + c[0]) * s + up[i]); sink = min(sink, W[:, 2].min()); low = W[:, 2] < W[:, 2].min() + .0003
        if last is not None and up[i] < 2e-4 and up[max(0, i - SUB)] < 2e-4: k = low & last[1]; slide = max(slide, float(np.linalg.norm((W - last[0])[k].mean(0)[:2])) if k.any() else 0)
        last = W, low; free += up[i] > 2e-4
    lean = float(np.hypot(kx, ky).max()); r = dict(frames=n, far=round(float(np.hypot(x, y).max()), 3), left_over=np.round(e, 3).tolist(), lean=round(lean, 1), slide=round(slide, 5), sink=round(float(sink), 5), air=free); f = [t for t, w in (('unknown ' + str(un), un), ('ends ' + str(ends), ends), ('order ' + str(order), order), ('slide', slide > .0010), ('sink', sink < -.0004), ('lean', lean > 7.5)) if w]; bad += bool(f); print(('ok  ' if not f else 'BAD '), nm, r, *f)
print('RESULT', 'PASS' if not bad else 'FAIL')
