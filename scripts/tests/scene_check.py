"""Opens the scene for download from an empty folder and looks whether everything is in it.   blender -b FILE.blend --python-exit-code 1 --python scripts/tests/scene_check.py -- PICTURE.png"""
import sys, bpy
s = bpy.context.scene; arm = bpy.data.objects['MISO_rig']; bad = []; dg = bpy.context.evaluated_depsgraph_get
place = lambda: [tuple(round(x, 4) for x in arm.pose.bones[b].matrix.translation) for b in ('CTRL_body', 'CTRL_ladle') if b in arm.pose.bones]
if len(bpy.data.actions) != 12: bad.append(f'{len(bpy.data.actions)} clips')
for a in bpy.data.actions:
    arm.animation_data.action = a; arm.animation_data.action_slot = a.slots[0]; lo, hi = (int(x) for x in a.frame_range); seen = set()
    for f in (lo, (2 * lo + hi) // 3, (lo + hi) // 2): s.frame_set(f); dg(); seen.add(str(place()))
    if len(seen) < 2: bad.append(f'{a.name} does not move')
for i in bpy.data.images:
    if i.source == 'FILE' and not (i.packed_file and i.has_data or i.packed_file and i.size[0]): bad.append(f'picture {i.name}')
lost = [m.name for m in bpy.data.materials if m.node_tree and any(n.type == 'TEX_IMAGE' and n.image is None for n in m.node_tree.nodes)]; lost and bad.append(f'materials without picture {lost}')
drv = [d.data_path for d in (arm.animation_data.drivers if arm.animation_data else []) if not d.is_valid]; drv and bad.append(f'{len(drv)} drivers that do not work')
a = bpy.data.actions['Soak']; arm.animation_data.action = a; arm.animation_data.action_slot = a.slots[0]; s.frame_set(0); r = s.render; r.resolution_percentage = 30; s.cycles.samples = 24; r.filepath = sys.argv[sys.argv.index('--') + 1]; bpy.ops.render.render(write_still=True)
print('SCENE opened', sorted(a.name for a in bpy.data.actions)); print('RESULT', 'PASS' if not bad else f'FAIL {bad}'); sys.exit(1 if bad else 0)
