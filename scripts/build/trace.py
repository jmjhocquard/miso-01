"""How high things are in a clip, frame by frame, from the model of the site: for the curves on the page about his making. Centimetres above the resting place.
python scripts/build/trace.py web/src/data/trace.json"""
import sys, os, json
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '../tests'))
import glb_pose
ROOT = os.path.join(HERE, '../..'); CLIP, FRAMES = 'Startle', 72; m = glb_pose.Model(os.path.join(ROOT, 'scripts/exports/source/miso_raw.glb')); WHAT = {'Body': 'DEF_bulb', 'Left hand': 'DEF_hand_L', 'Ladle': 'DEF_ladle', 'Bean': 'DEF_bean'}
Z = {k: [] for k in WHAT}
for f in range(FRAMES + 1):
    m.pose(CLIP, min(f, FRAMES))
    for k, b in WHAT.items(): Z[k].append(float(m.joint(b)[2]) * 18.1)
out = dict(clip=CLIP, frames=FRAMES, lines={k: [round(z - v[0], 3) for z in v] for k, v in Z.items()}); json.dump(out, open(sys.argv[1], 'w', newline='\n'), separators=(',', ':'))
print('TRACE', {k: (max(v), v.index(max(v))) for k, v in out['lines'].items()})
