"""The strings of the pose lab: what each control of the rig does to the skeleton, measured on the rig itself.
Every string is one control (or one checked way of a hand) moved through a few values. For each value the bones of the skeleton are read, and the difference to his pose at rest is written down.
The site plays these differences back; it has no inverse kinematics of its own and needs none.
blender -b scripts/blend/miso_v3.blend --python scripts/build/strings.py -- OUT.json [report]"""
import sys, os, json, math
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__))]
import bpy, numpy as np
from mathutils import Matrix, Vector, Quaternion
import anim, clips, pose, props, slosh
from curves import value
CM = 18.1
def arm_way(S):
    """The way of a hand from the rim into the air, as in the greeting. His right hand never does it in a clip, so it gets the mirrored way."""
    n, K, _ = clips.greet(); K = {k: v for k, v in K.items() if k[0] == 'L'}; K['Lsw'] = [(0, 0), (n, 0)]
    if S == 'R': K = {'R' + k[1:]: ([(f, -40 - .6 * (v - 54)) for f, v in ks] if k == 'Laz' else ks) for k, ks in K.items()}
    clips.loose(K); return lambda u: {k: float(value(ks, 8 + 12 * u)) for k, ks in K.items()}
UP = {s: arm_way(s) for s in 'LR'}
one = lambda k, f=1.: lambda v: {k: v * f}
def off(k): return lambda v: {k: clips.REST[k] + v}
# id, joint, words, unit, factor from slider to reader, lowest and highest value, channels
STRINGS = [
    ('rock', 'bowl', 'Rock', 'deg', -6.5, 6.5, one('ky')), ('nod', 'bowl', 'Tip', 'deg', -5, 5, one('kx')), ('turn', 'bowl', 'Turn', 'deg', -60, 60, one('brz')),
    ('rise', 'body', 'Rise', 'cm', -.035, .040, one('z')), ('lean', 'body', 'Lean', 'deg', -5, 5, one('ry')), ('bow', 'body', 'Bow', 'deg', -4, 5, one('rx')), ('twist', 'body', 'Turn', 'deg', -18, 16, one('rz')), ('puff', 'body', 'Breath', '%', -.04, .05, lambda v: {'sq': 1 + v}),
    ('sway', 'stalk', 'Sway', 'deg', -24, 24, one('dy')), ('dip', 'stalk', 'Nod', 'deg', -12, 14, one('dx')), ('curl', 'stalk', 'Turn', 'deg', -20, 20, one('dz')),
    ('swing', 'ladle', 'Swing', 'deg', -14, 14, one('ly')), ('spill', 'ladle', 'Tip', 'deg', -12, 12, one('lx')),
    ('lift_L', 'hand_L', 'Lift', '%', 0, 1, UP['L']), ('lift_R', 'hand_R', 'Lift', '%', 0, 1, UP['R']),
    ('wave_L', 'hand_L', 'Wave', 'deg', -22, 22, lambda v: dict(UP['L'](1), Lsw=v)), ('wave_R', 'hand_R', 'Wave', 'deg', -22, 22, lambda v: dict(UP['R'](1), Rsw=v)),
    ('open_L', 'hand_L', 'Fingers', '%', 0, 1, lambda v: dict(Lc1=-.75 * v, Lc2=-.95 * v, Lth=-.45 * v)), ('open_R', 'hand_R', 'Fingers', '%', 0, 1, lambda v: dict(Rc1=-.62 * v, Rc2=-.75 * v, Rth=-.2 * v)),
    ('look_x', 'eyes', 'Side', '%', -.42, .42, lambda v: {'gx': v}), ('look_y', 'eyes', 'Height', '%', -.15, .24, off('gz')),
    ('lid_L', 'eyes', 'Left lid', '%', -.45, 1, lambda v: {'bL': v}), ('lid_R', 'eyes', 'Right lid', '%', -.45, 1, lambda v: {'bR': v}), ('under', 'eyes', 'Lower lids', '%', -.5, .8, lambda v: dict(qL=v, qR=v)),
    ('mouth', 'mouth', 'Open', '%', 0, 1, one('op')), ('smile', 'mouth', 'Smile', '%', -1, 1, one('sm')), ('wide', 'mouth', 'Wide', '%', -.6, .6, one('wi')),
]
HOME = dict(look_x=clips.REST['gx'], lid_L=clips.REST['bL'], lid_R=clips.REST['bR'])                       # where a string stands at rest, if not at 0
FROM = dict(wave_L='lift_L', wave_R='lift_R')                                                               # waves count from the raised hand
STEP = 4; N = 60
class Puppet:
    def __init__(p):
        p.f = anim.Film(pose.Toy()); p.t = p.f.t; p.t.arm.animation_data and setattr(p.t.arm.animation_data, 'action', None); p.bones = [b.name for b in p.t.P if b.name.startswith('DEF_') and b.name[4:9] not in ('float', 'drop_') and b.name not in ('DEF_broth', 'DEF_ground', 'DEF_bean')]
    def strike(p, K):
        """The pose for fixed values of the channels, without any swing: the way there and back is walked, so that a hand on the rim goes round him as in the clips."""
        import arms
        go = lambda k, v: [(0, clips.REST[k]), (N * .4, v), (N * .6, v), (N, clips.REST[k])]; ch = {k: go(k, K.get(k, v)) for k, v in clips.REST.items()}; i = N // 2; ff = np.arange(N + 1.); at = lambda k, q=None: value(ch[k], ff if q is None else q)
        G = p.f.floor('string', {}, at, ff, N, False); walk = arms.walk(lambda k, j: float(value(ch[k], j)), N, pose.GRIP); S = {k: v for k, v in G.items()}; k = {q: float(value(ch[q], i)) for q in ('z', 'sq', 'rx', 'ry', 'x', 'y', 'rz')}; travel = k['z']; lv = float(slosh.interp(travel, slosh.LEVEL_Z, slosh.LEVEL_H)); sh = props.shore(lv, travel, k['sq'], math.radians(k['rx']), math.radians(k['ry']))
        S.update(walk=walk, drops=np.zeros((len(props.DROPS), N + 1, 3)), pod=np.zeros((2, N + 1)), m=np.zeros((N + 1, 12)), lv=[lv] * (N + 1), shore=[(*sh, 0.)] * (N + 1), float=[[((0, 0, lv), (0, 0))] * 6] * (N + 1)); p.f.pose_main(ch, {}, S, i, N)
        p.t.P['CTRL_ladle'].rotation_euler = [math.radians(K.get('lx', 0)), math.radians(K.get('ly', 0)), 0]; p.f.update(); return p.read()
    def read(p):
        out = {}
        for n in p.bones: b = p.t.P[n]; m = (b.parent.matrix.inverted() @ b.matrix) if b.parent else b.matrix; l, q, s = m.decompose(); out[n] = (np.array(l), np.array([q.x, q.y, q.z, q.w]), np.array(s))
        return out
def qmul(a, b): x, y, z, w = a; X, Y, Z, W = b; return np.array([w * X + x * W + y * Z - z * Y, w * Y - x * Z + y * W + z * X, w * Z + x * Y - y * X + z * W, w * W - x * X - y * Y - z * Z])
def turned(q, v): p = qmul(qmul(q, np.array([*v, 0.])), np.array([-q[0], -q[1], -q[2], q[3]])); return p[:3]
def main():
    a = sys.argv[sys.argv.index('--') + 1:]; p = Puppet(); rest = p.strike({}); out = dict(bones=p.bones, rest={n: [round(float(x), 5) for x in (*v[0], *v[1], *v[2])] for n, v in rest.items()}, strings=[]); keep = {}
    for id_, joint, word, unit, lo, hi, make in STRINGS:
        home = HOME.get(id_, 0.); vals = sorted({round(v, 5) for v in ([home + (lo - home) * i / STEP for i in range(1, STEP + 1)] if lo < home else []) + ([home + (hi - home) * i / (STEP if lo < home else 6) for i in range(1, (STEP if lo < home else 6) + 1)] if hi > home else [])}); base = keep.get(FROM.get(id_), rest); poses = []; used = set()
        for v in vals:
            q = p.strike(make(v)); d = {}
            for n in p.bones:
                l0, r0, s0 = base[n]; l, r, s = q[n]; dq = qmul(r, np.array([-r0[0], -r0[1], -r0[2], r0[3]])); dq = -dq if dq[3] < 0 else dq; dt = l - turned(dq, l0); ds = s / s0       # as a rigid motion of the parent's space: such motions can be carried out one after the other
                if np.abs(dq[:3]).max() > 3e-4 or np.abs(l - l0).max() > 3e-5 or np.abs(ds - 1).max() > 3e-4: d[n] = (dt, dq, ds); used.add(n)
            poses.append(d)
            if id_[:4] == 'lift' and v == vals[-1]: keep[id_] = q
        names = [n for n in p.bones if n in used]; one_ = (0, 0, 0, 0, 0, 0, 1, 1, 1, 1); flat = [[[round(float(x), 5) for x in ((*d[n][0], *d[n][1], *d[n][2]) if n in d else one_)] for n in names] for d in poses]; scaled = any(abs(x - 1) > 3e-4 for q in flat for b in q for x in b[7:])
        out['strings'].append(dict(id=id_, joint=joint, name=word, unit=unit, lo=lo, hi=hi, home=round(home, 5), at=vals, bones=names, way=[[b if scaled else b[:7] for b in q] for q in flat])); print('STRING', id_, len(vals), 'values', len(names), 'bones', flush=True)
    json.dump(out, open(a[0], 'w', newline='\n'), separators=(',', ':')); print('STRINGS', round(os.path.getsize(a[0]) / 1024), 'KB')
if __name__ == '__main__': main()
