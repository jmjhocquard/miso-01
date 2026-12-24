"""Writes the scene for the release: opens on the hero view, unused data gone, uncompressed so that web/tools/release.mjs can clear local paths.
run: ./run.sh py scripts/miso_release_blend.py      -> release/miso_01_plain.blend      Never touches blender/miso_01.blend."""
import bpy, os, math
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
s = bpy.context.scene
c = s.camera = bpy.data.objects['CAM_Hero']
bpy.data.objects['STUDIO_Pivot'].rotation_euler[2] = math.radians(c['studio_az'])
act = bpy.data.actions['MISO_Loop_NodsOff']
for idb in (bpy.data.objects['MISO_Rig'], bpy.data.objects['MISO_Mouth'].data.shape_keys):
    idb.animation_data.action = act
    idb.animation_data.action_slot = next(x for x in act.slots if x.target_id_type == idb.id_type)
s.frame_start, s.frame_end = 1, 144
s.frame_set(1)
s.render.use_stamp_filename = False
s.render.filepath = '//render_'
s.cycles.device = 'CPU'                                      # opens on every computer; switch to GPU in the render settings
os.makedirs(os.path.join(ROOT, 'release'), exist_ok=True)
bpy.ops.file.pack_all()
bpy.ops.outliner.orphans_purge(do_recursive=True)
missing = [n for n in ('MISO_Loop_NodsOff', 'POSE_Hero', 'POSE_Neutral') if n not in bpy.data.actions]
assert not missing, missing
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(ROOT, 'release', 'miso_01_plain.blend'), compress=False, copy=True)
print('PLAIN', round(os.path.getsize(os.path.join(ROOT, 'release', 'miso_01_plain.blend')) / 1e6, 1), 'MB', len(bpy.data.actions), 'actions')
