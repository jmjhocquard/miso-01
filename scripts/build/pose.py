"""Poses of the toy in terms of its controls, and the views from which he is looked at."""
import sys, os, math
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__))]
import bpy, numpy as np
from mathutils import Vector, Matrix, Quaternion, Euler
cyl = lambda r, az, z: Vector((r * math.sin(math.radians(az)), -r * math.cos(math.radians(az)), z)); out = lambda az: cyl(1, az, 0); along = lambda az: out(az + 90)
class Toy:
    def __init__(t, arm=None): t.arm = arm or bpy.data.objects['MISO_rig']; t.P = t.arm.pose.bones; t.B = t.arm.data.bones; t.rest = {b.name: {k: float(b[k]) for k in b.keys() if isinstance(b[k], (int, float))} for b in t.P}; t.defaults = {b.name: {k: b.id_properties_ui(k).as_dict()['default'] for k in b.keys() if isinstance(b[k], (int, float))} for b in t.P}
    def neutral(t):
        for p in t.P:
            if p.name[:5] == 'CTRL_': p.matrix_basis = Matrix(); [p.__setitem__(k, float(v)) for k, v in t.defaults[p.name].items()]
    def set(t, name, loc=None, rot=None, squash=None, **props):
        p = t.P['CTRL_' + name]
        if loc is not None: p.location = loc
        if rot is not None: e = Euler([math.radians(a) for a in rot]); p.rotation_mode == 'QUATERNION' and setattr(p, 'rotation_quaternion', e.to_quaternion()); p.rotation_mode != 'QUATERNION' and setattr(p, 'rotation_euler', e)
        if squash is not None: p.scale[2] = squash
        for k, v in props.items(): p[k] = float(v)
    def hand(t, S, wrist, fingers, back, elbow=None, **props):
        """Puts a hand by its own axes: place of the wrist, direction of the fingers, direction of the back of the hand."""
        x = Vector(fingers).normalized(); z = (Vector(back) - x * Vector(back).dot(x)).normalized(); want = Matrix((x, z.cross(x), z)).transposed(); b = t.B['MCH_hand_tgt_' + S].matrix_local.to_3x3(); rest = Matrix((b.col[1], b.col[2].cross(b.col[1]), b.col[2])).transposed(); r = t.B['CTRL_hand_ik_' + S].matrix_local.to_3x3(); p = t.P['CTRL_hand_ik_' + S]
        q = (r.inverted() @ (want @ rest.inverted()) @ r).to_quaternion(); q.make_compatible(p.rotation_quaternion); p.rotation_quaternion = q; p.location = r.inverted() @ (Vector(wrist) - t.B['CTRL_hand_ik_' + S].head_local)
        if elbow is not None: t.P['CTRL_elbow_' + S].location = elbow
        for k, v in props.items(): p[k] = float(v)
# Grips: a hand laid over the rim, told in the frame of the rim, so it holds at every azimuth. r, z: wrist from the axis and from the floor; yaw: from straight out towards the front; pitch: fingers down; roll: about the fingers.
# The numbers come from grip.py, which lowers the hand until palm and every finger pad touch the bowl.
GRIP = dict(L=dict(r=.2941, z=.3225, yaw=40.4, pitch=1.8, roll=-21.4, curl_1=.82, curl_2=1.40, thumb=1.10, spread=.08), R=dict(r=.3085, z=.3366, yaw=32.6, pitch=38, roll=-22.5, curl_1=.70, curl_2=1.07, thumb=.48, spread=.10))
PART = dict(dr='r', dz='z', ya='yaw', pi='pitch', ro='roll', c1='curl_1', c2='curl_2', th='thumb', sp='spread', sw='swing')
def grip(t, S, az, **k):
    """Hand on the rim at the azimuth az. Offsets to the resting grip: dr dz ya pi ro c1 c2 th sp. A full name (r, z, yaw, pitch ...) replaces the value. sw swings the hand about its back, as in a wave."""
    g = dict(GRIP[S], swing=0); g.update({a: b for a, b in k.items() if a in g}); [g.__setitem__(PART[a], g[PART[a]] + b) for a, b in k.items() if a in PART]; dr = dz = dp = 0; O, T = out(az), along(az) * (-1 if S == 'L' else 1); y, p, w = (math.radians(a) for a in (g['yaw'], g['pitch'] + dp, g['roll'])); h = O * math.cos(y) + T * math.sin(y); x = h * math.cos(p) - Vector((0, 0, math.sin(p)))
    back = Quaternion(x, w * (1 if S == 'L' else -1)) @ (Vector((0, 0, math.cos(p))) + h * math.sin(p)); x = Quaternion(back, math.radians(g['swing']) * (1 if S == 'L' else -1)) @ x; t.hand(S, cyl(g['r'] + dr, az, g['z'] + dz), x, back, **{a: g[a] for a in ('curl_1', 'curl_2', 'thumb', 'spread')})
def hang(t, az=54, **k): grip(t, 'L', az, **k)
def lie(t, az=-40, **k): grip(t, 'R', az, **k)
def settled(t):
    import arms; t.set('elbow_L', loc=t.B['CTRL_elbow_L'].matrix_local.to_3x3().inverted() @ Vector((0, 0, -arms.HANG['L']))); hang(t); lie(t); t.set('face', blink_L=.14, blink_R=.26); t.set('gaze', loc=(.17, 0, .02))
def level(t, travel):
    from slosh import interp, LEVEL_Z, LEVEL_H; import props
    h = interp(travel, LEVEL_Z, LEVEL_H); t.set('broth', loc=(0, 0, h)); x, y, k = props.shore(h, travel); t.set('shore', loc=(x, y, h)); t.P['CTRL_shore'].scale = (k, k, 1)
def leaning(t):
    settled(t); t.set('bowl', rock_y=6.); t.set('body', loc=(0, 0, .006), rot=(0, 5, 0)); level(t, .006); t.set('face', blink_L=-.15, blink_R=.05); t.set('gaze', loc=(0, 0, 0))
def asleep(t): settled(t); t.set('body', loc=(0, .004, -.030), rot=(4, -4, 0), squash=.955); t.set('shoulder_L', loc=(0, .02, .045)); t.set('shoulder_R', loc=(0, .02, .045)); t.set('bend', rot=(0, 26, 0)); t.set('face', blink_L=1, blink_R=1, squint_L=.55, squint_R=.55, lids_follow=0); t.set('ladle', rot=(0, -16, 0)); level(t, -.030)
def startled(t): settled(t); t.set('body', loc=(0, 0, .062), rot=(-2, 2, 0), squash=1.05); t.set('bend', rot=(0, -20, 0)); t.set('face', blink_L=-1, blink_R=-.45, squint_L=-.6, squint_R=-.4); t.set('gaze', loc=(.26, 0, .30)); t.set('ladle', rot=(0, 14, 0)); t.set('bean', loc=(.01, 0, .13), rot=(0, 60, 0)); hang(t, 60, dz=.08, dr=.01, curl_1=-.3, curl_2=-.3, spread=1, thumb=-.3); level(t, .062); t.set('broth', m1c=.006, m2s=.004)
def rest(t): pass
POSES = {f.__name__: f for f in (rest, settled, leaning, asleep, startled)}
VIEW = dict(shoL=((.75, -.55, .75), (.20, -.06, .33), .8), shoR=((-.55, -.75, .75), (-.20, -.06, .33), .8), eyeL=((.05, -1, .10), (.095, -.20, .435), .52), eyeR=((-.25, -1, .10), (-.095, -.20, .47), .52), hero=((-.42, -.90, .315), (.045, 0, .468), 2.75), film=((-.42, -.90, .315), (.036, 0, .508), 3.31), pod=((-1, -.35, .30), (-.30, .10, .25), .95), tq=((-.55, -.80, .29), (.05, 0, .47), 2.95), front=((0, -1, .29), (.05, 0, .46), 2.95), side=((1, -.05, .14), (0, 0, .46), 2.95), back=((.40, .90, .29), (0, 0, .46), 2.95), face=((-.10, -1, .14), (.02, -.15, .45), 1.15), handL=((.55, -.85, .15), (.30, -.18, .30), .85), handR=((-.55, -.85, .30), (-.22, -.22, .33), .85), low=((-.30, -.95, .04), (0, -.05, .10), 1.4), over=((-.35, -.75, .85), (0, 0, .40), 2.2))
def camera(s, piv, cam, v): d, tg, dist = VIEW[v]; d = Vector(d).normalized(); cam.location = Vector(tg) + d * dist; cam.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler(); piv.rotation_euler[2] = math.atan2(d.x, -d.y)
