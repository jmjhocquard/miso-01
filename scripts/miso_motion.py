"""Quick loop previews from cameras the film never shows, for motion review.
./run.sh py scripts/miso_motion.py OUTDIR side|back|front [START END]"""
import bpy, os, sys, math, time
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]
out, view = os.path.join(os.path.abspath(a[0]), a[1]), a[1]
f0, f1 = (int(a[2]), int(a[3])) if len(a) > 3 else (1, 144)
os.makedirs(out, exist_ok=True)
s = bpy.context.scene
s.render.engine = 'BLENDER_EEVEE'
s.eevee.taa_render_samples = 12
s.eevee.use_raytracing = False
bpy.data.collections['MISO_Packaging'].hide_render = True
act = bpy.data.actions['MISO_Loop_NodsOff']
for idb in (bpy.data.objects['MISO_Rig'], bpy.data.objects['MISO_Mouth'].data.shape_keys):
    idb.animation_data.action = act
    idb.animation_data.action_slot = next(x for x in act.slots if x.target_id_type == idb.id_type)
dv = Vector({'side': (1, -.12, .06), 'back': (.12, 1, .08), 'front': (0, -1, .04)}[view]).normalized()
cd = bpy.data.cameras.new('motion')
c = bpy.data.objects.new('motion', cd)
s.collection.objects.link(c)
cd.type, cd.ortho_scale, cd.clip_end = 'ORTHO', 1.42 * 1.8, 60
c.location = Vector((.03, 0, .60)) * 1.8 + dv * 9
c.rotation_euler = (-dv).to_track_quat('-Z', 'Y').to_euler()
bpy.data.objects['STUDIO_Pivot'].rotation_euler[2] = math.atan2(dv.x, -dv.y)
s.camera = c
s.render.resolution_x = s.render.resolution_y = 720
s.render.resolution_percentage = 100
t = time.time()
for f in range(f0, f1 + 1):
    s.frame_set(f)
    s.render.filepath = os.path.join(out, f'f_{f:04d}.png')
    bpy.ops.render.render(write_still=True)
print('MOTION', view, f1 - f0 + 1, 'frames', round(time.time() - t, 1), 's')
