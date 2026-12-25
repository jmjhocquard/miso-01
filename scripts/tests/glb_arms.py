"""How deep arms and hands press into the bowl in the exported model, per hand and per part. No Blender.   python(Blender's) scripts/tests/glb_arms.py [GLB] [clip,clip]"""
import sys, os, types; H = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [H, os.path.join(os.path.dirname(H), 'build')]; sys.modules.setdefault('bpy', types.ModuleType('bpy'))
import numpy as np, glb_pose, props, textures
def main():
    m = glb_pose.Model(sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(H), 'exports/source/miso_raw.glb')); GROUP = dict(upper=('clav', 'delt', 'upper'), elbow=('elbow',), fore=('fore', 'twist'), palm=('hand', 'wrist'), f1=('f1',), f2=('f2',), f3=('f3',), thumb=('f4',)); S = {}; fails = 0
    for s in 'LR':
        W = np.stack([m.share('skin', tuple(f'DEF_{q}{e}_{s}' for q in v for e in ('', 'a', 'b'))) for v in GROUP.values()]); S[s] = (W.argmax(0), W.sum(0) > .6)
    for c in (sys.argv[2].split(',') if len(sys.argv) > 2 else m.clips):
        n = int(round(max(q[2].max() for q in m.clips[c]) * 24)); worst = {}
        for f in range(n + 1):
            m.pose(c, f); q = m.local(m.mesh('skin'), 'DEF_bowl'); d = textures.polygon(np.hypot(q[:, 0], q[:, 1]), q[:, 2], props.SEC, 0)
            for s in 'LR':
                for i, g in enumerate(GROUP):
                    k = S[s][1] & (S[s][0] == i)
                    if k.any(): x = float(d[k].max()); w = worst.setdefault(s + ' ' + g, [x, f, 0]); w[2] += x > .0065; x > w[0] and w.__setitem__(slice(0, 2), [x, f])
        bad = {k: (round(w[0], 4), f'f{w[1]}', w[2]) for k, w in worst.items() if w[2]}; fails += len(bad); print('ARMS', c, n, 'PASS' if not bad else bad, '| rest', {k: round(w[0], 4) for k, w in worst.items() if not w[2] and w[0] > .003}, flush=True)
    print('RESULT', 'PASS' if not fails else f'FAIL {fails}'); return fails
if __name__ == '__main__': sys.exit(1 if main() else 0)
