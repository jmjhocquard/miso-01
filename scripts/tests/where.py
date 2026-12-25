"""Says which part of the toy causes a finding of clip_check.py.
blender -b scripts/blend/miso_v3.blend --python scripts/tests/where.py -- clip@frame[,clip@frame]"""
import sys, os
sys.argv = sys.argv[:sys.argv.index('--') + 1] + ['', *sys.argv[sys.argv.index('--') + 1:]]
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'clip_check.py'), encoding='utf-8').read().split('\nfor c in sys.argv')[0]; exec(compile(src, 'clip_check.py', 'exec'))
arm_s, digit, side = field(e0, 'arm_s'), field(e0, 'digit') if 'digit' in e0.attributes else np.zeros(len(e0.vertices)), np.sign(home['skin'][:, 0])
part = lambda i: ('arm' if arm_s[i] > 0 else 'bulb') + ('L' if side[i] > 0 else 'R') + f' s={arm_s[i]:.3f} digit={int(digit[i])}'
for job in sys.argv[-1].split(','):
    c, f = job.split('@'); f = int(f); pose(c, f); V, e = mesh('skin'); d = wall(V, 'DEF_bowl', props.SEC); print('WHERE', c, f)
    for sd in (1, -1):
        for g in range(0, 5):
            k = arms & (side == sd) & (digit == g)
            if k.any(): i = np.nonzero(k)[0][d[k].argmax()]; print('   hand', 'L' if sd > 0 else 'R', 'digit', g, 'depth', round(float(d[i]), 4), 'at', np.round(local(V[i:i + 1], 'DEF_bowl')[0], 3).tolist())
    for S in 'LR':
        ec = np.array(arm.pose.bones['DEF_eye_' + S].matrix.translation); r = np.linalg.norm(V - ec, axis=1); k = np.argsort(r)[:4]; print('   eye', S, [(round(float(skin.ER - r[i]), 4), part(i)) for i in k])
    G, _ = mesh('garnish'); t = BVHTree.FromPolygons([tuple(v) for v in V], [tuple(p.vertices) for p in e.polygons]); bad = []
    for p in G[::4]:
        h, nn, face, dist = t.find_nearest(p)
        if (np.array(p) - np.array(h)) @ np.array(nn) < 0 and dist > .003: bad.append((round(dist, 4), part(e.polygons[face].vertices[0]), np.round(p, 3).tolist()))
    print('   piece in skin', sorted(bad, reverse=True)[:3])
