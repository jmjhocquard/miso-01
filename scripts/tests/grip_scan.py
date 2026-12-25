"""Depth of the palm in the rim and touch of the hand for small changes of the resting grip. blender -b scripts/blend/wip.blend --python scripts/tests/grip_scan.py"""
import sys, os
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path[:0] = [os.path.join(R, 'build')]
import bpy, numpy as np, pose, props, textures
t = pose.Toy(); t.arm.animation_data and setattr(t.arm.animation_data, 'action', None); o = bpy.data.objects['skin']
def verts():
    e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).data; V = np.empty(len(e.vertices) * 3, np.float32); e.vertices.foreach_get('co', V); return V.reshape(-1, 3), e
t.neutral(); V, e = verts(); a = np.empty(len(V), np.float32); e.attributes['arm_s'].data.foreach_get('value', a); arms = a > .10; right = V[:, 0] < 0; res = []
for dz in (0, .003, .006, .009, .012, .015):
    for dr in (-.006, 0, .006):
        for dp in (0, 5, 10, 16):
            t.neutral(); pose.settled(t); pose.hang(t, dz=dz, dr=dr, pi=dp); pose.lie(t, dz=dz, dr=dr, pi=dp); t.arm.update_tag(); bpy.context.view_layer.update(); V, _ = verts(); d = textures.polygon(np.hypot(V[:, 0], V[:, 1]), V[:, 2], props.SEC, 0)
            for S, k in (('L', arms & ~right), ('R', arms & right)): q = d[k]; w = V[k]; r = np.hypot(w[:, 0], w[:, 1]); out = (q > -.003) & (r > props.WALL_R + .008); res.append((S, dz, dr, dp, float(q.max()), int((q > -.002).sum()), int(out.sum())))
for S in 'LR':
    g = sorted([x for x in res if x[0] == S and x[4] <= .0060], key=lambda x: -x[6] * 2 - x[5])[:6]; print('SCAN', S, 'now', [x[4:] for x in res if x[0] == S and x[1:4] == (0, 0, 0)], *['\n      dz %.3f dr %.3f pitch +%d depth %.4f touch %d outside %d' % x[1:] for x in g])
