"""Opens the finished GLB in an empty Blender and compares every move with the solver. blender -b --factory-startup --python scripts/build/reopen.py -- ABS.glb ABS_OUTDIR"""
import sys, os, json
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE]
import bpy, numpy as np, look
from mathutils import Matrix, Vector, Quaternion
F, OUT = sys.argv[sys.argv.index('--') + 1:][:2]; os.makedirs(OUT, exist_ok=True); V4 = os.path.dirname(HERE); info = json.load(open(os.path.join(V4, 'exports', 'clips.json'), encoding='utf8')); B = info['bones']; NAMES = [b['name'] for b in B]
bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene; s.render.fps = 24; bpy.ops.import_scene.gltf(filepath=F); arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE'); acts = {a.name.split('_MISO')[0]: a for a in bpy.data.actions}
print('OBJECTS', sorted(o.name for o in bpy.data.objects if o.type == 'MESH' and not o.name.startswith('Ico')), 'ACTIONS', len(bpy.data.actions), 'BONES', len(arm.data.bones), 'IMAGES', len(bpy.data.images)); worst = (0, ''); K = .181
def use(n): a = acts.get(n) or next(x for k, x in acts.items() if k.startswith(n)); arm.animation_data_create(); arm.animation_data.action = a; arm.animation_data.action_slot = a.slots[0]; [t.__setattr__('mute', True) for t in arm.animation_data.nla_tracks]
for c in info['clips']:
    use(c['name']); X = np.fromfile(os.path.join(V4, 'exports', 'clips', c['name'] + '.bin'), np.float32).reshape(-1, len(B), 10)
    for f in {0, c['n'] // 3, c['n'] * 2 // 3, c['n']}:
        for b in arm.pose.bones: b.matrix_basis = Matrix()
        s.frame_set(f); M = {}
        for j, b in enumerate(B): q = X[f, j, 3:7]; m = Matrix.LocRotScale(Vector(X[f, j, :3]), Quaternion((q[3], q[0], q[1], q[2])), Vector(X[f, j, 7:10])); M[b['name']] = M[b['parent']] @ m if b['parent'] else m
        for n in NAMES:
            if n in arm.pose.bones: d = ((arm.matrix_world @ arm.pose.bones[n].matrix).translation - M[n].translation * K).length / K; worst = max(worst, (d, f'{c["name"]} {f} {n}'))
print('REOPENED largest difference', round(worst[0], 6), worst[1])
cam = look.stage(s, '#E7DCC4'); look.engine(s, 'eevee', 32); st = [o for o in bpy.data.collections['Stage'].objects]; top = next(o for o in bpy.data.objects if o.name == 'MISO 01'); top.scale = [v / K * 1. for v in top.scale]
for i, (n, f) in enumerate((('Greet', 44), ('PeekOut', 60), ('Dance', 60))):
    if not any(k.startswith(n) for k in acts): n = list(acts)[i * 7]
    use(n); [setattr(b, 'matrix_basis', Matrix()) for b in arm.pose.bones]; s.frame_set(f); look.aim(cam, at=(0, 0, .48), size=1.45, res=(700, 700), turn=14, lift=10); look.shot(os.path.join(OUT, f'reopen_{i}.png'))
