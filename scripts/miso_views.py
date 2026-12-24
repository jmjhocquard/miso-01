"""Quick look renders of the saved scene for visual QA.

blender -b blender/miso_01.blend --python scripts/miso_views.py -- OUT.png ENGINE SIZE VIEW[,VIEW..] [FRAME]
VIEW: hero | cam:NAME | front | back | left | right | tq | tqb | face | top
Each view is written to OUT_<view>.png
"""
import bpy, sys, math, os
from mathutils import Vector
out, eng, size, views = sys.argv[sys.argv.index('--') + 1:][:4]
out = os.path.abspath(out)
rest = sys.argv[sys.argv.index('--') + 1:][4:]
s = bpy.context.scene


def use_action(name):
    act = bpy.data.actions[name]
    for idb in (bpy.data.objects['MISO_Rig'], bpy.data.objects['MISO_Mouth'].data.shape_keys):
        idb.animation_data.action = act
        idb.animation_data.action_slot = next(x for x in act.slots if x.target_id_type == idb.id_type)
    s.frame_set(1)


if rest and rest[0].startswith('POSE_'):
    use_action(rest[0])
elif rest:
    s.frame_set(int(rest[0]))
r = s.render
r.engine = {'E': 'BLENDER_EEVEE', 'C': 'CYCLES', 'W': 'BLENDER_WORKBENCH'}[eng]
if eng == 'C':
    p = bpy.context.preferences.addons['cycles'].preferences
    p.compute_device_type = 'HIP'
    p.get_devices()
    for d in p.devices:
        d.use = d.type == 'HIP'
    s.cycles.device = 'GPU'
    s.cycles.samples = 40
    s.cycles.denoising_use_gpu = True
else:
    s.eevee.taa_render_samples = 16
size = int(size)
D = {'front': (0, -1, .06), 'back': (.15, 1, .10), 'left': (1, 0, .06), 'right': (-1, 0, .06), 'tq': (-.6, -1, .18),
     'tql': (.7, -1, .18), 'tqb': (.55, 1, .22), 'top': (0, -.35, 1)}
for v in views.split(','):
    if v == 'hero' or v.startswith('cam:'):
        c = bpy.data.objects['CAM_Hero' if v == 'hero' else v[4:]]
        r.resolution_x, r.resolution_y = (int(c.get('res_x', 1080)), int(c.get('res_y', 1350)))
        r.resolution_percentage = int(100 * size / max(r.resolution_x, r.resolution_y))
        s.camera = c
        bpy.data.objects['STUDIO_Pivot'].rotation_euler[2] = math.radians(c.get('studio_az', -19))
        bpy.data.collections['MISO_Packaging'].hide_render = not c.get('show_box', 0)
        if not rest and c.get('action'):
            use_action(c['action'])
    else:
        cd = bpy.data.cameras.new('tmp')
        c = bpy.data.objects.new('tmp', cd)
        s.collection.objects.link(c)
        tgt, dist = Vector((0, 0, .9)), 7.4
        dv = Vector(D.get(v, (-.25, -1, .1))).normalized()
        cd.lens = 85
        if v == 'face':
            tgt, dist = Vector((0, 0, 1.12)), 4.4
        c.location = tgt + dv * dist
        c.rotation_euler = (-dv).to_track_quat('-Z', 'Y').to_euler()
        # swing the whole studio with the camera so every angle gets the same light
        bpy.data.objects['STUDIO_Pivot'].rotation_euler[2] = math.atan2(dv.x, -dv.y)
        s.camera = c
        r.resolution_x = r.resolution_y = size
        r.resolution_percentage = 100
    r.filepath = f"{os.path.splitext(out)[0]}_{v.replace(':', '_')}.png"
    bpy.ops.render.render(write_still=True)
