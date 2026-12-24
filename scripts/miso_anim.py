"""MISO / 01 - pose library and the six-second loop "Nods off, wakes itself".

Executed by miso_build.py (shares its namespace) once the rig exists.
Rotations are written in ARMATURE axes (degrees), independent of bone roll:
  rx > 0 nod forward | ry > 0 lean to character-left (+X) | rz > 0 turn to +X
Locations are in toy heights. Scale is (side, length, side) in bone space.
Feet also have a roll in degrees: + lifts the heel over the toe, - lifts the toe over the heel.

Acting is keyed by hand below. Contacts are then solved against the real surfaces (the same
distance fields the meshes come from), so nothing relies on hand-tuned clearances.
"""
from bpy_extras import anim_utils

REST = {p.name: p.bone.matrix_local.to_3x3() for p in PB}
CTL = [n for n in CTRL]


def arm_quat(rx=0, ry=0, rz=0):
    return (Quaternion((0, 0, 1), math.radians(rz)) @ Quaternion((0, 1, 0), math.radians(ry))
            @ Quaternion((1, 0, 0), math.radians(rx)))


def local_quat(name, rx=0, ry=0, rz=0):
    m = REST['CTRL_' + name]
    return (m.inverted() @ arm_quat(rx, ry, rz).to_matrix() @ m).to_quaternion()


def pose(name, rx=0, ry=0, rz=0, loc=(0, 0, 0), s=None, roll=0.0):
    """s = volume-preserving squash factor along the bone."""
    p = PB['CTRL_' + name]
    p.rotation_mode = 'QUATERNION'
    p.rotation_quaternion = local_quat(name, rx, ry, rz)
    p.location = REST['CTRL_' + name].inverted() @ (Vector(loc) * S)
    k = s if s is not None else 1.0
    w = k ** ((-0.70 if k < 1 else -0.62) if name == 'body' else -0.5)           # the legs keep their girth, so the belly bulges a little more
    p.scale = (w, k, w)
    if name.startswith('foot'):
        p['roll'] = float(roll)


def reset():
    for n in CTL:
        pose(n)
    mouth.data.shape_keys.key_blocks['Gasp'].value = mouth.data.shape_keys.key_blocks['Yawn'].value = 0


def key(name, frame, prev={}):
    p = PB['CTRL_' + name]
    q = p.rotation_quaternion.copy()
    if name in prev and prev[name].dot(q) < 0:
        q.negate()
        p.rotation_quaternion = q
    prev[name] = q
    for ch in ('location', 'rotation_quaternion', 'scale') + (('["roll"]',) if name.startswith('foot') else ()):
        p.keyframe_insert(ch, frame=frame, group='CTRL_' + name)


def crest_curl(ry=0, rx=0, rz=0, w=(.34, .28, .22, .16)):
    for i, k in enumerate(w):
        pose(f'crest_{i + 1}', rx=rx * k, ry=ry * k, rz=rz * k)


def look(x=0, z=0):
    """Gaze in degrees: x > 0 towards the ladle side, z > 0 up."""
    d = .55
    pose('look', loc=(d * math.tan(math.radians(x)), 0, d * math.tan(math.radians(z))))


def lids(r, l, slope_r=6, slope_l=-4):
    """Closure 0 (wide open) .. 1 (shut on the lower lid), camera-left (R) then camera-right (L).
    The slope levels out while closing, because the lower lid's edge is level."""
    for n, c, sl in (('lid.R', r, slope_r), ('lid.L', l, slope_l)):
        pose(n, rx=-46 + (G.LID_SHUT + 46.4) * min(c, 1), ry=sl * float(1 - sst(.62, .97, c)))


# hand resting on the belly above the hoop (scripts/miso_solve_arm.py: finger pads on the belly, wrist bend shared by two joints)
REST_ARM_R = dict(rx=-73.8, ry=-13.3, rz=29.5)
REST_MITT_R = dict(rx=12.2, ry=-20.4, rz=-33.2)
PAT_ARM_R = dict(rx=-78.1, ry=-6.0, rz=23.2)
PAT_MITT_R = dict(rx=6.9, ry=-20.0, rz=-30.7)
POSES = {}


def P(fn):
    POSES[fn.__name__] = fn
    return fn


@P
def Hero():
    pose('body', ry=3.0, loc=(-.024, 0, -.004), s=.985)
    pose('chest', ry=2.5, rx=1)
    pose('head', ry=7, rx=3, rz=-7)
    look(16, 9)
    lids(.52, .34, 8, -5)
    pose('arm.R', **REST_ARM_R)
    pose('mitt.R', **REST_MITT_R)
    pose('arm.L', ry=-7, rz=-12)
    pose('mitt.L', ry=-7, rz=-6)
    crest_curl(ry=-5, rx=3, rz=5)
    pose('bowl', rx=20, ry=-5)
    pose('pod_1.R', ry=1); pose('pod_2.R', ry=2)
    pose('pod_1.L', ry=-5); pose('pod_2.L', ry=-3); pose('pod_3.L', ry=-2)
    pose('foot.R', rz=-4); pose('foot.L', rz=5)


@P
def Neutral():
    lids(.42, .42, 4, -4)
    look(0, 0)


@P
def Test_Crouch():
    pose('body', s=.80, loc=(0, 0, -.012)); pose('chest', s=.90, rx=6)
    pose('head', rx=7, loc=(0, 0, .020)); lids(.7, .7)
    pose('arm.L', ry=-18); pose('arm.R', ry=18); pose('pod_1.L', ry=-10); pose('pod_1.R', ry=10)


@P
def Test_Airborne():
    pose('master', loc=(0, 0, .19)); pose('body', s=1.14); pose('chest', s=1.05)
    pose('foot.L', roll=20, loc=(0, 0, -.062)); pose('foot.R', roll=20, loc=(0, 0, -.062))
    for s_, k in (('L', -1), ('R', 1)):
        pose('arm.' + s_, ry=50 * k); pose(f'pod_1.{s_}', ry=52 * k); pose(f'pod_2.{s_}', ry=14 * k)
    lids(0, 0); crest_curl(ry=-14)
    mouth.data.shape_keys.key_blocks['Gasp'].value = 1


@P
def Test_WeightShift():
    pose('body', loc=(-.055, 0, 0), ry=-7); pose('chest', ry=7)
    pose('head', rz=30, ry=5); look(18, 0); pose('foot.L', roll=9)
    pose('arm.L', ry=-7); pose('arm.R', ry=6)


@P
def Test_ArmsUp_Blink():
    for s_, k in (('L', -1), ('R', 1)):
        pose('arm.' + s_, ry=54 * k, rz=16 * k); pose('mitt.' + s_, ry=8 * k)
        pose('pod_1.' + s_, ry=56 * k); pose('pod_2.' + s_, ry=16 * k)
    lids(1, 1); pose('head', rx=-4, loc=(0, 0, .014))


# ------------------------------------------------------------ faces: only lids, gaze and mouth differ from Neutral
# name: (closure R, closure L, brow slope R, L, gaze x, z, Gasp, Yawn)
FACES = {'Sleepy': (.52, .56, 8, -5, 4, -4, 0, 0), 'Awake': (.12, .12, 2, -2, 0, 2, 0, 0), 'SideEye': (.50, .36, 9, -3, 24, 3, 0, 0),
         'Startled': (0, 0, 0, 0, 0, 5, 1, 0), 'Yawn': (.88, .92, 3, -3, 0, 0, 0, 1), 'Asleep': (1, 1, 0, 0, 0, -6, 0, 0)}


def Face(name):
    r, l, sr, sl, gx, gz, gasp, yawn = FACES[name]
    lids(r, l, sr, sl)
    look(gx, gz)
    mouth.data.shape_keys.key_blocks['Gasp'].value, mouth.data.shape_keys.key_blocks['Yawn'].value = gasp, yawn


# ------------------------------------------------------------ the loop
# Each beat lists only what changes; everything else interpolates. Frame 145 repeats frame 1.
LIFT, LAND, APEX = 66, 76, .122                     # both shoes leave / meet the floor exactly on these frames


def flight(f):
    """Ballistic height of the whole toy: fastest at take-off and at contact, no hanging at the top."""
    m = (LIFT + LAND) / 2
    return APEX * max(0.0, 1 - ((f - m) / (LAND - m)) ** 2)


HL = (0, 0, .008)                                   # a little neck, so the chin stays off the shoulders
LOOP = {
    'body': [(1, dict(s=.985, loc=(-.018, 0, -.004), ry=2)), (10, dict(s=1.012, loc=(-.018, 0, 0), ry=2)), (19, dict(s=.985, loc=(-.018, 0, -.004), ry=2)),
             (32, dict(s=.955, loc=(.006, 0, -.010), ry=4)), (35, dict(s=.950, loc=(.010, 0, -.011), ry=4)), (39, dict(s=1.045, loc=(-.010, 0, .002), ry=-2)),
             (47, dict(s=1.020, loc=(-.010, 0, 0), ry=-1)), (56, dict(s=1.0, loc=(-.004, 0, 0), ry=-2)), (63, dict(s=.86, loc=(0, 0, -.014), rx=3)),
             (66, dict(s=1.06, loc=(0, 0, .026))), (71, dict(s=1.02, loc=(0, 0, .006))), (76, dict(s=1.055, loc=(0, 0, .006))),
             (79, dict(s=.83, loc=(0, 0, -.016), rx=2)), (83, dict(s=1.045, loc=(-.004, 0, .002))), (87, dict(s=.980, loc=(-.010, 0, -.002), ry=1)),
             (91, dict(s=1.0, loc=(-.014, 0, 0), ry=2)), (97, dict(s=.985, loc=(-.014, 0, 0), ry=2)), (101, dict(s=1.004, loc=(-.014, 0, 0), ry=2)),
             (114, dict(s=1.050, loc=(-.006, 0, .002))), (120, dict(s=1.055, loc=(-.006, 0, .002))), (127, dict(s=.972, loc=(-.012, 0, -.004), ry=2)),
             (133, dict(s=.955, loc=(-.004, 0, -.008), ry=3)), (137, dict(s=1.010, loc=(-.016, 0, 0), ry=1)), (145, dict(s=.985, loc=(-.018, 0, -.004), ry=2))],
    'chest': [(1, dict(ry=2, s=.99)), (11, dict(ry=2, s=1.010)), (20, dict(ry=2, s=.99)), (34, dict(ry=5, rx=4, s=.98)), (40, dict(ry=-3, rx=-5, s=1.03)),
              (49, dict(ry=-2, rx=-3, s=1.01)), (57, dict(ry=-2, rx=-3)), (64, dict(rx=5, s=.95)), (67, dict(rx=-3, s=1.05)), (76, dict(rx=-2, s=1.04)),
              (80, dict(rx=5, s=.94)), (84, dict(rx=-1, s=1.02)), (88, dict(rx=1, ry=1, s=.995)), (114, dict(rx=-6, s=1.03)), (120, dict(rx=-7, s=1.035)),
              (127, dict(rx=2, ry=2, s=.98)), (133, dict(rx=5, ry=3, s=.98)), (137, dict(rx=-1, ry=1)), (145, dict(ry=2, s=.99))],
    'head': [(1, dict(rx=5, ry=6, rz=-5, loc=HL)), (10, dict(rx=3, ry=6, rz=-5, loc=HL)), (19, dict(rx=6, ry=6.5, rz=-5, loc=HL)), (27, dict(rx=9, ry=6, rz=-4, loc=HL)),
             (36, dict(rx=11, ry=6, rz=-3, loc=HL)), (37, dict(rx=11, ry=6, rz=-3, loc=HL)), (40, dict(rx=-7, ry=-6, rz=-6, loc=HL)), (44, dict(rx=-4, ry=-3, rz=-6, loc=HL)),
             (49, dict(rx=-4, ry=-3, rz=-6, loc=HL)), (55, dict(rx=-8, ry=-5, rz=6, loc=HL)), (58, dict(rx=-7, ry=-5, rz=6, loc=HL)), (64, dict(rx=8, loc=HL)),
             (68, dict(rx=-9, loc=HL)), (75, dict(rx=-5, loc=HL)), (80, dict(rx=9, rz=-2, loc=(0, 0, .020))), (85, dict(rx=0, ry=3, rz=-4, loc=HL)),
             (89, dict(rx=4, ry=4, rz=-5, loc=HL)), (98, dict(rx=1, ry=5, rz=-5, loc=HL)), (108, dict(rx=0, ry=4, rz=-4, loc=HL)), (115, dict(rx=-14, ry=2, rz=2, loc=(0, 0, .022))),
             (120, dict(rx=-15, ry=2, rz=2, loc=(0, 0, .023))), (127, dict(rx=4, ry=5, rz=-4, loc=HL)), (133, dict(rx=11, ry=6, rz=-4, loc=HL)), (136, dict(rx=-2, ry=3, rz=-6, loc=HL)),
             (139, dict(rx=1, ry=4, rz=-5, loc=HL)), (145, dict(rx=5, ry=6, rz=-5, loc=HL))],
    'master': [(1, dict())] + [(f, dict(loc=(0, 0, flight(f)))) for f in range(LIFT - 1, LAND + 2)] + [(145, dict())],
    'arm.L': [(1, dict(ry=-10, rz=-13)), (11, dict(ry=-12, rz=-13)), (20, dict(ry=-11, rz=-13)), (34, dict(ry=-14, rz=-14)), (40, dict(ry=-36, rz=-38)), (48, dict(ry=-31, rz=-36)),
              (57, dict(ry=-20, rz=-20)), (64, dict(ry=-17, rz=-2)), (69, dict(ry=-46, rz=-30)), (76, dict(ry=-42, rz=-32)), (81, dict(ry=-20, rz=-22)), (86, dict(ry=-17, rz=-14)),
              (91, dict(ry=-12, rz=-8)), (107, dict(ry=-10, rz=-10)), (115, dict(ry=-45, rz=-40)), (120, dict(ry=-48, rz=-38)), (128, dict(ry=-12, rz=-15)), (133, dict(ry=-11.5, rz=-15)),
              (138, dict(ry=-12, rz=-14)), (145, dict(ry=-10, rz=-13))],
    'arm.R': [(1, REST_ARM_R), (35, REST_ARM_R), (40, dict(ry=36, rz=40, rx=-8)), (48, dict(ry=31, rz=38, rx=-6)), (57, dict(ry=20, rz=22)), (64, dict(ry=14, rz=14)),
              (69, dict(ry=46, rz=30)), (76, dict(ry=42, rz=32)), (81, dict(ry=20, rz=24)), (86, dict(ry=16, rz=22, rx=-20)), (91, PAT_ARM_R), (95, REST_ARM_R), (99, PAT_ARM_R),
              (103, REST_ARM_R), (145, REST_ARM_R)],
    'mitt.L': [(1, dict(ry=-6, rz=-10)), (35, dict(ry=-3, rz=-10)), (42, dict(ry=-24)), (50, dict(ry=-14)), (64, dict(rz=-6)), (68, dict(ry=10)), (73, dict(ry=-20)), (81, dict(ry=2)),
               (90, dict(ry=-6, rz=-8)), (107, dict(ry=-6, rz=-6)), (115, dict(ry=-20, rz=-6)), (120, dict(ry=-24, rz=-6)), (128, dict(ry=-4, rz=-8)), (145, dict(ry=-6, rz=-10))],
    'mitt.R': [(1, REST_MITT_R), (35, REST_MITT_R), (42, dict(ry=24)), (50, dict(ry=14)), (64, dict(rz=6)), (68, dict(ry=-10)), (73, dict(ry=20)), (81, dict(ry=-2)), (91, PAT_MITT_R),
               (95, REST_MITT_R), (99, PAT_MITT_R), (103, REST_MITT_R), (145, REST_MITT_R)],
}
for s_, rz_ in (('L', 5), ('R', -4)):                # push off over the toes, toes trail in the air, land flat
    k_ = 0 if s_ == 'L' else 1
    LOOP['foot.' + s_] = [(1, dict(rz=rz_)), (63, dict(rz=rz_)), (66, dict(rz=rz_, roll=8)), (67, dict(rz=rz_, roll=11, loc=(0, 0, -.030))), (68, dict(rz=rz_, roll=13 + k_, loc=(0, 0, -.052))),
                          (71, dict(rz=rz_, roll=14 + 2 * k_, loc=(0, 0, -.064))), (74, dict(rz=rz_, roll=9, loc=(0, 0, -.038))), (76, dict(rz=rz_)), (145, dict(rz=rz_))]
#         frame  gaze x, z   lid R, lid L  slopes      gasp (negative = yawn)
FACE = [(1, 4, -8, .80, .74, 5, -4, 0), (10, 4, -8, .76, .70, 5, -4, 0), (19, 4, -9, .84, .80, 5, -4, 0), (30, 6, -12, .97, .96, 3, -3, 0), (36, 6, -12, 1.0, 1.0, 3, -3, 0),
        (38, 0, 0, .06, .02, 0, 0, 1), (47, 0, 0, .04, .00, 0, 0, 1), (52, 24, 20, .16, .10, 4, -2, .45), (58, 26, 21, .34, .28, 9, -7, 0), (63, 0, 0, .55, .52, 9, -9, 0),
        (66, 0, 4, .06, .04, 0, 0, .7), (72, 0, -4, .02, .00, 0, 0, .8), (76, 0, -8, .02, .00, 0, 0, .9), (79, 0, -4, .74, .72, 0, 0, 0), (84, 2, 0, .30, .24, 4, -3, 0),
        (90, 4, -2, .42, .34, 5, -4, 0), (94, 4, -6, .52, .44, 5, -4, 0), (98, 4, -6, 1.0, 1.0, 4, -4, 0), (101, 4, -6, .52, .46, 5, -4, 0), (108, 4, -4, .50, .44, 5, -4, 0),
        (113, 2, 4, .78, .74, 3, -3, -.55), (116, 0, 6, 1.0, 1.0, 2, -2, -1), (120, 0, 6, 1.0, 1.0, 2, -2, -1), (125, 2, -4, .62, .56, 5, -4, 0), (129, 4, -8, .84, .80, 5, -4, 0),
        (133, 5, -11, 1.0, 1.0, 4, -3, 0), (136, 2, 0, .24, .18, 2, -2, .15), (139, 4, -5, .50, .44, 5, -4, 0), (145, 4, -8, .80, .74, 5, -4, 0)]
# acted crest intention (total curl in degrees); physics is layered on top
CREST_ACT = [(1, dict(ry=-8)), (10, dict(ry=-11)), (19, dict(ry=-7)), (28, dict(ry=6, rx=1)), (33, dict(ry=20, rx=2)), (35, dict(ry=50, rx=4)), (37, dict(ry=54, rx=4)),
             (42, dict(ry=-20)), (47, dict(ry=-8)), (52, dict(ry=-12)), (64, dict(ry=-4)), (68, dict(ry=2)), (74, dict(ry=-18)), (80, dict(ry=0)), (85, dict(ry=-12)), (91, dict(ry=-7)),
             (114, dict(ry=-16)), (120, dict(ry=-14)), (127, dict(ry=-6)), (133, dict(ry=4, rx=1)), (137, dict(ry=-12)), (141, dict(ry=-7)), (145, dict(ry=-8))]
BEAN = [(1, dict()), (37, dict()), (40, dict(loc=(0, 0, .035), rx=30)), (46, dict(rx=55)), (64, dict(rx=55)), (69, dict(rx=70)),
        (74, dict(loc=(.012, -.006, .135), rx=215)), (79, dict(rx=360)), (145, dict(rx=360))]
HELD = [(1, 35), (103, 145)]                        # frames where the right palm lies on the breathing belly


def new_action(name):
    for idb in (rig, mouth.data.shape_keys):
        idb.animation_data_create()
        idb.animation_data.action = None
    act = bpy.data.actions.new(name)
    act.use_fake_user = True
    for idb in (rig, mouth.data.shape_keys):
        idb.animation_data.action = act
        sl = act.slots.new(idb.id_type, idb.name)
        idb.animation_data.action_slot = sl
    return act


def build_poses():
    for n, fn in [('POSE_' + n, fn) for n, fn in POSES.items()] + [('FACE_' + n, lambda n=n: Face(n)) for n in FACES]:
        reset()
        new_action(n)
        fn()
        for c_ in CTL:
            key(c_, 1, {})
        for k_ in ('Gasp', 'Yawn'):
            mouth.data.shape_keys.key_blocks[k_].keyframe_insert('value', frame=1)


def eval_curve(keys, f, k, default=0.0):
    """Smooth sampling of an acted channel."""
    fr = [a for a, _ in keys]
    vs = [d.get(k, default) for _, d in keys]
    i = max(0, min(len(fr) - 2, int(np.searchsorted(fr, f, 'right')) - 1))
    t = min(1, max(0, (f - fr[i]) / (fr[i + 1] - fr[i])))
    t = t * t * (3 - 2 * t)
    return vs[i] + (vs[i + 1] - vs[i]) * t


def build_loop():
    reset()
    act = new_action('MISO_Loop_NodsOff')
    for n, ks in LOOP.items():
        for f, kw in ks:
            pose(n, **kw)
            key(n, f)
    kb, ky = (mouth.data.shape_keys.key_blocks[k] for k in ('Gasp', 'Yawn'))
    for f, gx, gz, lr, ll, sr, sl, gs in FACE:
        look(gx, gz)
        lids(lr, ll, sr, sl)
        for n in ('look', 'lid.L', 'lid.R'):
            key(n, f)
        kb.value, ky.value = max(0, gs), max(0, -gs)
        kb.keyframe_insert('value', frame=f)
        ky.keyframe_insert('value', frame=f)
    for f, p in BEAN:
        q = PB['CTRL_bean']
        q.rotation_mode = 'QUATERNION'                             # same channels as the poses, so nothing leaks
        q.location = REST['CTRL_bean'].inverted() @ (Vector(p.get('loc', (0, 0, 0))) * S)
        h_ = math.radians(p.get('rx', 0)) / 2
        q.rotation_quaternion = (math.cos(h_), math.sin(h_), 0, 0)
        q.keyframe_insert('location', frame=f, group='CTRL_bean')
        q.keyframe_insert('rotation_quaternion', frame=f, group='CTRL_bean')
    seat_bean()
    settle_arms()
    secondary()
    return act


def seat_bean(margin=.0006):
    """The bean is longer than the bowl is deep: when it rolls, lift it so it rides on the wall instead of through it."""
    q = PB['CTRL_bean']
    R = q.bone.matrix_local
    V = PARTS['bean'][1]
    up = G.BOWL_TILT @ np.array([0, 0, 1.0])                       # bowl axis
    out = []
    for f in range(1, 146):
        scene.frame_set(f)
        M = np.array(R @ Matrix.LocRotScale(q.location, q.rotation_quaternion, None) @ R.inverted())
        P_ = (V * S @ M[:3, :3].T + M[:3, 3]) / S
        rest = min(margin, G.bean_gap(V))                          # never disturb the seated pose
        z = 0.0
        while G.bean_gap(P_ + up * z) < rest - 1e-5 and z < .09:
            z += .0005
        out.append((f, q.location.copy() + REST['CTRL_bean'].inverted() @ Vector(up * z * S), z))
    for f, loc, _ in out:
        q.location = loc
        q.keyframe_insert('location', frame=f, group='CTRL_bean')
    print('BEAN LIFT x1000 H:', [(f, round(z * 1000, 1)) for f, _, z in out if z], 'rest gap', round(G.bean_gap(V) * 1000, 2))


# ------------------------------------------------------------ contact solving
def h4(m):
    """Blender matrix -> numpy, translation in toy heights."""
    a = np.array(m, float)
    a[:3, 3] /= S
    return a


def inv4(a):
    return np.linalg.inv(a)


def app(a, p):
    return p @ a[:3, :3].T + a[:3, 3]


def spin(axis, deg, about):
    """Rotation about a point, as a 4x4 matrix."""
    a = np.eye(4)
    a[:3, :3] = np.array(Matrix.Rotation(math.radians(deg), 3, Vector(axis)))
    a[:3, 3] = about - a[:3, :3] @ about
    return a


def deform():
    """Current deform matrices (rest -> posed) of every deform bone."""
    return {n: h4(PB['DEF_' + n].matrix @ PB['DEF_' + n].bone.matrix_local.inverted()) for n in DEF}


def skin(P0, W, D):
    out = np.zeros_like(P0)
    for n, w in W.items():
        out += app(D[n], P0) * w[:, None]
    return out


def torso_gap(p, D):
    """Signed distance to belly, legs and hoop in the current pose (the hoop lies flush with the bare belly field)."""
    x = app(inv4(D['chest']), p)
    for _ in range(4):
        w = torso_w(x)
        x = sum(app(inv4(D[n]), p) * w[n][:, None] for n in w)
    return np.minimum(G._body_core(x) - .0012, G.body(x))


def sample(part, keep, n=520):
    ob, V = PARTS[part]
    idx = np.nonzero(keep(V))[0]
    idx = idx[np.linspace(0, len(idx) - 1, min(n, len(idx))).astype(int)]
    W = {}
    for vg in ob.vertex_groups:
        W[vg.name[4:]] = np.zeros(len(idx))
    lut = {g.index: g.name[4:] for g in ob.vertex_groups}
    for k, i in enumerate(idx):
        for g in ob.data.vertices[int(i)].groups:
            W[lut[g.group]][k] = g.weight
    t = sum(W.values())
    return V[idx], {n_: w / t for n_, w in W.items()}


def periodic(x, w):
    n, r = len(x), len(w) // 2
    return sum(w[k + r] * np.roll(x, k) for k in range(-r, r + 1)) / sum(w)


def ease_up(need, r=2):
    """Smallest smooth periodic curve on or above `need`."""
    m = np.max([np.roll(need, k) for k in range(-r, r + 1)], 0)
    g = periodic(m, [1, 2, 3, 2, 1] if r > 1 else [1, 2, 1])
    for _ in range(30):
        d = np.clip(need - g, 0, None)
        if d.max() < 1e-3:
            break
        g = g + periodic(np.max([np.roll(d, k) for k in (-1, 0, 1)], 0), [1, 2, 1]) * 1.3
    return g


def solve_min(fn, target, hi, lo=0.0, n=9):
    """Smallest angle in [lo, hi] whose clearance reaches the target."""
    if fn(lo) >= target:
        return lo
    if fn(hi) < target:
        return hi
    a, b = lo, hi
    for _ in range(n):
        m = (a + b) / 2
        a, b = (a, m) if fn(m) >= target else (m, b)
    return b


def bake_rotation(name, quats, tag):
    p = PB['CTRL_' + name]
    p.rotation_mode = 'QUATERNION'
    last = None
    for i, q in enumerate(list(quats) + [quats[0]]):
        if last and last.dot(q) < 0:
            q = -q
        p.rotation_quaternion = q
        p.keyframe_insert('rotation_quaternion', frame=i + 1, group=f'CTRL_{name} ({tag})')
        last = q


ARM_SAMPLES = {}


def arm_push(s_, D):
    """Axis (chest space and world) that swings this arm straight away from the torso, and the clearance after a given swing."""
    sg = G.A([1 if s_ == 'L' else -1, 1, 1])
    c0 = G.SHOULDER[s_]
    if s_ not in ARM_SAMPLES:
        ARM_SAMPLES[s_] = sample('arm' + s_, lambda V: np.linalg.norm(V - c0, axis=1) > .088, 2600)
    V0, W0 = ARM_SAMPLES[s_]
    about = app(D['chest'], c0[None])[0]
    Rc = D['chest'][:3, :3] / np.linalg.norm(D['chest'][:3, :3], axis=0)
    h = app(D[f'mitt.{s_}'], ((G.WRIST + G.MITT_R @ G.A([0, .010, -.070])) * sg)[None])
    nrm = np.array([(torso_gap(h + e_, D) - torso_gap(h - e_, D))[0] for e_ in np.eye(3) * .003])
    a = np.cross(h[0] - about, nrm)
    a /= np.linalg.norm(a)
    P0 = skin(V0, W0, D)
    P0 = P0[np.argsort(torso_gap(P0, D))[:420]]                    # only the closest points can ever touch
    return Rc.T @ a, lambda t: float(torso_gap(app(spin(a, t, about), P0), D).min())


def arm_swing(s_, q, axis, deg):
    Rr = REST['CTRL_arm.' + s_]
    E_ = Matrix.Rotation(math.radians(float(deg)), 3, Vector(axis))
    return (Rr.inverted() @ E_ @ Rr).to_quaternion() @ q


FREE, TOUCH = .0025, .0004


def settle_pose(name):
    """Static poses get the same treatment as the loop: a true touch in Hero, clear air everywhere else."""
    act = bpy.data.actions['POSE_' + name]
    rig.animation_data.action = act
    rig.animation_data.action_slot = next(x for x in act.slots if x.target_id_type == 'OBJECT')
    scene.frame_set(1)
    bpy.context.view_layer.update()
    D = deform()
    for s_ in 'LR':
        axis, gap = arm_push(s_, D)
        t = solve_min(gap, TOUCH, 34, -12) if name == 'Hero' and s_ == 'R' else solve_min(gap, FREE, 34)
        p = PB['CTRL_arm.' + s_]
        p.rotation_quaternion = arm_swing(s_, p.rotation_quaternion.copy(), axis, t)
        p.keyframe_insert('rotation_quaternion', frame=1, group='CTRL_arm.' + s_)
        if abs(t) > .05:
            print('POSE', name, 'arm', s_, 'contact correction', round(t, 1), 'deg')


def settle_arms():
    """The right palm follows the breathing belly; otherwise neither arm nor hand may touch torso or hoop."""
    vl = bpy.context.view_layer
    held = np.zeros(FRAMES, bool)
    for a, b in HELD:
        held[a - 1:min(b, FRAMES)] = True
    fr = []
    for f in range(1, FRAMES + 1):
        scene.frame_set(f)
        vl.update()
        fr.append((deform(), {s_: PB['CTRL_arm.' + s_].rotation_quaternion.copy() for s_ in 'LR'}))
    for s_ in 'LR':
        push = [arm_push(s_, D) for D, _ in fr]
        ang = np.array([solve_min(gap, TOUCH, 34, -10) if held[i] and s_ == 'R' else solve_min(gap, FREE, 34) for i, (_, gap) in enumerate(push)])
        g = ease_up(ang)
        if s_ == 'R':                                               # while held the hand stays in touch, in both directions
            g = np.maximum(np.where(held, periodic(ang, [1, 2, 1]), g), ang)
        bake_rotation('arm.' + s_, [arm_swing(s_, q[s_], push[i][0], g[i]) for i, (_, q) in enumerate(fr)], 'contact solved')
        print('ARM', s_, 'contact correction deg: min', round(float(g.min()), 1), 'max', round(float(g.max()), 1), '@f', int(g.argmax()) + 1)


def soft(angle, lim):
    """Soft joint limit: free at first, never beyond lim, no corner that could pop."""
    return lim * math.tanh(angle / lim)


def smooth_quats(qs, hold=(), passes=1):
    n = len(qs)
    for _ in range(passes):
        out = []
        for i in range(n):
            if i in hold:
                out.append(qs[i])
                continue
            acc = np.zeros(4)
            for k, w in ((-1, 1), (0, 2), (1, 1)):
                q = qs[(i + k) % n]
                acc += np.array(q) * (w if q.dot(qs[i]) >= 0 else -w)
            out.append(Quaternion(acc).normalized())
        qs = out
    return qs


def secondary(loops=4):
    """Follow-through for crest, ladle and pods, iterated to a periodic state.

    * swing per joint is damped and softly limited, so vinyl feels heavy and never whips
    * the ladle self-levels (it hangs from its ball joint), so the bean stays in
    * ladle and calyx collide with the real skull: the "bonk" is a true contact
    * pods are lifted clear of skull, arms, torso and ladle, again measured on the real surfaces
    """
    N = FRAMES
    vl = bpy.context.view_layer
    H, DM = [], []
    for f in range(1, N + 1):
        scene.frame_set(f)
        vl.update()
        H.append(PB['CTRL_head'].matrix.copy())
        DM.append(deform())
    Rl = {b.name: b.matrix_local.copy() for b in arm_d.bones}
    hinv = Rl['CTRL_head']
    chains = {'crest': ([f'crest_{i}' for i in (1, 2, 3, 4)] + ['bowl'], (.50, .46, .42, .40, .30), .52, 0.0, (8, 9, 10, 11, 24)),
              'podL': ([f'pod_{i}.L' for i in (1, 2, 3)], (.26, .24, .22), .34, -.0030, (40, 26, 22)),
              'podR': ([f'pod_{i}.R' for i in (1, 2, 3)], (.30, .28, .25), .34, -.0030, (36, 24, 20))}
    bv_ = PARTS['bowl'][1]
    low = bv_[((bv_ - G.BOWL_C) @ G.BOWL_TILT)[:, 2] < .012]
    cv_ = PARTS['collar'][1]
    ladle_pts = np.vstack([low[::17], cv_[::9]])
    BOWLM = [None] * N

    def fk(fi, bones, quats):
        """Deform matrices of a head-parented chain for given local rotations."""
        PM, prn, out = H[fi], 'CTRL_head', []
        for b, q in zip(bones, quats):
            n = 'CTRL_' + b
            base = PM @ (Rl[prn].inverted() @ Rl[n])
            PM = Matrix.Translation(base.translation) @ (base.to_3x3().normalized() @ q.to_matrix()).to_4x4()
            prn = n
            out.append(h4(PM @ Rl[n].inverted()))
        return out

    def skull_gap(fi, p):
        return G._head_core(app(inv4(h4(H[fi] @ hinv.inverted())), p))

    for cn, (bones, stiff, drag, grav, lim) in chains.items():
        names = ['CTRL_' + b for b in bones]
        L = [arm_d.bones[n].length for n in names]
        tails = prev = None
        out = {}

        def solve_frame(fi, extra):
            f = fi + 1
            PM, prn = H[fi], 'CTRL_head'
            nts, quats = [], []
            for bi, n in enumerate(names):
                base = PM @ (Rl[prn].inverted() @ Rl[n])          # parent-carried rest matrix
                act_q = Quaternion()
                if cn == 'crest' and bi < 4:
                    w = (.30, .26, .22, .22)[bi]
                    act_q = local_quat(bones[bi], ry=(eval_curve(CREST_ACT, f, 'ry') + extra) * w, rx=eval_curve(CREST_ACT, f, 'rx') * w)
                want = base @ act_q.to_matrix().to_4x4()
                head_ = want.translation.copy()
                r0 = want.to_3x3().normalized()
                if bones[bi] == 'bowl':                           # gimbal: mostly level with the ground
                    yaw = (H[fi].to_3x3().normalized() @ hinv.to_3x3().inverted()).to_euler('XYZ').z
                    lev = Matrix.Rotation(yaw, 3, 'Z') @ Rl[n].to_3x3().normalized()
                    lev = Matrix.Rotation(math.radians(15), 3, 'X') @ lev      # offers the bean to the viewer
                    r0 = r0.to_quaternion().slerp(lev.to_quaternion(), .72).to_matrix()
                goal = head_ + r0 @ Vector((0, L[bi], 0))
                nt = tails[bi] + (tails[bi] - prev[bi]) * (1 - drag) + (goal - tails[bi]) * stiff[bi] + Vector((0, 0, grav * S))
                swing = (r0 @ Vector((0, 1, 0))).rotation_difference(nt - head_)
                if swing.angle > 1e-6:
                    swing = Quaternion(swing.axis, soft(swing.angle, math.radians(lim[bi])))
                nt = head_ + swing @ (r0 @ Vector((0, L[bi], 0)))
                rm = swing.to_matrix() @ r0
                nts.append(nt)
                quats.append((base.to_3x3().normalized().inverted() @ rm).to_quaternion())
                PM = Matrix.Translation(head_) @ rm.to_4x4()
                prn = n
            return nts, quats

        M0 = H[0] @ hinv.inverted()
        tails = [M0 @ (Rl[n] @ Vector((0, l, 0))) for n, l in zip(names, L)]
        prev = [t.copy() for t in tails]
        touch_ = []
        for it in range(N * loops):
            fi = it % N
            extra = 0.0
            nts, quats = solve_frame(fi, 0.0)
            if cn == 'crest':
                clear = lambda q_: float(skull_gap(fi, app(fk(fi, bones, q_)[-1], ladle_pts)).min())
                cl = clear(quats)
                for _ in range(24):
                    if cl >= -.0004:
                        break
                    extra += min(-.4, max(-24.0, 3.0 * math.degrees(cl / .30)))
                    nts, quats = solve_frame(fi, extra)             # contact kills momentum into the skull
                    cl = clear(quats)
                if it >= N * (loops - 1):
                    touch_.append((fi + 1, round(cl * 1000, 1)))
            prev, tails = tails, nts
            if it >= N * (loops - 1):
                for b, q in zip(bones, quats):
                    out.setdefault(b, []).append(q)
        if cn == 'crest':
            hold = {(f - 1 + k) % N for f, c in touch_ if c < 2.5 for k in (-1, 0, 1)}
            for b in bones:
                out[b] = smooth_quats(out[b], hold, 2)
            for fi in range(N):
                BOWLM[fi] = fk(fi, bones, [out[b][fi] for b in bones])[-1]
            c2 = [(fi + 1, round(float(skull_gap(fi, app(BOWLM[fi], ladle_pts)).min()) * 1000, 1)) for fi in range(N)]
            print('LADLE CLEARANCE x1000 H:', [x for x in c2 if x[1] < 12], 'min', min(c2, key=lambda t: t[1]))
        else:
            for b in bones:
                out[b] = smooth_quats(out[b], (), 1)
            s_ = cn[-1]
            root = pod_root[s_]
            V0, W0 = sample('pod' + s_, lambda V: np.linalg.norm(V - root, axis=1) > .056, 420)
            V0c, W0c = V0, W0
            arm_s = G.A([1 if s_ == 'L' else -1, 1, 1])
            sgn = -1 if s_ == 'L' else 1

            def lifted(fi, e_):
                """Pod 1 swings outwards by e, the lower joints hang back towards the ground."""
                Rh = (H[fi].to_3x3().normalized() @ hinv.to_3x3().inverted())
                ax_ = Rh @ Vector((0, 1, 0))
                qs, PM, prn = [], H[fi], 'CTRL_head'
                for b, k in zip(bones, (1.0, -.22, -.18)):
                    n = 'CTRL_' + b
                    base = PM @ (Rl[prn].inverted() @ Rl[n])
                    bR = base.to_3x3().normalized()
                    rm = Matrix.Rotation(math.radians(e_ * k * sgn), 3, ax_) @ bR @ out[b][fi].to_matrix()
                    qs.append((bR.inverted() @ rm).to_quaternion())
                    PM = Matrix.Translation(base.translation) @ rm.to_4x4()
                    prn = n
                return qs

            def pod_gap(fi, e_):
                D = dict(zip(bones, fk(fi, bones, lifted(fi, e_))))
                p = skin(V0c, W0c, D)
                g = skull_gap(fi, p) - .0015
                a_ = app(inv4(DM[fi][f'arm.{s_}']), p) * arm_s
                g = np.minimum(g, G.tube(a_, G.ARM) - .0025)
                m_ = app(inv4(DM[fi][f'mitt.{s_}']), p) * arm_s
                g = np.minimum(g, G.hand_solid(G.hand_local(m_)) - .0025)
                g = np.minimum(g, torso_gap(p, DM[fi]) - .0025)
                if s_ == 'L':
                    q_ = app(inv4(BOWLM[fi]), p)
                    g = np.minimum(g, np.minimum(np.linalg.norm(q_ - G.BOWL_C, axis=1) - .1145, G.collar(q_)) - .0025)
                return float(g.min())
            need = np.array([solve_min(lambda t: pod_gap(fi, t), 0.0, 75, 0.0, 8) for fi in range(N)])
            e_ = ease_up(need)
            fin = [lifted(fi, float(e_[fi])) for fi in range(N)]
            res = [pod_gap(fi, float(e_[fi])) for fi in range(N)]
            print('POD', s_, 'lift deg max', round(float(e_.max()), 1), '@f', int(e_.argmax()) + 1, 'clearance beyond margin x1000 H: min', round(min(res) * 1000, 2), '@f', int(np.argmin(res)) + 1)
            for bi, b in enumerate(bones):
                out[b] = [q[bi] for q in fin]
        for b, qs in out.items():
            bake_rotation(b, qs, 'baked follow-through')


pod_root = {s_: G.A(G.POD_CTRL[s_][0]) * G.A([1 if s_ == 'L' else -1, 1, 1]) for s_ in 'LR'}
_t = time.time()
mods = [o.modifiers['MISO_Rig'] for o in C_TOY.objects if 'MISO_Rig' in o.modifiers]
for m_ in mods:
    m_.show_viewport = False                                       # only bones are needed while solving
build_poses()
for n in POSES:
    settle_pose(n)
ACT_LOOP = build_loop()

# Rotation limits: guard rails for posing by hand. Every range is the union of what the shipped actions use and the measured safe range
# (scripts/miso_ranges.py, degrees from neutral), so no shipped frame is ever touched.
SAFE = {'head': dict(rx=(-4, 10), ry=(-10, 10), rz=(-80, 80)), 'arm.L': dict(rx=(-45, 45), ry=(-25, 4), rz=(-20, 45)),
        'arm.R': dict(rx=(-45, 45), ry=(-4, 25), rz=(-45, 20)), **{f'crest_{i}': dict(rx=(-12, 12), ry=(-16, 3), rz=(-16, 16)) for i in (1, 2, 3, 4)}}


def add_limits():
    use = {n: [local_quat(n, **{a: v}).to_euler('XYZ') for a, r in ax.items() for v in r] for n, ax in SAFE.items()}
    for act in bpy.data.actions:
        rig.animation_data.action = act
        rig.animation_data.action_slot = next(x for x in act.slots if x.target_id_type == 'OBJECT')
        for f in range(1, 146 if act == ACT_LOOP else 2):
            scene.frame_set(f)
            for n in SAFE:
                use[n].append(PB['CTRL_' + n].rotation_quaternion.to_euler('XYZ'))
    for n, es in use.items():
        c = PB['CTRL_' + n].constraints.new('LIMIT_ROTATION')
        c.name, c.owner_space, c.euler_order = 'Working range', 'LOCAL', 'XYZ'          # keeps a joint in its design range; two joints at their stops can still touch
        for i, a in enumerate('xyz'):
            setattr(c, 'use_limit_' + a, True)
            setattr(c, 'min_' + a, min(e[i] for e in es) - math.radians(1))
            setattr(c, 'max_' + a, max(e[i] for e in es) + math.radians(1))
        print('LIMIT', n, [(round(math.degrees(getattr(c, 'min_' + a))), round(math.degrees(getattr(c, 'max_' + a)))) for a in 'xyz'])
    rig.animation_data.action = ACT_LOOP
    rig.animation_data.action_slot = next(x for x in ACT_LOOP.slots if x.target_id_type == 'OBJECT')


add_limits()
for m_ in mods:
    m_.show_viewport = True
scene.frame_set(1)
print('ANIM seconds', round(time.time() - _t, 1))
print('ACTIONS', [a.name for a in bpy.data.actions])
