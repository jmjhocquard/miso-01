"""Films of clips as numbered pictures, in the materials, light and ground of the toy. Can be shared out over several processes.
blender -b scripts/blend/miso_v3.blend --python scripts/build/playblast.py -- OUTDIR clip[:view],... part parts [size|WIDTHxHEIGHT] [step]
A picture that exists is skipped with RESUME=1, so a film can be made in several goes.
Environment: LOOK a ground of lookdev.py or a colour (else that of the edition), EDITION, SAMPLES."""
import sys, os
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__))]
import bpy, lookdev, pose, anim, clips
a = sys.argv[sys.argv.index('--') + 1:]; d, part, parts = a[0], int(a[2]), int(a[3]); w, h = (int(x) for x in ((a[4] if len(a) > 4 else '420').split('x') * 2)[:2]); step = int(a[5]) if len(a) > 5 else 1
s = bpy.context.scene; r = s.render; E = lookdev.EDITIONS[os.environ.get('EDITION', 'soak')]; look = os.environ.get('LOOK') or E['ground']
piv, cam = lookdev.stage(s, lookdev.GROUNDS.get(look, look)); lookdev.assign(lookdev.materials(E)); lookdev.engine(s, 'eevee', int(os.environ.get('SAMPLES', 24)))
r.resolution_x, r.resolution_y = w, h; s.view_settings.view_transform = 'Khronos PBR Neutral'; r.image_settings.file_format = 'JPEG'; r.image_settings.quality = 92; arm = bpy.data.objects['MISO_rig']; jobs = []
for q in a[1].split(','): c, _, v = q.partition(':'); v = v or 'hero'; jobs += [(c, v, f) for f in range(0, clips.CLIPS[c]()[0], step)]
last = None
for c, v, f in jobs[len(jobs) * part // parts:len(jobs) * (part + 1) // parts]:
    if (c, v) != last: anim.assign(arm, bpy.data.actions[c]); pose.camera(s, piv, cam, v); os.makedirs(os.path.join(d, f'{c}_{v}'), exist_ok=True); last = (c, v); print('FILM', c, v)
    path = os.path.join(d, f'{c}_{v}', f'{f // step:04d}.jpg')
    if os.environ.get('RESUME') and os.path.exists(path) and os.path.getsize(path): continue
    s.frame_set(f); r.filepath = path + '.part.jpg'; bpy.ops.render.render(write_still=True); os.replace(r.filepath, path)
