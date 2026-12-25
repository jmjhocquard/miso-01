"""Writes poses of the pose lab as this reference calculates them, for the unit test of the site (tests/strings.test.ts).
<python of Blender> scripts/tests/strings_golden.py OUT.json"""
import sys, os, json; H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
import numpy as np, strings_check as c
S = c.Strings(os.path.join(os.path.dirname(H), 'exports/strings.json')); rng = np.random.default_rng(31); out = []
for i in range(14):
    v = {q['id']: float(rng.uniform(q['lo'], q['hi'])) for q in S.d['strings'] if rng.random() < .55}
    # on the page a lid follows the eyes less the further it is closed, which is of no concern here: open lids
    if 'look_y' in v: v.update({k: min(v.get(k, 0), 0) for k in ('lid_L', 'lid_R')})
    v = S.share(v); out.append(dict(values={k: round(x, 6) for k, x in v.items()}))
    out[-1]['bones'] = {n: [round(float(x), 5) for part in l for x in part] for n, l in S.pose(out[-1]['values']).items()}
json.dump(out, open(sys.argv[1], 'w'), separators=(',', ':')); print('POSES', len(out))
