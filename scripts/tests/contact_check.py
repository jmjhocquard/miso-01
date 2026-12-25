"""Contacts of a pose with the bowl, measured on the skin: depth into the wall, reach of the arms, feet and ring against the floor.
blender -b scripts/blend/wip.blend --python scripts/tests/contact_check.py -- pose[,pose]"""
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'build'))
import bpy, numpy as np, pose, props, textures, skin
from mathutils import Matrix
def coords(ob):
    e = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()); V = np.empty(len(e.data.vertices) * 3, np.float32); e.data.vertices.foreach_get('co', V); return V.reshape(-1, 3).astype(float)
def wall_depth(P, bowl):
    """Depth inside the wall of the bowl (positive = inside the material)."""
    Q = np.c_[P, np.ones(len(P))] @ np.array(bowl.inverted()).T; r = np.hypot(Q[:, 0], Q[:, 1]); return textures.polygon(r, Q[:, 2], [(a, b) for a, b in props.SEC], 0)
def measure(t):
    ob = bpy.data.objects['skin']; g = {v.index: v.name for v in ob.vertex_groups}; V = coords(ob); me = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).data; s = np.empty(len(me.vertices), np.float32); me.attributes['s_line'].data.foreach_get('value', s); arm = s < .02;  bowl = t.P['DEF_bowl'].matrix @ t.B['DEF_bowl'].matrix_local.inverted(); d = wall_depth(V, bowl); row = {}
    R = np.empty(len(me.vertices) * 3, np.float32); me.attributes['rest'].data.foreach_get('vector', R); side = R.reshape(-1, 3)[:, 0]
    for S, k in (('L', side > 0), ('R', side < 0)):
        a = arm & k; i = np.where(a)[0][d[a].argmax()]; sh, wr = t.P['MCH_upper_' + S].head, t.P['CTRL_hand_ik_' + S].matrix.translation; row[S] = dict(depth=round(float(d[a].max()), 4), at=[round(float(x), 3) for x in V[i]], reach=round((wr - sh).length / (skin.UL + skin.FL), 3), wrist_bend=round(float(np.degrees(t.P['MCH_fore_' + S].matrix.to_3x3().col[1].angle(t.P['MCH_hand_' + S].matrix.to_3x3().col[1]))), 0))
    row['bulb'] = round(float(d[~arm & (s > .0905)].max()), 4); row['pod'] = round(float(wall_depth(coords(bpy.data.objects['pod']), bowl).max()), 4); row['floor'] = {n: round(float(coords(bpy.data.objects[n])[:, 2].min()), 4) for n in ('bowl',)}; return row
if __name__ == '__main__':
    t = pose.Toy()
    for p in sys.argv[sys.argv.index('--') + 1].split(','): t.neutral(); pose.POSES[p](t); t.arm.update_tag(); bpy.context.view_layer.update(); bpy.context.view_layer.update(); print('CONTACT', p, measure(t))
