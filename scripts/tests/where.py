"""Where arms and hands touch the bowl most, frame by frame. blender -b BLEND --python scripts/tests/where.py -- CLIP[,CLIP] [step]"""
import sys, os; R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path[:0] = [os.path.join(R, 'build')]
import bpy, numpy as np, anim, props, skin, textures
a = sys.argv[sys.argv.index('--') + 1:]; o = bpy.data.objects['skin']; arm = bpy.data.objects['MISO_rig']; st = int(a[1]) if len(a) > 1 else 4
for m in o.modifiers:
    if m.type == 'SUBSURF': m.levels = 1
for c in a[0].split(','):
    anim.assign(arm, bpy.data.actions[c]); n = int(bpy.data.actions[c].frame_end); out = []
    for f in range(0, n + 1, st):
        bpy.context.scene.frame_set(f); e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).data; N = len(e.vertices); V = np.empty(N * 3, np.float32); e.vertices.foreach_get('co', V); V = V.reshape(-1, 3).astype(float); Q = np.empty(N * 3, np.float32); e.attributes['rest'].data.foreach_get('vector', Q); Q = Q.reshape(-1, 3).astype(float); s = np.empty(N, np.float32); e.attributes['arm_s'].data.foreach_get('value', s)
        M = np.linalg.inv(np.array(arm.matrix_world @ arm.pose.bones['DEF_bowl'].matrix @ arm.data.bones['DEF_bowl'].matrix_local.inverted())); V = V @ M[:3, :3].T + M[:3, 3]; row = []
        for S, sd in (('L', 1), ('R', -1)):
            on = (s > .03) & (Q[:, 0] * sd > 0); d = textures.polygon(np.hypot(V[on, 0], V[on, 1]), V[on, 2], props.SEC, 0); k = int(d.argmax()); q = (Q[on][k] * [sd, 1, 1] - skin.WRI) @ np.stack([skin.HX, skin.FWD, skin.HZ], 1); part = 'forearm' if q[0] < -.01 else 'palm' if q[0] < .055 and q[1] < .035 else 'thumb' if q[1] > .035 and q[0] < .06 else f'finger{1 if q[1] > .012 else 4 if q[1] < -.012 else 2}'; row.append(f'{S} {d[k]:+.4f} {part}')
        out.append(f'f{f}: ' + ' | '.join(row))
    print('WHERE', c, *out, sep='\n  ')
