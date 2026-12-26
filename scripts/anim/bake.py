"""Solves every clip and writes it for the page: scripts/exports/clips/NAME.bin (32-bit floats, frames x bones x 10: place, turn x y z w, size) and clips.json.   python scripts/anim/bake.py [clip ...]"""
import sys, os, json, time
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path[:0] = [HERE, os.path.join(ROOT, 'build')]; OUT = os.path.join(ROOT, 'exports', 'clips')
import numpy as np
def clean(v): return [round(float(x), 4) for x in v] if isinstance(v, (tuple, list, np.ndarray)) else round(float(v), 4) if isinstance(v, (float, np.floating)) else v
def one(n):
    import puppet as P, clips, form
    c = clips.CLIPS[n](); out, rep = P.solve(c); X = np.stack([np.concatenate(out[b], 1) for b in P.NAMES], 1).astype('<f4'); assert X.shape == (c.n + 1, len(P.NAMES), 10), X.shape; X.tofile(os.path.join(OUT, n + '.bin'))
    ev = [{k: clean(v) for k, v in e.items() if v is not None} for e in sorted(c.events, key=lambda e: e['f'])]
    return dict(name=n, n=c.n, cat=c.cat, line=c.line, start=c.start, end=c.end, loop=c.loop, events=ev)
if __name__ == '__main__':
    import puppet as P, clips; from concurrent.futures import ProcessPoolExecutor
    t = time.time(); os.makedirs(OUT, exist_ok=True); names = sys.argv[1:] or list(clips.CLIPS); f = os.path.join(ROOT, 'exports', 'clips.json')
    with ProcessPoolExecutor(12) as ex: R = {r['name']: r for r in ex.map(one, names)}
    old = {r['name']: r for r in json.load(open(f, encoding='utf8'))['clips']} if os.path.exists(f) else {}; old.update(R); al = [old[n] for n in clips.CLIPS if n in old]
    bones = [dict(name=b, parent=P.BONES[b].parent, p=[round(float(x), 7) for x in P.BONES[b].p], R=[round(float(x), 7) for x in np.asarray(P.BONES[b].R).ravel()]) for b in P.NAMES]
    json.dump(dict(fps=24, bones=bones, clips=al), open(f, 'w', encoding='utf8'), indent=0); print(len(R), 'clips', sum(r['n'] for r in R.values()), 'frames', round(time.time() - t), 's')
