"""The scene for people who download it: studio, first bath, hero camera, all clips, his box, pictures packed, nothing unused.
blender -b scripts/blend/miso_v3.blend --python scripts/build/release_blend.py -- OUT.blend      Writes a copy, uncompressed; the file it was opened from stays as it is."""
import sys, os, math
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__))]
import bpy
from mathutils import Vector
import anim, box, clips, lookdev, plates, pose
NOTE = """MISO / 01, version 3.1

Space plays the clip. Eighteen clips: Dope Sheet, Action Editor, choose an action for MISO_rig.
Pose him in Pose Mode with the CTRL_ bones. A guide to the controls is in docs/RIG.md of the repository:
https://github.com/jmjhocquard/miso-01

His box is in the collection Box, which is switched off. Switch it on in the Outliner (screen and camera)
and make "Camera with box" the active camera. It is a drawing of a box: nothing has been folded or printed.
He is 17 cm tall at rest, ladle included; one unit of the scene is 18.1 cm.

Private use only. Please do not publish or sell the scene, pictures of it or anything made from it.
The full terms are in LICENSE-ARTWORK.md.
"""
out = sys.argv[sys.argv.index('--') + 1]; s = bpy.context.scene; E = lookdev.EDITIONS['soak']; toy = pose.Toy(); piv, cam = lookdev.stage(s, E['ground']); lookdev.assign(lookdev.materials(E)); lookdev.engine(s, 'cycles', 160)
_, d, t, h, w, hp, _, _ = plates.JOBS['making-final']; d = Vector(d).normalized(); c = cam.data; c.type, c.sensor_fit, c.sensor_height, c.lens, c.clip_start = 'PERSP', 'VERTICAL', 24, 85, .02
cam.location = Vector(t) + d * (h * 85 / 24); cam.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler(); piv.rotation_euler[2] = math.atan2(d.x, -d.y)
for n in clips.CLIPS: bpy.data.actions[n].use_fake_user = True
anim.assign(toy.arm, bpy.data.actions['Soak']); s.frame_start, s.frame_end = 0, clips.CLIPS['Soak']()[0] - 1; s.render.fps = anim.FPS; s.frame_set(0)
r = s.render; r.resolution_x, r.resolution_y, r.resolution_percentage = w, hp, 100; r.image_settings.file_format = 'PNG'; r.filepath = '//render_'; r.use_stamp = False; s.cycles.device = 'CPU'                          # opens on every computer; the card can be chosen in the render settings
# the box stands behind him, switched off, with a camera of its own
B = box.make(s); kit = bpy.data.collections['Box']; _, bd, bt, bh, bw, bhp, ((bx, by), turn), _, him, _ = box.JOBS['box-both']; bd = Vector(bd).normalized(); B['base'].location = (bx - him[0], by - him[1], 0); B['base'].rotation_euler = (0, 0, math.radians(turn)); kit.hide_viewport = kit.hide_render = True
c2 = cam.copy(); c2.data = cam.data.copy(); c2.name = c2.data.name = 'Camera with box'; cam.users_collection[0].objects.link(c2); c2.location = Vector(bt) - Vector(him) + bd * (bh * 85 / 24); c2.rotation_euler = (-bd).to_track_quat('-Z', 'Y').to_euler()
bpy.data.texts.new('Read me').write(NOTE)
for i in bpy.data.images:
    if i.source == 'FILE' and not i.packed_file: i.pack()
    if i.source == 'FILE': i.filepath = '//' + os.path.basename(i.filepath_raw.replace('\\', '/'))
bpy.ops.outliner.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)
missing = [n for n in clips.CLIPS if n not in bpy.data.actions]; loose = [i.name for i in bpy.data.images if i.source == 'FILE' and not i.packed_file]
if missing or loose: raise SystemExit(f'missing clips {missing}, pictures outside {loose}')
os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True); bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(out), compress=False, copy=True, relative_remap=False)
print('SCENE', round(os.path.getsize(out) / 1e6, 1), 'MB', len(bpy.data.actions), 'clips', len(bpy.data.images), 'pictures', len(bpy.data.meshes), 'meshes')
