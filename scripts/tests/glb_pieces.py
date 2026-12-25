"""What floats in the broth, against skin and wall, in the exported model. No Blender.   python(Blender's) scripts/tests/glb_pieces.py [GLB] [clip,clip] [step]
Limits as in clip_check.py: at most .0045 into the skin, .0015 into the wall."""
import sys, os, types; H = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [H, os.path.join(os.path.dirname(H), 'build')]; sys.modules.setdefault('bpy', types.ModuleType('bpy'))
import numpy as np, props, clips; from glb_pose import Model
def main():
    a = sys.argv[1:]; m = Model(a[0] if a else os.path.join(os.path.dirname(H), 'exports', 'source', 'miso_raw.glb')); names = a[1].split(',') if len(a) > 1 else sorted(m.clips); step = int(a[2]) if len(a) > 2 else 1; bad = 0
    top = max(range(len(props.SEC)), key=lambda i: props.SEC[i][1]); W = [q for q in props.SEC[top + 1:] if q[1] > .10][::-1]; wz, wr = [q[1] for q in W], [q[0] for q in W]
    v, j, w, _ = m.parts['garnish']; piece = j[np.arange(len(j)), w.argmax(1)]; F = m.parts['skin'][3].reshape(-1, 3); arm = m.share('skin', ['clav', 'upper', 'elbow', 'fore', 'wrist', 'hand', 'f1', 'f2', 'f3', 'th'])
    label = {i: n for n, i in m.index.items()}
    for c in names:
        n = clips.CLIPS[c]()[0]; worst = {}
        for f in range(0, n + 1, step):
            m.pose(c, f); S = m.local(m.mesh('skin'), 'DEF_bowl'); G = m.local(m.mesh('garnish'), 'DEF_bowl'); t = S[F]; keep = (t[..., 2].max(1) > G[:, 2].min() - .03) & (t[..., 2].min(1) < G[:, 2].max() + .03); t = t[keep]; mid = t.mean(1); N = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]); N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-12
            P = G[::2]; k = np.empty(len(P), int)
            for s in range(0, len(P), 256): d = P[s:s + 256, None] - mid[None]; k[s:s + 256] = np.einsum('abc,abc->ab', d, d).argmin(1)
            skin = -np.einsum('ab,ab->a', P - mid[k], N[k]); wall = (np.hypot(G[:, 0], G[:, 1]) - np.interp(G[:, 2], wz, wr)) * np.cos(np.arctan((np.interp(G[:, 2] + .004, wz, wr) - np.interp(G[:, 2] - .004, wz, wr)) / .008))      # straight to the wall, which leans, not level
            for what, d, p, most in (('skin', skin, piece[::2], .0045), ('wall', wall, piece, .0015)): i = int(d.argmax()); q = worst.setdefault(what, [-1, 0, '', 0]); d[i] > q[0] and q.__setitem__(slice(0, 3), [round(float(d[i]), 4), f, label[p[i]][4:]]); q[3] += bool(d[i] > most)
        n_ = sum(q[3] for q in worst.values()); bad += n_; print('PIECES', c, 'PASS' if not n_ else 'FAIL', worst)
    print('RESULT', 'PASS' if not bad else f'FAIL {bad}'); return bad
if __name__ == '__main__': sys.exit(1 if main() else 0)
