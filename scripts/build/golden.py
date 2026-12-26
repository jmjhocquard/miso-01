"""Where eight joints are in four frames of every move, as the solver baked them. The tests of the site compare what the page unpacks with it.  python scripts/build/golden.py (with numpy)"""
import json, os
import numpy as np
V4 = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); info = json.load(open(os.path.join(V4, 'exports', 'clips.json'), encoding='utf8')); B = info['bones']; N = [b['name'] for b in B]; WANT = ['hand_L', 'hand_R', 'foot_L', 'foot_R', 'ladle', 'bean', 'eye_L', 'bowl']; out = {}
def mat(r):
    x, y, z, w = r[3:7]; M = np.eye(4); M[:3, :3] = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y)], [2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x)], [2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)]]) * r[7:10]; M[:3, 3] = r[:3]; return M
for c in info['clips']:
    X = np.fromfile(os.path.join(V4, 'exports', 'clips', c['name'] + '.bin'), np.float32).reshape(-1, len(B), 10).astype(float); rows = {}
    for f in sorted({0, c['n'] // 3, c['n'] * 2 // 3, c['n']}):
        M = {}
        for j, b in enumerate(B): m = mat(X[f, j]); M[b['name']] = M[b['parent']] @ m if b['parent'] else m
        rows[f] = [[round(float(v), 5) for v in M[n][:3, 3]] for n in WANT]
    out[c['name']] = rows
json.dump(dict(joints=WANT, parents=[N.index(b['parent']) if b['parent'] else -1 for b in B], moves=out), open(os.path.join(os.path.dirname(V4), 'web', 'tests', 'poses.golden.json'), 'w', newline='\n'), separators=(',', ':')); print('GOLDEN', len(out))
