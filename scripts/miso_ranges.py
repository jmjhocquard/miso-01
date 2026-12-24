"""Safe range of every control: from the neutral pose, one control and one axis at a time, against the same contact limits as the checks.
usage: ./run.sh ranges      (Blender writes the posed matrices, NumPy measures them)      result: review/check/ranges.txt"""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.dont_write_bytecode = True
# (control, axis, what it does, angles to try in degrees)
fan = lambda *a: [-x for x in a[::-1]] + list(a)
SWEEP = [('head', 'rx', 'nod', fan(4, 7, 10, 14, 18, 24)), ('head', 'ry', 'tilt', fan(4, 7, 10, 14, 18)), ('head', 'rz', 'turn', fan(15, 30, 45, 60, 80)),
         ('chest', 'rx', 'lean forward / back', fan(4, 8, 12, 16)), ('chest', 'ry', 'lean sideways', fan(4, 8, 12, 16)), ('body', 'ry', 'hips sideways', fan(3, 6, 9, 12)),
         ('arm.L', 'ry', 'raise (-) / lower (+)', [-80, -65, -54, -40, -25, -12, 4, 8, 12, 16]), ('arm.L', 'rz', 'swing', fan(10, 20, 30, 45)), ('arm.L', 'rx', 'twist', fan(15, 30, 45)),
         ('mitt.L', 'rx', 'wrist twist', fan(20, 40, 60)), ('mitt.L', 'ry', 'wrist up / down', fan(15, 30, 45)), ('mitt.L', 'rz', 'wrist side', fan(15, 30, 45)),
         ('crest', 'ry', 'stalk curl, per joint', fan(3, 6, 9, 12, 16)), ('crest', 'rx', 'stalk nod, per joint', fan(3, 6, 9, 12)), ('crest', 'rz', 'stalk swing, per joint', fan(4, 8, 12, 16)),
         ('bowl', 'rx', 'ladle nod', fan(10, 20, 30, 40)), ('bowl', 'ry', 'ladle roll', fan(10, 20, 30, 40)),
         ('pod_1.L', 'ry', 'pod lift (-)', [-75, -55, -35, -15, 3, 6]), ('pod_1.L', 'rx', 'pod swing', fan(10, 20, 35)), ('foot.L', 'roll', 'heel lift (+) / toe lift (-)', [-35, -25, -15, -8, 8, 15, 25, 35, 45])]
# the right side mirrors the left, but the ladle hangs on the left only, so both are measured
SWEEP += [(c[:-1] + 'R', ax, what, [-x for x in v] if ax in ('ry', 'rz') else v) for c, ax, what, v in SWEEP if c.endswith('.L')]
if '--' in sys.argv:                                       # inside Blender
    import bpy, math
    import numpy as np
    from mathutils import Quaternion
    rig, S = bpy.data.objects['MISO_Rig'], 1.8
    PB = rig.pose.bones
    for b in PB:
        for c in b.constraints:
            if c.type == 'LIMIT_ROTATION':                 # the sweep looks for contacts, so it must reach past the rig's own stops
                c.mute = True
    for o in bpy.data.collections['MISO_Toy'].objects:
        o.modifiers['MISO_Rig'].show_viewport = False
    act = bpy.data.actions['POSE_Neutral']
    rig.animation_data.action = act
    rig.animation_data.action_slot = next(x for x in act.slots if x.target_id_type == 'OBJECT')
    bpy.context.scene.frame_set(1)
    rig.animation_data.action = None
    z = dict(np.load(os.path.join(HERE, '..', 'review', 'check', 'motion.npz')))
    BN = z['bones'].tolist()
    P, N = [], []
    for ctl, ax, _, angles in SWEEP:
        bones = [f'CTRL_crest_{i}' for i in range(1, 5)] if ctl == 'crest' else ['CTRL_' + ctl]
        keep = [PB[b].rotation_quaternion.copy() for b in bones]
        for a in [0] + angles:
            if ax == 'roll':
                PB[bones[0]]['roll'] = float(a)
                PB[bones[0]].id_data.update_tag()
            for b, k in zip(bones, keep if ax != 'roll' else []):
                m = PB[b].bone.matrix_local.to_3x3()
                PB[b].rotation_quaternion = k @ (m.inverted() @ Quaternion([ax == 'rx', ax == 'ry', ax == 'rz'], math.radians(a)).to_matrix() @ m).to_quaternion()
            bpy.context.view_layer.update()
            M = np.stack([np.array(PB['DEF_' + n].matrix @ PB['DEF_' + n].bone.matrix_local.inverted()) for n in BN]).astype(float)
            M[:, :3, 3] /= S
            P.append(M)
            N.append(f'{ctl}|{ax}|{a}')
        for b, k in zip(bones, keep):
            PB[b].rotation_quaternion = k
        if ax == 'roll':
            PB[bones[0]]['roll'] = 0.0
    z['poses'], z['pose_names'] = np.stack(P), np.array(N)
    np.savez(os.path.join(HERE, '..', 'review', 'check', 'ranges.npz'), **z)
    print('DUMP', len(N), 'poses')
elif __name__ == '__main__':
    os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')
    import miso_check as C
    from multiprocessing import Pool
    PATH = os.path.abspath(os.path.join(HERE, '..', 'review', 'check', 'ranges.npz'))
    C.init(PATH)
    names = C.Z['pose_names'].tolist()
    with Pool(int(os.environ.get('MISO_JOBS', 6)), C.init, (PATH,)) as pool:
        res = pool.map(C.frame, [('poses', i) for i in range(len(names))], chunksize=1)
    hit = {n: [k for k, lim in C.LIMIT.items() if k in r[1] and r[1][k][0] < lim] for n, r in zip(names, res)}
    base = {}
    print('Safe range of each control from the neutral pose, one axis at a time (degrees). Combined poses can meet earlier.')
    for ctl, ax, what, angles in SWEEP:
        base[ctl] = hit[f'{ctl}|{ax}|0']
        side = []
        for sg in (-1, 1):
            good, stop = 0, 'end of sweep'
            for a in sorted((x for x in angles if x * sg > 0), key=abs):
                if hit[f'{ctl}|{ax}|{a}']:
                    stop = f'{a}: ' + ', '.join(hit[f'{ctl}|{ax}|{a}'])
                    break
                good = a
            side.append((good, stop))
        print(f'{ctl:8s} {ax:4s}  {what:28s} {side[0][0]:+4d} .. {side[1][0]:+4d}    first contact {side[0][1]}  |  {side[1][1]}')
    print('neutral itself:', {k: v for k, v in base.items() if v} or 'clean')
