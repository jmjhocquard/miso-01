"""Opens the published GLB in Blender again and compares it with the master, posed and moving.
run: ./run.sh py scripts/miso_roundtrip.py [file.glb ...]      without names it takes both published models
For each file: size, parts, bones, clips and their length, prints, and how far the posed surface lies from the master's, in millimetres of an 18 cm toy."""
import bpy, json, os, sys
import numpy as np
from mathutils.bvhtree import BVHTree
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FILES = sys.argv[sys.argv.index('--') + 1:] or ['exports/miso_01.glb', 'exports/miso_01_mobile.glb']
s = bpy.context.scene
MM = 1000 * s.unit_settings.scale_length             # the master is built at 1 unit = 10 cm, and the importer converts the file's metres to the unit of the scene
rig, mouth = bpy.data.objects['MISO_Rig'], bpy.data.objects['MISO_Mouth']
parts = [o for o in bpy.data.collections['MISO_Toy'].objects if o.type == 'MESH']
SHOTS = [('MISO_Loop_NodsOff', f) for f in (1, 36, 41, 64, 71, 76, 80, 99, 118, 133)] + [(a.name, 1) for a in bpy.data.actions if a.name.startswith(('POSE_', 'FACE_'))]


def play(arm, face, act):
    for idb in (arm, face):
        idb.animation_data_create()
        idb.animation_data.action = act
        idb.animation_data.action_slot = next((x for x in act.slots if x.target_id_type == idb.id_type), None)


def surface(o, k):
    dg = bpy.context.evaluated_depsgraph_get()
    e = o.evaluated_get(dg)
    me = e.to_mesh()
    V = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get('co', V)
    M = np.array(e.matrix_world)
    V = (V.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]) * k
    me.calc_loop_triangles()
    T = np.empty(len(me.loop_triangles) * 3, np.int32)
    me.loop_triangles.foreach_get('vertices', T)
    e.to_mesh_clear()
    return V, T.reshape(-1, 3)


MASTER = {}
for a, f in SHOTS:
    play(rig, mouth.data.shape_keys, bpy.data.actions[a])
    s.frame_set(f)
    for o in parts:
        V, T = surface(o, MM)
        MASTER[a, f, o.name] = (V, T)
names = {o.name: o.name for o in parts}
layers = {o.name: sum(n.type == 'MAP_RANGE' and n.label.startswith('tampo') for n in o.data.materials[0].node_tree.nodes) for o in parts}
clips = {a.name: a.frame_range[1] - a.frame_range[0] for a in bpy.data.actions if a.name.startswith(('POSE_', 'FACE_', 'MISO_'))}
bad, report = 0, {}
for path in FILES:
    before, acts = set(bpy.data.objects), set(bpy.data.actions)
    try:
        bpy.ops.import_scene.gltf(filepath=os.path.join(ROOT, path))
    except Exception as e:
        print('ROUNDTRIP', path, 'NOT READABLE BY BLENDER:', str(e).strip().splitlines()[-1][:160])
        report[path] = 'not readable by Blender: ' + str(e).strip().splitlines()[-1][:160]
        bad += 1
        continue
    new = [o for o in bpy.data.objects if o not in before]
    arm = next(o for o in new if o.type == 'ARMATURE')
    mesh = {o.name.split('.00')[0]: o for o in new if o.type == 'MESH' and o.name.split('.00')[0] in names}
    got = {a.name.split('.00')[0]: a for a in bpy.data.actions if a not in acts}
    face = next(o for n, o in mesh.items() if n == 'MISO_Mouth').data.shape_keys
    worst, far = (0, ''), []
    for a, f in SHOTS:
        play(arm, face, got[a])
        fps = s.render.fps
        r = got[a].frame_range
        for at in [f - 1 + int(round(r[0]))] if a.startswith('MISO_') else sorted({int(r[0]), int(np.ceil(r[1]))}):      # a pose has to be right on its last frame too
            s.frame_set(at)
            for n, o in mesh.items():
                V, _ = surface(o, MM)
                mv, mt = MASTER[a, f, n]
                t = BVHTree.FromPolygons(mv.tolist(), mt.tolist())
                d = np.array([t.find_nearest(v)[3] for v in V[::max(1, len(V) // 700)].tolist()])
                far.append(d.mean())
                worst = max(worst, (float(d.max()), f'{n[5:]} in {a} f{f}'))
    prints = []
    for n, o in mesh.items():
        nt = o.data.materials[0].node_tree
        b = next(x for x in nt.nodes if x.type == 'BSDF_PRINCIPLED')
        img = next((x.image for x in nt.nodes if x.type == 'TEX_IMAGE'), None)
        spread = 0
        if b.inputs['Base Color'].links and img:
            px = np.empty(len(img.pixels), np.float32)
            img.pixels.foreach_get(px)
            w, h = img.size
            px = px.reshape(h, w, 4)[..., :3]
            me = o.data
            uv = np.empty(len(me.loops) * 2, np.float32)
            me.uv_layers[0].data.foreach_get('uv', uv)
            c = uv.reshape(-1, 3, 2).mean(1)
            q = px[np.clip((c[:, 1] * h).astype(int), 0, h - 1), np.clip((c[:, 0] * w).astype(int), 0, w - 1)]
            spread = float(np.abs(q - np.median(q, 0)).max())
        if layers[n] and spread < .03:
            prints.append(n)
    V = np.concatenate([surface(o, MM)[0] for o in mesh.values()])
    r = dict(parts=f'{len(mesh)} of {len(parts)}', bones=len(arm.data.bones), triangles=sum(len(o.data.loop_triangles) or sum(len(p.vertices) - 2 for p in o.data.polygons) for o in mesh.values()),
             clips=f'{len([c for c in clips if c in got])} of {len(clips)}', missing_clips=[c for c in clips if c not in got], loop_seconds=round((got['MISO_Loop_NodsOff'].frame_range[1] - got['MISO_Loop_NodsOff'].frame_range[0]) / s.render.fps, 3),
             mouth_shapes=len(face.key_blocks) - 1, parts_without_their_print=prints, height_mm=round(float(np.ptp(V[:, 2])), 1),
             surface_mean_mm=round(float(np.mean(far)), 3), surface_worst_mm=round(worst[0], 3), worst_at=worst[1])
    ok = len(mesh) == len(parts) and not r['missing_clips'] and not prints and worst[0] < .5 and abs(r['loop_seconds'] - 6) < .05 and 180 < r['height_mm'] < 192
    bad += not ok
    report[path] = r
    print('ROUNDTRIP', path, 'PASS' if ok else 'FAIL', json.dumps(r))
    for o in new:
        bpy.data.objects.remove(o)
    for a in set(bpy.data.actions) - acts:
        bpy.data.actions.remove(a)
json.dump(report, open(os.path.join(ROOT, 'exports', 'roundtrip.json'), 'w'), indent=1)
print('ROUNDTRIP_RESULT', 'FAIL' if bad or len(report) != len(FILES) else 'PASS', len(report), 'files')
