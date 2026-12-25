"""Compares the arm of arms.py with the arm of the rig, frame by frame. blender -b scripts/blend/miso_v3.blend --python scripts/tests/joints.py -- clip@frame[,...]"""
import sys, os
sys.path[:0] = [os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'build')]
import bpy, numpy as np, anim, arms, clips, pose
from curves import value
arm = bpy.data.objects['MISO_rig']; s = bpy.context.scene; P = arm.pose.bones
for job in sys.argv[sys.argv.index('--') + 1].split(','):
    c, f = job.split('@'); f = int(f); anim.assign(arm, bpy.data.actions[c]); s.frame_set(f); n, K, o = clips.CLIPS[c](); ch = {k: K.get(k, [(0, v), (n, v)]) for k, v in clips.REST.items()}; g = lambda k, i: float(value(ch[k], i)); w = arms.walk(g, n, pose.GRIP, o.get('loop', False), own=o.get('own', {}), droop=o.get('droop', {})); B = P['MCH_bowl'].matrix @ arm.data.bones['MCH_bowl'].matrix_local.inverted()
    M = P['MCH_body'].matrix @ arm.data.bones['MCH_body'].matrix_local.inverted(); home = lambda q: (np.c_[q, np.ones(len(q))] @ np.array(M.inverted()).T)[:, :3]
    for S, sd in (('L', 1), ('R', -1)):
        b = {k: g(k, f) for k in ('x', 'y', 'z', 'rx', 'ry', 'rz', 'sq')}; b.update(s=g('s' + S, f), dz=g(S + 'dz', f) + w[S][1][f]); az, r, z = g(S + 'az', f) + w[S][0][f], pose.GRIP[S]['r'] + g(S + 'dr', f), pose.GRIP[S]['z'] + b['dz']; m = arms.arm(b, sd, az, r, z); j = [P[k + S].matrix.translation for k in ('DEF_upper_', 'DEF_fore_', 'DEF_hand_')]
        print('JOINTS', c, f, S, 'walk %.1f need %.0f' % (w[S][0][f], w[S][2][f]), 'room plan %.4f rig %.4f' % (arms.room(b, sd, az, r, z), arms.clear(*[np.array(q) for q in j], home)), 'plan', [np.round(q, 3).tolist() for q in m[:3]], 'rig', [np.round(np.array(B.inverted() @ q), 3).tolist() for q in j], 'dr', g(S + 'dr', f), 'dz', round(b['dz'], 3))
