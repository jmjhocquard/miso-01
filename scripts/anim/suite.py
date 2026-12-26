"""The pose suite in numbers: joint angles of every arm pose and of the way between poses, both arms apart. python suite.py"""
import sys; sys.path[:0] = ['scripts/anim', 'scripts/build']
import numpy as np, puppet as P
from rig import unit
def table(names=None, state='table'):
    for a in names or P.ARMS:
        st = 'bath' if a.startswith('rim') else state; c = P.Clip('a', 2, st); c.arm('LR', -1, a, 0); out, rep = P.solve(c); W = P.worlds(out, 1); row = []
        for S, s in P.SIDES:
            C = W['chest'][:3, :3]; j = lambda b: W[b][:3, 3]; d1, d2 = unit(C.T @ (j('fore_' + S) - j('upper_' + S))), unit(C.T @ (j('hand_' + S) - j('fore_' + S))); H = C.T @ W['hand_' + S][:3, :3]; q = P.angles(s, d1, d2, H); row.append(q)
        d = max(abs(row[0][k] - row[1][k]) for k in row[0]); lim = [l for l in rep['limit'] if l[1] == 1]; ms = [m for m in rep['miss'] if m[1] == 1]
        print(f"{a:10s}" + ' '.join(f"{k.strip('_')} {row[0][k]:6.2f}" if k in ('back', 'across') else f"{k.strip('_')} {row[0][k]:5.0f}" for k in row[0]) + f" | sides differ {d:.1f} | beyond {[(l[0], l[2], l[3]) for l in lim]} short {[(m[0], m[2]) for m in ms]}")
if __name__ == '__main__': table(sys.argv[1:] or None)
