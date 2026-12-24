"""Stage 1 of the checks: ./run.sh py scripts/miso_dump.py OUT.npz
Writes rest meshes, weights and the deform matrices of every loop frame and pose, so stage 2 needs no Blender.
Also proves that plain linear skinning equals Blender's evaluated meshes."""
import bpy, sys, os
import numpy as np
out = os.path.abspath(sys.argv[sys.argv.index('--') + 1])
S = 1.8
s, rig = bpy.context.scene, bpy.data.objects['MISO_Rig']
toy = sorted(bpy.data.collections['MISO_Toy'].objects, key=lambda o: o.name)
PB = rig.pose.bones
BN = [b.name[4:] for b in rig.data.bones if b.name.startswith('DEF_')]
CN = [b.name[5:] for b in rig.data.bones if b.name.startswith('CTRL_')]
data = {'bones': np.array(BN), 'ctrl': np.array(CN), 'parts': np.array([o.name for o in toy])}
for o in toy:
    me = o.data
    co = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get('co', co)
    data['V:' + o.name] = co.reshape(-1, 3) / S
    me.calc_loop_triangles()
    tr = np.empty(len(me.loop_triangles) * 3, np.int32)
    me.loop_triangles.foreach_get('vertices', tr)
    data['T:' + o.name] = tr.reshape(-1, 3)
    W = np.zeros((len(me.vertices), len(BN)), np.float32)
    lut = {g.index: BN.index(g.name[4:]) for g in o.vertex_groups}
    for v in me.vertices:
        for g in v.groups:
            W[v.index, lut[g.group]] = g.weight
    data['W:' + o.name] = W / W.sum(1, keepdims=True)

# the orange print as delivered: the distance map sampled at every vertex of the head
img, me = bpy.data.images['PRINT_Head'], bpy.data.objects['MISO_Head'].data
w, h = img.size
px = np.empty(w * h * 4, np.float32)
img.pixels.foreach_get(px)
uv, li = np.empty(len(me.loops) * 2, np.float32), np.empty(len(me.loops), np.int32)
me.uv_layers[0].data.foreach_get('uv', uv)
me.loops.foreach_get('vertex_index', li)
q = uv.reshape(-1, 2) * (w, h) - .5
i0 = np.floor(q).astype(int)
f = q - i0
px = px.reshape(h, w, 4)[..., 0]
at = lambda dx, dy: px[np.clip(i0[:, 1] + dy, 0, h - 1), np.clip(i0[:, 0] + dx, 0, w - 1)]
val = (at(0, 0) * (1 - f[:, 0]) + at(1, 0) * f[:, 0]) * (1 - f[:, 1]) + (at(0, 1) * (1 - f[:, 0]) + at(1, 1) * f[:, 0]) * f[:, 1]
data['print:MISO_Head'] = np.zeros(len(me.vertices), np.float32)
data['print:MISO_Head'][li] = val - .5


def mats(pre, names):
    M = np.stack([np.array(PB[pre + n].matrix @ PB[pre + n].bone.matrix_local.inverted()) for n in names]).astype(np.float64)
    M[:, :3, 3] /= S
    return M


mods = [o.modifiers['MISO_Rig'] for o in toy]


def show(on):
    for m in mods:
        m.show_viewport = on


def use(name):
    act = bpy.data.actions[name]
    for idb in (rig, bpy.data.objects['MISO_Mouth'].data.shape_keys):
        idb.animation_data.action = act
        idb.animation_data.action_slot = next(x for x in act.slots if x.target_id_type == idb.id_type)


def compare(label):
    show(True)
    dg = bpy.context.evaluated_depsgraph_get()
    dg.update()
    M, worst = mats('DEF_', BN), 0
    for o in toy:
        if o.data.shape_keys:
            continue
        ev = o.evaluated_get(dg)
        co = np.empty(len(ev.data.vertices) * 3, np.float32)
        ev.data.vertices.foreach_get('co', co)
        V, W = data['V:' + o.name], data['W:' + o.name]
        P = np.einsum('vb,bij,vj->vi', W, M[:, :3, :3], V, optimize=True) + W @ M[:, :3, 3]
        worst = max(worst, float(np.abs(P - co.reshape(-1, 3) / S).max()))
    show(False)
    return label, worst


show(False)
cmp_ = []
use('MISO_Loop_NodsOff')
D, C = [], []
for f in range(1, 146):
    s.frame_set(f)
    D.append(mats('DEF_', BN))
    C.append(mats('CTRL_', CN))
    if f in (36, 79):
        cmp_.append(compare(f'loop {f}'))
data['loop'], data['loop_ctrl'] = np.stack(D), np.stack(C)
poses = [a.name for a in bpy.data.actions if a.name.startswith(('POSE_', 'FACE_'))]
P = []
for n in poses:
    use(n)
    s.frame_set(1)
    P.append(mats('DEF_', BN))
    if n == 'POSE_Hero':
        cmp_.append(compare(n))
data['poses'], data['pose_names'] = np.stack(P), np.array(poses)
# master scale must scale the toy as one piece
use('POSE_Neutral')
s.frame_set(1)
a = mats('DEF_', BN)
rig.animation_data.action = None
PB['CTRL_master'].scale = (1.2,) * 3
bpy.context.view_layer.update()
data['scale_a'], data['scale_b'] = a, mats('DEF_', BN)
data['skin_error'] = np.array([c[1] for c in cmp_])
np.savez(out, **data)
print('DUMP', out, 'frames', len(D), 'poses', len(poses), 'skinning vs Blender, worst error x1000 H', [(c[0], round(c[1] * 1000, 4)) for c in cmp_])
