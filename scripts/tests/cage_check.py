"""Quality of the skin cage and of the hand: no defective edge, no thin quad, blunt fingers. <blender>/5.3/python/bin/python.exe scripts/tests/cage_check.py [--spoil], or inside Blender"""
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'build'))
import numpy as np, skin
if '--spoil' in sys.argv:                                                                                   # counter-test: the fault of 2026-12-25, a filter meant for the shoulder that also ran over the fingers
    import inspect; src = inspect.getsource(skin.relax); bad_ = src.replace(" & (F['digit'] == 0) & (F['arm_s'] < UL + FL + .010)", "").replace(" if turn > 3 else 0))", " * 0))"); assert src.count(" & (F['digit'] == 0) & (F['arm_s'] < UL + FL + .010)") == 1 and " if turn > 3 else 0))" in src; exec(bad_, skin.__dict__)
V, Q, F = skin.build(); q = skin.quality(V, Q); M = np.stack([skin.HX, skin.FWD, skin.HZ], 1); L = (V - skin.WRI) @ M; bad = []
if q['nonmanifold'] or q['flipped']: bad.append('edges')
if q['angle'][0] < 7.5: bad.append('thin quad')
if q['regular'] < 90: bad.append('irregular')
for f, least in ((1, .0255), (2, .0235), (3, .0260), (4, .0215)):                                                      # width across the pad near the tip; the bible asks for blunt pads of at least .7 of the finger root
    k = (F['arm'] > 0) & (F['digit'] == f); d = F['ds'][k]; P = L[k]; row = (d > .70) & (d < .95); ax = P[d > .9].mean(0) - P[d <= np.quantile(d, .2)].mean(0); ax /= np.linalg.norm(ax); c = P[row]; c = c - np.outer(c @ ax, ax); w = float(np.linalg.norm(c[:, None] - c[None], axis=2).max()); print('FINGER', f, 'pad width', round(w, 4), 'least', least)
    if not w >= least:                                                                                      # also true when nothing could be measured
        bad.append(f'finger {f}')
print('CAGE', q); print('RESULT', 'PASS' if not bad else 'FAIL ' + ', '.join(bad))
