"""What the site has to know about the film, taken from the same tables: the constants of the broth, what floats, what touches it in each clip, and the length of the clips. <python> scripts/build/site_data.py"""
import sys, os, json, math
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__))]
import props, slosh, clips
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); D = os.path.join(ROOT, 'web', 'src', 'data')
const = dict(R=slosh.R, WALL=slosh.WALL, LEVEL_Z=list(slosh.LEVEL_Z), LEVEL_H=slosh.LEVEL_H, BROTH=props.BROTH, BODY=[round(props.BODY_X, 5), round(props.BODY_Y, 5)], FLOATS=[list(f) for f in props.floats()], CURVE=list(slosh.CURVE), BULGE=slosh.BULGE, BELLY=slosh.BELLY)
act = {}
for nm, make in clips.CLIPS.items():
    n, K, _ = make(); hits = [[f, q, h, w] for f, q, h, w in K.get('soup', [])] + [[e, q, .0035, .30] for _, _, e, _, q, _ in K.get('drops', [])]; act[nm] = dict(frames=n, soup=sorted(hits))
json.dump(const, open(os.path.join(D, 'broth.json'), 'w', newline='\n'), indent=1); open(os.path.join(D, 'broth.json'), 'a', newline='\n').write('\n')
open(os.path.join(D, 'soup.json'), 'w', newline='\n').write('{\n' + ',\n'.join(f' {json.dumps(k)}: {json.dumps(v)}' for k, v in act.items()) + '\n}\n'); print('SITE DATA', {k: v['frames'] for k, v in act.items()})
