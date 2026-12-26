"""The Blender file that goes out: the character with one action per move and handles for posing by hand.
blender -b scripts/blend/miso.blend --python scripts/build/actions.py -- ABSOLUTE_OUT.blend [clip ...]
Property `controls` on the skeleton: 0 the actions move him, 1 the handles in the collection Controls do."""
import sys, os, json, math
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(os.path.dirname(HERE), 'anim')]
import bpy, numpy as np
import model, rig, form, look
from form import A, UL, FL
from mathutils import Matrix, Vector, Quaternion
a = sys.argv[sys.argv.index('--') + 1:]; OUT, only = a[0], a[1:]; assert OUT.endswith('.blend') and 'scripts/blend' not in OUT.replace('\\', '/')
V4 = os.path.dirname(HERE); info = json.load(open(os.path.join(V4, 'exports', 'clips.json'), encoding='utf8')); NAMES = [b['name'] for b in info['bones']]; W = 10
arm = bpy.data.objects['MISO rig']; S = bpy.context.scene; S.render.fps = 24
# ---------------------------------------------------------------- handles
bpy.context.view_layer.objects.active = arm; arm.select_set(True); bpy.ops.object.mode_set(mode='EDIT'); E = arm.data.edit_bones
def handle(name, parent, p, R, size):
    e = E.new(name); e.head = p; e.tail = Vector(p) + Vector((A(R)[:, 1] * size).tolist()); e.align_roll(Vector(A(R)[:, 2].tolist())); e.parent = E[parent]; e.use_deform = False; return name
B = rig.BONES; I = np.eye(3); made = []
for s, g in (('L', 1), ('R', -1)):
    el = B['fore_' + s].p; mid = (B['upper_' + s].p + B['hand_' + s].p) / 2; out = el - mid; out = out / (np.linalg.norm(out) + 1e-9)
    made += [handle('ctl_hand_' + s, 'ground', B['hand_' + s].p, B['hand_' + s].R, .07), handle('ctl_elbow_' + s, 'ground', el + out * .30, I, .04), handle('ctl_foot_' + s, 'ground', B['foot_' + s].p, B['foot_' + s].R, .07)]
made += [handle('ctl_look', 'chest', (0, -.46, .40), B['eye_L'].R, .05), handle('ctl_lids', 'chest', (.17, -.42, .46), I, .03), handle('ctl_stalk', 'chest', (0, .12, .86), B['stalk_1'].R, .10)]
bpy.ops.object.mode_set(mode='POSE'); P = arm.pose.bones
arm['controls'] = 0.; arm.id_properties_ui('controls').update(min=0., max=1., description='0: the actions move him. 1: the handles do.')
def follow(bone, kind, target, share=1., **k):
    c = P[bone].constraints.new(kind); c.target = arm; c.subtarget = target; c.name = 'handle ' + target
    for n, v in k.items(): setattr(c, n, v)
    d = c.driver_add('influence').driver; d.type = 'SCRIPTED'; v = d.variables.new(); v.name = 'on'; v.targets[0].id = arm; v.targets[0].data_path = '["controls"]'; d.expression = f'on * {share}'; return c
L = dict(target_space='LOCAL', owner_space='LOCAL')
def elbow(bone, s, t):
    """A helper on the soft curve through the elbow: turned by its share, and laid on the curve by three points on the bones, each with its weight."""
    follow(bone, 'COPY_ROTATION', 'fore_' + s, t, **L); follow(bone, 'COPY_LOCATION', 'upper_' + s, head_tail=1 - form.SOFT / UL); follow(bone, 'COPY_LOCATION', 'fore_' + s, round(2 * t * (1 - t) / (1 - t * t), 5)); follow(bone, 'COPY_LOCATION', 'fore_' + s, t * t, head_tail=form.SOFT / FL)
for s in 'LR':
    c = follow('fore_' + s, 'IK', 'ctl_hand_' + s, chain_count=2, use_stretch=False, pole_target=arm, pole_subtarget='ctl_elbow_' + s)
    # the pole angle that leaves the resting arm where it is
    up, x = Vector((B['fore_' + s].p - B['upper_' + s].p).tolist()).normalized(), Vector(B['upper_' + s].R[:, 0].tolist()); pole = Vector((A(arm.data.bones['ctl_elbow_' + s].head_local) - B['upper_' + s].p).tolist()); goal = Vector((B['hand_' + s].p - B['upper_' + s].p).tolist()); proj = goal.cross(pole).cross(up); ang = x.angle(proj); c.pole_angle = -ang if x.cross(proj).angle(up) < 1 else ang
    [follow(b + s, 'COPY_ROTATION', 'upper_' + s, round(k, 4), **L) for b, k in rig.SWING]; [elbow(b + s, s, t) for b, t in rig.BEND]; follow('hand_' + s, 'COPY_ROTATION', 'ctl_hand_' + s); follow('wrist_' + s, 'COPY_ROTATION', 'hand_' + s, .5, **L); follow('twist_' + s, 'COPY_ROTATION', 'hand_' + s, .62, use_x=False, use_z=False, **L)
    follow('foot_' + s, 'COPY_TRANSFORMS', 'ctl_foot_' + s); follow('leg_' + s, 'STRETCH_TO', 'foot_' + s, rest_length=B['leg_' + s].len, volume='VOLUME_XZX', keep_axis='SWING_Y')
    follow('eye_' + s, 'COPY_ROTATION', 'ctl_look', mix_mode='AFTER', **L)
    for lid, k in (('up', -58), ('lo', 26)): c = follow(f'lid_{lid}_{s}', 'TRANSFORM', 'ctl_lids', **L, map_from='LOCATION', map_to='ROTATION', use_motion_extrapolate=False, from_min_z=-.05, from_max_z=0.); c.map_to_x_from = 'Z'; c.to_min_x_rot = math.radians(-k); c.to_max_x_rot = 0.; c.mix_mode_rot = 'AFTER'
for i in range(1, 9): follow(f'stalk_{i}', 'COPY_ROTATION', 'ctl_stalk', .125, mix_mode='AFTER', **L)
# ---------------------------------------------------------------- order: what one touches first, colours, simple outlines
bpy.ops.object.mode_set(mode='OBJECT'); D = arm.data; [D.collections.remove(c) for c in list(D.collections_all)]
def group(name, bones, colour, show=True):
    c = D.collections.new(name); c.is_visible = show
    for b in bones: c.assign(D.bones[b]); D.bones[b].color.palette = colour
is_ = lambda *p: [n for n in NAMES if n.startswith(p)]
group('Controls', made, 'THEME01'); group('Body', ['miso', 'pelvis', 'belly', 'chest', 'torso', 'face', 'bowl', 'broth', 'ladle', 'bean', 'sip'], 'THEME09'); group('Arms and legs', is_('shoulder', 'upper', 'fore', 'hand', 'leg', 'foot', 'toes'), 'THEME04'); group('Fingers', is_('f1', 'f2', 'f3', 'f4'), 'THEME03'); group('Stalk', is_('stalk'), 'THEME02'); group('Face', is_('eye', 'pupil', 'lid', 'brow', 'lip', 'cheek', 'mouth', 'tongue', 'socket'), 'THEME06', False); group('Helpers', is_('delt', 'bend', 'twist', 'wrist', 'float', 'ground'), 'THEME10', False)
hide = bpy.data.collections.new('Handles'); S.collection.children.link(hide); hide.hide_render = hide.hide_viewport = True
def outline(name, V, F):
    m = bpy.data.meshes.new(name); m.from_pydata(V, F, []); o = bpy.data.objects.new(name, m); hide.objects.link(o); return o
ring = outline('handle ring', [(math.cos(t) * .8, 0, math.sin(t) * .8) for t in np.linspace(0, 2 * math.pi, 33)[:-1]], [(i, (i + 1) % 32) for i in range(32)]); box = outline('handle box', [(x, y, z) for x in (-.6, .6) for y in (-.6, 1.4) for z in (-.35, .35)], [(0, 1), (2, 3), (4, 5), (6, 7), (0, 2), (1, 3), (4, 6), (5, 7), (0, 4), (1, 5), (2, 6), (3, 7)])
for n in made: P[n].custom_shape = box if 'foot' in n or 'hand' in n else ring; P[n].rotation_mode = 'QUATERNION' if 'look' not in n else 'XYZ'
# what a handle does not use cannot be moved by accident: look and stalk are turned, lids go up and down, elbows are only moved
for n in made:
    P[n].lock_scale = (True,) * 3
    if n in ('ctl_look', 'ctl_stalk'): P[n].lock_location = (True,) * 3
    if n == 'ctl_lids': P[n].lock_location = (True, True, False)
    if n == 'ctl_lids' or 'elbow' in n: P[n].lock_rotation = (True,) * 3; P[n].lock_rotation_w = True
arm.show_in_front = True; D.display_type = 'STICK'
# ---------------------------------------------------------------- one action per move
REST = {}
for n in NAMES:
    b = B[n]; M = Matrix(b.R.tolist()).to_4x4(); M.translation = Vector(b.p); PM = Matrix()
    if b.parent: p = B[b.parent]; PM = Matrix(p.R.tolist()).to_4x4(); PM.translation = Vector(p.p)
    REST[n] = np.array((PM.inverted() @ M).inverted())
def mats(q): x, y, z, w = q.T; return np.stack([1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y), 2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x), 2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)], 1).reshape(-1, 3, 3)
def quats(R):
    q = np.empty((len(R), 4)); t = np.trace(R, axis1=1, axis2=2)
    for i, m in enumerate(R): e = Matrix(m.tolist()).to_quaternion(); q[i] = (e.w, e.x, e.y, e.z)
    for i in range(1, len(q)):
        if q[i] @ q[i - 1] < 0: q[i] *= -1
    return q
def thin(y, tol):
    """The frames that are needed so that straight lines between them stay within tol."""
    keep = {0, len(y) - 1}; todo = [(0, len(y) - 1)]
    while todo:
        i, j = todo.pop()
        if j - i < 2: continue
        k = np.arange(i, j + 1); d = np.abs(y[i:j + 1] - (y[i] + (y[j] - y[i]) * (k - i) / (j - i))); m = int(d.argmax())
        if d[m] > tol: keep.add(i + m); todo += [(i, i + m), (i + m, j)]
    return sorted(keep)
count = 0; worst = 0.; arm.animation_data_create()
def basis(clip):
    X = np.fromfile(os.path.join(V4, 'exports', 'clips', clip['name'] + '.bin'), np.float32).reshape(-1, len(NAMES), W).astype(float); out = {}
    for j, n in enumerate(NAMES):
        r = REST[n]; T = X[:, j, :3] @ r[:3, :3].T + r[:3, 3]; q = quats(r[:3, :3] @ mats(X[:, j, 3:7])); out[n] = (T, q, X[:, j, 7:10])
    return out
KIND = (('location', 0, 2e-5), ('rotation_quaternion', 1, 1e-4), ('scale', 2, 2e-4)); order = [c for c in info['clips'] if not only or c['name'] in only]
for c in order:
    act = bpy.data.actions.new(c['name']); act.use_fake_user = True; slot = act.slots.new(id_type='OBJECT', name='MISO rig'); bag = act.layers.new('Move').strips.new(type='KEYFRAME').channelbag(slot, ensure=True); act.use_frame_range = True; act.frame_start, act.frame_end = 0, c['n']; act.use_cyclic = bool(c['loop']); data = basis(c)
    for n in NAMES:
        for path, k, tol in KIND:
            Y = data[n][k]
            if path == 'scale' and np.abs(Y - 1).max() < 1e-5: continue
            for i in range(Y.shape[1]):
                y = Y[:, i]; f = thin(y, tol) if np.ptp(y) > tol else [0]; fc = bag.fcurves.new(f'pose.bones["{n}"].{path}', index=i, group_name=n); fc.keyframe_points.add(len(f)); co = np.empty(2 * len(f), np.float32); co[::2] = f; co[1::2] = y[f]; fc.keyframe_points.foreach_set('co', co); fc.keyframe_points.foreach_set('interpolation', np.ones(len(f), np.int32)); fc.update(); count += len(f)
    for e in c['events']: m = act.pose_markers.new(e['kind']); m.frame = int(round(e['f']))
for n in NAMES: P[n].rotation_mode = 'QUATERNION'
# ---------------------------------------------------------------- does it do what it says?
def use(name): act = bpy.data.actions[name]; arm.animation_data.action = act; arm.animation_data.action_slot = act.slots[0]
def still(): [setattr(b, 'matrix_basis', Matrix()) for b in P]
def see(): bpy.context.view_layer.update(); g = bpy.context.evaluated_depsgraph_get(); g.update(); return arm.evaluated_get(g).pose.bones
def world(clip, f):
    X = np.fromfile(os.path.join(V4, 'exports', 'clips', clip['name'] + '.bin'), np.float32).reshape(-1, len(NAMES), W)[f]; M = {}
    for j, n in enumerate(NAMES): q = X[j, 3:7]; m = Matrix.LocRotScale(Vector(X[j, :3]), Quaternion((q[3], q[0], q[1], q[2])), Vector(X[j, 7:10])); M[n] = (M[B[n].parent] @ m) if B[n].parent else m
    return M
for c in order:
    use(c['name'])
    for f in {c['n'] // 5, c['n'] // 2, c['n'] * 4 // 5}: S.frame_set(f); E_ = see(); M = world(c, f); worst = max(worst, max((E_[n].matrix.translation - M[n].translation).length for n in NAMES))
print('ACTIONS', len(order), 'keys', count, 'largest difference to the solver', round(worst, 6)); assert worst < 6e-4
arm.animation_data.action = None; still(); before = {n: b.matrix.copy() for n, b in ((b.name, b) for b in see())}; arm['controls'] = 1.; arm.update_tag(); E_ = see(); calm = max((E_[n].matrix.translation - before[n].translation).length for n in NAMES); print('HANDLES at rest, nothing may move:', round(calm, 5))
miss = 0.
for s, g in (('L', 1), ('R', -1)):
    for d in ((.01 * g, -.02, .05), (-.04 * g, -.03, .03), (.0, .02, .05), (.01 * g, .0, .09)): P['ctl_hand_' + s].location = P['ctl_hand_' + s].bone.matrix_local.to_3x3().inverted() @ Vector(d); arm.update_tag(); E_ = see(); m_ = (E_['hand_' + s].matrix.translation - E_['ctl_hand_' + s].matrix.translation).length; far = (E_['ctl_hand_' + s].matrix.translation - E_['upper_' + s].matrix.translation).length; print('  hand', s, d, 'off', round(m_, 4), 'asked', round(far, 4), 'arm', round(UL + FL, 4)); miss = max(miss, m_); assert far < UL + FL, 'the test asks for a place that no arm of his can reach'
    P['ctl_hand_' + s].location = (0, 0, 0); P['ctl_foot_' + s].location = (0, -.03, .03); arm.update_tag(); E_ = see(); m_ = (E_['foot_' + s].matrix.translation - E_['ctl_foot_' + s].matrix.translation).length; print('  foot', s, 'off', round(m_, 4)); miss = max(miss, m_); P['ctl_foot_' + s].location = (0, 0, 0)
print('HANDLES hand and foot follow within', round(miss, 5)); assert calm < 2e-3 and miss < 2e-3
P['ctl_look'].rotation_mode = 'XYZ'; [(setattr(P[n], 'location', (0, 0, 0)), setattr(P[n], 'rotation_quaternion', (1, 0, 0, 0))) for n in made]
# two places to start from: a whole pose with the handles lying on his hands, elbows and feet
starts = []
for name, clip, f in (('Pose by hand, in the bath', 'Soak', 0), ('Pose by hand, on the table', 'Stand', 20)):
    c = next((c for c in info['clips'] if c['name'] == clip), None)
    if only and clip not in only: continue
    arm['controls'] = 0.; arm.animation_data.action = None; data = basis(c); M = world(c, f); act = bpy.data.actions.new(name); act.use_fake_user = True; arm.animation_data.action = act
    def key(n, *paths): [P[n].keyframe_insert(q, frame=0, group=n) for q in paths]
    for n in NAMES: P[n].location, P[n].rotation_quaternion, P[n].scale = data[n][0][f], data[n][1][f], data[n][2][f]; key(n, 'location', 'rotation_quaternion', 'scale')
    see()
    for s in 'LR':
        for ctl, src in (('ctl_hand_', 'hand_'), ('ctl_foot_', 'foot_')): m = M[src + s].normalized(); P[ctl + s].matrix = m; bpy.context.view_layer.update(); key(ctl + s, 'location', 'rotation_quaternion')
        el, mid = M['fore_' + s].translation, (M['upper_' + s].translation + M['hand_' + s].translation) / 2; d = el - mid; d = d.normalized() if d.length > .004 else Vector((1 if s == 'L' else -1, 0, 0)); P['ctl_elbow_' + s].matrix = Matrix.Translation(el + d * .16); bpy.context.view_layer.update(); key('ctl_elbow_' + s, 'location')
    for n in ('ctl_look', 'ctl_lids', 'ctl_stalk'): key(n, 'location', 'rotation_euler' if n == 'ctl_look' else 'rotation_quaternion')
    arm['controls'] = 1.; arm.update_tag(); S.frame_set(0)
    for s in 'LR':                                                                                  # the elbow handle goes round the line from shoulder to hand until the elbow is where it was
        A0, H0, E0 = (M[n + s].translation.copy() for n in ('upper_', 'hand_', 'fore_')); axis = (H0 - A0).normalized(); mid = A0 + axis * (E0 - A0).dot(axis); d0 = (E0 - mid).normalized(); lo, hi = -80., 80.
        def miss_(t): P['ctl_elbow_' + s].matrix = Matrix.Translation(E0 + Matrix.Rotation(math.radians(t), 3, axis) @ d0 * .16); arm.update_tag(); return (see()['fore_' + s].matrix.translation - E0).length
        for step in (10., 2., .4, .08): ts = np.arange(lo, hi + step / 2, step); best = min(ts, key=miss_); lo, hi = best - step, best + step
        miss_(best); key('ctl_elbow_' + s, 'location')
    S.frame_set(0); E_ = see(); off = {n: (E_[n].matrix.translation - M[n].translation).length for n in ('hand_L', 'hand_R', 'fore_L', 'fore_R', 'foot_L', 'foot_R', 'ladle', 'eye_L')}; print('START', name, {k: round(v, 4) for k, v in off.items()}); assert max(off.values()) < 4e-3; starts.append(name)
arm['controls'] = 0.; still(); use('Soak' if not only else only[0]); S.frame_start, S.frame_end = 0, 143; S.frame_set(0)
t = bpy.data.texts.new('READ ME'); t.write("""MISO / 01, version 4.0.0. Copyright (c) 2026 jmjhocquard. The terms are in LICENSE-ARTWORK.md: open it, study it, render it for yourself. Not to be published, sold or manufactured without permission.

Every move is an action of the skeleton "MISO rig". Choose one in the Action Editor. The scene runs at 24 frames per second. Actions that repeat carry the mark "cyclic". Markers in an action name what happens there: a splash, a drop, a puff of steam.

To pose him by hand: choose the action "Pose by hand, in the bath" or "Pose by hand, on the table", set the property "controls" of the skeleton (Object properties, Custom Properties) to 1 and move the handles in the bone collection Controls: hands, elbows, feet, look, lids, stalk. Body, stalk and fingers can also be turned directly. Without any action he stands in the pose he was built in, which is not meant to be seen.

The handles have no hard limits: the limits of his joints were kept while the moves were made. Turn look and stalk, slide lids up and down.

Units: 1 is 18.1 centimetres.
""")
look.stage(S, '#E7DCC4'); look.engine(S, 'eevee', 64); look.aim(S.camera, at=(0, 0, .5), size=1.4, res=(1600, 1600), turn=12, lift=8); bpy.data.orphans_purge(do_recursive=True); bpy.ops.file.pack_all()
for i in bpy.data.images:                                                                           # the pictures are inside: the name of the folder they came from means nothing to anybody else
    if i.packed_files:
        q = '//textures/' + i.filepath.replace('\\', '/').split('/')[-1]; i.filepath_raw = q
        for k in i.packed_files: k.filepath = q
bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=True, copy=True); print('SAVED', OUT, round(os.path.getsize(OUT) / 1e6, 1), 'MB')
