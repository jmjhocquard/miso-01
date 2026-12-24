"""Cheap EEVEE motion preview: run.sh py scripts/miso_strip.py OUTDIR HEIGHT START END STEP [CAM]"""
import bpy, sys, os
a = sys.argv[sys.argv.index('--') + 1:]
out, h, f0, f1, st = os.path.abspath(a[0]), int(a[1]), int(a[2]), int(a[3]), int(a[4])
s = bpy.context.scene
r = s.render
r.engine = 'BLENDER_EEVEE'
s.eevee.taa_render_samples = 8
if len(a) > 5:
    s.camera = bpy.data.objects[a[5]]
c = s.camera
r.resolution_x, r.resolution_y = int(c.get('res_x', 1080)), int(c.get('res_y', 1350))
r.resolution_percentage = max(1, round(100 * h / r.resolution_y))
r.image_settings.file_format = 'JPEG'
for f in range(f0, f1 + 1, st):
    s.frame_set(f)
    r.filepath = os.path.join(out, f'p_{f:04d}.jpg')
    bpy.ops.render.render(write_still=True)
