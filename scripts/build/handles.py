"""Pictures of the outgoing file, posed with its own handles: blender -b FILE.blend --python scripts/build/handles.py -- OUTDIR"""
import sys, os
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__))]
import bpy, look
from mathutils import Vector, Quaternion
OUT = sys.argv[sys.argv.index('--') + 1]; os.makedirs(OUT, exist_ok=True); s = bpy.context.scene; arm = bpy.data.objects['MISO rig']; cam = look.stage(s, '#E7DCC4'); look.engine(s, 'eevee', 24); P = arm.pose.bones
def go(n, v): b = P[n]; b.location = b.bone.matrix_local.to_3x3().inverted() @ Vector(v)
def shot(name, **k): arm.update_tag(); bpy.context.view_layer.update(); look.aim(cam, at=k.get('at', (0, 0, .5)), size=1.25, res=(700, 700), turn=k.get('turn', 10), lift=8); look.shot(os.path.join(OUT, name + '.png'))
print('ACTIONS IN FILE', len(bpy.data.actions), 'TEXTS', [t.name for t in bpy.data.texts], 'IMAGES', len(bpy.data.images), 'LIBRARIES', len(bpy.data.libraries))
act = bpy.data.actions['Hello' if 'Hello' in bpy.data.actions else bpy.data.actions[0].name]; arm.animation_data.action = act; arm.animation_data.action_slot = act.slots[0]; s.frame_set(int(act.frame_end) // 2); shot('action')
for name, at in (('Pose by hand, in the bath', 'bath'), ('Pose by hand, on the table', 'table')):
    act = bpy.data.actions[name]; arm.animation_data.action = act; arm.animation_data.action_slot = act.slots[0]; arm['controls'] = 0.; arm.update_tag(); s.frame_set(0); base = {n: P[n].location.copy() for n in P.keys() if n.startswith('ctl')}; look_at = tuple(P['miso'].matrix.translation[:2]) + (.46 if at == 'table' else .5,)
    shot(at + '_action', at=look_at); arm['controls'] = 1.; arm.update_tag(); s.frame_set(0); shot(at + '_start', at=look_at); arm.animation_data.action = None
    for n, v in (('ctl_hand_L', (.01, -.03, .10)), ('ctl_hand_R', (.03, -.04, .05)), ('ctl_lids', (0, 0, -.02))): go(n, v); P[n].location += base[n]
    P['ctl_look'].rotation_euler = (0, 0, .3); P['ctl_stalk'].rotation_quaternion = Quaternion((1, 0, 0), .45); shot(at + '_moved', at=look_at); shot(at + '_side', at=look_at, turn=65)
